"""The lane form and the order properties on hand-built values: no `am`, no sandbox."""

import copy
import re

import pytest

from tests.scenario.lanes import (
    LANE_PROPERTIES,
    board_form,
    graph_order,
    lane_form,
    order_properties,
    phase_interval,
    phases_meet,
    spans_disjoint,
    story_before,
    story_span,
    watch_form,
)
from tests.scenario.recording import problems

A = "0aaaaaaa-0000-4000-8000-00000000000a"
B = "0bbbbbbb-0000-4000-8000-00000000000b"
C = "0ccccccc-0000-4000-8000-00000000000c"
RUN = "20261130T120000Z-0aaaaaaa"
SHA = {name: f"{index:040x}" for index, name in enumerate(("m0", "m1", "x1", "y1", "merge"), start=1)}

ORDER_ONE = [(None, "lease_acquired"), (None, "run_upsert"), (A, "phase_upsert"), (B, "phase_upsert"), (A, "attempt_upsert"),
             (B, "attempt_upsert"), (None, "run_upsert")]
"""A run's events by (story, kind), lanes A and B interleaved one way."""

ORDER_TWO = [(None, "lease_acquired"), (None, "run_upsert"), (B, "phase_upsert"), (A, "phase_upsert"), (B, "attempt_upsert"),
             (A, "attempt_upsert"), (None, "run_upsert")]
"""The same events, the lanes interleaved the other way."""


def _events(order):
    return [
        {"seq": index + 1, "gseq": 40 + index, "event": kind, "story": story, "card": None, "phase": None, "attempt": None}
        for index, (story, kind) in enumerate(order)
    ]


def _full(events):
    return [{**event, "payload": {"kind": event["event"], "story": event["story"]}, "run_id": RUN, "ts": "2026-11-30T12:00:00+00:00"}
            for event in events]


def _entry(argv, data):
    return {"argv": argv, "exit_code": 0, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _commit(name, parents):
    return {"sha": SHA[name], "parents": [SHA[parent] for parent in parents], "subject": name, "body": ""}


def _git_state(log_order):
    log = [_commit(name, parents) for name, parents in log_order]
    worktrees = [
        {"path": "/w/project", "head": SHA["m1"], "branch": "main"},
        {"path": "/w/z", "head": SHA["y1"], "branch": "m3/y"},
        {"path": "/w/detached", "head": SHA["m1"], "branch": None},
        {"path": "/w/a", "head": SHA["x1"], "branch": "m3/x"},
    ]
    return {"branches": {"main": SHA["m1"], "m3-integrate": SHA["merge"]}, "log": {"m3-integrate": log}, "contains": {},
            "worktrees": worktrees, "status": ""}


DATE_ORDER_ONE = [("merge", ["x1", "y1"]), ("y1", ["m1"]), ("x1", ["m1"]), ("m1", ["m0"]), ("m0", [])]
DATE_ORDER_TWO = [("merge", ["x1", "y1"]), ("x1", ["m1"]), ("y1", ["m1"]), ("m1", ["m0"]), ("m0", [])]


def _body(order, log_order=DATE_ORDER_ONE):
    events = _events(order)
    return {
        "cards": {"A": A, "B": B},
        "commands": [_entry(["run", "--milestone", A], {"run_id": RUN})],
        "streams": [],
        "runs": [
            {
                "run": RUN,
                "events": events,
                "final_status": {"run": "done", "stories": []},
                "reads": {"status": _entry(["status", RUN], {}), "events": _entry(["events", RUN], {"events": _full(events), "head": 46}),
                          "logs": []},
            }
        ],
        "listing": _entry(["runs"], {"runs": []}),
        "board": {"before": [], "after": [], "changes": []},
        "git": {"before": _git_state(log_order), "after": _git_state(log_order), "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {"launches": []},
    }


def test_lane_form_sorts_events_by_lane_and_keeps_each_lane_s_order():
    one, two = lane_form(_body(ORDER_ONE), [A, B]), lane_form(_body(ORDER_TWO), [A, B])

    assert one["runs"] == two["runs"]
    events = one["runs"][0]["events"]
    assert [(event["story"], event["event"]) for event in events] == [
        (None, "lease_acquired"), (None, "run_upsert"), (None, "run_upsert"),
        (A, "phase_upsert"), (A, "attempt_upsert"), (B, "phase_upsert"), (B, "attempt_upsert"),
    ]
    assert [event["seq"] for event in events] == [1, 2, 3, 4, 5, 6, 7]
    assert [event["gseq"] for event in events] == [40, 41, 42, 43, 44, 45, 46]
    read = one["runs"][0]["reads"]["events"]["envelope"]["data"]["events"]
    assert [{key: event[key] for key in events[0]} for event in read] == events


def test_lane_form_puts_a_story_outside_the_order_last():
    order = [(None, "run_upsert"), (C, "phase_upsert"), (A, "phase_upsert"), (B, "phase_upsert")]

    events = lane_form(_body(order), [A, B])["runs"][0]["events"]

    assert [event["story"] for event in events] == [None, A, B, C]


def test_lane_form_orders_git_logs_by_graph_and_worktrees_by_branch():
    one, two = lane_form(_body(ORDER_ONE, DATE_ORDER_ONE), [A, B]), lane_form(_body(ORDER_ONE, DATE_ORDER_TWO), [A, B])

    for side in ("before", "after"):
        assert one["git"][side] == two["git"][side]
        assert [commit["subject"] for commit in one["git"][side]["log"]["m3-integrate"]] == ["merge", "x1", "m1", "m0", "y1"]
        assert [worktree["path"] for worktree in one["git"][side]["worktrees"]] == ["/w/project", "/w/detached", "/w/a", "/w/z"]


def test_graph_order_keeps_a_commit_the_tip_does_not_reach():
    commits = [_commit("m1", ["m0"]), _commit("m0", []), _commit("x1", ["m1"])]

    assert [commit["subject"] for commit in graph_order(commits, SHA["m1"])] == ["m1", "m0", "x1"]


def _leaves(value, path=""):
    """Every leaf of `value` as `(path, leaf)`, a list item's path ending in `[]`, so a reordered list keeps its paths."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _leaves(item, f"{path}.{key}")
    elif isinstance(value, list):
        for item in value:
            yield from _leaves(item, f"{path}[]")
    else:
        yield path, value


def test_lane_form_keeps_every_key_and_marks_the_body():
    body = _body(ORDER_TWO, DATE_ORDER_ONE)

    formed = lane_form(body, [A, B])

    assert body["observed"] == {"launches": []}
    assert formed["observed"] == {"launches": [], "order": "lanes"}
    before, after = list(_leaves(body)), list(_leaves(formed))
    assert {path for path, _ in after} - {path for path, _ in before} == {".observed.order"}
    assert {path for path, _ in before} - {path for path, _ in after} == set()
    assert sorted(map(repr, before)) == sorted(repr(leaf) for leaf in after if leaf[0] != ".observed.order")
    stamped = {**formed, "format": 2, "scenario": "x", "am": {"commit": "74cc2a0" + "0" * 33}}
    assert problems(stamped, "x") == []


@pytest.mark.parametrize(
    "envelope",
    [
        pytest.param(None, id="a read with no envelope is left alone"),
        pytest.param({"ok": False, "error": {"type": "E", "message": "m"}}, id="a refused read is left alone"),
    ],
)
def test_lane_form_leaves_a_refused_events_read_alone(envelope):
    body = _body(ORDER_TWO)
    body["runs"][0]["reads"]["events"]["envelope"] = envelope

    formed = lane_form(body, [A, B])

    assert formed["runs"][0]["reads"]["events"]["envelope"] == envelope
    assert [event["story"] for event in formed["runs"][0]["events"]][-4:] == [A, A, B, B]


def _t(second):
    return f"2026-11-30 12:00:{second:02d}.000000+00:00"


def _phase(start, end):
    return {"name": "p", "started_at": None if start is None else _t(start), "ended_at": None if end is None else _t(end)}


def _status(a1=((0, 1), (1, 2)), a2=((3, 4),), b1=((5, 6),)):
    def node(card, spans):
        return {"card_id": card, "phases": [_phase(start, end) for start, end in spans]}

    return {
        "stories": [
            {"card_id": A, "subtasks": [node("a1", a1), node("a2", a2)]},
            {"card_id": B, "subtasks": [node("b1", b1)]},
        ]
    }


def _event_data(gseqs=(1, 2, 3)):
    return {"events": [{"seq": index + 1, "gseq": gseq} for index, gseq in enumerate(gseqs)]}


@pytest.mark.parametrize(
    "status, events, broken",
    [
        pytest.param(_status(), _event_data(), None, id="a well-ordered run holds every property"),
        pytest.param(_status(), _event_data((1, 3, 3)), "events_strictly_increasing", id="a repeated gseq breaks the events"),
        pytest.param(_status(a1=((0, 2), (1, 3))), _event_data(), "phases_in_order", id="a phase started before the last ended"),
        pytest.param(_status(a2=((1, 4),)), _event_data(), "subtasks_in_order", id="a subtask started before the last ended"),
        pytest.param(_status(b1=((3, 6),)), _event_data(), "stories_after_blockers", id="a story started before its blocker ended"),
    ],
)
def test_order_properties(status, events, broken):
    properties = order_properties(status, events, {B: [A]})

    assert list(properties) == list(LANE_PROPERTIES)
    assert [name for name, held in properties.items() if not held] == ([] if broken is None else [broken])


def test_order_properties_skip_a_missing_side():
    """A parked or escalated run: a phase never started or never ended, and a subtask with no phases at all."""
    status = _status(a1=((0, None), (None, None)), a2=(), b1=((None, 6),))

    assert set(order_properties(status, _event_data(), {B: [A]}).values()) == {True}


def test_story_span_and_phase_interval_read_raw_times():
    status = _status()
    status["stories"][0]["subtasks"][0]["phases"][1]["name"] = "implement"

    start, end = story_span(status, A)
    assert (start.second, end.second) == (0, 4)
    first, last = phase_interval(status, "a1", "implement")
    assert (first.second, last.second) == (1, 2)
    assert phase_interval(status, "a1", "review") == (None, None)
    assert story_span(status, C) == (None, None)


RUN_X = "20261130T120000Z-0aaaaaaa"
RUN_Y = "20261130T120001Z-0bbbbbbb"
RUN_Z = "20261130T120002Z-0ccccccc"
RUN_W = "20261130T120003Z-0ddddddd"
BOARD_KINDS = ("lease_acquired", "run_upsert", "phase_upsert", "run_upsert")
"""The kinds of a hand-built board run's four events, in its own order."""


def _board_run(run_id, story, gseqs):
    events = [
        {
            "seq": index + 1,
            "gseq": gseq,
            "event": kind,
            "story": story if kind == "phase_upsert" else None,
            "card": None,
            "phase": None,
            "attempt": None,
        }
        for index, (kind, gseq) in enumerate(zip(BOARD_KINDS, gseqs, strict=True))
    ]
    full = [{**event, "payload": {}, "run_id": run_id, "ts": "2026-11-30T12:00:00+00:00"} for event in events]
    return {
        "run": run_id,
        "events": events,
        "final_status": {"run": "done", "stories": []},
        "reads": {
            "status": _entry(["status", run_id], {}),
            "events": _entry(["events", run_id], {"events": full, "head": 8}),
            "logs": [],
        },
    }


def _board_body(runs, listing=(RUN_X, RUN_Y), run_dirs=(RUN_X, RUN_Y), log_order=DATE_ORDER_ONE):
    return {
        "cards": {"A": A, "B": B},
        "commands": [_entry(["run", "--board"], {"ok": True, "board": True})],
        "streams": [],
        "runs": runs,
        "listing": _entry(["runs"], {"runs": [{"id": run_id} for run_id in listing]}),
        "board": {"before": [], "after": [], "changes": []},
        "git": {"before": _git_state(log_order), "after": _git_state(log_order), "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {"launches": [{}, {}], "run_dirs": list(run_dirs)},
    }


def test_board_form_renumbers_gseq_over_runs_in_order():
    one = _board_body([_board_run(RUN_X, A, (1, 3, 5, 7)), _board_run(RUN_Y, B, (2, 4, 6, 8))])
    two = _board_body([_board_run(RUN_Y, B, (1, 2, 5, 6)), _board_run(RUN_X, A, (3, 4, 7, 8))])

    formed_one, formed_two = board_form(one, [RUN_X, RUN_Y]), board_form(two, [RUN_X, RUN_Y])

    assert formed_one["runs"] == formed_two["runs"]
    assert [run["run"] for run in formed_one["runs"]] == [RUN_X, RUN_Y]
    assert [[event["gseq"] for event in run["events"]] for run in formed_one["runs"]] == [[1, 2, 3, 4], [5, 6, 7, 8]]
    assert [[event["seq"] for event in run["events"]] for run in formed_one["runs"]] == [[1, 2, 3, 4], [1, 2, 3, 4]]
    for run in formed_one["runs"]:
        data = run["reads"]["events"]["envelope"]["data"]
        assert [event["gseq"] for event in data["events"]] == [event["gseq"] for event in run["events"]]
        assert data["head"] == 8


def test_board_form_sorts_the_listing_and_forms_git():
    runs = [_board_run(RUN_X, A, (1, 2, 3, 4)), _board_run(RUN_Y, B, (5, 6, 7, 8))]
    one = _board_body(runs, listing=(RUN_Z, RUN_Y, RUN_W, RUN_X), run_dirs=(RUN_Y, RUN_Z, RUN_X, RUN_W), log_order=DATE_ORDER_ONE)
    two = _board_body(runs, listing=(RUN_Y, RUN_X, RUN_Z, RUN_W), run_dirs=(RUN_X, RUN_Y, RUN_Z, RUN_W), log_order=DATE_ORDER_TWO)

    formed_one, formed_two = board_form(one, [RUN_X, RUN_Y]), board_form(two, [RUN_X, RUN_Y])

    for formed in (formed_one, formed_two):
        assert [row["id"] for row in formed["listing"]["envelope"]["data"]["runs"]] == [RUN_X, RUN_Y, RUN_Z, RUN_W]
        assert formed["observed"]["run_dirs"] == [RUN_X, RUN_Y, RUN_Z, RUN_W]
    for side in ("before", "after"):
        assert formed_one["git"][side] == formed_two["git"][side]
        assert [commit["subject"] for commit in formed_one["git"][side]["log"]["m3-integrate"]] == ["merge", "x1", "m1", "m0", "y1"]
        assert [worktree["path"] for worktree in formed_one["git"][side]["worktrees"]] == ["/w/project", "/w/detached", "/w/a", "/w/z"]


def test_board_form_keeps_every_key_and_marks_the_body():
    runs = [_board_run(RUN_Y, B, (2, 4, 6, 8)), _board_run(RUN_X, A, (1, 3, 5, 7))]
    body = _board_body(runs, listing=(RUN_Y, RUN_X), run_dirs=(RUN_Y, RUN_X))

    formed = board_form(body, [RUN_X, RUN_Y])

    assert "order" not in body["observed"]
    assert formed["observed"]["order"] == "lanes"
    paths_before, paths_after = {path for path, _ in _leaves(body)}, {path for path, _ in _leaves(formed)}
    assert paths_after - paths_before == {".observed.order"}
    assert paths_before - paths_after == set()
    before = [leaf for leaf in _leaves(body) if not leaf[0].endswith(".gseq")]
    after = [leaf for leaf in _leaves(formed) if not leaf[0].endswith(".gseq") and leaf[0] != ".observed.order"]
    assert sorted(map(repr, before)) == sorted(map(repr, after))
    stamped = {**formed, "format": 2, "scenario": "x", "am": {"commit": "74cc2a0" + "0" * 33}}
    assert problems(stamped, "x") == []


@pytest.mark.parametrize(
    "envelope",
    [
        pytest.param(None, id="a read with no envelope is left alone"),
        pytest.param({"ok": False, "error": {"type": "E", "message": "m"}}, id="a refused read is left alone"),
    ],
)
def test_board_form_leaves_a_refused_read_alone(envelope):
    body = _board_body([_board_run(RUN_Y, B, (2, 4, 6, 8)), _board_run(RUN_X, A, (1, 3, 5, 7))])
    body["runs"][0]["reads"]["events"]["envelope"] = envelope
    body["listing"]["envelope"] = envelope

    formed = board_form(body, [RUN_X, RUN_Y])

    assert [run["run"] for run in formed["runs"]] == [RUN_X, RUN_Y]
    assert formed["runs"][1]["reads"]["events"]["envelope"] == envelope
    assert [event["gseq"] for event in formed["runs"][1]["events"]] == [5, 6, 7, 8]
    assert formed["listing"]["envelope"] == envelope


def _one_story(story, card, explore, implement):
    phases = [
        {"name": "explore", "started_at": _t(explore[0]), "ended_at": _t(explore[1])},
        {"name": "implement", "started_at": _t(implement[0]), "ended_at": _t(implement[1])},
    ]
    return {"stories": [{"card_id": story, "subtasks": [{"card_id": card, "phases": phases}]}]}


EARLY = _one_story(A, "a1", (0, 2), (2, 4))
"""Story A's span 0..4, a1's implement 2..4."""

LATE = _one_story(B, "b1", (5, 6), (6, 8))
"""Story B's span 5..8, b1's implement 6..8."""

TOUCHING = _one_story(B, "b1", (4, 5), (5, 8))
"""Story B's span 4..8: it starts as `EARLY` ends."""

MEETING = _one_story(B, "b1", (1, 2), (3, 8))
"""Story B's span 1..8, b1's implement 3..8: it overlaps `EARLY`."""

HALF = {
    "stories": [{"card_id": B, "subtasks": [{"card_id": "b1", "phases": [{"name": "implement", "started_at": _t(3), "ended_at": None}]}]}]
}
"""Story B started and never ended."""

NOTHING = {"stories": []}
"""A run with no story."""


@pytest.mark.parametrize(
    "function, arguments, holds",
    [
        pytest.param(story_before, (EARLY, A, LATE, B), True, id="a story that ends before the other starts is before it"),
        pytest.param(story_before, (EARLY, A, TOUCHING, B), True, id="a story that ends as the other starts is before it"),
        pytest.param(story_before, (EARLY, A, MEETING, B), False, id="a story that ends after the other starts is not before it"),
        pytest.param(story_before, (EARLY, A, NOTHING, B), False, id="a story is not before a missing story"),
        pytest.param(spans_disjoint, (EARLY, A, LATE, B), True, id="spans one after the other are disjoint"),
        pytest.param(spans_disjoint, (LATE, B, EARLY, A), True, id="spans the other way round are disjoint"),
        pytest.param(spans_disjoint, (EARLY, A, MEETING, B), False, id="spans that overlap are not disjoint"),
        pytest.param(spans_disjoint, (EARLY, A, HALF, B), False, id="a span with no end is not disjoint"),
        pytest.param(phases_meet, (EARLY, "a1", MEETING, "b1", "implement"), True, id="implements that intersect meet"),
        pytest.param(phases_meet, (EARLY, "a1", LATE, "b1", "implement"), False, id="implements one after the other do not meet"),
        pytest.param(phases_meet, (EARLY, "a1", HALF, "b1", "implement"), False, id="an implement with no end does not meet"),
        pytest.param(phases_meet, (EARLY, "a1", NOTHING, "b1", "implement"), False, id="a missing subtask does not meet"),
    ],
)
def test_cross_run_properties(function, arguments, holds):
    assert function(*arguments) is holds


WATCH_HELLO = {"event": "watch", "schema": 2, "head": 0}

WATCH_ONE = [
    (RUN_X, None, "run_upsert"),
    (RUN_Y, None, "run_upsert"),
    (RUN_X, A, "phase_upsert"),
    (RUN_X, B, "phase_upsert"),
    (RUN_Y, C, "phase_upsert"),
    (RUN_X, A, "attempt_upsert"),
    (RUN_Y, None, "run_upsert"),
    (RUN_X, None, "run_upsert"),
]
"""Two runs' lines, interleaved one way, X's lanes A and B one way."""

WATCH_TWO = [
    (RUN_Y, None, "run_upsert"),
    (RUN_X, None, "run_upsert"),
    (RUN_Y, C, "phase_upsert"),
    (RUN_X, B, "phase_upsert"),
    (RUN_X, A, "phase_upsert"),
    (RUN_Y, None, "run_upsert"),
    (RUN_X, A, "attempt_upsert"),
    (RUN_X, None, "run_upsert"),
]
"""The same lines, the runs and X's lanes interleaved the other way."""


def _watch_lines(spec):
    seqs = {}
    lines = []
    for gseq, (run_id, story, kind) in enumerate(spec, start=1):
        seqs[run_id] = seqs.get(run_id, 0) + 1
        lines.append(
            {
                "run_id": run_id,
                "seq": seqs[run_id],
                "gseq": gseq,
                "event": kind,
                "story": story,
                "card": None,
                "phase": None,
                "attempt": None,
                "payload": {"kind": kind},
                "ts": "2026-11-30T12:00:00+00:00",
            }
        )
    return lines


def _watch_body(spec, listing=(RUN_Z, RUN_Y, RUN_X)):
    lines = _watch_lines(spec)
    return {
        "commands": [
            _entry(["runs", "--repo-dir", "/w/project"], {"runs": [{"id": run_id} for run_id in listing]}),
            _entry(["watch", "--all"], {"events": copy.deepcopy(lines), "head": 8}),
        ],
        "streams": [{"argv": ["watch", "--all", "--follow"], "lines": [dict(WATCH_HELLO), *lines]}],
        "observed": {},
    }


def _shape(lines):
    return [(line["run_id"], line["story"], line["event"]) for line in lines]


def test_watch_form_groups_each_run_in_run_order_and_renumbers_gseq():
    one = watch_form(_watch_body(WATCH_ONE), [RUN_X, RUN_Y], [A, B, C])
    two = watch_form(_watch_body(WATCH_TWO), [RUN_X, RUN_Y], [A, B, C])

    stream = one["streams"][0]["lines"]
    assert stream[0] == WATCH_HELLO
    assert _shape(stream[1:]) == [
        (RUN_X, None, "run_upsert"),
        (RUN_X, None, "run_upsert"),
        (RUN_X, A, "phase_upsert"),
        (RUN_X, A, "attempt_upsert"),
        (RUN_X, B, "phase_upsert"),
        (RUN_Y, None, "run_upsert"),
        (RUN_Y, None, "run_upsert"),
        (RUN_Y, C, "phase_upsert"),
    ]
    assert [line["gseq"] for line in stream[1:]] == list(range(1, 9))
    assert [line["seq"] for line in stream[1:]] == [1, 2, 3, 4, 5, 1, 2, 3]
    assert one["streams"] == two["streams"]
    assert one["commands"] == two["commands"]
    assert one["observed"]["order"] == "lanes"


def test_watch_form_keeps_the_stream_equal_to_the_read_it_was_equal_to():
    formed = watch_form(_watch_body(WATCH_TWO), [RUN_X, RUN_Y], [A, B, C])

    assert formed["commands"][1]["envelope"]["data"]["events"] == formed["streams"][0]["lines"][1:]


def test_watch_form_puts_a_run_outside_the_order_last():
    formed = watch_form(_watch_body(WATCH_ONE), [RUN_Y], [A, B, C])

    assert [run_id for run_id, _, _ in _shape(formed["streams"][0]["lines"][1:])] == [RUN_Y] * 3 + [RUN_X] * 5


def test_watch_form_sorts_the_runs_listing_by_run_order():
    formed = watch_form(_watch_body(WATCH_ONE), [RUN_X, RUN_Y], [A, B, C])

    assert [row["id"] for row in formed["commands"][0]["envelope"]["data"]["runs"]] == [RUN_X, RUN_Y, RUN_Z]


def test_watch_form_leaves_a_one_run_stream_and_a_refused_read_alone():
    body = _watch_body(WATCH_ONE)
    body["streams"][0]["argv"] = ["watch", RUN_X, "--follow"]
    body["commands"][1] = {
        "argv": ["watch", "--all"],
        "exit_code": 3,
        "envelope": {"ok": False, "error": {"type": "E", "message": "m"}},
        "stdout": None,
        "stderr": "",
    }

    formed = watch_form(body, [RUN_X, RUN_Y], [A, B, C])

    assert formed["streams"] == body["streams"]
    assert formed["commands"][1] == body["commands"][1]


def test_watch_form_drops_nothing():
    body = _watch_body(WATCH_ONE)

    formed = watch_form(body, [RUN_Y, RUN_X], [A, B, C])

    def kept(lines):
        return sorted(repr({key: value for key, value in line.items() if key not in ("seq", "gseq")}) for line in lines)

    assert kept(formed["streams"][0]["lines"]) == kept(body["streams"][0]["lines"])
    assert kept(formed["commands"][1]["envelope"]["data"]["events"]) == kept(body["commands"][1]["envelope"]["data"]["events"])
    assert "order" not in body["observed"]


@pytest.mark.parametrize(
    "where, broken",
    [
        pytest.param("streams[0]", lambda body: body["streams"][0]["lines"][3].pop("gseq"), id="a stream line without gseq"),
        pytest.param("commands[1]", lambda body: body["commands"][1]["envelope"]["data"]["events"][2].pop("story"),
                     id="a read line without story"),
    ],
)
def test_watch_form_refuses_an_event_line_it_cannot_place(where, broken):
    body = _watch_body(WATCH_ONE)
    broken(body)

    with pytest.raises(ValueError, match=re.escape(where)):
        watch_form(body, [RUN_X, RUN_Y], [A, B, C])
