STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 8.6 workflow: the verifications outside a walk hold a gate slot — design spec

Card `3a650c59`, milestone M08 (re-cut). Parent design spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec`, called
**DS** below (read with `git show docs/m08-recut-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, called **PL**: Global Constraints
(lines 20-42) and Task 8.6 (lines 947-963). Card 8.5 (`docs/superpowers/specs/8-5-workflow-a-heavy-a7b7d436.md`) is
the sibling that put the walk's suite steps under a gate slot; this card does the same for the two suites run outside
a walk.

## 1. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite, with the
run's temp folder on disk, does not fit in it. Steps of two earlier milestones were stopped for this. Run only:

- `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py`
- `uv run pytest -q tests/modules/workflow/application/test_wired.py` (it calls `no_wait_controller`, whose
  construction of `SuiteVerdictService` this card changes)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. The reviewer does not run the suite either. The plan must
open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 2. Goal

The suite that verifies a merged base and the suite that verifies the integrated branch both run through
`SuiteVerdictService.judge` (reached as `WorkflowController.verify_suite`). After this card that suite runs only while
the process holds one governor slot of class `gate`, and gives it back when the suite ends, green, red or by an error.
When the slots are full it waits, polling every 5 s, until a slot is free or the limit rises. It never watches a stop:
a pause or cancel does not end this wait, as it does not end the suite today.

Naming: DS 3 and PL Task 8.6 call the method `verdict`; in the code it is `judge`
(`unlit/modules/workflow/application/services/suite_verdict_service.py:14`). This card keeps the name `judge`; "verdict"
in the parent documents means `judge`.

## 3. Inherited constraints

- DS 3 "Where a step runs" (lines 67-71): a suite is `VerifyService.run_suite`, reached through the walk's steps and
  through `SuiteVerdictService` for a merged base and for the integrated branch.
- DS 8.1 (lines 190-199, the row at line 195): the class `gate` is held by one suite, the verification of a merged base
  and of the integrated branch included. Every run of every project counts against the same limit.
- DS 9.1 (lines 387-410): a slot is a held `flock` on `<data dir>/governor/slots/<class>/<n>.lock`, `n` from 1; the
  kernel frees it when the process dies. All of this is the slots port (`ResourcesStepSlots`), already built.
- DS 9.2, last paragraph (lines 421-422): "The two verifications outside a walk (a merged base, the integrated branch)
  wait the same way but do not watch the stop, as they already run their suite to its end whatever is asked." The
  wait is `SlotWaitService.holding` (card 8.2), polling `SLOT_POLL = 5.0` s through the sleeper.
- PL Task 8.6 (lines 947-963): the interface of section 4, the test rows of section 5, the failure "no slot file
  exists", the commit message `feat(workflow): the base and the integrated branch are verified under a gate slot`.
- PL Global Constraints (lines 20-42): tests fake only the edges (the `claude` CLI and other processes, git, the clock,
  sleeping, ids); `/proc` and `/sys` are files under `Settings.host_root` written by the test into its sandbox; no new
  `Fake*` class; no edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under
  `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1; temporary files only through `tempfile`,
  `tmp_path` or the sandbox of `tests/fakes/edges.py`; a test renamed or removed updates every row of
  `docs/project/engine-test-map/` naming it; no test asserts on the wall clock; at most about 300 changed lines of code
  and tests; `uv run xarch where <path>` before creating or moving a file (no file is created or moved here).
- Project rules (`CLAUDE.md`): no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each
  touched docstring is updated to the new contract.

## 4. Behavior

### 4.1 `SuiteVerdictService` — `unlit/modules/workflow/application/services/suite_verdict_service.py`

- The constructor becomes `SuiteVerdictService(verify: VerifyService, slots: SlotWaitService)`; `slots` is required
  (a caller that does not pass it fails at construction).
- `judge(worktree, commands, allow_no_verification)` keeps its results and its order of checks:
  1. The empty-suite checks run first, as today, and take **no** slot: `SuiteMissing` for an empty suite not allowed,
     `SuiteVerified` for an empty suite allowed. No claim is made, so no folder `governor/slots/gate` is made by them.
  2. Otherwise only the call `self._verify.run_suite(list(commands), worktree)` runs inside

     ```
     self._slots.holding(
         "gate",
         Seat(phase=None, card_id=None, story_id=None),
         ceiling=None,
         stop=None,
         waiting=lambda detail: None,
     )
     ```

     `Seat` is keyword-only (`unlit/modules/workflow/domain/slots.py:5-14`), so PL's `Seat(None, None, None)` is
     written with keywords. The verdict (`verification_passed_gate`) is computed after the slot is given back.
- Observable outcomes:
  - **Free slot:** the commands run once each, in order, in `worktree`; nothing is slept; the slot file
    `<data dir>/governor/slots/gate/1.lock` exists afterwards and no gate slot is held after `judge` returns.
  - **Red suite:** `SuiteFailed` with the suite's detail, as today; the slot is given back.
  - **A command that cannot start** (`VerifyError`) or a malformed worktree or commands (`ValueError`): the error
    propagates out of `holding` after the slot is given back; the controller answers `SuiteUnrunnable` /
    `StepRefused` as today.
  - **Slots full:** the claim is withheld; `judge` sleeps `SLOT_POLL` (5.0 s) through the sleeper between claims, runs
    no command while it waits, and runs the suite once a claim is granted. Nothing is recorded on any run for the
    wait (the `waiting` callback discards the detail). A stop is never asked.
  - **Undecidable claim** (`SlotsRefused`, e.g. a machine file with a bad key): it propagates out of `judge` and out
    of `WorkflowController.verify_suite` (which catches only `ValueError` and `VerifyError`); no command runs.
  - **Governor off** (the default `wired_app`): the slots port grants a hold of `0` at once; the behavior is exactly
    today's, and the existing rows of `test_verify_suite` stay unchanged and green.
- The class and `judge` docstrings state this contract: the suite runs only while one `gate` slot is held, waited for
  every `SLOT_POLL` seconds without watching a stop and given back on any exit; empty suites take none; `SlotsRefused`
  propagates with nothing run.
- `WorkflowController.verify_suite`'s docstring (`unlit/modules/workflow/application/controller.py:305-312`) already
  says "as `SuiteVerdictService.judge` does" and "Any other exception propagates"; it stays valid and is not changed
  unless the implementer finds it now false.

### 4.2 Wiring — `unlit/bootstrap/app.py`

`suite=SuiteVerdictService(verify)` (line 720) becomes `suite=SuiteVerdictService(verify, slot_wait)`, using the
`slot_wait = SlotWaitService(ports.slots, ports.journal, sleeper)` already built in the same function (line 669). The
walk's step runners and the verifications outside a walk therefore share one `SlotWaitService`.

### 4.3 Test wiring — `tests/modules/workflow/application/wired.py`

`no_wait_controller` (line 296) builds `SuiteVerdictService(parts.verify)`; it becomes
`SuiteVerdictService(parts.verify, SlotWaitService(w.app.ports.workflow.slots, w.app.ports.workflow.journal,
w.fakes.sleeper))`, matching the bootstrap. Its docstring stays true. No other helper changes.

## 5. Tests

All new tests go in `tests/modules/workflow/application/test_verify_suite.py`, tier **integration** (as `uv run xarch
where` places that file): they drive the real `WorkflowController` built by `bootstrap/` through `wired(...)`, with the
real resource governor, real `flock` slot files under `DATA / "unlit"` in the sandbox and real SQLite, and fake only
the edges (commands, sleeper, clock). The behavior under test is the wiring of the controller to the governor, which
only this tier exercises; the `holding` contract itself is already covered at service level by
`tests/modules/workflow/application/services/test_slot_wait.py`.

Helpers reused, none new beyond small local ones: `wired(commands=..., folders=[WT], governed=<machine file>)`;
`fixed(agents, gates)`, `adaptive()` and `BROKEN` from `tests/modules/workflow/application/services/governed_host.py`;
a second app over the same fakes `other = wired_app(w.fakes, governed=True)` holding a gate slot through
`other.ports.workflow.slots.claim("gate", None).hold` and giving it back with `.release(hold)` (as
`test_walk_task.py:219-238` does). "0 gates running" is read by a claim through `w.app.ports.workflow.slots` that is
granted and given back at once (as `gates_free` in `services/test_step_runner.py:180-187`). The slot folder is
`GATE_SLOTS = DATA / "unlit" / "governor" / "slots" / "gate"`. The default sleeper of `wired` is bound to the fake clock,
so each 5 s sleep moves the clock and the adaptive law raises the limit after nine polls, as in
`test_slot_wait.py::test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises`.

| Row / test | Given | Then | Why it exists |
|---|---|---|---|
| `the suite takes a gate slot and gives it back` | `governed=fixed(2, 1)`, a green suite `("ruff check", "pytest")` | `SuiteVerified()`; both commands ran in `WT`; `(GATE_SLOTS / "1.lock").exists()`; a gate claim through `w`'s app is granted (0 running); `w.fakes.sleeper.sleeps == []` | PL row 1. **Fails before the change** with the slot file missing (PL "Fails with") |
| `a red suite gives the slot back` | `governed=fixed(2, 1)`, `ruff` green, `pytest` red | `SuiteFailed("verification failed: pytest — exit 1 — 1 failed")`; `1.lock` exists; 0 gates running | PL row 2 |
| `a suite that finds the slots full waits for the limit to rise` | `governed=adaptive()`; another app holds the only gate slot granted at the start; a green one-command suite | `SuiteVerified()`; `w.fakes.sleeper.sleeps == [5.0] * 9`; the command ran exactly once, and none ran during the sleeps (a sleeper subclass of `FakeSleeper` bound to the clock noting `len(commands.calls)` at each sleep, like `CountingSleeper` in `services/test_step_runner.py:152-163`, may be defined locally; it is a subclass of an edge fake, not a new `Fake*` class); the other app's hold is released at the end | PL row 3; DS 9.2 last paragraph |
| `a command that cannot start gives the slot back` | `governed=fixed(2, 1)`, `nope` unresolvable (`FileNotFoundError`) | `SuiteUnrunnable("could not run nope: ...")` as in the existing row; 0 gates running afterwards | Review Focus 1: the error path leaves no slot held |
| `an empty suite takes no slot` | `governed=fixed(2, 1)`, `VerifySuite(WT, (), True)` and `(WT, (), False)` | `SuiteVerified()` / `SuiteMissing(CALLER_EMPTY)`; `GATE_SLOTS.exists()` is `False`; no command ran | Review Focus 2: nothing runs, nothing is claimed |
| `a broken machine file refuses the suite` | `governed=BROKEN`, a green suite | `w.workflow.verify_suite(...)` raises `SlotsRefused`; no command ran | Review Focus 3: never run ungoverned (PL Review Focus 2) |

The three PL rows may be one parametrized test or separate tests; the waiting row is its own test (it needs the second
app and the sleeper). The existing parametrized `test_verify_suite` and its eight rows stay unchanged (ungoverned), so
`docs/project/engine-test-map/test_bases.md:123` stays true; no test is renamed or removed, so no map row changes.

`tests/modules/workflow/application/test_wired.py` is run unchanged to prove `no_wait_controller` still builds.

## 6. Error paths, summarized

| Condition | Result | Slot afterwards |
|---|---|---|
| Green suite | `SuiteVerified` | given back |
| Red suite | `SuiteFailed(detail)` | given back |
| Command cannot start | `SuiteUnrunnable` (via `VerifyError`) | given back |
| Worktree or commands malformed | `StepRefused` (via `ValueError`) | given back (the claim precedes `run_suite`'s own checks) |
| Empty suite | `SuiteMissing` / `SuiteVerified` | none taken |
| Slots full | waits `5.0` s per poll, then as above | given back |
| Stop requested while waiting | ignored; the wait goes on | — |
| `SlotsRefused` | raised out of `verify_suite`, nothing run | none taken |

## 7. Out of scope

- The project ceiling of the worktree (`resources.gates_max` of the repository's profile) for these verifications:
  card 8.8 replaces `ceiling=None`. The niceness of gate commands (`gate_nice`): later cards (8.7 and after).
- How the runs module answers a `SlotsRefused` raised through `bootstrap/workflow_controller_steps.py:136-143`
  (`verify_suite` of the runs' steps): unchanged here; the error propagates as any other unexpected error does today.
- Recording the wait on a run (`waiting` discards the detail; these suites have no phase row of their own) and any
  `governor_limit` notice placement beyond what `holding` already does with an empty `Seat`.
- The walk's suite steps (card 8.5, done), the agent slot (card 8.3, done), `unlit status` (DS 9.4).

## 8. Review Focus (for the planner)

1. A suite whose command cannot start must not leave a gate slot held (row `a command that cannot start gives the slot
   back`).
2. An empty suite must neither run nor claim anything (row `an empty suite takes no slot`).
3. A machine file the governor cannot read must stop the verification, not run it ungoverned (row `a broken machine
   file refuses the suite`).
4. A pause or cancel during the wait must not end it: `stop=None` is passed, so no stop is ever asked. Covered by the
   contract of `holding` (`test_slot_wait.py`); here it is visible as the constructor taking no stop.
5. The verdict is computed after the slot is given back, so a slow verdict never holds a slot: covered by the
   placement in section 4.1, checked in review.

---

# 8.6 workflow: the verifications outside a walk hold a gate slot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `SuiteVerdictService.judge` runs a non-empty suite only while it holds one governor slot of class `gate`,
waiting for it every 5 s without watching a stop, and gives it back on any exit.

**Architecture:** `SuiteVerdictService` takes the existing `SlotWaitService` as a required second constructor argument
and wraps only its `run_suite` call in `holding("gate", Seat(phase=None, card_id=None, story_id=None), ceiling=None,
stop=None, waiting=lambda detail: None)`. `bootstrap/app.py` and the test helper `no_wait_controller` pass the
`SlotWaitService` they already build. New integration tests drive the real controller through `wired(governed=...)`.

**Tech Stack:** Python 3, pytest, `uv`, ruff, xarch; the real resource governor (`flock` slot files) in the test sandbox.

**Spec:** `docs/superpowers/specs/8-6-workflow-the-3a650c59.md` (copied in full above).

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
- Tests run in this card: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py`,
  `uv run pytest -q tests/modules/workflow/application/test_wired.py`, `uv run ruff check`, `uv run xarch check --strict`.
- Tests fake only the edges (the `claude` CLI and other processes, git, the clock, sleeping, ids); no new `Fake*` class.
- No edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under `tests/scenario/`; no
  workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- At most about 300 changed lines of code and tests. No file is created or moved.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each touched docstring states the new
  contract.
- Commit message: `feat(workflow): the base and the integrated branch are verified under a gate slot`.

## Review Focus

1. A command that cannot start (`VerifyError`) must not leave a gate slot held — test
   `test_a_command_that_cannot_start_gives_the_slot_back` (Task 1).
2. A malformed worktree (`ValueError` from `run_suite`, raised inside the hold) must not leave a slot held — test row
   `a missing worktree is refused and gives the slot back` (Task 1).
3. An empty suite must neither run nor claim anything — test `test_an_empty_suite_takes_no_slot` (Task 1).
4. A machine file the governor cannot read must stop the verification, not run it ungoverned — test
   `test_a_broken_machine_file_refuses_the_suite` (Task 1).
5. While the slots are full no command runs, and the suite runs exactly once after the grant — test
   `test_a_suite_that_finds_the_slots_full_waits_for_the_limit_to_rise` (Task 1). The verdict being computed after
   the slot is given back is checked by reading the implementation in review (spec 8.5).

---

### Task 1: `SuiteVerdictService.judge` holds a gate slot around the suite

**Files:**
- Modify: `unlit/modules/workflow/application/services/suite_verdict_service.py` (whole file, 32 lines)
- Modify: `unlit/bootstrap/app.py:720`
- Modify: `tests/modules/workflow/application/wired.py:296`
- Test: `tests/modules/workflow/application/test_verify_suite.py` (append; the existing `ROWS` and `test_verify_suite`
  stay unchanged)

**Interfaces:**
- Consumes (already built, do not change):
  - `SlotWaitService(slots: StepSlots, notices: Notices, sleeper: Sleeper)` in
    `unlit/modules/workflow/application/services/slot_wait.py`, with the context manager
    `holding(kind: str, seat: Seat, *, ceiling: int | None, stop: StopCheck | None, waiting: Callable[[str | None], None])`.
    It claims through the slots port, sleeps `SLOT_POLL = 5.0` s through the sleeper while withheld, never asks a
    `stop=None`, releases the hold on any exit (a hold of `0`, the governor-off answer, is never released), and lets a
    claim error (`SlotsRefused`) propagate with nothing held.
  - `Seat` in `unlit/modules/workflow/domain/slots.py`: keyword-only dataclass, `Seat(phase=None, card_id=None,
    story_id=None)` (`attempt` defaults to `None`).
  - `SlotsRefused` in `unlit/modules/workflow/domain/errors.py`.
  - Test helpers: `wired(commands=..., folders=[WT], governed=<machine file text>, sleeper=...)` and `WT`, `REPO` from
    `tests/modules/workflow/application/wired.py`; `DATA`, `wired_app` from `tests/fakes/edges.py`;
    `fixed(agents, gates)`, `adaptive()`, `BROKEN` from `tests/modules/workflow/application/services/governed_host.py`;
    `FakeSleeper` from `tests/fakes/fake_sleeper.py` (records `sleeps`, advances `clock` when it has one);
    `FakeCommandRunner` from `tests/fakes/fake_command_runner.py` (records `calls` as `(argv, cwd, env)`).
- Produces: `SuiteVerdictService(verify: VerifyService, slots: SlotWaitService)`; `judge` keeps its signature
  `judge(worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerified | SuiteMissing | SuiteFailed`.

Background for the engineer: `wired(...)` without `sleeper` uses the edges' default `FakeSleeper`, which is bound to the
fake clock, so each 5 s sleep moves the clock; with `governed=adaptive()` the adaptive law starts the gate limit at 1
and raises it after nine polls (see
`tests/modules/workflow/application/services/test_slot_wait.py::test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises`).
A `sleeper` given to `wired` is used as it is, **not** bound to the clock, so a test that passes its own sleeper sets
`sleeper.clock = w.fakes.clock` after `wired` returns (as
`tests/modules/workflow/application/services/test_step_runner.py:679-692` does). A second app over the same fakes,
`wired_app(w.fakes, governed=True)`, is "another controller on the same machine": its claims count against the same
slot files under `DATA / "unlit" / "governor" / "slots"`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/test_verify_suite.py`, replace the import block at the top (lines 3-16) with:

```python
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_sleeper import FakeSleeper
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed
from tests.modules.workflow.application.wired import REPO, WT, Wired, wired
from unlit.modules.workflow.contract import (
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    VerifySuite,
)
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import SlotsRefused
```

Then, directly after the line `MISSING = REPO / "missing"`, add:

```python
GATE_SLOTS = DATA / "unlit" / "governor" / "slots" / "gate"
```

Leave `GREEN`, `RED`, `CALLER_EMPTY`, `ROWS` and `test_verify_suite` exactly as they are. Append at the end of the file:

```python
UNSTARTABLE = FileNotFoundError(2, "No such file or directory", "nope")


class CountingSleeper(FakeSleeper):
    """A sleeper that notes, at each pause, how many calls `commands` had received; the test sets `clock` and
    `commands` once `wired` has built them."""

    def __init__(self) -> None:
        super().__init__()
        self.commands = FakeCommandRunner()
        self.ran: list[int] = []

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.ran.append(len(self.commands.calls))


def gates_free(w: Wired) -> bool:
    """Whether a gate claim through `w`'s own app is granted now; a granted slot is given back at once."""
    slots = w.app.ports.workflow.slots
    answer = slots.claim("gate", None)
    if answer.hold is None:
        return False
    slots.release(answer.hold)
    return True


def ran(w: Wired) -> list[tuple[list[str], str]]:
    return [(argv, cwd) for argv, cwd, _env in w.fakes.commands.calls]


GOVERNED_ROWS = [
    pytest.param([(["ruff"], GREEN), (["pytest"], GREEN)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteVerified(), [(["ruff", "check"], CWD), (["pytest"], CWD)],
                 id="the suite takes a gate slot and gives it back"),
    pytest.param([(["ruff"], GREEN), (["pytest"], RED)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["ruff", "check"], CWD), (["pytest"], CWD)],
                 id="a red suite gives the slot back"),
    pytest.param([], VerifySuite(MISSING, ("pytest",), False),
                 StepRefused(f"verify.run_suite needs an existing absolute worktree directory, got {MISSING!r}"),
                 [], id="a missing worktree is refused and gives the slot back"),
]


@pytest.mark.parametrize("given, when, then, commands", GOVERNED_ROWS)
def test_a_governed_suite_holds_a_gate_slot_and_gives_it_back(given, when, then, commands):
    w = wired(commands=given, folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(when)

    assert (result, ran(w)) == (then, commands)
    assert ((GATE_SLOTS / "1.lock").exists(), gates_free(w), w.fakes.sleeper.sleeps) == (True, True, [])


def test_a_command_that_cannot_start_gives_the_slot_back():
    w = wired(commands=[(["nope"], UNSTARTABLE)], folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(VerifySuite(WT, ("nope",), False))

    assert result == SuiteUnrunnable(
        "could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])")
    assert ((GATE_SLOTS / "1.lock").exists(), gates_free(w)) == (True, True)


@pytest.mark.parametrize("allowed, then", [
    pytest.param(True, SuiteVerified(), id="allowed"),
    pytest.param(False, SuiteMissing(CALLER_EMPTY), id="not allowed"),
])
def test_an_empty_suite_takes_no_slot(allowed, then):
    w = wired(folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(VerifySuite(WT, (), allowed))

    assert (result, ran(w), GATE_SLOTS.exists()) == (then, [], False)


def test_a_suite_that_finds_the_slots_full_waits_for_the_limit_to_rise():
    sleeper = CountingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=adaptive(), sleeper=sleeper)
    sleeper.clock, sleeper.commands = w.fakes.clock, w.fakes.commands
    other = wired_app(w.fakes, governed=True)
    hold = other.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    other.ports.workflow.slots.release(hold)
    assert (result, ran(w)) == (SuiteVerified(), [(["pytest"], CWD)])
    assert (sleeper.sleeps, sleeper.ran) == ([5.0] * 9, [0] * 9)


def test_a_broken_machine_file_refuses_the_suite():
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=BROKEN)

    with pytest.raises(SlotsRefused):
        w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    assert ran(w) == []
```

Notes for the engineer:
- `Path` stays imported: the existing `ROWS` use `Path("wt")`.
- `CountingSleeper` subclasses the edge fake `FakeSleeper`; it is not a new `Fake*` class. Do not rename it to start
  with `Fake`.
- `hold` in the waiting test is released right after `verify_suite` returns and before the asserts, so a failing
  assert never leaves the other app's slot held for a later step of the same test.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py`

Expected: the eight existing `test_verify_suite` rows and both `test_an_empty_suite_takes_no_slot` rows PASS; these FAIL:
- the three `test_a_governed_suite_holds_a_gate_slot_and_gives_it_back` rows and
  `test_a_command_that_cannot_start_gives_the_slot_back`, on `(GATE_SLOTS / "1.lock").exists()` being `False` (no slot
  file exists);
- `test_a_suite_that_finds_the_slots_full_waits_for_the_limit_to_rise`, with `sleeper.sleeps == []` instead of
  `[5.0] * 9`;
- `test_a_broken_machine_file_refuses_the_suite`, with `DID NOT RAISE <class '...SlotsRefused'>`.

If any of the new tests fails for another reason (an import error, a `wired` keyword error), fix the test before going
on.

- [ ] **Step 3: Implement the gate slot in `SuiteVerdictService`**

Replace the whole content of `unlit/modules/workflow/application/services/suite_verdict_service.py` with:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.gates import verification_gate, verification_passed_gate
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.contract import SuiteFailed, SuiteMissing, SuiteVerified
from unlit.modules.workflow.domain.slots import Seat


class SuiteVerdictService:
    """Judges a verification suite in a worktree, running it only while it holds one governor slot of class `gate`."""

    def __init__(self, verify: VerifyService, slots: SlotWaitService) -> None:
        self._verify = verify
        self._slots = slots

    def judge(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool
    ) -> SuiteVerified | SuiteMissing | SuiteFailed:
        """The suite's verdict.

        An empty suite is judged by the verification gate, with the caller-provided wording, before anything runs and
        with no slot claimed: `SuiteMissing` with the gate's detail unless `allow_no_verification`, else
        `SuiteVerified`. Otherwise the suite runs only while one `gate` slot is held: while the slots are full it
        claims again every `SLOT_POLL` seconds, never asking a stop and recording nothing for the wait; the slot is
        given back when the suite ends, by an error too, before the verdict is computed. The commands run in
        `worktree` in order, stopping at the first that fails: `SuiteVerified` when all pass, else `SuiteFailed` with
        the suite's detail. A `worktree` that is not an existing absolute folder, or malformed commands, raise
        `ValueError` before any command runs; a command that cannot start raises `VerifyError`. A claim the governor
        cannot decide raises `SlotsRefused`, with nothing run and no slot held.
        """
        missing = verification_gate(list(commands), bool(allow_no_verification), True)
        if missing is not None:
            return SuiteMissing(missing["detail"])
        if not commands:
            return SuiteVerified()
        with self._slots.holding(
            "gate",
            Seat(phase=None, card_id=None, story_id=None),
            ceiling=None,
            stop=None,
            waiting=lambda detail: None,
        ):
            suite = self._verify.run_suite(list(commands), worktree)
        verdict = verification_passed_gate(suite)
        if verdict is None:
            return SuiteVerified()
        return SuiteFailed(verdict["detail"])
```

The verdict (`verification_passed_gate`) is computed after the `with` block ends, so the slot is given back first.

- [ ] **Step 4: Wire the slot wait in `bootstrap/app.py`**

In `unlit/bootstrap/app.py`, inside the `WorkflowController(...)` call that returns with `ports` (line 720), change:

```python
        suite=SuiteVerdictService(verify),
```

to:

```python
        suite=SuiteVerdictService(verify, slot_wait),
```

`slot_wait` is the `SlotWaitService(ports.slots, ports.journal, sleeper)` already built at line 669 of the same
function; the walk's step runners and these verifications share it. Add no import: `SlotWaitService` is already
imported there.

- [ ] **Step 5: Wire the slot wait in the test helper `no_wait_controller`**

In `tests/modules/workflow/application/wired.py`, in `no_wait_controller` (lines 290-298), change the `return
WorkflowController(...)` statement to:

```python
    return WorkflowController(
        walk_service(w), worktree=parts.worktree, integrate=IntegrateService(git, parts.worktree),
        merge_gate=parts.merge_gate, repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(
            parts.verify, SlotWaitService(w.app.ports.workflow.slots, w.app.ports.workflow.journal, w.fakes.sleeper)
        ),
        checks=parts.checks, rollup=parts.rollup, workflows=parts.service,
    )
```

`SlotWaitService` is already imported in that file (line 43). The docstring of `no_wait_controller` stays as it is: it
still builds the controller "as `bootstrap/` builds it".

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py`
Expected: all PASS (8 existing rows + 3 governed rows + 1 + 2 + 1 + 1 = 16 passed).

Run: `uv run pytest -q tests/modules/workflow/application/test_wired.py`
Expected: all PASS (`no_wait_controller` still builds).

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations. If the `no-comments` guard or a docstring rule fires, fix the file it names; never edit a
guard.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/services/suite_verdict_service.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/wired.py tests/modules/workflow/application/test_verify_suite.py
git commit -m "feat(workflow): the base and the integrated branch are verified under a gate slot"
```

---

## Self-review

1. **Spec coverage.** 4.1 constructor and `holding` call with the exact arguments, empty-suite checks first with no
   claim, verdict after release, docstrings: Task 1 Step 3. 4.2 bootstrap wiring: Step 4. 4.3 `no_wait_controller`:
   Step 5. Section 5 rows: free slot and red suite (governed parametrized rows), slots full (waiting test with
   `CountingSleeper`, `[5.0] * 9`, `ran == [0] * 9`, other hold released), command cannot start, empty suite (both
   allowed and not), broken machine file: Step 1. Section 6 "worktree malformed → given back": the added row `a
   missing worktree is refused and gives the slot back`. "Stop requested while waiting → ignored": `stop=None` in
   Step 3, covered by `test_slot_wait.py` (spec 8.4). `test_wired.py` run unchanged: Step 6. The existing `ROWS` stay
   unchanged, so `docs/project/engine-test-map/test_bases.md:123` stays true. `WorkflowController.verify_suite`'s
   docstring stays valid (it defers to `judge`, and "Any other exception propagates" covers `SlotsRefused`).
2. **Placeholder scan.** Every code step carries the full code; no TBD or "similar to".
3. **Type consistency.** `SuiteVerdictService(verify, slots)` is called with `(verify, slot_wait)` in bootstrap and with
   `(parts.verify, SlotWaitService(...))` in `wired.py`; `holding` is called with the keyword arguments its signature
   declares; `Seat` is built by keyword.
4. **Review Focus.** Each of the five lines names its test in Task 1; the verdict-after-release placement is visible in
   Step 3 and is a review check.
5. **Size.** About 40 changed lines of code and 110 of tests, well under 300.
<!-- task-pipeline: validated -->
