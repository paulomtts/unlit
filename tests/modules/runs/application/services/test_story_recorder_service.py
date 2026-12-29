import json
from dataclasses import replace
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan

RUN = "r1"
STORY = "s1"
LEVEL = 2
FIRST, SECOND, UNPLANNED = "t1", "t2", "t9"


def a_planned_story() -> StoryRun:
    return StoryRun(card_id=STORY, title="story s1", level=LEVEL, status="pending", tip_branch="m3/t2")


def a_planned_subtask(card_id: str, base_branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=card_id, branch=f"m3/{card_id}", base_branch=base_branch, status="pending",
        worktree_path=Path(f"/repo/.worktrees/m3-{card_id}"),
    )


@pytest.fixture
def held() -> Iterator[Wired]:
    """The program over `REPO` with the run `RUN` recorded in the real store and held by this test throughout."""
    w = wired(recorded=[RunSeed(a_milestone_run(RUN, status="started").model_copy(update={"repo_dir": REPO}))])
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN, ()):
        yield w


def mark(w: Wired) -> int:
    """The `seq` of the newest event the store holds."""
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT MAX(seq) AS seq FROM events").fetchone()["seq"]


def payloads(w: Wired, since: int) -> list[tuple[str, str | None, str]]:
    """Each event after `since`, oldest first: its kind, its story id and its raw payload."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT kind, story_id, payload FROM events WHERE seq > ? ORDER BY seq", (since,),
        ).fetchall()
    return [(row["kind"], row["story_id"], row["payload"]) for row in rows]


def rows_since(w: Wired, since: int) -> list[tuple]:
    """Each row the store recorded after `since`, oldest first: `("record_subtask", story_id, row)` or
    `("record_story", row)`, the row read back from the event's payload; an event of any other kind is
    `(kind, story_id, payload)` as stored."""
    rows: list[tuple] = []
    for kind, story_id, payload in payloads(w, since):
        if kind == "subtask_upsert":
            rows.append(("record_subtask", story_id, SubtaskRun.model_validate(json.loads(payload))))
        elif kind == "story_upsert":
            rows.append(("record_story", StoryRun.model_validate(json.loads(payload))))
        else:
            rows.append((kind, story_id, payload))
    return rows


def a_recorder(w: Wired) -> tuple[StoryRecorderService, int, StoryRun, dict[str, SubtaskRun]]:
    story = a_planned_story()
    subtasks = {FIRST: a_planned_subtask(FIRST, "main"), SECOND: a_planned_subtask(SECOND, "m3/t1")}
    recorder = StoryRecorderService(w.app.ports.runs.records, STORY, LEVEL, story, subtasks)
    return recorder, mark(w), story, subtasks


def with_status(row, status: str):
    return row.model_copy(update={"status": status})


def a_driven(row: SubtaskRun) -> SubtaskRun:
    row.worktree_path = Path(f"/elsewhere/{row.card_id}")
    return row


def test_the_first_started_subtask_records_the_subtask_then_the_story_started(held):
    recorder, since, story, subtasks = a_recorder(held)

    row = recorder.started(subtask_id=FIRST, first=True)

    recorded = rows_since(held, since)
    assert recorded == [
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
    ]
    assert (
        row == recorded[0][2], row == with_status(subtasks[FIRST], "started"), row is subtasks[FIRST],
        subtasks[FIRST].status, story.status,
    ) == (True, True, False, "pending", "pending")


def test_a_later_started_subtask_records_only_the_subtask(held):
    recorder, since, story, subtasks = a_recorder(held)

    recorder.started(subtask_id=SECOND, first=False)

    assert rows_since(held, since) == [("record_subtask", STORY, with_status(subtasks[SECOND], "started"))]

    recorder.started(subtask_id=FIRST, first=True)
    recorder.started(subtask_id=FIRST, first=True)

    assert rows_since(held, since)[1:] == [
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
    ]


def test_a_done_subtask_is_recorded_done_from_its_started_row_and_counted_in_order(held):
    recorder, _, story, _ = a_recorder(held)
    first = a_driven(recorder.started(subtask_id=FIRST, first=True))
    second = a_driven(recorder.started(subtask_id=SECOND, first=False))
    since = mark(held)

    recorder.subtask_done(SECOND, "tip-of-second")
    recorder.subtask_done(FIRST, "tip-of-first")
    outcome = recorder.done()

    assert rows_since(held, since) == [
        ("record_subtask", STORY, with_status(second, "done")),
        ("record_subtask", STORY, with_status(first, "done")),
        ("record_story", with_status(story, "done")),
    ]
    assert (outcome.completed, "tip-of" in repr(payloads(held, since))) == ((SECOND, FIRST), False)


def test_done_records_the_story_done_and_answers_its_outcome(held):
    recorder, _, story, _ = a_recorder(held)
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["slow gate"])
    since = mark(held)

    outcome = recorder.done()

    assert (rows_since(held, since), outcome) == (
        [("record_story", with_status(story, "done"))],
        LaneOutcome(
            kind="done", story=STORY, level=LEVEL, subtask=None, completed=(FIRST,), warnings=("slow gate",),
            base=None, primary=False,
        ),
    )


def test_warnings_are_kept_in_arrival_order_across_calls(held):
    recorder, since, _, _ = a_recorder(held)

    recorder.add_warnings(["a", "b"])
    recorder.add_warnings(["c"])

    assert (recorder.done().warnings, len(rows_since(held, since))) == (("a", "b", "c"), 1)


def test_a_stop_before_any_subtask_records_only_the_story(held):
    recorder, since, story, _ = a_recorder(held)

    outcome = recorder.stopped(FIRST, "plan")

    assert (rows_since(held, since), outcome) == (
        [("record_story", with_status(story, "stopped"))],
        LaneOutcome(kind="stopped", story=STORY, level=LEVEL, subtask=FIRST, before_phase="plan"),
    )


def test_a_stop_of_a_started_subtask_records_it_stopped_then_the_story(held):
    recorder, _, story, _ = a_recorder(held)
    row = a_driven(recorder.started(subtask_id=FIRST, first=True))
    since = mark(held)

    outcome = recorder.stopped(FIRST, "review", subtask_row="started")

    assert (rows_since(held, since), outcome) == (
        [
            ("record_subtask", STORY, with_status(row, "stopped")),
            ("record_story", with_status(story, "stopped")),
        ],
        LaneOutcome(kind="stopped", story=STORY, level=LEVEL, subtask=FIRST, before_phase="review"),
    )


@pytest.mark.parametrize("started, subtask_row, written", [
    pytest.param([FIRST], "started", "started", id="the started row"),
    pytest.param([], "planned", "planned", id="the planned row of a subtask never started"),
    pytest.param([FIRST], "planned", "planned", id="the planned row of a started subtask"),
    pytest.param([FIRST], None, None, id="no subtask row"),
])
def test_an_escalation_records_the_named_subtask_row_then_the_story(held, started, subtask_row, written):
    recorder, _, story, subtasks = a_recorder(held)
    rows = {"planned": subtasks[FIRST]}
    for each in started:
        rows["started"] = a_driven(recorder.started(subtask_id=each, first=False))
    since = mark(held)

    outcome = recorder.escalated(FIRST, "review", "gate failed", subtask_row=subtask_row)

    assert (rows_since(held, since), outcome) == (
        [("record_subtask", STORY, with_status(rows[each], "escalated")) for each in [written] if each is not None]
        + [("record_story", with_status(story, "escalated"))],
        LaneOutcome(kind="escalated", story=STORY, level=LEVEL, subtask=FIRST, failed_phase="review", detail="gate failed"),
    )


def test_an_outcome_keeps_what_was_true_when_it_was_built(held):
    recorder, _, _, _ = a_recorder(held)
    recorder.started(subtask_id=FIRST, first=True)
    early = recorder.stopped(FIRST, "review", subtask_row="started")
    base = RootPlan(kind="merged", branch="m3/s1-base", blockers=("a", "b"))

    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["slow gate"])
    recorder.base_built(base)
    late = recorder.done()

    assert (early, (late.completed, late.warnings, late.base)) == (
        LaneOutcome(kind="stopped", story=STORY, level=LEVEL, subtask=FIRST, before_phase="review"),
        ((FIRST,), ("slow gate",), base),
    )


def test_a_recorder_without_rows_writes_nothing_and_its_outcomes_have_no_level(held):
    since = mark(held)
    recorder = StoryRecorderService.without_rows(held.app.ports.runs.records, STORY)

    outcomes = (recorder.stopped(None, None), recorder.escalated(None, "base", "x"), recorder.done())

    assert (rows_since(held, since), outcomes) == ([], (
        LaneOutcome(kind="stopped", story=STORY, level=None),
        LaneOutcome(kind="escalated", story=STORY, level=None, failed_phase="base", detail="x"),
        LaneOutcome(kind="done", story=STORY, level=None),
    ))


@pytest.mark.parametrize("call", [
    pytest.param(lambda recorder: recorder.started(subtask_id=FIRST, first=True), id="started"),
    pytest.param(lambda recorder: recorder.subtask_done(FIRST, "m3/t1"), id="subtask_done"),
    pytest.param(lambda recorder: recorder.stopped(FIRST, "plan", subtask_row="started"), id="stopped of a started subtask"),
    pytest.param(lambda recorder: recorder.escalated(FIRST, "plan", "x", subtask_row="started"),
                 id="escalated of a started subtask"),
    pytest.param(lambda recorder: recorder.escalated(FIRST, "plan", "x", subtask_row="planned"),
                 id="escalated of a planned subtask"),
])
def test_a_recorder_without_rows_refuses_every_subtask_write(held, call):
    since = mark(held)
    recorder = StoryRecorderService.without_rows(held.app.ports.runs.records, STORY)

    with pytest.raises(KeyError):
        call(recorder)

    assert rows_since(held, since) == []


@pytest.mark.parametrize("call", [
    pytest.param(lambda recorder: recorder.started(subtask_id=UNPLANNED, first=True), id="started of an unplanned subtask"),
    pytest.param(lambda recorder: recorder.subtask_done(SECOND, "m3/t2"), id="subtask_done of a subtask never started"),
    pytest.param(lambda recorder: recorder.stopped(SECOND, "plan", subtask_row="started"),
                 id="stopped of a subtask never started"),
    pytest.param(lambda recorder: recorder.escalated(SECOND, "plan", "x", subtask_row="started"),
                 id="escalated started of a subtask never started"),
    pytest.param(lambda recorder: recorder.escalated(UNPLANNED, "plan", "x", subtask_row="planned"),
                 id="escalated planned of an unplanned subtask"),
    pytest.param(lambda recorder: recorder.escalated(None, "plan", "x", subtask_row="planned"),
                 id="a subtask row with no subtask id"),
    pytest.param(lambda recorder: recorder.stopped(None, "plan", subtask_row="started"),
                 id="a started subtask row with no subtask id"),
])
def test_a_subtask_it_cannot_find_raises_and_writes_nothing(held, call):
    recorder, _, _, _ = a_recorder(held)
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    since = mark(held)

    with pytest.raises(KeyError):
        call(recorder)

    unchanged = rows_since(held, since) == []
    assert (unchanged, recorder.done().completed) == (True, (FIRST,))


def test_yielded_writes_nothing_and_keeps_what_was_completed(held):
    recorder, _, _, _ = a_recorder(held)
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["w1"])
    since = mark(held)

    outcome = recorder.yielded(SECOND)
    unknown = recorder.yielded(UNPLANNED)

    assert rows_since(held, since) == []
    assert outcome == LaneOutcome(
        kind="stopped", story=STORY, level=LEVEL, subtask=SECOND, failed_phase=None, detail=None, before_phase=None,
        completed=(FIRST,), warnings=("w1",), primary=False,
    )
    assert unknown == replace(outcome, subtask=UNPLANNED)
    with held.app.run_store.connect() as connection:
        statuses = [
            json.loads(row["payload"])["status"]
            for row in connection.execute("SELECT payload FROM events WHERE kind = 'story_upsert' ORDER BY seq")
        ]
    assert statuses[-1] == "started"
