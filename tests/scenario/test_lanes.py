"""The lane form and the order properties on hand-built values: no `am`, no sandbox."""

import pytest

from tests.scenario.lanes import LANE_PROPERTIES, graph_order, lane_form, order_properties, phase_interval, story_span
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
