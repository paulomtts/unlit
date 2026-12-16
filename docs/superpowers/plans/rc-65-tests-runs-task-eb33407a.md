# RC.65 tests(runs): task_resume_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_task_resume_service.py` runs `TaskResumeService` over the real
program (`wired(...)`), with all 66 of its ids kept and none dropped.

**Architecture:** A test that resumes a walk first makes one: a real card run of `C`, killed while its suite or its first
agent ran (`KeyboardInterrupt` from the command runner or the launcher), or escalated at `review` (a garbled result); the
resume then continues the checkpoint that run saved. A test whose resume is refused before it walks seeds the run and a
checkpoint row through `wired(recorded=..., checkpoints=...)`. Assertions on the rig's journal become reads of the store
(rows, events, checkpoints, outbox), the board (comments), `git`, and the edge records (`agent.launches`,
`fakes.launcher.calls`, `fakes.commands.calls`). `Wired.task_resumes` gains one optional argument, `drivers`.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`eb33407a`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, read with `git show docs/real-code-tests-spec:<path>` or
`git show f649c345:<path>` (they are not in this tree).

**State of this plan's code:** every block below was run in this worktree and then taken out again. The file passed
(66 tests) seven times, six of them at once on a loaded machine; the full suite (16052 tests), `ruff check` and
`xarch check --strict` were green with all of it in place.

---

## The card (the spec of this plan)

Card RC.65, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 65; "The
migration recipe".

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_task_resume_service.py` (586 lines).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded, what the board holds, what the repository holds (a ref, a merge commit), or what
  an edge recorded (`agent.launches`, `fakes.detacher.spawns`, `fakes.commands.calls`).
- A scripted exception of `FakeSubtaskWalker` or `FakeWorkflowSteps` (`SubtaskWalkError`, `RecordsRefusedError`,
  `CheckpointMismatchError`, `InvalidWorkflowError`) becomes the condition that makes the real code raise it; where no
  edge reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
   `uv run xarch where <file>` says what the file may import.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword is added to `wired.py` in this task, writing through the real code.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one assertion
   per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does not reach
   its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox; a case only a
   fake of own code could produce is deleted, listed as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <test id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code"`.

**Out of scope:** the other Story G batches (they stay on `story_rig`); other modules' tests; `tests/fakes/edges.py`,
`tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`,
`tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run (`unlit run`, `unlit resume` against the real board) and pushes nothing. This plan creates no file.
- Never `pkill`, `killall` or a pattern kill; stop a stuck test with `timeout 300 uv run pytest ...`.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A resume that never reaches the walk, or walks the wrong turn.** A killed or escalated run that saved another
   checkpoint than the test thinks would pass a status check. Pinned by `payload["resumed_from"]`, the phases launched
   and the commands run in every walked test (`test_an_escalated_card_is_continued_from_its_newest_turn`,
   `test_the_run_ends_as_the_walk_and_the_stop_say`).
2. **A leftover comment that is posted only after the walk.** The outcome's own flush takes the card's older comments
   along, so the order on the board alone proves nothing. Pinned by `posted_at_the_drive` in
   `test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint` (seen failing with the first flush removed).
3. **A refusal that writes a little.** Pinned by `untouched(...)`: the stored run unchanged, no event but
   `lease_acquired` (none for a refusal before the hold), no launch, no comment, and the lease and claim free again.
4. **A claim that lands between the look and the hold.** Pinned by the row `claim` of
   `test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written`: the other run's rows are written as the
   hold asks the id source for its token.
5. **A pause or cancel that arrives as the resumed walk starts.** The control watcher and the walk race, so the parked
   phase is one of `FIRST_STOPS` and never a fixed one; the comment must name the very phase the payload names. Pinned by
   `test_the_outcome_comment_is_posted_after_the_walk[canceled]` and `test_a_canceled_resume_relaunches_its_own_flow`.

## Map of the old fakes to real state

| Old (fake) | New (real) |
|---|---|
| `a_resume_rig(drive=DONE)` | `killed_at_verify()`: a card run killed by a `KeyboardInterrupt` from its suite; the saved turn is `verify`, the last phase, so the resume is short |
| an in-flight subtask with the orphan attempt `PLAN` | walked: `killed_at_explore()` (the first launch raises `KeyboardInterrupt`, its attempt stays `started`); refused: the seeded row `ORPHANED` |
| `SubtaskDrive("escalated", "review", "gave up")` | `failing_at_verify()`: the suite answers exit 1 on the resume; the walk escalates at `verify` (the code wins over `review`) |
| `stopped_when_requested`, `canceled_mid_walk`, `records.controls` | `asking(w, command)`: the pause or cancel goes through the real controller as the driver is built, under the resume's own hold |
| `a_task_checkpoint("parked", ...)` | `a_parked_run()`: a killed run resumed and paused, so its newest checkpoint is a real `parked` one |
| `a_task_checkpoint(...)` of a refused resume | `turned(...)`, seeded by `wired(checkpoints=...)` under the real digest of the run's workflow |
| `(TURN, ENDED)` continued | `escalated_at_review()`; refused before the walk: `THE_REVIEW_ESCALATED` |
| `keeping([], False)` | `THE_UNGATED_REVIEW_ESCALATED` |
| `keeping([], True)` continued | `escalated_at_review(commands=(), allow_no_verification=True)` |
| `board.lock_error` | `board_lock_refused`: the board's lock file replaced by a folder; the walk's own `mark_done` warns too, in place of `w1` |
| `board.failing` | a recorded row whose card, or whose story, the board does not hold |
| `board.cards[A1].status = ...` | the seed's `status`, or `unlit update` through the real CLI |
| `records.claims`, `records.refusal` (claim) | `a_claim_row`: a live `run_leases` row and its `run_claims` row |
| `records.refusal` (lease), `records.displaced` | `a_lease_row` with a live pid, with a dead pid |
| `records.held_runs` | the store holds the ended run and the resume is handed the older record |
| `SubtaskWalkError` from the driver | `CLAUDE.md` of the repository is not UTF-8: the real workflow refuses the walk at `explore`, in the first run and again in the resume |
| `workflow_digests = AskedDigests(...)` | a run really walked under its own flow and checker (continued), or walked without the edits and then recorded with them (refused) |
| `refusing_edits` | `task_edits` that remove a phase the workflow does not have |

**Dropped:** nothing.

**Not observable over real code (said in the commit body):** that the leftover is posted before the first row is
written (the test sees it on the board before the walk starts), and how often the digest seam is asked.

**Step 7 of the recipe:** no fake loses its last user. `FakeSubtaskDriver`, `FakeRunRecords`, `FakeOutboxRecords`,
`FakeRunsBoard` and `FakeWorkflowSteps` keep users in `story_rig.py`, `test_lane_service.py`, `test_supervise_service.py`
and others (deleted by Task 76); `LEGACY_RUNS` does not change. In `story_rig.py`, `an_in_flight_subtask`,
`a_recorded_task_run`, `a_task_checkpoint`, `TASK_RUN_ID`, `A1_WORKTREE` and `Rig.driven_from` lose their last user and go
(Task 2). `Rig.task_resumes` stays: `Rig.resumes`, which `helpers.controller` calls, uses it.

## File Structure

- Modify `tests/modules/runs/application/wired.py`: `Wired.task_resumes` takes an optional driver factory.
- Rewrite `tests/modules/runs/application/services/test_task_resume_service.py`: the migrated tests.
- Modify `tests/modules/runs/application/services/story_rig.py`: what nothing names goes.
- Modify `docs/project/engine-test-map/test_cli.md`: three notes that speak of the old journal.

---

### Task 1: the task resume tests run the real code

**Files:**
- Modify: `tests/modules/runs/application/wired.py` (one import, `Wired.task_resumes`)
- Test (rewrite whole): `tests/modules/runs/application/services/test_task_resume_service.py`

**Interfaces:**
- Consumes: `wired(...)`, `a_lease_row`, `a_repository`, `events`, `git`, `CardSeed`, `RunSeed`, `TASK_PHASES` of
  `tests/modules/runs/application/wired.py`; `a_checkpoint`, `a_milestone_run`, `a_phase_run`, `a_story_run`,
  `a_subtask_run`, `an_attempt` of `tests/modules/runs/builders.py`; `a_result` of `tests/fakes/fake_command_runner.py`.
- Produces: `Wired.task_resumes(self, drivers: DriverFactory | None = None) -> TaskResumeService`, where `DriverFactory`
  is the one of `unlit/modules/runs/application/services/card_run_service.py`. Calls with no argument do what they did.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_task_resume_service.py | grep :: | sort > /tmp/before.txt; wc -l /tmp/before.txt`
Expected: `66 /tmp/before.txt`

- [ ] **Step 2: Rewrite the test file**

Write `tests/modules/runs/application/services/test_task_resume_service.py` with exactly this content:

```python
import contextlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, NOW, REPO, fresh_sandbox
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    CardSeed,
    RunSeed,
    Wired,
    a_lease_row,
    a_repository,
    events,
    git,
    wired,
)
from tests.modules.runs.builders import a_checkpoint, a_milestone_run, a_phase_run, a_story_run, a_subtask_run, an_attempt
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.application.logic.continuable_checkpoint import pending_phase
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.application.services.card_run_service import DriverFactory
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    SubtaskWalkError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint

PREFIX = "t"
RUN_ID = "20260101T000000Z-00000000"
"""The id a run of `C` mints at `NOW`."""
M, S, C = (str(UUID(int=n)) for n in (2, 3, 4))
"""The ids the board gives `CARDS`, in order, under the default id source."""
OTHER, MISSING = str(UUID(int=998)), str(UUID(int=999))
"""Two card ids the board does not hold."""
STEM = "c-00000000"
BRANCH = f"{PREFIX}/task-{STEM}"
WORKTREE = REPO / ".claude/worktrees" / BRANCH
OTHER_RUN = "20251231T235900Z-0000beef"
BEAT = NOW - timedelta(seconds=5)
LIVE_PID, DEAD_PID = 41, 7
ALIVE = {LIVE_PID: True, DEAD_PID: False}
DEAD = LeaseHolder(run_id=RUN_ID, pid=DEAD_PID, host=HERE, heartbeat_at=NOW - timedelta(minutes=10))
LIVE = LeaseHolder(run_id=RUN_ID, pid=LIVE_PID, host=HERE, heartbeat_at=BEAT)
CLAIMED = ClaimHolder(key=card_claim(C), run_id=OTHER_RUN, pid=LIVE_PID, host=HERE, heartbeat_at=BEAT)
CLAIMED_TEXT = (
    f"card {C} is being driven by run {OTHER_RUN} (pid {LIVE_PID} on {HERE}, heartbeat 5s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
LIVE_TEXT = (
    f"run {RUN_ID} is still running in pid {LIVE_PID} on {HERE} (heartbeat 5s ago); wait for it to exit, or"
    f" `unlit status {RUN_ID}`"
)
FRESH = "start a fresh run with `unlit run --card`"
RELAUNCH = f"unlit run --card {C} --branch-prefix {PREFIX} --base-branch main"
SUITE = "uv run pytest"
PASSED = a_result()
FAILED = a_result("1 failed", 1)
SUITE_FAILED = (
    "phase 'verify' gate 'verification_passed_gate' failed: blocked=verification, detail=verification failed:"
    f" {SUITE} — exit 1 — 1 failed"
)
"""The detail of a walk that escalates at `verify` because the suite answered `FAILED`."""
CHECKED = RunConfig(check=CheckConfig(commands=["checker"], max_fixes=3))
CLEAN_CHECK = a_result('{"findings": []}')
EDITS: dict[str, object] = {"remove": ["validate_plan"]}
FAST: dict[str, object] = {"name": "fast", "remove": ["validate_plan"]}
UNRESOLVED: dict[str, object] = {"remove": ["no_such_phase"]}
NO_STEP = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"
FIRST_STOPS = ("explore", "mark_in_progress", "spec")
"""Where a stop asked as a resume at `explore` starts parks the walk."""
ORPHANED = a_phase_run("plan", "started", [an_attempt(1, "started")])
CARDS = [CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")]
HELD = ["lease_acquired"]
STARTED = ["run_upsert", "story_upsert", "subtask_upsert"]


def digest_of(w: Wired, config: RunConfig | None = None) -> str:
    """The digest the real `task` workflow has for a run of `config`."""
    cap = None if config is None or config.check is None else config.check.max_fixes
    edits = None if config is None else config.task_edits
    return w.app.ports.runs.steps.workflow_digests(cap, edits)["task"]


def stored(w: Wired) -> Run:
    run = w.run(RUN_ID)
    assert run is not None
    return run


def statuses(w: Wired) -> tuple[str, str, str]:
    """The stored run's, story's and subtask's statuses."""
    run = stored(w)
    [story] = run.stories
    [subtask] = story.subtasks
    return run.status, story.status, subtask.status


def rewritten(w: Wired, status: str, **config: Any) -> None:
    """The stored run and its subtask recorded `status`, its config updated with `config`."""
    run = stored(w)
    [story] = run.stories
    [subtask] = story.subtasks
    records = w.app.ports.runs.records
    with records.hold(RUN_ID, ()):
        records.record_run(run.model_copy(update={
            "status": status, "config": run.config.model_copy(update=config),
        }))
        records.record_subtask(S, subtask.model_copy(update={"status": status}))


def a_leftover(w: Wired) -> None:
    """The comment `k1` of an earlier life of the run, queued on `C` and never posted."""
    with w.app.ports.runs.records.hold(RUN_ID, ()):
        w.app.ports.runs.outbox.enqueue_comment(run_id=RUN_ID, card_id=C, key="k1", body="leftover", now=NOW)


def updated(w: Wired, status: str) -> None:
    """`C` set to `status` on the board, as a person does."""
    with contextlib.chdir(REPO):
        result = CliRunner().invoke(w.app.cli, ["update", C, "--status", status], obj=w.app)
    assert result.exit_code == 0, result.output


def pending(w: Wired) -> list[str]:
    return [comment.key for comment in w.app.ports.runs.outbox.pending_comments(RUN_ID, None)]


def a_walked(
    status: str,
    *,
    suite: Any = PASSED,
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Sequence[str] = (SUITE,),
    repository: Any = None,
    ended: type[BaseException] | None = None,
    before: Callable[[Wired], None] = lambda w: None,
    **given: Any,
) -> Wired:
    """`C` driven by a real card run of `commands` and `given` whose suite answers `suite` and whose agent plays
    `plays`, which raises `ended` when that is given; the run and its subtask then recorded `status`, and nothing
    launched or run so far. The agent's next plays all pass."""
    w = wired(
        cards=CARDS, plays=plays, commands=[(["pytest"], suite), (["checker"], CLEAN_CHECK)],
        directories=[str(WORKTREE)], alive=ALIVE, repository=repository,
    )
    w.app.ports.runs.records.locate(REPO)
    before(w)
    run = {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main", "commands": list(commands), **given}
    if ended is None:
        w.card_runs().run(C, **run)
    else:
        with pytest.raises(ended):
            w.card_runs().run(C, **run)
    rewritten(w, status)
    w.agent.plays = {}
    w.agent.launches.clear()
    w.fakes.launcher.calls.clear()
    w.fakes.commands.calls.clear()
    return w


def killed_at_verify(status: str = "stopped", suite: Any = PASSED, **given: Any) -> Wired:
    """A card run killed while its suite ran: the newest checkpoint is the `verify` turn, with no attempt left open."""
    return a_walked(status, suite=[KeyboardInterrupt(), suite], ended=KeyboardInterrupt, **given)


def failing_at_verify() -> Wired:
    """`killed_at_verify`, its suite failing from now on."""
    return killed_at_verify(suite=FAILED)


def killed_at_explore(status: str = "stopped", **given: Any) -> Wired:
    """A card run killed while its first agent ran: the newest checkpoint is the `explore` turn, its attempt open."""
    return a_walked(
        status, ended=KeyboardInterrupt, before=lambda w: w.fakes.launcher.answers.append(KeyboardInterrupt()), **given,
    )


def escalated_at_review(status: str = "escalated", **given: Any) -> Wired:
    """A card run whose review never answered JSON: a `review` turn, then the checkpoint of the escalation, no turn."""
    return a_walked(status, plays={"review": [Garbles("not json")]}, **given)


def turned(phase: str | None, reason: str = "turn", seq: int = 3, digest: str = "task-digest", suite: Any = None) -> RunCheckpoint:
    """A checkpoint of `C` for a resume that is refused before it walks: `phase` is its turn in flight, and `suite`,
    when given, the subtask's context it keeps."""
    saved = a_checkpoint(C, seq, reason, phase=phase, digest=digest, run_id=RUN_ID)
    if suite is None:
        return saved
    return replace(saved, agent={**saved.agent, "context_pool": {"items": [{"id": "subtask", "content": suite}]}})


THE_REVIEW_ESCALATED = (
    lambda digest: turned("review", seq=4, digest=digest), lambda digest: turned(None, "escalated", 5, digest),
)
"""A `review` turn, then the checkpoint of the escalation that ended the walk, with no turn."""
NO_GATE = {"commands": [], "allow_no_verification": False}
THE_UNGATED_REVIEW_ESCALATED = (
    lambda digest: turned("review", seq=4, digest=digest, suite=NO_GATE),
    lambda digest: turned(None, "escalated", 5, digest),
)
"""`THE_REVIEW_ESCALATED` of a walk that keeps neither a suite nor the opt-out."""


def a_task_run(
    subtasks: Sequence[SubtaskRun] | None = None, *, status: str = "stopped", config: RunConfig | None = None,
    story: str = S,
) -> Run:
    rows = [a_row(status)] if subtasks is None else list(subtasks)
    return a_milestone_run(RUN_ID, status=status, workflow="task").model_copy(update={
        "repo_dir": REPO, "branch_prefix": PREFIX, "started_at": NOW, "config": config or RunConfig(),
        "stories": [a_story_run(story, rows)],
    })


def a_row(status: str = "stopped", card: str = C, **fields: Any) -> SubtaskRun:
    return a_subtask_run(card, status).model_copy(update={"branch": f"{PREFIX}/task-{card}", **fields})


def a_recorded(
    run: Run, checkpoints: Sequence[Callable[[str], RunCheckpoint]] = (), status: str | None = None,
) -> Wired:
    """`run` in the store and nothing walked, `C` on the board at `status`, with each of `checkpoints` made from the
    digest of `run`'s workflow."""
    digest = ""
    if checkpoints:
        digest = digest_of(wired(), run.config)
        fresh_sandbox()
    w = wired(
        cards=[*CARDS[:2], replace(CARDS[2], status=status)], recorded=[RunSeed(run)], alive=ALIVE,
        checkpoints=[make(digest) for make in checkpoints],
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def resume(
    w: Wired, run: Run | None = None, commands: Sequence[str] = (), drivers: DriverFactory | None = None,
) -> dict[str, Any]:
    return w.task_resumes(drivers).resume(stored(w) if run is None else run, root=REPO, commands=commands)


def asking(w: Wired, command: str) -> DriverFactory:
    """The real drivers, made once `command` (`pause` or `cancel`) was asked of the held run through the real
    controller: the resumed walk is stopped as it starts."""

    def drivers(run: Run) -> Any:
        answer = w.runs.cancel(CancelRun(RUN_ID, REPO)) if command == "cancel" else w.runs.pause(PauseRun(RUN_ID, REPO))
        assert isinstance(answer, ControlRequested), answer
        return w.drivers(run)

    return drivers


def parked_before(payload: Mapping[str, Any]) -> str:
    """The phase the stopped walk parked before, checked to be one of `FIRST_STOPS`."""
    phase = payload["detail"].removeprefix("stopped before ")
    assert phase in FIRST_STOPS, payload["detail"]
    return phase


def lease_token(w: Wired) -> str:
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (RUN_ID,)).fetchone()["token"]


def a_claim_row(w: Wired, holder: ClaimHolder) -> None:
    """The live lease of `holder`'s run and its claim of `holder.key`, written straight into the store."""
    a_lease_row(w, LeaseHolder(
        run_id=holder.run_id, pid=holder.pid, host=holder.host, heartbeat_at=holder.heartbeat_at,
    ))
    with w.app.run_store.connect() as connection:
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at)"
            " SELECT project_id, ?, run_id, token, acquired_at FROM run_leases WHERE run_id = ?",
            (holder.key, holder.run_id),
        )
        connection.commit()


def released(w: Wired) -> bool:
    """Whether the run's lease and the card's claim are free: a new hold of both is taken."""
    try:
        with w.app.ports.runs.records.hold(RUN_ID, (card_claim(C),)):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def kinds(w: Wired, after: int = 0) -> list[str]:
    """The kinds of the store's events from the `after`th on, each one `RUN_ID`'s."""
    found = events(w)[after:]
    assert {run for run, _kind in found} <= {RUN_ID}, found
    return [kind for _run, kind in found]


def launched(w: Wired) -> list[str]:
    return [launch.phase for launch in w.agent.launches]


def suites(w: Wired) -> list[str]:
    """The verification and checker commands run, in order."""
    return [" ".join(call[0]) for call in w.fakes.commands.calls]


def done_comment(resumed_at: str) -> str:
    """The done comment of a card run resumed at `resumed_at`, read off the walk's real documents and commits."""
    plan_hash = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", BRANCH).strip()
    return "\n".join([
        f"unlit · done · run {RUN_ID}",
        f"(resumed at {resumed_at})",
        f"branch: {BRANCH}",
        "commits: 2",
        f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{STEM}.md",
        f"plan: docs/superpowers/plans/{STEM}.md",
        f"verified: `{SUITE}`",
        "review findings fixed: 0",
        f"unlit-key: {RUN_ID}/{C}/done",
    ])


def cancel_comment(before_phase: str, relaunch: str = RELAUNCH) -> str:
    return compose_canceled(
        run_id=RUN_ID, card_id=C, before_phase=before_phase, branch=BRANCH, relaunch=relaunch,
    ).body


def refused(w: Wired, error: type[Exception], run: Run | None = None, commands: Sequence[str] = ()) -> Exception:
    """The `error` a resume of `run` (the stored one when none is given) raises."""
    with pytest.raises(error) as caught:
        resume(w, run, commands)
    return caught.value


def untouched(w: Wired, before: Run | None, after: int) -> tuple[bool, list[str], list[str], list[str], bool]:
    """What a refused resume left: whether the stored run is still `before`, the store's events from the `after`th on,
    the agent launches, `C`'s comments, and whether the run and the card are free."""
    return w.run(RUN_ID) == before, kinds(w, after), launched(w), w.posts()["C"], released(w)


def test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint():
    w = killed_at_explore()
    a_leftover(w)
    before = len(events(w))
    posted_at_the_drive: list[str] = []

    def drivers(run: Run) -> Any:
        posted_at_the_drive.extend(w.posts()["C"])
        return w.drivers(run)

    payload = resume(w, drivers=drivers)

    seen = kinds(w, before)
    opening = [*HELD, "attempt_upsert", *STARTED]
    walked = seen[len(opening):-len(STARTED)]
    assert (
        seen[:len(opening)], set(walked), seen[-len(STARTED):], launched(w), suites(w), payload["resumed_from"],
        posted_at_the_drive, w.posts()["C"], pending(w), released(w),
    ) == (
        opening, {"phase_upsert", "attempt_upsert", "subtask_upsert"}, STARTED, list(TASK_PHASES), [SUITE], "explore",
        ["leftover"], ["leftover", done_comment("explore")], [], True,
    )


@pytest.mark.parametrize("given, commands, ran, verified", [
    pytest.param(killed_at_verify, (), [SUITE], [f"verified: `{SUITE}`"], id="recorded-suite"),
    pytest.param(killed_at_verify, ("make test",), [SUITE], [f"verified: `{SUITE}`"], id="passed-verify-differs"),
    pytest.param(lambda: killed_at_explore(commands=(), allow_no_verification=True), (), [], [], id="opted-out"),
])
def test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out(given, commands, ran, verified):
    w = given()

    payload = resume(w, commands=commands)

    config = stored(w).config
    said = [line for line in w.posts()["C"][-1].splitlines() if line.startswith("verified")]
    assert (payload["status"], suites(w), config.verify, config.allow_no_verification, said) == (
        "done", ran, ran, not ran, verified,
    )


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


def not_posted(comment: str, attempt: int) -> str:
    return (
        f"board comment {comment} on card {C} not posted (attempt {attempt} of 3), will retry: [Errno 21] Is a"
        f" directory: '{board_lock()}'"
    )


def flush_failed() -> list[str]:
    return [not_posted("k1", 1)]


def drive_and_posting_failed() -> list[str]:
    return [
        f"best-effort phase 'mark_done' failed: BoardLockError: [Errno 21] Is a directory: '{board_lock()}'",
        not_posted("k1", 2), not_posted(f"{RUN_ID}/{C}/done", 1),
    ]


KEPT = f"verification: kept from checkpoint: ['{SUITE}']"


@pytest.mark.parametrize("locked, commands, warnings", [
    pytest.param(True, ("make test",), lambda: [*flush_failed(), KEPT, *drive_and_posting_failed()], id="all-three"),
    pytest.param(True, (), lambda: [*flush_failed(), *drive_and_posting_failed()], id="flush-fails"),
    pytest.param(False, (SUITE,), lambda: [], id="same-verify"),
    pytest.param(False, (), lambda: [], id="no-verify"),
])
def test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s(locked, commands, warnings):
    w = killed_at_verify()
    a_leftover(w)
    if locked:
        board_lock_refused(w)

    payload = resume(w, commands=commands)

    assert (payload["warnings"], payload["status"], suites(w)) == (warnings(), "done", [SUITE])


def test_a_refused_resume_with_a_differing_verify_answers_no_payload():
    w = a_recorded(a_task_run(), [lambda digest: turned("implement", digest="old-digest", suite={"commands": [SUITE]})])
    before, seen = stored(w), len(events(w))

    refused(w, CheckpointMismatchError, commands=("make test",))

    assert untouched(w, before, seen) == (True, HELD, [], [], True)


def a_parked_run() -> Wired:
    """A card run killed at its first agent and paused as its resume started: the newest checkpoint is `parked`."""
    w = killed_at_explore()
    payload = resume(w, drivers=asking(w, "pause"))
    checkpoint = w.app.ports.runs.records.run_checkpoint(RUN_ID, C)
    assert checkpoint is not None
    assert (payload["status"], checkpoint.reason) == ("stopped", "parked")
    return w


def next_phase(w: Wired) -> str | None:
    """The phase of the turn the card's newest checkpoint holds."""
    checkpoint = w.app.ports.runs.records.run_checkpoint(RUN_ID, C)
    assert checkpoint is not None
    return pending_phase(checkpoint.agent)


@pytest.mark.parametrize("given, control, ended, resumed_from", [
    pytest.param(killed_at_verify, None, ("done", "done", "done"), "verify", id="done"),
    pytest.param(failing_at_verify, None, ("escalated", "escalated", "escalated"), "verify", id="escalated"),
    pytest.param(killed_at_explore, "pause", ("stopped", "stopped", "stopped"), "explore", id="paused"),
    pytest.param(killed_at_explore, "cancel", ("canceled", "stopped", "stopped"), "explore", id="canceled"),
    pytest.param(a_parked_run, None, ("done", "done", "done"), None, id="parked-checkpoint-to-done"),
])
def test_the_run_ends_as_the_walk_and_the_stop_say(given, control, ended, resumed_from):
    w = given()
    phase = next_phase(w)
    drivers = None if control is None else asking(w, control)

    payload = resume(w, drivers=drivers)

    assert (statuses(w), payload["status"], payload["resumed_from"]) == (ended, ended[0], resumed_from or phase)


@pytest.mark.parametrize("checkpoints, error, message", [
    pytest.param(
        [], NotResumableError,
        lambda now: f"card {C} in run {RUN_ID!r} has no checkpoint to resume from: the run died before its first turn, or"
                    f" it predates checkpoints; {FRESH}",
        id="no-checkpoint",
    ),
    pytest.param(
        [lambda digest: turned(None, "done", digest=digest)], NotResumableError,
        lambda now: f"the newest checkpoint of card {C} in run {RUN_ID!r} is 'done', so there is no turn to continue --"
                    f" only the final status write was lost; {FRESH} if the card still needs work",
        id="done",
    ),
    pytest.param(
        [lambda digest: turned("implement", digest="old-digest")], CheckpointMismatchError,
        lambda now: f"workflow changed since checkpoint: checkpoint #3 of card {C} in run {RUN_ID!r} was saved under"
                    f" digest old-digest, but workflow 'task' now has digest {now}; {FRESH}",
        id="changed-digest",
    ),
    pytest.param(
        [lambda digest: turned(None, "escalated", digest=digest)], NotResumableError,
        lambda now: f"the newest checkpoint of card {C} in run {RUN_ID!r} is 'escalated' with no turn left to run: a"
                    f" phase escalated and ended the walk; {FRESH}",
        id="escalated-no-turn",
    ),
])
def test_a_refused_checkpoint_writes_nothing_under_the_released_hold(checkpoints, error, message):
    w = a_recorded(a_task_run([a_row(phases=[ORPHANED])]), checkpoints)
    a_leftover(w)
    before, seen = stored(w), len(events(w))

    caught = refused(w, error)

    assert (str(caught), untouched(w, before, seen), pending(w)) == (
        message(digest_of(w)), (True, HELD, [], [], True), ["k1"],
    )


def nothing(w: Wired) -> None:
    return None


NOTHING_IN_FLIGHT = f"run {RUN_ID!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"


@pytest.mark.parametrize("run, arrange, error, message", [
    pytest.param(
        a_task_run([a_row("done")]), nothing, NotResumableError,
        f"{NOTHING_IN_FLIGHT} (found: {C}=done); `unlit status {RUN_ID}` shows the run as it stands",
        id="nothing-in-flight-done",
    ),
    pytest.param(
        a_task_run([a_row("escalated")]), nothing, NotResumableError,
        f"{NOTHING_IN_FLIGHT} (found: {C}=escalated); `unlit status {RUN_ID}` shows the run as it stands; it has no"
        " verification suite, and a resume cannot add one to the walk it continues: start it again with"
        f" `{RELAUNCH} --verify <command>`",
        id="nothing-in-flight-escalated",
    ),
    pytest.param(
        a_task_run([a_row(), a_row("started", OTHER)]), nothing, NotResumableError,
        f"run {RUN_ID!r} has 2 subtasks recorded 'started' or 'stopped' ({C}, {OTHER}), and `resume` drives one subtask"
        f" the way `run --card` does; `unlit status {RUN_ID}` shows all of them",
        id="two-in-flight",
    ),
    pytest.param(a_task_run([a_row(card=MISSING)]), nothing, BoardError,
                 f"no card, issue, or document with id {MISSING}", id="card-gone"),
    pytest.param(a_task_run(story=MISSING), nothing, BoardError, f"no card, issue, or document with id {MISSING}",
                 id="parent-gone"),
    pytest.param(a_task_run(), lambda w: a_claim_row(w, CLAIMED), ClaimedError, CLAIMED_TEXT, id="claimed"),
])
def test_a_refusal_before_the_hold_holds_and_writes_nothing(run, arrange, error, message):
    w = a_recorded(run, [lambda digest: turned("implement", digest=digest)])
    arrange(w)
    before, seen = stored(w), len(events(w))

    caught = refused(w, error)

    assert (str(caught), w.run(RUN_ID) == before, kinds(w, seen), launched(w), w.posts()["C"]) == (
        message, True, [], [], [],
    )


def a_live_lease(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    a_lease_row(w, LIVE)


def a_claim_taken_at_the_hold(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    """The other run's claim lands once the resume has looked for one: as its hold asks for a lease token."""
    mint = w.fakes.ids.new

    def new() -> UUID:
        monkeypatch.undo()
        a_claim_row(w, CLAIMED)
        return mint()

    monkeypatch.setattr(w.fakes.ids, "new", new)


@pytest.mark.parametrize("arrange, error, cause, message", [
    pytest.param(a_live_lease, RunIsLiveError, LeaseHeldError, LIVE_TEXT, id="lease"),
    pytest.param(a_claim_taken_at_the_hold, ClaimedError, ClaimHeldError, CLAIMED_TEXT, id="claim"),
])
def test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written(arrange, error, cause, message, monkeypatch):
    w = a_recorded(a_task_run(), [lambda digest: turned("implement", digest=digest)])
    before, seen = stored(w), len(events(w))
    arrange(w, monkeypatch)

    caught = refused(w, error, before)

    assert (str(caught), type(caught.__cause__), w.run(RUN_ID) == before, kinds(w, seen), launched(w)) == (
        message, cause, True, ["claim_conflict"], [],
    )


def test_a_displaced_dead_holder_is_reported_under_took_over():
    w = killed_at_verify()
    a_lease_row(w, DEAD)

    payload = resume(w)

    assert (list(payload)[-1], payload["took_over"]) == (
        "took_over", {"pid": DEAD_PID, "host": HERE, "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


def test_an_orphan_attempt_is_discarded_and_reported():
    w = killed_at_explore()
    [orphan] = stored(w).stories[0].subtasks[0].phases[-1].attempts
    before = len(events(w))

    payload = resume(w)

    explored = next(phase for phase in stored(w).stories[0].subtasks[0].phases if phase.name == "explore")
    assert (
        orphan.status, payload["discarded_attempts"], explored.attempts[0],
        [attempt.status for attempt in explored.attempts], kinds(w, before)[:3],
    ) == (
        "started", [{"phase": "explore", "n": 1}], orphan.model_copy(update={"status": "harness_error"}),
        ["harness_error", "ok"], [*HELD, "attempt_upsert", "run_upsert"],
    )


def overridden(run: Run) -> Run:
    return resumed_run(
        run, commands=(), allow_no_verification=False, launcher="direct", isolation_warning=None,
        harness_override=(120.0, {"plan": 300.0}),
    )


@pytest.mark.parametrize("config, change, timeouts, default, per_phase", [
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, lambda run: run,
                 (600.0, {"review": 900.0}), 600.0, {"review": 900.0}, id="recorded-timeouts"),
    pytest.param({}, lambda run: run, (None, {}), 1800.0, {}, id="no-timeout"),
    pytest.param({"harness_timeout": 600.0}, overridden, (120.0, {"plan": 300.0}), 120.0, {"plan": 300.0}, id="overridden"),
])
def test_the_driver_is_built_from_the_started_record(config, change, timeouts, default, per_phase):
    w = killed_at_explore()
    rewritten(w, "stopped", **config)
    built: list[tuple[Run, bool]] = []

    def drivers(run: Run) -> Any:
        built.append((run, run.config == stored(w).config))
        return w.drivers(run)

    resume(w, change(stored(w)), drivers=drivers)

    [(run, as_stored)] = built
    given = {launch.phase: call[3] for launch, call in zip(w.agent.launches, w.fakes.launcher.calls, strict=True)}
    assert (run.status, as_stored, (run.config.harness_timeout, run.config.harness_timeouts), given) == (
        "started", True, timeouts, {phase: per_phase.get(phase, default) for phase in TASK_PHASES},
    )


def an_unreadable_conventions_file() -> Path:
    """A repository whose `CLAUDE.md` is not UTF-8, which every walk of the `task` workflow refuses at `explore`."""
    repository = a_repository()
    (repository / "CLAUDE.md").write_bytes(b"\xff")
    git(repository, "add", "--all")
    git(repository, "commit", "-q", "-m", "conventions")
    return repository


def test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows():
    w = a_walked("stopped", ended=SubtaskWalkError, repository=an_unreadable_conventions_file())
    before = len(events(w))

    caught = refused(w, SubtaskWalkError)

    seen = kinds(w, before)
    assert (
        "CLAUDE.md exists but cannot be read" in str(caught), seen[:4], set(seen[4:]) <= {"phase_upsert"}, statuses(w),
        released(w), w.posts()["C"], launched(w),
    ) == (True, [*HELD, *STARTED], True, ("started", "started", "started"), True, [], [])


def escalation_comment(token: str) -> str:
    return compose_escalated(
        run_id=RUN_ID, card_id=C, token=token, failed_phase="verify", detail=SUITE_FAILED, reason=None,
    ).body


@pytest.mark.parametrize("given, control, comments", [
    pytest.param(killed_at_verify, None, lambda payload, token: [done_comment("verify")], id="done"),
    pytest.param(failing_at_verify, None, lambda payload, token: [escalation_comment(token)], id="escalated"),
    pytest.param(killed_at_explore, "cancel", lambda payload, token: [cancel_comment(parked_before(payload))],
                 id="canceled"),
    pytest.param(killed_at_explore, "pause", lambda payload, token: [], id="paused"),
])
def test_the_outcome_comment_is_posted_after_the_walk(given, control, comments):
    w = given()
    tokens: list[str] = []
    made = w.drivers if control is None else asking(w, control)

    def drivers(run: Run) -> Any:
        tokens.append(lease_token(w))
        return made(run)

    payload = resume(w, drivers=drivers)

    [token] = tokens
    assert (w.posts()["C"], pending(w)) == (comments(payload, token), [])


@pytest.mark.parametrize("status, message", [
    pytest.param("canceled", f"run {RUN_ID} was canceled; start new work with `unlit run --card`", id="reset"),
    pytest.param("done", f"run {RUN_ID} finished; start new work with `unlit run --card`", id="finished"),
])
def test_a_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written(status, message):
    w = a_recorded(a_task_run(status=status), [lambda digest: turned("implement", digest=digest)])
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError, a_task_run())

    assert (str(caught), untouched(w, before, seen)) == (message, (True, HELD, [], [], True))


@pytest.mark.parametrize("given, resumed_from, agents", [
    pytest.param(escalated_at_review, "review", ["review"], id="an escalation ended the walk"),
    pytest.param(lambda: killed_at_verify("escalated"), "verify", [], id="the turn is still the newest"),
])
def test_an_escalated_card_is_continued_from_its_newest_turn(given, resumed_from, agents):
    w = given()

    payload = resume(w)

    assert (payload["resumed_from"], launched(w), payload["status"], statuses(w)) == (
        resumed_from, agents, "done", ("done", "done", "done"),
    )


VERIFIABLE = RunConfig(verify=[SUITE])


def test_an_escalated_card_with_no_turn_saved_is_refused_with_nothing_written():
    w = a_recorded(
        a_task_run(status="escalated", config=VERIFIABLE), [lambda digest: turned(None, "escalated", digest=digest)],
    )
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError)

    assert ("no turn left to run" in str(caught), untouched(w, before, seen)) == (True, (True, HELD, [], [], True))


@pytest.mark.parametrize("status", ["done", "merged", "canceled", "archived"])
def test_an_escalated_card_finished_or_dropped_since_is_not_run_again(status):
    w = a_recorded(a_task_run(status="escalated", config=VERIFIABLE), THE_REVIEW_ESCALATED, status)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError)

    assert (str(caught), untouched(w, before, seen)) == (
        f"run {RUN_ID} escalated, but card {C} is {status} since, so there is nothing left to continue",
        (True, [], [], [], True),
    )


@pytest.mark.parametrize("recorded", ["started", "stopped"])
@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_card_a_person_has_closed_is_not_resumed(recorded, status):
    run = a_task_run(status=recorded, config=VERIFIABLE)
    w = a_recorded(run, [lambda digest: turned("implement", digest=digest)], status)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError)

    assert (str(caught), untouched(w, before, seen)) == (
        f"run {RUN_ID} {recorded}, but card {C} is {status} since, so there is nothing left to continue",
        (True, [], [], [], True),
    )


@pytest.mark.parametrize("recorded", ["started", "stopped"])
def test_an_in_flight_card_that_is_done_is_still_resumed_to_finish_its_records(recorded):
    w = killed_at_verify(recorded)
    updated(w, "done")

    resume(w)

    assert (suites(w), statuses(w), w.statuses()["C"]) == ([SUITE], ("done", "done", "done"), "done")


def test_a_started_card_whose_walk_ended_escalated_is_continued_from_its_newest_turn():
    w = escalated_at_review("started")

    payload = resume(w)

    assert (payload["resumed_from"], launched(w), statuses(w)) == ("review", ["review"], ("done", "done", "done"))


def test_an_escalated_card_whose_walk_has_no_suite_is_refused_with_the_relaunch():
    w = a_recorded(a_task_run(status="escalated", config=VERIFIABLE), THE_UNGATED_REVIEW_ESCALATED)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError, commands=(SUITE,))

    assert (f"`{RELAUNCH} --verify <command>`" in str(caught), untouched(w, before, seen)) == (
        True, (True, HELD, [], [], True),
    )


def test_an_escalated_card_run_with_the_opt_out_is_continued():
    w = escalated_at_review(commands=(), allow_no_verification=True)

    payload = resume(w)

    assert (payload["resumed_from"], launched(w), statuses(w)) == ("review", ["review"], ("done", "done", "done"))


def test_a_checked_card_run_resumes_from_a_checkpoint_of_its_cap():
    w = killed_at_verify(checks=CHECKED.check)

    payload = resume(w)

    assert (stored(w).config.check, payload["resumed_from"], statuses(w)) == (
        CHECKED.check, "verify", ("done", "done", "done"),
    )


def test_a_checked_card_run_refuses_a_checkpoint_saved_with_no_checker():
    saved = digest_of(wired())
    fresh_sandbox()
    w = a_recorded(a_task_run(config=CHECKED), [lambda digest: turned("implement", digest=saved)])
    before, seen = stored(w), len(events(w))

    caught = refused(w, CheckpointMismatchError)

    assert (str(caught), untouched(w, before, seen)) == (
        f"workflow changed since checkpoint: checkpoint #3 of card {C} in run {RUN_ID!r} was saved under digest {saved},"
        f" but workflow 'task' now has digest {digest_of(w, CHECKED)}; {FRESH}",
        (True, HELD, [], [], True),
    )


@pytest.mark.parametrize("check", [pytest.param(CHECKED.check, id="checked"), pytest.param(None, id="no-checker")])
@pytest.mark.parametrize("unedited, continued", [
    pytest.param(False, True, id="under-its-own-workflow-s-digest"),
    pytest.param(True, False, id="under-the-unedited-digest"),
])
def test_a_task_resume_judges_by_the_runs_own_workflow(check, unedited, continued):
    w = killed_at_verify(checks=check, task_edits=None if unedited else EDITS)
    rewritten(w, "stopped", task_edits=EDITS)
    own, plain = digest_of(w, RunConfig(check=check, task_edits=EDITS)), digest_of(w, RunConfig(check=check))

    if continued:
        answer = resume(w)["status"]
    else:
        answer = str(refused(w, CheckpointMismatchError))

    assert (own != plain, answer == "done", f"saved under digest {plain}, but" in answer, suites(w)) == (
        True, continued, not continued, [SUITE] if continued else [],
    )


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    run = a_task_run([a_row(phases=[ORPHANED])], config=RunConfig(task_edits=UNRESOLVED))
    w = a_recorded(run)
    a_leftover(w)
    before, seen = stored(w), len(events(w))

    caught = refused(w, CheckpointMismatchError)

    assert str(caught) == (
        f"the workflow run {RUN_ID!r} recorded no longer resolves (remove[0]: {NO_STEP}); start new work with unlit run"
        " --card"
    )
    assert isinstance(caught.__cause__, InvalidWorkflowError)
    assert (caught.__cause__.problems, untouched(w, before, seen), pending(w)) == (
        (("remove[0]", NO_STEP),), (True, HELD, [], [], True), ["k1"],
    )


@pytest.mark.parametrize("task_edits, relaunch", [
    pytest.param(FAST, f"{RELAUNCH} --workflow fast", id="a-named-flow"),
    pytest.param(None, RELAUNCH, id="no-flow"),
])
def test_a_canceled_resume_relaunches_its_own_flow(task_edits, relaunch):
    w = killed_at_explore(task_edits=task_edits)

    payload = resume(w, drivers=asking(w, "cancel"))

    assert w.posts()["C"] == [cancel_comment(parked_before(payload), relaunch)]


def test_an_escalated_card_of_a_named_flow_with_no_suite_is_refused_with_its_own_flow():
    config = RunConfig(verify=[SUITE], task_edits=FAST)
    w = a_recorded(a_task_run(status="escalated", config=config), THE_UNGATED_REVIEW_ESCALATED)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError, commands=(SUITE,))

    assert (f"`{RELAUNCH} --workflow fast --verify <command>`" in str(caught), untouched(w, before, seen)) == (
        True, (True, HELD, [], [], True),
    )
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_task_resume_service.py 2>&1 | tail -5`
Expected: `66 failed`. Every test ends with `TypeError: Wired.task_resumes() takes 1 positional argument but 2
were given`.

- [ ] **Step 4: Give `Wired.task_resumes` its driver factory**

Apply to `tests/modules/runs/application/wired.py`:

```diff
diff --git a/tests/modules/runs/application/wired.py b/tests/modules/runs/application/wired.py
index a46a94c9..c8092e71 100644
--- a/tests/modules/runs/application/wired.py
+++ b/tests/modules/runs/application/wired.py
@@ -33,7 +33,7 @@ from unlit.modules.runs.application.services.board_preflight_service import Boar
 from unlit.modules.runs.application.services.board_run_service import BoardRunService
 from unlit.modules.runs.application.services.card_branch_service import CardBranchService
 from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
-from unlit.modules.runs.application.services.card_run_service import CardRunService
+from unlit.modules.runs.application.services.card_run_service import CardRunService, DriverFactory
 from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
 from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
 from unlit.modules.runs.application.services.detach_run_service import DetachRunService
@@ -264,10 +264,12 @@ class Wired:
         ports = self.app.ports.runs
         return CardRunService(self.card_preflights(), ports.records, self.drivers, self._comments(), self.fakes.clock)
 
-    def task_resumes(self) -> TaskResumeService:
+    def task_resumes(self, drivers: DriverFactory | None = None) -> TaskResumeService:
+        """A task resume as `bootstrap/` builds it, its driver made by `drivers` (`self.drivers` when none is given)."""
         ports = self.app.ports.runs
         return TaskResumeService(
-            ports.records, ports.board, self.drivers, self._comments(), self.fakes.clock, ports.steps.workflow_digests,
+            ports.records, ports.board, self.drivers if drivers is None else drivers, self._comments(),
+            self.fakes.clock, ports.steps.workflow_digests,
         )
 
     def resumes(self) -> ResumeService:
```

- [ ] **Step 5: Run it to see it pass**

Run: `timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_task_resume_service.py`
Expected: `66 passed`. It takes 8 s to 13 s with `TMPDIR` in RAM and about 85 s on a slow disk. Log lines
`Task exception was never retrieved ... KeyboardInterrupt` are the killed runs and are no failure.

- [ ] **Step 6: See the tests fail for the right reason**

One at a time, make the change in `unlit/modules/runs/application/services/task_resume_service.py`, run the file, read the
failures, and undo it with `git checkout unlit/modules/runs/application/services/task_resume_service.py`. Expected, as seen
when this plan was written:

| Change | The only tests that fail |
|---|---|
| `flushed = self._comments.flush(root, run_id=run.id)` → `flushed = []` | `test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`; the warnings rows `all-three`, `flush-fails` |
| `refuse_ended_task_run(current)` → `pass` | `test_a_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written`, both rows |
| `update={"status": "harness_error"}` → `update={}` | `test_an_orphan_attempt_is_discarded_and_reported` |
| `self._drivers(started)` → `self._drivers(run)` | `test_the_driver_is_built_from_the_started_record`, all three rows |
| `subtask.status == "escalated" and ungated` → `False` | `test_an_escalated_card_whose_walk_has_no_suite_is_refused_with_the_relaunch`, `test_an_escalated_card_of_a_named_flow_with_no_suite_is_refused_with_its_own_flow` |

Then flip these expectations in the test file, one at a time, run the row, read that the failure shows the outcome the id
names, and put each back:
- `test_the_run_ends_as_the_walk_and_the_stop_say`: the first element of `ended` of the rows `done`, `escalated`,
  `paused`, `canceled`, each to `"x"`; the failure shows the real status.
- `test_a_refusal_before_the_hold_holds_and_writes_nothing`: `error` of the rows `card-gone` and `claimed` to
  `RunIsLiveError`; the failure shows `BoardError` and `ClaimedError`.
- `test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written`: `cause` of both rows to `ValueError`; the
  failure shows `LeaseHeldError` and `ClaimHeldError`.
- `test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows`: the last `SubtaskWalkError` to `BoardError`;
  the failure shows `SubtaskWalkError: ... CLAUDE.md exists but cannot be read`.

Run `git status --short` at the end: only the test file and `wired.py` are changed.

- [ ] **Step 7: Check the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_task_resume_service.py | grep :: | sort > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt && echo same`
Expected: `same`

- [ ] **Step 8: Check the neighbours and commit**

Run: `uv run pytest -q tests/modules/runs/application/test_wired.py tests/architecture && uv run ruff check`
Expected: all pass, `All checks passed!`

```bash
git add tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_task_resume_service.py
git commit -F - <<'EOF'
tests(runs): task_resume_service runs the real code

Each test resumes over the wired program. A resume that walks continues what a real card run left: a run killed while
its suite or its first agent ran (a KeyboardInterrupt from the command runner or the launcher), or one escalated at
review by a garbled result. A resume refused before it walks meets a recorded run and a seeded checkpoint under the real
digest of its workflow. A pause or cancel is asked through the real controller as the driver is built; a board refusal is
the board's lock file replaced by a folder; a late claim is written as the hold asks for its token; a refused walk is a
CLAUDE.md that is not UTF-8. Wired.task_resumes takes an optional driver factory.

The code wins: the escalated walk ends at verify, the suite's phase; a stop asked as the walk starts parks it before one
of its first phases; a refused board lock also makes the walk's mark_done warn, between the kept suite's warning and the
posting's; a refused hold records one claim_conflict event.

Not observable over real code: that the leftover comment is posted before the first row is written (it is on the board
before the walk starts), and how often the digest seam is asked.

Dropped: nothing; all 66 ids are kept.

Time: 66 tests in 8 s to 13 s with the temporary folder in RAM, about 85 s on a slow disk (up to 3 s each there): a
walked test makes one real card run and resumes it, with real git, the store's writes and up to seven launches twice.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

### Task 2: what nothing names goes, and the test map says what is asserted now

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py`
- Modify: `docs/project/engine-test-map/test_cli.md:828`, `:832`, `:926`

**Interfaces:**
- Consumes: Task 1 (the migrated file no longer imports `story_rig`).
- Produces: nothing new. `story_rig.py` loses `an_in_flight_subtask`, `a_recorded_task_run`, `a_task_checkpoint`,
  `TASK_RUN_ID`, `A1_WORKTREE` and `Rig.driven_from`.

- [ ] **Step 1: See that nothing names them**

Run: `grep -rnwE "an_in_flight_subtask|a_task_checkpoint|TASK_RUN_ID|A1_WORKTREE|driven_from" tests --include=*.py | grep -v story_rig.py; grep -rnw a_recorded_task_run tests --include=*.py | grep -v story_rig.py`
Expected: only `tests/modules/runs/application/test_resume.py`, whose `a_recorded_task_run` is its own function.

- [ ] **Step 2: Delete them**

Apply to `tests/modules/runs/application/services/story_rig.py`:

```diff
diff --git a/tests/modules/runs/application/services/story_rig.py b/tests/modules/runs/application/services/story_rig.py
index 96c17d18..457b6054 100644
--- a/tests/modules/runs/application/services/story_rig.py
+++ b/tests/modules/runs/application/services/story_rig.py
@@ -58,9 +58,9 @@ from unlit.modules.runs.application.services.task_resume_service import TaskResu
 from unlit.modules.runs.domain.census import SubtaskPlan
 from unlit.modules.runs.domain.comment import Comment
 from unlit.modules.runs.domain.errors import InvalidWorkflowError
-from unlit.modules.runs.domain.models import PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
+from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun
 from unlit.modules.runs.domain.preflight import MilestonePreflight
-from unlit.modules.runs.domain.resume import CARD_WORKFLOW, MILESTONE_WORKFLOW, RunCheckpoint
+from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
 from unlit.modules.runs.domain.settings import AgentPhases, ProfileValues
 from unlit.modules.runs.domain.steps import TipMerge, WalkEnd
 
@@ -75,8 +75,6 @@ A2_BRANCH = subtask_branch(PREFIX, SubtaskPlan(A2, "Story 1 subtask 2", "todo"))
 B1_BRANCH = subtask_branch(PREFIX, SubtaskPlan(B1, "Story 2 subtask 1", "todo"))
 RUN_ID = mint_run_id(A, NOW)
 MILESTONE_RUN_ID = mint_run_id(MILESTONE, NOW)
-TASK_RUN_ID = mint_run_id(A1, NOW)
-A1_WORKTREE = worktree_for(ROOT, A1_BRANCH)
 DIGESTS = {"task": TASK_DIGEST, "integrate": "integrate-digest-1"}
 INTEGRATION = integration_branch(PREFIX)
 INTEGRATION_WORKTREE = worktree_for(ROOT, INTEGRATION)
@@ -172,7 +170,6 @@ class Rig:
     integrate_ends: list[WalkEnd | Exception] = field(default_factory=list)
     integrate_repairs: list[WalkEnd | Exception] = field(default_factory=list)
     integration_error: BaseException | None = None
-    driven_from: list[Run] = field(default_factory=list)
     isolation: FakeIsolationProbe = field(default_factory=FakeIsolationProbe)
     profiles: FakeRunSettings = field(default_factory=a_silent_profile)
     phases: AgentPhases = PHASES
@@ -247,7 +244,6 @@ class Rig:
 
     def drivers(self, run: Run) -> FakeSubtaskDriver:
         self.journal.append(("drivers", run.id))
-        self.driven_from.append(run)
         return self.driver
 
     def card_runs(self) -> CardRunService:
@@ -420,53 +416,6 @@ def a_recorded_milestone_run(stories: Sequence[StoryRun] = ()) -> Run:
     )
 
 
-def an_in_flight_subtask(
-    status: str = "stopped", *, phases: Sequence[PhaseRun] = (), worktree: Path | None = A1_WORKTREE,
-) -> SubtaskRun:
-    return SubtaskRun(
-        card_id=A1, branch=A1_BRANCH, base_branch="main", status=status, worktree_path=worktree, phases=list(phases),
-    )
-
-
-def a_recorded_task_run(
-    subtasks: Sequence[SubtaskRun] | None = None, *, status: str = "stopped", config: RunConfig | None = None,
-) -> Run:
-    story = StoryRun(
-        card_id=A, title="Story 1", level=0, status="started",
-        subtasks=[an_in_flight_subtask()] if subtasks is None else list(subtasks),
-    )
-    return Run(
-        id=TASK_RUN_ID,
-        workflow=CARD_WORKFLOW,
-        repo_dir=ROOT,
-        base_branch="main",
-        branch_prefix=PREFIX,
-        status=status,
-        started_at=NOW,
-        config=RunConfig() if config is None else config,
-        stories=[story],
-    )
-
-
-def a_task_checkpoint(
-    reason: str = "turn",
-    *,
-    current: str | None = "implement",
-    queue: Sequence[str] = (),
-    digest: str = TASK_DIGEST,
-    kept: Sequence[str] | None = None,
-) -> RunCheckpoint:
-    agent: dict[str, Any] = {
-        "current_turn": None if current is None else {"kwargs": {"phase": current, "loop": 0}},
-        "queue": [{"kwargs": {"phase": phase, "loop": 0}} for phase in queue],
-    }
-    if kept is not None:
-        agent["context_pool"] = {"items": [{"id": "subtask", "content": {"commands": list(kept)}}]}
-    return RunCheckpoint(
-        run_id=TASK_RUN_ID, card_id=A1, seq=3, workflow=CARD_WORKFLOW, digest=digest, reason=reason, agent=agent,
-    )
-
-
 def post(comment: Comment) -> tuple:
     return ("comment_add", comment.card_id, comment.body, "unlit")
 
```

- [ ] **Step 3: Update the test map's notes**

Apply to `docs/project/engine-test-map/test_cli.md`:

```diff
diff --git a/docs/project/engine-test-map/test_cli.md b/docs/project/engine-test-map/test_cli.md
index 5a294266..24cdf1de 100644
--- a/docs/project/engine-test-map/test_cli.md
+++ b/docs/project/engine-test-map/test_cli.md
@@ -825,11 +825,11 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
 | `test_checkpoint_resume_phase_refuses_an_escalated_row_with_no_turn_left:8708` | moved | `VP::test_checkpoint_resume_phase` | row `escalated-no-turn` |
 | `test_checkpoint_resume_phase_continues_an_escalated_row_that_still_holds_a_turn:8719` | moved | `VP::test_checkpoint_resume_phase` | row `escalated-with-a-turn` |
 | `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` | reshaped | `tests/modules/runs/application/services/test_lane_service.py::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh`, `tests/modules/runstore/adapters/test_db_run_store.py::test_latest_open_checkpoint_across_runs`, `tests/modules/runs/application/logic/test_continuable_checkpoint.py::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` | the lane's rows (a turn under the digest, another digest, no turn left); the read's rows (a closed card, an unsaved card); the judgment |
-| `test_a_pygents_run_killed_in_plan_resumes_at_plan_from_its_checkpoint:8980` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`, `WS::test_walk_subtask` | the checkpoint reaches the drive as `resume_from`; row `a kept resume continues at its pending phase`; the `run` half is the setup |
+| `test_a_pygents_run_killed_in_plan_resumes_at_plan_from_its_checkpoint:8980` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`, `WS::test_walk_subtask` | the walk goes on from the saved turn, its orphan marked before; row `a kept resume continues at its pending phase`; the `run` half is the setup |
 | `test_a_pygents_resume_with_its_worktree_deleted_re_adds_it_and_resumes_at_implement:9023` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s`, `WS::test_walk_subtask` | row `all-three` (the walk's warnings reach the payload); row `a missing worktree on a surviving branch is re-added` (Finding 52) |
 | `test_a_pygents_resume_with_worktree_and_branch_gone_declines_the_checkpoint:9047` | reshaped | `VY::test_the_payload_reports_the_resume`, `WS::test_walk_subtask` | row `declined`; row `a missing worktree on a gone branch starts over` (Finding 52) |
 | `test_a_pygents_resume_marks_the_orphan_attempt_harness_error:9075` | reshaped | `VT::test_an_orphan_attempt_is_discarded_and_reported` | recorded `harness_error` before the run row |
-| `test_a_task_resume_posts_its_runs_pending_comments_before_the_walk_goes_on:9088` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint` | `pending_comments` asked between the hold and the first write |
+| `test_a_task_resume_posts_its_runs_pending_comments_before_the_walk_goes_on:9088` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint` | the leftover comment is on the board before the walk goes on |
 | `test_a_task_resume_whose_start_flush_fails_warns_and_still_walks:9129` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `flush-fails` |
 | `test_a_task_resume_with_a_different_verify_announces_the_kept_suite:9173` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `differs`; row `all-three` |
 | `test_a_task_resume_with_the_same_verify_says_nothing_of_the_suite:9190` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `same`; row `same-verify` |
@@ -923,7 +923,7 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
 | `test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3:11858` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | row `records-refused-store-busy`; the raise from real rows is Finding 70's |
 | `test_resume_takes_over_a_dead_lease_and_says_so:11919` | reshaped | `VT::test_a_displaced_dead_holder_is_reported_under_took_over`, `VS::test_a_dead_lease_does_not_block_a_resume` | |
 | `test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing:11946` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed` |
-| `test_a_resume_refuses_a_claimed_card_before_opening_the_store:11981` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed`: `hold` never asked |
+| `test_a_resume_refuses_a_claimed_card_before_opening_the_store:11981` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed`: no lease event is recorded |
 | `test_a_resume_that_loses_the_lease_race_is_run_is_live_and_writes_nothing:12007` | reshaped | `VT::test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written` | row `lease` |
 | `test_status_lists_the_claims_of_the_live_lease:12044` | reshaped | `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | rows `live`, `stale`; rows `live-local-lease`, `stale-lease-claims-hidden` |
 | `test_readers_never_take_a_lease_or_a_lock:12064` | reshaped | `R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing`, `RL::test_reading_writes_nothing`, `RN::test_a_refusal_is_the_same_with_or_without_dry_run`, `DY::test_a_board_preview_checks_no_claim` | the status and `runs` halves; `logs` half: `RL::test_reading_writes_nothing`; the dry run half: no `hold`, no claim read |
```

- [ ] **Step 4: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (the suite takes about five minutes; give the command a timeout of 600 s or run it in the background).

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/story_rig.py docs/project/engine-test-map/test_cli.md
git commit -F - <<'EOF'
tests(runs): the rig's task run builders go, as nothing names them

an_in_flight_subtask, a_recorded_task_run, a_task_checkpoint, TASK_RUN_ID, A1_WORKTREE and Rig.driven_from had only the
task resume tests as users. No fake loses its last user, so LEGACY_RUNS is unchanged. Three notes of the engine test map
say what the task resume tests assert now in place of the old journal.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

## Report at the end of the card

Say: 66 ids kept, none dropped; the file's time and its slowest tests on the machine used, with the reason (one real card
run and one resume per walked test); the code-wins list of Task 1's commit body; the fakes that stay and why.
