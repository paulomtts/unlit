import asyncio
import threading
from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import board_prefix, board_tip, seed_board_milestone
from tests.modules.runs.application.services.story_rig import CLEAN_MERGE, NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.steps import SubtaskDrive

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
HANG_GUARD = 30.0
S1, S2, S3 = a_plan_id(511), a_plan_id(521), a_plan_id(531)
STORIES = {901: 51, 902: 52, 903: 53}
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}


class RecordingMilestones:
    """A `MilestoneRun` that notes each call's keyword arguments, then raises `raises[id]` for a milestone that has an
    entry, waits on `held` for one in `waiting`, answers `answers[id]` when there is one, and otherwise delegates to
    `run`."""

    def __init__(self, run: Any = None) -> None:
        self.run = run
        self.calls: dict[str, dict[str, Any]] = {}
        self.raises: dict[str, BaseException] = {}
        self.answers: dict[str, dict[str, Any]] = {}
        self.waiting: set[str] = set()
        self.held = asyncio.Event()

    async def __call__(self, milestone: str, **given: Any) -> dict[str, Any]:
        self.calls[milestone] = given
        if milestone in self.raises:
            raise self.raises[milestone]
        if milestone in self.waiting:
            await self.held.wait()
        if milestone in self.answers:
            return self.answers[milestone]
        return await self.run(milestone, **given)


def a_board(*milestones: tuple[int, tuple[int, ...]], done: tuple[int, ...] = ()) -> Rig:
    rig = a_bare_rig()
    for n, blocked_by in milestones:
        seed_board_milestone(rig.board.board, n, STORIES[n], blocked_by=blocked_by, status="done" if n in done else "todo")
        rig.steps.merges[board_tip(rig.board.board, n, STORIES[n])] = CLEAN_MERGE
    for n in done:
        rig.steps.refs[f"refs/heads/{board_prefix(n)}-integrate"] = False
    return rig


def run_board(rig: Rig, milestones: Any = None, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix}
    given.update(overrides)
    return rig.board_runs(milestones).run(**given)


def statuses(payload: dict[str, Any]) -> list[tuple[str, str]]:
    return [(entry["milestone_id"], entry["status"]) for entry in payload["milestones"]]


def test_a_board_with_nothing_open_is_ok_and_runs_nothing():
    rig = a_bare_rig()

    payload = run_board(rig)

    assert (payload, rig.runs(), rig.graph.graphs) == (
        {"ok": True, "board": True, "levels": [], "milestones": []}, [], [],
    )


def test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one():
    rig = a_bare_rig()
    pre = rig.board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)

    async def inside() -> dict[str, Any]:
        return rig.board_runs().engine(pre)

    assert asyncio.run(inside()) == {"ok": True, "board": True, "levels": [], "milestones": []}


def test_a_preflight_refusal_starts_no_milestone():
    rig = a_board((901, ()), (902, ()))
    rig.records.claims = (ClaimHolder(key=f"card:{M2}", run_id="20260930T075900Z-0000beef", pid=4242, host="box",
                                      heartbeat_at=NOW),)
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    with pytest.raises(ClaimedError):
        run_board(rig, milestones)

    assert (milestones.calls, rig.runs(), rig.graph.graphs) == ({}, [], [])


def test_every_milestone_runs_on_one_shared_semaphore():
    rig = a_board((901, ()), (902, ()))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(rig, milestones, max_concurrent=2)

    shared = [given["slots"] for given in milestones.calls.values()]
    after_run = shared[0].locked()

    async def acquired() -> list[bool]:
        held = []
        for _ in range(2):
            await shared[0].acquire()
            held.append(shared[0].locked())
        return held

    assert (statuses(payload), shared[0] is shared[1], after_run, asyncio.run(acquired())) == (
        [(M1, "done"), (M2, "done")], True, False, [False, True],
    )


def test_every_run_argument_reaches_each_milestone():
    rig = a_board((901, ()), (902, (901,)))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(
        rig, milestones, max_concurrent=3, commands=["uv run pytest"], allow_no_verification=True, launcher="bwrap",
        isolation_warning="bwrap is old", harness_timeout=600.0, harness_timeouts={"review": 900.0},
        max_limit_wait_hours=6.0, checks=CHECK, task_edits=EDITS,
    )

    common = {
        "root": ROOT, "commands": ["uv run pytest"], "allow_no_verification": True, "launcher": "bwrap",
        "isolation_warning": "bwrap is old", "max_concurrent": 3, "harness_timeout": 600.0,
        "harness_timeouts": {"review": 900.0}, "max_limit_wait_hours": 6.0, "checks": CHECK, "task_edits": EDITS,
    }
    called = {milestone: {key: value for key, value in given.items() if key != "slots"}
              for milestone, given in milestones.calls.items()}
    assert (statuses(payload), called) == (
        [(M1, "done"), (M2, "done")],
        {
            M1: {**common, "base_branch": "main", "branch_prefix": board_prefix(901)},
            M2: {**common, "base_branch": f"{board_prefix(901)}-integrate", "branch_prefix": board_prefix(902)},
        },
    )
    assert [(run.config.launcher, run.config.isolation_warning) for run in rig.runs()] == [("bwrap", "bwrap is old")] * 4
    assert [run.config.check for run in rig.runs()] == [CHECK] * 4
    assert [run.config.task_edits for run in rig.runs()] == [EDITS] * 4


def test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents():
    rig = a_board((901, ()), (902, ()), (903, (901,)))
    rig.board.failing.add(M1)

    payload = run_board(rig)

    assert (payload["ok"], statuses(payload), payload["milestones"][0], payload["milestones"][2]) == (
        False,
        [(M1, "escalated"), (M2, "done"), (M3, "blocked")],
        {"milestone_id": M1, "status": "escalated", "error": f"BoardError: card {M1} is failing"},
        {"milestone_id": M3, "status": "blocked", "blocked_by": [M1]},
    )
    assert [run.milestone_id for run in rig.runs()] == [M2, M2]


def test_a_milestone_that_does_not_finish_done_blocks_its_dependent():
    rig = a_board((901, ()), (902, (901,)))
    rig.driver.drives[S1] = ESCALATED

    payload = run_board(rig)

    assert (payload["ok"], statuses(payload), payload["milestones"][0]["escalated"], payload["milestones"][1]) == (
        False, [(M1, "escalated"), (M2, "blocked")], True, {"milestone_id": M2, "status": "blocked", "blocked_by": [M1]},
    )


def a_two_blocker_preflight(rig: Rig) -> BoardPreflight:
    nodes = {node.id: node for node in rig.board.roots(repo_dir=ROOT)}
    m1, m2, m3 = nodes[M1], nodes[M2], nodes[M3]
    return BoardPreflight(
        root=ROOT,
        base_branch="main",
        max_concurrent=1,
        levels=[[m1, m2], [m3]],
        milestones=[m1, m2, m3],
        prefixes={M1: board_prefix(901), M2: board_prefix(902), M3: board_prefix(903)},
        bases={M1: "main", M2: "main", M3: "main"},
        levels_payload=[{"level": 0, "milestones": [M1, M2]}, {"level": 1, "milestones": [M3]}],
    )


@pytest.mark.parametrize("second, called, third", [
    pytest.param({"done": True}, [M1, M2, M3], {"milestone_id": M3, "status": "done", "done": True}, id="both-done"),
    pytest.param({"escalated": True}, [M1, M2], {"milestone_id": M3, "status": "blocked", "blocked_by": [M2]},
                 id="one-unclean"),
])
def test_a_two_blocker_milestone(second, called, third):
    rig = a_board((901, ()), (902, ()), (903, (901, 902)))
    milestones = RecordingMilestones()
    milestones.answers = {M1: {"done": True}, M2: second, M3: {"done": True}}

    payload = rig.board_runs(milestones).engine(a_two_blocker_preflight(rig))

    assert (list(milestones.calls), payload["milestones"][2]) == (called, third)


def test_an_already_done_blocker_is_satisfied():
    rig = a_board((901, ()), (902, (901,)), done=(901,))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(rig, milestones)

    assert (payload["ok"], statuses(payload), milestones.calls[M2]["base_branch"]) == (True, [(M2, "done")], "main")


def test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run():
    rig = a_board((901, ()), (902, (901,)), (903, ()))

    payload = run_board(rig)

    assert (payload["levels"], statuses(payload)) == (
        [{"level": 0, "milestones": [M1, M3]}, {"level": 1, "milestones": [M2]}],
        [(M1, "done"), (M3, "done"), (M2, "done")],
    )
    assert sorted({run.id for run in rig.runs()}) == sorted(mint_run_id(each, NOW) for each in (M1, M2, M3))
    assert all(entry["run_id"] == mint_run_id(entry["milestone_id"], NOW) for entry in payload["milestones"])


def test_a_base_exception_from_one_milestone_ends_the_board_and_propagates():
    rig = a_board((901, ()), (902, ()))
    milestones = RecordingMilestones()
    killed = Killed()
    milestones.raises[M1] = killed
    milestones.waiting.add(M2)

    with pytest.raises(Killed) as caught:
        run_board(rig, milestones)

    assert (caught.value, sorted(milestones.calls), milestones.held.is_set()) == (killed, sorted([M1, M2]), False)


def test_engine_reads_nothing_from_the_board_again():
    rig = a_board((901, ()), (902, (901,)))
    pre = rig.board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)
    read = list(rig.board.board.calls)
    milestones = RecordingMilestones()
    milestones.answers = {M1: {"done": True}, M2: {"done": True}}

    payload = rig.board_runs(milestones).engine(pre)

    assert (payload["ok"], rig.board.board.calls, list(milestones.calls)) == (True, read, [M1, M2])


def test_engine_gives_the_payload_run_gives():
    first, second = a_board((901, ()), (902, (901,))), a_board((901, ()), (902, (901,)))

    through_run = run_board(first)
    pre = second.board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)
    through_engine = second.board_runs().engine(pre)

    assert (through_engine, through_engine["ok"]) == (through_run, True)


def test_a_board_run_without_a_limit_wait_hands_zero_to_each_milestone():
    rig = a_board((901, ()), (902, (901,)))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    run_board(rig, milestones)

    assert [given["max_limit_wait_hours"] for given in milestones.calls.values()] == [0.0, 0.0]


def test_a_board_run_without_harness_timeouts_hands_none_to_each_milestone():
    rig = a_board((901, ()), (902, (901,)))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    run_board(rig, milestones)

    assert [(given["harness_timeout"], given["harness_timeouts"]) for given in milestones.calls.values()] == [
        (None, None), (None, None),
    ]


def test_milestones_start_up_one_at_a_time_in_the_order_they_are_dispatched():
    rig = a_board((901, ()), (902, ()))
    entered, go = threading.Event(), threading.Event()
    refreshes: list[str] = []
    real = rig.steps.refresh_repository

    def held(repo: Path) -> bool:
        refreshes.append("entered")
        if not entered.is_set():
            entered.set()
            assert go.wait(HANG_GUARD)
        return real(repo)

    rig.steps.refresh_repository = held
    runs = rig.milestone_runs()

    async def both() -> list[str]:
        started = [
            asyncio.create_task(runs.run_async(
                milestone, root=ROOT, base_branch="main", branch_prefix=board_prefix(n), slots=asyncio.Semaphore(1),
            ))
            for milestone, n in ((M1, 901), (M2, 902))
        ]
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        for _ in range(100):
            await asyncio.sleep(0)
        while_held = list(refreshes)
        go.set()
        await asyncio.gather(*started)
        return while_held

    while_held = asyncio.run(both())

    assert (while_held, refreshes) == (["entered"], ["entered", "entered"])
    assert [run.id for run in rig.runs() if run.status == "started"] == [mint_run_id(each, NOW) for each in (M1, M2)]

