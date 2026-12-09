from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.card_status import is_landed
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.domain.errors import CardShapeError, ClaimedError, ClosedCardError, ParentlessCardError
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


class CardPreflightService:
    """Stage 1 of a card run: every read and refusal it makes before anything is written, then the records it would
    write. Reads the board through `RunsBoard`, the claims through `RunRecords` and the card's branch through
    `CardBranchService`, with time from `Clock`; it writes nothing."""

    def __init__(self, records: RunRecords, board: RunsBoard, clock: Clock, branches: CardBranchService) -> None:
        self._records = records
        self._board = board
        self._clock = clock
        self._branches = branches

    def preflight(
        self,
        card_id: str,
        *,
        root: Path,
        branch_prefix: str,
        base_branch: str = "master",
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> CardPreflight:
        """What stage 1 of a run of the card `card_id` read and decided, in the repository at `root`, an absolute path.

        In this order, an earlier refusal winning and each leaving nothing written and the clock unread: `ValueError`
        for a relative `root`, the board not asked; `BoardError` for a card the board does not show;
        `ParentlessCardError` for a card with no parent card, the parent not read; `ClosedCardError` for a card the board
        shows `merged`, `canceled` or `archived` (a `done` card runs again), the parent not read; `BoardError` for a
        parent the board does not show; `CardShapeError` for a story, a card whose parent has no parent card, the
        parent's parent not read; `BoardError` for a parent's parent the board does not show; `CardShapeError` for a card
        below a subtask, one whose parent's parent has a parent card; then `ClaimedError`, the clock read once, when any
        run's live lease claims the card; then what `CardBranchService.refuse_misfit` raises for the card's task branch
        and `base_branch`. The shape is judged on parent links alone: no card's status and no child of the card is read
        for it.

        A run it does not refuse reads the board three times, each in `root`: the card, its parent and its parent's
        parent. It then reads the clock once for the run's id, minted from the card's id, and answers the card's task branch
        `<branch_prefix>/task-<stem>`, its worktree under `root`, the claim `card:<card_id>`, and three `started`
        records: the run (`workflow` `task`, no milestone, its config the given suite, opt-out, launcher (`direct`
        when `None`), warning, harness timeouts, limit wait, checker (`None` when `checks` is not given) and task edits
        (a `dict` equal to `task_edits`, `None` when it is not given), every other knob its default), the parent's story
        row at level 0 whose tip is the card's branch, and the card's subtask row on that branch, from `base_branch`, in
        that worktree.
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        card = self._board.show(card_id, repo_dir=root)
        if not card.parent_id:
            raise ParentlessCardError(
                f"card {card.id} ({card.title!r}) has no parent card; `run --card` drives a subtask of a story, and the"
                " story is what every run record is keyed by"
            )
        if is_landed(card.status):
            raise ClosedCardError(
                f"card {card.id} is {card.status}, so `run --card` does not run it; set its status to todo to run it"
                " again"
            )
        parent = self._board.show(card.parent_id, repo_dir=root)
        if not parent.parent_id:
            raise CardShapeError(
                f'card shape: card "{card.title}" ({card.id}) is a story of milestone "{parent.title}" ({parent.id}), not a'
                " subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a"
                " story for a parent"
            )
        grandparent = self._board.show(parent.parent_id, repo_dir=root)
        if grandparent.parent_id:
            raise CardShapeError(
                f'card shape: card "{card.title}" ({card.id}) sits under subtask "{parent.title}" ({parent.id})'
                " — `run --card` drives a subtask of a story; move the card under a story and run again"
            )
        branch = task_branch(branch_prefix, card)
        worktree = worktree_for(root, branch)
        claims = [card_claim(card.id)]
        holder = self._records.live_claim(claims, excluding=None)
        if holder is not None:
            raise ClaimedError(holder, self._clock.now())
        self._branches.refuse_misfit(root, branch=branch, base_branch=base_branch, worktree=worktree)
        started_at = self._clock.now()
        run_id = mint_run_id(card.id, started_at)
        return CardPreflight(
            root=root,
            card=card,
            parent=parent,
            branch=branch,
            worktree=worktree,
            base_branch=base_branch,
            claims=claims,
            run_id=run_id,
            run_record=Run(
                id=run_id,
                workflow=CARD_WORKFLOW,
                repo_dir=root,
                base_branch=base_branch,
                branch_prefix=branch_prefix,
                status="started",
                started_at=started_at,
                config=RunConfig(
                    verify=list(commands),
                    allow_no_verification=allow_no_verification,
                    launcher="direct" if launcher is None else launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=dict(harness_timeouts or {}),
                    max_limit_wait_hours=max_limit_wait_hours,
                    check=checks,
                    task_edits=None if task_edits is None else dict(task_edits),
                ),
            ),
            story=StoryRun(card_id=parent.id, title=parent.title, level=0, status="started", tip_branch=branch),
            subtask=SubtaskRun(
                card_id=card.id, branch=branch, base_branch=base_branch, status="started", worktree_path=worktree,
            ),
        )
