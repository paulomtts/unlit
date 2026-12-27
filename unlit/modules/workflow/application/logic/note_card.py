"""Whether a card declares a note as its output: one description line `Output: note <path>`."""

import re
from collections.abc import Mapping

_DECLARATION = re.compile(r"Output: note +(\S+)")


def _description(card_details: object) -> str:
    """The card's description as text: the `description` key of a mapping, else the attribute; `""` when missing or
    `None`, else `str(value)`."""
    if isinstance(card_details, Mapping):
        raw = card_details.get("description")
    else:
        raw = getattr(card_details, "description", None)
    return "" if raw is None else str(raw)


def note_path(card_details: object) -> str | None:
    """The note path the card declares, exactly as written, or `None`.

    The description is the `description` key when `card_details` is a mapping, else its `description` attribute; a
    missing or `None` one reads as `""`, any other as `str(value)`. A declaration is a line (`str.splitlines`) that,
    stripped, is in full the case-sensitive `Output: note`, one or more spaces, and a path of one or more characters
    that are not whitespace. Exactly one declaration line names the note: none or several answer `None`, as does a path
    that starts with `/` or has a `/`-separated segment that is exactly `..` or `.git`.
    """
    found = [
        match.group(1)
        for line in _description(card_details).splitlines()
        if (match := _DECLARATION.fullmatch(line.strip())) is not None
    ]
    if len(found) != 1:
        return None
    path = found[0]
    segments = path.split("/")
    if path.startswith("/") or ".." in segments or ".git" in segments:
        return None
    return path
