from collections.abc import Sequence

from unlit.modules.planning.domain.board_card import BoardCard

TRAILER = "Plan-Key"
"""The name of the trailer that ends the description of every card an apply creates."""

_PREFIX = f"{TRAILER}: "


def plan_key(slug: str, key: str) -> str:
    """`<slug>/<key>`: the plan key of the card `key` of the proposal whose slug is `slug`."""
    return f"{slug}/{key}"


def trimmed(text: str) -> str:
    """`text` without its trailing blank lines (empty or only whitespace) and without the line ending of its last
    line; `""` when `text` has no non-blank line."""
    lines = text.splitlines(keepends=True)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return ""
    return "".join((*lines[:-1], lines[-1].splitlines()[0]))


def with_plan_key(text: str, key: str) -> str:
    """`trimmed(text)`, a blank line, then `Plan-Key: <key>`; `Plan-Key: <key>` alone when `text` has no non-blank
    line. `key` is written as given, and no line ending follows it."""
    trailer = f"{_PREFIX}{key}"
    body = trimmed(text)
    return f"{body}\n\n{trailer}" if body else trailer


def plan_key_of(description: str | None) -> str | None:
    """The value of the last line of `description` that is exactly `Plan-Key: <value>`, with a non-empty value that
    holds no whitespace; `None` when no line is, and for `None` or `""`. Lines are split as `str.splitlines` splits
    them."""
    values = [_value(line) for line in (description or "").splitlines()]
    return next((value for value in reversed(values) if value is not None), None)


def keyed(cards: Sequence[BoardCard]) -> dict[str, BoardCard]:
    """Each card of `cards` whose description has a plan key, by that key, in the order of `cards`; a card without
    one is left out, and of two cards with the same key the first is kept."""
    found: dict[str, BoardCard] = {}
    for card in cards:
        key = plan_key_of(card.description)
        if key is not None:
            found.setdefault(key, card)
    return found


def _value(line: str) -> str | None:
    value = line.removeprefix(_PREFIX)
    return value if value != line and value and not any(char.isspace() for char in value) else None
