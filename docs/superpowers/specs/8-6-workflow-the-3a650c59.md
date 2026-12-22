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
