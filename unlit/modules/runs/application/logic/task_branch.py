from collections.abc import Mapping

from unlit.modules.runs.application.logic.short_id import short_id
from unlit.modules.runs.application.logic.slugify import slugify


def _field(card: object, name: str) -> object:
    if isinstance(card, Mapping):
        return card.get(name)
    return getattr(card, name, None)


def task_stem(card: object) -> str:
    """Readable slug plus the short id, or the short id alone when the title gives no slug.

    `card` is read as a mapping or by attribute; a missing `title` reads as `None`, a missing or bad `id` raises
    `short_id`'s `ValueError`.
    """
    slug = slugify(_field(card, "title"))
    card_short_id = short_id(_field(card, "id"))
    return f"{slug}-{card_short_id}" if slug else card_short_id


def task_branch(prefix: str, card: object) -> str:
    """Branch name for one card's task worktree: `<prefix>/task-<task_stem(card)>`."""
    return f"{prefix}/task-{task_stem(card)}"
