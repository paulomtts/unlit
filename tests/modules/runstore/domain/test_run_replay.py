import copy
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
RUN_ID = "run-a"

_DISPATCH = Dispatch(harness="claude", model="m", role="r", cwd=Path("/w"), prompt_path=Path("/p"), result_path=Path("/r"))

_S1 = {"story": "s1"}
_C1 = {"story": "s1", "card": "c1"}
_SPEC = {"story": "s1", "card": "c1", "phase": "spec"}

Record = Run | StoryRun | SubtaskRun | PhaseRun | Attempt

_EVENTS: dict[type, tuple[str, str | None]] = {
    Run: ("run_upsert", "stories"),
    StoryRun: ("story_upsert", "subtasks"),
    SubtaskRun: ("subtask_upsert", "phases"),
    PhaseRun: ("phase_upsert", "attempts"),
    Attempt: ("attempt_upsert", None),
}


def _line(seq: int, event: str, payload: dict[str, Any], *, story=None, card=None, phase=None, attempt=None) -> JournalLine:
    return JournalLine(
        seq=seq, ts=NOW, run_id=RUN_ID, event=event, story=story, card=card, phase=phase, attempt=attempt, payload=payload
    )


def _run(status="started", stories: Sequence[StoryRun] = ()) -> Run:
    return Run(
        id=RUN_ID,
        workflow="task",
        repo_dir=Path("/repo"),
        base_branch="main",
        branch_prefix="unlit/",
        status=status,
        stories=list(stories),
    )


def _story(card_id="s1", status="started", subtasks: Sequence[SubtaskRun] = (), *, title="S") -> StoryRun:
    return StoryRun(card_id=card_id, title=title, level=0, status=status, subtasks=list(subtasks))


def _subtask(card_id="c1", status="started", phases: Sequence[PhaseRun] = ()) -> SubtaskRun:
    return SubtaskRun(card_id=card_id, branch="b", base_branch="main", status=status, phases=list(phases))


def _phase(name="spec", status="started", attempts: Sequence[Attempt] = ()) -> PhaseRun:
    return PhaseRun(name=name, kind="agent", status=status, attempts=list(attempts))


def _attempt(n=1, status="started", *, exit_code=None, duration=None) -> Attempt:
    return Attempt(n=n, dispatch=_DISPATCH, status=status, exit_code=exit_code, duration=duration)


def _at(n: int) -> dict[str, str | int]:
    return {**_SPEC, "attempt": n}


def _payload(record: Record) -> dict[str, Any]:
    children = _EVENTS[type(record)][1]
    return record.model_dump(mode="json", exclude={children} if children else None)


def _journal(*entries: tuple[Record, dict[str, Any]], start: int = 1) -> list[JournalLine]:
    return [
        _line(seq, _EVENTS[type(record)][0], _payload(record), **coords)
        for seq, (record, coords) in enumerate(entries, start=start)
    ]


def _lines_of(run: Run) -> list[JournalLine]:
    entries: list[tuple[Record, dict[str, Any]]] = [(run, {})]
    for story in run.stories:
        entries.append((story, {}))
        for subtask in story.subtasks:
            entries.append((subtask, {"story": story.card_id}))
            for phase in subtask.phases:
                entries.append((phase, {"story": story.card_id, "card": subtask.card_id}))
                for attempt in phase.attempts:
                    coords = {"story": story.card_id, "card": subtask.card_id, "phase": phase.name, "attempt": attempt.n}
                    entries.append((attempt, coords))
    return _journal(*entries)


def _then(lines: list[JournalLine], *entries: tuple[Record, dict[str, Any]]) -> list[JournalLine]:
    return [*lines, *_journal(*entries, start=len(lines) + 1)]


def _tree(*, run="started", s1="started", c1="started", spec="started", a1="started", title="S") -> Run:
    return _run(
        run,
        [
            _story(
                "s1",
                s1,
                [
                    _subtask("c1", c1, [_phase("spec", spec, [_attempt(1, a1), _attempt(2)]), _phase("build")]),
                    _subtask("c2"),
                ],
                title=title,
            ),
            _story("s2"),
        ],
    )


def _head() -> list[tuple[Record, dict[str, Any]]]:
    return [(_run(), {}), (_story(), {}), (_subtask(), _S1), (_phase(), _C1)]


def _small() -> Run:
    return _run(stories=[_story(subtasks=[_subtask(phases=[_phase(attempts=[_attempt(1)])])])])


def test_replay_folds_a_journaled_tree_back():
    assert RunReplay().replay(_lines_of(_tree())) == _tree()


def _with_lease_facts(lines: list[JournalLine]) -> list[JournalLine]:
    facts = [
        _line(len(lines) + index, event, {"token": "t1"})
        for index, event in enumerate(("lease_acquired", "control_handled"), start=1)
    ]
    return [facts[0], *lines, facts[1]]


def test_replay_skips_the_events_that_are_not_nodes_of_the_tree():
    lines = _with_lease_facts(_lines_of(_tree()))
    assert RunReplay().replay(lines) == _tree()


def test_diverging_skips_the_events_that_are_not_nodes_of_the_tree():
    lines = _with_lease_facts(_lines_of(_tree()))
    assert RunReplay().diverging(lines, _tree()) == []


def test_replay_reads_lines_in_seq_order():
    lines = list(reversed(_lines_of(_tree())))
    assert RunReplay().replay(line for line in lines) == _tree()


@pytest.mark.parametrize("again, coords, expected", [
    pytest.param(_run(status="done"), {}, _tree(run="done"), id="run"),
    pytest.param(_story("s1", "done", title="T"), {}, _tree(s1="done", title="T"), id="story"),
    pytest.param(_subtask("c1", "done"), _S1, _tree(c1="done"), id="subtask"),
    pytest.param(_phase("spec", "done"), _C1, _tree(spec="done"), id="phase"),
])
def test_a_later_upsert_replaces_its_node_and_keeps_its_children(again: Record, coords: dict[str, Any], expected: Run):
    assert RunReplay().replay(_then(_lines_of(_tree()), (again, coords))) == expected


def test_a_later_attempt_upsert_replaces_the_whole_attempt():
    lines = _journal(*_head(), (_attempt(1, duration=1.5), _at(1)), (_attempt(1, "ok", exit_code=0), _at(1)))
    assert RunReplay().replay(lines).stories[0].subtasks[0].phases[0].attempts == [_attempt(1, "ok", exit_code=0)]


@pytest.mark.parametrize("lines, message", [
    pytest.param([], "journal contains no run_upsert line", id="empty"),
    pytest.param(
        [_line(2, "run_upsert", _payload(_run())), _line(1, "story_upsert", _payload(_story()))],
        "journal line 1 is a story_upsert but no run_upsert preceded it: the head of the journal is missing",
        id="story-first",
    ),
])
def test_replay_refuses_a_journal_with_no_head(lines: list[JournalLine], message: str):
    with pytest.raises(JournalError) as caught:
        RunReplay().replay(lines)
    assert str(caught.value) == message


@pytest.mark.parametrize("lines, message", [
    pytest.param(
        _journal((_run(), {}), (_subtask(), {"story": "s9"})),
        "journal line 2 names story 's9', which no earlier line created",
        id="story",
    ),
    pytest.param(
        _journal((_run(), {}), (_story(), {}), (_phase(), {"story": "s1", "card": "c9"})),
        "journal line 3 names subtask 'c9', which no earlier line created",
        id="subtask",
    ),
    pytest.param(
        _journal(*_head(), (_attempt(1), {**_C1, "phase": "build", "attempt": 1})),
        "journal line 5 names phase 'build', which no earlier line created",
        id="phase",
    ),
    pytest.param(
        _journal((_run(), {}), (_story(), {}), (_phase(), _C1), (_subtask(), _S1)),
        "journal line 3 names subtask 'c1', which no earlier line created",
        id="phase-before-its-subtask",
    ),
])
def test_replay_refuses_a_line_naming_a_node_no_earlier_line_created(lines: list[JournalLine], message: str):
    with pytest.raises(JournalError) as caught:
        RunReplay().replay(lines)
    assert str(caught.value) == message


@pytest.mark.parametrize("retired", [
    pytest.param({"tokens_in": None, "tokens_out": None, "cost": None}, id="null"),
    pytest.param({"tokens_in": 10, "tokens_out": 20, "cost": 0.5}, id="numbers"),
    pytest.param({"cost": None}, id="one-key"),
])
def test_an_attempt_sheds_the_retired_usage_keys_whatever_their_values(retired: dict[str, Any]):
    lines = _lines_of(_small())
    lines[-1] = lines[-1].model_copy(update={"payload": {**lines[-1].payload, **retired}})
    before = copy.deepcopy(lines[-1].payload)
    assert (RunReplay().replay(lines), lines[-1].payload) == (_small(), before)


@pytest.mark.parametrize("index, extra, key", [
    pytest.param(-1, {"tokens": 1}, "tokens", id="attempt-other-key"),
    pytest.param(0, {"tokens_in": None}, "tokens_in", id="run-retired-key"),
    pytest.param(1, {"cost": None}, "cost", id="story-retired-key"),
])
def test_replay_refuses_an_unknown_key(index: int, extra: dict[str, Any], key: str):
    lines = _lines_of(_small())
    lines[index] = lines[index].model_copy(update={"payload": {**lines[index].payload, **extra}})
    with pytest.raises(ValueError, match=key):
        RunReplay().replay(lines)


def test_replay_reads_the_legacy_cancelled_spelling():
    line = _line(1, "run_upsert", {**_payload(_run()), "status": "cancelled"})
    assert RunReplay().replay([line]).status == "canceled"


def _node(story=None, card=None, phase=None, attempt=None) -> dict[str, str | int | None]:
    return {"story": story, "card": card, "phase": phase, "attempt": attempt}


_RETIRED = {"tokens_in": None, "tokens_out": None, "cost": None}


def _with_retired(lines: list[JournalLine]) -> list[JournalLine]:
    return [
        line.model_copy(update={"payload": {**line.payload, **_RETIRED}}) if line.event == "attempt_upsert" else line
        for line in lines
    ]


def test_diverging_finds_nothing_when_the_projection_is_the_replayed_tree():
    assert RunReplay().diverging(_lines_of(_tree()), _tree()) == []


@pytest.mark.parametrize("level, first, again, coords, node, projected, kind", [
    pytest.param("run", "started", _run(status="done"), {}, _node(), "started", "stale", id="run-stale"),
    pytest.param("run", "started", _run(status="done"), {}, _node(), "failed", "foreign", id="run-foreign"),
    pytest.param("s1", "started", _story("s1", "done"), {}, _node("s1"), "started", "stale", id="story-stale"),
    pytest.param("s1", "started", _story("s1", "done"), {}, _node("s1"), "failed", "foreign", id="story-foreign"),
    pytest.param("c1", "started", _subtask("c1", "done"), _S1, _node("s1", "c1"), "started", "stale", id="subtask-stale"),
    pytest.param("c1", "started", _subtask("c1", "done"), _S1, _node("s1", "c1"), "failed", "foreign", id="subtask-foreign"),
    pytest.param(
        "spec", "started", _phase("spec", "done"), _C1, _node("s1", "c1", "spec"), "started", "stale", id="phase-stale"
    ),
    pytest.param(
        "spec", "started", _phase("spec", "done"), _C1, _node("s1", "c1", "spec"), "failed", "foreign", id="phase-foreign"
    ),
    pytest.param(
        "a1", "ok", _attempt(1, "gate_failed"), _at(1), _node("s1", "c1", "spec", 1), "ok", "stale", id="attempt-stale"
    ),
    pytest.param(
        "a1",
        "ok",
        _attempt(1, "gate_failed"),
        _at(1),
        _node("s1", "c1", "spec", 1),
        "harness_error",
        "foreign",
        id="attempt-foreign",
    ),
])
def test_diverging_reports_a_status_as_stale_or_foreign_at_every_level(
    level: str, first: str, again: Record, coords: dict[str, Any], node: dict[str, Any], projected: str, kind: str
):
    lines = _then(_lines_of(_tree(**{level: first})), (again, coords))
    assert RunReplay().diverging(lines, _tree(**{level: projected})) == [
        Mismatch(node, "status", again.status, projected, kind)
    ]


def test_a_status_set_back_to_an_earlier_journaled_value_is_stale():
    lines = _journal((_run(status="pending"), {}), (_run(status="started"), {}), (_run(status="done"), {}))
    assert RunReplay().diverging(lines, _run(status="pending")) == [Mismatch(_node(), "status", "done", "pending", "stale")]


@pytest.mark.parametrize("journaled, projection, expected", [
    pytest.param(
        _run(stories=[_story("s1"), _story("s2", subtasks=[_subtask("c2", phases=[_phase("spec")])])]),
        _run(stories=[_story("s1")]),
        Mismatch(_node("s2"), None, "started", None, "stale"),
        id="journal-only",
    ),
    pytest.param(
        _run(stories=[_story("s1", subtasks=[_subtask("c1")])]),
        _run(stories=[_story("s1", subtasks=[_subtask("c1"), _subtask("c9", "done", [_phase("spec")])])]),
        Mismatch(_node("s1", "c9"), None, None, "done", "foreign"),
        id="projection-only",
    ),
])
def test_diverging_reports_a_missing_node_once_and_not_its_descendants(journaled: Run, projection: Run, expected: Mismatch):
    assert RunReplay().diverging(_lines_of(journaled), projection) == [expected]


def test_diverging_lists_mismatches_in_tree_walk_order():
    attempt_one = _subtask("c1", phases=[_phase("spec", attempts=[_attempt(1, "ok")])])
    journaled = _run("done", [_story("s1", "done", [attempt_one]), _story("s2")])
    projected_one = _subtask("c1", phases=[_phase("spec", attempts=[_attempt(1, "gate_failed")])])
    projection = _run("failed", [_story("s0"), _story("s1", "started", [projected_one])])
    assert RunReplay().diverging(_lines_of(journaled), projection) == [
        Mismatch(_node(), "status", "done", "failed", "foreign"),
        Mismatch(_node("s1"), "status", "done", "started", "foreign"),
        Mismatch(_node("s1", "c1", "spec", 1), "status", "ok", "gate_failed", "foreign"),
        Mismatch(_node("s2"), None, "started", None, "stale"),
        Mismatch(_node("s0"), None, None, "started", "foreign"),
    ]


@pytest.mark.parametrize("journaled, projected", [
    pytest.param("cancelled", "canceled", id="journal-legacy"),
    pytest.param("canceled", "cancelled", id="projection-legacy"),
])
def test_diverging_treats_the_two_cancel_spellings_as_equal(journaled: str, projected: str):
    line = _line(1, "run_upsert", {**_payload(_run()), "status": journaled})
    assert RunReplay().diverging([line], _run(status=projected)) == []


@pytest.mark.parametrize("projection, expected", [
    pytest.param(_tree(a1="ok"), [], id="agrees"),
    pytest.param(
        _tree(a1="started"), [Mismatch(_node("s1", "c1", "spec", 1), "status", "ok", "started", "stale")], id="set-back"
    ),
])
def test_diverging_over_lines_with_the_retired_usage_keys(projection: Run, expected: list[Mismatch]):
    lines = _with_retired(_then(_lines_of(_tree()), (_attempt(1, "ok"), _at(1))))
    assert RunReplay().diverging(lines, projection) == expected


def test_diverging_mutates_neither_side_and_reads_a_one_shot_iterator():
    lines = _lines_of(_tree())
    payloads = copy.deepcopy([line.payload for line in lines])
    projection = _tree(run="failed")
    before = projection.model_copy(deep=True)
    found = RunReplay().diverging((line for line in lines), projection)
    assert (found, projection, [line.payload for line in lines]) == (
        [Mismatch(_node(), "status", "started", "failed", "foreign")],
        before,
        payloads,
    )


@pytest.mark.parametrize("lines, error, match", [
    pytest.param([], JournalError, "^journal contains no run_upsert line$", id="no-lines"),
    pytest.param(
        [*_journal(*_head()), _line(5, "attempt_upsert", {**_payload(_attempt(1)), "tokens": 1}, **_at(1))],
        ValueError,
        "tokens",
        id="unknown-key",
    ),
])
def test_diverging_lets_replays_errors_through(lines: list[JournalLine], error: type[Exception], match: str):
    with pytest.raises(error, match=match):
        RunReplay().diverging(lines, _tree())


def test_a_status_only_another_node_was_journaled_at_is_foreign():
    journaled = _run(stories=[_story("s1"), _story("s2", "done")])
    projection = _run(stories=[_story("s1", "done"), _story("s2", "done")])
    assert RunReplay().diverging(_lines_of(journaled), projection) == [
        Mismatch(_node("s1"), "status", "started", "done", "foreign")
    ]


def test_diverging_ignores_every_field_but_status():
    edited = _tree(title="Renamed").model_copy(update={"base_branch": "elsewhere", "workflow": "milestone"})
    phase = edited.stories[0].subtasks[0].phases[0]
    phase.attempts[0] = phase.attempts[0].model_copy(update={"exit_code": 9, "duration": 1.5})
    assert RunReplay().diverging(_lines_of(_tree()), edited) == []
