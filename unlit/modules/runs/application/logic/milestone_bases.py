from collections.abc import Collection, Mapping, Sequence

from unlit.modules.runs.application.logic.card_status import is_landed
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.errors import MilestoneBlockersError
from unlit.modules.runs.domain.published import CardNode


def bases_lookups(
    milestones: Sequence[CardNode], prefixes: Mapping[str, str], *, also_open: Collection[str] = (),
) -> list[str]:
    """The integrate branches whose presence decides `milestone_bases`, in order, each once.

    For each open milestone of `milestones` (`milestone_is_open(card, also_open)`, the rule that also judges a blocker
    open), in input order, a card given twice read once, and each distinct id of its `blocked_by`, in order, that names
    a card of `milestones`: an unlanded blocker, neither open nor landed (`merged`, `canceled`, `archived`, in any
    case), gives its `<prefix>-integrate`; an open or a landed blocker gives none, and a landed one needs no prefix. A
    needed blocker, open or unlanded, whose prefix is missing from `prefixes` or is not a non-blank `str` is
    `ValueError("milestone <id>'s blocker <blocker id> has no branch prefix (got <prefix!r>)")`. Neither input is
    changed.
    """
    lookups: list[str] = []
    for card, blockers in _needed_blockers(milestones, also_open):
        for blocker in blockers:
            branch = _blocker_branch(card.id, blocker.id, prefixes)
            if not milestone_is_open(blocker, also_open):
                lookups.append(branch)
    return list(dict.fromkeys(lookups))


def closed_blockers(
    milestones: Sequence[CardNode], *, also_open: Collection[str] = (), running: Collection[str] = (),
) -> list[CardNode]:
    """The cards of `milestones` that are neither open nor landed and that an open one not in `running` names in its
    `blocked_by`, each once, the open ones read in input order as `bases_lookups` reads them. No input is changed."""
    found = {
        blocker.id: blocker for card, blockers in _needed_blockers(milestones, also_open) if card.id not in running
        for blocker in blockers if not milestone_is_open(blocker, also_open)
    }
    return list(found.values())


def milestone_bases(
    milestones: Sequence[CardNode],
    prefixes: Mapping[str, str],
    local_branches: Collection[str],
    base_branch: str,
    *,
    also_open: Collection[str] = (),
    built: Collection[str] = (),
    unusable: Mapping[str, str] | None = None,
    running: Collection[str] = (),
) -> dict[str, str]:
    """The branch each open milestone of `milestones` stacks on, keyed by card id, in input order.

    Only the cards `milestone_is_open(card, also_open)` accepts get a key, a card given twice keyed once. Their blockers
    are read as `bases_lookups` reads them, with the same `also_open`, and each is exactly one of: open, a candidate on
    its `<prefix>-integrate`; landed, ignored; unlanded, a candidate only when its `<prefix>-integrate` is in `local_branches`.

    An unlanded blocker whose id is in `built` (its own run left an integrate branch) and whose branch is not in
    `local_branches` is `MilestoneBlockersError` for the first such milestone in input order, before its candidates
    are counted: `milestone <id> is blocked by milestone <blocker id>, which was built and is not marked merged, and
    its branch <branch> does not exist: mark <blocker id> merged if its work has landed, or, when the branches of its
    cards still exist, join them again with `unlit run --milestone <blocker id> --branch-prefix <its prefix>``. A
    blocker that is not landed and is a key of `unusable` is that error too, open or not, whether or not its branch
    exists: `milestone <id> is blocked by milestone <blocker id>, <its text>`. A milestone in `running` already has
    its base, so neither refuses it.

    No candidate stacks on `base_branch`, one on its branch. Two or more raise `MilestoneBlockersError` for the first such
    milestone in input order: `milestone <id> is blocked by <n> milestones that are not landed (<ids>); a milestone
    stacks on at most one: chain them (A <- B <- C)`, the ids in `blocked_by` order, followed, when any candidate is
    unlanded, by `, or mark <unlanded ids> merged if that work has already landed`. A needed blocker with no usable
    prefix is the `ValueError` `bases_lookups` gives, never `MilestoneBlockersError`. No input is changed; a blocker
    cycle is not refused here.
    """
    bases: dict[str, str] = {}
    for card, blockers in _needed_blockers(milestones, also_open):
        candidates: list[tuple[str, str]] = []
        unlanded: list[str] = []
        for blocker in blockers:
            branch = _blocker_branch(card.id, blocker.id, prefixes)
            if card.id not in running and blocker.id in (unusable or {}):
                raise MilestoneBlockersError(
                    f"milestone {card.id} is blocked by milestone {blocker.id}, {(unusable or {})[blocker.id]}"
                )
            if milestone_is_open(blocker, also_open):
                candidates.append((blocker.id, branch))
            elif branch in local_branches:
                candidates.append((blocker.id, branch))
                unlanded.append(blocker.id)
            elif card.id not in running and blocker.id in built:
                raise MilestoneBlockersError(
                    f"milestone {card.id} is blocked by milestone {blocker.id}, which was built and is not marked merged,"
                    f" and its branch {branch} does not exist: mark {blocker.id} merged if its work has landed, or,"
                    f" when the branches of its cards still exist, join them again with `unlit run --milestone {blocker.id}"
                    f" --branch-prefix {prefixes[blocker.id]}`"
                )
        if len(candidates) > 1:
            listed = ", ".join(blocker_id for blocker_id, _ in candidates)
            message = (
                f"milestone {card.id} is blocked by {len(candidates)} milestones that are not landed ({listed});"
                " a milestone stacks on at most one: chain them (A <- B <- C)"
            )
            if unlanded:
                message += f", or mark {', '.join(unlanded)} merged if that work has already landed"
            raise MilestoneBlockersError(message)
        bases[card.id] = candidates[0][1] if candidates else base_branch
    return bases


def _needed_blockers(milestones: Sequence[CardNode], also_open: Collection[str]) -> list[tuple[CardNode, list[CardNode]]]:
    by_id = {card.id: card for card in milestones}
    seen: set[str] = set()
    needed: list[tuple[CardNode, list[CardNode]]] = []
    for card in milestones:
        if card.id in seen or not milestone_is_open(card, also_open):
            continue
        seen.add(card.id)
        blockers = [by_id[blocker_id] for blocker_id in dict.fromkeys(card.blocked_by) if blocker_id in by_id]
        needed.append((card, [blocker for blocker in blockers if milestone_is_open(blocker, also_open) or not is_landed(blocker.status)]))
    return needed


def _blocker_branch(milestone_id: str, blocker_id: str, prefixes: Mapping[str, str]) -> str:
    prefix = prefixes.get(blocker_id)
    if not isinstance(prefix, str) or not prefix.strip():
        raise ValueError(f"milestone {milestone_id}'s blocker {blocker_id} has no branch prefix (got {prefix!r})")
    return integration_branch(prefix)
