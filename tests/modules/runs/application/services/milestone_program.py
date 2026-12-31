"""What the tests of a milestone run share: a board of one milestone `M` over the wired program, the agent, the stop, the
suite and the board's lock they steer its runs with, and the reads of what a run left."""
import contextlib
import json
import shlex
import sqlite3
import threading
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, NOW, REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, git, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import CheckConfig, Run, StoryRun
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

PREFIX = "m3"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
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


class OnceClock(FakeClock):
    """A clock at `NOW` that calls `call` once, at its first reading at which `reached` answers true."""

    def __init__(self, reached: Callable[[], bool], call: Call) -> None:
        super().__init__(NOW)
        self.reached = reached
        self.call: Call | None = call

    def now(self) -> Any:
        call = self.call
        if call is not None and self.reached():
            self.call = None
            call()
        return super().now()


class DoneClock(OnceClock):
    """A clock at `NOW` that calls `call` once, at its first reading after the card titled `title` is `done` on the board
    of `w`."""

    def __init__(self, w: Wired, title: str, call: Call) -> None:
        super().__init__(lambda: w.statuses()[title] == "done", call)


class Held:
    """Holds a call: the first one `when` answers true for sets `entered`, then waits for `go` and adds to `released`
    whether `go` came within `HANG_GUARD`, and sets `returned` once the call it held has returned; every other call goes
    straight on."""

    def __init__(self, when: Callable[..., bool]) -> None:
        self.when = when
        self.entered, self.go, self.returned = threading.Event(), threading.Event(), threading.Event()
        self.released: list[bool] = []

    def before(self, real: Callable[..., Any]) -> Callable[..., Any]:
        def held(*args: Any, **kwargs: Any) -> Any:
            if not self.entered.is_set() and self.when(*args):
                self.entered.set()
                self.released.append(self.go.wait(HANG_GUARD))
                answer = real(*args, **kwargs)
                self.returned.set()
                return answer
            return real(*args, **kwargs)

        return held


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


def joined(w: Wired, *seeds: CardSeed, prefix: str = PREFIX) -> None:
    """`seeds` added to `w`'s board as `added` adds them, a seed's `parent` and `blocked_by` naming titles of `w.ids` or
    of earlier seeds of this call; each new title's id put into `w.ids`; and the worktree under `REPO` of each new
    card's subtask branch and of its merged base, both under `prefix`, made a directory of the command runner, so a run
    may cut them. Safe to call from an agent's phase on a lane's thread while one card at a time changes the board; it
    changes the working directory while it runs."""
    new = added(w, seeds)
    ids = w.ids
    assert isinstance(ids, dict)
    ids.update(new)
    w.fakes.commands.directories.update(
        str(worktree_for(REPO, name))
        for title, card in new.items()
        for name in (subtask_branch(prefix, SubtaskPlan(card, title, "todo")), f"{prefix}/base-{card[:8]}")
    )


def verifying(w: Wired, *answers: object) -> None:
    """The suite `true` answers `answers` from now on, one a run, its last one repeating."""
    w.fakes.commands.answers = [(["true"], list(answers))]


def run_id(w: Wired) -> str:
    return mint_run_id(w.ids["M"], NOW)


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


def phases(w: Wired) -> list[tuple[str, str]]:
    """The title of the card and the phase of each launch for a card of `w`, in order."""
    titles = {card: title for title, card in w.ids.items()}
    agent = w.fakes.launcher.agent
    assert agent is not None
    walked = [(launch.brief.parent.parent.name, launch.phase) for launch in agent.launches]
    return [(titles[card], phase) for card, phase in walked if card in titles]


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


def ended(w: Wired, report: dict[str, Any], total: int, token: str | None = None, story: str | None = None) -> str:
    """The run-end comment of the run of `M`, or of the story `story` when one is given, that answered `report`, `total`
    subtasks planned, under the lease `token`, the only one a run took when none is given."""
    if token is None:
        [token] = tokens(w)
    return compose_run_end(
        run_id=report["run_id"], milestone_id=w.ids["M"], token=token, payload={**report, "total": total},
        story_id=None if story is None else w.ids[story], branch_prefix=PREFIX, base_branch="main",
    ).body


def integrated(w: Wired, *, resolved: Sequence[str]) -> dict[str, Any]:
    """The `integrated` of a report that merged `A` and `B`, the conflicts of the stories `resolved` resolved."""
    return {
        "branch": INTEGRATED_BRANCH, "worktree": str(INTEGRATED_WORKTREE), "merged": [w.ids["A"], w.ids["B"]],
        "resolved": [w.ids[title] for title in resolved],
    }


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


def refused(key: str, card: str, attempt: int = 1) -> str:
    """The warning of the post number `attempt` of the comment `key` on `card` that `board_lock_refused` refused."""
    return (
        f"board comment {key} on card {card} not posted (attempt {attempt} of 3), will retry: [Errno 21] Is a directory:"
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
    return [row["token"] for row in written(w, "lease_acquired", "lease_taken_over")]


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


def followed(detail: str) -> None:
    """The `git` commands `detail` gives, run as they are written, the first one only when the folder it moves exists."""
    move, rename = (shlex.split(each) for each in detail.split("`") if each.startswith("git "))
    for command in ([move] if INTEGRATED_WORKTREE.exists() else []) + [rename]:
        git(REPO, *command[3:])


def data_files() -> list[Path]:
    """Every file of the data folder."""
    return sorted(path for path in DATA.rglob("*") if path.is_file())


def misreported(w: Wired, subtask: str, reported: str) -> str:
    """The warning of the review of `subtask` that answered the plan hash `reported`."""
    recorded = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch(w, subtask)).strip()
    return (
        f"phase 'review' gate 'plan_hash_gate_adapter' warned: review reported plan_hash {reported}, but docs_commit"
        f" recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have"
        " changed after its trailers were written)."
    )


def blocked_at_the_review(w: Wired) -> Steering:
    """The review of `a1` leaves a blocker."""
    playing(w, {"review": [BLOCKED]})
    return Steering(w)


def busy_at_the_next_story_write(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    """The next `record_story` of the program's records is made while a connection of the test's own holds the store
    for writing, so the store refuses it; the store is let go once that call has raised, and every later call goes
    straight to the store."""
    records = w.app.ports.runs.records
    real = records.record_story

    def busy(story: StoryRun) -> None:
        monkeypatch.setattr(records, "record_story", real)
        with contextlib.closing(sqlite3.connect(w.app.settings.data_dir / "runs.db", isolation_level=None)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            real(story)

    monkeypatch.setattr(records, "record_story", busy)
