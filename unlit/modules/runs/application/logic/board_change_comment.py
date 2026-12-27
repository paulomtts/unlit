from collections.abc import Mapping

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS

JOINED = "unlit: this milestone joined the running board run."
"""The body of a `joined` change's comment."""

AROUND = {
    "base": ("unlit: the board run moved this milestone's base: ", "."),
    "set_aside": ("unlit: the board run set this milestone aside: ", "\nIt is judged again at every pick."),
}
"""For each change kind whose comment carries the change's detail, the text before and the text after that detail."""


def board_change_comment(change: Mapping[str, str]) -> str | None:
    """The plain-text body of the comment a board run writes on a milestone's card for the board change `change`, or
    `None` when that kind of change gets no comment.

    `joined` gives `JOINED`; `base` and `set_aside` give the change's `detail` between the two texts `AROUND` holds for
    the kind; any other `change` gives `None`. The body is at most `CAP` characters: when it would be longer, only the
    detail is cut, its head kept and followed by `ELLIPSIS`, so that the body is exactly `CAP` characters. Never raises
    for a mapping with `change` and `detail` keys, and `change` is not changed.
    """
    kind = change["change"]
    if kind == "joined":
        return JOINED
    if kind not in AROUND:
        return None
    before, after = AROUND[kind]
    detail = change["detail"]
    room = CAP - len(before) - len(after)
    if len(detail) > room:
        detail = detail[: room - len(ELLIPSIS)] + ELLIPSIS
    return f"{before}{detail}{after}"
