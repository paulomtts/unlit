from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class RunRecords(Protocol):
    """The writes `runs` makes to the records of the run it is driving (its rows, its notices, its lease and the control
    requests it applies), a control request to a run another process drives, and the reads a resume and a reset make of
    them."""

    def record_run(self, run: Run) -> None:
        """Insert or update the row of `run`."""
        ...

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        """Open the records of the run `run_id` for writing and take its lease with `claims`, yielding the lease's token.

        Every write made through these records inside the block is that run's and is fenced by the token; the heartbeat
        moves while the block runs. On every exit, an exception or a `BaseException` included, the claims and then the
        lease are released, then the records are closed, unless the lease is handed off inside the block (`hand_off`),
        when the exit releases nothing and only closes the records. Refusals are raised on entry, before anything is
        written or held: `LeaseHeldError` when another live process holds the run's lease, `ClaimHeldError` for the
        first claim, in the order given, that another run's live lease holds.
        """
        ...

    def hand_off(self, token: str) -> None:
        """Hand the lease `token` off, called inside the `hold` that yielded it: from then on the hold's exit releases
        nothing, the claims and the lease stay under `token`, the heartbeat stops at once, and on exit the records are
        only closed. Writes nothing else."""
        ...

    def reclaim(self, token: str, claims: Sequence[str]) -> None:
        """Make the claims of the hold `token` (opened by `hold` or `adopt`, in any context of this process) exactly the
        keys of `claims`, in one step under the lease it holds; the token, the lease and the heartbeat are unchanged.

        `ClaimHeldError` for the first key, in the order given, that another run's live lease holds, its `holder` that
        key and that lease. `RecordsRefusedError` with the store's kind and message for a store refusal, a token no open
        hold has (`NoRunOpenError`) included. Nothing changes in either refusal. `LeaseLostError` crosses unchanged.
        Needs no located repository.
        """
        ...

    def adopt(self, run_id: str, token: str) -> AbstractContextManager[None]:
        """Open the records of the run `run_id` for writing and take over the lease `token` it already holds, with no
        new lease and no claim taken.

        Every write made through these records inside the block is that run's and is fenced by `token`; the heartbeat
        moves while the block runs. On every exit, an exception or a `BaseException` included, the claims and then the
        lease are released, then the records are closed. A lease that is no longer under `token` is refused on entry,
        raised as the records raise it, with nothing written, held or released.
        """
        ...

    def set_holder(self, run_id: str, token: str, pid: int) -> None:
        """Record the process `pid` on this host as the holder of the lease `token` of the run `run_id`, over records
        opened and closed for this one call. Any error raises as it is."""
        ...

    def release_handed_off(self, run_id: str, token: str) -> None:
        """Release the claims and then the lease `token` of the run `run_id`, over records opened and closed for this
        one call. The lease is released even when releasing the claims raises; then that error raises."""
        ...

    def took_over(self, token: str) -> LeaseHolder | None:
        """The holder whose lease the hold `token` displaced when it was entered: a lease of this run no longer live, as
        it was (its pid, host and last heartbeat); `None` when the lease was free. Asked inside the hold. Reads only."""
        ...

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        """Run `work` and answer its result, applying every control request (`unlit pause`, `unlit cancel`) addressed
        to the lease `token` as `stop.request(command)` while it runs. When `work` returns, the lease stops accepting
        requests and the ones still unhandled are applied once more. An exception of `work` propagates unchanged."""
        ...

    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        """Await `work` and answer its result, applying every control request (`unlit pause`, `unlit cancel`)
        addressed to the lease `token` as `stop.request(command)` while it runs; a control never cancels `work`. When
        `work` returns, the lease stops accepting requests and the ones still unhandled are applied once more. An
        exception of `work`, a cancellation included, propagates unchanged."""
        ...

    def record_story(self, story: StoryRun) -> None:
        """Insert or update the row of `story` in the run."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        """Insert or update the row of `subtask` under the story `story_id`."""
        ...

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        """Insert or update the row of `attempt`, keyed by its `n`, under the phase `phase_name` of the subtask
        `subtask_id` of the story `story_id`."""
        ...

    def record_notice(
        self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None, card_id: str | None = None,
    ) -> None:
        """Record one notice event of `kind` (`warning`, `governor_limit` or `step_cost`) with `payload` and the given
        coordinates in the run this process holds. A refusal of the store (it gave up after its retries, or no run is
        held) is ignored: nothing is raised and nothing is written. Any other error propagates unchanged:
        `LeaseLostError`, and `ValueError` for a `kind` that is not a notice."""
        ...

    def load_run(self, run_id: str) -> Run | None:
        """The run `run_id` with its stories, subtasks, phases and attempts as recorded, or `None` when the project of the
        repository these records belong to holds no such run (a run of another project is `None`). Reads only."""
        ...

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run this process holds, any reason, or `None`. Reads only.
        Outside a `hold` it raises `RecordsRefusedError` with kind `NoRunOpenError`."""
        ...

    def run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run `run_id`, any reason, or of reason `turn` only with
        `turn_only`; `None` when there is none, an unknown run included. Reads only and needs no hold: the answer is
        the same inside or outside one. A store refusal raises `RecordsRefusedError` with its kind and message."""
        ...

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        """The newest open checkpoint of `card_id` saved under `workflow`, across every run of this repository's project.

        The card's newest checkpoint in any run and any workflow decides first: when it is saved `done`, or belongs to a
        canceled run (either spelling), the card is closed and the answer is `None`. Otherwise it is the newest `turn`,
        `parked` or `escalated` checkpoint of `workflow` not belonging to a canceled run, or `None`. Reads only.
        """
        ...

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        """The first key of `keys`, in the order given, that a live lease of another run of this repository's project
        holds, as that holder; `None` when no key is so held, and when the project has no records at all.

        A claim counts only while its run's lease still carries the claim's token and is live at the time of the read:
        a heartbeat no older than the stale limit, and another host or a live pid on this one. The rows of the run
        `excluding` are never a conflict. Reads only: never creates the project, takes no lease, claim or lock.
        """
        ...

    def request_control(self, run_id: str, command: Command, repo_dir: Path) -> ControlRequest:
        """Record `command` for the process that holds the run `run_id`, as the repository `repo_dir` (as typed) asks,
        to apply at its next phase boundary, and answer what is now requested. When an earlier request of the lease's
        life covers it, nothing is recorded and that one is answered. A refusal raises `ControlRefusedError` with the
        store's kind and message, and nothing is recorded."""
        ...

    def locate(self, repo_dir: Path) -> Path:
        """The repository `repo_dir` (as typed) names, located as the read commands locate it: `~` expanded, made
        absolute, symlinks followed. A path that names no folder raises `RecordsRefusedError` with kind `RepoDirError`
        and the store's message (`--repo-dir '<repo_dir>' is not a directory (resolved to <absolute path>)`). Reads
        only; creates nothing. The records the same command reads and writes through are that repository's."""
        ...

    def live_lease(self, run_id: str) -> LeaseHolder | None:
        """The lease of the run `run_id` as its holder, when it is live at the time of the read: a heartbeat no older
        than the stale limit, and another host or a live pid on this one. `None` when the run has no lease, its lease
        is not live, or the project has no records. Reads only: takes no lease and never creates the project."""
        ...

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """Each `(card_id, workflow)` the run `run_id` saved a checkpoint under, whatever the reason (`done`
        included), once each, ordered by card id then workflow; empty when there is none. Reads only."""
        ...
