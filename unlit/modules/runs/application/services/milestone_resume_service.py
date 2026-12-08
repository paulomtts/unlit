from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.checkpoint_digest import refuse_changed_workflow
from unlit.modules.runs.application.logic.continuable_checkpoint import pending_phase
from unlit.modules.runs.application.logic.resumable_run import resumable_run
from unlit.modules.runs.application.logic.resume_selection import orphan_attempts
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import REOPENED_STATUSES, OpenCard, RunCheckpoint


class MilestoneResumeService:
    """Reads the records of a milestone run a resume continues, and reopens the rows an interrupted run left, through
    `RunRecords`."""

    def __init__(self, records: RunRecords) -> None:
        self._records = records

    def resumable_milestone_run(self, run_id: str, root: Path) -> Run:
        """The recorded run `run_id` of the repository at `root`, when a milestone resume may continue it.

        Raises what `resumable_run` raises for the run the records hold: `UnknownRunError` when they hold none (a run of
        another repository's project among them), else `NotResumableError` for a run of another workflow, a canceled
        or a finished run. Writes nothing.
        """
        return resumable_run(self._records.load_run(run_id), run_id, root)

    def resume_point(
        self, run_id: str, card_id: str, workflow: str, digest: str, relaunch: str = "unlit run --milestone",
    ) -> RunCheckpoint | None:
        """The checkpoint the resume of the run `run_id` continues `card_id` from, `None` to start it fresh, or a
        refusal.

        Only the checkpoints of the run `run_id` count. No checkpoint, or a newest one saved `done`, is `None`, whatever
        its digest. Any other newest checkpoint is judged against `digest`, the current digest of `workflow`, and
        refused with `CheckpointMismatchError`, naming `relaunch`, on a mismatch. One that holds a turn is the answer; one that does not is
        rewound to the card's newest `turn` checkpoint in the same run, judged the same way, or `None` when there is
        none. Reads only, and needs no hold.
        """
        newest = self._records.run_checkpoint(run_id, card_id)
        if newest is None or newest.reason == "done":
            return None
        refuse_changed_workflow(newest, workflow, digest, relaunch)
        if pending_phase(newest.agent) is not None:
            return newest
        turn = self._records.run_checkpoint(run_id, card_id, turn_only=True)
        if turn is None:
            return None
        refuse_changed_workflow(turn, workflow, digest, relaunch)
        return turn

    def resume_checkpoints(
        self, run_id: str, cards: Sequence[OpenCard], digests: Mapping[str, str],
        relaunch: str = "unlit run --milestone",
    ) -> dict[str, RunCheckpoint]:
        """`resume_point` in the run `run_id` of every card of `cards`, in order, keyed by card id, only where there is
        one.

        `digests` maps a workflow's name to its current digest. A card whose workflow has no digest raises
        `ValueError` before any read. Reads only, and needs no hold: the first refusal, in card order, is raised and
        nothing is written.
        """
        cards = list(cards)
        for card in cards:
            if card.workflow not in digests:
                raise ValueError(f"no digest given for workflow {card.workflow!r}")
        found: dict[str, RunCheckpoint] = {}
        for card in cards:
            point = self.resume_point(run_id, card.card_id, card.workflow, digests[card.workflow], relaunch)
            if point is not None:
                found[card.card_id] = point
        return found

    def reopen_rows(self, run: Run, open_card_ids: Collection[str]) -> None:
        """Record every orphan attempt of `run` `harness_error`, and every open row `started` again, in tree order.

        For each subtask of each story: each attempt recorded `started` is recorded again as `harness_error` under its
        phase; then, when the subtask's card is in `open_card_ids` and its status is one of `REOPENED_STATUSES`, the
        subtask is recorded again as `started`, its phases untouched. `run` itself is not changed.
        """
        for story in run.stories:
            for subtask in story.subtasks:
                for phase, attempt in orphan_attempts(subtask):
                    self._records.record_attempt(
                        story.card_id, subtask.card_id, phase.name, attempt.model_copy(update={"status": "harness_error"}),
                    )
                if subtask.card_id in open_card_ids and subtask.status in REOPENED_STATUSES:
                    self._records.record_subtask(story.card_id, subtask.model_copy(update={"status": "started"}))
