# RC.63 tests(runs): card_run_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_card_run_service.py` runs the real code over `wired(...)`
(cards on the real board in a sandbox repository, real `git`, the real run store, the real `task` workflow walked by a
`ScriptedAgent`, `FakeCommandRunner` for the suite), 29 of its 31 ids kept and two dropped by name.

**Architecture:** `Wired.card_runs()` and `Wired.card_preflights()` already exist in
`tests/modules/runs/application/wired.py` and build `CardRunService` exactly as `bootstrap/` does; `wired.py` is not
changed. The test file stops scripting `FakeRunsBoard`, `FakeRunRecords`, `FakeSubtaskDriver`, `FakeOutboxRecords` and
`story_rig.card_run_service`/`fitting_branches`, and writes the state they stood for: a walk's end is what the
scripted agent and the sandbox make the real walk do (a passing walk is `done`; a review that answers a blocker is
`escalated` at `review`; a file where the worktree goes is `escalated` at `worktree`); a pause or cancel is asked
through the real controller (`w.runs.pause` / `w.runs.cancel`) inside `recorded(...)`, before `engine(...)`; a board
refusal is the board's lock file replaced by a folder; a drive that raises is a flow that does not resolve
(`SubtaskWalkError`) or a `KeyboardInterrupt` from the command runner; a held lease is a `run_leases` row
(`a_lease_row`); a late claim is a live hold taken after the preflight. Every assertion on a fake's journal becomes an
assertion on the payload, on what the store holds (`w.run(run_id)`, `events(w)`, the `run_leases` row), on what the
board holds (`w.posts()`), on what `git` shows, or on what an edge recorded (`w.agent.launches`,
`w.fakes.launcher.calls`, `w.fakes.commands.calls`).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`dce2d581`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`,
read with `git show docs/real-code-tests-spec:<path>` or `git show f649c345:<path>` (they are not in this tree).

---

## The card (the spec of this plan)

Card RC.63, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 63; "The
migration recipe".

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_card_run_service.py` (438 lines).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded, what the board holds, what the repository holds (a ref, a merge commit), or
  what an edge recorded (`agent.launches`, `fakes.detacher.spawns`, `fakes.commands.calls`).
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- How a test steers a walk to an end: `done` is the default; `escalated` at an agent phase is an `Answers(...)` the
  gate refuses; a stop is a control asked through the real store; a busy board is a real refused lock.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
   `uv run xarch where <file>` says what the file may import.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword is added to `wired.py` in this task, writing through the real code.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one
   assertion per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does
   not reach its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox (a missing file,
   a folder where a file is expected, a held lock, a row that says so); a case only a fake of own code could produce
   is deleted, listed as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <test id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code" -m "Dropped: ..."`.

**Out of scope:** the other Story G batches (they stay on `story_rig`); other modules' tests; `tests/fakes/edges.py`
and `tests/fakes/scripted_agent.py` (no knob is needed); `tests/fakes/fake_board_port.py`; `tests/scenario/`,
`tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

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
- Run `uv run xarch where <path>` before creating any file. A card starts no run and pushes nothing.
- The test file may import only: `runs`' own `application/services/`, `application/logic/`, `domain/`,
  `application/ports/`, `contract/`; `kernel/`; `bootstrap/`; `tests/fakes/`; test code from `tests/modules/runs/`.
  It may NOT import `unlit.modules.workflow...` (so no `CommandResult`: a passing command is added to
  `w.fakes.commands.passing`).
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A stop that lands at a different phase.** A pause or cancel is asked once the run is held and before `engine`
   starts the walk; the store's watcher applies it on its first poll, racing the walk's set-up. Probes of the real code:
   with no `task_edits` the walk parked before `explore` (the stop arrived during the `worktree` step) in every run;
   with `task_edits` it parked before `worktree` (resolving the flow is slower). So the stop rows assert, through
   `parked_before(answer)`, that the walk parked before one of `FIRST_STOPS` (`worktree`, `explore`), never reached an
   agent, and that the payload's detail and the cancel comment name that same phase. Only
   `test_a_card_run_ends[cancel-meets-escalation]` needs the stop to land after `worktree` began (else the walk parks
   before it and never escalates): it relies on the no-edits timing seen in every probe. If it ever flakes, report it;
   do not loosen it into another outcome.
2. **A row that passes for the wrong reason.** Every row asserts the whole payload, the three stored statuses and the
   card's comments, so a walk that ends another way fails. The `done` rows need the suite: without `commands=["true"]`
   (or `allow_no_verification=True`) the real walk escalates at `explore`'s verification gate; without the worktree in
   `w.fakes.commands.directories` it escalates at `verify`. `a_board` does both, and the flips of Step 5 show each.
3. **Waits that leave the run held or the store half-written.** Every raise path asserts the hold is released (a new
   hold of the run id and the card's claim is taken: `released(w)`) and that the run and story rows stay `started`.
4. **State leaking between the two walks of `test_engine_inside_recorded_answers_what_run_answers`.** The test calls
   `fresh_sandbox()` between them, as `test_detach_run_service.py` does; both walks then mint the same ids from
   `SPREAD_UUIDS` at the same `NOW`, so equal payloads, events and comments mean equal behaviour, not shared state.
5. **The suite growing slow.** Each test walks the real `task` workflow once (about 0.5 to 1 s; the two-walk test about
   2 s). The file is about 35 s. Named in the commit body with where the time goes (seven scripted agent launches,
   real `git worktree add` and commits, the run store's writes); nothing to fix in this card.

## Map of the old fakes to real state

| Old (fake) | New (real) |
|---|---|
| `a_rig(drive)` (`FakeRunsBoard` + `FakeRunRecords` + `FakeSubtaskDriver` + `FakeOutboxRecords`) | `a_board(...)`: `wired(cards=BOARD, now=NOW, uuids=SPREAD_UUIDS, ...)`, the worktree of the card registered as a directory with the command runner, `REPO` located |
| `ROOT = Path("/w/repo")` | `REPO` |
| `DONE` drive | the default walk with `commands=["true"]`: every phase passes |
| `ESCALATED` drive (`review`, `two blockers left`) | `plays={"review": [Answers({"unresolved_blockers": ["b1"]})]}`: the real review gate refuses; detail `REVIEW_DETAIL`, reason `b1` |
| `stopped_when_requested` + `controls=("cancel",)` / `("pause",)` | `controlled(w, "cancel" / "pause")`: the control asked through `w.runs` inside `recorded`; the walk parks before its first step or its first agent phase (`worktree` or `explore`; the code wins over `review`) |
| `ESCALATED` + `("cancel",)` | a file where the worktree goes (`worktree_in_the_way`) + a cancel: escalated at `worktree`, the run `canceled` |
| `DONE` + `("cancel",)` (late cancel) | dropped: no edge sits between the walk's end and the final control sweep |
| `rig.board.lock_error = LOCK_BUSY` | `board_lock_refused(w)`: the board's lock file replaced by a folder (`[Errno 21] Is a directory`); the drive itself then warns for `mark_in_progress` and `mark_done` (the code wins: two real drive warnings) |
| `refusal=LIVE_LEASE` | `a_lease_row(w, LeaseHolder(run_id, 4242, "box", BEAT))` with pid 4242 alive |
| `refusal=CLAIM_AFTER` | a preflight, then another run's live hold of the claim (`claimed(w)`), the clock 12.9 s on, then `recorded(pre)`; the holder is this process on `HERE` (the code wins over `4242`/`box`) |
| a refused hold writes nothing | the store records one `claim_conflict` event for the refused run, and nothing else (the code wins) |
| `CHECK` reaching the driver | the real `check` step runs `uv run pytest -q`; its empty stdout is no findings document, so the walk escalates at `check` |
| `a_rig(RuntimeError(...))` | `task_edits` that do not resolve: the real walk raises `SubtaskWalkError` (a `RuntimeError`) |
| `a_rig(KeyboardInterrupt())` | `wired(commands=[(["true"], KeyboardInterrupt())])`: the command runner raises it at `verify` |
| `a_rig(LeaseHeldError(...))` from the drive | the same error raised inside `recorded(pre)`'s block, which is what the contract is about |
| `rig.records.journal` order | `events(w)` kinds: `lease_acquired`, `run_upsert`, `story_upsert`, `subtask_upsert`, the walk's events, then `run_upsert`, `story_upsert`, `subtask_upsert` |
| `rig.built`, `drive_entry()` | the stored run row's `config`; the launches the agent played (`w.agent.launches`) with the timeout each was given (`w.fakes.launcher.calls`); the commands run (`w.fakes.commands.calls`); the worktree's branch through `git` |
| `rig.outbox.calls` | the board's comments (`w.posts()`): posted exactly once |
| `TOKEN = "lease-token"` | `TOKEN = SPREAD_UUIDS[5].hex`, the lease token the id source mints for the run's hold; `test_recorded_...` reads it back from the `run_leases` row |

**Not observable over real code (kept tests, named in the commit body):** that the driver is built exactly once and
that the drive gets a `tuple` and the same `StopSignal` object (the tests assert the walk's effects instead: one launch
per phase, the commands run, the stop's park); the outbox's call order (the comment is on the board once).

**Dropped:**
- `test_a_card_run_ends[late-cancel-after-done]`: moved to
  `tests/modules/runs/application/logic/test_card_run_status.py::test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status[cancel-done]`
  (and the comment: `tests/modules/runs/application/logic/test_card_outcome_comment.py::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first[done-under-a-cancel]`);
  over real code a cancel lands either inside the walk (it parks) or nowhere, since no edge sits between the walk's end
  and the final control sweep.
- `test_a_flush_failure_other_than_a_board_refusal_propagates_after_the_outcome_rows_and_the_release`: moved to
  `tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_lost_lease_while_marking_propagates_and_counts_no_failure`;
  no edge sits between the outcome rows and the outbox's mark, and an exception under the hold propagating after the
  release is pinned by `test_an_error_inside_the_hold_is_never_translated`.

**Step 7:** no fake or helper loses its last user. `FakeSubtaskDriver`, `FakeOutboxRecords`, `FakeRunRecords`,
`FakeRunsBoard` keep users (`story_rig.py`, `test_lane_service.py`, `test_supervise_service.py`, ...);
`story_rig.card_run_service` and `story_rig.fitting_branches` are used inside `story_rig.py` itself (deleted by Task
76); `board_seeds.py` keeps users. `LEGACY_RUNS` does not change. Two rows of `docs/project/engine-test-map/test_cli.md`
change (Task 1, Step 7).

---

### Task 1: `test_card_run_service.py` runs the real code

**Files:**
- Modify (rewrite whole): `tests/modules/runs/application/services/test_card_run_service.py`
- Modify: `docs/project/engine-test-map/test_cli.md` (two rows of the `## Added` table, lines 1195 and 1201)
- Read only: `unlit/modules/runs/application/services/card_run_service.py` (the contract under test),
  `tests/modules/runs/application/wired.py` (`wired`, `Wired.card_runs`, `Wired.card_preflights`, `Wired.run`,
  `Wired.posts`, `events`, `a_lease_row`, `git`, `CardSeed`, `SPREAD_UUIDS`, `TASK_PHASES`), `tests/fakes/edges.py`
  (`REPO`, `DATA`, `HERE`, `fresh_sandbox`), `tests/fakes/scripted_agent.py` (`Answers`),
  `tests/modules/runs/application/services/test_detach_run_service.py` (the `released` helper's model),
  `tests/modules/runs/application/services/test_comment_outbox_service.py` (the `lock_refused` step's model)

**Interfaces:**
- Consumes (all exist): `wired(cards=, plays=, commands=, now=, uuids=, alive=) -> Wired`; `Wired.card_runs() ->
  CardRunService` (`run(card_id, *, root, branch_prefix, base_branch, commands, allow_no_verification, launcher,
  isolation_warning, harness_timeout, harness_timeouts, max_limit_wait_hours, checks, task_edits) -> dict`,
  `recorded(pre) -> ContextManager[str]`, `engine(pre, token, *, commands, allow_no_verification) -> dict`);
  `Wired.card_preflights().preflight(card_id, **same keywords) -> CardPreflight`; `Wired.run(run_id) -> Run | None`;
  `Wired.posts() -> dict[str, list[str]]`; `Wired.ids`; `Wired.agent.launches: list[AgentLaunch]` (`.phase`, `.cwd`,
  `.brief`); `Wired.fakes.launcher.calls: list[(mode, argv, cwd, timeout, stdout_path, handle)]`;
  `Wired.fakes.commands.calls: list[(argv, cwd, env)]`, `.passing: list[list[str]]`, `.directories: set[str]`;
  `Wired.fakes.clock.advance(seconds)`; `Wired.runs.cancel(CancelRun(run_id, repo))`,
  `Wired.runs.pause(PauseRun(run_id, repo))` → `ControlRequested`; `Wired.app.ports.runs.records` (`locate`, `hold`,
  `hand_off`); `Wired.app.ports.runs.board` (`show`, `write_lock`); `Wired.app.run_store.connect()`;
  `events(w) -> list[tuple[str, str]]`; `a_lease_row(w, LeaseHolder)`; `git(repository, *args) -> str`;
  `fresh_sandbox()`.
- Produces: nothing other cards use (all helpers are private to the test file).

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_card_run_service.py | grep :: > /tmp/before.txt; wc -l /tmp/before.txt`
Expected: `31 /tmp/before.txt`.

- [ ] **Step 2: Check what the file may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_card_run_service.py`
Expected: integration tier; may import its own module's `application/services/`, `application/logic/`, `domain/`,
`application/ports/`, `contract/`, `kernel/`, `bootstrap/` and `tests/fakes/`; test code from `tests/modules/runs/`
only.

- [ ] **Step 3: Rewrite the test file over `wired(...)`**

Replace the whole of `tests/modules/runs/application/services/test_card_run_service.py` with:

```python
import os
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, HERE, REPO, fresh_sandbox
from tests.fakes.scripted_agent import Answers, Play
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    CardSeed,
    Wired,
    a_lease_row,
    events,
    git,
    wired,
)
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    ParentlessCardError,
    RunIsLiveError,
    SubtaskWalkError,
)
from unlit.modules.runs.domain.models import CheckConfig, RunConfig
from unlit.modules.runs.domain.preflight import CardPreflight

PREFIX = "m3"
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
MILESTONE = "Milestone 3: orchestration"
STORY = "Story 1"
SUBTASK = "Story 1 subtask 1"
BOARD = (CardSeed(MILESTONE), CardSeed(STORY, parent=MILESTONE), CardSeed(SUBTASK, parent=STORY))
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = SPREAD_UUIDS[5].hex
"""The token of the run's lease: the id the id source mints for the run's hold."""
PID = 4242
BEAT = NOW - timedelta(seconds=12.9)
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
FAST = {"name": "fast", "remove": ["validate_plan"]}
UNRESOLVED = {"name": "task", "remove": ["no_such_phase"]}
REVIEW_BLOCKED: dict[str, Sequence[Play]] = {"review": [Answers({"unresolved_blockers": ["b1"]})]}
REVIEW_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
FLOW_REFUSED = (
    "the run's recorded flow no longer resolves: remove[0]: names no built-in step; they are: explore, spec,"
    " validate_spec, plan, validate_plan, implement, review"
)
FIRST_STOPS = ("worktree", "explore")
"""Where a stop asked before the drive parks the walk: before its first step, or before its first agent phase."""
STARTED_EVENTS = ["lease_acquired", "run_upsert", "story_upsert", "subtask_upsert"]
OUTCOME_EVENTS = ["run_upsert", "story_upsert", "subtask_upsert"]


def a_board(
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Sequence[tuple[Sequence[str], object]] = (),
    passing: Sequence[Sequence[str]] = (),
    alive: Mapping[int, bool] | None = None,
) -> Wired:
    """`MILESTONE`, `STORY` and its one subtask `SUBTASK` on a real board in `REPO`, the clock at `NOW`, each card with
    its own short id; the agent plays `plays`, the command runner answers `commands`, then passes `["true"]` and
    `passing`, and holds the card's worktree as a directory; `REPO` is located."""
    w = wired(cards=BOARD, plays=plays, commands=commands, now=NOW, uuids=SPREAD_UUIDS, alive=alive)
    w.fakes.commands.passing.extend(list(each) for each in passing)
    w.fakes.commands.directories.add(str(worktree_of(w)))
    w.app.ports.runs.records.locate(REPO)
    return w


def run_id(w: Wired) -> str:
    return mint_run_id(w.ids[SUBTASK], NOW)


def branch_of(w: Wired) -> str:
    return task_branch(PREFIX, w.app.ports.runs.board.show(w.ids[SUBTASK], repo_dir=REPO))


def worktree_of(w: Wired) -> Path:
    return worktree_for(REPO, branch_of(w))


def given(**overrides: Any) -> dict[str, Any]:
    return {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main", "commands": ["true"], **overrides}


def run_card(w: Wired, title: str = SUBTASK, **overrides: Any) -> dict[str, Any]:
    return w.card_runs().run(w.ids[title], **given(**overrides))


def preflight(w: Wired, **overrides: Any) -> CardPreflight:
    return w.card_preflights().preflight(w.ids[SUBTASK], **given(**overrides))


def controlled(w: Wired, command: str, **overrides: Any) -> dict[str, Any]:
    """The card run split at `recorded`: `command` (`pause` or `cancel`) asked through the real controller once the run
    is held, then the engine."""
    asked = given(**overrides)
    service = w.card_runs()
    pre = w.card_preflights().preflight(w.ids[SUBTASK], **asked)
    with service.recorded(pre) as token:
        control = CancelRun(pre.run_id, REPO) if command == "cancel" else PauseRun(pre.run_id, REPO)
        answer = w.runs.cancel(control) if command == "cancel" else w.runs.pause(control)
        assert isinstance(answer, ControlRequested), answer
        return service.engine(
            pre, token, commands=asked["commands"], allow_no_verification=asked.get("allow_no_verification", False),
        )


def parked_before(answer: dict[str, Any]) -> str:
    """The phase a stopped walk parked before, checked to be one of `FIRST_STOPS`."""
    phase = answer["detail"].removeprefix("stopped before ")
    assert phase in FIRST_STOPS, answer["detail"]
    return phase


def rows(w: Wired) -> tuple[str, str, str]:
    """The stored run's, story's and subtask's statuses."""
    run = w.run(run_id(w))
    assert run is not None
    story = run.stories[0]
    return run.status, story.status, story.subtasks[0].status


def kinds(w: Wired) -> list[str]:
    return [kind for _run, kind in events(w)]


def released(w: Wired) -> bool:
    """Whether the run's lease and the card's claim are free: a new hold of both is taken."""
    try:
        with w.app.ports.runs.records.hold(run_id(w), (card_claim(w.ids[SUBTASK]),)):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def lease_token(w: Wired) -> str:
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (run_id(w),)).fetchone()["token"]


def claimed(w: Wired) -> None:
    """`OTHER_RUN` holds a live lease that claims the card, handed off so it stays held."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, (card_claim(w.ids[SUBTASK]),)) as token:
        records.hand_off(token)


def nothing(w: Wired) -> None:
    return None


def worktree_in_the_way(w: Wired) -> None:
    """A file where the card's worktree goes, so `git worktree add` refuses it."""
    worktree_of(w).parent.mkdir(parents=True, exist_ok=True)
    worktree_of(w).write_text("in the way\n", encoding="utf-8")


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


def lock_refusal() -> str:
    return f"[Errno 21] Is a directory: '{board_lock()}'"


def best_effort(phase: str) -> str:
    return f"best-effort phase '{phase}' failed: BoardLockError: {lock_refusal()}"


def not_posted(w: Wired, event: str) -> str:
    card = w.ids[SUBTASK]
    return (
        f"board comment {run_id(w)}/{card}/{event} on card {card} not posted (attempt 1 of 3), will retry:"
        f" {lock_refusal()}"
    )


def payload(
    w: Wired, status: str, *, failed_phase: str | None = None, detail: str | None = None, warnings: Sequence[str] = (),
) -> dict[str, Any]:
    return {
        "run_id": run_id(w),
        "card_id": w.ids[SUBTASK],
        "story_id": w.ids[STORY],
        "branch": branch_of(w),
        "base_branch": "main",
        "worktree": str(worktree_of(w)),
        "status": status,
        "failed_phase": failed_phase,
        "detail": detail,
        "skipped": [],
        "warnings": list(warnings),
    }


def done_comment(w: Wired) -> str:
    """The done comment of a passing walk with the suite `true`, read off the walk's real documents and commits."""
    branch = branch_of(w)
    slug = branch.removeprefix(f"{PREFIX}/task-")
    plan_hash = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return "\n".join([
        f"unlit · done · run {run_id(w)}",
        f"branch: {branch}",
        "commits: 2",
        f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{slug}.md",
        f"plan: docs/superpowers/plans/{slug}.md",
        "verified: `true`",
        "review findings fixed: 0",
        f"unlit-key: {run_id(w)}/{w.ids[SUBTASK]}/done",
    ])


def escalation_comment(w: Wired, phase: str, detail: str, reason: str | None) -> str:
    return compose_escalated(
        run_id=run_id(w), card_id=w.ids[SUBTASK], token=TOKEN, failed_phase=phase, detail=detail, reason=reason,
    ).body


def relaunch(w: Wired, flow: str | None = None) -> str:
    command = f"unlit run --card {w.ids[SUBTASK]} --branch-prefix {PREFIX} --base-branch main"
    return command if flow is None else f"{command} --workflow {flow}"


def cancel_comment(w: Wired, before_phase: str, flow: str | None = None) -> str:
    return compose_canceled(
        run_id=run_id(w), card_id=w.ids[SUBTASK], before_phase=before_phase, branch=branch_of(w),
        relaunch=relaunch(w, flow),
    ).body


Expected = tuple[dict[str, Any], tuple[str, ...], list[str]]


def ends_done(w: Wired, answer: dict[str, Any]) -> Expected:
    return payload(w, "done"), ("done", "done", "done"), [done_comment(w)]


def ends_escalated(w: Wired, answer: dict[str, Any]) -> Expected:
    return (
        payload(w, "escalated", failed_phase="review", detail=REVIEW_DETAIL),
        ("escalated", "escalated", "escalated"),
        [escalation_comment(w, "review", REVIEW_DETAIL, "b1")],
    )


def ends_canceled(w: Wired, answer: dict[str, Any]) -> Expected:
    before = parked_before(answer)
    return (
        payload(w, "canceled", detail=f"stopped before {before}"),
        ("canceled", "stopped", "stopped"),
        [cancel_comment(w, before)],
    )


def ends_paused(w: Wired, answer: dict[str, Any]) -> Expected:
    return payload(w, "stopped", detail=f"stopped before {parked_before(answer)}"), ("stopped", "stopped", "stopped"), []


def ends_canceled_at_an_escalation(w: Wired, answer: dict[str, Any]) -> Expected:
    detail = answer["detail"]
    assert detail.startswith("GitError: ") and f"'{worktree_of(w)}' already exists" in detail, detail
    return (
        payload(w, "canceled", failed_phase="worktree", detail=detail),
        ("canceled", "escalated", "escalated"),
        [escalation_comment(w, "worktree", detail, None)],
    )


def ends_done_unposted(w: Wired, answer: dict[str, Any]) -> Expected:
    warnings = [best_effort("mark_in_progress"), best_effort("mark_done"), not_posted(w, "done")]
    return payload(w, "done", warnings=warnings), ("done", "done", "done"), []


@pytest.mark.parametrize("plays, setup, control, expect", [
    pytest.param(None, nothing, None, ends_done, id="done"),
    pytest.param(REVIEW_BLOCKED, nothing, None, ends_escalated, id="escalated"),
    pytest.param(None, nothing, "cancel", ends_canceled, id="canceled"),
    pytest.param(None, nothing, "pause", ends_paused, id="paused"),
    pytest.param(None, worktree_in_the_way, "cancel", ends_canceled_at_an_escalation, id="cancel-meets-escalation"),
    pytest.param(None, board_lock_refused, None, ends_done_unposted, id="board-refuses-comment"),
])
def test_a_card_run_ends(plays, setup, control, expect):
    w = a_board(plays)
    setup(w)

    answer = run_card(w) if control is None else controlled(w, control)

    expected_payload, expected_rows, expected_posts = expect(w, answer)
    assert (list(answer.items()), rows(w), w.posts()[SUBTASK]) == (
        list(expected_payload.items()), expected_rows, expected_posts,
    )


def test_a_done_run_is_held_recorded_driven_and_released_in_order():
    w = a_board()

    run_card(w)

    seen = kinds(w)
    walked = seen[len(STARTED_EVENTS):-len(OUTCOME_EVENTS)]
    assert (
        {run for run, _kind in events(w)}, seen[:len(STARTED_EVENTS)], "phase_upsert" in walked,
        set(walked) <= {"phase_upsert", "attempt_upsert", "subtask_upsert"}, seen[-len(OUTCOME_EVENTS):],
        released(w), w.posts()[SUBTASK],
    ) == ({run_id(w)}, STARTED_EVENTS, True, True, OUTCOME_EVENTS, True, [done_comment(w)])


def test_the_drive_gets_the_card_the_started_row_and_the_stop_the_controls_reached():
    w = a_board()

    answer = controlled(w, "pause", commands=[], allow_no_verification=True)

    run = w.run(run_id(w))
    assert run is not None
    story = run.stories[0]
    subtask = story.subtasks[0]
    walked = [phase.name for phase in subtask.phases]
    assert (
        answer["status"], walked == ([] if parked_before(answer) == "worktree" else ["worktree"]),
        story.card_id, subtask.card_id, subtask.branch, subtask.worktree_path, w.agent.launches,
    ) == ("stopped", True, w.ids[STORY], w.ids[SUBTASK], branch_of(w), worktree_of(w), [])


def timeouts(w: Wired) -> dict[str, float]:
    """Each agent phase the walk launched, with the timeout its launch was given."""
    return {launch.phase: call[3] for launch, call in zip(w.agent.launches, w.fakes.launcher.calls, strict=True)}


def every_phase(seconds: float, **per_phase: float) -> dict[str, float]:
    return {phase: per_phase.get(phase, seconds) for phase in TASK_PHASES}


CHECKED = ["uv", "run", "pytest", "-q"]
DONE = ("done", None)
CHECKED_BLANK = ("escalated", "check")
"""The checker's command answers an empty stdout, which the real `check` step refuses: it ran, under the run's checker."""


@pytest.mark.parametrize("overrides, config, launched, ran, ended", [
    pytest.param({"launcher": "direct", "isolation_warning": FALLBACK_WARNING},
                 RunConfig(verify=["true"], launcher="direct", isolation_warning=FALLBACK_WARNING),
                 every_phase(1800.0), [["true"]], DONE, id="launcher-and-warning"),
    pytest.param({}, RunConfig(verify=["true"]), every_phase(1800.0), [["true"]], DONE, id="no-timeout"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 RunConfig(verify=["true"], harness_timeout=600.0, harness_timeouts={"review": 900.0}),
                 every_phase(600.0, review=900.0), [["true"]], DONE, id="default-and-per-phase"),
    pytest.param({"harness_timeouts": {"implement": 1200.0}},
                 RunConfig(verify=["true"], harness_timeouts={"implement": 1200.0}),
                 every_phase(1800.0, implement=1200.0), [["true"]], DONE, id="per-phase-alone"),
    pytest.param({"max_limit_wait_hours": 6.0}, RunConfig(verify=["true"], max_limit_wait_hours=6.0),
                 every_phase(1800.0), [["true"]], DONE, id="max-limit-wait"),
    pytest.param({"checks": CHECK}, RunConfig(verify=["true"], check=CHECK), every_phase(1800.0),
                 [CHECKED], CHECKED_BLANK, id="checker"),
    pytest.param({"task_edits": EDITS}, RunConfig(verify=["true"], task_edits=EDITS),
                 {phase: 1800.0 for phase in TASK_PHASES if phase != "validate_plan"}, [["true"]], DONE,
                 id="task-edits"),
])
def test_the_driver_is_built_once_from_the_recorded_started_run(overrides, config, launched, ran, ended):
    w = a_board(passing=[CHECKED])

    answer = run_card(w, **overrides)

    run = w.run(run_id(w))
    assert run is not None
    assert (
        (answer["status"], answer["failed_phase"]), run.config, run.started_at, timeouts(w),
        [call[0] for call in w.fakes.commands.calls],
    ) == (ended, config, NOW, launched, ran)


def a_live_lease_on_the_run(w: Wired) -> Callable[[], object]:
    with w.app.ports.runs.records.hold(OTHER_RUN, ()):
        pass
    a_lease_row(w, LeaseHolder(run_id=run_id(w), pid=PID, host="box", heartbeat_at=BEAT))
    return lambda: run_card(w)


def a_claim_taken_after_the_preflight(w: Wired) -> Callable[[], object]:
    pre = preflight(w)
    service = w.card_runs()
    claimed(w)
    w.fakes.clock.advance(12.9)

    def enter() -> None:
        with service.recorded(pre):
            pass

    return enter


@pytest.mark.parametrize("arrange, error, cause, message, holder", [
    pytest.param(
        a_live_lease_on_the_run, RunIsLiveError, LeaseHeldError,
        lambda w: f"run {run_id(w)} is still running in pid {PID} on box (heartbeat 12s ago); wait for it to exit, or"
                  f" `unlit status {run_id(w)}`",
        lambda w: LeaseHolder(run_id=run_id(w), pid=PID, host="box", heartbeat_at=BEAT),
        id="lease-held",
    ),
    pytest.param(
        a_claim_taken_after_the_preflight, ClaimedError, ClaimHeldError,
        lambda w: f"card {w.ids[SUBTASK]} is being driven by run {OTHER_RUN} (pid {os.getpid()} on {HERE}, heartbeat"
                  f" 12s ago); wait for it, or `unlit pause {OTHER_RUN}`",
        lambda w: ClaimHolder(
            key=card_claim(w.ids[SUBTASK]), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW,
        ),
        id="claim-taken-after-preflight",
    ),
])
def test_a_refused_hold_is_translated_with_nothing_written(arrange, error, cause, message, holder):
    w = a_board(alive={PID: True})
    act = arrange(w)
    before, posts = events(w), w.posts()

    with pytest.raises(error) as raised:
        act()

    assert (
        str(raised.value), type(raised.value.__cause__), raised.value.__cause__.holder,
        events(w)[len(before):], w.posts() == posts, w.run(run_id(w)), w.agent.launches,
    ) == (message(w), cause, holder(w), [(run_id(w), "claim_conflict")], True, None, [])


@pytest.mark.parametrize("commands, overrides, raised, message", [
    pytest.param((), {"task_edits": UNRESOLVED}, SubtaskWalkError, FLOW_REFUSED, id="runtime-error"),
    pytest.param(((["true"], KeyboardInterrupt()),), {}, KeyboardInterrupt, "", id="keyboard-interrupt"),
])
def test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome(commands, overrides, raised, message):
    w = a_board(commands=commands)

    with pytest.raises(raised) as caught:
        run_card(w, **overrides)

    assert (str(caught.value), rows(w)[:2], released(w), w.posts()[SUBTASK]) == (
        message, ("started", "started"), True, [],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(LeaseHeldError(LeaseHolder(run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=BEAT)),
                 id="a-held-lease-from-the-drive"),
    pytest.param(ClaimHeldError(ClaimHolder(key="card:x", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=BEAT)),
                 id="a-held-claim-from-the-drive"),
])
def test_an_error_inside_the_hold_is_never_translated(raised):
    w = a_board()
    pre = preflight(w)

    with pytest.raises(type(raised)) as caught:
        with w.card_runs().recorded(pre):
            raise raised

    assert (caught.value, type(caught.value), caught.value.__cause__, released(w), rows(w)) == (
        raised, type(raised), None, True, ("started", "started", "started"),
    )


def test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list():
    w = a_board(passing=[["pytest"], ["ruff", "check"]])

    answer = run_card(w, commands=["pytest", "ruff check"])

    run = w.run(run_id(w))
    assert run is not None
    explore = w.agent.launches[0].brief.read_text(encoding="utf-8")
    assert (
        answer["status"], [call[0] for call in w.fakes.commands.calls], run.config.verify,
        '## verification\n[\n  "pytest",\n  "ruff check"\n]' in explore,
    ) == ("done", [["pytest"], ["ruff", "check"]], ["pytest", "ruff check"], True)


def test_the_warnings_are_a_new_list_the_drive_s_first():
    w = a_board()
    board_lock_refused(w)

    answer = run_card(w)

    assert (answer["warnings"], type(answer["warnings"])) == (
        [best_effort("mark_in_progress"), best_effort("mark_done"), not_posted(w, "done")], list,
    )


def test_a_preflight_refusal_holds_nothing():
    w = a_board()

    with pytest.raises(ParentlessCardError):
        run_card(w, MILESTONE)

    assert (events(w), w.agent.launches, w.posts()) == ([], [], {MILESTONE: [], STORY: [], SUBTASK: []})


def test_recorded_holds_then_records_started_and_yields_the_token():
    w = a_board()
    pre = preflight(w)

    with w.card_runs().recorded(pre) as token:
        inside = kinds(w)
        leased = lease_token(w)
        run = w.run(run_id(w))

    assert run is not None
    story = run.stories[0]
    subtask = story.subtasks[0]
    assert (
        token, leased, inside, kinds(w)[len(inside):], released(w), w.agent.launches,
        (run.status, run.started_at, run.config, run.branch_prefix, run.base_branch, run.repo_dir),
        (story.card_id, story.status, story.tip_branch),
        (subtask.card_id, subtask.branch, subtask.base_branch, subtask.status, subtask.worktree_path),
    ) == (
        TOKEN, TOKEN, STARTED_EVENTS, [], True, [],
        ("started", NOW, RunConfig(verify=["true"]), PREFIX, "main", REPO),
        (w.ids[STORY], "started", branch_of(w)),
        (w.ids[SUBTASK], branch_of(w), "main", "started", worktree_of(w)),
    )


def outcome(w: Wired) -> tuple[list[str], tuple[str, str, str], list[str]]:
    return kinds(w), rows(w), w.posts()[SUBTASK]


def test_engine_inside_recorded_answers_what_run_answers():
    through_run = a_board()
    answer = run_card(through_run, commands=[], allow_no_verification=True)
    seen = outcome(through_run)
    fresh_sandbox()
    split = a_board()
    service = split.card_runs()
    pre = preflight(split, commands=[], allow_no_verification=True)

    with service.recorded(pre) as token:
        payload_ = service.engine(pre, token, commands=[], allow_no_verification=True)

    assert (answer["status"], payload_, outcome(split)) == ("done", answer, seen)


@pytest.mark.parametrize("task_edits, flow", [
    pytest.param(FAST, "fast", id="a-named-flow"),
    pytest.param(EDITS, None, id="the-flow-task"),
    pytest.param(None, None, id="no-flow"),
])
def test_a_canceled_card_run_relaunches_its_own_flow(task_edits, flow):
    w = a_board()

    answer = controlled(w, "cancel", task_edits=task_edits)

    assert w.posts()[SUBTASK] == [cancel_comment(w, parked_before(answer), flow)]
```

Notes for the implementer:
- In `test_a_card_run_ends`, `expect(w, answer)` runs after the walk: the done comment reads the branch's real commit,
  and the worktree row reads the real `git` message from the answer after checking its shape.
- `checker` row: the check step runs `uv run pytest -q` (answered with an empty stdout by `passing`) and refuses the
  empty output ("printed no findings document"), so the walk ends `escalated` at `check` and the suite never runs. The
  test file cannot build a `CommandResult` with a findings document (`unlit.modules.workflow` is not importable here),
  and the escalation at `check` is what proves the run's checker reached the walk.
- A refused hold writes one `claim_conflict` event of the refused run id into the store; the refusal test asserts
  exactly that one new event.
- The `keyboard-interrupt` row prints "Task exception was never retrieved ... KeyboardInterrupt" from asyncio on
  stderr; the test passes, and the message is the interrupted walk's task, not a failure.
- `a_live_lease_on_the_run` opens and releases one hold of `OTHER_RUN` first: `a_lease_row` writes straight into the
  `run_leases` table, which exists only once the store has been opened by a hold (`sqlite3.OperationalError: no such
  table: projects` otherwise). `a_board(alive={PID: True})` is needed: the store asks `FakeProcesses` about pid 4242
  even for a row of another host (`KeyError: 4242` otherwise).
- `released(w)` takes a new hold of the run and the claim; call it only after every other read of the store in an
  assert tuple has been evaluated, or put it last as above (it writes `lease_acquired` events of its own). In
  `test_a_done_run_is_held_recorded_driven_and_released_in_order`, `seen = kinds(w)` is read before the assert so
  `released(w)`'s events do not reach `seen`; `events(w)` in the first element of the tuple is evaluated before
  `released(w)` (tuple elements evaluate left to right), so its set is `{run_id(w)}`.
- The `done` rows need the suite (`commands=["true"]` by default in `given`) and the worktree registered with the
  command runner (`a_board`): the real walk escalates at `explore` without a suite, and at `verify` ("needs an
  existing absolute worktree directory") without the directory.
- `ClaimHolder(key="card:x", ...)` in `test_an_error_inside_the_hold_is_never_translated` is a value the test raises
  itself inside the block, not a fake; the row ids keep their names (`...-from-the-drive`) since the contract is the
  hold's: an exception raised under it propagates unchanged.
- If a real text differs from this plan (a detail, a comment line, a warning), the real one wins: read it in the
  failure, check it says what the row's id names, and use it. Say so in the commit body.

- [ ] **Step 4: Run the file**

Run: `timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_card_run_service.py`
Expected: `29 passed` in about 35 s (a probe of this exact file: 33.8 s, 34.0 s, 45.9 s on three runs). Each test
takes about 0.4 to 1.4 s (one real walk); the two-walk test about 2.5 s.

- [ ] **Step 5: See each test fail for the right reason**

Flip one expectation at a time, run the one test with `-q`, read the failure, put it back:

| Test | Flip | Failure shows |
|---|---|---|
| `test_a_card_run_ends[done]` | in `ends_done`, expect `"escalated"` | the payload's `'done'` |
| `test_a_card_run_ends[done]` | in `given`, drop `"commands": ["true"]` | the real walk escalated at `explore` (no full-suite command) |
| `test_a_card_run_ends[escalated]` | in `ends_escalated`, expect `failed_phase="implement"` | the real `'review'` |
| `test_a_card_run_ends[canceled]` | in `parked_before`, set `FIRST_STOPS = ("review",)` | the assert names the real `stopped before explore` |
| `test_a_card_run_ends[paused]` | in `ends_paused`, expect `[cancel_comment(w)]` | no comment was posted (`[]`) |
| `test_a_card_run_ends[cancel-meets-escalation]` | change its `setup` to `nothing` | the walk parks (`canceled`, `stopped`), so the escalation detail assert fails |
| `test_a_card_run_ends[board-refuses-comment]` | change its `setup` to `nothing` | the warnings are `[]` and the done comment is posted |
| `test_a_done_run_is_held_recorded_driven_and_released_in_order` | expect `STARTED_EVENTS[:3]` | the real four started events |
| `test_the_drive_gets_the_card_the_started_row_and_the_stop_the_controls_reached` | `controlled(w, "pause", ...)` → `run_card(w, commands=[], allow_no_verification=True)` | the walk runs to `done` (the stop is what parked it) |
| `test_the_driver_is_built_once_from_the_recorded_started_run[default-and-per-phase]` | expect `every_phase(600.0)` | `review` launched with `900.0` |
| `test_the_driver_is_built_once_from_the_recorded_started_run[checker]` | expect `DONE` | the walk escalated at `check` |
| `test_the_driver_is_built_once_from_the_recorded_started_run[task-edits]` | expect `every_phase(1800.0)` | `validate_plan` was not launched |
| `test_a_refused_hold_is_translated_with_nothing_written[claim-taken-after-preflight]` | expect `[]` new events | the real `claim_conflict` event |
| `test_a_refused_hold_is_translated_with_nothing_written[lease-held]` | in `a_live_lease_on_the_run`, drop the `a_lease_row` line | `DID NOT RAISE ...RunIsLiveError` |
| `test_a_refused_hold_is_translated_with_nothing_written[claim-taken-after-preflight]` | in `a_claim_taken_after_the_preflight`, drop `claimed(w)` | `DID NOT RAISE ...ClaimedError` |
| `test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome[runtime-error]` | pass `{"task_edits": EDITS}` | `DID NOT RAISE ...SubtaskWalkError` |
| `test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome[keyboard-interrupt]` | pass `commands=()` | `DID NOT RAISE <class 'KeyboardInterrupt'>` |
| `test_an_error_inside_the_hold_is_never_translated[a-held-lease-from-the-drive]` | expect `RunIsLiveError` in `pytest.raises` | the untranslated `LeaseHeldError` propagates |
| `test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list` | expect `[["pytest", "ruff check"]]` | the real argv `['ruff', 'check']` |
| `test_the_warnings_are_a_new_list_the_drive_s_first` | expect the comment warning first | the real order: the drive's two, then the posting's |
| `test_a_preflight_refusal_holds_nothing` | run `SUBTASK` instead of `MILESTONE` | `DID NOT RAISE ...ParentlessCardError` |
| `test_recorded_holds_then_records_started_and_yields_the_token` | expect `TOKEN` → `"lease-token"` | the real token `00000006...00000006` |
| `test_engine_inside_recorded_answers_what_run_answers` | drop `allow_no_verification=True` from the split `engine(...)` call | the split walk escalates at `explore`; the payloads differ |
| `test_a_canceled_card_run_relaunches_its_own_flow[a-named-flow]` | expect `flow=None` | the relaunch lacks `--workflow fast` |

Put every expectation back; rerun Step 4: `29 passed`.

- [ ] **Step 6: Check nothing loses its last user**

Run: `for n in FakeSubtaskDriver ScriptedDrive FakeOutboxRecords FakeRunRecords FakeRunsBoard fitting_branches card_run_service seed_story seed_milestone; do echo "== $n"; grep -rlw $n tests | grep -v "tests/scenario/\|tests/fakes/"; done`
Expected: `test_card_run_service.py` is in none of the lists; every name still has a user (`story_rig.py`,
`test_lane_service.py`, `test_supervise_service.py`, ...; `fitting_branches` and `card_run_service` in `story_rig.py`).
Nothing is deleted; `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py` is unchanged.

- [ ] **Step 7: Update the two engine-test-map rows**

In `docs/project/engine-test-map/test_cli.md`, `## Added` table:

Replace the line (now line 1195)

```
| `KR::test_a_card_run_ends` | row `late-cancel-after-done`: the run `canceled`, the rows and the comment `done` |
```

with

```
| `KS::test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status` | row `cancel-done`: a cancel that reaches a done walk closes the run `canceled`, the walk's rows stay `done` (the card run's late-cancel row moved here: no edge sits between the walk's end and the final control sweep) |
```

Replace the line (now line 1201)

```
| `KR::test_a_flush_failure_other_than_a_board_refusal_propagates_after_the_outcome_rows_and_the_release` | a flush failure that is not a board refusal propagates after the outcome rows, the hold released |
```

with

```
| `tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_lost_lease_while_marking_propagates_and_counts_no_failure` | a flush failure that is not a board refusal propagates (the card run's flush-failure test moved here: no edge sits between the outcome rows and the outbox's mark) |
```

Run: `grep -rn "late-cancel-after-done\|test_a_flush_failure_other_than" docs/project/engine-test-map/`
Expected: no output.

- [ ] **Step 8: Check the ids and the architecture tests**

Run:

```bash
uv run pytest --collect-only -q tests/modules/runs/application/services/test_card_run_service.py | grep :: > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
timeout 300 uv run pytest -q tests/architecture
```

Expected: the diff shows exactly two lines, each `<`:
`...::test_a_card_run_ends[late-cancel-after-done]` and
`...::test_a_flush_failure_other_than_a_board_refusal_propagates_after_the_outcome_rows_and_the_release`;
the architecture tests pass (the map rows name real tests, no wall clock, the fakes guard).

- [ ] **Step 9: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Run the file twice more (`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_card_run_service.py`)
to see the stop rows land before `explore` every time (Review Focus 1).

- [ ] **Step 10: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runs): card_run_service runs the real code" -m "$(cat <<'MSG'
services/test_card_run_service.py runs over wired(...): every test walks the real task
workflow with the scripted agent, real git and the real run store. A done walk is the
default with the suite `true`; an escalation is a review that answers a blocker, or a file
where the worktree goes; a pause or cancel is asked through the real controller once the
run is held; a board refusal is the board's lock file replaced by a folder; a drive that
raises is a flow that does not resolve, or a KeyboardInterrupt from the command runner; a
held lease is a run_leases row; a late claim is a live hold taken after the preflight. No
fake or helper loses its last user; LEGACY_RUNS is unchanged; two engine-test-map rows
name where the dropped cases went.

The code wins over the old test: a stop asked before the drive parks the walk before its
first step or first agent phase (worktree or explore, by set-up time; not review); the
edges' launcher table knows `direct`, not `bwrap`; the board refusal also makes the walk's
mark_in_progress and mark_done warn, before the comment's warning; the late claim's holder
is this process on this host; a refused hold records one claim_conflict event; the
checker row ends escalated at check, since the scripted check prints no findings document.

Not observable over real code: that the driver is built exactly once and that the drive
gets a tuple and the very StopSignal (the tests assert the walk's launches, timeouts,
commands run and the stop's park instead), and the outbox's call order (the comment is on
the board once).

Time: 29 tests in about 35 s, about 1.2 s each (over 150 ms): each walks the real task
workflow once (seven scripted agent launches, real git worktree add and commits, the run
store's writes); the two-walk test takes about 2 s.

Dropped: test_a_card_run_ends[late-cancel-after-done]: moved to tests/modules/runs/application/logic/test_card_run_status.py::test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status[cancel-done]
Dropped: test_a_flush_failure_other_than_a_board_refusal_propagates_after_the_outcome_rows_and_the_release: moved to tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_lost_lease_while_marking_propagates_and_counts_no_failure
MSG
)"
```

Replace "about 30 s" and the per-test times with the numbers Step 4 printed, and name any test over 1 s.

---

## Self-review against the card

- Deliverable (file over `wired(...)`, ids kept or named): Task 1 Steps 3, 8, 10; 29 kept, 2 under `Dropped:`.
- Recipe steps 1 to 9: Steps 1, 2, 3 (wiring and assertions moved together), 5 (flips), 6 (deletions checked),
  7 (map rows), 8 (ids and architecture), 9 and 10 (gates and commit).
- A fake or helper with no user left: checked in Step 6; none.
- Engine-test-map rows naming a removed id or function: Step 7 (two rows).
- Time reported: Review Focus 5 and the commit body.
- No new fake of own code, no `#` comment, no wall clock, no `unlit.modules.workflow` import, no edit of `wired.py`,
  `edges.py`, `scripted_agent.py`, `unlit/`.
