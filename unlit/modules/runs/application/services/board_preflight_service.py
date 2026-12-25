from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.board_claims import board_claims
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.milestone_bases import bases_lookups, milestone_bases
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


class BoardPreflightService:
    """Stage 1 of a board run: every read and refusal it makes before anything is started or written. Reads the board
    through `RunsBoard`, each needed blocker's integrate branch through `WorkflowSteps.ref_exists` and the claims through
    `RunRecords`, with time from `Clock`; it writes nothing through any of them and refreshes nothing. `read` is the same
    stage without the claim check, for a preview."""

    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps, clock: Clock) -> None:
        self._records = records
        self._board = board
        self._steps = steps
        self._clock = clock

    def preflight(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
    ) -> BoardPreflight:
        """What stage 1 of a board run of the repository at `root`, an absolute path, read and decided: `read`, then the
        claim check.

        In this order, an earlier refusal winning and each leaving nothing written, no git refresh and the clock unread:
        `ValueError` for a `max_concurrent` below 1, for a `base_branch` that is `None` or empty, and for a relative
        `root`, all before the board is read; `BoardError` from the board, read once; `DependencyCycleError` for a cycle
        among the open milestones; whatever `branch_prefix_of` raises, it being asked once for each open milestone in
        level order and then for each of their direct blocker roots, every one asked before any is checked; then
        `ValueError` for a missing, blank or shared prefix among them; a `WorkflowStepError` of a lookup, each
        unlanded, not open direct blocker's integrate branch being looked up once, as `ref_exists(root,
        "refs/heads/<branch>")`, before any milestone's blockers are judged; `MilestoneBlockersError` for the first
        open milestone left with two or more blockers to stack on; `CardShapeError`, with `assert_card_shape`'s text,
        for the first open milestone in level order whose stories are misshapen, or `CensusOrderError` for a cycle
        among a judged story's subtasks, a milestone that is not open never being judged; `StoryBlockedError` for the
        first open milestone in level order with a story it would run whose blocker elsewhere on the board is open, as
        `assert_no_open_outside_blockers` judges it, the open milestones it waits for through `blocked_by`, directly or
        through other open milestones, never judged; then, only when a milestone is open, `ClaimedError`, the clock
        read once, when another run's live lease holds one of the open milestones' claim keys, asked in level order,
        unless that run adopts the milestone, as below.

        The claims are asked once over every open milestone's keys in level order; when none is held that is the only
        read. When one is held, the first open milestone in level order whose own keys hold it is judged: the holder's
        run, read through `RunRecords.load_run`, is that milestone's own milestone run (its `milestone_id` is the
        milestone and it has no story) and no other run's live lease holds any of the milestone's own keys, then the
        milestone is adopted and the claims are asked again over the keys of the open milestones after it in level
        order, a key it shares with a later milestone being judged for that later one. Any other holder is
        `ClaimedError` with that holder, the clock read once: a card run, a story run, another milestone's run, or the
        adopted run itself when it holds a key of a later milestone. With nothing adopted before it, the refusal names
        the holder of the first held key over every open milestone's keys in level order.

        `milestones` holds the open milestones in level order and `levels` their levels; `prefixes` theirs, then their
        direct blocker roots'; `bases` is keyed in board order; `levels_payload` holds one `{"level": i, "milestones":
        [ids]}` per level; `adopted` maps each adopted milestone, in level order, to the id of the run that holds its
        keys. With nothing open every collection is empty and the claims are not asked.
        """
        pre = self.read(root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent)
        adopted = self._adopted(pre)
        return replace(pre, adopted=adopted) if adopted else pre

    def _adopted(self, pre: BoardPreflight) -> dict[str, str]:
        adopted: dict[str, str] = {}
        rest = list(pre.milestones)
        while rest:
            holder = self._records.live_claim(board_claims(rest, pre.prefixes), excluding=None)
            if holder is None:
                return adopted
            own = {card.id: milestone_claims(card.id, flatten_milestone(card).stories, pre.prefixes[card.id]) for card in rest}
            index = next(at for at, card in enumerate(rest) if holder.key in own[card.id])
            card = rest[index]
            if not self._runs_milestone(holder.run_id, card.id):
                raise ClaimedError(holder, self._clock.now())
            other = self._records.live_claim(own[card.id], excluding=holder.run_id)
            if other is not None:
                raise ClaimedError(other, self._clock.now())
            adopted[card.id] = holder.run_id
            rest = rest[index + 1:]
        return adopted

    def _runs_milestone(self, run_id: str, milestone_id: str) -> bool:
        run = self._records.load_run(run_id)
        return run is not None and run.milestone_id == milestone_id and run.config.story_id is None

    def read(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
    ) -> BoardPreflight:
        """Everything `preflight` reads, refuses and answers, in the same order, except the claim check.

        `RunRecords` and the clock are never read, and nothing is written through any port: the board is read once,
        and each unlanded, not open direct blocker's integrate branch is looked up once, as `ref_exists(root,
        "refs/heads/<branch>")`. The refusals are `preflight`'s up to `StoryBlockedError`, with the same texts, and the
        answer is the `BoardPreflight` `preflight` answers for the same board when no claim is held.
        """
        if max_concurrent < 1:
            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
        if not base_branch:
            raise ValueError("a board run needs a base branch")
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        all_roots = self._board.roots(repo_dir=root)
        levels = board_levels(all_roots)
        milestones = [card for level in levels for card in level]
        prefixes = board_prefixes([(card.id, branch_prefix_of(card)) for card in prefix_cards(milestones, all_roots)])
        lookups = bases_lookups(all_roots, prefixes)
        local = {branch for branch in lookups if self._steps.ref_exists(root, f"refs/heads/{branch}")}
        bases = milestone_bases(all_roots, prefixes, local, base_branch)
        for card in milestones:
            assert_card_shape(card)
        for card in milestones:
            assert_no_open_outside_blockers(
                all_roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card, milestones),
            )
        return BoardPreflight(
            root=root,
            base_branch=base_branch,
            max_concurrent=max_concurrent,
            levels=levels,
            milestones=milestones,
            prefixes=prefixes,
            bases=bases,
            levels_payload=[
                {"level": index, "milestones": [card.id for card in level]} for index, level in enumerate(levels)
            ],
        )


def _waited_for(card: CardNode, milestones: list[CardNode]) -> set[str]:
    by_id = {milestone.id: milestone for milestone in milestones}
    waited: set[str] = set()
    pending = list(card.blocked_by)
    while pending:
        blocker = pending.pop()
        if blocker in by_id and blocker not in waited:
            waited.add(blocker)
            pending.extend(by_id[blocker].blocked_by)
    return waited
