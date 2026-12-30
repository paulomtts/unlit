from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.blocker_prefixes import recorded_prefixes, standing_prefixes
from unlit.modules.runs.application.logic.board_claims import board_claims
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.card_status import is_landed, is_out_of_play
from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.failed_milestones import failed_milestones
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.milestone_bases import bases_lookups, closed_blockers, milestone_bases
from unlit.modules.runs.application.logic.milestone_is_open import is_closed_unlanded, milestone_is_open
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.application.logic.unusable_blockers import unusable_blockers
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.application.services.blocker_base_service import BlockerBaseService
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError, ClaimedError, MilestoneBlockersError, StoryBlockedError
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
from unlit.modules.runs.domain.published import CardNode


class BoardPreflightService:
    """Stage 1 of a board run: every read and refusal it makes before anything is started or written. Reads the board
    through `RunsBoard`, each needed blocker's integrate branch through `WorkflowSteps.ref_exists` and the claims through
    `RunRecords` and the milestones' own runs through `MilestoneStatuses.own_milestone_runs`, with time from
    `Clock`; it writes nothing through any of them and refreshes nothing. `read` is the same stage without the claim
    check, for a preview. `reread` runs the reads again for a board run that is going; it too writes nothing through any
    port.

    The live read, `own_milestone_runs`, is made once per call, right after the board, and only when the board holds a
    root that `is_closed_unlanded`, a blocker of an open one that is neither open nor landed, or a re-read is given a
    plan with `finished` milestones; it may read the store's clock to judge the leases. Every decision of these calls
    on whether a milestone is open (its levels, its blockers' bases, the claim check and the adoption) takes
    `milestone_is_open` with `also_open` the milestones that read shows live and those of `failed_milestones`, none
    when it is not made: a milestone with a live run of its own is open unless it is `merged`, `canceled` or
    `archived`, even with every card finished, and so is one with every card finished whose newest own run ended other
    than `done`, while an open milestone waits for it. A closed blocker of `unusable_blockers` refuses its dependent
    with `MilestoneBlockersError`. So does one with an own run whose integrate branch exists and is no base by
    `BlockerBaseService.base`, asked once per such blocker and call, and never for a blocker no open milestone needs
    or one with cards in play whose run failed. Nothing about a blocker's own runs refuses a milestone that has a live
    run of its own, and a blocker no open milestone names refuses nothing.

    An open milestone's prefix is the one `branch_prefix_of` gives it, except that a milestone open only because its last
    run failed has the prefix that run recorded, `branch_prefix_of` not being asked for it. A direct blocker that is
    neither open nor landed and has an own run stands under the prefix its newest one recorded, or under the prefix
    `standing_prefixes` keeps for it; one with no own run stands under its derived prefix. Its integrate branch is looked
    up under each of the two that differ. When none of them exists and its newest own run did not fail, its dependent is
    refused with `MilestoneBlockersError`, as `milestone_bases` words it; one with no own run counts as landed then."""

    def __init__(
        self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps, clock: Clock, statuses: MilestoneStatuses,
        bases: BlockerBaseService,
    ) -> None:
        self._records = records
        self._board = board
        self._steps = steps
        self._clock = clock
        self._statuses = statuses
        self._bases = bases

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

        In this order, an earlier refusal winning and each leaving nothing written, no git refresh and the clock read by
        nothing but the live read: `ValueError` for a `max_concurrent` below 1, for a `base_branch` that is `None` or
        empty, and for a relative `root`, all before the board is read; `BoardError` from the board, read once;
        whatever the live read raises, when it is made; `DependencyCycleError` for a cycle
        among the open milestones; whatever `branch_prefix_of` raises, it being asked once for each open milestone in
        level order and then for each of their direct blocker roots, a milestone whose last run failed excepted, every one
        asked before any is checked; then
        `ValueError` for a missing, blank or shared prefix among them; a `WorkflowStepError` of a lookup, each
        unlanded, not open direct blocker's integrate branches being looked up once each, as `ref_exists(root,
        "refs/heads/<branch>")`, before any milestone's blockers are judged; `MilestoneBlockersError` for the first
        open milestone left with two or more blockers to stack on, with an unusable blocker, or with a built one whose branch is gone;
        `CardShapeError`, with `assert_card_shape`'s text,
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
        the holder of the first held key over every open milestone's keys in level order. Once no key is held, each open
        milestone with a live run of its own that holds none of its keys is adopted too, with its newest live run.

        `milestones` holds the open milestones in level order and `levels` their levels; `prefixes` theirs, then their
        direct blocker roots'; `bases` is keyed in board order; `levels_payload` holds one `{"level": i, "milestones":
        [ids]}` per level; `adopted` maps each adopted milestone, in level order, to the id of the run that holds its
        keys. With nothing open every collection is empty and the claims are not asked.
        """
        pre, own = self._read(root, base_branch, branch_prefix_of, max_concurrent)
        adopted = self._adopted(pre.milestones, pre.prefixes, own.live())
        return replace(pre, adopted=adopted) if adopted else pre

    def reread(
        self,
        pre: BoardPreflight,
        *,
        branch_prefix_of: Callable[[CardNode], str],
        started: Collection[str],
    ) -> BoardReread:
        """The board plan of the board run `pre` describes, read again from the board as it is now.

        A kept milestone is an id of `started` that is a key of `pre.prefixes`; every other open milestone is fresh,
        an id of `started` not in `pre.prefixes` having no effect. `root`, `base_branch` and `max_concurrent` are
        `pre`'s, not checked again. The board is read once and its open milestones not set aside are the plan's, in
        level order, as `read` gives them, a level left empty dropped: one added since is in, one canceled, archived or
        closed since is out, kept or not.

        A kept milestone keeps its prefix from `pre.prefixes`, `branch_prefix_of` never being asked for it nor for a
        started blocker root in `pre.prefixes`; it keeps its base from `pre.bases`; it is never judged for its
        blockers, its shape, its stories' outside blockers or its claims, and a blocker it gained since is neither
        asked a prefix nor looked up. It stays a blocker a fresh dependent stacks on, as `<its prefix>-integrate`.
        `branch_prefix_of` is asked once for each other card of `prefix_cards`, in order, every one before any is
        checked. Each fresh milestone is judged as `preflight` judges an open one, with its refusals in its order and
        texts, and a fresh dependent of a `merged` blocker stacks on `base_branch`. The adoption check runs over the
        fresh milestones not set aside before it, in level order, the claims never asked when none is left, a fresh one
        with a live run of its own that holds none of its keys being adopted with that run; `plan.adopted` holds, in
        level order, each kept milestone of `pre.adopted` with its run and each fresh milestone adopted now, then each
        other id of `started` that is in `pre.adopted`, with its run. The own milestone runs are read afresh, as the
        class says, so a milestone whose own run went live since joins the plan, and one whose run ended since leaves it
        unless its cards keep it open or, when it is not in `started`, `failed_milestones` names it. A blocker that is not
        open stands as the class says, kept or not, whatever its prefix in `pre.prefixes`; a dependent of one whose newest own run is
        the run `pre.adopted` maps a started milestone to is not refused for it, and stacks on `base_branch`
        when its branch is missing: the board run judges that blocker by how the wait ended.

        A milestone of `pre.finished` that has a live run of its own is in `again`, unless it is landed; one that is not
        landed and that `unusable_blockers` names, open or not, refuses its dependents.

        `BoardError` from the board, a failure of the live read, `DependencyCycleError` for a cycle among the open
        milestones and a lookup's `WorkflowStepError` raise, as `preflight` raises them. Any other refusal sets its fresh milestone aside:
        `set_aside` maps it, in level order, to `"<error type name>: <message>"` of the first refusal `preflight` would
        raise for it alone (an `Exception` `branch_prefix_of` raised, a prefix checked against the kept cards' and then
        the earlier cards', which keep theirs, or `ClaimedError` with the clock read once), and `plan.milestones`,
        `plan.bases` and `plan.adopted` leave it out. It keeps a good prefix in `plan.prefixes` and stays a blocker: a
        dependent keeps its `blocked_by` and stacks on `<its prefix>-integrate`; a dependent of a card whose prefix is
        refused is set aside. Nothing is written through any port, the clock is read only as the live read and the claim
        check read it, and no git runs but one lookup of each integrate branch of an unlanded, not open blocker a fresh
        milestone needs, and what `BlockerBaseService.base` runs. What it warns of is in `warnings`.
        """
        kept = {card_id for card_id in started if card_id in pre.prefixes}
        roots = self._board.roots(repo_dir=pre.root)
        own = self._own_runs(roots, pre.root, pre.finished)
        live = own.live()
        waited = {card_id: run_id for card_id, run_id in pre.adopted.items() if card_id in started}
        unusable = unusable_blockers(roots, own, waited, pre.finished)
        again = failed_milestones(roots, own, started)
        also_open = {*live, *again}
        levels = board_levels(roots, also_open=also_open)
        milestones = [card for level in levels for card in level]
        cards = prefix_cards(_unblocked(milestones, kept), roots)
        derived, failed = _prefixes(cards, pre.prefixes, kept, _recorded_first(again, branch_prefix_of))
        recorded = recorded_prefixes(cards, derived, own, also_open=also_open)
        reasons = {card.id: failed[card.id] for card in milestones if card.id in failed}
        by_id = {card.id: card for card in _unblocked(roots, kept)}
        alone = {card.id: _alone(card, by_id) for card in milestones if card.id not in kept and card.id not in reasons}
        lookups: list[str] = []
        for card_id, judged in alone.items():
            try:
                lookups.extend(bases_lookups(judged, recorded, also_open=also_open))
                lookups.extend(bases_lookups(judged, {**recorded, **derived}, also_open=also_open))
            except ValueError as error:
                reasons[card_id] = _reason(error)
        local = self._local(pre.root, lookups)
        prefixes = standing_prefixes(derived, recorded, own, local)
        needed = {
            blocker.id for card_id, judged in alone.items() if card_id not in reasons
            for blocker in closed_blockers(judged, also_open=also_open, running=live) if blocker.id not in unusable
        }
        refused, warned = self._judged(
            pre.root, [card for card in roots if card.id in needed], roots, prefixes, own, local, also_open,
        )
        unusable |= refused
        bases = {card.id: pre.bases.get(card.id, pre.base_branch) for card in milestones if card.id in kept}
        for card in milestones:
            if card.id not in alone or card.id in reasons:
                continue
            try:
                stacked = milestone_bases(
                    alone[card.id], prefixes, local, pre.base_branch, also_open=also_open, built=own.built(waited),
                    unusable=unusable, running=live,
                )
                bases[card.id] = stacked[card.id]
                assert_card_shape(card)
                assert_no_open_outside_blockers(
                    roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card, milestones),
                )
            except (MilestoneBlockersError, CardShapeError, CensusOrderError, StoryBlockedError) as error:
                reasons[card.id] = _reason(error)
        judged = [card for card in milestones if card.id in alone and card.id not in reasons]
        adopted, claimed = self._judged_claims(judged, prefixes, live)
        reasons.update(claimed)
        set_aside = {card.id: reasons[card.id] for card in milestones if card.id in reasons}
        left = [[card for card in level if card.id not in set_aside] for level in levels]
        plan_levels = [level for level in left if level]
        plan_milestones = [card for level in plan_levels for card in level]
        held = {**waited, **adopted}
        plan = BoardPreflight(
            root=pre.root,
            base_branch=pre.base_branch,
            max_concurrent=pre.max_concurrent,
            levels=plan_levels,
            milestones=plan_milestones,
            prefixes=prefixes,
            bases={card.id: bases[card.id] for card in roots if card.id in bases and card.id not in set_aside},
            levels_payload=_levels_payload(plan_levels),
            adopted={**{card.id: held[card.id] for card in plan_milestones if card.id in held}, **waited},
            finished=pre.finished,
        )
        landed = {card.id for card in roots if is_landed(card.status)}
        return BoardReread(
            plan=plan, set_aside=set_aside,
            again={card_id: run_id for card_id, run_id in live.items() if card_id in pre.finished and card_id not in landed},
            warnings={
                card.id: "; ".join(dict.fromkeys(warned[each] for each in card.blocked_by if each in warned))
                for card in plan_milestones if card.id in alone and card.id not in live and any(each in warned for each in card.blocked_by)
            },
        )

    def _adopted(self, milestones: Sequence[CardNode], prefixes: Mapping[str, str], live: Mapping[str, str]) -> dict[str, str]:
        adopted: dict[str, str] = {}
        rest = list(milestones)
        while rest:
            holder = self._records.live_claim(board_claims(rest, prefixes), excluding=None)
            if holder is None:
                break
            own = {card.id: milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id]) for card in rest}
            index = next(at for at, card in enumerate(rest) if holder.key in own[card.id])
            card = rest[index]
            if not self._runs_milestone(holder.run_id, card.id):
                raise ClaimedError(holder, self._clock.now())
            other = self._records.live_claim(own[card.id], excluding=holder.run_id)
            if other is not None:
                raise ClaimedError(other, self._clock.now())
            adopted[card.id] = holder.run_id
            rest = rest[index + 1:]
        return _with_live(milestones, adopted, live, {})

    def _judged_claims(
        self, milestones: Sequence[CardNode], prefixes: Mapping[str, str], live: Mapping[str, str],
    ) -> tuple[dict[str, str], dict[str, str]]:
        adopted: dict[str, str] = {}
        claimed: dict[str, str] = {}
        rest = list(milestones)
        while rest:
            holder = self._records.live_claim(board_claims(rest, prefixes), excluding=None)
            if holder is None:
                break
            own = {card.id: milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id]) for card in rest}
            index = next(at for at, card in enumerate(rest) if holder.key in own[card.id])
            card = rest[index]
            own_run = self._runs_milestone(holder.run_id, card.id)
            other = self._records.live_claim(own[card.id], excluding=holder.run_id) if own_run else holder
            if other is None:
                adopted[card.id] = holder.run_id
            else:
                claimed[card.id] = _reason(ClaimedError(other, self._clock.now()))
            rest = rest[index + 1:]
        return _with_live(milestones, adopted, live, claimed), claimed

    def _own_runs(self, roots: list[CardNode], root: Path, finished: Collection[str] = ()) -> OwnRuns:
        needed = {blocker for card in roots if milestone_is_open(card) for blocker in card.blocked_by}
        empty = any(card.id in needed and not is_landed(card.status) and not milestone_is_open(card) for card in roots)
        if not finished and not empty and not any(is_closed_unlanded(card) for card in roots):
            return OwnRuns()
        return self._statuses.own_milestone_runs(root)

    def _local(self, root: Path, branches: Sequence[str]) -> set[str]:
        return {branch for branch in dict.fromkeys(branches) if self._steps.ref_exists(root, f"refs/heads/{branch}")}

    def _judged(
        self, root: Path, blockers: Sequence[CardNode], roots: Sequence[CardNode], prefixes: Mapping[str, str], own: OwnRuns,
        local: Collection[str], also_open: Collection[str],
    ) -> tuple[dict[str, str], dict[str, str]]:
        refused: dict[str, str] = {}
        warned: dict[str, str] = {}
        for card in {blocker.id: blocker for blocker in blockers}.values():
            newest = own.newest(card.id)
            if newest is None or integration_branch(prefixes[card.id]) not in local:
                continue
            if newest.failed and is_closed_unlanded(card) and any(not is_out_of_play(each.status) for each in card.children):
                continue
            reason, warning = self._bases.base(root, card, roots, own, prefixes[card.id], also_open=also_open)
            if reason is not None:
                refused[card.id] = reason
            elif warning is not None:
                warned[card.id] = warning
        return refused, warned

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

        The given `Clock` is never read, `RunRecords` only as `BlockerBaseService.base` reads it, and nothing is
        written through any port: the board is read once,
        then the own milestone runs when the class says, a failure of that read raising as it is, and each unlanded, not
        open direct blocker's integrate branches are looked up once each, as `ref_exists(root, "refs/heads/<branch>")`. The
        refusals are `preflight`'s up to `StoryBlockedError`, with the same texts, and the answer is the
        `BoardPreflight` `preflight` answers for the same board when it adopts nothing.
        """
        return self._read(root, base_branch, branch_prefix_of, max_concurrent)[0]

    def _read(
        self, root: Path, base_branch: str | None, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int,
    ) -> tuple[BoardPreflight, OwnRuns]:
        if max_concurrent < 1:
            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
        if not base_branch:
            raise ValueError("a board run needs a base branch")
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        all_roots = self._board.roots(repo_dir=root)
        own = self._own_runs(all_roots, root)
        again = failed_milestones(all_roots, own)
        also_open = {*own.live(), *again}
        levels = board_levels(all_roots, also_open=also_open)
        milestones = [card for level in levels for card in level]
        cards = prefix_cards(milestones, all_roots)
        prefix_of = _recorded_first(again, branch_prefix_of)
        derived = board_prefixes([(card.id, prefix_of(card)) for card in cards])
        recorded = recorded_prefixes(cards, derived, own, also_open=also_open)
        local = self._local(root, [
            *bases_lookups(all_roots, recorded, also_open=also_open), *bases_lookups(all_roots, derived, also_open=also_open),
        ])
        prefixes = standing_prefixes(derived, recorded, own, local)
        unusable = unusable_blockers(all_roots, own, {})
        needed = closed_blockers(all_roots, also_open=also_open, running=own.live())
        needed = [card for card in needed if card.id not in unusable]
        unusable |= self._judged(root, needed, all_roots, prefixes, own, local, also_open)[0]
        bases = milestone_bases(
            all_roots, prefixes, local, base_branch, also_open=also_open, built=own.built({}),
            unusable=unusable, running=own.live(),
        )
        _assert_runnable(all_roots, milestones, milestones)
        return BoardPreflight(
            root=root,
            base_branch=base_branch,
            max_concurrent=max_concurrent,
            levels=levels,
            milestones=milestones,
            prefixes=prefixes,
            bases=bases,
            levels_payload=_levels_payload(levels),
        ), own


def _recorded_first(recorded: Mapping[str, str], branch_prefix_of: Callable[[CardNode], str]) -> Callable[[CardNode], str]:
    return lambda card: recorded[card.id] if card.id in recorded else branch_prefix_of(card)


def _with_live(
    milestones: Sequence[CardNode], adopted: Mapping[str, str], live: Mapping[str, str], refused: Collection[str],
) -> dict[str, str]:
    held = {**adopted, **{card.id: live[card.id] for card in milestones if card.id in live and card.id not in refused}}
    return {card.id: adopted.get(card.id, held[card.id]) for card in milestones if card.id in held}


def _assert_runnable(roots: list[CardNode], judged: list[CardNode], milestones: list[CardNode]) -> None:
    for card in judged:
        assert_card_shape(card)
    for card in judged:
        assert_no_open_outside_blockers(
            roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card, milestones),
        )


def _alone(card: CardNode, by_id: Mapping[str, CardNode]) -> list[CardNode]:
    blockers = [by_id[blocker_id] for blocker_id in dict.fromkeys(card.blocked_by) if blocker_id in by_id]
    return [card, *(blocker.model_copy(update={"blocked_by": []}) for blocker in blockers)]


def _prefixes(
    cards: list[CardNode], first: Mapping[str, str], kept: Collection[str], branch_prefix_of: Callable[[CardNode], str],
) -> tuple[dict[str, str], dict[str, str]]:
    asked: dict[str, object] = {}
    failed: dict[str, str] = {}
    for card in cards:
        if card.id not in kept:
            try:
                asked[card.id] = branch_prefix_of(card)
            except Exception as error:
                failed[card.id] = _reason(error)
    prefixes = {card.id: first[card.id] for card in cards if card.id in kept}
    for card_id, prefix in asked.items():
        taken = {each: owner for owner, each in reversed(prefixes.items())}
        try:
            prefixes[card_id] = board_prefixes([*((owner, each) for each, owner in taken.items()), (card_id, prefix)])[card_id]
        except ValueError as error:
            failed[card_id] = _reason(error)
    return {card.id: prefixes[card.id] for card in cards if card.id in prefixes}, failed


def _reason(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"


def _levels_payload(levels: list[list[CardNode]]) -> list[dict[str, Any]]:
    return [{"level": index, "milestones": [card.id for card in level]} for index, level in enumerate(levels)]


def _unblocked(cards: list[CardNode], kept: Collection[str]) -> list[CardNode]:
    return [card.model_copy(update={"blocked_by": []}) if card.id in kept else card for card in cards]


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
