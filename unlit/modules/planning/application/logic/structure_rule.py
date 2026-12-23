from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding

_RULE = "STRUCTURE"
_ORDER = ("", ".key", ".parent", ".blocked_by[]", ".blocked_by", ".files", ".est_lines", ".kind", ".spec_refs")
_WHAT = {"milestone": "a milestone", "story": "a story", "subtask": "a subtask", None: "not under the milestone"}
_ONLY = {"story": "a story is blocked only by stories", "subtask": "a subtask is blocked only by subtasks of its story"}
_SUBTASK_FIELDS = {"files": (), "est_lines": None, "kind": None, "spec_refs": ()}

type _Entry = tuple[int, int, int, Finding]


def structure_findings(proposal: Proposal) -> list[Finding]:
    """Every breach of the rule STRUCTURE by `proposal`, in the file order of the card at fault; `[]` when its shape
    is accepted.

    A proposal has one milestone (`parent` null, no blocker), stories under it, and subtasks under the stories; a story
    is blocked only by stories and a subtask only by subtasks of its own story, with no cycle; a story's subtasks form
    one plain chain; only a subtask carries `files`, `est_lines`, `kind` and `spec_refs`, and it has a `kind` and
    `est_lines`. With no milestone the result is the one finding at `cards`. Within one card the findings come in the
    order `cards[i]`, `.key`, `.parent`, `.blocked_by[j]`, `.blocked_by`, `.files`, `.est_lines`, `.kind`, `.spec_refs`.
    A key resolves to its first card. It raises nothing for any `Proposal`.
    """
    if all(card.parent is not None for card in proposal.cards):
        return [Finding(_RULE, "cards", "no card has parent null; a proposal has exactly one milestone")]
    found = _card_findings(proposal)
    for group in _groups(proposal):
        group_found, edges = _blocker_findings(proposal, group)
        cycle = _first_cycle(group, edges)
        found += group_found + ([_cycle_finding(group, cycle)] if cycle else [])
        if proposal.level(group[0]) == "subtask" and not group_found and not cycle:
            found += _chain_findings(group, edges)
    return [finding for *_, finding in sorted(found, key=lambda entry: entry[:3])]


def _at(card: CardDraft, field: str, message: str, entry: int = 0) -> _Entry:
    return card.index, _ORDER.index(field), entry, Finding(_RULE, card.path + field.replace("[]", f"[{entry}]"), message)


def _card_findings(proposal: Proposal) -> list[_Entry]:
    found: list[_Entry] = []
    first_of_key: dict[str, int] = {}
    milestone: CardDraft | None = None
    for card in proposal.cards:
        if card.key in first_of_key:
            found.append(_at(card, ".key", f'"{card.key}" is already the key of cards[{first_of_key[card.key]}]'))
        first_of_key.setdefault(card.key, card.index)
        if card.parent is None:
            found += _milestone_findings(card, milestone)
            milestone = milestone or card
        else:
            found += _parent_findings(proposal, card)
        found += _field_findings(proposal, card)
    return found


def _milestone_findings(card: CardDraft, earlier: CardDraft | None) -> list[_Entry]:
    found: list[_Entry] = []
    if earlier is not None:
        found.append(_at(card, ".parent", f'a second milestone: "{earlier.key}" ({earlier.path}) already has parent null'))
    if card.blocked_by:
        found.append(_at(card, ".blocked_by", "the milestone has no blocker"))
    return found


def _parent_findings(proposal: Proposal, card: CardDraft) -> list[_Entry]:
    parent = proposal.card(card.parent or "")
    if parent is None:
        return [_at(card, ".parent", f'names no card: "{card.parent}"')]
    level = proposal.level(parent)
    if level == "subtask":
        return [_at(card, ".parent", f'"{card.parent}" is a subtask; no card sits under a subtask')]
    if level is None:
        return [_at(card, ".parent", f'"{card.parent}" is not under the milestone')]
    return []


def _field_findings(proposal: Proposal, card: CardDraft) -> list[_Entry]:
    level = proposal.level(card)
    if level == "subtask":
        return ([_at(card, ".est_lines", "missing; a subtask has est_lines")] if card.est_lines is None else []) + (
            [_at(card, ".kind", "missing; a subtask has a kind")] if card.kind is None else [])
    if level is None:
        return []
    found = [_at(card, f".{name}", f"a {level} has no {name}")
             for name, empty in _SUBTASK_FIELDS.items() if getattr(card, name) != empty]
    if level == "story" and (proposal.card(card.key) is not card or not any(each.parent == card.key
                                                                             for each in proposal.subtasks)):
        found.append(_at(card, "", "the story has no subtask"))
    return found


def _groups(proposal: Proposal) -> list[tuple[CardDraft, ...]]:
    groups: dict[str | None, list[CardDraft]] = {}
    for card in proposal.cards:
        level = proposal.level(card)
        if level in ("story", "subtask"):
            groups.setdefault(card.parent if level == "subtask" else None, []).append(card)
    return [tuple(group) for group in groups.values()]


def _blocker_findings(proposal: Proposal, group: tuple[CardDraft, ...]) -> tuple[list[_Entry], dict[int, tuple[int, ...]]]:
    found: list[_Entry] = []
    edges: dict[int, tuple[int, ...]] = {}
    for card in group:
        targets: list[int] = []
        for entry, key in enumerate(card.blocked_by):
            target = proposal.card(key)
            message = _blocker_message(proposal, card, entry, key, target)
            if message is not None:
                found.append(_at(card, ".blocked_by[]", message, entry))
            elif target is not None:
                targets.append(target.index)
        edges[card.index] = tuple(targets)
    return found, edges


def _blocker_message(proposal: Proposal, card: CardDraft, entry: int, key: str, target: CardDraft | None) -> str | None:
    if target is None:
        return f'names no card: "{key}"'
    if key == card.key:
        return "a card is not blocked by itself"
    if key in card.blocked_by[:entry]:
        return f'"{key}" is named twice'
    level = proposal.level(card)
    if proposal.level(target) != level:
        return f'"{key}" is {_WHAT[proposal.level(target)]}; {_ONLY[level or "story"]}'
    if level == "subtask" and target.parent != card.parent:
        return f'"{key}" is a subtask of "{target.parent}"; {_ONLY[level]}'
    return None


def _first_cycle(group: tuple[CardDraft, ...], edges: dict[int, tuple[int, ...]]) -> list[int]:
    done: set[int] = set()
    for start in (card for card in group if card.index not in done):
        trail = [start.index]
        pending = [iter(edges[start.index])]
        while pending:
            following = next(pending[-1], None)
            if following is None:
                done.add(trail.pop())
                pending.pop()
            elif following in trail:
                return trail[trail.index(following):] + [following]
            elif following not in done:
                trail.append(following)
                pending.append(iter(edges[following]))
    return []


def _cycle_finding(group: tuple[CardDraft, ...], cycle: list[int]) -> _Entry:
    by_index = {card.index: card for card in group}
    trail = " -> ".join(by_index[index].key for index in cycle)
    return _at(by_index[cycle[0]], ".blocked_by", f"cycle: {trail}")


def _chain_findings(group: tuple[CardDraft, ...], edges: dict[int, tuple[int, ...]]) -> list[_Entry]:
    found: list[_Entry] = []
    root: CardDraft | None = None
    blocks: dict[int, CardDraft] = {}
    for card in group:
        blockers = edges[card.index]
        if not blockers and root is None:
            root = card
        elif not blockers and root is not None:
            found.append(_at(card, ".blocked_by", f'"{root.key}" is already the subtask of "{card.parent}" with no blocker; '
                             "subtasks are one chain"))
        elif len(blockers) > 1:
            found.append(_at(card, ".blocked_by", f"blocked by {len(blockers)} siblings; a subtask is blocked by exactly one"))
        elif blockers[0] in blocks:
            found.append(_at(card, ".blocked_by", f'"{card.blocked_by[0]}" already blocks "{blocks[blockers[0]].key}"; '
                             "a subtask blocks at most one sibling"))
        else:
            blocks[blockers[0]] = card
    return found
