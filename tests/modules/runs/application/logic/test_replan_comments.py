import hashlib

import pytest

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS
from unlit.modules.runs.application.logic.replan_comments import compose_board_refused

DETAIL = "CardShapeError: card c1 has no title"
MILESTONE = "ms-21f4cf06"
KEY = "r1/ms-21f4cf06/board-refused:tok-1:9376a91542de"
LONG = "[[x]] " * 1000
MARKER = f"{ELLIPSIS} (truncated; see `unlit status r1`)"
GOLDEN = [
    "unlit · board refused · run r1",
    "the board cannot be planned; no new card starts until it can.",
    f'detail: "{DETAIL}"',
    "the board is read again every minute.",
    "after 30 reads with this refusal (30 minutes) the run ends escalated.",
    "once the board is fixed, go on with: `unlit resume r1`",
    f"unlit-key: {KEY}",
]


def digest(detail):
    return hashlib.sha256(detail.encode()).hexdigest()[:12]


def refused(*, token="tok-1", detail=DETAIL, polls=30, seconds=60.0):
    return compose_board_refused(
        run_id="r1", token=token, milestone_id=MILESTONE, detail=detail, polls=polls, seconds=seconds,
    )


def plain():
    comment = refused()
    return (comment.card_id, comment.key, comment.body), (MILESTONE, KEY, "\n".join(GOLDEN))


def a_long_detail_is_cut():
    comment = refused(detail=LONG)
    lines = comment.body.split("\n")
    observed = (
        len(comment.body),
        "[[" in comment.body,
        lines[2].startswith('detail: "[ [x]] '),
        lines[2].endswith(MARKER),
        lines[:2] + lines[3:],
    )
    key_line = f"unlit-key: r1/ms-21f4cf06/board-refused:tok-1:{digest(LONG)}"
    return observed, (CAP, False, True, True, [*GOLDEN[:2], *GOLDEN[3:6], key_line])


def the_key_differs_per_token():
    first, second = refused(token="tok-1"), refused(token="tok-2")
    observed = (first.key, second.key, first.body.split("\n")[-1], second.body.split("\n")[-1])
    tok_2 = "r1/ms-21f4cf06/board-refused:tok-2:9376a91542de"
    return observed, (KEY, tok_2, f"unlit-key: {KEY}", f"unlit-key: {tok_2}")


def the_key_differs_per_detail():
    observed = (refused(detail="first refusal").key, refused(detail="second refusal").key)
    expected = (
        f"r1/ms-21f4cf06/board-refused:tok-1:{digest('first refusal')}",
        f"r1/ms-21f4cf06/board-refused:tok-1:{digest('second refusal')}",
    )
    return (observed, observed[0] != observed[1]), (expected, True)


def the_same_detail_gives_the_same_key():
    first, second = refused(), refused()
    return (first.key, first), (second.key, second)


def the_last_line_is_the_key():
    observed = []
    for detail in (DETAIL, LONG):
        comment = refused(detail=detail)
        observed.append((comment.body.split("\n")[-1] == f"unlit-key: {comment.key}", detail in comment.key))
    return observed, [(True, False), (True, False)]


@pytest.mark.parametrize("case", [
    pytest.param(plain, id="plain"),
    pytest.param(a_long_detail_is_cut, id="a_long_detail_is_cut"),
    pytest.param(the_key_differs_per_token, id="the_key_differs_per_token"),
    pytest.param(the_key_differs_per_detail, id="the_key_differs_per_detail"),
    pytest.param(the_same_detail_gives_the_same_key, id="the_same_detail_gives_the_same_key"),
    pytest.param(the_last_line_is_the_key, id="the_last_line_is_the_key"),
])
def test_compose_board_refused(case):
    observed, expected = case()

    assert observed == expected


def test_an_empty_detail_is_quoted_empty_and_keyed_by_its_digest():
    comment = refused(detail="")

    assert (comment.body.split("\n")[2], comment.key) == (
        'detail: ""', "r1/ms-21f4cf06/board-refused:tok-1:e3b0c44298fc",
    )


@pytest.mark.parametrize("polls, seconds, line", [
    pytest.param(1, 30.0, "after 1 reads with this refusal (0.5 minutes) the run ends escalated.", id="half_a_minute"),
    pytest.param(3, 60.0, "after 3 reads with this refusal (3 minutes) the run ends escalated.", id="whole_minutes"),
])
def test_the_minutes_follow_the_polls_and_seconds(polls, seconds, line):
    assert refused(polls=polls, seconds=seconds).body.split("\n")[4] == line
