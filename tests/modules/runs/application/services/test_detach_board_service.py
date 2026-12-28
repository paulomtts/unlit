import json
from collections.abc import Sequence
from typing import Any

import pytest

from tests.fakes.edges import DATA, NOW, REPO, fresh_sandbox
from tests.fakes.fake_command_runner import a_result
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    added,
    blocked_into_a_cycle,
    events,
    wired,
)
from tests.modules.runs.builders import a_board_prefix
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.domain.errors import (
    BoardLogExistsError,
    ClaimedError,
    DependencyCycleError,
    DetachRefusedError,
    MilestoneBlockersError,
)
from unlit.modules.runs.domain.models import CheckConfig

PID = 4242
"""The pid `FakeDetacher` gives a child."""
STEM = board_stem(NOW, REPO)
BOARDS = DATA / "unlit" / "boards"
LOG = BOARDS / f"{STEM}.log"
REPORT = BOARDS / f"{STEM}.report.json"
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = BlockingIOError(11, "Resource temporarily unavailable")
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "direct",
    "isolation_warning": "bwrap is old",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
    "task_edits": EDITS,
}
PASSED = a_result()
CHECKED = a_result('{"findings": []}')
"""What `CHECK`'s command prints: a findings document with no finding."""
SUITES = [(["uv", "run", "pytest", "-q"], CHECKED), (["uv", "run", "pytest"], PASSED)]
VERIFIED = {"commands": ["uv run pytest"]}
WORKTREES = REPO / ".claude/worktrees"
DIRECTORIES = [
    str(WORKTREES / "p00000002/task-story-1-subtask-1-00000004"), str(WORKTREES / "p00000002-integrate"),
    str(WORKTREES / "p00000005/task-story-2-subtask-1-00000007"), str(WORKTREES / "p00000005-integrate"),
]
"""The worktrees of the subtasks and integrations of the first two milestones `a_board` seeds."""


def a_milestone(n: int, blocked_by: Sequence[int] = (), status: str | None = None) -> list[CardSeed]:
    """`Milestone <n>`, blocked by `Milestone <each>` of `blocked_by`, with `Story <n>` and its one subtask, each set
    to `status` when one is given."""
    return [
        CardSeed(f"Milestone {n}", blocked_by=[f"Milestone {each}" for each in blocked_by], status=status),
        CardSeed(f"Story {n}", parent=f"Milestone {n}", status=status),
        CardSeed(f"Story {n} subtask 1", parent=f"Story {n}", status=status),
    ]


def a_board(*milestones: tuple[int, tuple[int, ...]], **given: Any) -> Wired:
    """The program over `REPO` with `milestones` on its board, every card with its own short id, `uv run pytest`
    passing and the worktrees of `DIRECTORIES` held; `REPO` is located."""
    seeds = [seed for n, blocked_by in milestones for seed in a_milestone(n, blocked_by)]
    w = wired(
        cards=seeds, uuids=SPREAD_UUIDS, directories=DIRECTORIES, commands=SUITES, **given,
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def a_milestone_cycle() -> Wired:
    w = a_board((1, ()), (2, (1,)))
    blocked_into_a_cycle(w, "Milestone 1", "Milestone 2")
    return w


def two_open_blockers() -> Wired:
    return a_board((1, ()), (2, ()), (3, (1, 2)))


def held(w: Wired, claims: Sequence[str]) -> Wired:
    """`w` with `OTHER_RUN` holding `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, claims) as token:
        records.hand_off(token)
    return w


def a_claimed_board() -> Wired:
    w = a_board((1, ()))
    return held(w, (card_claim(w.ids["Milestone 1"]),))


def a_chain() -> Wired:
    return a_board((1, ()), (2, (1,)))


def detach_board(w: Wired, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix_of": a_board_prefix}
    given.update(overrides)
    return w.detach_boards().run(**given)


def the_child(w: Wired) -> Any:
    ((body, _log),) = w.fakes.detacher.spawns
    return body()


def boards() -> list[str]:
    return sorted(path.name for path in BOARDS.iterdir()) if BOARDS.exists() else []


def report() -> dict[str, Any]:
    return json.loads(REPORT.read_text(encoding="utf-8"))


@pytest.mark.parametrize("make, overrides, error", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError, id="cycle"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, id="two-open-blockers"),
    pytest.param(a_claimed_board, {}, ClaimedError, id="claim-conflict"),
    pytest.param(a_chain, {"max_concurrent": 0}, ValueError, id="max-concurrent-0"),
])
def test_a_board_preflight_refusal_detaches_nothing(make, overrides, error):
    w = make()
    written = events(w)
    with pytest.raises(error) as expected:
        w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix, **overrides)

    with pytest.raises(error) as caught:
        detach_board(w, **overrides)

    assert (
        type(caught.value), str(caught.value), boards(), w.fakes.detacher.spawns, w.fakes.detacher.signals, events(w),
    ) == (type(expected.value), str(expected.value), [], [], [], written)


def test_the_board_is_handed_to_a_child_that_has_not_run():
    w = a_chain()
    pre = w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix)

    payload = detach_board(w)

    assert (
        list(payload.items()), [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, boards(),
        LOG.read_text(encoding="utf-8"), events(w), w.agent.launches,
    ) == (
        [
            ("board", True), ("detached", True), ("pid", PID), ("log", str(LOG)), ("report", str(REPORT)),
            ("levels", pre.levels_payload),
        ],
        [LOG], ["go"], [LOG.name], "", [], [],
    )


def test_the_board_child_writes_the_envelope_a_foreground_board_run_answers():
    answer = a_chain().board_runs().run(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix, **VERIFIED)
    fresh_sandbox()
    w = a_chain()
    detach_board(w, **VERIFIED)

    returned = the_child(w)

    assert (returned, REPORT.read_text(encoding="utf-8"), answer["ok"]) == (None, ok_report(answer) + "\n", True)


def test_the_board_child_forwards_every_run_argument_to_each_milestone():
    w = a_chain()
    detach_board(w, max_concurrent=3, **EVERY_ARGUMENT)

    the_child(w)

    runs = {entry["milestone_id"]: w.run(entry["run_id"]) for entry in report()["data"]["milestones"]}
    forwarded = {
        milestone: (
            run.base_branch, run.branch_prefix, run.config.verify, run.config.allow_no_verification, run.config.launcher,
            run.config.isolation_warning, run.config.harness_timeout, run.config.harness_timeouts,
            run.config.max_limit_wait_hours, run.config.check, run.config.task_edits, run.config.max_concurrent_stories,
        )
        for milestone, run in runs.items() if run is not None
    }
    common = (
        ["uv run pytest"], True, "direct", "bwrap is old", 600.0, {"review": 900.0}, 6.0, CHECK, EDITS, 3,
    )
    first, second = w.ids["Milestone 1"], w.ids["Milestone 2"]
    assert (forwarded, report()["data"]["ok"]) == (
        {
            first: ("main", a_prefix(first), *common),
            second: (f"{a_prefix(first)}-integrate", a_prefix(second), *common),
        },
        True,
    )


def a_prefix(card_id: str) -> str:
    return f"p{card_id[:8]}"


def a_late_claim(w: Wired) -> str:
    held(w, (card_claim(w.ids["Milestone 1"]),))
    return "ClaimedError: "


def a_late_misshapen_story(w: Wired) -> str:
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1")])
    return "CardShapeError: "


@pytest.mark.parametrize("raised", [
    pytest.param(a_late_misshapen_story, id="milestone-raises"),
    pytest.param(a_late_claim, id="late-claim"),
])
def test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope(raised):
    w = a_chain()
    detach_board(w)
    error = raised(w)

    the_child(w)

    first, second = w.ids["Milestone 1"], w.ids["Milestone 2"]
    written = report()
    entries = written["data"]["milestones"]
    reason = entries[0].get("reason", "")
    assert (written["ok"], written["data"]["ok"], [entry["milestone_id"] for entry in entries], sorted(entries[0]),
            entries[0]["status"], reason.startswith(error), entries[1],
            {"change": "set_aside", "milestone_id": first, "detail": reason} in written["data"]["changes"]) == (
        True, False, [first, second], ["milestone_id", "reason", "status"], "blocked", True,
        {"milestone_id": second, "status": "blocked", "blocked_by": [first]}, True,
    ), entries


def test_an_unreported_board_engine_error_writes_no_report():
    w = a_chain()
    bug = SystemExit("engine bug")
    w.fakes.commands.answers.insert(0, (["uv", "run", "pytest"], bug))
    detach_board(w, commands=["uv run pytest"])

    with pytest.raises(SystemExit) as caught:
        the_child(w)

    assert (caught.value, boards()) == (bug, [LOG.name])


def test_a_board_with_nothing_open_still_hands_off():
    w = wired(cards=a_milestone(1, status="done"), uuids=SPREAD_UUIDS)
    w.app.ports.runs.records.locate(REPO)

    payload = detach_board(w)
    the_child(w)

    assert (payload["levels"], w.fakes.detacher.signals, report(), events(w), w.agent.launches) == (
        [], ["go"],
        {"ok": True, "data": {"ok": True, "board": True, "levels": [], "milestones": [], "changes": []}}, [], [],
    )


def test_an_existing_board_log_is_refused_and_nothing_is_detached():
    w = a_chain()
    BOARDS.mkdir(parents=True)
    LOG.write_text("an earlier board\n", encoding="utf-8")

    with pytest.raises(BoardLogExistsError) as caught:
        detach_board(w)

    assert (caught.value.log, isinstance(caught.value, ValueError), LOG.read_text(encoding="utf-8"),
            w.fakes.detacher.spawns, boards()) == (LOG, True, "an earlier board\n", [], [LOG.name])


def test_a_refused_board_detach_raises_and_lets_nothing_go():
    w = a_chain()
    w.fakes.detacher.refusal = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_board(w)

    assert ((caught.value.kind, caught.value.message), [log for _body, log in w.fakes.detacher.spawns],
            w.fakes.detacher.signals, boards()) == (
        ("BlockingIOError", "[Errno 11] Resource temporarily unavailable"), [LOG], [], [LOG.name],
    )


def test_a_detached_board_run_is_live():
    w = a_board((1, ()))
    first = w.ids["Milestone 1"]
    returned = detach_board(w, **VERIFIED)
    second = added(w, a_milestone(2))["Milestone 2"]

    the_child(w)

    data = report()["data"]
    assert (
        [(entry["milestone_id"], entry["status"]) for entry in data["milestones"]], data["ok"], data["changes"],
        returned["levels"],
    ) == (
        [(first, "done"), (second, "done")], True, [{"change": "joined", "milestone_id": second, "detail": ""}],
        [{"level": 0, "milestones": [first]}],
    )


def test_a_board_child_that_may_end_with_its_session_is_warned_of_in_the_answer():
    w = a_chain()
    w.fakes.detacher.warning = "it may end"

    payload = detach_board(w)

    assert (payload["warnings"], w.fakes.detacher.signals) == (["it may end"], ["go"])
