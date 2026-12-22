STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec (prepended; the plan follows it)

### 9.3 workflow: a step records its cost — design spec

Card `269d9b87`. Milestone M08 (run ergonomics, recut), story 9, task 9.3.
Parent design: `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
("parent spec" below). Parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
("parent plan"), Task 9.3 at line 1080, Global Constraints at line 20.

## 1. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`)
and never a whole folder (`tests/`, `tests/modules`, ...). A step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it. Run only the test files this spec names (section 6), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 2. What it delivers

Every agent attempt whose process had a measured usage, and every suite of commands of which at least one had a
measured usage, records exactly one `step_cost` notice on the run held by the process. This is the data the
governor's cost read (parent spec section 10, "Read.", line 498; built by an earlier card) consumes.

Inherited (parent spec section 10, "Stored with the phase, as an event.", lines 489-492):

- The event kind is `step_cost`; the payload is `{"class", "wall_seconds", "cpu_seconds", "peak_rss_kb"}`.
- An agent attempt records it **after its launch**, with its story, card, phase and attempt.
- A suite records it **once for all its commands** (CPU and wall summed, the largest peak), with its card.
- No column is added to `phases`; `SCHEMA_VERSION` stays 1 (section 10 line 492-496; open question 4, line 554).

Inherited from parent spec section 12 (line 537): `step_cost` is written to `events` only, through the run store's
`RecordNotice` command; in this module that is the `Notices` port (`application/ports/notices.py`), which never
raises when the store refuses the write or no run is held. The classes are `agent` and `gate`
(`DEFAULT_COST_MB = {"agent": 1024, "gate": 2048}`, parent plan line 41); a suite is class `gate`.

Already in place (built by 9.1, 9.2b and 4.3; nothing to add): `ResourceUse(cpu_seconds, peak_rss_kb, wall_seconds)`
in `unlit/kernel/usage.py`; `Outcome.usage` in the harness module; `CommandResult.usage`; `step_cost` in the run
store's notice kinds; the `Notices` port.

## 3. Observable behavior

### 3.1 The payload and the suite sum (pure logic)

New file `unlit/modules/workflow/application/logic/step_cost.py` (xarch: `application/logic`, unit tier,
tested by `tests/modules/workflow/application/logic/test_step_cost.py`; no I/O, no clock).

- `cost_payload(kind: str, use: ResourceUse) -> dict[str, object]` answers
  `{"class": kind, "wall_seconds": use.wall_seconds, "cpu_seconds": use.cpu_seconds, "peak_rss_kb": use.peak_rss_kb}`,
  exactly those four keys in that order, values passed through unchanged (no rounding, no validation).
- `suite_use(uses: Sequence[ResourceUse | None]) -> ResourceUse | None`:
  - `None` when the sequence is empty or every element is `None`;
  - otherwise one `ResourceUse` whose `cpu_seconds` is the sum of the non-`None` elements' `cpu_seconds`, whose
    `wall_seconds` is the sum of their `wall_seconds`, and whose `peak_rss_kb` is the largest of their `peak_rss_kb`.
    `None` elements are skipped (a command whose use could not be measured adds nothing); one usage answers a use
    equal to it.

### 3.2 A process end carries its usage

- `ProcessEnd` (`unlit/modules/workflow/domain/dispatch.py:123`) gains a last field `usage: ResourceUse | None = None`.
  Existing positional constructions keep working and equal ends with `usage=None`. Its docstring states: `usage` is
  what the process used when it could be measured, else `None`.
- `HarnessLauncher.launch` (`adapters/harness_launcher.py`) passes the harness outcome's `usage` into the
  `ProcessEnd` it answers for `Launched(outcome, limit)`; `None` stays `None`. The refusal paths are unchanged.

### 3.3 An agent attempt records its cost

In `AgentRunnerService` (`application/services/agent_runner.py`), per attempt, after the launch returned and the
governor slot was given back:

- when `end.usage` is not `None`, exactly one notice `record_notice("step_cost", cost_payload("agent", end.usage),
  story_id=settings.story_id, card_id=settings.card_id, phase=<phase name>, attempt=<n>)` is recorded through the
  constructor's `notices`;
- whatever the attempt's verdict (`ok`, `harness_error`, a timed-out attempt, a failed gate): the cost is about the
  process, not its outcome;
- when `end.usage` is `None`, no `step_cost` notice is recorded;
- a launch that raises (`LaunchFailed`, a slot wait interrupted) records no cost;
- each retried attempt with a usage records its own notice with its own attempt number.
- The `warning` notices (near-limit flag) are unchanged; ordering between the cost and the warning of one attempt is
  not part of the contract.
- The `run()` docstring gains one sentence stating this contract.

### 3.4 A suite records its cost

`VerifyService.__init__(runner, logs)` becomes `VerifyService(runner: CommandRunner, logs: SuiteLogs, notices: Notices)`.

In `run_suite`:

- the `usage` of every command that ran (returned a `CommandResult`) is collected, in order;
- after the last command that ran — at the first red command's return and at the green return alike — when
  `suite_use(collected)` is not `None`, exactly one notice `record_notice("step_cost", cost_payload("gate", total),
  card_id=card)` is recorded (no story, phase or attempt). `card` is `run_suite`'s `card` argument, which may be
  `None` (the suite verdict service passes none; its notice is recorded with `card_id=None`, which the store accepts);
- a red suite records its cost the same way: the commands after the red one did not run and add nothing;
- a suite in which no command ran (no commands planned), or in which no result had a usage, records nothing;
- a command that cannot be started raises `VerifyError` as today and records **nothing** for the suite, even when
  earlier commands ran;
- the returned report (`{"passed", "verified", "detail"}`) is byte-for-byte unchanged;
- `run_commands` goes through `run_suite`, so a command step records one `gate` cost with its card in the same way.
- The `run_suite` docstring gains one sentence stating this; the class keeps its other contracts.

### 3.5 Wiring

- `unlit/bootstrap/app.py:675`: `VerifyService(runner, ports.logs)` becomes `VerifyService(runner, ports.logs,
  ports.journal)` (`ports.journal` is the `Notices` object, as `notices=ports.journal` for the agent runner at line
  ~694 shows).
- Test-side constructions that must pass a third argument (no other change to them):
  `tests/modules/workflow/application/wired.py:238` (`ports.journal`),
  `tests/modules/workflow/application/services/test_verify.py:36` (`w.app.ports.workflow.journal`),
  `tests/modules/workflow/application/services/test_verify_replay.py:129` (`w.app.ports.workflow.journal`; no run is
  held there, so the notice is a no-op and the replayed answers stay as recorded),
  `tests/modules/workflow/application/services/test_step_runner.py:126` and `:167`
  (`rig.w.app.ports.workflow.journal`).

## 4. Error paths

| Condition | Behavior |
|---|---|
| Harness outcome without usage | `ProcessEnd.usage is None`; no `step_cost` for the attempt. |
| Launch raises (`LaunchFailed`, slot wait interrupted, cancelled) | No `step_cost`; the existing error path is unchanged. |
| Notice store busy, or no run held | `record_notice` swallows it (port contract); the attempt and the suite go on. |
| Suite command cannot start (`VerifyError`) | Raised as today; no `step_cost` for the suite. |
| Suite with commands but no usage on any result | No `step_cost`. |
| Some suite results with usage, some without | One `step_cost` summing only the measured ones. |
| Red suite | One `step_cost` covering the commands that ran, the red one included. |

## 5. Out of scope

- A column on `phases`, a schema change, `SCHEMA_VERSION` (parent spec open question 4, line 554).
- Measuring usage (`wait4`, `Popen` hook): 9.1 and 9.2b, done.
- The governor's read of costs, the `events_kind_seq` index, the per-class percentile: earlier cards of story 5/7.
- `unlit status` showing the governor (task 10.1), missed marks (11.1).
- The checker's commands (`check.commands`, `CheckService`): they are linters, not suites (parent spec open question
  12) and record no cost.
- Any change to `tests/fakes/` (the `Ends` play already answers an `Outcome` carrying a usage), `tests/scenario/`,
  `architecture/unlit/unlit.yaml`, the guards, `tests/architecture/`, the workflow digests, the recordings.

## 6. Tests that prove it

Run only these files (step limit rule, section 1):

```
uv run pytest -q tests/modules/workflow/application/logic/test_step_cost.py \
  tests/modules/workflow/adapters/test_harness_launcher.py \
  tests/modules/workflow/application/services/test_agent_runner.py \
  tests/modules/workflow/application/services/test_verify.py \
  tests/modules/workflow/application/services/test_verify_replay.py \
  tests/modules/workflow/application/services/test_step_runner.py
uv run ruff check
uv run xarch check --strict
```

Before implementing, `test_step_cost.py` fails with `ModuleNotFoundError: ...logic.step_cost`.

| Test | File | Tier | Why this tier | Proves |
|---|---|---|---|---|
| `test_cost_payload` (table) | `tests/modules/workflow/application/logic/test_step_cost.py` | unit | pure function in `application/logic`; xarch maps it to the unit tier | rows: `agent` and `gate` each give the four keys in order with values unchanged |
| `test_suite_use` (table) | same | unit | pure function | rows: empty → `None`; all `None` → `None`; one use → equal to it; two uses → CPU and wall summed, larger peak; a `None` among uses is skipped |
| `test_the_launchers_usage_reaches_the_process_end` | `tests/modules/workflow/adapters/test_harness_launcher.py` | adapter | the adapter maps the harness contract to `ProcessEnd`; uses the file's `Answering` harness edge | a `Launched` whose outcome carries `ResourceUse(1.5, 2048, 2.5)` ends as `ProcessEnd(1, False, 2.5, HIT, ResourceUse(1.5, 2048, 2.5))`; the existing `test_launch` rows (no usage) still pass unchanged |
| `test_an_attempt_with_a_usage_records_its_cost` | `tests/modules/workflow/application/services/test_agent_runner.py` | integration (wired) | service over the wired program and the real run store; only the claude CLI edge is scripted | the scripted launch is `Ends(Outcome(argv, 0, False, 600.0, LOG_AT_1, ResourceUse(120.0, 800_000, 600.0)))`; the run holds exactly one `step_cost` event, with story, card, phase `explore`, attempt 1 and payload `{"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 120.0, "peak_rss_kb": 800000}`, whatever the attempt's verdict |
| `test_an_attempt_with_no_usage_records_none` | same | integration (wired) | same | a passing attempt with no usage (the default play) leaves no `step_cost` event on the run |
| `test_a_suite_records_one_cost_for_all_its_commands` | `tests/modules/workflow/application/services/test_verify.py` | integration (wired) | service over the wired program, a held run (`running(w, ...)`) and the real run store; only the command runner edge is faked | two green commands answering `CommandResult(0, ..., ResourceUse(10.0, 300_000, 20.0))` and `CommandResult(0, ..., ResourceUse(5.0, 500_000, 8.0))`, `card="c-1"`: the run holds exactly one `step_cost` event, `card_id == "c-1"`, no story, phase or attempt, payload `{"class": "gate", "wall_seconds": 28.0, "cpu_seconds": 15.0, "peak_rss_kb": 500000}`; the report is unchanged (`passed` true) |
| `test_a_red_suite_still_records_its_cost` | same | integration (wired) | same | first command green with a usage, second exits 1 with a usage, third planned but not run: one `step_cost` summing the first two only; `passed` false |

Review-focus tests (added to the owning task by the planner; see section 7):

| Test | File | Tier | Proves |
|---|---|---|---|
| `test_a_suite_with_no_usage_records_none` | `test_verify.py` | integration (wired) | green commands whose results carry no usage leave no `step_cost` event |
| `test_a_command_that_cannot_start_records_no_cost` | `test_verify.py` | integration (wired) | first command green with a usage, second raises `FileNotFoundError`: `VerifyError` is raised and the run holds no `step_cost` event |
| `test_each_retried_attempt_records_its_own_cost` (optional if the line budget allows) | `test_agent_runner.py` | integration (wired) | two attempts each with a usage record two `step_cost` events, attempts 1 and 2 |

Existing tests that must keep passing unchanged in their assertions: `test_launch`, the near-limit tests of
`test_agent_runner.py` (they read `warning` events only), all of `test_verify.py`, `test_verify_replay.py`,
`test_step_runner.py`. No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.

## 7. Hand-off to the planner

Follow the writing-plans format of the brief. Constraints the plan must carry:

- First line of the plan: the STEP LIMIT line of section 1, verbatim.
- Global Constraints (parent plan line 20, verbatim where they apply): at most about 300 changed lines of code and
  tests; `uv run xarch where <path>` before creating a file; no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only, each touched docstring updated; tests fake only the edges; no `Fake*` class added;
  nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1; temporary files only through
  `tempfile`, `tmp_path` or the sandbox; no test asserts on the wall clock.
- One commit, message: `feat(workflow): each agent attempt and each suite records what it cost`.
- Suggested tasks: (1) `step_cost.py` + its table test; (2) `ProcessEnd.usage` + launcher + launcher test;
  (3) agent runner cost + its two tests; (4) `VerifyService` notices + wiring + constructor updates + the suite tests.
  The spec's Review Focus candidates: a suite with no usage; a command that cannot start after one that ran; a mixed
  suite (some results without usage, covered by `test_suite_use`); retried attempts; `run_suite` with `card=None`
  (the suite verdict service) recording `card_id=None`.
- To read events in `test_verify.py`, hold a run with `running(w, RUN_ID)` from
  `tests/modules/workflow/application/wired.py` and read `w.app.ports.runstore.events_reader.read_run(RUN_ID, None,
  None, None, None).rows`, filtered on `kind == "step_cost"` (as `_events` in `test_agent_runner.py:357` does).

---

# 9.3 workflow: a step records its cost — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every agent attempt whose process had a measured usage, and every suite of commands of which at least one
had a measured usage, records exactly one `step_cost` notice on the held run.

**Architecture:** a pure rule file `application/logic/step_cost.py` builds the payload and sums a suite. The harness
outcome's `usage` rides on `ProcessEnd` out of `HarnessLauncher`; `AgentRunnerService` records the attempt's cost after
the slot is given back, and `VerifyService` (which gains a `Notices` port) records one `gate` cost per suite after the
last command that ran. Both go through the existing `Notices` port, which never raises on a refused write.

**Tech Stack:** Python 3.13, pytest, `uv`, SQLite run store in the sandbox, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/9-3-workflow-a-step-269d9b87.md` (copied in full in the section "The spec" above).

## Global Constraints

- STEP LIMIT (spec section 1): never run `uv run pytest -q -n 4` or a whole folder; run only the six test files of the
  "Tests to run" block, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests (this plan: about 230).
- `uv run xarch where <path>` before creating a file (done for both new files; output quoted in Task 1).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only; each touched docstring is updated.
- Tests fake only the edges; no `Fake*` class added; nothing under `tests/fakes/` or `tests/scenario/` changes.
- No workflow digest change; `SCHEMA_VERSION` stays 1; no column on `phases`.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox; no test asserts on the wall clock.
- No test renamed or removed; existing assertions stay unchanged (only the `VerifyService(...)` constructions gain a
  third argument).
- ONE commit for the whole card, at the end of Task 4, message exactly:
  `feat(workflow): each agent attempt and each suite records what it cost`.
  Tasks 1-3 end with `git add` only (no commit). Commits in this repo end with the attribution trailer line
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

### Tests to run (the only test command allowed in this card)

```
uv run pytest -q tests/modules/workflow/application/logic/test_step_cost.py \
  tests/modules/workflow/adapters/test_harness_launcher.py \
  tests/modules/workflow/application/services/test_agent_runner.py \
  tests/modules/workflow/application/services/test_verify.py \
  tests/modules/workflow/application/services/test_verify_replay.py \
  tests/modules/workflow/application/services/test_step_runner.py
uv run ruff check
uv run xarch check --strict
```

## Review Focus

1. A suite whose results carry no usage at all (the default for every existing test): it must record nothing, not a
   zero-cost notice. Test: `test_a_suite_with_no_usage_records_none` (Task 4).
2. A command that cannot be started after one that ran with a usage: `VerifyError` is raised and nothing is recorded,
   not a partial cost. Test: `test_a_command_that_cannot_start_records_no_cost` (Task 4).
3. `run_suite` called with `card=None` (the suite verdict service does this): one notice with `card_id=None`, no error.
   Test: the `no card` row of `test_a_suite_records_one_cost_for_all_its_commands` (Task 4).
4. Retried attempts: each attempt records its own cost under its own attempt number, not one cost per phase.
   Test: `test_each_retried_attempt_records_its_own_cost` (Task 3).
5. A suite mixing measured and unmeasured results: the unmeasured ones add nothing (no `TypeError` on `None`).
   Test: the `a None among uses is skipped` row of `test_suite_use` (Task 1).

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/logic/step_cost.py` | create | `cost_payload`, `suite_use`: pure rules |
| `tests/modules/workflow/application/logic/test_step_cost.py` | create | unit tables for both |
| `unlit/modules/workflow/domain/dispatch.py` | modify `ProcessEnd` (line ~123) | carries `usage` |
| `unlit/modules/workflow/adapters/harness_launcher.py` | modify `launch` | passes `outcome.usage` on |
| `tests/modules/workflow/adapters/test_harness_launcher.py` | add one test | usage reaches `ProcessEnd` |
| `unlit/modules/workflow/application/services/agent_runner.py` | modify `_attempt`, `run` docstring | records `agent` cost |
| `tests/modules/workflow/application/services/test_agent_runner.py` | add three tests | the attempt cost |
| `unlit/modules/workflow/application/services/verify.py` | modify | `notices` port, records `gate` cost |
| `unlit/bootstrap/app.py:675` | modify | wires `ports.journal` |
| `tests/modules/workflow/application/wired.py:238` | modify | third argument |
| `tests/modules/workflow/application/services/test_verify.py` | modify `verify()` (line 36), add four tests | the suite cost |
| `tests/modules/workflow/application/services/test_verify_replay.py:129` | modify | third argument |
| `tests/modules/workflow/application/services/test_step_runner.py:126,167` | modify | third argument |

---

### Task 1: The payload and the suite sum (`step_cost.py`)

**Files:**
- Create: `unlit/modules/workflow/application/logic/step_cost.py`
- Test: `tests/modules/workflow/application/logic/test_step_cost.py`

`uv run xarch where unlit/modules/workflow/application/logic/step_cost.py` answers: part `application/logic/` in
module `workflow`, pure functions, may import its own `application/logic/`, `domain/`, `kernel/`, `kernel/logic/`, no
libraries, no clock or I/O; tested by the unit tier at `tests/modules/workflow/application/logic/test_step_cost.py`.

**Interfaces:**
- Consumes: `ResourceUse(cpu_seconds: float, peak_rss_kb: int, wall_seconds: float)` from `unlit/kernel/usage.py`.
- Produces:
  - `cost_payload(kind: str, use: ResourceUse) -> dict[str, object]`
  - `suite_use(uses: Sequence[ResourceUse | None]) -> ResourceUse | None`

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/logic/test_step_cost.py`:

```python
"""Unit: the `step_cost` payload of a step, and what a suite of commands used in all."""
import pytest

from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.application.logic.step_cost import cost_payload, suite_use

LONG = ResourceUse(10.0, 300_000, 20.0)
WIDE = ResourceUse(5.0, 500_000, 8.0)


@pytest.mark.parametrize("kind, use, payload", [
    pytest.param("agent", ResourceUse(120.0, 800_000, 600.0),
                 {"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 120.0, "peak_rss_kb": 800_000},
                 id="an agent attempt"),
    pytest.param("gate", ResourceUse(1.25, 2048, 3.5),
                 {"class": "gate", "wall_seconds": 3.5, "cpu_seconds": 1.25, "peak_rss_kb": 2048},
                 id="a suite"),
])
def test_cost_payload(kind, use, payload):
    answered = cost_payload(kind, use)

    assert (answered, list(answered)) == (payload, ["class", "wall_seconds", "cpu_seconds", "peak_rss_kb"])


@pytest.mark.parametrize("uses, total", [
    pytest.param([], None, id="no command"),
    pytest.param([None, None], None, id="no command measured"),
    pytest.param([LONG], LONG, id="one use is the total"),
    pytest.param([LONG, WIDE], ResourceUse(15.0, 500_000, 28.0), id="cpu and wall summed, the larger peak"),
    pytest.param([WIDE, None, LONG], ResourceUse(15.0, 500_000, 28.0), id="a None among uses is skipped"),
])
def test_suite_use(uses, total):
    assert suite_use(uses) == total
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_step_cost.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.step_cost'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/logic/step_cost.py`:

```python
"""What one step cost, as the payload of a `step_cost` notice."""

from collections.abc import Sequence

from unlit.kernel.usage import ResourceUse


def cost_payload(kind: str, use: ResourceUse) -> dict[str, object]:
    """The `step_cost` payload of a step of the class `kind` that used `use`: exactly the keys `class`, `wall_seconds`,
    `cpu_seconds` and `peak_rss_kb`, in that order, each value as given."""
    return {"class": kind, "wall_seconds": use.wall_seconds, "cpu_seconds": use.cpu_seconds, "peak_rss_kb": use.peak_rss_kb}


def suite_use(uses: Sequence[ResourceUse | None]) -> ResourceUse | None:
    """What a suite of commands used in all: `None` when no element of `uses` is a `ResourceUse`; otherwise the sum of
    the measured elements' CPU and wall seconds and the largest of their peaks. A `None` element adds nothing."""
    measured = [use for use in uses if use is not None]
    if not measured:
        return None
    return ResourceUse(
        cpu_seconds=sum(use.cpu_seconds for use in measured),
        peak_rss_kb=max(use.peak_rss_kb for use in measured),
        wall_seconds=sum(use.wall_seconds for use in measured),
    )
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_step_cost.py && uv run ruff check && uv run xarch check --strict`
Expected: `7 passed`; ruff `All checks passed!`; xarch clean. (xarch `--strict` may report `step_cost.py` as a file no
service reaches until Task 3 imports it; if it does, carry on to Task 3 and re-check there.)

- [ ] **Step 5: Stage (no commit; the card is one commit at the end of Task 4)**

```bash
git add unlit/modules/workflow/application/logic/step_cost.py tests/modules/workflow/application/logic/test_step_cost.py
```

---

### Task 2: A process end carries its usage

**Files:**
- Modify: `unlit/modules/workflow/domain/dispatch.py` (imports at top; `ProcessEnd` at line ~123)
- Modify: `unlit/modules/workflow/adapters/harness_launcher.py` (`launch`: docstring and the `case Launched` arm)
- Test: `tests/modules/workflow/adapters/test_harness_launcher.py`

**Interfaces:**
- Consumes: the harness `Outcome.usage: ResourceUse | None` (already in `unlit/modules/harness/domain/outcome.py`).
- Produces: `ProcessEnd(exit_code: int | None, timed_out: bool, duration: float, limit: LimitHit | None,
  usage: ResourceUse | None = None)`; Task 3 reads `end.usage`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/adapters/test_harness_launcher.py`, add to the imports (alphabetical, after
`from unlit.kernel.limits import LimitHit`):

```python
from unlit.kernel.usage import ResourceUse
```

Add after the line `TIMED_OUT = Launched(...)`:

```python
USED = ResourceUse(1.5, 2048, 2.5)
MEASURED = Launched(Outcome(argv=list(ARGV), exit_code=1, timed_out=False, duration=2.5, stdout_path=LOG, usage=USED), HIT)
```

Add after `test_launch`:

```python
def test_the_launchers_usage_reaches_the_process_end():
    end = HarnessLauncher(Answering(launched=MEASURED)).launch(DISPATCH, mode="bwrap", stdout_path=LOG)

    assert end == ProcessEnd(1, False, 2.5, HIT, ResourceUse(1.5, 2048, 2.5))
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_harness_launcher.py`
Expected: `test_the_launchers_usage_reaches_the_process_end` FAILS with
`TypeError: ProcessEnd.__init__() takes 5 positional arguments but 6 were given`; every other test passes.

- [ ] **Step 3: Implement**

In `unlit/modules/workflow/domain/dispatch.py`, add the import after `from unlit.kernel.limits import LimitHit`:

```python
from unlit.kernel.usage import ResourceUse
```

Replace the `ProcessEnd` class with:

```python
@dataclass(frozen=True)
class ProcessEnd:
    """How one harness process ended.

    `exit_code` is `None` when the process reported none; `duration` is in seconds; `limit` is the usage-limit hit its
    log reported, already read, or `None`; `usage` is what the process used when it could be measured, else `None`.
    """

    exit_code: int | None
    timed_out: bool
    duration: float
    limit: LimitHit | None
    usage: ResourceUse | None = None
```

In `unlit/modules/workflow/adapters/harness_launcher.py`, replace the arm

```python
            case Launched(outcome, limit):
                return ProcessEnd(outcome.exit_code, outcome.timed_out, outcome.duration, limit)
```

with

```python
            case Launched(outcome, limit):
                return ProcessEnd(outcome.exit_code, outcome.timed_out, outcome.duration, limit, outcome.usage)
```

and in the `launch` docstring replace the first line

```
        """Build `dispatch`'s argv and launch it with the bridge call's handle or a new one; answer how it ended.
```

with

```
        """Build `dispatch`'s argv and launch it with the bridge call's handle or a new one; answer how it ended, with
        the outcome's `usage` as it is (`None` stays `None`).
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_harness_launcher.py tests/modules/workflow/application/services/test_agent_runner.py && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the existing `test_launch` rows still equal `ProcessEnd(...)` with `usage=None`); ruff and xarch clean.

- [ ] **Step 5: Stage**

```bash
git add unlit/modules/workflow/domain/dispatch.py unlit/modules/workflow/adapters/harness_launcher.py \
  tests/modules/workflow/adapters/test_harness_launcher.py
```

---

### Task 3: An agent attempt records its cost

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (imports; `run` docstring; `_attempt` right
  after the `with self._slots.holding(...)` block)
- Test: `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Consumes: `cost_payload(kind, use)` (Task 1); `ProcessEnd.usage` (Task 2); the existing `Notices.record_notice(kind,
  payload, *, story_id, card_id, phase, attempt)`.
- Produces: one `step_cost` event per attempt with a usage, `story_id=settings.story_id`, `card_id=settings.card_id`,
  `phase=<phase name>`, `attempt=n`.

Note on the test's imports: the integration-tier test may not import `unlit.modules.harness.contract` (xarch refuses
it: "a test of services/ ... may not import contract/ of modules/harness"). `Outcome` is the type of the scripted
agent's `Ends.outcome`, so it is imported from that fake, `tests.fakes.scripted_agent` (checked: ruff and
`xarch check --strict` accept it). `tests/fakes/` itself is not changed.

The usage is played with `Acts(write, Ends(Outcome(...)))`: `Acts` writes the result file first, so the attempt is `ok`
and not redispatched (a bare `Ends` writes no result, so it would end `harness_error` and be dispatched once more,
giving two costs). `LONG_SETTINGS` (timeout 1800 s) keeps the 600-second attempt below the near-limit share.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/services/test_agent_runner.py`, change the import line

```python
from tests.fakes.scripted_agent import Acts, Exits, Garbles, Play, TimesOut
```

to

```python
from tests.fakes.scripted_agent import Acts, Ends, Exits, Garbles, Outcome, Play, TimesOut
```

and add after `from unlit.kernel.stop import StopSignal`:

```python
from unlit.kernel.usage import ResourceUse
```

Append at the end of the file:

```python
USAGE = ResourceUse(120.0, 800_000, 600.0)
AGENT_COST = {"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 120.0, "peak_rss_kb": 800_000}


def measured_end(n: int, usage: ResourceUse | None, *, timed_out: bool = False) -> Ends:
    """Attempt `n` of `explore` ends after 600 seconds as exit 0, or timed out with no exit code, having used `usage`."""
    return Ends(Outcome(["claude"], None if timed_out else 0, timed_out, 600.0, attempt_at(n) / STDOUT_NAME, usage))


def measured(n: int, usage: ResourceUse | None, text: str = VALID) -> Acts:
    """Attempt `n` of `explore` writes `text` as its result, then ends as `measured_end(n, usage)`."""

    def write() -> None:
        result_at(n).write_text(text, encoding="utf-8")

    return Acts(write, measured_end(n, usage))


def costs_in(rig: WiredRig) -> list[tuple[str, int, dict[str, object]]]:
    return [(row.phase, row.attempt, row.payload) for row in _events(rig, "step_cost")]


@pytest.mark.parametrize("play, status", [
    pytest.param(measured(1, USAGE), "returned", id="an ok attempt"),
    pytest.param(measured_end(1, USAGE, timed_out=True), HE, id="a timed-out attempt"),
])
def test_an_attempt_with_a_usage_records_its_cost(stack, play, status):
    rig = a_wired_rig(stack, (play,), settings=LONG_SETTINGS)

    outcome = ran_in(rig, explore(passing, retry=None))

    assert (outcome[0], costs_in(rig)) == (status, [("explore", 1, AGENT_COST)])


def test_an_attempt_with_no_usage_records_none(stack):
    rig = a_wired_rig(stack, settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (result, costs_in(rig)) == (PRODUCED, [])


def test_each_retried_attempt_records_its_own_cost(stack):
    second = ResourceUse(30.0, 400_000, 600.0)
    rig = a_wired_rig(stack, (measured(1, USAGE, INVALID), measured(2, second)), settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, attempts_in(rig), costs_in(rig)) == (
        PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)],
        [("explore", 1, AGENT_COST),
         ("explore", 2, {"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 30.0, "peak_rss_kb": 400_000})])
```

(`_events` already asserts every picked row is under `STORY` and `CARD_ID`, so story and card are checked.
`explore(passing)` has the default retry `RETRY = Retry(2, ("schema_invalid", "gate_failed"))`, so the `INVALID`
first result is retried once.)

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py -k "cost or usage"`
Expected: `test_an_attempt_with_a_usage_records_its_cost` (both rows) and `test_each_retried_attempt_records_its_own_cost`
FAIL, the costs list being `[]`; `test_an_attempt_with_no_usage_records_none` passes.

- [ ] **Step 3: Implement**

In `unlit/modules/workflow/application/services/agent_runner.py`, add after
`from unlit.modules.workflow.application.logic.phase_role import base_role, phase_role`:

```python
from unlit.modules.workflow.application.logic.step_cost import cost_payload
```

In `_attempt`, directly after the `with self._slots.holding(...):` block (the line
`end = self._launcher.launch(...)` is its body) and before `verdict = self._attempts.classify(...)`, insert:

```python
        if end.usage is not None:
            self._notices.record_notice(
                "step_cost",
                cost_payload("agent", end.usage),
                story_id=self._settings.story_id,
                card_id=self._settings.card_id,
                phase=phase.name,
                attempt=n,
            )
```

In the `run` docstring, at the end of the paragraph that ends `...a store that refuses the notice changes nothing
else.`, append (re-wrapping to the 120-character docstring width the file uses):

```
        A launch that returned with a `usage`, whatever the attempt's outcome, records one `step_cost` notice with
        `cost_payload("agent", usage)` under the card's story and card, the phase and the attempt's number, once the slot
        is given back; a launch that raises, or one with no usage, records none.
```

- [ ] **Step 4: Run them to see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_step_cost.py tests/modules/workflow/adapters/test_harness_launcher.py tests/modules/workflow/application/services/test_agent_runner.py && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the near-limit tests read `warning` events only and are unchanged); ruff and xarch clean.

- [ ] **Step 5: Stage**

```bash
git add unlit/modules/workflow/application/services/agent_runner.py \
  tests/modules/workflow/application/services/test_agent_runner.py
```

---

### Task 4: A suite records its cost, wired; the one commit

**Files:**
- Modify: `unlit/modules/workflow/application/services/verify.py`
- Modify: `unlit/bootstrap/app.py:675`
- Modify: `tests/modules/workflow/application/wired.py:238`
- Modify: `tests/modules/workflow/application/services/test_verify_replay.py:129`
- Modify: `tests/modules/workflow/application/services/test_step_runner.py:126` and `:167`
- Test: `tests/modules/workflow/application/services/test_verify.py` (line 36 and four new tests)

**Interfaces:**
- Consumes: `cost_payload`, `suite_use` (Task 1); `Notices` from
  `unlit/modules/workflow/application/ports/notices.py`; `CommandResult.usage`.
- Produces: `VerifyService(runner: CommandRunner, logs: SuiteLogs, notices: Notices)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/services/test_verify.py`:

Change the import `from tests.modules.workflow.application.wired import Wired, wired` to

```python
from tests.modules.workflow.application.wired import Wired, running, wired
```

add after `import pytest`'s block, before the `unlit.modules...` imports:

```python
from unlit.kernel.usage import ResourceUse
```

Change `verify` (line 35-36) to:

```python
def verify(w: Wired, runner: CommandRunner | None = None) -> VerifyService:
    return VerifyService(runner or w.fakes.commands, w.app.ports.workflow.logs, w.app.ports.workflow.journal)
```

Append at the end of the file:

```python
RUN_ID = "run-1"
FIRST_USE = ResourceUse(10.0, 300_000, 20.0)
SECOND_USE = ResourceUse(5.0, 500_000, 8.0)
SUITE_COST = {"class": "gate", "wall_seconds": 28.0, "cpu_seconds": 15.0, "peak_rss_kb": 500_000}


def costs(w: Wired) -> list[tuple[str | None, str | None, str | None, int | None, object]]:
    rows = w.app.ports.runstore.events_reader.read_run(RUN_ID, None, None, None, None).rows
    return [(row.story_id, row.card_id, row.phase, row.attempt, row.payload) for row in rows if row.kind == "step_cost"]


@pytest.mark.parametrize("card", [pytest.param("c-1", id="a card"), pytest.param(None, id="no card")])
def test_a_suite_records_one_cost_for_all_its_commands(card):
    w = program([(["first"], CommandResult(0, "fine\n", "", FIRST_USE)), (["second"], CommandResult(0, "", "", SECOND_USE))])

    with running(w, RUN_ID):
        result = verify(w).run_suite(["first", "second"], WT, card=card)
        recorded = costs(w)

    assert (result["passed"], [row["command"] for row in result["verified"]], recorded) == (
        True, ["first", "second"], [(None, card, None, None, SUITE_COST)])


def test_a_red_suite_still_records_its_cost():
    w = program([(["first"], CommandResult(0, "fine\n", "", FIRST_USE)),
                 (["second"], CommandResult(1, "", "boom\n", SECOND_USE)),
                 (["third"], CommandResult(0, "", "", ResourceUse(99.0, 900_000, 99.0)))])

    with running(w, RUN_ID):
        result = verify(w).run_suite(["first", "second", "third"], WT, card="c-1")
        recorded = costs(w)

    assert (result["passed"], [call[0] for call in w.fakes.commands.calls], recorded) == (
        False, [["first"], ["second"]], [(None, "c-1", None, None, SUITE_COST)])


def test_a_suite_with_no_usage_records_none():
    w = program()

    with running(w, RUN_ID):
        result = verify(w).run_suite(["a", "b"], WT, card="c-1")
        recorded = costs(w)

    assert (result["passed"], recorded) == (True, [])


def test_a_command_that_cannot_start_records_no_cost():
    missing = FileNotFoundError(2, "No such file or directory", "nosuch")
    w = program([(["first"], CommandResult(0, "fine\n", "", FIRST_USE)), (["nosuch"], missing)])

    with running(w, RUN_ID):
        with pytest.raises(VerifyError):
            verify(w).run_suite(["first", "nosuch"], WT, card="c-1")
        recorded = costs(w)

    assert recorded == []
```

(The fake command runner answers the first scripted entry whose tokens are all in the argv; `program()` with no
argument answers every command `GREEN`, a result with no usage.)

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_verify.py`
Expected: every test FAILS at `verify(w)` with `TypeError: VerifyService.__init__() takes 3 positional arguments but 4
were given` (the class does not take `notices` yet).

- [ ] **Step 3: Implement `VerifyService`**

Replace the top of `unlit/modules/workflow/application/services/verify.py` (imports and `__init__`) with:

```python
from pathlib import Path, PurePath

from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.application.logic.command_plan import id_overlay, plan_commands, plan_explore_commands
from unlit.modules.workflow.application.logic.step_cost import cost_payload, suite_use
from unlit.modules.workflow.application.logic.suite_report import display, failure_detail, green_row, log_section, red_row
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.notices import Notices
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.domain.errors import VerifyError


class VerifyService:
    def __init__(self, runner: CommandRunner, logs: SuiteLogs, notices: Notices) -> None:
        self._runner = runner
        self._logs = logs
        self._notices = notices
```

In `run_suite`, replace the body from `verified: list[dict[str, object]] = []` to the end of the method with:

```python
        verified: list[dict[str, object]] = []
        uses: list[ResourceUse | None] = []
        for command, argv in planned:
            shown = display(command, argv)
            try:
                result = self._runner.run(argv, text, overlay or None, nice=nice)
            except (FileNotFoundError, PermissionError, NotADirectoryError) as error:
                raise VerifyError(f"could not run {shown}: {error}", argv=argv) from error
            uses.append(result.usage)
            if log_dir is not None:
                self._logs.append(
                    log_dir,
                    log_section(shown, result.exit_code, result.stdout),
                    log_section(shown, result.exit_code, result.stderr),
                )
            if result.exit_code != 0:
                verified.append(red_row(command, result))
                self._record_cost(uses, card)
                return {"passed": False, "verified": verified, "detail": failure_detail(shown, result)}
            verified.append(green_row(command, result))
        self._record_cost(uses, card)
        return {"passed": True, "verified": verified, "detail": ""}

    def _record_cost(self, uses: list[ResourceUse | None], card: str | None) -> None:
        total = suite_use(uses)
        if total is not None:
            self._notices.record_notice("step_cost", cost_payload("gate", total), card_id=card)
```

(`_record_cost` sits between `run_suite` and `run_commands`.)

At the end of the `run_suite` docstring, after `...the sections already appended kept.`, append (re-wrapped to the
120-character width):

```
        Once the last command that ran has returned, green or red, one `step_cost` notice with
        `cost_payload("gate", suite_use(<the usage of each command that ran>))` and `card_id=card` is recorded through the
        constructor's `notices` when that use is not `None`; a suite that raises records none.
```

- [ ] **Step 4: Wire it and update the other constructions**

`unlit/bootstrap/app.py:675`:

```python
    verify = VerifyService(runner, ports.logs, ports.journal)
```

`tests/modules/workflow/application/wired.py:238`:

```python
    verify = VerifyService(runner, ports.logs, ports.journal)
```

`tests/modules/workflow/application/services/test_verify_replay.py:129` (no run is held there, so the notice is a
no-op and the replayed answers stay as recorded):

```python
            answers.append({"returned": plain(VerifyService(runner, logs, w.app.ports.workflow.journal).run_suite(
                **build(expand(step["args"], MASKS))))})
```

`tests/modules/workflow/application/services/test_step_runner.py:126` and `:167`, both lines:

```python
    suite = VerifyService(rig.w.fakes.commands, rig.w.app.ports.workflow.logs, rig.w.app.ports.workflow.journal)
```

Confirm no construction is left: `grep -rn "VerifyService(" unlit tests` lists only the five call sites above, each with
three arguments, plus the class line.

- [ ] **Step 5: Run the card's tests, ruff and xarch**

Run the whole "Tests to run" block of Global Constraints (and nothing wider):

```
uv run pytest -q tests/modules/workflow/application/logic/test_step_cost.py \
  tests/modules/workflow/adapters/test_harness_launcher.py \
  tests/modules/workflow/application/services/test_agent_runner.py \
  tests/modules/workflow/application/services/test_verify.py \
  tests/modules/workflow/application/services/test_verify_replay.py \
  tests/modules/workflow/application/services/test_step_runner.py
uv run ruff check
uv run xarch check --strict
```

Expected: all pass; ruff `All checks passed!`; xarch clean. `git diff --stat HEAD` stays near 230 changed lines.

- [ ] **Step 6: Commit (the card's one commit)**

```bash
git add unlit/modules/workflow/application/services/verify.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/wired.py tests/modules/workflow/application/services/test_verify.py \
  tests/modules/workflow/application/services/test_verify_replay.py \
  tests/modules/workflow/application/services/test_step_runner.py
git commit -m "feat(workflow): each agent attempt and each suite records what it cost" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

If the workflow's implement step requires a `Plan-Hash` trailer on card branches, add it as the brief of that step
says; this plan does not compute it.

---

## Self-review against the spec

- §2 / §3.1 payload and suite sum → Task 1 (`test_cost_payload`, `test_suite_use`).
- §3.2 `ProcessEnd.usage`, launcher passes it, refusals unchanged → Task 2.
- §3.3 attempt cost after launch and slot release, any verdict, none without usage, none on a raising launch (the
  notice is after the `with` block, which a raise leaves), per retried attempt, docstring → Task 3.
- §3.4 suite cost at red and green return, `card=None`, nothing on `VerifyError` or no usage, report unchanged,
  `run_commands` through `run_suite`, docstring → Task 4.
- §3.5 wiring and the five test constructions → Task 4 Step 4.
- §4 error table: busy store / no run held is the port's contract (replay test runs without a held run); every other
  row has a test above.
- §5 out of scope respected: no schema, no fakes, no `CheckService`, no digests, no test map change.
- §6 test names match the spec's table; the optional retried-attempt test is included.
- §7 first line, constraints, single commit message, task split: as above.

---

<!-- task-pipeline: validated -->
