import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.modules.runs.application.services.board_seeds import board_prefix, board_tip, seed_board_milestone
from tests.modules.runs.application.services.story_rig import CLEAN_MERGE, NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardLogExistsError,
    ClaimedError,
    DependencyCycleError,
    DetachRefusedError,
    MilestoneBlockersError,
)
from unlit.modules.runs.domain.models import CheckConfig

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
STORIES = {901: 51, 902: 52, 903: 53}
PID = 4242
STEM = board_stem(NOW, ROOT)
LOG = Path(f"/data/boards/{STEM}.log")
REPORT = Path(f"/data/boards/{STEM}.report.json")
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "bwrap is old",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
    "task_edits": EDITS,
}


class RecordingMilestones:
    """A `MilestoneRun` that notes each call's keyword arguments, then raises `raises[id]` for a milestone that has an
    entry, and otherwise delegates to `run`."""

    def __init__(self, run: Any) -> None:
        self.run = run
        self.calls: dict[str, dict[str, Any]] = {}
        self.raises: dict[str, BaseException] = {}

    async def __call__(self, milestone: str, **given: Any) -> dict[str, Any]:
        self.calls[milestone] = given
        if milestone in self.raises:
            raise self.raises[milestone]
        return await self.run(milestone, **given)


class RaisingGraph(FakeGraphRunner):
    """A `GraphRunner` whose every run appends its nodes to `graphs`, then raises `error`."""

    def __init__(self, error: Exception) -> None:
        super().__init__()
        self.error = error

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        self.graphs.append(tuple(nodes))
        raise self.error


def a_board(*milestones: tuple[int, tuple[int, ...]]) -> Rig:
    rig = a_bare_rig()
    for n, blocked_by in milestones:
        seed_board_milestone(rig.board.board, n, STORIES[n], blocked_by=blocked_by)
        rig.steps.merges[board_tip(rig.board.board, n, STORIES[n])] = CLEAN_MERGE
    return rig


def a_milestone_cycle() -> Rig:
    return a_board((901, (902,)), (902, (901,)))


def two_open_blockers() -> Rig:
    return a_board((901, ()), (902, ()), (903, (901, 902)))


def a_claimed_board() -> Rig:
    rig = a_board((901, ()))
    rig.records.claims = (ClaimHolder(key=f"card:{M1}", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=NOW),)
    return rig


def a_chain() -> Rig:
    return a_board((901, ()), (902, (901,)))


def detach_board(rig: Rig, milestones: RecordingMilestones | None = None, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix}
    given.update(overrides)
    return rig.detach_boards(milestones).run(**given)


def names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


@pytest.mark.parametrize("make, overrides, error", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError, id="cycle"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, id="two-open-blockers"),
    pytest.param(a_claimed_board, {}, ClaimedError, id="claim-conflict"),
    pytest.param(a_chain, {"max_concurrent": 0}, ValueError, id="max-concurrent-0"),
])
def test_a_board_preflight_refusal_detaches_nothing(make, overrides, error):
    rig, foreground = make(), make()
    with pytest.raises(error) as expected:
        foreground.board_preflights().preflight(
            root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix, **overrides,
        )

    with pytest.raises(error) as caught:
        detach_board(rig, **overrides)

    assert (
        type(caught.value), str(caught.value), {"open_board_log", "detach"} & set(names(rig)), rig.runs(),
        rig.detacher.bodies,
    ) == (type(expected.value), str(expected.value), set(), [], [])


def test_the_board_is_handed_to_a_child_that_has_not_run():
    rig = a_chain()
    pre = a_chain().board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)

    payload = detach_board(rig)

    assert (list(payload.items()), rig.detacher.journal[-3:], rig.runs(), rig.detacher.reports, rig.graph.graphs) == (
        [
            ("board", True), ("detached", True), ("pid", PID), ("log", str(LOG)), ("report", str(REPORT)),
            ("levels", pre.levels_payload),
        ],
        [("open_board_log", STEM), ("detach", LOG), ("go", PID)],
        [],
        {},
        [],
    )


def test_the_board_child_writes_the_envelope_a_foreground_board_run_answers():
    rig, foreground = a_chain(), a_chain()
    answer = foreground.board_runs().run(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)
    detach_board(rig)

    rig.detacher.bodies[0]()

    assert (rig.detacher.reports, answer["ok"], rig.journal[-1]) == ({REPORT: ok_report(answer)}, True, (
        "write_report", REPORT, ok_report(answer),
    ))


def test_the_board_child_forwards_every_run_argument_to_each_milestone():
    rig = a_chain()
    milestones = RecordingMilestones(rig.milestone_runs().run_async)
    detach_board(rig, milestones, max_concurrent=3, **EVERY_ARGUMENT)

    rig.detacher.bodies[0]()

    common = {"root": ROOT, **EVERY_ARGUMENT, "max_concurrent": 3}
    called = {milestone: {key: value for key, value in given.items() if key != "slots"}
              for milestone, given in milestones.calls.items()}
    assert (called, json.loads(rig.detacher.reports[REPORT])["data"]["ok"]) == (
        {
            M1: {**common, "base_branch": "main", "branch_prefix": board_prefix(901)},
            M2: {**common, "base_branch": f"{board_prefix(901)}-integrate", "branch_prefix": board_prefix(902)},
        },
        True,
    )


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("boom"), id="milestone-raises"),
    pytest.param(ClaimedError(ClaimHolder(key=f"card:{M1}", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=NOW), NOW),
                 id="late-claim"),
])
def test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope(raised):
    rig = a_chain()
    milestones = RecordingMilestones(rig.milestone_runs().run_async)
    milestones.raises[M1] = raised
    detach_board(rig, milestones)

    rig.detacher.bodies[0]()

    report = json.loads(rig.detacher.reports[REPORT])
    assert (report["ok"], report["data"]["ok"], report["data"]["milestones"]) == (
        True,
        False,
        [
            {"milestone_id": M1, "status": "escalated", "error": f"{type(raised).__name__}: {raised}"},
            {"milestone_id": M2, "status": "blocked", "blocked_by": [M1]},
        ],
    )


def test_a_reported_board_engine_error_is_an_error_report():
    rig = a_chain()
    rig.graph = RaisingGraph(ValueError("x"))
    detach_board(rig)

    answer = rig.detacher.bodies[0]()

    assert (answer, json.loads(rig.detacher.reports[REPORT])) == (
        None, {"ok": False, "error": {"type": "ValueError", "message": "x"}},
    )


def test_an_unreported_board_engine_error_writes_no_report():
    rig = a_chain()
    bug = RuntimeError("engine bug")
    rig.graph = RaisingGraph(bug)
    detach_board(rig)

    with pytest.raises(RuntimeError) as caught:
        rig.detacher.bodies[0]()

    assert (caught.value, rig.detacher.reports, "write_report" in names(rig)) == (bug, {}, False)


def test_a_board_with_nothing_open_still_hands_off():
    rig = a_bare_rig()

    payload = detach_board(rig)
    rig.detacher.bodies[0]()

    assert (
        payload["levels"], names(rig).count("detach"), names(rig).count("go"),
        json.loads(rig.detacher.reports[REPORT]), rig.runs(), rig.graph.graphs,
    ) == (
        [], 1, 1, {"ok": True, "data": {"ok": True, "board": True, "levels": [], "milestones": []}}, [], [],
    )


def test_an_existing_board_log_is_refused_and_nothing_is_detached():
    rig = a_chain()
    rig.detacher.taken.add(STEM)

    with pytest.raises(BoardLogExistsError) as caught:
        detach_board(rig)

    assert (caught.value.log, isinstance(caught.value, ValueError), rig.detacher.journal[-1], rig.detacher.bodies,
            rig.detacher.reports) == (LOG, True, ("open_board_log", STEM), [], {})


def test_a_refused_board_detach_raises_and_lets_nothing_go():
    rig = a_chain()
    rig.detacher.refusals["detach"] = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_board(rig)

    assert (caught.value, rig.detacher.journal[-2:], "go" in names(rig), rig.detacher.reports) == (
        REFUSED, [("open_board_log", STEM), ("detach", LOG)], False, {},
    )
