# RC.74 tests(runs): test_milestone_engine_service.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_milestone_engine_service.py` from the top of
the file through `test_an_integrate_escalation_records_escalated_and_reports_its_payload` runs the real code over
`wired(...)`, every id kept.

**Architecture:** the real preflight makes the run, and one real `MilestoneEngineService` records and drives it over the real
lanes, walker, store, board and `git`. The scripted agent, the suite's answers, the clock and the board's lock file steer it.
The builders `test_milestone_run_service.py` already has for this move to a support module, `milestone_program.py`, which both
files import. The second half of the engine file (RC.75) stays on the old rig.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`c62a1834`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 90 tests pass in about 5 s with
temporary files in RAM, the slowest about 0.5 s, and in 12 copies at once; every flip of Task 2 Step 6 and every mutant of its
table turns its tests red; with the whole change in place `uv run pytest -q` answered 16028 passed in 290 s, and `ruff` and
`xarch check --strict` were green.

---

## The card (the spec of this plan)

Card RC.74, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 74.

**Deliverable:** every test function from the top of the file through
`test_an_integrate_escalation_records_escalated_and_reports_its_payload` runs the real code over `wired(...)`, with its ids
kept or named under `Dropped:`. RC.75 migrates from
`test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane` to the end. Where both halves use a module-level
builder, this card adds the wired version beside the old one under a new name where needed; RC.75 removes the old one. A fake
or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what the
  repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge reaches
  it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge or
as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the second half of this file; the other Story G batches; other modules' tests; `tests/fakes/`;
`tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/`.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`); disk
  and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only: no history, no implementation.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited; no
  guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.
- Run the tests with temporary files in RAM (`export TMPDIR=/tmp` where `/tmp` is a tmpfs); on disk they take several times
  as long.

## Review Focus

All five are exercised by a test of Task 2:

1. A pause or cancel beside an escalated lane must keep both facts: rows `escalated-under-pause` and
   `cancel-with-an-escalated-lane` of `test_a_story_run_ends` compare the whole report, the run's rows and every comment.
2. A board that refuses a comment must change warnings only, and the comment must be posted later: the start-flush test reads
   the leftover comment on the board after the refusal; the run-end test compares the whole report.
3. A lane killed by a `BaseException` that is no `Exception` must leave the run free to be taken again and never `done`:
   `test_the_lanes_raising_leaves_no_final_row_and_no_comment` reads no lease row, one `started` row and no comment queued.
4. A live run or claim that appears between the preflight and the hold must be refused and left intact:
   `test_recorded_refuses_on_entry_with_nothing_written` holds it after the preflight and reads its lease row afterwards.
5. A control asked once Integrate has begun must be refused: the clean milestone run reads the lease row at each merge, and
   its control window is closed at the first one.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `rig.journal`: the order of `hold`, `record_run`, `record_story`, `record_subtask` | the kinds of the store's events, in order, and the rows `stored(...)` answers |
| `rig.timeline(...)`: start flush, re-roll, supervisor, final row, comment, release | `look()` at the first clock reading after each comment is on the board, and as the supervisor is built: the story's status, the comments, the control window, the run rows |
| `controlled`, `closed`, `merge_tip` in the journal | the lease row read as each first agent starts and at each `git merge --no-ff` |
| `("release", TOKEN)` last | no row in `run_leases` |
| `rig.records.refusal` | another hold of the same run, or of the claim `card:<M>`, taken after the preflight |
| `rig.records.displaced` | the lease row of a dead process on another host; the test also reads that the hold displaced it |
| `SubtaskDrive("escalated", ...)`, `stop.request(...)` in a drive | a review that leaves a blocker; the run's own stop, asked while a known agent works |
| `SubtaskDrive(warnings=("w1",))` | a review that misreports its plan hash |
| `rig.board.lock_error` | the board's lock file replaced by a folder |
| `rig.steps.status_failures[A2]` | `a2` deleted from the board after the preflight |
| `rig.integrate_ends`, `rig.steps.verdict` | a resolver that writes no valid result; the suite's last run fails |
| `rig.driver.drives[A1] = KeyboardInterrupt()` or `Killed()` | the first agent of `a1` raises it |

Where the real code differs from the fakes, the code wins: a stop asked while `validate_plan` runs parks before
`mark_validated`, not `implement`; a pause asked then parks there, not before the subtask starts (a pause asked through the
store before the lanes start lands at one of two checks, by chance); the agents of two stories that do not depend on each
other write one file, so a clean run resolves the merge of `B`, the conflict is the one of `B` and names
`IMPLEMENTATION.md`, and the suite runs five times; the board's refusal is `[Errno 21] Is a directory`. The refusal of the
run-end comment starts once the run is recorded `done`: refused for the whole run, the board would refuse the walks' status
writes too, each a warning of its own.

`NOW` of `story_rig.py` and `NOW` of `tests/fakes/edges.py` are two different times. The second half still uses the first, so
the new code imports the second as `SANDBOX_NOW`.

## File structure

- Create: `tests/modules/runs/application/services/milestone_program.py` (the board, the steering and the reads both milestone
  test files share)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (imports them; no test changes)
- Modify: `tests/modules/runs/application/wired.py` (`Wired.engine(workflow_digests=...)`)
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (the first half)
- Modify: `tests/modules/runs/application/services/story_rig.py` (what only the first half used goes)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (four notes)

No fake is deleted: the second half still reaches each through `story_rig.py`, so `LEGACY_RUNS` is unchanged.

---

### Task 1: the milestone run's builders become a support module

**Files:**
- Create: `tests/modules/runs/application/services/milestone_program.py`
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py`

**Interfaces:**
- Consumes: `wired`, `git`, `CardSeed`, `SPREAD_UUIDS`, `Wired` of `tests/modules/runs/application/wired.py`.
- Produces, for Task 2 and RC.75: every name of Step 2. New against what `test_milestone_run_service.py` had:
  `OnceClock(reached: Callable[[], bool], call: Call)`, which `DoneClock` now extends;
  `refused(key: str, card: str, attempt: int = 1) -> str`;
  `ended(w, report, total, token: str | None = None, story: str | None = None) -> str`, which names the run by
  `report["run_id"]`.

This task moves code that tests already cover, so its test cycle is the 64 tests of `test_milestone_run_service.py` before
and after.

- [ ] **Step 1: Record the ids and see the file pass**

```bash
export TMPDIR=/tmp
uv run xarch where tests/modules/runs/application/services/milestone_program.py
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_run_service.py > /tmp/before-run.txt
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_engine_service.py > /tmp/before-engine.txt
timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py
```

Expected: `xarch` answers `kind: support, integration tier`; `64 passed`.

- [ ] **Step 2: Create the module**

Write `tests/modules/runs/application/services/milestone_program.py`:

```python
"""What the tests of a milestone run share: a board of one milestone `M` over the wired program, the agent, the stop, the
suite and the board's lock they steer its runs with, and the reads of what a run left."""
import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

from tests.fakes.edges import DATA, NOW, REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, git, wired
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
from unlit.modules.runs.domain.models import CheckConfig, Run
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
```

- [ ] **Step 3: Delete the moved definitions from `test_milestone_run_service.py`**

Delete these classes and functions, each with its docstring and the blank lines after it: `CallingAgent`, `DoneClock`, `Steering`, `Steered`, `a_story`, `a_board`, `two_stories`, `branch`, `base`, `finished`, `playing`, `verifying`, `run_id`, `stored`, `written`, `run_rows`, `launched`, `suites`, `merged_into_the_integration`, `ended`, `integrated`, `board_lock`, `board_lock_refused`, `refused`, `a_leftover_comment`, `tokens`, `lease_rows`, `posted`, `data_files`, `misreported`, `blocked_at_the_review`.

Keep `Parking`, `two_stories_and_their_dependent` and every other helper where it is.

Then replace everything above the first `class` or `def` left (`class Parking`) with:

```python
import asyncio
import contextlib
import fcntl
import shlex
import threading
from collections.abc import Callable
from functools import partial
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, REPO
from tests.fakes.scripted_agent import Answers, Garbles, Passes
from tests.modules.runs.application.services.milestone_program import (
    BLOCKED,
    BLOCKED_DETAIL,
    BOTH_WRITE,
    CHECK,
    GREEN_SUITE,
    HANG_GUARD,
    INTEGRATED_BRANCH,
    INTEGRATED_WORKTREE,
    NO_FINDINGS,
    PREFIX,
    RED_SUITE,
    DoneClock,
    Steering,
    a_board,
    a_leftover_comment,
    a_story,
    base,
    blocked_at_the_review,
    board_lock,
    board_lock_refused,
    branch,
    data_files,
    ended,
    finished,
    integrated,
    launched,
    lease_rows,
    merged_into_the_integration,
    misreported,
    playing,
    posted,
    refused,
    run_id,
    run_rows,
    stored,
    suites,
    tokens,
    two_stories,
    verifying,
    written,
)
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, Wired, git, wired
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import CheckpointMismatchError, WorkflowStepError
from unlit.modules.runs.domain.models import Run

EDITS = {"name": "task", "remove": ["validate_plan"]}
```

- [ ] **Step 4: Run the file**

```bash
uv run ruff check tests
timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_run_service.py > /tmp/after-run.txt
diff <(grep :: /tmp/before-run.txt) <(grep :: /tmp/after-run.txt) && echo same ids
uv run xarch check --strict
```

Expected: ruff clean (a name reported unused or undefined means a definition was missed in Step 3), `64 passed`, `same ids`,
`OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/milestone_program.py tests/modules/runs/application/services/test_milestone_run_service.py
git commit -F - <<'MESSAGE'
tests(runs): the milestone run's builders are a support module

milestone_program.py holds the board, the steering and the reads of test_milestone_run_service.py that
test_milestone_engine_service.py needs too. No test changes. DoneClock is now one case of OnceClock; refused takes the attempt,
and ended the story of a story run.
MESSAGE
```

### Task 2: the first half of the engine tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/wired.py`
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`

**Interfaces:**
- Consumes: the names of Task 1's module.
- Produces: `Wired.engine(supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None) ->
  MilestoneEngineService`. For RC.75, in the engine file: `of_a(w, **overrides)` and `of_m(w, **overrides)`, the preflights
  of `A` and of `M`; `drive(w, pre, supervisors=None, **given) -> dict`; `accepting(w)`, `queued(w)`, `recorded_rows(w)`;
  `CommentClock(w, call)`; `asked_during(w, title, phase, command, **plays) -> Steering`; `done_comment`, `cancel_comment`,
  `escalation_comment`.

- [ ] **Step 1: `Wired.engine` takes the digests**

Apply to `tests/modules/runs/application/wired.py`:

```diff
diff --git a/tests/modules/runs/application/wired.py b/tests/modules/runs/application/wired.py
index d3647d27..fa594899 100644
--- a/tests/modules/runs/application/wired.py
+++ b/tests/modules/runs/application/wired.py
@@ -7,5 +7,5 @@ import os
 import shutil
 import subprocess
-from collections.abc import Iterable, Iterator, Mapping, Sequence
+from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
 from dataclasses import dataclass, replace
 from datetime import datetime
@@ -84,4 +84,7 @@ TEMPLATE: Path = SANDBOX.parent / "template"
 """The repository every `a_repository` copies, built once per test process beside `SANDBOX`."""
 
+WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
+"""Answers each workflow's digest by name, for a run's cap and its task edits."""
+
 _FILES = count(1)
 
@@ -249,7 +252,9 @@ class Wired:
         return CardPreflightService(ports.records, ports.board, self.fakes.clock, CardBranchService(ports.steps))
 
-    def engine(self, supervisors: SuperviseFactory | None = None) -> MilestoneEngineService:
+    def engine(
+        self, supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None,
+    ) -> MilestoneEngineService:
         """An engine as `bootstrap/` builds it, its lanes' supervisor made by `supervisors` (`self.supervisors` when none is
-        given)."""
+        given) and its workflows' digests answered by `workflow_digests` (the workflow steps' when none is given)."""
         ports = self.app.ports.runs
         comments = self._comments()
@@ -258,5 +263,5 @@ class Wired:
             MilestoneResumeService(ports.records), comments, partial(RunCommentService, comments, self.fakes.clock),
             self.supervisors if supervisors is None else supervisors, self.integrations, self.fakes.clock,
-            ports.steps.workflow_digests,
+            ports.steps.workflow_digests if workflow_digests is None else workflow_digests,
         )
 
```

- [ ] **Step 2: Replace the imports of the engine file**

Replace everything above `OTHER_RUN = "20260930T075900Z-0000beef"` in
`tests/modules/runs/application/services/test_milestone_engine_service.py` with:

```python
import asyncio
import contextlib
import os
import threading
from collections.abc import Callable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import replace
from datetime import timedelta
from functools import partial
from pathlib import Path
from typing import Any, Literal

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, REPO, fresh_sandbox
from tests.fakes.edges import NOW as SANDBOX_NOW
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.fakes.scripted_agent import Answers, Garbles, Play
from tests.modules.runs.application.services.board_seeds import MILESTONE, seed_story
from tests.modules.runs.application.services.milestone_program import (
    BLOCKED,
    BLOCKED_DETAIL,
    BOTH_WRITE,
    CHECK,
    EARLIER_RUN,
    GREEN_SUITE,
    HANG_GUARD,
    INTEGRATED_BRANCH,
    INTEGRATED_WORKTREE,
    NO_FINDINGS,
    PREFIX,
    RED_SUITE,
    Call,
    DoneClock,
    OnceClock,
    Steering,
    a_board,
    a_leftover_comment,
    a_story,
    blocked_at_the_review,
    board_lock,
    board_lock_refused,
    branch,
    data_files,
    ended,
    finished,
    integrated,
    launched,
    lease_rows,
    merged_into_the_integration,
    misreported,
    playing,
    posted,
    refused,
    run_rows,
    stored,
    suites,
    tokens,
    two_stories,
    verifying,
    written,
)
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    DIGESTS,
    EDITS,
    INTEGRATION,
    MILESTONE_RUN_ID,
    NO_LONGER_RESOLVES,
    NOW,
    PROBLEMS,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    AskedDigests,
    B,
    a_milestone_rig,
    a_recorded_milestone_run,
    a_rig,
    checked_task_digest,
    edited_task_digest,
    post,
    refusing_edits,
    repair_digest,
    run_end,
)
from tests.modules.runs.application.wired import Wired, a_lease_row, events, git
from tests.modules.runs.builders import a_checkpoint, a_plan_id, an_attempt
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import (
    compose_canceled,
    compose_done,
    compose_escalated,
    compose_run_end,
)
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
```

- [ ] **Step 3: Delete what only the first half used**

In the same file delete the constants `EARLIER`, `LIVE_LEASE`, `CLAIM_AFTER`, `LEFTOVER`, `RUN_END_KEY`, `CANCEL_A1`,
`ESCALATION_A1`, `DONE_A1`, `DONE_A2`, `ESCALATION`, `ORDERED`, `CLEAN`, `PAUSED`, `ESCALATED_REPORT`,
`CANCELED_WITH_AN_ESCALATION`, `INTEGRATED`, `MILESTONE_CLEAN`, `CLEAN_ORDER` and `HANG_GUARD` (now imported), and the
functions `board_back`, `a_stale_rig` and `rows_before_the_first_drive`. Keep `CANCELED`: the second half uses it. Leave
no blank line inside the block of constants.

Rename the old function `refused` to `rig_refused`, since the imported `refused` is the real board's:

```python
def rig_refused(key: str, attempt: int, card: str = MILESTONE) -> str:
    return f"board comment {key} on card {card} not posted (attempt {attempt} of 3), will retry: the board lock is busy"
```

and its one use in the second half, in the parameters of `test_an_escalated_lane_comments_only_its_subtask_and_the_milestone`:

```python
    pytest.param(LOCK_BUSY, lambda escalation, end: ([], [rig_refused(escalation.key, 1, A1), rig_refused(end.key, 1)]),
                 id="refused"),
```

- [ ] **Step 4: Write the tests**

Replace everything from `def test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending` up to, not
including, the `@pytest.mark.parametrize("drive, controls", [` above
`test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane`, with:

```python
def of_a(w: Wired, **overrides: Any) -> MilestonePreflight:
    """The preflight of a fresh run of the story `A`, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, **overrides}
    return w.preflights().preflight(w.ids["A"], **given)


def of_m(w: Wired, **overrides: Any) -> MilestonePreflight:
    """The preflight of a fresh run of `M`, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, **overrides}
    return w.milestone_preflights().preflight(w.ids["M"], **given)


def drive(
    w: Wired, pre: MilestonePreflight, supervisors: SuperviseFactory | None = None, **given: Any,
) -> dict[str, Any]:
    """The report of the run `pre`, recorded and driven by one engine of `w` with the suite `true` and `given`."""
    engine = w.engine(supervisors)

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, **{"commands": ["true"], **given})

    return asyncio.run(whole())


def a_stale_story() -> Wired:
    """`a_board` of `A`, still `todo` with its subtasks `a1` and `a2` `done`."""
    return a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))


def accepting(w: Wired) -> list[int]:
    """Whether each lease the store holds now takes control requests, `1` or `0`."""
    return [taking for _run, _token, taking in lease_rows(w)]


def queued(w: Wired) -> list[str]:
    """The key of each comment the store ever queued."""
    with w.app.run_store.connect() as connection:
        return [row["key"] for row in connection.execute("SELECT key FROM board_comments").fetchall()]


def recorded_rows(w: Wired) -> list[tuple[str | None, str]]:
    """The card, `None` for the run's own row, and the status of each run, story and subtask row the store took, oldest
    first."""
    return [(row.get("card_id"), row["status"]) for row in written(w, "run_upsert", "story_upsert", "subtask_upsert")]


class CommentClock(FakeClock):
    """A clock at `SANDBOX_NOW` that calls `call` once for each comment `unlit` puts on the board of `w`, at its first reading after
    the comment is there."""

    def __init__(self, w: Wired, call: Call) -> None:
        super().__init__(SANDBOX_NOW)
        self.w = w
        self.call = call
        self.seen = len(posted(w))

    def now(self) -> Any:
        if len(posted(self.w)) > self.seen:
            self.seen += 1
            self.call()
        return super().now()


def asked_during(w: Wired, title: str, phase: str, command: Command, **plays: Sequence[Play]) -> Steering:
    """`command` is asked of the run's own stop while the agent of `phase` works for `title`, the agent playing `plays`."""
    steer = Steering(w)
    playing(w, plays, {(title, phase): lambda: steer.stop.request(command)})
    return steer


def test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending():
    w = two_stories()
    pre = of_a(w)

    with w.engine().recorded(pre) as recorded:
        rows, leases, kinds = recorded_rows(w), lease_rows(w), [kind for _run, kind in events(w)]
        [taken] = written(w, "lease_acquired")

    story_row = StoryRun(card_id=w.ids["A"], title="A", level=0, status="pending", tip_branch=branch(w, "a2"))
    a1_row, a2_row = (
        SubtaskRun(
            card_id=w.ids[title], branch=branch(w, title), base_branch=base_branch, status="pending",
            worktree_path=worktree_for(REPO, branch(w, title)),
        )
        for title, base_branch in (("a1", "main"), ("a2", branch(w, "a1")))
    )
    assert (kinds, leases, taken["claims"]) == (
        ["lease_acquired", "run_upsert", "story_upsert", "subtask_upsert", "subtask_upsert"],
        [(pre.run_id, recorded.token, 1)], list(pre.keys),
    )
    assert rows == [(None, "started"), *((w.ids[title], "pending") for title in ("A", "a1", "a2"))]
    assert (recorded.run_id, recorded.token, recorded.rows, recorded.checkpoints) == (
        pre.run_id, taken["token"], {w.ids["A"]: (story_row, {w.ids["a1"]: a1_row, w.ids["a2"]: a2_row})}, None,
    )
    assert stored(w, pre.run_id) == pre.run_record.model_copy(
        update={"stories": [story_row.model_copy(update={"subtasks": [a1_row, a2_row]})]},
    )
    assert (w.agent.launches, queued(w), lease_rows(w)) == ([], [], [])


def test_a_fresh_run_takes_over_nothing_and_reports_no_resume_even_over_a_displaced_lease():
    w = two_stories()
    pre = of_m(w)
    dead = LeaseHolder(run_id=pre.run_id, pid=os.getpid(), host="old-box", heartbeat_at=SANDBOX_NOW - timedelta(minutes=5))
    with w.app.ports.runs.records.hold(EARLIER_RUN, ()):
        pass
    a_lease_row(w, dead)
    engine = w.engine()

    async def whole() -> tuple[object, object, dict]:
        with engine.recorded(pre) as recorded:
            displaced = w.app.ports.runs.records.took_over(recorded.token)
            return displaced, recorded.took_over, await engine.run(pre, recorded, commands=["true"])

    displaced, took_over, report = asyncio.run(whole())

    assert (displaced, took_over, report["done"], list(report)) == (
        dead, None, True, ["done", "run_id", "levels", "completed", "tips", "warnings", "integrated"],
    )


def its_own_lease(pre: MilestonePreflight) -> tuple[str, Sequence[str]]:
    return pre.run_id, ()


def a_claim_of_the_milestone(pre: MilestonePreflight) -> tuple[str, Sequence[str]]:
    return EARLIER_RUN, [f"card:{pre.milestone_card.id}"]


@pytest.mark.parametrize("held, error, cause, message", [
    pytest.param(its_own_lease, RunIsLiveError, LeaseHeldError,
                 "run {run} is still running in pid {pid} on {host} (heartbeat 12s ago); wait for it to exit, or"
                 " `unlit status {run}`",
                 id="lease-held"),
    pytest.param(a_claim_of_the_milestone, ClaimedError, ClaimHeldError,
                 "card {milestone} is being driven by run {run} (pid {pid} on {host}, heartbeat 12s ago); wait for"
                 " it, or `unlit pause {run}`",
                 id="claim-taken"),
])
def test_recorded_refuses_on_entry_with_nothing_written(held, error, cause, message):
    w = two_stories()
    pre = of_a(w)
    run, claims = held(pre)

    with w.app.ports.runs.records.hold(run, claims) as token:
        w.fakes.clock.advance(12.9)
        with pytest.raises(error) as raised, w.engine().recorded(pre):
            pytest.fail("the hold was taken")
        leases = lease_rows(w)

    assert (str(raised.value), type(raised.value.__cause__)) == (
        message.format(run=run, pid=os.getpid(), host=HERE, milestone=w.ids["M"]), cause,
    )
    assert (leases, recorded_rows(w), w.run(pre.run_id), w.agent.launches, queued(w)) == ([(run, token, 1)], [], None, [], [])


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the block failed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_an_exception_inside_recorded_propagates_and_releases_the_hold(raised):
    w = two_stories()
    pre = of_a(w)

    held: list[int] = []

    def block() -> None:
        held.extend(accepting(w))
        raise raised

    with pytest.raises(type(raised)) as caught, w.engine().recorded(pre):
        block()

    assert (caught.value, held, lease_rows(w), run_rows(w)) == (raised, [1], [], ["started"])


def test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments():
    w = a_stale_story()
    a_leftover_comment(w)
    pre = of_a(w)
    seen: list[tuple] = []

    def look() -> None:
        seen.append((w.statuses()["A"], len(w.posts()["M"]), accepting(w), run_rows(w)))

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        look()
        return w.supervisors(run, poster)

    w.fakes.clock = CommentClock(w, look)
    drive(w, pre, supervisors)

    assert seen == [
        ("todo", 1, [1], ["started"]), ("done", 1, [1], ["started"]), ("done", 2, [0], ["started", "done"]),
    ]
    assert lease_rows(w) == []


def done_comment(w: Wired, title: str, run: str) -> tuple[str, str]:
    """The card and the body of the done comment `run` leaves on the subtask `title`, read off its branch's documents and
    commits."""
    slug = branch(w, title).removeprefix(f"{PREFIX}/task-")
    plan_hash = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch(w, title)).strip()
    return w.ids[title], "\n".join([
        f"unlit · done · run {run}", f"branch: {branch(w, title)}", "commits: 2", f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{slug}.md", f"plan: docs/superpowers/plans/{slug}.md", "verified: `true`",
        "review findings fixed: 0", f"unlit-key: {run}/{w.ids[title]}/done",
    ])


def cancel_comment(w: Wired, run: str, on: str | None = None) -> tuple[str, str]:
    """The card and the body of the cancel comment `run`, a run of the story `A`, leaves on `a1` parked before
    `mark_validated`, its branch `on` (the branch of `a1` when none is given)."""
    return w.ids["a1"], compose_canceled(
        run_id=run, card_id=w.ids["a1"], before_phase="mark_validated", branch=on or branch(w, "a1"),
        relaunch=f"unlit run --story {w.ids['A']} --branch-prefix {PREFIX} --base-branch main",
    ).body


def escalation_comment(w: Wired, run: str) -> tuple[str, str]:
    """The card and the body of the comment `run` leaves on `a1`, whose review left a blocker."""
    [token] = tokens(w)
    return w.ids["a1"], compose_escalated(
        run_id=run, card_id=w.ids["a1"], token=token, failed_phase="review", detail=BLOCKED_DETAIL, reason="b1",
    ).body


def parked_row(w: Wired) -> dict[str, Any]:
    return {"story": w.ids["A"], "subtask": w.ids["a1"], "before_phase": "mark_validated"}


def escalated_row(w: Wired) -> dict[str, Any]:
    return {
        "level": 0, "story": w.ids["A"], "subtask": w.ids["a1"], "failed_phase": "review", "detail": BLOCKED_DETAIL,
    }


def a_canceled_report(w: Wired, run: str) -> dict[str, Any]:
    return {
        "canceled": True, "run_id": run, "stopped": [parked_row(w)], "completed": [], "pending": [], "warnings": [],
    }


def a_paused_report(w: Wired, run: str) -> dict[str, Any]:
    return {
        "paused": True, "run_id": run, "stopped": [parked_row(w)], "completed": [], "pending": [], "warnings": [],
        "resume": f"unlit resume {run}",
    }


def an_escalated_report(w: Wired, run: str) -> dict[str, Any]:
    return {"escalated": True, "run_id": run, **escalated_row(w), "warnings": []}


def an_escalated_report_under_a_pause(w: Wired, run: str) -> dict[str, Any]:
    return {**an_escalated_report(w, run), "control": "pause"}


def a_canceled_report_with_an_escalation(w: Wired, run: str) -> dict[str, Any]:
    return {
        "canceled": True, "run_id": run, "stopped": [], "completed": [], "pending": [], "warnings": [],
        "escalations": [escalated_row(w)],
    }


def a_clean_report(w: Wired, run: str) -> dict[str, Any]:
    return {
        "done": True, "run_id": run, "levels": [{"level": 0, "stories": [w.ids["A"]]}],
        "completed": [w.ids["a1"], w.ids["a2"]], "tips": [{"story": w.ids["A"], "tip": branch(w, "a2")}], "warnings": [],
    }


def both_done(w: Wired, run: str) -> list[tuple[str, str]]:
    return [done_comment(w, "a1", run), done_comment(w, "a2", run)]


@pytest.mark.parametrize("steer, status, report, comments", [
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "cancel"), "canceled", a_canceled_report,
                 lambda w, run: [cancel_comment(w, run)], id="canceled"),
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "pause"), "stopped", a_paused_report,
                 lambda w, run: [], id="paused"),
    pytest.param(blocked_at_the_review, "escalated", an_escalated_report,
                 lambda w, run: [escalation_comment(w, run)], id="escalated"),
    pytest.param(lambda w: asked_during(w, "a1", "review", "pause", review=[BLOCKED]), "escalated",
                 an_escalated_report_under_a_pause, lambda w, run: [escalation_comment(w, run)],
                 id="escalated-under-pause"),
    pytest.param(lambda w: asked_during(w, "a1", "review", "cancel", review=[BLOCKED]), "canceled",
                 a_canceled_report_with_an_escalation, lambda w, run: [escalation_comment(w, run)],
                 id="cancel-with-an-escalated-lane"),
    pytest.param(Steering, "done", a_clean_report, both_done, id="clean"),
])
def test_a_story_run_ends(steer, status, report, comments):
    w = two_stories()
    pre = of_a(w)

    answer = drive(w, pre, steer(w).supervisors)

    assert (list(answer.items()), run_rows(w)) == (list(report(w, pre.run_id).items()), ["started", status])
    assert posted(w) == [*comments(w, pre.run_id), (w.ids["M"], ended(w, answer, total=2, story="A"))]


def test_the_cancel_comment_names_the_branch_of_the_recorded_row():
    w = two_stories()
    engine = w.engine(asked_during(w, "a1", "validate_plan", "cancel").supervisors)
    pre = of_a(w)
    story = w.ids["A"]

    async def moved() -> None:
        with engine.recorded(pre) as recorded:
            story_row, subtask_rows = recorded.rows[story]
            a1_row = subtask_rows[w.ids["a1"]].model_copy(update={"branch": "m3/elsewhere"})
            elsewhere = {**subtask_rows, w.ids["a1"]: a1_row}
            await engine.run(pre, replace(recorded, rows={story: (story_row, elsewhere)}), commands=["true"])

    asyncio.run(moved())

    assert posted(w)[0] == cancel_comment(w, pre.run_id, "m3/elsewhere")


def test_a_stale_story_is_rerolled_and_its_warning_reported():
    w = a_stale_story()
    pre = of_a(w)
    stale = w.statuses()["A"]
    anchor = w.ids["a2"]
    with contextlib.chdir(REPO):
        deleted = CliRunner().invoke(w.app.cli, ["delete", anchor], obj=w.app)
    assert deleted.exit_code == 0, deleted.output

    report = drive(w, pre)

    assert (stale, report["done"], report["warnings"], run_rows(w)) == (
        "todo", True,
        [f"could not re-roll stale story {w.ids['A']} through subtask {anchor}: no card, issue, or document with id {anchor}"],
        ["started", "done"],
    )


def test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on():
    w = two_stories()
    a_leftover_comment(w)
    pre = of_a(w)
    board_lock_refused(w)
    expected = refused("k1", w.ids["M"])
    playing(w, calls={("a1", "explore"): lambda: board_lock().rmdir()})

    report = drive(w, pre)

    assert (report["warnings"], report["completed"], run_rows(w)) == (
        [expected], [w.ids["a1"], w.ids["a2"]], ["started", "done"],
    )
    assert posted(w) == [
        *both_done(w, pre.run_id), (w.ids["M"], "leftover"),
        (w.ids["M"], ended(w, report, total=2, token=tokens(w)[-1], story="A")),
    ]


def run_end_key(w: Wired, run: str) -> str:
    """The key of the run-end comment of `run`, the only run that took a lease since the one of `EARLIER_RUN`, if any."""
    return f"{run}/{w.ids['M']}/run-end:{tokens(w)[-1]}"


def test_a_refused_run_end_comment_is_one_more_warning():
    w = two_stories()
    pre = of_a(w)
    w.fakes.clock = OnceClock(lambda: run_rows(w)[-1:] == ["done"], partial(board_lock_refused, w))

    report = drive(w, pre)

    expected = {**a_clean_report(w, pre.run_id), "warnings": [refused(run_end_key(w, pre.run_id), w.ids["M"])]}
    assert (list(report.items()), run_rows(w), posted(w)) == (
        list(expected.items()), ["started", "done"], both_done(w, pre.run_id),
    )


def test_the_warnings_are_one_list_start_flush_lanes_then_comments():
    w = a_board(a_story("A", "a1"))
    a_leftover_comment(w)
    pre = of_a(w)
    board_lock_refused(w)
    playing(w, {"review": [Answers({"plan_hash": "aaaaaaaa"})]}, {("a1", "explore"): lambda: board_lock().rmdir()})
    w.fakes.clock = DoneClock(w, "a1", partial(board_lock_refused, w))

    report = drive(w, pre)

    assert report["warnings"] == [
        refused("k1", w.ids["M"]), misreported(w, "a1", "aaaaaaaa"),
        refused(f"{pre.run_id}/{w.ids['a1']}/done", w.ids["a1"]), refused("k1", w.ids["M"], attempt=2),
        refused(run_end_key(w, pre.run_id), w.ids["M"]),
    ]


@pytest.mark.parametrize("where, raised", [
    pytest.param("factory", RuntimeError("no launcher"), id="the-supervisor-factory-raises"),
    pytest.param("lane", KeyboardInterrupt(), id="a-lanes-keyboard-interrupt"),
    pytest.param("lane", Killed(), id="a-lanes-plain-base-exception"),
])
def test_the_lanes_raising_leaves_no_final_row_and_no_comment(where, raised):
    w = two_stories()
    pre = of_a(w)

    def raising(*_: object) -> Any:
        raise raised

    playing(w, calls={("a1", "explore"): raising})

    with pytest.raises(type(raised)) as caught:
        drive(w, pre, raising if where == "factory" else None)

    assert (caught.value, run_rows(w), queued(w), posted(w), lease_rows(w)) == (raised, ["started"], [], [], [])
    assert stored(w, pre.run_id).stories[0].status == ("pending" if where == "factory" else "started")


def test_slots_given_are_the_supervisors_slots():
    w = two_stories()
    slots = CountingSlots()

    report = drive(w, of_a(w), slots=slots)

    assert (slots.acquired, report["completed"]) == (1, [w.ids["a1"], w.ids["a2"]])


@pytest.mark.parametrize("missing", ["task", "integrate"])
def test_construction_refuses_digests_missing_a_workflow(missing):
    w = two_stories()
    real = w.app.ports.runs.steps.workflow_digests
    before = data_files()

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        w.engine(workflow_digests=lambda cap, edits: {
            name: digest for name, digest in real(cap, edits).items() if name != missing
        })

    assert (str(caught.value), data_files(), w.agent.launches) == (f"no digest given for workflow {missing!r}", before, [])


def test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last(monkeypatch):
    w = two_stories()
    pre = of_m(w)
    seen: list[tuple] = []
    pending: list[tuple] = []

    def look(what: str) -> None:
        seen.append((what, len(posted(w)), accepting(w), run_rows(w)))

    def started(title: str) -> None:
        look(title)
        if title == "a1":
            pending.extend(recorded_rows(w))

    def git_run(argv: Sequence[str], *args: Any, **given: Any) -> Any:
        if "merge" in argv and "--no-ff" in argv:
            look("merge")
        return real_run(argv, *args, **given)

    real_run = w.fakes.git.run
    monkeypatch.setattr(w.fakes.git, "run", git_run)
    playing(w, calls={(title, "explore"): partial(started, title) for title in ("a1", "a2", "b1")})
    w.fakes.clock = CommentClock(w, partial(look, "comment"))

    report = drive(w, pre)

    assert list(report.items()) == [
        ("done", True),
        ("run_id", pre.run_id),
        ("levels", [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}]),
        ("completed", [w.ids["a1"], w.ids["a2"], w.ids["b1"]]),
        ("tips", [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}]),
        ("warnings", []),
        ("integrated", integrated(w, resolved=["B"])),
    ]
    assert seen == [
        ("a1", 0, [1], ["started"]), ("comment", 1, [1], ["started"]),
        ("a2", 1, [1], ["started"]), ("comment", 2, [1], ["started"]),
        ("b1", 2, [1], ["started"]), ("comment", 3, [1], ["started"]),
        ("merge", 3, [0], ["started"]), ("merge", 3, [0], ["started"]),
        ("comment", 4, [0], ["started", "done"]),
    ]
    latest = {card: status for card, status in pending if card is not None}
    assert latest == {
        w.ids[title]: status
        for title, status in (("A", "started"), ("a1", "started"), ("a2", "pending"), ("B", "pending"), ("b1", "pending"))
    }
    assert recorded_rows(w)[-2:] == [("integrate", "done"), (None, "done")]
    assert (suites(w)[-1], lease_rows(w)) == (str(INTEGRATED_WORKTREE), [])


def test_a_milestone_run_with_nothing_left_still_integrates_once():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]))
    finished(w, "a2")

    report = drive(w, of_m(w))

    assert (
        report["levels"], report["completed"], report["integrated"]["merged"], launched(w),
        merged_into_the_integration(w), suites(w), run_rows(w),
    ) == ([], [], [w.ids["A"]], [], [branch(w, "a2")], [str(INTEGRATED_WORKTREE)], ["started", "done"])


def test_the_engine_hands_the_runs_checker_to_integrate():
    ran: dict[str, list[tuple[str, ...]]] = {}
    for kind, checks in (("checked", CHECK), ("unchecked", None)):
        fresh_sandbox()
        w = a_board(a_story("A", "a1"))
        w.fakes.commands.answers = [NO_FINDINGS]
        assert drive(w, of_m(w, checks=checks))["done"] is True
        ran[kind] = [tuple(argv) for argv, cwd, _ in w.fakes.commands.calls if cwd == str(INTEGRATED_WORKTREE)]

    assert ran == {"checked": [("uv", "run", "pytest", "-q"), ("true",)], "unchecked": [("true",)]}


def an_unresolved_conflict(w: Wired, run: str) -> str:
    """The resolver of the merge of `b1` writes no valid result, twice; the detail `run` gives."""
    playing(w, {"resolve": [Garbles("not json")]})
    result = DATA / "unlit" / "runs" / run / w.ids["B"] / "resolve.2" / "result.json"
    return integrate_resolver_detail(
        branch(w, "b1"), INTEGRATED_BRANCH, INTEGRATED_WORKTREE,
        WalkEnd("escalated", "resolve", f"{result} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
    )


def a_red_final_verification(w: Wired, run: str) -> str:
    """The suite fails in its fifth run, the last one of a clean run of `two_stories`; the detail `run` gives."""
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE)
    detail = final_verification_failure(
        INTEGRATED_WORKTREE, SuiteVerdict("failed", "verification failed: true — exit 1 — 1 failed"),
    )
    assert detail is not None
    return detail


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(an_unresolved_conflict, "B", [BOTH_WRITE], id="conflict"),
    pytest.param(a_red_final_verification, None, [], id="final-verification"),
])
def test_an_integrate_escalation_records_escalated_and_reports_its_payload(arrange, story, files):
    w = two_stories()
    pre = of_m(w)
    detail = arrange(w, pre.run_id)

    report = drive(w, pre)

    expected = {
        "escalated": True, "phase": "integrate", "story": story and w.ids[story], "files": files,
        "detail": detail, "run_id": pre.run_id, "warnings": [],
    }
    assert (list(report.items()), run_rows(w)) == (list(expected.items()), ["started", "escalated"])
    [end] = w.posts()["M"]
    assert end == ended(w, report, total=3)
    assert any(line.startswith("integrate failed at integrate") for line in end.splitlines())
```

Two blank lines stay between this block and the second half. The second half changes nowhere else.

- [ ] **Step 5: Run the file**

```bash
export TMPDIR=/tmp
uv run ruff check tests
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_milestone_engine_service.py
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_engine_service.py > /tmp/after-engine.txt
diff <(grep :: /tmp/before-engine.txt) <(grep :: /tmp/after-engine.txt) && echo same ids
```

Expected: `90 passed`, no test over 1 s, `same ids`. With an id gone, stop: no `Dropped:` line is planned. After the summary
asyncio may print `Task exception was never retrieved` for `Killed` and `KeyboardInterrupt`: these are the exceptions the
lanes-raising test raises, as `test_milestone_run_service.py` prints for its own `Killed`.

- [ ] **Step 6: See each test fail for the right reason**

Save this as `/tmp/flip.py` (outside the repository) and run `python3 /tmp/flip.py` from the repository's root. It flips one
expected value of every test of the first half, runs the file, and puts the file back:

```python
from pathlib import Path
import subprocess
FILE = Path("tests/modules/runs/application/services/test_milestone_engine_service.py")
FLIPS = [
    ('assert rows == [(None, "started")', 'assert rows == [(None, "done")'),
    ('dead, None, True, ["done", "run_id"', 'None, None, True, ["done", "run_id"'),
    ('== ([(run, token, 1)], [], None, [], [])', '== ([(run, token, 0)], [], None, [], [])'),
    ('== (raised, [1], [], ["started"])', '== (raised, [1], [], ["started", "done"])'),
    ('("done", 2, [0], ["started", "done"]),', '("done", 2, [1], ["started", "done"]),'),
    ('(list(report(w, pre.run_id).items()), ["started", status])', '(list(report(w, pre.run_id).items()), ["started", "else"])'),
    ('== cancel_comment(w, pre.run_id, "m3/elsewhere")', '== cancel_comment(w, pre.run_id)'),
    ('"todo", True,\n', '"todo", False,\n'),
    ('[expected], [w.ids["a1"], w.ids["a2"]], ["started", "done"],', '[], [w.ids["a1"], w.ids["a2"]], ["started", "done"],'),
    ('list(expected.items()), ["started", "done"], both_done(w, pre.run_id),', 'list(expected.items()), ["started", "done"], [],'),
    ('refused("k1", w.ids["M"], attempt=2)', 'refused("k1", w.ids["M"], attempt=1)'),
    ('== (raised, ["started"], [], [], [])', '== (raised, ["started", "done"], [], [], [])'),
    ('(slots.acquired, report["completed"]) == (1,', '(slots.acquired, report["completed"]) == (2,'),
    ('(f"no digest given for workflow {missing!r}", before, [])', '(f"no digest given for workflow {missing}", before, [])'),
    ('("merge", 3, [0], ["started"]), ("merge", 3, [0], ["started"]),', '("merge", 3, [1], ["started"]), ("merge", 3, [0], ["started"]),'),
    ('[str(INTEGRATED_WORKTREE)], ["started", "done"])', '[], ["started", "done"])'),
    ('"unchecked": [("true",)]}', '"unchecked": []}'),
    ('(list(expected.items()), ["started", "escalated"])', '(list(expected.items()), ["started", "done"])'),
]
kept = FILE.read_text(encoding="utf-8")
flipped = kept
for true, false in FLIPS:
    assert flipped.count(true) == 1, (flipped.count(true), true)
    flipped = flipped.replace(true, false)
try:
    FILE.write_text(flipped, encoding="utf-8")
    subprocess.run(["timeout", "300", "uv", "run", "pytest", "-q", "--tb=line", str(FILE)], check=False)
finally:
    FILE.write_text(kept, encoding="utf-8")
```

Expected: `29 failed, 61 passed`: every row of the first half fails, each failure showing the real outcome its id names. Then
Step 5's run passes again.

These mutants of `unlit/modules/runs/application/services/milestone_engine_service.py` were each tried while the plan was
written, and turned the tests named red. To check one again, make the change, run the file, and undo it with
`git checkout -- unlit`:

| Mutant | Red |
|---|---|
| the plan is recorded before the run | `test_recorded_holds_the_lease_...` |
| a fresh run reads the displaced lease | `test_a_fresh_run_takes_over_nothing_...` |
| the lease or the claim refusal is not translated | that row of `test_recorded_refuses_on_entry_...` |
| the re-roll runs before the start flush | `test_a_clean_run_flushes_rerolls_...` |
| the start flush is dropped | the same, the start-flush test, the warnings-order test |
| the re-roll's warnings are dropped | `test_a_stale_story_is_rerolled_...` |
| the lanes' warnings come first | the warnings-order test |
| the run-end comment's warnings are dropped | `test_a_refused_run_end_comment_...`, the warnings-order test |
| `control` is not set | `escalated-under-pause` |
| the cancel comment names another branch, or the milestone's relaunch | `canceled`, `test_the_cancel_comment_names_...` |
| `slots` is not passed on | `test_slots_given_...` |
| the construction check is off | both construction rows |
| the checker is not handed to Integrate | `test_the_engine_hands_the_runs_checker_...` |
| the run is recorded `done` before Integrate | the clean milestone run, the nothing-left run, both escalation rows |
| an Integrate escalation is recorded `done` | both integrate escalation rows |

- [ ] **Step 7: Trim the old rig**

Nothing names these any more. Apply to `tests/modules/runs/application/services/story_rig.py`:

```diff
diff --git a/tests/modules/runs/application/services/story_rig.py b/tests/modules/runs/application/services/story_rig.py
index 755a74c1..ecee09bb 100644
--- a/tests/modules/runs/application/services/story_rig.py
+++ b/tests/modules/runs/application/services/story_rig.py
@@ -21,5 +21,4 @@ from unlit.modules.runs.application.logic.integration_order import integration_b
 from unlit.modules.runs.application.logic.run_id import mint_run_id
 from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
-from unlit.modules.runs.application.logic.worktree_path import worktree_for
 from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
 from unlit.modules.runs.application.services.bases_service import BasesService
@@ -59,16 +58,5 @@ MILESTONE_RUN_ID = mint_run_id(MILESTONE, NOW)
 DIGESTS = {"task": TASK_DIGEST, "integrate": "integrate-digest-1"}
 INTEGRATION = integration_branch(PREFIX)
-INTEGRATION_WORKTREE = worktree_for(ROOT, INTEGRATION)
 CLEAN_MERGE = TipMerge(conflict=False, already_merged=False, files=())
-INTEGRATED = {"branch": INTEGRATION, "worktree": str(INTEGRATION_WORKTREE), "merged": [A, B], "resolved": []}
-MILESTONE_CLEAN = {
-    "done": True,
-    "run_id": MILESTONE_RUN_ID,
-    "levels": [{"level": 0, "stories": [A, B]}],
-    "completed": [A1, A2, B1],
-    "tips": [{"story": A, "tip": A2_BRANCH}, {"story": B, "tip": B1_BRANCH}],
-    "warnings": [],
-    "integrated": INTEGRATED,
-}
 
 WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
@@ -221,10 +209,4 @@ class Rig:
         return [entry[0] for entry in self.journal if entry[0] in kept]
 
-    def timeline(self, kept: Set[str]) -> list[str]:
-        names = [entry[0] for entry in self.journal]
-        for offset, (name, _key, witnessed) in enumerate(self.outbox.calls):
-            names.insert(int(witnessed) + offset, name)
-        return [name for name in names if name in kept]
-
     def driven(self) -> list[tuple]:
         return [entry for entry in self.journal if entry[0] == "drive"]
```

Check that the fakes still have their user, so `LEGACY_RUNS` stays:

```bash
grep -rnw "MILESTONE_CLEAN\|INTEGRATION_WORKTREE" tests/modules/runs
for fake in FakeSubtaskWalker FakeWorkflowSteps FakeGraphRunner FakeSubtaskDriver FakeRunRecords FakeOutboxRecords FakeRunsBoard; do
  grep -lw "$fake" tests/modules/runs/application/services/story_rig.py
done
```

Expected: the first command prints nothing; `story_rig.py` is printed seven times.

- [ ] **Step 8: Update four notes of the test map**

Apply to `docs/project/engine-test-map/test_orchestrate.md`; only the last column of each row changes (the diff has no context lines: `git apply --unidiff-zero`):

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index ad0ea537..6417a29d 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -448 +448 @@ Not built here:
-| `test_the_whole_plan_is_recorded_pending_before_the_first_subtask_is_driven:1599` | reshaped | `PR::test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks`, `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the rows recorded; the snapshot before the first drive is the rows the journal holds before it (Finding 11) |
+| `test_the_whole_plan_is_recorded_pending_before_the_first_subtask_is_driven:1599` | reshaped | `PR::test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks`, `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the rows recorded; the snapshot is the rows the store holds when the first agent starts (Finding 11) |
@@ -557 +557 @@ Not built here:
-| `test_the_lease_is_released_and_its_window_closed_when_run_milestone_returns:5272` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the window is `controlled` … `closed`; `release` is the journal's last entry, after Integrate |
+| `test_the_lease_is_released_and_its_window_closed_when_run_milestone_returns:5272` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the lease row takes control requests while the lanes drive and none from the first merge on; no lease row is left after the run-end comment |
@@ -576 +576 @@ Not built here:
-| `test_a_milestone_run_holds_its_claims_while_driving:6002` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`, `PF::test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record` | the keys are held from `hold` to `release`, around the lanes and Integrate (`RunRecords.hold`'s contract) |
+| `test_a_milestone_run_holds_its_claims_while_driving:6002` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`, `PF::test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record` | the lease row is there from the first drive to the run-end comment, around the lanes and Integrate; the keys it takes are `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending`'s |
@@ -729 +729 @@ Not built here:
-| `test_the_milestone_engine_drives_a_recorded_run_under_its_lease:9717` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the window and the lease in the journal |
+| `test_the_milestone_engine_drives_a_recorded_run_under_its_lease:9717` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the window and the lease on the lease row of the store |
```

- [ ] **Step 9: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the suite takes about five minutes; give the command a timeout of ten).

- [ ] **Step 10: Commit**

Write the times Step 5 gave in place of the ones below when they differ.

```bash
git add tests/modules/runs/application docs/project/engine-test-map/test_orchestrate.md
git commit -F - <<'MESSAGE'
tests(runs): the first half of milestone_engine_service runs the real code

Every test from the top of the file through test_an_integrate_escalation_records_escalated_and_reports_its_payload runs
MilestoneEngineService over the wired program: the real preflight, lanes, walker, store, board and git. The order of a run is
read at the edges: the clock's first reading after each comment, the first agent of each subtask, each git merge. A refusal is
a real hold, a board that refuses is a lock file that is a folder, a re-roll that fails is a card deleted since the preflight.
No id is dropped. Wired.engine takes the workflow digests, for the construction test. The second half (RC.75) still uses the
old rig, so every fake and LEGACY_RUNS stay; story_rig.py loses what only the first half used.

The code wins: a stop asked while validate_plan runs parks before mark_validated; a clean run of two stories resolves the
second merge and runs the suite five times; a board refused for a whole run warns on the walks' status writes too, so the
run-end comment is refused only once the run is done.

Map: four notes of test_orchestrate.md say what the tests assert now in place of the journal.

Time: the file's 90 tests in about 5 s with temporary files in RAM, none over 1 s (slowest about 0.5 s). The migrated tests
average under 0.2 s: each is a whole run over real git.
MESSAGE
```

## Self-review

- **Coverage:** every test function of the first half is in Task 2 Step 4 with its name and ids; the split boundary, the
  flips, the fakes' users, the map, the times and the gates each have a step.
- **Placeholders:** none; every code step holds the code that was run.
- **Names:** Task 2 imports from `milestone_program.py` only names Task 1 Step 2 defines.
- **Review Focus:** each of its five lines names the test that pins it.
