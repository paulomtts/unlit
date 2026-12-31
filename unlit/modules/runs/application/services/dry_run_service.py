from collections.abc import Callable
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.already_done_entries import already_done_entries
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.logic.find_story import find_story
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.published import CardNode


class DryRunService:
    """Previews a fresh milestone, story or board run. It reads the board through `RunsBoard` and a done blocker's local
    branch through `WorkflowSteps.ref_exists`, by way of the two services it is given, and for a board preview the
    milestones whose own run is live as `BoardPreflightService.read` reads them, and nothing else: it writes nothing,
    takes no claim or lease, reads no clock but the one that live read makes, and refreshes no git. Construction does
    nothing."""

    def __init__(self, board: RunsBoard, census: StoryCensusService, board_preflight: BoardPreflightService) -> None:
        self._board = board
        self._census = census
        self._board_preflight = board_preflight

    def milestone(
        self, milestone: str, *, root: Path, base_branch: str, branch_prefix: str, max_concurrent: int,
    ) -> dict[str, Any]:
        """The preview of a fresh run of the milestone `milestone` names (its id, its title or a piece of its title):
        `dry_run_payload` of its census under `branch_prefix`, from `base_branch`, at `max_concurrent` lanes.

        In this order, an earlier refusal winning: `ValueError` for a `max_concurrent` below 1, then for a relative
        `root`, both before the board is read; `BoardError` from the roots, read once; `MilestoneNotFoundError`;
        `BoardError` from the milestone's tree, read once; `CensusOrderError` for a sibling cycle;
        `DependencyCycleError` for a blocker cycle; `CardShapeError` when any story of the milestone is misshapen, every
        problem of the milestone in the one message; `StoryBlockedError` for a story it would run whose blocker outside
        the milestone is open, as `assert_no_open_outside_blockers` judges it. Git is never asked.
        """
        if max_concurrent < 1:
            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        roots = self._board.roots(repo_dir=root)
        found = find_milestone(roots, milestone)
        tree = self._board.tree(found.id, repo_dir=root)
        census = flatten_milestone(tree)
        payload = dry_run_payload(
            census.stories, repo_dir=root, branch_prefix=branch_prefix, base_branch=base_branch,
            max_concurrent=max_concurrent,
        )
        assert_card_shape(tree)
        assert_no_open_outside_blockers(roots, tree, census.stories)
        return payload

    def story(self, story: str, *, root: Path, base_branch: str, branch_prefix: str) -> dict[str, Any]:
        """The preview of a fresh run of the one story `story` names: `{"max_concurrent": 1, "levels", "already_done",
        "integrate": None}`, keys in that order.

        `levels` is `compute_dry_run_plan`'s at one lane over the story run's census, so the story alone, rooted where
        the story run would root it; a done blocker it stacks on has no row. `already_done` lists the story's own
        entries only. In this order, an earlier refusal winning: `ValueError` for a relative `root`, before the board
        is read; `BoardError` from the roots, read once; `StoryNotFoundError`; `BoardError` from the milestone's tree,
        read once; then what `StoryCensusService.story_census` raises (`CensusOrderError`, `DependencyCycleError`,
        `CardShapeError` for the story alone, `StoryBlockedError` for an open blocker before any git, a
        `WorkflowStepError` of a lookup, `StoryBlockedError` for a stale blocker whose tip is not a local branch),
        then what `StoryCensusService.without_landed` raises. A preview fetches nothing: it judges whether a blocker's
        work is already in the cut against the refs as they are, where a real run judges them after its refresh.
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        roots = self._board.roots(repo_dir=root)
        match = find_story(roots, story)
        tree = self._board.tree(match.milestone.id, repo_dir=root)
        plan = self._census.without_landed(
            self._census.story_census(tree, match.story, roots, root=root, branch_prefix=branch_prefix),
            root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
        preview = compute_dry_run_plan(
            plan.stories, repo_dir=root, branch_prefix=branch_prefix, base_branch=base_branch, max_concurrent=1,
        )
        return {
            "max_concurrent": 1,
            "levels": preview.levels,
            "already_done": already_done_entries([each for each in plan.stories if each.id == match.story.id]),
            "integrate": None,
        }

    def board(
        self, *, root: Path, base_branch: str, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int,
    ) -> dict[str, Any]:
        """The preview of a fresh board run: `{"board": True, "max_concurrent", "levels"}`, keys in that order.

        `levels` holds one `{"level": i, "milestones": [...]}` per level of the open milestones; each milestone is
        `{"milestone_id", "title", "branch_prefix", "base_branch", "plan"}`, `plan` its own `dry_run_payload` under its
        prefix from its base. A done milestone drops out unless it has a live run of its own or its last run failed and
        an open milestone waits for it. It raises what
        `BoardPreflightService.read` raises, and holds no `ok` and no `run_id`.
        """
        pre = self._board_preflight.read(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        return {
            "board": True,
            "max_concurrent": max_concurrent,
            "levels": [
                {
                    "level": index,
                    "milestones": [
                        {
                            "milestone_id": card.id,
                            "title": card.title,
                            "branch_prefix": pre.prefixes[card.id],
                            "base_branch": pre.bases[card.id],
                            "plan": dry_run_payload(
                                flatten_milestone(card).stories, repo_dir=root, branch_prefix=pre.prefixes[card.id],
                                base_branch=pre.bases[card.id], max_concurrent=max_concurrent,
                            ),
                        }
                        for card in level
                    ],
                }
                for index, level in enumerate(pre.levels)
            ],
        }
