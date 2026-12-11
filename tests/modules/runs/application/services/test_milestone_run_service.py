import asyncio
import json
import shlex
import threading
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, NOW, REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Passes, Play, ScriptedAgent
from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, branch_of, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    MILESTONE_RUN_ID,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_recorded_milestone_run,
    post,
    run_end,
    started_run,
)
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, git, wired
from tests.modules.runs.builders import a_checkpoint, a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated, compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import BoardLockError, WorkflowStepError
from unlit.modules.runs.domain.models import CheckConfig, Run
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict

C, C1 = a_plan_id(3), a_plan_id(31)
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
STOPPED_AT_REVIEW = SubtaskDrive("stopped", before_phase="review")
RED = SuiteVerdict("failed", "verification failed: uv run pytest — exit 1 — 1 failed")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
RELAUNCH = f"unlit run --milestone {MILESTONE} --branch-prefix {PREFIX} --base-branch main"
INTEGRATE_NAMES = frozenset({"integrations", "merge_tip", "verify_suite"})
TURN_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest=TASK_DIGEST, run_id=MILESTONE_RUN_ID)
STALE_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest="task-digest-0", run_id=MILESTONE_RUN_ID)


def requesting(*commands: Command, answer: SubtaskDrive) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        for command in commands:
            stop.request(command)
        return answer

    return drive


def a_based_rig() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    rig.steps.refs.update({A2_BRANCH: True, B1_BRANCH: True})
    rig.steps.merges[branch_of(rig.board.board, C1)] = CLEAN_MERGE
    return rig


def base_of_c(rig: Rig) -> dict[str, Any]:
    return {"story": C, "branch": f"{PREFIX}/base-{C[:8]}", "blockers": [A, B]}


def refused(key: str, card: str) -> str:
    return f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: the board lock is busy"


def finish_on_board(rig: Rig, *card_ids: str) -> None:
    for card_id in card_ids:
        rig.board.board.cards[card_id].status = "done"


def driven_on(rig: Rig) -> list[tuple[str, str]]:
    return [(entry[1], entry[3].base_branch) for entry in rig.driven()]


def run_ends(rig: Rig) -> list[str]:
    return [write[2] for write in rig.posts() if write[1] == MILESTONE]


HANG_GUARD = 30.0
BLOCKED = Answers({"unresolved_blockers": ["b1"]})
"""The review that leaves a blocker, so its subtask's walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
GREEN_SUITE, RED_SUITE = a_result(), a_result("1 failed", 1)
NO_FINDINGS = (["uv", "run", "pytest", "-q"], a_result('{"findings": []}'))
"""The command of `CHECK`, printing a findings document with no finding."""
BOTH_WRITE = "IMPLEMENTATION.md"
"""The file every implementing agent writes, so the branches of two stories that do not depend on each other conflict."""
INTEGRATED_BRANCH = integration_branch(PREFIX)
INTEGRATED_WORKTREE = worktree_for(REPO, INTEGRATED_BRANCH)
Call = Callable[[], object]


class CallingAgent(ScriptedAgent):
    """A scripted agent that calls `calls[card, phase]`, when there is one, before it plays a launch of `phase` for the
    card id `card`."""

    def __init__(self, plays: Mapping[str, Sequence[Play]], calls: Mapping[tuple[str, str], Call]) -> None:
        super().__init__(plays)
        self.calls = dict(calls)

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        attempt = stdout_path.parent
        self.calls.get((attempt.parent.name, attempt.name.partition(".")[0]), lambda: None)()
        return super().play(argv, cwd, stdout_path)


class DoneClock(FakeClock):
    """A clock at `NOW` that calls `call` once, at its first reading after the card titled `title` is `done` on the board
    of `w`."""

    def __init__(self, w: Wired, title: str, call: Call) -> None:
        super().__init__(NOW)
        self.w = w
        self.title = title
        self.call: Call | None = call

    def now(self) -> Any:
        call = self.call
        if call is not None and self.w.statuses()[self.title] == "done":
            self.call = None
            call()
        return super().now()


def a_story(title: str, *subtasks: str, blocked_by: Sequence[str] = (), done: Sequence[str] = ()) -> list[CardSeed]:
    """The seeds of the story `title` of the milestone `M`, blocked by the stories `blocked_by`, with `subtasks`, each
    blocked by the one before it; each card titled in `done` is `done`."""
    return [
        CardSeed(title, parent="M", blocked_by=blocked_by, status="done" if title in done else None),
        *(
            CardSeed(each, parent=title, blocked_by=subtasks[k - 1:k] if k else (), status="done" if each in done else None)
            for k, each in enumerate(subtasks)
        ),
    ]


def a_board(*stories: Sequence[CardSeed]) -> Wired:
    """The program over `REPO` at `NOW` with the milestone `M` and `stories` on its board, every card with its own short
    id, every worktree a run of `M` may cut a directory of the command runner, and `bwrap` able to start; `REPO` is
    located."""
    w = wired(
        cards=[CardSeed("M"), *(seed for seeds in stories for seed in seeds)], uuids=SPREAD_UUIDS, probes={"bwrap": 0},
    )
    w.fakes.commands.directories.update(
        str(worktree_for(REPO, name))
        for name in (INTEGRATED_BRANCH, *(of(w, title) for of in (branch, base) for title in w.ids))
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def two_stories() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`) and `B` (`b1`)."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))


def two_stories_and_their_dependent() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`), `B` (`b1`), and `C` (`c1`) blocked by both."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1"), a_story("C", "c1", blocked_by=["A", "B"]))


def branch(w: Wired, title: str) -> str:
    """The branch of the subtask `title`."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))


def base(w: Wired, title: str) -> str:
    """The branch of the merged base of the story `title`."""
    return f"{PREFIX}/base-{w.ids[title][:8]}"


def finished(w: Wired, *subtasks: str) -> None:
    """The branch of each of `subtasks`, cut from `main` with one commit that adds `<subtask>.txt`."""
    for title in subtasks:
        git(REPO, "checkout", "-q", "-b", branch(w, title), "main")
        (REPO / f"{title}.txt").write_text(f"{title}\n", encoding="utf-8")
        git(REPO, "add", "--all")
        git(REPO, "commit", "-q", "-m", f"finish {title}")
    git(REPO, "checkout", "-q", "main")


def playing(
    w: Wired,
    plays: Mapping[str, Sequence[Play]] | None = None,
    calls: Mapping[tuple[str, str], Call] | None = None,
) -> None:
    """`w` launches from now on an agent that plays `plays` and makes `calls`, each keyed by a card's title and a
    phase."""
    by_card = {(w.ids[title], phase): call for (title, phase), call in (calls or {}).items()}
    w.fakes.launcher.agent = CallingAgent(plays or {}, by_card)


def verifying(w: Wired, *answers: object) -> None:
    """The suite `true` answers `answers` from now on, one a run, its last one repeating."""
    w.fakes.commands.answers = [(["true"], list(answers))]


def run_of_m(w: Wired) -> dict[str, Any]:
    """What a fresh run of `M` is asked with: `REPO`, `main`, `PREFIX` and the suite `true`."""
    return {"milestone": w.ids.get("M", "M"), "root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}


def run_milestone(w: Wired, **overrides: Any) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`."""
    return w.milestone_runs().run(**{**run_of_m(w), **overrides})


def run_id(w: Wired) -> str:
    return mint_run_id(w.ids["M"], NOW)


def ask(w: Wired, *commands: Command) -> None:
    """Ask each of `commands` of the held run of `M` through the real controller, in order."""
    for command in commands:
        answer = w.runs.cancel(CancelRun(run_id(w), REPO)) if command == "cancel" else w.runs.pause(PauseRun(run_id(w), REPO))
        assert isinstance(answer, ControlRequested), answer


def run_asked_at_the_start(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of after it was recorded and before any lane
    started."""

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        ask(w, *commands)
        return w.supervisors(run, poster)

    return w.milestone_runs(supervisors).run(**run_of_m(w))


def run_asked_during_a_blocked_review(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of while the review of `a1`, which leaves a blocker,
    ran."""
    playing(w, {"review": [BLOCKED]}, {("a1", "review"): partial(ask, w, *commands)})
    return run_milestone(w)


def run_asked_after_the_last_drive(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of after the walk of `b1`, the last one, ended and
    before its lane did."""
    w.fakes.clock = DoneClock(w, "b1", partial(ask, w, *commands))
    return run_milestone(w)


def stored(w: Wired, run: str | None = None) -> Run:
    """The run `run` as the store holds it now; the run of `M` at `NOW` when none is given."""
    found = w.run(run_id(w) if run is None else run)
    assert found is not None
    return found


def written(w: Wired, *kinds: str) -> list[dict[str, Any]]:
    """What each event of `kinds` the store took says, of every run, oldest first."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT kind, payload FROM events ORDER BY seq").fetchall()
    return [json.loads(row["payload"]) for row in rows if row["kind"] in kinds]


def run_rows(w: Wired) -> list[str]:
    """The status of each run row the store took, of every run, oldest first."""
    return [row["status"] for row in written(w, "run_upsert")]


def launched(w: Wired) -> list[str]:
    """The title of each subtask an agent was launched for, in the order of their first launches."""
    titles = {card: title for title, card in w.ids.items() if title.islower()}
    agent = w.fakes.launcher.agent
    assert agent is not None
    cards = dict.fromkeys(launch.brief.parent.parent.name for launch in agent.launches)
    return [titles[card] for card in cards if card in titles]


def driven(w: Wired) -> list[tuple[str, str]]:
    """Each subtask of `launched` with the branch the store says it is based on."""
    bases = {row.card_id: row.base_branch for story in stored(w).stories for row in story.subtasks}
    return [(title, bases[w.ids[title]]) for title in launched(w)]


def suites(w: Wired) -> list[str]:
    """The folder of each run of the suite `true`, in order."""
    return [cwd for argv, cwd, _ in w.fakes.commands.calls if argv == ["true"]]


def merged_into_the_integration(w: Wired) -> list[str]:
    """The branch each merge commit of the integration branch's first-parent line took in, oldest first; empty when there
    is no such branch."""
    if not git(REPO, "branch", "--list", INTEGRATED_BRANCH).strip():
        return []
    subjects = git(REPO, "log", "--first-parent", "--merges", "--reverse", "--format=%s", INTEGRATED_BRANCH)
    return [subject.split("'")[1] for subject in subjects.splitlines()]


def ended(w: Wired, report: dict[str, Any], total: int) -> str:
    """The run-end comment of the run of `M` that answered `report`, `total` subtasks planned."""
    [token] = [row["token"] for row in written(w, "lease_acquired")]
    return compose_run_end(
        run_id=run_id(w), milestone_id=w.ids["M"], token=token, payload={**report, "total": total},
        branch_prefix=PREFIX, base_branch="main",
    ).body


def integrated(w: Wired, *, resolved: Sequence[str]) -> dict[str, Any]:
    """The `integrated` of a report that merged `A` and `B`, the conflicts of the stories `resolved` resolved."""
    return {
        "branch": INTEGRATED_BRANCH, "worktree": str(INTEGRATED_WORKTREE), "merged": [w.ids["A"], w.ids["B"]],
        "resolved": [w.ids[title] for title in resolved],
    }


def the_base_of_c(w: Wired) -> dict[str, Any]:
    return {"story": w.ids["C"], "branch": base(w, "C"), "blockers": [w.ids["A"], w.ids["B"]]}


def data_files() -> list[Path]:
    """Every file of the data folder."""
    return sorted(path for path in DATA.rglob("*") if path.is_file())


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="bound-zero"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="bound-negative"),
    pytest.param({"milestone": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-milestone"),
    pytest.param({"base_branch": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-base"),
    pytest.param({"branch_prefix": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-prefix"),
])
def test_a_fresh_run_with_bad_arguments_is_refused_before_anything(overrides, message):
    w = wired()
    before = data_files()

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        run_milestone(w, **overrides)

    assert (str(caught.value), data_files(), w.fakes.clock.reads, w.agent.launches) == (message, before, 0, [])


def test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one():
    w = wired()
    before = data_files()

    async def inside() -> str:
        with pytest.raises(ValueError, match="max_concurrent") as caught:
            run_milestone(w, max_concurrent=0)
        return str(caught.value)

    assert (asyncio.run(inside()), data_files()) == ("max_concurrent must be at least 1, got 0", before)


def test_a_clean_milestone_run_drives_in_order_integrates_and_reports():
    w = two_stories()

    report = run_milestone(w)

    assert list(report.items()) == [
        ("done", True),
        ("run_id", run_id(w)),
        ("levels", [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}]),
        ("completed", [w.ids["a1"], w.ids["a2"], w.ids["b1"]]),
        ("tips", [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}]),
        ("warnings", []),
        ("integrated", integrated(w, resolved=["B"])),
    ]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", "main")]
    assert merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]
    assert list(dict.fromkeys(suites(w))) == [
        str(worktree_for(REPO, name)) for name in (branch(w, "a1"), branch(w, "a2"), branch(w, "b1"), INTEGRATED_BRANCH)
    ]
    assert [(row["id"], row["milestone_id"], row["status"]) for row in written(w, "run_upsert")] == [
        (run_id(w), w.ids["M"], "started"), (run_id(w), w.ids["M"], "done"),
    ]
    assert [(row.get("card_id"), row["status"]) for row in written(w, "run_upsert", "story_upsert")[-2:]] == [
        ("integrate", "done"), (None, "done"),
    ]
    assert w.app.ports.runs.records.live_lease(run_id(w)) is None
    assert w.posts()["M"] == [ended(w, report, total=3)]


@pytest.mark.parametrize("overrides, config, ran", [
    pytest.param({"commands": ["uv run pytest", "uv run ruff check"]},
                 {"verify": ["uv run pytest", "uv run ruff check"], "allow_no_verification": False},
                 {"uv run pytest", "uv run ruff check"}, id="suite"),
    pytest.param({"commands": [], "allow_no_verification": True}, {"verify": [], "allow_no_verification": True}, set(),
                 id="opt-out"),
    pytest.param({"launcher": "bwrap", "isolation_warning": "bwrap is old"},
                 {"launcher": "bwrap", "isolation_warning": "bwrap is old"}, {"true"}, id="launcher"),
    pytest.param({"max_concurrent": 3}, {"max_concurrent_stories": 3}, {"true"}, id="bound"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, {"true"}, id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0}, {"max_limit_wait_hours": 6.0}, {"true"}, id="max-limit-wait"),
    pytest.param({}, {"max_limit_wait_hours": 0.0}, {"true"}, id="max-limit-wait-omitted"),
    pytest.param({"checks": CHECK}, {"check": CHECK.model_dump()}, {"true", "uv run pytest -q"}, id="checker"),
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, {"true"}, id="task-edits"),
])
def test_every_run_input_reaches_the_recorded_run(overrides, config, ran):
    w = a_board(a_story("A", "a1"))
    w.fakes.commands.answers = [NO_FINDINGS]
    w.fakes.commands.passing += [["uv", "run", "pytest"], ["uv", "run", "ruff", "check"]]

    report = run_milestone(w, **overrides)

    started = Run.model_validate(written(w, "run_upsert")[0])
    assert (report.get("done"), started.config.model_dump(include=set(config))) == (True, config)
    assert {shlex.join(argv) for argv, _, _ in w.fakes.commands.calls} == ran


def test_a_run_without_task_edits_records_no_task_edits_key():
    w = a_board(a_story("A", "a1"))

    run_milestone(w)

    assert ["task_edits" in row["config"] for row in written(w, "run_upsert")] == [False, False]
    assert stored(w).config.task_edits is None


def test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent():
    w = a_board(
        a_story("A", "a1", "a2", done=["a1"]),
        a_story("B", "b1", done=["B", "b1"]),
        a_story("C", "c1", blocked_by=["B"]),
    )
    finished(w, "a1", "b1")

    report = run_milestone(w)

    assert (driven(w), report["completed"], report["done"]) == (
        [("a2", branch(w, "a1")), ("c1", branch(w, "b1"))], [w.ids["a2"], w.ids["c1"]], True,
    )
    assert [git(REPO, "show", f"{branch(w, title)}:{parent}.txt") for title, parent in (("a2", "a1"), ("c1", "b1"))] == [
        "a1\n", "b1\n",
    ]


def misreported(w: Wired, subtask: str, reported: str) -> str:
    """The warning of the review of `subtask` that answered the plan hash `reported`."""
    recorded = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch(w, subtask)).strip()
    return (
        f"phase 'review' gate 'plan_hash_gate_adapter' warned: review reported plan_hash {reported}, but docs_commit"
        f" recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have"
        " changed after its trailers were written)."
    )


def test_every_drives_warnings_reach_the_report_in_census_order():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    second_done = threading.Event()

    def until_the_second_is_done() -> None:
        assert second_done.wait(HANG_GUARD)

    w.fakes.clock = DoneClock(w, "b1", second_done.set)
    playing(
        w, {"review": [Answers({"plan_hash": "bbbbbbbb"}), Answers({"plan_hash": "aaaaaaaa"})]},
        {("a1", "explore"): until_the_second_is_done},
    )

    report = run_milestone(w, max_concurrent=2)

    assert (report["warnings"], report["completed"]) == (
        [misreported(w, "a1", "aaaaaaaa"), misreported(w, "b1", "bbbbbbbb")], [w.ids["a1"], w.ids["b1"]],
    )


@pytest.mark.parametrize("reviews, walked, level, story", [
    pytest.param([BLOCKED], ["a1"], 0, "A", id="first-level"),
    pytest.param([Passes(), Passes(), BLOCKED], ["a1", "a2", "b1"], 1, "B", id="later-level"),
])
def test_an_escalation_stops_the_run_and_reports_its_level(reviews, walked, level, story):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, {"review": reviews})

    report = run_milestone(w)

    assert (
        launched(w), report["escalated"], report["level"], report["story"], report["subtask"], report["detail"],
        merged_into_the_integration(w), run_rows(w),
    ) == (walked, True, level, w.ids[story], w.ids[walked[-1]], BLOCKED_DETAIL, [], ["started", "escalated"])


def test_two_escalations_in_one_tick_give_one_primary():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    together = partial(threading.Barrier(2).wait, HANG_GUARD)
    playing(w, {"review": [BLOCKED]}, {("a1", "review"): together, ("b1", "review"): together})

    report = run_milestone(w, max_concurrent=2)

    named = [report["story"], *(each["story"] for each in report["also_escalated"])]
    assert (report["escalated"], sorted(named), len(report["also_escalated"])) == (
        True, [w.ids["A"], w.ids["B"]], 1,
    )


def an_unresolved_conflict(w: Wired) -> None:
    """The resolver finishes the merges of the base of `C` and of `B`, and not the one of `C`."""
    playing(w, {"resolve": [Passes(), Passes(), Garbles("not json")]})


def a_red_final_verification(w: Wired) -> None:
    """The suite fails in its ninth run, the last one of a clean run of `two_stories_and_their_dependent`."""
    verifying(w, *[GREEN_SUITE] * 8, RED_SUITE)


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(an_unresolved_conflict, "C", [BOTH_WRITE], id="conflict"),
    pytest.param(a_red_final_verification, None, [], id="final-verification"),
])
def test_an_integrate_escalation_is_recorded_reported_and_commented(arrange, story, files):
    w = two_stories_and_their_dependent()
    arrange(w)

    report = run_milestone(w)

    assert (
        report["escalated"], report["phase"], report["story"], report["files"], report["bases"], run_rows(w),
    ) == (True, "integrate", story and w.ids[story], files, [the_base_of_c(w)], ["started", "escalated"])
    assert merged_into_the_integration(w) == [branch(w, title) for title in (["a2", "b1"] if story else ["a2", "b1", "c1"])]
    assert w.posts()["M"] == [ended(w, report, total=4)]


def test_an_integrate_that_raises_propagates_and_the_run_is_never_done():
    w = two_stories()
    INTEGRATED_WORKTREE.parent.mkdir(parents=True)
    INTEGRATED_WORKTREE.write_text("not a worktree\n", encoding="utf-8")

    with pytest.raises(WorkflowStepError, match=f"'{INTEGRATED_WORKTREE}' already exists"):
        run_milestone(w)

    assert (launched(w), run_rows(w), w.posts()["M"], w.app.ports.runs.records.live_lease(run_id(w))) == (
        ["a1", "a2", "b1"], ["started"], [], None,
    )


def test_a_milestone_with_nothing_left_records_done_and_still_integrates():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]))
    finished(w, "a2")

    report = run_milestone(w)

    assert (
        report["done"], report["levels"], report["completed"], report["integrated"]["merged"], launched(w), run_rows(w),
    ) == (True, [], [], [w.ids["A"]], [], ["started", "done"])
    assert (merged_into_the_integration(w), suites(w)) == ([branch(w, "a2")], [str(INTEGRATED_WORKTREE)])


def test_a_relaunch_after_an_integrate_escalation_retries_integrate():
    w = two_stories()
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE, GREEN_SUITE)
    first = run_milestone(w)
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    assert (first["escalated"], first["phase"], first["story"]) == (True, "integrate", None)
    assert (again["done"], again["completed"], again["integrated"], again["run_id"] != first["run_id"]) == (
        True, [], integrated(w, resolved=[]), True,
    )
    assert (launched(w), run_rows(w)) == (["a1", "a2", "b1"], ["started", "escalated", "started", "done"])


def test_relaunching_an_integrated_milestone_integrates_again_from_its_tip():
    w = two_stories()
    first = run_milestone(w)
    tip = git(REPO, "rev-parse", INTEGRATED_BRANCH)
    verified = len(suites(w))
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    assert (first["integrated"], again["integrated"]) == (integrated(w, resolved=["B"]), integrated(w, resolved=[]))
    assert (git(REPO, "rev-parse", INTEGRATED_BRANCH), suites(w)[verified:]) == (tip, [str(INTEGRATED_WORKTREE)])
    assert run_rows(w) == ["started", "done"] * 2


def test_a_lane_that_escalates_after_building_its_base_still_lists_it():
    w = two_stories_and_their_dependent()
    playing(w, {"review": [Passes(), Passes(), Passes(), BLOCKED]})

    report = run_milestone(w)

    assert (report["escalated"], report["story"], report["bases"], merged_into_the_integration(w)) == (
        True, w.ids["C"], [the_base_of_c(w)], [],
    )
    assert suites(w)[-1] == str(worktree_for(REPO, base(w, "C")))


@pytest.mark.parametrize("run, commands, status, shape, walked", [
    pytest.param(run_asked_at_the_start, ["pause"], "stopped", {"paused": True}, [], id="pause"),
    pytest.param(run_asked_after_the_last_drive, ["pause"], "stopped", {"paused": True, "stopped": []},
                 ["a1", "a2", "b1"], id="pause-after-last-lane"),
    pytest.param(run_asked_at_the_start, ["cancel"], "canceled", {"canceled": True}, [], id="cancel"),
    pytest.param(run_asked_at_the_start, ["pause", "cancel"], "canceled", {"canceled": True}, [],
                 id="cancel-after-pause"),
    pytest.param(run_asked_during_a_blocked_review, ["pause"], "escalated", {"escalated": True, "control": "pause"},
                 ["a1"], id="escalation-under-pause"),
    pytest.param(run_asked_during_a_blocked_review, ["cancel"], "canceled", {"canceled": True}, ["a1"],
                 id="cancel-with-an-escalated-lane"),
])
def test_a_pause_or_cancel_ends_the_run_before_integrate(run, commands, status, shape, walked):
    w = two_stories()

    report = run(w, *commands)

    assert ({key: report.get(key) for key in shape}, launched(w), run_rows(w)) == (shape, walked, ["started", status])
    assert ("integrated" in report, merged_into_the_integration(w)) == (False, [])
    assert w.posts()["M"] == [ended(w, report, total=3)]


def test_a_cancel_with_an_escalated_lane_lists_its_escalation():
    w = two_stories()

    report = run_asked_during_a_blocked_review(w, "cancel")

    assert report["escalations"] == [
        {"level": 0, "story": w.ids["A"], "subtask": w.ids["a1"], "failed_phase": "review", "detail": BLOCKED_DETAIL},
    ]


def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither():
    rig = a_milestone_rig()

    def crashing(stop: StopSignal) -> SubtaskDrive:
        stop.request("pause")
        raise Killed()

    rig.driver.drives[A1] = crashing

    with pytest.raises(Killed):
        rig.run_milestone()

    assert ([run.status for run in rig.runs()], run_ends(rig), rig.journal[-1]) == (
        ["started"], [], ("release", TOKEN),
    )


def canceled_on(card_id: str, before_phase: str | None, branch: str) -> tuple:
    return post(compose_canceled(
        run_id=MILESTONE_RUN_ID, card_id=card_id, before_phase=before_phase, branch=branch, relaunch=RELAUNCH,
    ))


def beside_an_escalated_lane(rig: Rig) -> None:
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        stop.request("cancel")
        return ESCALATED

    def parked(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return STOPPED_AT_REVIEW

    rig.driver.drives.update({A1: escalating, B1: parked})


def a_parked_story() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    rig.driver.drives[A1] = requesting("cancel", answer=STOPPED_AT_IMPLEMENT)
    return rig


def a_parked_lane_and_a_waiting_one() -> Rig:
    rig = a_milestone_rig()
    rig.driver.drives[A1] = requesting("cancel", answer=STOPPED_AT_IMPLEMENT)
    return rig


def a_parked_lane_beside_an_escalated_one() -> Rig:
    rig = a_milestone_rig()
    beside_an_escalated_lane(rig)
    return rig


ESCALATION_A1 = post(compose_escalated(
    run_id=MILESTONE_RUN_ID, card_id=A1, token=TOKEN, failed_phase="review", detail="gave up", reason=None,
))


@pytest.mark.parametrize("given, bound, total, comments", [
    pytest.param(a_parked_story, 1, 2, [canceled_on(A1, "implement", A1_BRANCH)], id="parked"),
    pytest.param(a_parked_lane_beside_an_escalated_one, 2, 3, [ESCALATION_A1, canceled_on(B1, "review", B1_BRANCH)],
                 id="beside-an-escalated-lane"),
    pytest.param(a_parked_lane_and_a_waiting_one, 1, 3,
                 [canceled_on(A1, "implement", A1_BRANCH), canceled_on(B1, None, B1_BRANCH)], id="waiting-for-a-slot"),
])
def test_a_cancel_comments_each_parked_subtask_and_the_milestone(given, bound, total, comments):
    rig = given()

    report = rig.run_milestone(max_concurrent=bound)

    assert (report["canceled"], rig.runs()[-1].status, rig.posts()) == (
        True, "canceled", [*comments, post(run_end(report, total=total, run_id=MILESTONE_RUN_ID))],
    )


def test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings():
    rig = a_parked_story()
    rig.board.lock_error = LOCK_BUSY
    cancel = compose_canceled(
        run_id=MILESTONE_RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=RELAUNCH,
    )

    report = rig.run_milestone()

    assert (report["canceled"], rig.runs()[-1].status, rig.posts(), report["warnings"]) == (
        True, "canceled", [], [refused(cancel.key, A1), refused(f"{MILESTONE_RUN_ID}/{MILESTONE}/run-end:{TOKEN}", MILESTONE)],
    )


def test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows():
    rig = a_milestone_rig()
    rig.board.lock_error = LOCK_BUSY
    first = rig.run_milestone()
    rig.board.lock_error = None
    rig.clock.advance(60)

    again = rig.run_milestone()

    assert (first["done"], first["completed"], len(first["warnings"]), again["done"], again["warnings"]) == (
        True, [A1, A2, B1], 4, True, [],
    )
    assert [write[1] for write in rig.posts()] == [A1, A2, B1, MILESTONE, A1, A2, B1, MILESTONE]


def test_the_engine_runs_under_the_recorded_stages_token():
    rig = a_milestone_rig()
    rig.records.token = "token-9"

    report = rig.run_milestone()

    assert (
        rig.names(frozenset({"hold", "controlled", "closed", "release"})),
        [entry[1] for entry in rig.journal if entry[0] in {"controlled", "closed", "release"}],
        [(poster.run_id, poster.token) for poster in rig.posters], report["run_id"], rig.runs()[0].id,
    ) == (
        ["hold", "controlled", "closed", "release"], ["token-9"] * 3, [(MILESTONE_RUN_ID, "token-9")],
        MILESTONE_RUN_ID, MILESTONE_RUN_ID,
    )


def test_the_lanes_share_the_callers_slots():
    rig = a_milestone_rig()
    seen: list[bool] = []
    slots = asyncio.Semaphore(1)

    def holding(stop: StopSignal) -> SubtaskDrive:
        seen.append(slots.locked())
        return SubtaskDrive("done")

    rig.driver.drives.update({A1: holding, A2: holding, B1: holding})

    async def shared() -> dict[str, Any]:
        return await rig.milestone_runs().run_async(
            MILESTONE, root=ROOT, base_branch="main", branch_prefix=PREFIX, max_concurrent=3, slots=slots,
        )

    report = asyncio.run(shared())

    assert (report["done"], seen, rig.runs()[0].config.max_concurrent_stories, slots.locked()) == (
        True, [True, True, True], 3, False,
    )


def test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked():
    rig = a_milestone_rig()
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return ESCALATED

    def parked(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return STOPPED_AT_REVIEW

    rig.driver.drives.update({A1: escalating, B1: parked})

    report = rig.run_milestone(max_concurrent=2)

    end = run_end(report, total=3, run_id=MILESTONE_RUN_ID)
    assert (report["escalated"], report["stopped"], rig.posts()) == (
        True, [{"story": B, "subtask": B1, "before_phase": "review"}], [ESCALATION_A1, post(end)],
    )
    assert f"parked: [[{B1}]]" in end.body.splitlines()


def test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)

    report = rig.resume_milestone(
        a_recorded_milestone_run(), base_branch="trunk", branch_prefix="other", max_concurrent=0,
    )

    recorded = rig.runs()[0]
    assert (recorded.base_branch, recorded.branch_prefix, recorded.config.max_concurrent_stories) == ("main", PREFIX, 1)
    assert ([(entry[1], entry[-1]) for entry in rig.driven()], report["resumed"], report["done"]) == (
        [(A1, TURN_A1), (A2, None), (B1, None)], True, True,
    )


def test_a_resume_hands_its_launcher_and_warning_to_the_preflight():
    rig = a_milestone_rig()

    rig.resume_milestone(a_recorded_milestone_run(), launcher="bwrap", isolation_warning="bwrap is old")

    assert rig.runs()[0].config.model_dump(include={"launcher", "isolation_warning"}) == {
        "launcher": "bwrap", "isolation_warning": "bwrap is old",
    }


def test_a_resume_reuses_the_interrupted_runs_merged_base():
    rig = a_based_rig()
    rig.driver.drives[C1] = ESCALATED
    first = rig.run_milestone()
    finish_on_board(rig, A1, A2, A, B1, B)
    rig.driver.drives[C1] = SubtaskDrive("done")
    before = len(rig.journal)

    again = rig.resume_milestone(rig.runs()[-1])

    assert (first["bases"], again["done"], again["resumed"], again["completed"], driven_on(rig)[-1:], again["bases"]) == (
        [base_of_c(rig)], True, True, [C1], [(C1, base_of_c(rig)["branch"])], [base_of_c(rig)],
    )
    assert [entry[1:3] for entry in rig.journal[before:] if entry[0] == "ensure_worktree"] == [
        (base_of_c(rig)["branch"], A2_BRANCH),
    ]


def test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE
    rig.records.checkpoints = (STALE_A1,)
    finish_on_board(rig, A1)

    report = rig.resume_milestone(a_recorded_milestone_run())

    assert (report["done"], report["resumed"], [entry[1] for entry in rig.driven()], report["completed"]) == (
        True, True, [A2], [A2],
    )


def test_a_resume_after_an_integrate_escalation_retries_integrate():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    rig.steps.merges[A1_BRANCH] = CLEAN_MERGE
    rig.steps.verdict = RED
    first = rig.run_milestone()
    finish_on_board(rig, A1, A)
    rig.steps.verdict = SuiteVerdict("verified")

    again = rig.resume_milestone(rig.runs()[-1])

    assert (first["phase"], again["done"], again["resumed"], again["completed"], again["run_id"]) == (
        "integrate", True, True, [], first["run_id"],
    )
    assert (len(rig.driven()), rig.names(frozenset({"integrations"})), rig.runs()[-1].status) == (
        1, ["integrations", "integrations"], "done",
    )


def pause_after_the_base(rig: Rig) -> None:
    rig.driver.drives[C1] = requesting("pause", answer=STOPPED_AT_REVIEW)


@pytest.mark.parametrize("arrange, shape", [
    pytest.param(lambda rig: rig.driver.drives.update({C1: ESCALATED}), {"escalated": True, "detail": "gave up"},
                 id="escalated"),
    pytest.param(pause_after_the_base, {"paused": True}, id="paused"),
])
def test_every_resumed_report_says_resumed(arrange, shape):
    rig = a_based_rig()
    arrange(rig)

    report = rig.resume_milestone(a_recorded_milestone_run())

    assert ({key: report[key] for key in shape}, report["resumed"], report["run_id"], report["bases"]) == (
        shape, True, MILESTONE_RUN_ID, [base_of_c(rig)],
    )
    assert list(report)[-2:] == ["resumed", "bases"]


def test_resuming_a_run_recorded_before_milestone_id_stamps_it():
    rig = a_milestone_rig()

    rig.resume_milestone(a_recorded_milestone_run().model_copy(update={"milestone_id": None}))

    assert [run.milestone_id for run in rig.runs()] == [MILESTONE, MILESTONE]


def test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end():
    rig = a_milestone_rig()
    rig.records.controls = ("pause",)
    first = rig.run_milestone()
    rig.records.controls = ()
    rig.records.token = "lease-token-2"

    again = rig.resume_milestone(rig.runs()[-1])

    first_end = run_end(first, total=3, run_id=MILESTONE_RUN_ID)
    again_end = compose_run_end(
        run_id=MILESTONE_RUN_ID, milestone_id=MILESTONE, token="lease-token-2", payload={**again, "total": 3},
        branch_prefix=PREFIX, base_branch="main",
    )
    assert (first["paused"], again["done"], run_ends(rig)) == (True, True, [first_end.body, again_end.body])


@pytest.mark.parametrize("status, finished, driven", [
    pytest.param("escalated", (), [A1, A2], id="escalated"),
    pytest.param("stopped", (), [A1, A2], id="paused"),
    pytest.param("escalated", (A1, A2), [], id="finished-by-hand"),
])
def test_resuming_a_story_run_finishes_only_that_story(status, finished, driven):
    rig = a_milestone_rig()
    finish_on_board(rig, *finished)

    report = rig.resume_milestone(started_run(A).model_copy(update={"status": status}))

    assert (
        report["done"], report["resumed"], report["run_id"], [entry[1] for entry in rig.driven()], report["completed"],
        "integrated" in report, rig.names(INTEGRATE_NAMES), rig.runs()[-1].status,
    ) == (True, True, RUN_ID, driven, driven, False, [], "done")


def holding_up(rig: Rig, where: str, entered: threading.Event, go: threading.Event, released: list[bool]) -> None:
    owner, name, wanted = {
        "the fetch": (rig.steps, "refresh_repository", lambda args: True),
        "the start flush": (rig.outbox, "pending_comments", lambda args: True),
        "the re-roll": (rig.steps, "set_card_status", lambda args: True),
        "the run-end comment": (rig.board, "comment_add", lambda args: args[0] == MILESTONE),
    }[where]
    real = getattr(owner, name)

    def held(*args: Any, **kwargs: Any) -> Any:
        if not entered.is_set() and wanted(args):
            entered.set()
            released.append(go.wait(HANG_GUARD))
        return real(*args, **kwargs)

    setattr(owner, name, held)


def a_rig_for(where: str) -> Rig:
    if where != "the re-roll":
        return a_milestone_rig()
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, subtask_status="done")
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE
    return rig


def running(rig: Rig):
    return rig.milestone_runs().run_async(MILESTONE, root=ROOT, base_branch="main", branch_prefix=PREFIX)


@pytest.mark.parametrize("where", ["the fetch", "the start flush", "the re-roll", "the run-end comment"])
def test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks(where):
    rig = a_rig_for(where)
    entered, go = threading.Event(), threading.Event()
    released: list[bool] = []
    holding_up(rig, where, entered, go, released)

    async def beside_a_sibling() -> None:
        task = asyncio.create_task(running(rig))
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        go.set()
        await task

    asyncio.run(beside_a_sibling())

    assert released == [True]


@pytest.mark.parametrize("where", ["the start flush", "the re-roll", "the run-end comment"])
def test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released(where):
    rig = a_rig_for(where)
    entered, go = threading.Event(), threading.Event()
    released: list[bool] = []
    holding_up(rig, where, entered, go, released)

    async def cancelled() -> tuple[bool, bool]:
        task = asyncio.create_task(running(rig))
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        held = (task.done(), ("release", TOKEN) in rig.journal)
        go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return held

    held = asyncio.run(cancelled())

    assert (held, released, rig.journal[-1]) == ((False, False), [True], ("release", TOKEN))

