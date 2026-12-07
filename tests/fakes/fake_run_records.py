from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_run", run)`, `("record_story", story)` or
    `("record_subtask", story_id, subtask)` to `journal`, the list given, kept as that very object, else a new list.

    `record_attempt` appends `("record_attempt", story_id, subtask_id, phase_name, attempt)`. Reads append nothing:
    `load_run` answers from `runs`, keyed by run id, `None` for any other id; `latest_checkpoint` answers the
    highest-`seq` checkpoint of the card among `checkpoints`, `latest_turn_checkpoint` the highest-`seq` one whose
    `reason` is `turn`, each `None` when there is none; `latest_open_checkpoint` answers `open_checkpoints[(card_id,
    workflow)]`, raising it when it is an exception, `None` when there is no entry; `live_claim` answers the first key
    of `keys`, in order, held by a holder of `claims` whose `run_id` is not `excluding`, else `None`. Every holder of
    `claims` counts as live.

    Entering `hold(run_id, claims)` appends `("hold", run_id, tuple(claims))`; then, when `refusal` is a `LeaseHolder`
    it raises `LeaseHeldError(refusal)`, when a `ClaimHolder` `ClaimHeldError(refusal)`, appending nothing more;
    otherwise it yields `token` and on every exit, an exception included, appends `("release", token)` and lets the
    exception through. `controlled(work, token=..., stop=...)` appends `("controlled", token)`, calls
    `stop.request(command)` for each of `controls` in order, runs `work`, then appends `("closed", token)` and answers
    its result; an exception of `work` propagates with `("closed", token)` not appended. `controlled_async` does the
    same, awaiting `work` in place of calling it, and writes the same journal entries. `took_over(token)` answers
    `displaced`, the `took_over` given (`None` by default), whatever the token, and appends nothing.
    """

    def __init__(
        self,
        journal: list[tuple] | None = None,
        *,
        runs: Mapping[str, Run] | None = None,
        checkpoints: Sequence[RunCheckpoint] = (),
        claims: Sequence[ClaimHolder] = (),
        open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
        token: str = "lease-token",
        refusal: LeaseHolder | ClaimHolder | None = None,
        controls: Sequence[Command] = (),
        took_over: LeaseHolder | None = None,
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.runs: dict[str, Run] = dict(runs or {})
        self.checkpoints: tuple[RunCheckpoint, ...] = tuple(checkpoints)
        self.claims: tuple[ClaimHolder, ...] = tuple(claims)
        self.open_checkpoints: dict[tuple[str, str], RunCheckpoint | Exception] = dict(open_checkpoints or {})
        self.token = token
        self.refusal = refusal
        self.controls: tuple[Command, ...] = tuple(controls)
        self.displaced = took_over

    def record_run(self, run: Run) -> None:
        self.journal.append(("record_run", run))

    def record_story(self, story: StoryRun) -> None:
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.journal.append(("record_subtask", story_id, subtask))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        self.journal.append(("record_attempt", story_id, subtask_id, phase_name, attempt))

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        return self.held(run_id, tuple(claims))

    @contextmanager
    def held(self, run_id: str, claims: tuple[str, ...]) -> Iterator[str]:
        self.journal.append(("hold", run_id, claims))
        if isinstance(self.refusal, LeaseHolder):
            raise LeaseHeldError(self.refusal)
        if isinstance(self.refusal, ClaimHolder):
            raise ClaimHeldError(self.refusal)
        try:
            yield self.token
        finally:
            self.journal.append(("release", self.token))

    def took_over(self, token: str) -> LeaseHolder | None:
        return self.displaced

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        self.journal.append(("controlled", token))
        for command in self.controls:
            stop.request(command)
        answer = work()
        self.journal.append(("closed", token))
        return answer

    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        self.journal.append(("controlled", token))
        for command in self.controls:
            stop.request(command)
        answer = await work
        self.journal.append(("closed", token))
        return answer

    def load_run(self, run_id: str) -> Run | None:
        return self.runs.get(run_id)

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return highest(each for each in self.checkpoints if each.card_id == card_id)

    def latest_turn_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return highest(each for each in self.checkpoints if each.card_id == card_id and each.reason == "turn")

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        found = self.open_checkpoints.get((card_id, workflow))
        if isinstance(found, Exception):
            raise found
        return found

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        held: dict[str, ClaimHolder] = {}
        for holder in self.claims:
            if holder.run_id != excluding:
                held.setdefault(holder.key, holder)
        return next((held[key] for key in keys if key in held), None)


def highest(found: Iterable[RunCheckpoint]) -> RunCheckpoint | None:
    return max(found, key=lambda checkpoint: checkpoint.seq, default=None)
