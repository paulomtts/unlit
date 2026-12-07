from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


class PlanRecordService:
    """Records a milestone run's plan, through `RunRecords`, before its walk starts."""

    def __init__(self, records: RunRecords) -> None:
        self._records = records

    def record_plan(
        self, levels: Sequence[Sequence[PlannedStory]], *, root: Path, branch_prefix: str,
    ) -> dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]:
        """Record every planned story, then each of its remaining subtasks, `pending`, level by level in order.

        A story's row carries its title, level and tip branch. A subtask's row carries its branch under
        `branch_prefix`, the base the story's plan gives it and its worktree under `root`. Answers the very rows
        recorded, keyed by story id and, within a story, by subtask id, in the order written. A relative `root` raises
        `ValueError` and records nothing.
        """
        if not root.is_absolute():
            raise ValueError(f"record_plan needs an absolute root, got {root!r}")
        rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]] = {}
        for level in levels:
            for planned in level:
                story_row = StoryRun(
                    card_id=planned.story.id,
                    title=planned.story.title,
                    level=planned.level,
                    status="pending",
                    tip_branch=planned.tip,
                )
                self._records.record_story(story_row)
                subtask_rows: dict[str, SubtaskRun] = {}
                for subtask in remaining_subtasks(planned.story):
                    branch = subtask_branch(branch_prefix, subtask)
                    row = SubtaskRun(
                        card_id=subtask.id,
                        branch=branch,
                        base_branch=planned.bases[subtask.id],
                        status="pending",
                        worktree_path=worktree_for(root, branch),
                    )
                    self._records.record_subtask(planned.story.id, row)
                    subtask_rows[subtask.id] = row
                rows[planned.story.id] = (story_row, subtask_rows)
        return rows
