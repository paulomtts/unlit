"""Unit: `BoardRunstoreMilestoneStatuses` answers `MilestoneStatuses` over `workflow`'s controller and `runstore`'s
controller, one command per call. `card_status` sends one `ReadCard(root, milestone_id)` and nothing to `runstore`: a
`CardRead` answers the card's status unchanged, a `BoardRefused` raises `BoardError` with the board's message and its
`error_type` (`None` kept `None`), a `StepRefused` raises `BoardError` with the workflow's message and no `error_type`.
Each of the six listing methods sends one `ListRuns(root, all_projects=False, limit=None, before=None)` and nothing to
`workflow`, reads the listing newest first, counts a lease live only when its `live` is `True`, and turns a `RunsRefused`
into `RecordsRefusedError` with its kind and message. `run_ended_at` sends one `ShowEvents` for the run's last event."""
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.board_runstore_milestone_statuses import BoardRunstoreMilestoneStatuses
from unlit.modules.runs.domain.errors import BoardError, RecordsRefusedError
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns
from unlit.modules.runstore.contract import (
    EventsRefused,
    EventsResult,
    EventsShown,
    ListRuns,
    RunsRefused,
    RunsResult,
    RunsShown,
    ShowEvents,
)
from unlit.modules.workflow.contract import BoardRefused, Card, CardRead, ReadCard, ReadCardResult, StepRefused

ROOT = Path("/w/repo")
LISTED = ListRuns(repo_dir=ROOT, all_projects=False, limit=None, before=None)


def _run(run_id: str, milestone_id: str | None, story_id: str | None, status: str, live: object) -> dict[str, object]:
    return {"id": run_id, "milestone_id": milestone_id, "story_id": story_id, "status": status,
            "lease": None if live is None else {"live": live}}


RUNS = [
    _run("r-story", "m1", "s1", "running", True),
    _run("r-m1", "m1", None, "running", True),
    _run("r-m2", "m2", None, "paused", False),
    _run("r-m1-old", "m1", None, "done", None),
    _run("r-loose", None, None, "running", True),
]


class _Workflow:
    """Answers `read_card` with `answer`; keeps each command sent, in order."""

    def __init__(self, answer: ReadCardResult) -> None:
        self.answer = answer
        self.asked: list[ReadCard] = []

    def read_card(self, cmd: ReadCard) -> ReadCardResult:
        self.asked.append(cmd)
        return self.answer


class _Runstore:
    """Answers `runs` with `answer`; keeps each command sent, in order."""

    def __init__(self, answer: RunsResult) -> None:
        self.answer = answer
        self.asked: list[ListRuns] = []

    def runs(self, cmd: ListRuns) -> RunsResult:
        self.asked.append(cmd)
        return self.answer


class _Events(_Runstore):
    """Answers `events` with `events`; keeps each command sent, in order."""

    def __init__(self, events: EventsResult) -> None:
        super().__init__(RunsRefused("NotAsked", "not asked"))
        self.answered = events
        self.windows: list[ShowEvents] = []

    def events(self, cmd: ShowEvents) -> EventsResult:
        self.windows.append(cmd)
        return self.answered


def _unused_workflow() -> _Workflow:
    return _Workflow(StepRefused("not asked"))


def _listing(runs: list[dict[str, object]]) -> _Runstore:
    return _Runstore(RunsShown({"runs": runs, "as_of_seq": 7, "store_id": "s"}))


def test_card_status_is_the_status_of_the_card_read():
    workflow = _Workflow(CardRead(Card(id="m1", title="M1", status="in_progress")))
    runstore = _listing(RUNS)

    status = BoardRunstoreMilestoneStatuses(workflow, runstore).card_status("m1", ROOT)

    assert (status, workflow.asked, runstore.asked) == ("in_progress", [ReadCard(ROOT, "m1")], [])


def test_card_status_board_refused_raises_board_error_with_its_kind():
    workflow = _Workflow(BoardRefused("no card m9", "KeyError"))
    runstore = _listing(RUNS)

    with pytest.raises(BoardError) as raised:
        BoardRunstoreMilestoneStatuses(workflow, runstore).card_status("m9", ROOT)

    error = raised.value
    assert (error.message, error.error_type, str(error)) == ("no card m9", "KeyError", "no card m9")
    assert (workflow.asked, runstore.asked) == ([ReadCard(ROOT, "m9")], [])


def test_card_status_board_refused_without_a_kind_keeps_none():
    workflow = _Workflow(BoardRefused("board gone", None))

    with pytest.raises(BoardError) as raised:
        BoardRunstoreMilestoneStatuses(workflow, _listing(RUNS)).card_status("m1", ROOT)

    assert (raised.value.message, raised.value.error_type) == ("board gone", None)


def test_card_status_step_refused_raises_board_error_with_no_kind():
    workflow = _Workflow(StepRefused("repo must be absolute"))
    runstore = _listing(RUNS)

    with pytest.raises(BoardError) as raised:
        BoardRunstoreMilestoneStatuses(workflow, runstore).card_status("m1", Path(""))

    error = raised.value
    assert (error.message, error.error_type, str(error)) == ("repo must be absolute", None, "repo must be absolute")
    assert (workflow.asked, runstore.asked) == ([ReadCard(Path(""), "m1")], [])


def test_latest_run_status_is_the_newest_own_run_of_the_milestone():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = (statuses.latest_run_status("m1", ROOT), statuses.latest_run_status("m3", ROOT))

    assert (answers, workflow.asked, runstore.asked) == (("running", None), [], [LISTED, LISTED])


def test_run_is_live_only_for_a_live_lease():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = [statuses.run_is_live(each, ROOT) for each in ("r-m1", "r-m2", "r-m1-old", "r-nobody")]

    assert (answers, workflow.asked, runstore.asked) == ([True, False, False, False], [], [LISTED] * 4)


def test_run_status_is_the_status_of_that_run():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = (statuses.run_status("r-m2", ROOT), statuses.run_status("r-nobody", ROOT))

    assert (answers, workflow.asked, runstore.asked) == (("paused", None), [], [LISTED, LISTED])


def test_runs_milestone_only_for_the_milestones_own_run():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = [statuses.runs_milestone(each, "m1", ROOT) for each in ("r-m1", "r-story", "r-m2", "r-nobody")]

    assert (answers, workflow.asked, runstore.asked) == ([True, False, False, False], [], [LISTED] * 4)


def test_live_milestone_runs_maps_each_live_own_run():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)

    live = BoardRunstoreMilestoneStatuses(workflow, runstore).live_milestone_runs(ROOT)

    assert (live, workflow.asked, runstore.asked) == ({"m1": "r-m1"}, [], [LISTED])


def test_live_milestone_runs_is_empty_when_none_is_live():
    runstore = _listing([_run("r-m2", "m2", None, "paused", False), _run("r-story", "m1", "s1", "running", True)])

    assert BoardRunstoreMilestoneStatuses(_unused_workflow(), runstore).live_milestone_runs(ROOT) == {}


def test_live_milestone_runs_keeps_the_newest_of_two_live_own_runs():
    runstore = _listing([_run("r-new", "m1", None, "running", True), _run("r-old", "m1", None, "running", True)])

    assert BoardRunstoreMilestoneStatuses(_unused_workflow(), runstore).live_milestone_runs(ROOT) == {"m1": "r-new"}


def test_a_truthy_live_that_is_not_true_is_not_live():
    statuses = BoardRunstoreMilestoneStatuses(_unused_workflow(), _listing([_run("r-m1", "m1", None, "running", 1)]))

    assert (statuses.run_is_live("r-m1", ROOT), statuses.live_milestone_runs(ROOT)) == (False, {})


@pytest.mark.parametrize("ask", [
    lambda s: s.latest_run_status("m1", ROOT),
    lambda s: s.run_is_live("r-m1", ROOT),
    lambda s: s.run_status("r-m1", ROOT),
    lambda s: s.runs_milestone("r-m1", "m1", ROOT),
    lambda s: s.live_milestone_runs(ROOT),
    lambda s: s.own_milestone_runs(ROOT),
], ids=[
    "latest_run_status", "run_is_live", "run_status", "runs_milestone", "live_milestone_runs", "own_milestone_runs",
])
def test_a_refused_listing_raises_records_refused_error(ask: Callable[[BoardRunstoreMilestoneStatuses], object]):
    workflow = _unused_workflow()
    runstore = _Runstore(RunsRefused("StoreBusyError", "busy"))

    with pytest.raises(RecordsRefusedError) as raised:
        ask(BoardRunstoreMilestoneStatuses(workflow, runstore))

    error = raised.value
    assert (error.kind, error.message, str(error)) == ("StoreBusyError", "busy", "StoreBusyError: busy")
    assert (workflow.asked, runstore.asked) == ([], [LISTED])


def test_own_milestone_runs_lists_each_run_of_a_milestone_itself_newest_first():
    workflow = _unused_workflow()
    runstore = _listing([{**each, "branch_prefix": f"p-{each['id']}", "base_branch": f"b-{each['id']}"} for each in RUNS])

    own = BoardRunstoreMilestoneStatuses(workflow, runstore).own_milestone_runs(ROOT)

    assert (own, workflow.asked, runstore.asked) == (
        OwnRuns((
            OwnRun("r-m1", "m1", "p-r-m1", "running", live=True, base_branch="b-r-m1"),
            OwnRun("r-m2", "m2", "p-r-m2", "paused", live=False, base_branch="b-r-m2"),
            OwnRun("r-m1-old", "m1", "p-r-m1-old", "done", live=False, base_branch="b-r-m1-old"),
        )),
        [], [LISTED],
    )


ENDED = "2026-12-30T10:00:00+00:00"


@pytest.mark.parametrize("answer, expected", [
    pytest.param(EventsShown({"events": [{"ts": ENDED}], "head": 7}), datetime.fromisoformat(ENDED), id="the last event"),
    pytest.param(EventsShown({"events": [], "head": 7}), None, id="a run with no event"),
    pytest.param(EventsRefused("UnknownRunError", "no run r"), None, id="a run nobody recorded"),
])
def test_run_ended_at_is_the_time_of_the_last_event(answer, expected):
    runstore = _Events(answer)

    ended = BoardRunstoreMilestoneStatuses(_unused_workflow(), runstore).run_ended_at("r")

    assert (ended, runstore.windows) == (expected, [ShowEvents("r", False, None, None, None, tail=1, before_seq=None)])


def test_run_ended_at_of_a_store_that_refuses_raises_records_refused_error():
    with pytest.raises(RecordsRefusedError, match="busy"):
        BoardRunstoreMilestoneStatuses(_unused_workflow(), _Events(EventsRefused("StoreBusyError", "busy"))).run_ended_at("r")
