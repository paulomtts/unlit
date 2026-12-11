import asyncio
import contextlib
import fcntl
import json
import shlex
import threading
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, NOW, REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Passes, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, TEMPLATE, CardSeed, Wired, git, wired
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated, compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import CheckpointMismatchError, WorkflowStepError
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import CheckConfig, Run
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

PREFIX = "m3"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
EARLIER_RUN = "20251231T235900Z-0000beef"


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


class Steering:
    """The stops of the runs of `w` whose supervisor is built by `supervisors`: each is the very signal a pause or a
    cancel of that run is requested on."""

    def __init__(self, w: Wired) -> None:
        self.w = w
        self.stops: list[StopSignal] = []

    @property
    def stop(self) -> StopSignal:
        """The stop of the run whose lanes started last."""
        return self.stops[-1]

    def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
        return Steered(self.w.app.ports.runs.graph, self.w.lanes(run, poster), self.stops)


class Steered(SuperviseService):
    """A supervisor that adds the stop it is given to `stops` before any lane starts."""

    def __init__(self, graph: GraphRunner, lane: LaneService, stops: list[StopSignal]) -> None:
        super().__init__(graph, lane)
        self.stops = stops

    async def supervise(self, plan: SupervisorPlan, *, stop: StopSignal, **given: Any) -> list[LaneOutcome]:
        self.stops.append(stop)
        return await super().supervise(plan, stop=stop, **given)


class Parking:
    """An agent registered with a stop: `paused` is set once the stop fires."""

    def __init__(self) -> None:
        self.paused = threading.Event()

    def pause(self) -> None:
        self.paused.set()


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


def run_milestone(w: Wired, supervisors: SuperviseFactory | None = None, **overrides: Any) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`."""
    return w.milestone_runs(supervisors).run(**{**run_of_m(w), **overrides})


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


def ended(w: Wired, report: dict[str, Any], total: int, token: str | None = None) -> str:
    """The run-end comment of the run of `M` that answered `report`, `total` subtasks planned, under the lease `token`,
    the only one a run took when none is given."""
    if token is None:
        [token] = tokens(w)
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


def resume_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, run: str | None = None, **overrides: Any,
) -> dict[str, Any]:
    """The report of the resume of the run `run`, the run of `M` at `NOW` when none is given, with the suite `true` and
    `overrides`."""
    given = {"root": REPO, "commands": ["true"], "resume_run_id": run_id(w) if run is None else run, **overrides}
    return w.milestone_runs(supervisors).run(None, **given)


def run_story(w: Wired, title: str, supervisors: SuperviseFactory) -> dict[str, Any]:
    """The report of a fresh run of the story `title`, with the arguments of `run_of_m`."""
    given = {key: value for key, value in run_of_m(w).items() if key != "milestone"}
    return asyncio.run(StoryRunService(w.preflights(), w.engine(supervisors)).run(w.ids[title], **given))


def paused_during(w: Wired, title: str, phase: str) -> None:
    """A fresh run of `M` that a pause stopped while the agent of `phase` worked for the subtask `title`."""
    steer = Steering(w)
    playing(w, calls={(title, phase): lambda: steer.stop.request("pause")})
    assert run_milestone(w, steer.supervisors)["paused"] is True


def finished_by_hand(w: Wired, *titles: str) -> None:
    """Each of `titles` set `done` on the board, as a person does."""
    with contextlib.chdir(REPO):
        for title in titles:
            result = CliRunner().invoke(w.app.cli, ["update", w.ids[title], "--status", "done"], obj=w.app)
            assert result.exit_code == 0, result.output


def saved_under_another_digest(w: Wired, title: str) -> None:
    """Every checkpoint of the subtask `title` rewritten as saved under a digest no workflow has."""
    with w.app.run_store.connect() as connection:
        connection.execute("UPDATE checkpoints SET digest = 'task-digest-0' WHERE card_id = ?", (w.ids[title],))
        connection.commit()


def board_lock() -> Path:
    [lock] = DATA.rglob("*.board.lock")
    return lock


def board_lock_refused(w: Wired) -> None:
    """The board's lock file replaced by a folder, so every take of the board's write lock is refused."""
    with w.app.ports.runs.board.write_lock(REPO):
        pass
    lock = board_lock()
    lock.unlink()
    lock.mkdir()


def board_is_locked() -> bool:
    """Whether someone holds the board's write lock."""
    for lock in DATA.rglob("*.board.lock"):
        with lock.open() as file:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
    return False


def refused(key: str, card: str) -> str:
    """The warning of the first post of the comment `key` on `card` that `board_lock_refused` refused."""
    return (
        f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: [Errno 21] Is a directory:"
        f" '{board_lock()}'"
    )


def a_leftover_comment(w: Wired) -> None:
    """A comment of an earlier run, queued on `M` and never posted."""
    records = w.app.ports.runs.records
    with records.hold(EARLIER_RUN, ()):
        w.app.ports.runs.outbox.enqueue_comment(
            run_id=EARLIER_RUN, card_id=w.ids["M"], key="k1", body="leftover", now=NOW,
        )


def tokens(w: Wired) -> list[str]:
    """The token of each lease a run took, oldest first."""
    return [row["token"] for row in written(w, "lease_acquired")]


def lease_rows(w: Wired) -> list[tuple]:
    """Each lease the store holds now: its run, its token and whether it takes control requests."""
    with w.app.run_store.connect() as connection:
        return [tuple(row) for row in connection.execute("SELECT run_id, token, accepting FROM run_leases").fetchall()]


def posted(w: Wired) -> list[tuple[str, str]]:
    """The card and the text of each comment `unlit` put on the board, in the order the board added them."""
    board = w.app.ports.runs.board
    added = [
        (UUID(found.id), card, found.body)
        for card in w.ids.values() for found in board.comment_list(card, repo_dir=REPO) if found.author == "unlit"
    ]
    return [(card, body) for _, card, body in sorted(added)]


def phases(w: Wired) -> list[tuple[str, str]]:
    """The title of the card and the phase of each launch for a card of `w`, in order."""
    titles = {card: title for title, card in w.ids.items()}
    agent = w.fakes.launcher.agent
    assert agent is not None
    walked = [(launch.brief.parent.parent.name, launch.phase) for launch in agent.launches]
    return [(titles[card], phase) for card, phase in walked if card in titles]


def relaunch(w: Wired) -> str:
    return f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main"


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
    w = two_stories()
    steer = Steering(w)

    def crashing() -> None:
        steer.stop.request("pause")
        raise Killed()

    playing(w, calls={("a1", "implement"): crashing})

    with pytest.raises(Killed):
        run_milestone(w, steer.supervisors)

    assert (run_rows(w), stored(w).status, w.posts()["M"], w.app.ports.runs.records.live_lease(run_id(w))) == (
        ["started"], "started", [], None,
    )
    assert (steer.stop.requested, launched(w), merged_into_the_integration(w)) == ("pause", ["a1"], [])


def a_parked_story() -> tuple[Wired, Steering]:
    """One story whose first subtask a cancel parks before `mark_validated`."""
    w = a_board(a_story("A", "a1", "a2"))
    return w, a_cancel_during_the_plan_check(w)


def a_parked_lane_and_a_waiting_one() -> tuple[Wired, Steering]:
    """Two stories, the first subtask of the first parked before `mark_validated` by a cancel."""
    w = two_stories()
    return w, a_cancel_during_the_plan_check(w)


def a_cancel_during_the_plan_check(w: Wired) -> Steering:
    steer = Steering(w)
    playing(w, calls={("a1", "validate_plan"): lambda: steer.stop.request("cancel")})
    return steer


def a_parked_lane_beside_an_escalated_one() -> tuple[Wired, Steering]:
    """Two stories side by side: the review of `a1` leaves a blocker while a cancel is asked, and `b1`, its implementer
    still running then, is parked before `review`."""
    w = two_stories()
    steer = Steering(w)
    b1_works, canceled = threading.Event(), threading.Event()

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)
        steer.stop.request("cancel")
        canceled.set()

    def implement() -> None:
        b1_works.set()
        assert canceled.wait(HANG_GUARD)

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review, ("b1", "implement"): implement})
    return w, steer


def canceled_on(title: str, before_phase: str | None) -> Callable[[Wired], Comment]:
    return lambda w: compose_canceled(
        run_id=run_id(w), card_id=w.ids[title], before_phase=before_phase, branch=branch(w, title), relaunch=relaunch(w),
    )


def escalated_on(title: str) -> Callable[[Wired], Comment]:
    return lambda w: compose_escalated(
        run_id=run_id(w), card_id=w.ids[title], token=tokens(w)[-1], failed_phase="review", detail=BLOCKED_DETAIL,
        reason="b1",
    )


@pytest.mark.parametrize("given, bound, total, comments", [
    pytest.param(a_parked_story, 1, 2, [canceled_on("a1", "mark_validated")], id="parked"),
    pytest.param(a_parked_lane_beside_an_escalated_one, 2, 3, [escalated_on("a1"), canceled_on("b1", "review")],
                 id="beside-an-escalated-lane"),
    pytest.param(a_parked_lane_and_a_waiting_one, 1, 3, [canceled_on("a1", "mark_validated"), canceled_on("b1", None)],
                 id="waiting-for-a-slot"),
])
def test_a_cancel_comments_each_parked_subtask_and_the_milestone(given, bound, total, comments):
    w, steer = given()

    report = run_milestone(w, steer.supervisors, max_concurrent=bound)

    assert (report["canceled"], stored(w).status) == (True, "canceled")
    assert posted(w) == [
        *((comment.card_id, comment.body) for comment in (compose(w) for compose in comments)),
        (w.ids["M"], ended(w, report, total=total)),
    ]


def test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)

    def cancel_with_the_board_refused() -> None:
        board_lock_refused(w)
        steer.stop.request("cancel")

    playing(w, calls={("a1", "validate_plan"): cancel_with_the_board_refused})

    report = run_milestone(w, steer.supervisors)

    assert (report["canceled"], stored(w).status, posted(w), report["warnings"]) == (True, "canceled", [], [
        refused(canceled_on("a1", "mark_validated")(w).key, w.ids["a1"]),
        refused(f"{run_id(w)}/{w.ids['M']}/run-end:{tokens(w)[-1]}", w.ids["M"]),
    ])


def test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows():
    w = two_stories()
    board_lock_refused(w)
    first = run_milestone(w)
    while_down = posted(w)
    board_lock().rmdir()
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    order = [w.ids[title] for title in ("a1", "a2", "b1", "M")]
    assert {**first, "warnings": []} == {
        "done": True, "run_id": run_id(w), "levels": [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}],
        "completed": order[:3],
        "tips": [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}],
        "warnings": [], "integrated": integrated(w, resolved=["B"]),
    }
    assert [warning for warning in first["warnings"] if warning.startswith("board comment")] == [
        refused(f"{run_id(w)}/{card}/{event}", card)
        for card, event in zip(order, ["done", "done", "done", f"run-end:{tokens(w)[0]}"], strict=True)
    ]
    assert (while_down, again["done"], again["warnings"]) == ([], True, [])
    assert [card for card, _body in posted(w)] == [*order, *order]


def test_the_engine_runs_under_the_recorded_stages_token():
    w = two_stories()
    posters: list[tuple[str, str, str]] = []
    leases: list[tuple] = []

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        posters.append((run.id, poster.run_id, poster.token))
        return w.supervisors(run, poster)

    launches = [("a1", "explore"), ("a2", "explore"), ("b1", "explore"), ("B", "resolve")]
    playing(w, calls=dict.fromkeys(launches, lambda: leases.extend(lease_rows(w))))

    report = run_milestone(w, supervisors)

    [token] = tokens(w)
    assert (posters, leases, lease_rows(w), report["run_id"]) == (
        [(run_id(w), run_id(w), token)], [*[(run_id(w), token, 1)] * 3, (run_id(w), token, 0)], [], run_id(w),
    )
    assert w.posts()["M"] == [ended(w, report, total=3)]


def test_the_lanes_share_the_callers_slots():
    w = two_stories()
    seen: list[bool] = []
    slots = asyncio.Semaphore(1)
    playing(w, calls={(title, "explore"): lambda: seen.append(slots.locked()) for title in ("a1", "a2", "b1")})

    report = asyncio.run(w.milestone_runs().run_async(**run_of_m(w), max_concurrent=3, slots=slots))

    assert (report["done"], seen, stored(w).config.max_concurrent_stories, slots.locked()) == (
        True, [True, True, True], 3, False,
    )


def test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked():
    w = two_stories()
    steer = Steering(w)
    b1_works, parking = threading.Event(), Parking()

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)

    def implement() -> None:
        steer.stop.register(parking)
        b1_works.set()
        assert parking.paused.wait(HANG_GUARD)

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review, ("b1", "implement"): implement})

    report = run_milestone(w, steer.supervisors, max_concurrent=2)

    end = ended(w, report, total=3)
    escalation = escalated_on("a1")(w)
    assert (report["escalated"], report["stopped"], posted(w)) == (
        True, [{"story": w.ids["B"], "subtask": w.ids["b1"], "before_phase": "review"}],
        [(escalation.card_id, escalation.body), (w.ids["M"], end)],
    )
    assert f"parked: [[{w.ids['b1']}]]" in end.splitlines()


def test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on():
    w = two_stories()
    paused_during(w, "a1", "implement")
    playing(w)

    report = resume_milestone(w, base_branch="trunk", branch_prefix="other", max_concurrent=0)

    recorded = stored(w)
    assert (recorded.base_branch, recorded.branch_prefix, recorded.config.max_concurrent_stories) == ("main", PREFIX, 1)
    assert (phases(w), report["resumed"], report["done"]) == (
        [("a1", "review"), *((title, phase) for title in ("a2", "b1") for phase in TASK_PHASES), ("B", "resolve")],
        True, True,
    )


def test_a_resume_hands_its_launcher_and_warning_to_the_preflight():
    w = two_stories()
    paused_during(w, "a1", "implement")
    before = stored(w).config

    resume_milestone(w, launcher="bwrap", isolation_warning="bwrap is old")

    after = stored(w).config
    assert [(config.launcher, config.isolation_warning) for config in (before, after)] == [
        ("direct", None), ("bwrap", "bwrap is old"),
    ]


def test_a_resume_reuses_the_interrupted_runs_merged_base():
    w = two_stories_and_their_dependent()
    playing(w, {"review": [Passes(), Passes(), Passes(), BLOCKED]})
    first = run_milestone(w)
    tip = git(REPO, "rev-parse", base(w, "C"))
    playing(w)

    again = resume_milestone(w)

    assert (first["escalated"], first["bases"]) == (True, [the_base_of_c(w)])
    assert (again["done"], again["resumed"], again["completed"], driven(w), again["bases"]) == (
        True, True, [w.ids["c1"]], [("c1", base(w, "C"))], [the_base_of_c(w)],
    )
    assert git(REPO, "rev-parse", base(w, "C")) == tip


def test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven():
    w = a_board(a_story("A", "a1", "a2"))
    paused_during(w, "a1", "implement")
    saved_under_another_digest(w, "a1")
    playing(w)
    with pytest.raises(CheckpointMismatchError):
        resume_milestone(w)
    finished_by_hand(w, "a1")

    report = resume_milestone(w)

    assert (report["done"], report["resumed"], launched(w), report["completed"]) == (
        True, True, ["a2"], [w.ids["a2"]],
    )


def test_a_resume_after_an_integrate_escalation_retries_integrate():
    w = a_board(a_story("A", "a1"))
    verifying(w, GREEN_SUITE, RED_SUITE, GREEN_SUITE)
    first = run_milestone(w)

    again = resume_milestone(w)

    assert (first["phase"], again["done"], again["resumed"], again["completed"], again["run_id"]) == (
        "integrate", True, True, [], first["run_id"],
    )
    assert (phases(w).count(("a1", "implement")), suites(w), run_rows(w)) == (
        1, [str(worktree_for(REPO, branch(w, "a1"))), *[str(INTEGRATED_WORKTREE)] * 2],
        ["started", "escalated", "started", "done"],
    )


def escalated_again(w: Wired) -> Steering:
    playing(w, {"review": [BLOCKED]})
    return Steering(w)


def paused_after_the_base(w: Wired) -> Steering:
    steer = Steering(w)
    playing(w, calls={("c1", "implement"): lambda: steer.stop.request("pause")})
    return steer


@pytest.mark.parametrize("arrange, shape", [
    pytest.param(escalated_again, {"escalated": True, "detail": BLOCKED_DETAIL}, id="escalated"),
    pytest.param(paused_after_the_base, {"paused": True}, id="paused"),
])
def test_every_resumed_report_says_resumed(arrange, shape):
    w = two_stories_and_their_dependent()
    paused_during(w, "c1", "validate_spec")
    steer = arrange(w)

    report = resume_milestone(w, steer.supervisors)

    assert ({key: report[key] for key in shape}, report["resumed"], report["run_id"], report["bases"]) == (
        shape, True, run_id(w), [the_base_of_c(w)],
    )
    assert list(report)[-2:] == ["resumed", "bases"]


def test_resuming_a_run_recorded_before_milestone_id_stamps_it():
    w = two_stories()
    paused_during(w, "a1", "implement")
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_run(stored(w).model_copy(update={"milestone_id": None}))
    before = stored(w).milestone_id
    earlier = len(written(w, "run_upsert"))

    resume_milestone(w)

    assert (before, [row["milestone_id"] for row in written(w, "run_upsert")[earlier:]]) == (None, [w.ids["M"]] * 2)


def test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end():
    w = two_stories()
    first = run_asked_at_the_start(w, "pause")

    again = resume_milestone(w)

    assert (first["paused"], again["done"], len(set(tokens(w)))) == (True, True, 2)
    assert w.posts()["M"] == [
        ended(w, report, total=3, token=token) for report, token in zip((first, again), tokens(w), strict=True)
    ]


def blocked_at_the_review(w: Wired) -> Steering:
    """The review of `a1` leaves a blocker."""
    playing(w, {"review": [BLOCKED]})
    return Steering(w)


def paused_in_the_implementation(w: Wired) -> Steering:
    """A pause parks `a1` once its implementer ends."""
    steer = Steering(w)
    playing(w, calls={("a1", "implement"): lambda: steer.stop.request("pause")})
    return steer


@pytest.mark.parametrize("arrange, status, by_hand, walked", [
    pytest.param(blocked_at_the_review, "escalated", (), ["a1", "a2"], id="escalated"),
    pytest.param(paused_in_the_implementation, "stopped", (), ["a1", "a2"], id="paused"),
    pytest.param(blocked_at_the_review, "escalated", ("a1", "a2"), [], id="finished-by-hand"),
])
def test_resuming_a_story_run_finishes_only_that_story(arrange, status, by_hand, walked):
    w = two_stories()
    story = run_story(w, "A", arrange(w).supervisors)["run_id"]
    interrupted = stored(w, story).status
    finished_by_hand(w, *by_hand)
    playing(w)

    report = resume_milestone(w, run=story)

    assert (interrupted, report["done"], report["resumed"], report["run_id"], launched(w), report["completed"]) == (
        status, True, True, story, walked, [w.ids[title] for title in walked],
    )
    assert ("integrated" in report, merged_into_the_integration(w), stored(w, story).status) == (False, [], "done")


class Held:
    """Holds a call: the first one `when` answers true for sets `entered`, then waits for `go` and adds to `released`
    whether `go` came within `HANG_GUARD`; every other call goes straight on."""

    def __init__(self, when: Callable[..., bool]) -> None:
        self.when = when
        self.entered, self.go = threading.Event(), threading.Event()
        self.released: list[bool] = []

    def before(self, real: Callable[..., Any]) -> Callable[..., Any]:
        def held(*args: Any, **kwargs: Any) -> Any:
            if not self.entered.is_set() and self.when(*args):
                self.entered.set()
                self.released.append(self.go.wait(HANG_GUARD))
            return real(*args, **kwargs)

        return held


def a_board_held_in(where: str, monkeypatch: pytest.MonkeyPatch) -> tuple[Wired, Held]:
    """A board of `M` whose run is held in `where`: at `git fetch origin`, or at the reading of the clock made while the
    board call `where` names is under way."""
    if where == "the re-roll":
        w = a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))
        finished(w, "a2")
    else:
        w = a_board(a_story("A", "a1"))
    if where == "the fetch":
        git(REPO, "remote", "add", "origin", str(TEMPLATE))
        held = Held(lambda argv, *_: "fetch" in argv)
        monkeypatch.setattr(w.fakes.git, "run", held.before(w.fakes.git.run))
        return w, held
    if where == "the start flush":
        a_leftover_comment(w)
    reached = {
        "the start flush": lambda: bool(w.posts()["M"]),
        "the re-roll": board_is_locked,
        "the run-end comment": lambda: bool(w.posts()["M"]),
    }[where]
    held = Held(reached)
    monkeypatch.setattr(w.fakes.clock, "now", held.before(w.fakes.clock.now))
    return w, held


@pytest.mark.parametrize("where", ["the fetch", "the start flush", "the re-roll", "the run-end comment"])
def test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks(where, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def beside_a_sibling() -> dict[str, Any]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        held.go.set()
        return await task

    report = asyncio.run(beside_a_sibling())

    assert (report["done"], held.released) == (True, [True])


@pytest.mark.parametrize("where, rows", [
    pytest.param("the start flush", ["started"], id="the start flush"),
    pytest.param("the re-roll", ["started"], id="the re-roll"),
    pytest.param("the run-end comment", ["started", "done"], id="the run-end comment"),
])
def test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released(where, rows, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def cancelled() -> tuple[bool, int]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        held.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled())

    assert (waiting, held.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], rows)
