from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.lease_row import LeaseRow


class RunHolds(Protocol):
    """The runs this process holds: their leases, their claims, the control requests addressed to them, and the writes
    made into them. `root` is a located repository folder.

    A hold belongs to the context that took or adopted it: the current task, or the current thread when no task runs,
    and every task and thread started from it afterwards with the context copied (`asyncio.create_task`,
    `asyncio.to_thread`, `asyncio.run`). A context started before the hold, or a sibling task, is not affected. A
    write, and `latest_checkpoint`, go into the newest open hold of the calling context. A calling context that holds
    or held runs of which none is still open is refused with `NoRunOpenError`, whatever else is open, so what outlives
    its run never writes into another. A context that never held one writes into the newest hold still open; with none
    open, `NoRunOpenError`. `release` ends a hold whichever context calls it. Every write is fenced by the lease of the
    hold it goes into, `LeaseLostError` once that is lost."""

    def hold(self, root: Path, run_id: str, claims: Sequence[str]) -> str:
        """Take the lease of `run_id` in `root`'s project with every key of `claims`, start its heartbeat, open its
        records for writing, and answer the lease's token. The hold becomes the calling context's. `LeaseHeldError`
        when another live process holds the lease, `ClaimHeldError` for the first key, in the order given, another
        run's live lease holds: nothing taken."""
        ...

    def adopt(self, root: Path, run_id: str, token: str) -> None:
        """Take over the lease `token` of `run_id` already holds, with no new lease and no claim, and open its
        records. The hold becomes the calling context's. `LeaseLostError` when the lease is no longer under `token`:
        nothing opened."""
        ...

    def release(self, token: str, *, failed: bool) -> None:
        """End the hold `token`: release its claims, then its lease, then close its records; a handed-off hold only
        closes its records. With `failed`, a busy release is logged and not raised."""
        ...

    def hand_off(self, token: str) -> None:
        """Stop the heartbeat of the open hold `token` and keep its lease and claims for an adopter."""
        ...

    def took_over(self, token: str) -> LeaseRow | None:
        """The lease the open hold `token` displaced when it was taken, or `None`."""
        ...

    def reclaim(self, token: str, claims: Sequence[str]) -> None:
        """Make the claims of the open hold `token` exactly the keys of `claims`, in one step under its lease,
        whichever context calls; the token, the lease and its heartbeat do not change. `ClaimHeldError` for the first
        key, in the order given, another run's live lease holds, and `LeaseLostError` once the hold's lease is lost:
        nothing changed. `NoRunOpenError` for a token no open hold has."""
        ...

    def set_holder(self, root: Path, run_id: str, token: str, pid: int) -> None:
        """Record `pid` on this host as the holder of the lease `token` of `run_id`, over records open for this call."""
        ...

    def release_handed_off(self, root: Path, run_id: str, token: str) -> None:
        """Release the claims, then the lease `token` of `run_id`, the lease even when the claims raise."""
        ...

    def controlled[T](self, token: str, work: Callable[[], T], stop: StopSignal) -> T:
        """Run `work` and answer its result, applying each control request addressed to `token` as
        `stop.request(command)` while it runs, then closing the window and applying the ones still pending. Work
        abandoned (the watcher crashed or the caller was cancelled) has `stop.abort()` called first, and the call ends
        only once `work` has returned."""
        ...

    async def controlled_async[T](self, token: str, work: Awaitable[T], stop: StopSignal) -> T:
        """Await `work` as `controlled` runs `work`; a control never cancels it. Work abandoned has `stop.abort()`
        called first and is awaited through its cancellation."""
        ...

    def record_run(self, run: Mapping[str, Any]) -> None:
        """Insert or update the run row of `run`, a run as `Run.model_dump(mode="json")` gives it."""
        ...

    def record_story(self, story: Mapping[str, Any]) -> None:
        """Insert or update the story row of `story`, a story as `StoryRun.model_dump(mode="json")` gives it."""
        ...

    def record_subtask_row(self, story_id: str, subtask: Mapping[str, Any]) -> None:
        """Insert or update the subtask row of `subtask` under `story_id`, as `SubtaskRun.model_dump(mode="json")`
        gives it."""
        ...

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, Any]) -> None:
        """Insert or update the attempt row of `attempt`, keyed by its `n`, as `Attempt.model_dump(mode="json")` gives
        it."""
        ...

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, Any],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record one notice event of `kind` (`warning`, `governor_limit` or `step_cost`) with `payload` at the given
        coordinates, and no row of the run's tree. Any other `kind` raises `ValueError` with nothing written."""
        ...

    def latest_checkpoint(self, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run of the hold the calling context writes into, of
        reason `turn` only with `turn_only`, or `None`."""
        ...

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        """Queue `body` for `card_id` under `key` in the held run's project, once."""
        ...

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Record that the comment `key` is on the board as `comment_id`."""
        ...

    def record_comment_failure(self, key: str) -> int:
        """Count one failed post of `key` and answer the new count, 0 for an unknown key."""
        ...
