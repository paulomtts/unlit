import dataclasses
import json

from unlit.modules.planning.domain.proposal import CardDraft, Proposal

_SUBTASK_DEFAULTS = {each.name: each.default for each in dataclasses.fields(CardDraft) if each.default is not dataclasses.MISSING}


def milestone(key: str = "m") -> CardDraft:
    return CardDraft(index=0, key=key, title=f"Milestone {key}", description=f"The milestone {key}.", parent=None,
                     blocked_by=())


def story(key: str, blocked_by: tuple[str, ...] = (), parent: str = "m") -> CardDraft:
    return CardDraft(index=0, key=key, title=f"Story {key}", description=f"The story {key}.", parent=parent,
                     blocked_by=tuple(blocked_by))


def subtask(key: str, parent: str, blocked_by: tuple[str, ...] = (), **changes: object) -> CardDraft:
    card = CardDraft(index=0, key=key, title=f"Subtask {key}", description=f"The subtask {key}.", parent=parent,
                     blocked_by=tuple(blocked_by), files=(f"unlit/{key}.py",), est_lines=100, kind="behavior",
                     spec_refs=())
    return dataclasses.replace(card, **changes)


def proposal(*cards: CardDraft, requirements: tuple[str, ...] = (), slug: str = "x", spec: str = "docs/spec.md") -> Proposal:
    placed = tuple(dataclasses.replace(each, index=place) for place, each in enumerate(cards))
    return Proposal(slug=slug, spec=spec, requirements=tuple(requirements), cards=placed)


def text(proposal: Proposal) -> str:
    document = {
        "slug": proposal.slug,
        "spec": proposal.spec,
        "requirements": list(proposal.requirements),
        "cards": [_card_object(each) for each in proposal.cards],
    }
    return json.dumps(document, ensure_ascii=False, indent=2)


def _card_object(card: CardDraft) -> dict[str, object]:
    written: dict[str, object] = {
        "key": card.key,
        "title": card.title,
        "description": card.description,
        "parent": card.parent,
        "blocked_by": list(card.blocked_by),
    }
    for name, default in _SUBTASK_DEFAULTS.items():
        value = getattr(card, name)
        if value != default:
            written[name] = list(value) if isinstance(value, tuple) else value
    return written
