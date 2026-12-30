import hashlib

from unlit.modules.runs.application.logic.comments import key, render
from unlit.modules.runs.domain.comment import Comment


def compose_board_refused(
    *,
    run_id: str,
    token: str,
    milestone_id: str,
    detail: str,
    polls: int,
    seconds: float,
) -> Comment:
    """The milestone card's comment of a board that cannot be planned.

    The body says that no new card starts until the board can be planned, quotes `detail`, says the board is read
    again every minute, that after `polls` reads with this refusal (`polls * seconds / 60` minutes, written with the
    `g` format) the run ends escalated, and names `unlit resume <run_id>` as the command once the board is fixed; its
    last line is `unlit-key: <key>`. The key is `<run_id>/<milestone_id>/board-refused:<token>:<digest>`, `<digest>`
    the first 12 hex digits of the sha256 of `detail` as given, so it differs per lease token and per detail and
    never holds the detail. Every `[[` of the quoted detail is broken to `[ [`. The body is at most `CAP` characters:
    when longer, only the detail is cut, followed by a marker naming `unlit status <run_id>`. Never raises.
    """
    digest = hashlib.sha256(detail.encode()).hexdigest()[:12]
    comment_key = key(run_id, milestone_id, f"board-refused:{token}:{digest}")
    minutes = f"{polls * seconds / 60:g}"
    body = render(
        f"unlit · board refused · run {run_id}",
        ["the board cannot be planned; no new card starts until it can."],
        f"unlit-key: {comment_key}",
        see=f"unlit status {run_id}",
        quote=("detail", detail),
        after=[
            "the board is read again every minute.",
            f"after {polls} reads with this refusal ({minutes} minutes) the run ends escalated.",
            f"once the board is fixed, go on with: `unlit resume {run_id}`",
        ],
    )
    return Comment(card_id=milestone_id, key=comment_key, body=body)
