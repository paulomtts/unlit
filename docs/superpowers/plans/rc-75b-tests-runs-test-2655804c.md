# RC.75b tests(runs): test_milestone_engine_service.py (resume and checkpoints) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the twenty test functions of `tests/modules/runs/application/services/test_milestone_engine_service.py` from
`test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` to the end of the file run the real code
over `wired(...)`, every id kept, and the old rig `story_rig.py`, which then has no user, is deleted.

**Architecture:** a resume starts from a run recorded in the real store, or from a real run killed while an agent works; its
checkpoints are rows of the real store under the digests of the real workflows. The real preflight, engine, lanes, walker,
board and `git` do the rest. `saved` joins `wired.py`; `phases` and `two_stories_and_their_dependent` move to the support
module two test files share.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`2655804c`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in a scratch clone of this branch before the plan was written: the file's 90 tests pass, also
in six copies at once, with the ids before and after the same; every flip and every mutant of Task 2 turns the tests it names
red; with the whole change in place `uv run pytest -q` answered 16029 passed, and `ruff check` and `xarch check --strict`
were green. The code starts from commit `a90764df` (local branch `m09-split-backup/rc-75`); nothing has to be read from it,
and it is never merged or cherry-picked.

---

## The card (the spec of this plan)

Card RC.75b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 75, part b.

**Deliverable:** the twenty test functions named in the goal (resume, checkpoints, digests, the repair walk) run the real code
over `wired(...)`, their ids kept or named under `Dropped:`; any old builder whose last user this card moves is removed; a fake
or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. RC.75a took the tests before them.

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

**Out of scope:** the other Story G batches; other modules' tests; `tests/fakes/`; `tests/scenario/`, `tests/soak/`,
`tests/acceptance/`, `tests/cli/`; any change of `unlit/`.

**Boundary with RC.76.** Once `story_rig.py` is gone, `FakeSubtaskWalker`, `FakeWorkflowSteps`, `FakeGraphRunner`,
`FakeSubtaskDriver`, `FakeRunRecords`, `FakeOutboxRecords` and `FakeRunsBoard` are named only by their own port tests (and by
each other), so they still have a user and stay. RC.76 ("delete the old rig and what is left of the runs fakes; empty
`LEGACY_RUNS`") has those fakes and `application/ports/` as its whole work, and many rows of `docs/project/engine-test-map/`
name those port tests, each to be pointed elsewhere. `LEGACY_RUNS` is therefore unchanged, and the commit message says so.
`graph_works.py` stays: other tests use it.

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
- Run the tests with temporary files in RAM (`export TMPDIR=/tmp` where `/tmp` is a tmpfs). The whole suite takes 5 to 9
  minutes: run it once, in Task 2, in the background or with a 600 s timeout.
- Scratch files go under `~/.cache/ur-tmp/rc75b/`, never in the worktree.
- Every commit carries this card's `Plan-Hash` trailer: the value of the trailer on the commit that adds this plan.

## Review Focus

All five are exercised by a test of Task 2:

1. A resume of a run killed mid-agent must continue at that agent, not at the first one:
   `test_a_resumed_lane_is_handed_the_validated_checkpoint` reads the phases really launched; another run's checkpoint on
   `b1` is not taken for this run's.
2. A checkpoint saved under another cap or other task edits must refuse the whole resume before the lease is taken:
   `refused_resume` compares every event of the store, and two tests ask while another holds the run's lease, so a hold taken
   first would answer "still running" instead.
3. A resume whose `git fetch` fails must write no row and leave the lease free:
   `test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released`.
4. Recorded task edits the workflow no longer accepts must name the run, the problem and the command that starts new work, on
   a resume and on a fresh run: the two `*_no_longer_resolve*` tests.
5. A resumed run whose integrated branch failed its check must continue the saved repair, and a story run must never read
   one: `test_a_checked_resume_reads_the_repair_walk_s_checkpoint_and_integrate_resumes_it` and
   `test_a_resumed_story_run_reads_no_repair_walk_even_one_of_its_own_under_another_cap`.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `rig.resumed_preflight(a_recorded_milestone_run(...))` | `interrupted(w)`: the run recorded `escalated` in the store; then the real resume preflight |
| `INTERRUPTED_A` with an open attempt and `TURN_A1` | `killed_at_the_review()`: a real run killed while the review of `a1` works |
| `rig.records.refusal`, `rig.records.displaced` | another hold of the run; the lease row of a process on another host |
| `rig.steps.refreshed = failure` | a remote `origin` that does not exist |
| `("refresh_repository", ROOT)` in the journal | each `git` the program starts, with the leases held and the events written at that moment |
| `("release", TOKEN)` last in the journal | no row in `run_leases` |
| `rig.records.checkpoints`, `open_checkpoints` | checkpoints committed in the store with `saved`, or left by a killed run |
| `"task-digest"`, `checked_task_digest(3)`, `repair_digest(3)` | the real `workflow_digests(cap, edits)` |
| `refusing_edits` | task edits that remove a phase the workflow does not have |
| the checkpoint handed to a driven lane | the phases the agent is really launched for |
| `rig.integrate_repairs`, `walk_repair` in the journal | a real red checker in Integrate, a `fix` that garbles its answer, then the resume launching `fix` only |

Where the real code differs from the fakes, the code wins: a resume over a dead lease writes `lease_taken_over`, not
`lease_acquired`, so `tokens` reads both; a fresh run that does not continue `a1`'s checkpoint goes from `explore` straight to
`implement`, since the branch has a validated plan, unless its edits changed the flow; a cancel asked while the first agent,
`explore`, works parks before `mark_in_progress`.

Some parametrized signatures change, no row id does: the checkpoint tables name the cap or the edits a checkpoint was saved
under in place of a made-up digest.

## File structure

- Modify: `tests/modules/runs/application/wired.py` (gains `saved`)
- Modify: `tests/modules/runs/application/test_wired.py` (the test of `saved`)
- Modify: `tests/modules/runs/application/services/milestone_program.py` (gains `phases`, `two_stories_and_their_dependent`; `tokens` reads a
  taken-over lease too)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (imports those two; no test changes)
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (the twenty functions, their builders, the imports)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (four notes)
- Delete: `tests/modules/runs/application/services/story_rig.py`
- Modify: `tests/modules/runs/application/services/board_seeds.py` (loses `MILESTONE`, `seed_milestone`, `seed_story`)

---

### Task 1: a checkpoint is saved in a wired store; two builders are shared

**Files:**
- Modify: `tests/modules/runs/application/wired.py`
- Test: `tests/modules/runs/application/test_wired.py`
- Modify: `tests/modules/runs/application/services/milestone_program.py`
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py`

**Interfaces:**
- Consumes: `_checkpointed(app, root, checkpoints, now)` of `wired.py`; `a_board`, `a_story`, `written` of
  `milestone_program.py`.
- Produces, for Task 2: `saved(w: Wired, *checkpoints: RunCheckpoint) -> None`; `phases(w: Wired) -> list[tuple[str, str]]`;
  `two_stories_and_their_dependent() -> Wired`; `tokens(w)` with the token of a taken-over lease too.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/test_wired.py`, make the datetime import `from datetime import UTC, datetime, timedelta`, add `saved,` between `git,` and
`under_id,` in the import from `wired`, and add before `test_a_root_card_put_under_an_id_is_read_under_it_with_its_tree`:

```python
def test_a_checkpoint_saved_later_reads_back_at_the_time_the_clock_reads():
    w = wired()
    turn = a_checkpoint("card-1", 1, "turn", phase="review")
    w.fakes.clock.advance(60)

    saved(w, turn)

    assert w.app.ports.runs.records.run_checkpoint("r1", "card-1") == replace(turn, saved_at=NOW + timedelta(minutes=1))
```

- [ ] **Step 2: Run it to make sure it fails**

```bash
export TMPDIR=/tmp
uv run pytest -q tests/modules/runs/application/test_wired.py
```

Expected: a collection error, `ImportError: cannot import name 'saved'`.

- [ ] **Step 3: Add `saved`**

In `tests/modules/runs/application/wired.py`, before `def events(`:

```python
def saved(w: Wired, *checkpoints: RunCheckpoint) -> None:
    """Each of `checkpoints` committed in `w`'s store as `wired(checkpoints=...)` commits it, at the time `w`'s clock
    reads."""
    _checkpointed(w.app, w.repository, checkpoints, w.fakes.clock.now())
```

- [ ] **Step 4: Move the two builders**

Cut `two_stories_and_their_dependent` and `phases` out of `test_milestone_run_service.py` and put them, unchanged, in
`milestone_program.py`: the first before `def branch(`, the second before `def suites(`.

```python
def two_stories_and_their_dependent() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`), `B` (`b1`), and `C` (`c1`) blocked by both."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1"), a_story("C", "c1", blocked_by=["A", "B"]))
```

```python
def phases(w: Wired) -> list[tuple[str, str]]:
    """The title of the card and the phase of each launch for a card of `w`, in order."""
    titles = {card: title for title, card in w.ids.items()}
    agent = w.fakes.launcher.agent
    assert agent is not None
    walked = [(launch.brief.parent.parent.name, launch.phase) for launch in agent.launches]
    return [(titles[card], phase) for card, phase in walked if card in titles]
```

In `milestone_program.py`, replace `tokens`:

```python
def tokens(w: Wired) -> list[str]:
    """The token of each lease a run took, oldest first."""
    return [row["token"] for row in written(w, "lease_acquired", "lease_taken_over")]
```

In the import from `milestone_program` of `test_milestone_run_service.py`, add `phases,` after `misreported,` and
`two_stories_and_their_dependent,` after `two_stories,`.

- [ ] **Step 5: Run the tests and make sure they pass**

```bash
uv run pytest -q tests/modules/runs/application/test_wired.py tests/modules/runs/application/services/test_milestone_run_service.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py
uv run ruff check && uv run xarch check --strict
```

Expected: 174 passed, both checks clean.

- [ ] **Step 6: Commit**

```bash
hash=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/rc-75b-tests-runs-test-2655804c.md | head -1)
echo "Plan-Hash is [$hash]"
git add tests/modules/runs/application
git commit -m "tests(runs): a checkpoint is saved in a wired store, and two milestone builders are shared" \
  -m "phases and two_stories_and_their_dependent move from test_milestone_run_service.py to milestone_program.py, for the rest of test_milestone_engine_service.py. tokens reads the token of a taken-over lease too. No test changes but the new one of saved." \
  -m "Plan-Hash: $hash"
```

If the hash is empty, stop and report it: never commit without the trailer.

---

### Task 2: the resumes and checkpoints run the real code, and the old rig goes

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Delete: `tests/modules/runs/application/services/story_rig.py`
- Modify: `tests/modules/runs/application/services/board_seeds.py`

**Interfaces:**
- Consumes: Task 1's names; from `milestone_program.py` `playing`, `verifying`, `Steering`, `CallingAgent`, `stored`, `posted`,
  `blocked_at_the_review` and the others the header below imports; from this file, as RC.75a left it, `of_a`, `of_m`,
  `asked_during`, `queued`, `recorded_rows`, `raising`.
- Produces: `board_seeds.py` with `PREFIX`, `MILESTONE_TITLE` and `shape_refusal` only, the names `test_run.py`,
  `test_dry_run_service.py` and `test_milestone_preflight_service.py` import.

These tests cover code that exists, so RED is Step 7: each test is seen failing with its expectation flipped, and each mutant
of the engine is seen caught.

- [ ] **Step 1: Record the ids**

```bash
export TMPDIR=/tmp
mkdir -p ~/.cache/ur-tmp/rc75b
T=tests/modules/runs/application/services/test_milestone_engine_service.py
uv run pytest --collect-only -q $T | grep :: | sort > ~/.cache/ur-tmp/rc75b/before.txt; wc -l < ~/.cache/ur-tmp/rc75b/before.txt
```

Expected: 90.

- [ ] **Step 2: Replace the head of the file and two builders**

Replace everything above `class CountingSlots` with:

```python
import asyncio
import contextlib
import json
import os
import threading
from collections.abc import Callable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, field, replace
from datetime import timedelta
from functools import partial
from typing import Any, Literal

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, NOW, REPO, SANDBOX, fresh_sandbox
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Play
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
    CallingAgent,
    DoneClock,
    Held,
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
    phases,
    playing,
    posted,
    refused,
    run_id,
    run_rows,
    stored,
    suites,
    tokens,
    two_stories,
    two_stories_and_their_dependent,
    verifying,
    written,
)
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    Wired,
    WorkflowDigests,
    a_lease_row,
    events,
    git,
    saved,
)
from tests.modules.runs.builders import a_checkpoint
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.comments import (
    compose_canceled,
    compose_escalated,
    compose_run_end,
)
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.milestone_engine_service import IntegrationFactory, SuperviseFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.steps import SuiteVerdict, WalkEnd

TURNS = 20
```

Then:

- Delete the functions `requesting` and `a_capped_milestone_run`.
- The edges' `NOW` no longer needs its alias: `sed -i 's/SANDBOX_NOW/NOW/g' $T`.
- Replace `drive`:

```python
def drive(
    w: Wired, pre: MilestonePreflight, supervisors: SuperviseFactory | None = None,
    integrations: IntegrationFactory | None = None, workflow_digests: WorkflowDigests | None = None, **given: Any,
) -> dict[str, Any]:
    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors`, `integrations` and
    `workflow_digests`, with the suite `true` and `given`."""
    engine = w.engine(supervisors, workflow_digests, integrations)

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, **{"commands": ["true"], **given})

    return asyncio.run(whole())
```

- Replace `interrupted` and `resumed` (they stand before
  `test_a_resumed_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written`) with these builders:

```python
def interrupted(w: Wired, **config: Any) -> Run:
    """The run `run_id(w)` of `M`, recorded `escalated` in the store with the settings `config` and no story, and held by
    nobody."""
    run = Run(
        id=run_id(w), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", started_at=NOW, config=RunConfig(max_concurrent_stories=1, **config),
        milestone_id=w.ids["M"],
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
    return run


def resumed(w: Wired) -> MilestonePreflight:
    """The preflight of the resume of the run `run_id(w)`."""
    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))


def digests(w: Wired, cap: int | None = None, edits: Mapping[str, object] | None = None) -> Mapping[str, str]:
    """The digest of each workflow of a run with the cap `cap` and the task edits `edits`, by name."""
    return w.app.ports.runs.steps.workflow_digests(cap, edits)


def capped(cap: int | None) -> dict[str, Any]:
    """The settings of a run whose checker has the cap `cap`; of a run with no checker when it is `None`."""
    return {} if cap is None else {"check": CheckConfig(commands=["c"], max_fixes=cap)}


def refused_resume(w: Wired, error: type[Exception], workflow_digests: WorkflowDigests | None = None) -> Exception:
    """The `error` the recorded stage of the resume of `run_id(w)` raises on entry, with no event written and no agent
    launched."""
    pre = resumed(w)
    before = events(w)

    with pytest.raises(error) as caught, w.engine(workflow_digests=workflow_digests).recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert (events(w), w.agent.launches, queued(w)) == (before, [], [])
    return caught.value


def checkpoints_read(w: Wired, workflow_digests: WorkflowDigests | None = None) -> Mapping[str, RunCheckpoint] | None:
    """The checkpoints the recorded stage of the resume of `run_id(w)` hands the engine."""
    with w.engine(workflow_digests=workflow_digests).recorded(resumed(w)) as recorded:
        return recorded.checkpoints


def git_seen(w: Wired, monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], int, int]]:
    """Each `git` the program runs from now on: its argv, the leases held and the events written when it starts."""
    seen: list[tuple[list[str], int, int]] = []
    real = w.fakes.git.run

    def run(argv: Sequence[str], *args: Any, **given: Any) -> Any:
        seen.append((list(argv), len(lease_rows(w)), len(events(w))))
        return real(argv, *args, **given)

    monkeypatch.setattr(w.fakes.git, "run", run)
    return seen
```

No test above `test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` changes in any other way.

- [ ] **Step 3: Replace the tests of a resume and its hold**

Delete from `def test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` to the end of the file.
Steps 3 to 5 write the new end of the file, in order. Two blank lines stand between the blocks.

```python
def killed_at_the_review() -> Wired:
    """A board of `A` (`a1`, then `a2`) and of `B` (`b1`), blocked by `A`, whose run of `M` died while the review of `a1`
    ran: the attempt and the checkpoint of that review are open, and the rows of the run and of `a1` are then recorded
    `escalated`. The agents pass from now on."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("a1", "review"): raising(Killed())})
    with pytest.raises(Killed):
        drive(w, of_m(w))
    run = stored(w)
    [a1_row] = [row for story in run.stories for row in story.subtasks if row.card_id == w.ids["a1"]]
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run.model_copy(update={"status": "escalated"}))
        records.record_subtask(w.ids["A"], a1_row.model_copy(update={"status": "escalated"}))
    playing(w)
    return w


def test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens(monkeypatch):
    w = killed_at_the_review()
    turn = w.app.ports.runs.records.run_checkpoint(run_id(w), w.ids["a1"])
    pre = resumed(w)
    before = len(events(w))
    seen = git_seen(w, monkeypatch)

    with w.engine().recorded(pre) as recorded:
        kinds = [kind for _run, kind in events(w)[before:]]
        [orphan], reopened = written(w, "attempt_upsert")[-1:], recorded_rows(w)[-1]
        claims, status = written(w, "lease_acquired")[-1]["claims"], stored(w).status

    assert kinds == [
        "lease_acquired", "run_upsert", "story_upsert", "subtask_upsert", "subtask_upsert", "story_upsert",
        "subtask_upsert", "attempt_upsert", "subtask_upsert",
    ]
    assert seen and {(held, written_by_then) for _argv, held, written_by_then in seen} == {(1, before + 1)}
    assert (claims, status) == (list(pre.keys), pre.run_record.status)
    assert (orphan["n"], orphan["status"], reopened) == (1, "harness_error", (w.ids["a1"], "started"))
    assert (turn is not None, recorded.checkpoints, recorded.took_over, lease_rows(w)) == (True, {w.ids["a1"]: turn}, None, [])


def test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held():
    w = two_stories()
    run, earlier = interrupted(w), EARLIER_RUN
    a1, a2, digest = w.ids["a1"], w.ids["a2"], digests(w)["task"]
    saved(w, a_checkpoint(a1, 3, "turn", phase="plan", digest="digest-0", run_id=run.id))
    with w.app.ports.runs.records.hold(run.id, ()):
        refused_resume(w, CheckpointMismatchError)
    saved(w, a_checkpoint(a1, 4, "turn", phase="review", digest=digest, run_id=run.id))
    saved(w, a_checkpoint(a1, 9, "done", digest=digest, run_id=earlier))
    saved(w, a_checkpoint(a2, 9, "turn", phase="review", digest=digest, run_id=earlier))

    read = checkpoints_read(w)

    assert read is not None
    assert [(card, point.run_id, point.seq) for card, point in read.items()] == [(a1, run.id, 4)]


@pytest.mark.parametrize("card, workflow, phase", [
    pytest.param(lambda w: w.ids["a1"], "task", "review", id="task"),
    pytest.param(lambda w: f"base-{w.ids['C']}", "integrate", "resolve", id="integrate-resolver"),
])
def test_a_stale_checkpoint_refuses_the_resume_before_the_hold(card, workflow, phase):
    w = two_stories_and_their_dependent()
    run = interrupted(w)
    saved(w, a_checkpoint(card(w), 4, "turn", phase=phase, workflow=workflow, digest="digest-0", run_id=run.id))

    with w.app.ports.runs.records.hold(run.id, ()):
        refusal = refused_resume(w, CheckpointMismatchError)

    assert f"but workflow {workflow!r} now has digest {digests(w)[workflow]}" in str(refusal)


def test_a_resume_of_a_live_run_is_refused_before_git(monkeypatch):
    w = two_stories()
    run = interrupted(w)
    pre = resumed(w)

    with w.app.ports.runs.records.hold(run.id, ()) as token:
        before = len(events(w))
        seen = git_seen(w, monkeypatch)
        with pytest.raises(RunIsLiveError) as raised, w.engine().recorded(pre):
            pytest.fail("the recorded stage was entered")
        left = [kind for _run, kind in events(w)[before:]], lease_rows(w)

    assert (type(raised.value.__cause__), seen, left) == (LeaseHeldError, [], (["claim_conflict"], [(run.id, token, 1)]))


def test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released():
    w = two_stories()
    run = interrupted(w)
    pre = resumed(w)
    before = len(events(w))
    git(REPO, "remote", "add", "origin", str(SANDBOX / "missing.git"))

    with pytest.raises(WorkflowStepError, match=r"fetch', 'origin'"), w.engine().recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert ([kind for _run, kind in events(w)[before:]], stored(w), lease_rows(w)) == (["lease_acquired"], run, [])
```

- [ ] **Step 4: Write the tests of what a resume reports, and of the digests**

Append:

```python
def a_red_suite_after_the_lanes(w: Wired) -> Steering:
    """The suite fails in its fifth run, the last one of a clean run of `two_stories`."""
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE)
    return Steering(w)


@pytest.mark.parametrize("arrange, status", [
    pytest.param(Steering, "done", id="clean"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "pause"), "stopped", id="paused"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "cancel"), "canceled", id="canceled"),
    pytest.param(blocked_at_the_review, "escalated", id="escalated"),
    pytest.param(a_red_suite_after_the_lanes, "escalated", id="integrate-escalated"),
])
@pytest.mark.parametrize("displaced", [
    pytest.param(False, id="a-free-lease"),
    pytest.param(True, id="a-dead-lease"),
])
def test_a_resume_reports_resumed_and_took_over_on_every_shape(arrange, status, displaced):
    w = two_stories()
    interrupted(w)
    heartbeat = NOW - timedelta(minutes=5)
    if displaced:
        a_lease_row(w, LeaseHolder(run_id=run_id(w), pid=os.getpid(), host="old-box", heartbeat_at=heartbeat))

    report = drive(w, resumed(w), arrange(w).supervisors)

    took_over = {"took_over": {"pid": os.getpid(), "host": "old-box", "heartbeat_at": heartbeat.isoformat()}}
    assert {key: report[key] for key in ("resumed", "took_over") if key in report} == {
        "resumed": True, **(took_over if displaced else {}),
    }
    assert (stored(w).status, w.posts()["M"]) == (status, [ended(w, report, total=3, token=tokens(w)[-1])])


def test_a_resumed_lane_is_handed_the_validated_checkpoint():
    w = killed_at_the_review()
    theirs = a_checkpoint(w.ids["b1"], 9, "turn", phase="review", digest=digests(w)["task"], run_id=EARLIER_RUN)
    saved(w, theirs)

    drive(w, resumed(w))

    assert phases(w) == [
        ("a1", "review"), *((title, phase) for title in ("a2", "b1") for phase in TASK_PHASES),
    ]


def test_construction_asks_the_digests_of_a_run_with_no_checker():
    w = two_stories()
    before = data_files()

    def task_only_when_checked(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        known = digests(w, cap, edits)
        return {"integrate": known["integrate"]} if (cap, edits) == (None, None) else known

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        w.engine(workflow_digests=task_only_when_checked)

    assert (str(caught.value), data_files(), w.agent.launches) == ("no digest given for workflow 'task'", before, [])


def test_a_checked_resume_reads_its_checkpoints_against_the_digests_of_its_cap():
    w = two_stories_and_their_dependent()
    interrupted(w, **capped(3))
    resolver = f"base-{w.ids['C']}"
    saved(
        w,
        a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=digests(w, 3)["task"], run_id=run_id(w)),
        a_checkpoint(
            resolver, 2, "turn", phase="resolve", workflow="integrate", digest=digests(w)["integrate"], run_id=run_id(w),
        ),
    )

    read = checkpoints_read(w)

    assert read is not None
    assert {card: (point.workflow, point.seq) for card, point in read.items()} == {
        w.ids["a1"]: ("task", 4), resolver: ("integrate", 2),
    }


@pytest.mark.parametrize("cap, saved_under", [
    pytest.param(3, None, id="a-checked-run-under-the-unchecked-digest"),
    pytest.param(None, 2, id="an-unchecked-run-under-a-checked-digest"),
    pytest.param(3, 2, id="a-checked-run-under-another-cap-s-digest"),
])
def test_a_checkpoint_of_another_cap_refuses_the_resume_before_the_hold(cap, saved_under):
    w = two_stories()
    interrupted(w, **capped(cap))
    theirs, ours = digests(w, saved_under)["task"], digests(w, cap)["task"]
    saved(w, a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=theirs, run_id=run_id(w)))

    refusal = refused_resume(w, CheckpointMismatchError)

    assert f"was saved under digest {theirs}, but workflow 'task' now has digest {ours}" in str(refusal)
```

```python
EDITS: dict[str, object] = {"remove": ["validate_plan"]}
UNRESOLVED: dict[str, object] = {"remove": ["no_such_phase"]}
"""Task edits the `task` workflow refuses."""
NO_STEP = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"
PROBLEMS = (("remove[0]", NO_STEP),)
NO_LONGER_RESOLVES = f"remove[0]: {NO_STEP}"


STARTED_AGAIN = ["explore", "implement", "review"]
"""The phases the `task` workflow launches, started at its first, on a branch that has a validated plan."""
EDITED_AGAIN = [phase for phase in TASK_PHASES if phase != "validate_plan"]
"""The phases the `task` workflow edited with `EDITS` launches, started at its first."""


def walked_after_a_killed_run(
    w: Wired, first: Mapping[str, Any], second: Mapping[str, Any], workflow_digests: WorkflowDigests | None = None,
) -> list[str]:
    """The phases of `a1` a fresh run of `A` with the settings `second` launches, after the process of a run of `A` with the
    settings `first` died while the review of `a1` ran."""
    w.fakes.commands.answers = [NO_FINDINGS]
    playing(w, calls={("a1", "review"): raising(Killed())})
    with pytest.raises(Killed):
        drive(w, of_a(w, **first))
    w.fakes.clock.advance(60)
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls.clear()
    earlier = len(agent.launches)

    report = drive(w, of_a(w, **second), workflow_digests=workflow_digests)

    assert report["done"] is True
    return [phase for title, phase in phases(w)[earlier:] if title == "a1"]


@pytest.mark.parametrize("first, walked", [
    pytest.param({"checks": CHECK}, ["review"], id="under-its-cap-s-digest"),
    pytest.param({}, STARTED_AGAIN, id="under-the-unchecked-digest"),
])
def test_a_fresh_checked_run_continues_only_an_open_checkpoint_of_its_cap(first, walked):
    assert walked_after_a_killed_run(two_stories(), first, {"checks": CHECK}) == walked


@dataclass
class AskedDigests:
    """The digests of `w`'s workflows, every `(cap, edits)` asked for kept in `calls`, in order."""

    w: Wired
    calls: list[tuple[int | None, Mapping[str, object] | None]] = field(default_factory=list)

    def __call__(self, cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        self.calls.append((cap, edits))
        return digests(self.w, cap, edits)


@pytest.mark.parametrize("first, walked", [
    pytest.param({"checks": CHECK, "task_edits": EDITS}, ["review"], id="under-its-own-workflow-s-digest"),
    pytest.param({"checks": CHECK}, EDITED_AGAIN, id="under-the-unedited-digest-of-its-cap"),
    pytest.param({}, EDITED_AGAIN, id="under-the-digest-of-no-checker-and-no-edits"),
])
def test_the_lanes_get_the_digest_of_the_runs_own_workflow(first, walked):
    w = two_stories()
    asked = AskedDigests(w)

    assert walked_after_a_killed_run(w, first, {"checks": CHECK, "task_edits": EDITS}, asked) == walked
    assert asked.calls == [(None, None), (CHECK.max_fixes, EDITS)]


@pytest.mark.parametrize("edits, continued", [
    pytest.param(EDITS, True, id="under-its-own-workflow-s-digest"),
    pytest.param(None, False, id="under-the-unedited-digest-of-its-cap"),
])
def test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow(edits, continued):
    w = two_stories()
    asked = AskedDigests(w)
    interrupted(w, **capped(3), task_edits=EDITS)
    saved(w, a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=digests(w, 3, edits)["task"], run_id=run_id(w)))

    if continued:
        assert list(checkpoints_read(w, asked) or ()) == [w.ids["a1"]]
    else:
        refused_resume(w, CheckpointMismatchError, asked)
    assert asked.calls == [(None, None), (3, EDITS)]


def no_longer_resolves(run: str, work: str) -> str:
    """The refusal of the run `run`, recorded with `UNRESOLVED`, whose new work is started with `work`."""
    return f"the workflow run {run!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work with {work}"


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    w = two_stories()
    interrupted(w, task_edits=UNRESOLVED)
    saved(w, a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=digests(w)["task"], run_id=run_id(w)))

    refusal = refused_resume(w, CheckpointMismatchError)

    assert str(refusal) == no_longer_resolves(run_id(w), "unlit run --milestone")
    cause = refusal.__cause__
    assert isinstance(cause, InvalidWorkflowError)
    assert cause.problems == PROBLEMS


def test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing():
    w = two_stories()
    pre = of_a(w, task_edits=UNRESOLVED)

    with pytest.raises(CheckpointMismatchError) as caught:
        drive(w, pre)

    assert str(caught.value) == no_longer_resolves(pre.run_id, "unlit run --story")
    assert type(caught.value.__cause__) is InvalidWorkflowError
    assert (w.agent.launches, run_rows(w), queued(w), lease_rows(w)) == ([], ["started"], [], [])


@pytest.mark.parametrize("task_edits, workflow, flag", [
    pytest.param({"name": "fast", "remove": ["validate_plan"]}, "fast", " --workflow fast", id="a-named-flow"),
    pytest.param({"name": "task", "remove": ["validate_plan"]}, None, "", id="the-flow-task"),
    pytest.param(None, None, "", id="no-flow"),
])
def test_a_canceled_story_run_relaunches_its_own_flow(task_edits, workflow, flag):
    w = two_stories()
    pre = of_a(w, task_edits=task_edits)

    report = drive(w, pre, asked_during(w, "a1", "explore", "cancel").supervisors)

    [token] = tokens(w)
    canceled = compose_canceled(
        run_id=pre.run_id, card_id=w.ids["a1"], before_phase=report["stopped"][0]["before_phase"], branch=branch(w, "a1"),
        relaunch=f"unlit run --story {w.ids['A']} --branch-prefix {PREFIX} --base-branch main{flag}",
    )
    end = compose_run_end(
        run_id=pre.run_id, milestone_id=w.ids["M"], token=token, payload={**report, "total": 2}, story_id=w.ids["A"],
        branch_prefix=PREFIX, base_branch="main", workflow=workflow,
    )
    assert (report["stopped"], posted(w)) == (
        [{"story": w.ids["A"], "subtask": w.ids["a1"], "before_phase": "mark_in_progress"}],
        [(w.ids["a1"], canceled.body), (w.ids["M"], end.body)],
    )
```

- [ ] **Step 5: Write the tests of the repair walk**

Append:

```python
FOUND = a_result(json.dumps({"findings": [{"file": "src/app.py", "line": 3, "message": "unused import"}]}), 1)
"""What a checker prints that found one thing."""


def test_a_checked_resume_reads_the_repair_walk_s_checkpoint_and_integrate_resumes_it():
    w = a_board(a_story("A", "a1"))
    check, clean = NO_FINDINGS
    w.fakes.commands.answers = [(check, [clean, FOUND, clean])]
    playing(w, {"fix": [Garbles("not json")]})
    first = drive(w, of_m(w, checks=CHECK))
    turn = w.app.ports.runs.records.run_checkpoint(run_id(w), "check", turn_only=True)
    playing(w)
    checked = [cwd for argv, cwd, _ in w.fakes.commands.calls if argv == check]
    pre = resumed(w)

    with w.engine().recorded(pre) as recorded:
        pass
    report = drive(w, pre)

    agent = w.fakes.launcher.agent
    assert agent is not None
    assert (first["escalated"], first["phase"], turn is not None) == (True, "integrate", True)
    assert (recorded.repair_from, recorded.checkpoints) == (turn, {})
    assert (report["done"], [launch.phase for launch in agent.launches], stored(w).status) == (True, ["fix"], "done")
    assert [cwd for argv, cwd, _ in w.fakes.commands.calls if argv == check] == [*checked, str(INTEGRATED_WORKTREE)]


def a_repair(w: Wired, cap: int, reason: str = "turn", run: str | None = None) -> RunCheckpoint:
    """A checkpoint at `fix` of the repair walk of `run` (`run_id(w)` when none is given), under the digest of the cap
    `cap`."""
    return a_checkpoint(
        "check", 5, reason, phase="fix", workflow="repair", digest=digests(w, cap)["repair"], run_id=run or run_id(w),
    )


@pytest.mark.parametrize("cap, repair", [
    pytest.param(None, lambda w: a_repair(w, 2), id="a-run-with-no-checker-reads-no-repair"),
    pytest.param(3, lambda w: a_repair(w, 3, reason="done"), id="a-repair-saved-done-starts-fresh"),
    pytest.param(3, lambda w: a_repair(w, 3, run=EARLIER_RUN), id="another-run-s-repair-is-not-read"),
])
def test_a_resume_continues_only_its_own_open_repair_walk(cap, repair):
    w = two_stories()
    interrupted(w, **capped(cap))
    saved(w, repair(w))

    with w.engine().recorded(resumed(w)) as recorded:
        pass

    assert recorded.repair_from is None


def test_a_repair_checkpoint_of_another_cap_refuses_the_resume_before_the_hold():
    w = two_stories()
    interrupted(w, **capped(3))
    saved(w, a_repair(w, 2))

    refusal = refused_resume(w, CheckpointMismatchError)

    assert f"but workflow 'repair' now has digest {digests(w, 3)['repair']}" in str(refusal)


def test_a_resumed_story_run_reads_no_repair_walk_even_one_of_its_own_under_another_cap():
    w = two_stories()
    interrupted(w, **capped(3), story_id=w.ids["A"])
    saved(w, a_repair(w, 2))
    pre = resumed(w)

    with w.engine().recorded(pre) as recorded:
        pass

    assert (pre.run_record.config.story_id, recorded.repair_from) == (w.ids["A"], None)
```

- [ ] **Step 6: Run them**

```bash
uv run ruff check tests
uv run pytest -q --durations=10 $T
uv run pytest --collect-only -q $T | grep :: | sort > ~/.cache/ur-tmp/rc75b/after.txt
diff ~/.cache/ur-tmp/rc75b/before.txt ~/.cache/ur-tmp/rc75b/after.txt && echo same ids
```

Expected: no lint error, 90 passed, none over 1 s (slowest about 0.55 s), `same ids`. The file took 5 to 20 s, depending on
how loaded the machine was.

- [ ] **Step 7: See each test fail for the right reason**

Make each flip alone, run `uv run pytest -q --tb=short -k <name> $T`, read that the failure shows the real outcome, put it
back. Every `-k` was seen giving the count in the last column:

| `-k` | Flip | Red |
|---|---|---|
| `then_records_and_reopens` | `(1, "harness_error", (` to `(1, "started", (` | 1 |
| `of_its_own_run` | `(a1, run.id, 4)` to `(a1, run.id, 9)` | 1 |
| `stale_checkpoint_refuses` | `in str(refusal)` to `not in str(refusal)` | 2 |
| `live_run_is_refused` | `"claim_conflict"` to `"lease_acquired"` | 1 |
| `failed_refresh` | add `"run_upsert"` after `"lease_acquired"` | 1 |
| `took_over_on_every_shape` | `if displaced else` to `if not displaced else` | 10 |
| `handed_the_validated` | `("a1", "review")` to `("a1", "explore")` | 1 |
| `construction_asks` | the expected message's `'task'` to `'integrate'` | 1 |
| `digests_of_its_cap` | `("task", 4)` to `("task", 5)` | 1 |
| `another_cap_refuses_the_resume` | the `task` one: `in str(refusal)` to `not in str(refusal)` | 3 |
| `fresh_checked_run` | `== walked` to `!= walked` | 2 |
| `lanes_get_the_digest` | `== walked` to `!= walked` | 3 |
| `by_the_runs_own_workflow` | `(3, EDITS)]` to `(2, EDITS)]` | 2 |
| `recorded_edits_that` | `== PROBLEMS` to `== ()` | 1 |
| `fresh_run_whose_edits` | `["started"]` to `["done"]` | 1 |
| `relaunches_its_own_flow` | `"mark_in_progress"` to `"spec"` | 3 |
| `repair_walk_s_checkpoint` | `["fix"]` to `[]` | 1 |
| `only_its_own_open_repair` | `is None` to `is not None` | 3 |
| `repair_checkpoint_of_another` | `in str(refusal)` to `not in str(refusal)` | 1 |
| `resumed_story_run_reads` | the expected `w.ids["A"]` to `w.ids["B"]` | 1 |

Then make each change below alone in `unlit/modules/runs/application/services/milestone_engine_service.py`, run the file, and
undo it with `git checkout -- unlit`. If time is short, the five marked * are enough; all were seen red:

| Mutant | Tests red |
|---|---|
| * drop `self._upkeep.refresh_git(pre.root)`, or call it after `record_run` | 2 |
| * `_run_digests` ignoring the run's task edits (`None` for `run.config.task_edits`) | 7 |
| `_run_digests` ignoring the run's cap (`None` for `check_cap(run.config)`) | 14 |
| the lanes' `task_digest` read from `self._workflow_digests(None, None)` | 6 |
| * drop `and pre.run_record.config.story_id is None` | 1 (`resumed_story_run_reads`) |
| `repair_from=None` in `RecordedMilestoneRun(...)`, or in `integration.integrate` | 1 each |
| * `checkpoints=None` in `supervisor_plan(...)` | 1 (`handed_the_validated`) |
| `took_over = self._records.took_over(token)` to `took_over = None` | 5 |
| `resumed=False` in `_report` | 10 |
| * drop `reopen_rows(resumed, reopened)` | 1 |
| `except LeaseHeldError` to `except ZeroDivisionError` | 2 |
| the flow name dropped from the cancel comment, or from the run-end comment | 1 each |
| `if workflow not in unchecked:` to `if False:` | 3 |

Finish with `git status --short unlit`: nothing.

- [ ] **Step 8: Delete the rig and the seeds only it used**

```bash
grep -rlw story_rig tests
grep -rlE "\b(seed_story|seed_milestone)\b" tests
```

Expected: the first prints nothing; the second prints `story_rig.py` and `board_seeds.py` only. Then
`git rm tests/modules/runs/application/services/story_rig.py`, and make the whole of `tests/modules/runs/application/services/board_seeds.py`:

```python
PREFIX = "m3"
MILESTONE_TITLE = "Milestone 3: orchestration"


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )
```

```bash
for f in FakeSubtaskWalker FakeWorkflowSteps FakeGraphRunner FakeSubtaskDriver FakeRunRecords FakeOutboxRecords FakeRunsBoard; do
  echo "$f: $(grep -rlw $f tests | tr '\n' ' ')"; done
```

Expected: each is named only under `tests/fakes/`, by tests of `tests/modules/runs/application/ports/` and by
`tests/architecture/test_fakes_are_edges.py`. Leave them and `LEGACY_RUNS` as they are: see "Boundary with RC.76".

- [ ] **Step 9: Say in the map what the tests read now**

In `docs/project/engine-test-map/test_orchestrate.md`, replace the last cell of four rows (`-` old row, `+` new row):

```diff
-| `test_a_stale_resolver_checkpoint_refuses_the_whole_resume_and_writes_nothing:5061` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | row `integrate-resolver`; nothing written is an empty journal |
+| `test_a_stale_resolver_checkpoint_refuses_the_whole_resume_and_writes_nothing:5061` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | row `integrate-resolver`; nothing written is no new event in the store, the run's lease held by another all the while |
-| `test_a_refused_resume_never_takes_a_lease:5324` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | no lease is no `hold` in the journal |
+| `test_a_refused_resume_never_takes_a_lease:5324` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | no lease is no new event in the store; the run's lease is another's, and the refusal is still the checkpoint's |
-| `test_refresh_git_and_first_write_run_inside_the_lease_on_resume:6103` | reshaped | `ME::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` | the journal's order |
+| `test_refresh_git_and_first_write_run_inside_the_lease_on_resume:6103` | reshaped | `ME::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` | each `git` call starts with the lease held and no row written yet; then the order of the store's events |
-| `test_a_still_live_milestone_run_refuses_its_resume_before_touching_git:6185` | reshaped | `ME::test_a_resume_of_a_live_run_is_refused_before_git` | no `refresh_repository` in the journal |
+| `test_a_still_live_milestone_run_refuses_its_resume_before_touching_git:6185` | reshaped | `ME::test_a_resume_of_a_live_run_is_refused_before_git` | the run starts no `git`, and the store takes one `claim_conflict` event |
```

- [ ] **Step 10: Gates and commit**

```bash
uv run ruff check && uv run xarch check --strict
timeout 590 uv run pytest -q
```

Expected: both checks clean, 16029 passed. If the machine is loaded and 590 s is not enough, run the suite in the background
with a longer timeout. Then, with the seconds you measured in Step 6 in the `Time:` line:

```bash
hash=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/rc-75b-tests-runs-test-2655804c.md | head -1)
echo "Plan-Hash is [$hash]"
git add -A tests docs/project/engine-test-map
git commit -F - <<MSG
tests(runs): the resumes and checkpoints of milestone_engine_service run the real code

The twenty tests from test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens to the end run
MilestoneEngineService over the wired program. A resume starts from a run recorded in the real store, or from a real run killed
while the review of its first subtask worked; its checkpoints are committed in the store under the real workflows' digests. The
order of a resume is read at git: the leases held and the events written as each call starts. A refused refresh is a remote that
does not exist; edits that no longer resolve name a phase the workflow does not have. No id is dropped.

story_rig.py lost its last user and is deleted, with seed_milestone, seed_story and MILESTONE of board_seeds.py. The seven runs
fakes it built are now named only by their port tests, which rows of the engine test map name: RC.76 deletes them with those
tests, re-points the rows and empties LEGACY_RUNS, which is unchanged here.

The code wins: a resume over a dead lease writes lease_taken_over, not lease_acquired; a fresh run that does not continue a
checkpoint still reuses the validated plan on the branch; a cancel asked while explore works parks before mark_in_progress.

Map: four notes of test_orchestrate.md say what the tests assert now in place of the journal.

Time: none of the file's 90 tests is over 1 s; the file takes N s, so some average over 150 ms: each is a run over real git.

Plan-Hash: $hash
MSG
git status --short
```

Replace `N` before you run it. Expected: a clean tree. If the hash is empty, stop and report it.
