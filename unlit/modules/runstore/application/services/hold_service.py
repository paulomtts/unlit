from unlit.modules.runstore.application.logic.holders import holder_entry, saved_entry
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.application.services.repo_read_service import RepoFolderService
from unlit.modules.runstore.contract import (
    AdoptRun,
    ApplyControls,
    ApplyControlsAsync,
    EnqueueComment,
    HandOffRun,
    HoldRun,
    MarkCommentPosted,
    RecordAttempt,
    RecordCommentFailure,
    RecordNotice,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseHandedOff,
    ReleaseRun,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowTakeover,
    SwapClaims,
)
from unlit.modules.runstore.domain.published import HolderEntry, SavedEntry


class HoldService(RepoFolderService[RunHolds]):
    """The runs this process holds, each named by a repository located first (`RepoDirError` when it is no folder)."""

    def hold(self, cmd: HoldRun) -> str:
        """The token of the hold taken; the hold's refusals propagate."""
        return self._reader.hold(self._root(cmd.repo_dir), cmd.run_id, cmd.claims)

    def adopt(self, cmd: AdoptRun) -> None:
        """Adopt the command's lease; `LeaseLostError` propagates."""
        self._reader.adopt(self._root(cmd.repo_dir), cmd.run_id, cmd.token)

    def release(self, cmd: ReleaseRun) -> None:
        """End the command's hold."""
        self._reader.release(cmd.token, failed=cmd.failed)

    def hand_off(self, cmd: HandOffRun) -> None:
        """Hand the command's hold off."""
        self._reader.hand_off(cmd.token)

    def reclaim(self, cmd: SwapClaims) -> None:
        """Make the command's hold's claims the command's keys; the port's refusals propagate."""
        self._reader.reclaim(cmd.token, cmd.claims)

    def took_over(self, cmd: ShowTakeover) -> HolderEntry | None:
        """The holder the command's hold displaced, or `None`."""
        row = self._reader.took_over(cmd.token)
        return None if row is None else holder_entry(row)

    def set_holder(self, cmd: SetLeaseHolder) -> None:
        """Name the command's pid as its lease's holder."""
        self._reader.set_holder(self._root(cmd.repo_dir), cmd.run_id, cmd.token, cmd.pid)

    def release_handed_off(self, cmd: ReleaseHandedOff) -> None:
        """Release the command's handed-off lease."""
        self._reader.release_handed_off(self._root(cmd.repo_dir), cmd.run_id, cmd.token)

    def controlled(self, cmd: ApplyControls) -> object:
        """The command's work's value, its controls applied."""
        return self._reader.controlled(cmd.token, cmd.work, cmd.stop)

    async def controlled_async(self, cmd: ApplyControlsAsync) -> object:
        """The command's awaited work's value, its controls applied."""
        return await self._reader.controlled_async(cmd.token, cmd.work, cmd.stop)

    def record_run(self, cmd: RecordRun) -> None:
        """Write the command's run row."""
        self._reader.record_run(cmd.run)

    def record_story(self, cmd: RecordStory) -> None:
        """Write the command's story row."""
        self._reader.record_story(cmd.story)

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> None:
        """Write the command's subtask row."""
        self._reader.record_subtask_row(cmd.story_id, cmd.subtask)

    def record_attempt(self, cmd: RecordAttempt) -> None:
        """Write the command's attempt row."""
        self._reader.record_attempt(cmd.story_id, cmd.card_id, cmd.phase_name, cmd.attempt)

    def record_notice(self, cmd: RecordNotice) -> None:
        """Record the command's notice in the held run."""
        self._reader.record_notice(
            cmd.kind, cmd.payload, story_id=cmd.story_id, card_id=cmd.card_id, phase=cmd.phase, attempt=cmd.attempt
        )

    def latest_checkpoint(self, cmd: ShowCheckpoint) -> SavedEntry | None:
        """The held run's checkpoint the command asks for, or `None`."""
        row = self._reader.latest_checkpoint(cmd.card_id, turn_only=cmd.turn_only)
        return None if row is None else saved_entry(row)

    def enqueue_comment(self, cmd: EnqueueComment) -> None:
        """Queue the command's comment in the held run."""
        self._reader.enqueue_comment(run_id=cmd.run_id, card_id=cmd.card_id, key=cmd.key, body=cmd.body, now=cmd.now)

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> None:
        """Mark the command's comment posted."""
        self._reader.mark_comment_posted(cmd.key, cmd.comment_id, cmd.now)

    def record_comment_failure(self, cmd: RecordCommentFailure) -> int:
        """Count one failed post of the command's comment; the new count."""
        return self._reader.record_comment_failure(cmd.key)
