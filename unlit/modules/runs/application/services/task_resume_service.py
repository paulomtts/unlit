from collections.abc import Callable, Mapping, Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.card_outcome_comment import card_outcome_comment
from unlit.modules.runs.application.logic.card_run_status import card_run_status
from unlit.modules.runs.application.logic.card_status import is_finished, is_landed
from unlit.modules.runs.application.logic.check_cap import check_cap
from unlit.modules.runs.application.logic.checkpoint_resume_phase import checkpoint_resume_phase
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.continuable_checkpoint import pending_phase
from unlit.modules.runs.application.logic.kept_suite import keeps_no_gate, kept_suite
from unlit.modules.runs.application.logic.relaunch_command import no_suite_advice, relaunch_command
from unlit.modules.runs.application.logic.resume_refusals import refuse_ended_task_run
from unlit.modules.runs.application.logic.resume_selection import orphan_attempts, select_resumable
from unlit.modules.runs.application.logic.suite_warnings import kept_suite_warnings
from unlit.modules.runs.application.logic.task_resume_payload import task_resume_payload
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.card_run_service import DriverFactory
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
)
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


class TaskResumeService:
    """The resume of a `task` run: its one in-flight or escalated subtask continued from its checkpoint, under the
    run's own lease. `workflow_digests` answers, for a cap (`None` for a run with no checker) and a run's task edits
    (`None` for a run with no declaration), each workflow's digest by name, and raises `InvalidWorkflowError` for
    edits the workflow refuses. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        drivers: DriverFactory,
        comments: CommentOutboxService,
        clock: Clock,
        workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]],
    ) -> None:
        self._records = records
        self._board = board
        self._drivers = drivers
        self._comments = comments
        self._clock = clock
        self._workflow_digests = workflow_digests

    def resume(self, run: Run, *, root: Path, commands: Sequence[str] = ()) -> dict[str, Any]:
        """Continue the one subtask of `run` that `select_resumable` picks, in the repository at `root`, and answer its
        `task_resume_payload`.

        `run` is the record the resume runs with: its config drives the walk (its suite and opt-out) and is written
        back. `commands` is the `--verify` as passed, read only to warn when it differs from the suite the checkpoint
        keeps.

        Refused before anything is held or written, in this order: no subtask to continue, or several
        (`NotResumableError`); the board's refusal to show the card or its story (`BoardError`); a card the board now
        shows `merged`, `canceled` or `archived`, or `done` for an escalated subtask (`NotResumableError`); another
        live run claiming the card
        (`ClaimedError`). Then the run's lease is held with the card's claim: a live holder met on
        entry is `RunIsLiveError`, a claim taken since is `ClaimedError`, each chained from the records' refusal, and
        any other refusal on entry propagates. Under the hold the run is read again, and one that was canceled or finished
        meanwhile is `NotResumableError` with nothing written (a run the records no longer answer is not). A newest
        checkpoint that an escalation ended, holding no turn, gives way to the card's newest `turn` checkpoint of this
        run, when there is one, so the failed phase runs again. Then the
        card's checkpoint is judged (`checkpoint_resume_phase`) against the `task` digest of `workflow_digests` for the
        cap (`check_cap`) and the task edits of `run`: edits the workflow refuses raise `CheckpointMismatchError`
        naming the run, the workflow's problems and `unlit run --card`, chained from the refusal; that refusal and
        the judgement's propagate with nothing written.
        An escalated
        subtask whose checkpoint keeps neither suite nor opt-out is then `NotResumableError` (`no_suite_advice`), nothing
        written. Otherwise the run's leftover comments
        are posted (a board refusal is a warning), each attempt left `started` is recorded `harness_error`, the run,
        story and subtask rows are recorded `started`, the driver is built from the `started` run row, and the card is
        driven once from the checkpoint under live control. The run row then ends `canceled` on a cancel, else with
        the walk's status; the story and subtask rows end with the walk's status. The card's outcome comment
        (`card_outcome_comment`), when there is one, is then queued and posted, a board refusal being a warning. An
        exception of the drive propagates with the `started` rows left, no outcome row and no comment; the hold is
        released on every exit.

        The payload's `warnings` are the leftover posting's, then the kept-suite warning, then the drive's, then the
        outcome comment's; `took_over` is the dead holder the hold displaced, when there was one.
        """
        story, subtask = select_resumable(run)
        card = self._board.show(subtask.card_id, repo_dir=root)
        parent = self._board.show(story.card_id, repo_dir=root)
        if is_landed(card.status) or (subtask.status == "escalated" and is_finished(card.status)):
            raise NotResumableError(
                f"run {run.id} {subtask.status}, but card {card.id} is {card.status} since, so there is nothing left to"
                " continue"
            )
        discarded = orphan_attempts(subtask)
        resumed = subtask.model_copy(update={"status": "started"})
        claims = [card_claim(subtask.card_id)]
        claimed = self._records.live_claim(claims, excluding=run.id)
        if claimed is not None:
            raise ClaimedError(claimed, self._clock.now())
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(run.id, claims))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            displaced = self._records.took_over(token)
            current = self._records.load_run(run.id)
            if current is not None:
                refuse_ended_task_run(current)
            checkpoint = self._records.latest_checkpoint(subtask.card_id)
            if checkpoint is not None and checkpoint.reason == "escalated" and pending_phase(checkpoint.agent) is None:
                checkpoint = self._records.run_checkpoint(run.id, subtask.card_id, turn_only=True) or checkpoint
            task_digest = _run_digests(self._workflow_digests, run)[CARD_WORKFLOW]
            checkpoint_resume_phase(checkpoint, card_id=subtask.card_id, run_id=run.id, task_digest=task_digest)
            ungated = keeps_no_gate(checkpoint.agent)
            if subtask.status == "escalated" and ungated:
                advice = no_suite_advice(subtask.card_id, run.branch_prefix, subtask.base_branch)
                raise NotResumableError(f"run {run.id} cannot continue card {subtask.card_id}: {advice}")
            kept = kept_suite_warnings(commands, kept_suite(checkpoint.agent))
            flushed = self._comments.flush(root, run_id=run.id)
            for phase, attempt in discarded:
                self._records.record_attempt(
                    story.card_id, subtask.card_id, phase.name, attempt.model_copy(update={"status": "harness_error"}),
                )
            started = run.model_copy(update={"status": "started"})
            self._records.record_run(started)
            self._records.record_story(story.model_copy(update={"status": "started"}))
            self._records.record_subtask(story.card_id, resumed)
            driver = self._drivers(started)
            stop = StopSignal()
            drive = self._records.controlled(
                lambda: driver.drive(
                    card=card,
                    parent=parent,
                    subtask=resumed,
                    repo_dir=root,
                    commands=tuple(run.config.verify),
                    allow_no_verification=run.config.allow_no_verification,
                    stop=stop,
                    resume_from=checkpoint,
                ),
                token=token,
                stop=stop,
            )
            status = card_run_status(drive.status, stop)
            self._records.record_run(run.model_copy(update={"status": status}))
            self._records.record_story(story.model_copy(update={"status": drive.status}))
            self._records.record_subtask(story.card_id, resumed.model_copy(update={"status": drive.status}))
            comment = card_outcome_comment(
                run_id=run.id, card=card, drive=drive, stop=stop, branch=subtask.branch, token=token,
                branch_prefix=run.branch_prefix, base_branch=subtask.base_branch, gated=not ungated,
            )
            posted: list[str] = []
            if comment is not None:
                self._comments.enqueue(comment, run_id=run.id, now=self._clock.now())
                posted = self._comments.flush(root, card_ids=[card.id])
        return task_resume_payload(
            run_id=run.id,
            story_id=story.card_id,
            subtask=subtask,
            status=status,
            drive=drive,
            warnings=[*flushed, *kept, *drive.warnings, *posted],
            discarded=discarded,
            took_over=displaced,
        )


def _run_digests(
    workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]], run: Run,
) -> Mapping[str, str]:
    try:
        return workflow_digests(check_cap(run.config), run.config.task_edits)
    except InvalidWorkflowError as error:
        raise CheckpointMismatchError(
            f"the workflow run {run.id!r} recorded no longer resolves ({error}); start new work with"
            f" {relaunch_command(run)}"
        ) from error
