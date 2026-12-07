from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
NOT_LOCATED = "no repository was located before the run's records were used"


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_run", run)`, `("record_story", story)` or
    `("record_subtask", story_id, subtask)` to `journal`, the list given, kept as that very object, else a new list.

    It refuses what the records over the real store refuse, appending nothing. `hold`, `adopt`, `set_holder`,
    `release_handed_off`, `load_run`, `live_claim` and `live_lease` raise `RecordsRefusedError("RepoDirError",
    NOT_LOCATED)` until `locate` answered a repository; `settled` stands for a locate made earlier on these records.
    `record_run`, `record_story`, `record_subtask`, `record_attempt` and `latest_checkpoint` raise
    `RecordsRefusedError("NoRunOpenError", NO_RUN)` unless a `hold` or `adopt` block is open; `caller_holds` stands for
    a hold the caller of the code under test took.

    `record_attempt` appends `("record_attempt", story_id, subtask_id, phase_name, attempt)`. Reads append nothing,
    `checkpoint_cards` aside: `load_run` answers from `runs`, keyed by run id, `None` for any other id, except that
    while a `hold` block is open a run id present in `held_runs` is answered `held_runs[run_id]` (a `None` value
    answers `None`); `latest_checkpoint` answers the highest-`seq` checkpoint of the card among `checkpoints`, `None` when there is
    none; `run_checkpoint(run_id, card_id, turn_only=...)` answers the highest-`seq`
    checkpoint of `checkpoints` whose `run_id` and `card_id` match (of reason `turn` only with `turn_only`), `None` when
    there is none, whether or not a `hold` block is open; `latest_open_checkpoint` answers `open_checkpoints[(card_id,
    workflow)]`, raising it when it is an exception, `None` when there is no entry; `live_claim` answers the first key
    of `keys`, in order, held by a holder of `claims` whose `run_id` is not `excluding`, else `None`. Every holder of
    `claims` counts as live. `locate(repo_dir)` appends `repo_dir` to `located_from` (a list, not the journal) and
    answers `located`, raising it when it is a `RecordsRefusedError`. `live_lease(run_id)` answers the first of `leases`
    whose `run_id` is `run_id`, else `None`; every holder of `leases` counts as live. `checkpoint_cards(run_id)`
    appends `("checkpoint_cards", run_id)` and answers the sorted distinct `(card_id, workflow)` pairs of `checkpoints`
    whose `run_id` is `run_id`.

    Entering `hold(run_id, claims)` appends `("hold", run_id, tuple(claims))`; then, when `refusal` is a `LeaseHolder`
    it raises `LeaseHeldError(refusal)`, when a `ClaimHolder` `ClaimHeldError(refusal)`, and otherwise when
    `hold_refusal` is set it raises it, each appending nothing more; otherwise it yields `token` and on every exit, an
    exception included, appends `("release", token)` and lets the exception through. `controlled(work, token=...,
    stop=...)` appends `("controlled", token)`, calls `stop.request(command)` for each of `controls` in order, runs
    `work`, then appends `("closed", token)` and answers its result; an exception of `work` propagates with
    `("closed", token)` not appended. `controlled_async` does the same, awaiting `work` in place of calling it, and
    writes the same journal entries. `took_over(token)` answers `displaced`, the `took_over` given (`None` by default),
    whatever the token, and appends nothing.

    `hand_off(token)` appends `("hand_off", token)`; the `hold` block it was called in then appends `("close", token)`
    on exit in place of `("release", token)`. Entering `adopt(run_id, token)` appends `("adopt", run_id, token)`; when
    `adopt_refusal` is set it raises it, appending nothing more; otherwise it yields `None` and on every exit appends
    `("release", token)`. `set_holder(run_id, token, pid)` appends `("set_holder", run_id, token, pid)`, then raises
    `holder_refusal` when set. `release_handed_off(run_id, token)` appends `("release_handed_off", run_id, token)`.
    `request_control(run_id, command, repo_dir)` appends `("request_control", run_id, command, repo_dir)` and answers
    `control_answers[run_id]`, raising it when it is a `ControlRefusedError`; a run with no entry raises
    `ControlRefusedError("UnknownRunError", "run '<run_id>' is not in the projection (`unlit runs` lists the ones that
    are)")`.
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
        adopt_refusal: Exception | None = None,
        holder_refusal: Exception | None = None,
        control_answers: Mapping[str, ControlRequest | ControlRefusedError] | None = None,
        located: Path | RecordsRefusedError = Path("/repo"),
        leases: Sequence[LeaseHolder] = (),
        held_runs: Mapping[str, Run | None] | None = None,
        hold_refusal: Exception | None = None,
        settled: bool = False,
        caller_holds: bool = False,
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.control_answers: dict[str, ControlRequest | ControlRefusedError] = dict(control_answers or {})
        self.runs: dict[str, Run] = dict(runs or {})
        self.checkpoints: tuple[RunCheckpoint, ...] = tuple(checkpoints)
        self.claims: tuple[ClaimHolder, ...] = tuple(claims)
        self.open_checkpoints: dict[tuple[str, str], RunCheckpoint | Exception] = dict(open_checkpoints or {})
        self.token = token
        self.refusal = refusal
        self.controls: tuple[Command, ...] = tuple(controls)
        self.displaced = took_over
        self.adopt_refusal = adopt_refusal
        self.holder_refusal = holder_refusal
        self.handed: set[str] = set()
        self.located = located
        self.located_from: list[Path] = []
        self.leases: tuple[LeaseHolder, ...] = tuple(leases)
        self.held_runs: dict[str, Run | None] = dict(held_runs or {})
        self.hold_refusal = hold_refusal
        self.settled = settled
        self.caller_holds = caller_holds
        self.open_blocks = 0

    @property
    def holding(self) -> bool:
        return self.open_blocks > 0

    @property
    def writable(self) -> bool:
        return self.caller_holds or self.holding

    def needs_the_repository(self) -> None:
        if not self.settled:
            raise RecordsRefusedError("RepoDirError", NOT_LOCATED)

    def needs_a_run(self) -> None:
        if not self.writable:
            raise RecordsRefusedError("NoRunOpenError", NO_RUN)

    def record_run(self, run: Run) -> None:
        self.needs_a_run()
        self.journal.append(("record_run", run))

    def record_story(self, story: StoryRun) -> None:
        self.needs_a_run()
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.needs_a_run()
        self.journal.append(("record_subtask", story_id, subtask))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        self.needs_a_run()
        self.journal.append(("record_attempt", story_id, subtask_id, phase_name, attempt))

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        return self.held(run_id, tuple(claims))

    @contextmanager
    def held(self, run_id: str, claims: tuple[str, ...]) -> Iterator[str]:
        self.needs_the_repository()
        self.journal.append(("hold", run_id, claims))
        if isinstance(self.refusal, LeaseHolder):
            raise LeaseHeldError(self.refusal)
        if isinstance(self.refusal, ClaimHolder):
            raise ClaimHeldError(self.refusal)
        if self.hold_refusal is not None:
            raise self.hold_refusal
        self.open_blocks += 1
        try:
            yield self.token
        finally:
            self.open_blocks -= 1
            if self.token in self.handed:
                self.handed.discard(self.token)
                self.journal.append(("close", self.token))
            else:
                self.journal.append(("release", self.token))

    def hand_off(self, token: str) -> None:
        self.journal.append(("hand_off", token))
        self.handed.add(token)

    def adopt(self, run_id: str, token: str) -> AbstractContextManager[None]:
        return self.adopted(run_id, token)

    @contextmanager
    def adopted(self, run_id: str, token: str) -> Iterator[None]:
        self.needs_the_repository()
        self.journal.append(("adopt", run_id, token))
        if self.adopt_refusal is not None:
            raise self.adopt_refusal
        self.open_blocks += 1
        try:
            yield None
        finally:
            self.open_blocks -= 1
            self.journal.append(("release", token))

    def set_holder(self, run_id: str, token: str, pid: int) -> None:
        self.needs_the_repository()
        self.journal.append(("set_holder", run_id, token, pid))
        if self.holder_refusal is not None:
            raise self.holder_refusal

    def release_handed_off(self, run_id: str, token: str) -> None:
        self.needs_the_repository()
        self.journal.append(("release_handed_off", run_id, token))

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
        self.needs_the_repository()
        if self.holding and run_id in self.held_runs:
            return self.held_runs[run_id]
        return self.runs.get(run_id)

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        self.needs_a_run()
        return highest(each for each in self.checkpoints if each.card_id == card_id)

    def run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None:
        return highest(
            each for each in self.checkpoints
            if each.run_id == run_id and each.card_id == card_id and (not turn_only or each.reason == "turn")
        )

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        found = self.open_checkpoints.get((card_id, workflow))
        if isinstance(found, Exception):
            raise found
        return found

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        self.needs_the_repository()
        held: dict[str, ClaimHolder] = {}
        for holder in self.claims:
            if holder.run_id != excluding:
                held.setdefault(holder.key, holder)
        return next((held[key] for key in keys if key in held), None)

    def request_control(self, run_id: str, command: Command, repo_dir: Path) -> ControlRequest:
        self.journal.append(("request_control", run_id, command, repo_dir))
        answer = self.control_answers.get(run_id)
        if answer is None:
            raise ControlRefusedError(
                "UnknownRunError", f"run {run_id!r} is not in the projection (`unlit runs` lists the ones that are)"
            )
        if isinstance(answer, ControlRefusedError):
            raise answer
        return answer

    def locate(self, repo_dir: Path) -> Path:
        self.located_from.append(repo_dir)
        if isinstance(self.located, RecordsRefusedError):
            raise self.located
        self.settled = True
        return self.located

    def live_lease(self, run_id: str) -> LeaseHolder | None:
        self.needs_the_repository()
        return next((holder for holder in self.leases if holder.run_id == run_id), None)

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        self.journal.append(("checkpoint_cards", run_id))
        return sorted({(each.card_id, each.workflow) for each in self.checkpoints if each.run_id == run_id})


def highest(found: Iterable[RunCheckpoint]) -> RunCheckpoint | None:
    return max(found, key=lambda checkpoint: checkpoint.seq, default=None)
