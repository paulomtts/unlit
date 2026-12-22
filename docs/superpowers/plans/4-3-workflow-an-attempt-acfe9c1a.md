STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 4.3 workflow: an attempt that used most of its limit is flagged — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An agent attempt that did not time out and ran for at least 80% of its timeout adds a warning to the runner's
`warnings` and records a `step_near_limit` `warning` notice on the run.

**Architecture:** A pure rule (`application/logic/near_limit.py`) decides and words the warning. A new port `Notices`
(`application/ports/notices.py`) is implemented by the existing `RunstoreJournal`, which sends `RecordNotice` and
ignores a store refusal. `AgentRunnerService` takes a required `notices: Notices` and, after each launched attempt
that did not time out, appends the warning and records the notice. `bootstrap/app.py` and the test wiring
`tests/modules/workflow/application/wired.py` pass the one `RunstoreJournal` as `notices`.

**Tech Stack:** Python 3.13, pytest (+ xdist), ruff (line length 140), `xarch` architecture checker, `uv`.

**Spec:** `docs/superpowers/specs/4-3-workflow-an-attempt-acfe9c1a.md` (copied in full at the end of this plan).

## Global Constraints

- At most about 300 changed lines of code and tests. The card is green on its own.
- All three gates are green before the commit: `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`. This card's implement and review steps run only the named tests, ruff and xarch
  (section 0). The verify step runs the full gate.
- Run `uv run xarch where <path>` before creating a file. A new port must be named by another file of the app in
  the same card.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only. Each touched
  docstring is updated to the new contract.
- Tests fake only the edges. No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- `tests/scenario/` is not edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- When a test is renamed or removed, update every row of `docs/project/engine-test-map/` that names it. No rename
  is expected.
- No test asserts on the wall clock.
- `NEAR_LIMIT_SHARE = 0.8`.
- Commit message: `feat(workflow): an attempt that used 80% of its limit is flagged`.
- Never run `uv run pytest -q -n 4`, `tests/`, `tests/modules` or any other folder. Run the files named in each step,
  one at a time.

## Deviation from the spec (read before Task 3)

Spec 4.2 builds the long attempt as `Acts(effect, then=Ends(Outcome(...)))`. That cannot be written:
`tests/modules/workflow/application/services/test_agent_runner.py` is an integration test of `services/`, and
`xarch check --strict` refuses it importing `Outcome` from `unlit.modules.harness.contract` (checked while writing this
plan: "a test of services/ (integration tier) may not import contract/ of modules/harness"). So Task 3 gives the
scripted agent's existing `Exits` play an optional `duration: float = 0.0`, and the runner tests use
`Acts(effect, Exits(0, "", 1500.0))`. Exit code 0 means the harness never reads the log for a usage limit, and the
outcome is the same as the spec's `Ends` (exit 0, `timed_out=False`, `duration=1500.0`). This adds about 10 lines to
`tests/fakes/scripted_agent.py` and one test to `tests/modules/harness/application/test_scripted_agent.py`.

Spec 4.2 also builds the refusing `RunstoreJournal` from a second app's runstore controller. A `services/` test may not
import `unlit.modules.workflow.adapters`, so the test takes the second app's own journal instead:
`wired(now=NOW).app.ports.workflow.journal`, which is exactly a `RunstoreJournal` over that app's runstore controller,
and that controller holds no run.

## Review Focus

1. A process that exits at or past its deadline without being marked timed out (duration above the timeout): it must
   be flagged with a percent above 100, not crash or be skipped. Pinned in Task 1 (`past the limit flags above 100`).
2. A phase with two long attempts (the first fails `schema_invalid` and is retried): each attempt is flagged by itself,
   so two warnings and two notices, attempts 1 and 2, and the failed first attempt is flagged too. Pinned in Task 4
   (`test_each_long_attempt_is_flagged_by_itself`).
3. The run's per-phase timeout override (`harness_timeouts`) is the limit the share is measured against, not the run
   default: the text and the payload's `timeout` carry the effective timeout. Pinned in Task 4
   (`test_the_share_is_of_the_attempts_effective_timeout`).
4. An error the store controller raises (not a refusal) on a notice must propagate, not be swallowed with the
   refusals. Pinned in Task 2 (`test_an_error_the_runstore_raises_on_a_notice_propagates`).
5. A short attempt (the ordinary case) must add no warning and no notice, so existing reports do not grow noise. Pinned
   in Task 4 (`test_a_short_attempt_is_not_flagged`).

---

### Task 1: The near-limit rule

**Files:**
- Create: `unlit/modules/workflow/application/logic/near_limit.py`
- Test (create): `tests/modules/workflow/application/logic/test_near_limit.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `NEAR_LIMIT_SHARE: float = 0.8`;
  `near_limit_warning(phase: str, n: int, duration: float, timeout: float) -> str | None`.

- [ ] **Step 1: Check where the files go**

Run: `uv run xarch where unlit/modules/workflow/application/logic/near_limit.py`
Expected: `part: application/logic/ in module 'workflow'`, `tested by: unit tier: tests/modules/workflow/application/logic/test_near_limit.py`.

Run: `uv run xarch where tests/modules/workflow/application/logic/test_near_limit.py`
Expected: `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/workflow/application/logic/test_near_limit.py`:

```python
"""Unit: an attempt that ran at least `NEAR_LIMIT_SHARE` of its timeout gets the near-limit warning."""
import pytest

from unlit.modules.workflow.application.logic.near_limit import NEAR_LIMIT_SHARE, near_limit_warning


@pytest.mark.parametrize("phase, n, duration, timeout, expected", [
    pytest.param("spec", 1, 1440.0, 1800.0, "phase 'spec': attempt 1 ran 24.0 of 30.0 min (80% of its limit)",
                 id="80 percent flags"),
    pytest.param("spec", 1, 1439.0, 1800.0, None, id="just under does not"),
    pytest.param("task", 2, 1800.0, 1800.0, "phase 'task': attempt 2 ran 30.0 of 30.0 min (100% of its limit)",
                 id="the whole limit flags at 100"),
    pytest.param("plan", 1, 1900.0, 1800.0, "phase 'plan': attempt 1 ran 31.7 of 30.0 min (106% of its limit)",
                 id="past the limit flags above 100"),
])
def test_near_limit_warning(phase, n, duration, timeout, expected):
    assert near_limit_warning(phase, n, duration, timeout) == expected


def test_the_share_is_eighty_percent():
    assert NEAR_LIMIT_SHARE == 0.8
```

- [ ] **Step 3: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_near_limit.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.near_limit'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/logic/near_limit.py`:

```python
"""Whether an agent attempt ran near its time limit, and the warning that says so."""

NEAR_LIMIT_SHARE = 0.8
"""The share of its timeout at or above which an attempt's run time is near its limit."""


def near_limit_warning(phase: str, n: int, duration: float, timeout: float) -> str | None:
    """The warning that attempt `n` of `phase` ran `duration` seconds of its `timeout` (positive) seconds, or `None`
    when `duration` is under `NEAR_LIMIT_SHARE` of `timeout`.

    The text is `phase '<phase>': attempt <n> ran <minutes> of <minutes> min (<percent>% of its limit)`, the minutes
    to one decimal and the percent of `duration` over `timeout` to a whole number, above 100 when `duration` is over
    `timeout`.
    """
    if duration < NEAR_LIMIT_SHARE * timeout:
        return None
    percent = duration / timeout * 100
    return f"phase {phase!r}: attempt {n} ran {duration / 60:.1f} of {timeout / 60:.1f} min ({percent:.0f}% of its limit)"
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_near_limit.py`
Expected: 5 passed.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. (If `dead-code` reports `near_limit.py` as unused, that is expected until Task 4 imports it;
in that case leave the commit for Task 4 and go on. Otherwise commit.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/near_limit.py tests/modules/workflow/application/logic/test_near_limit.py
git commit -m "feat(workflow): the near-limit rule flags an attempt that ran 80% of its timeout"
```

---

### Task 2: `RunstoreJournal.record_notice`

**Files:**
- Modify: `unlit/modules/workflow/adapters/runstore_journal.py` (imports lines 3–17, `_Runstore` lines 25–32, class
  docstring lines 36–37, new method after `record_attempt` ending line 81)
- Test: `tests/modules/workflow/adapters/test_runstore_journal.py`

**Interfaces:**
- Consumes: `RecordNotice(kind, payload, story_id=None, card_id=None, phase=None, attempt=None)` from
  `unlit.modules.runstore.contract` (field order checked: `kind`, `payload`, `story_id`, `card_id`, `phase`,
  `attempt`); the controller's `record_notice(cmd: RecordNotice) -> RecordRowResult` (`Recorded()` or
  `RecordRefused(kind, message)`; raises `LeaseLostError`, and `ValueError` for a kind that is no notice).
- Produces: `RunstoreJournal.record_notice(self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
  card_id: str | None = None, phase: str | None = None, attempt: int | None = None) -> None` — the method Task 4's
  `Notices` port declares.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/adapters/test_runstore_journal.py`:

Add `RecordNotice` to the `unlit.modules.runstore.contract` import, keeping the names sorted as ruff wants them:

```python
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    FloorEntry,
    PhaseEntry,
    RecordAttempt,
    Recorded,
    RecordNotice,
    RecordPhase,
    RecordRefused,
    RecordSubtask,
    SaveCheckpoint,
    SubtaskEntry,
)
```

Add this method to `StubRunstore`, after `record_attempt`:

```python
    def record_notice(self, cmd):
        self.sent.append(cmd)
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer
```

Change the `StubRunstore` docstring to:

```python
    """Answers every command with `answer`; keeps each command sent. A notice whose `answer` is an exception raises it."""
```

Append at the end of the file:

```python
def test_record_notice_sends_the_notice() -> None:
    runstore = StubRunstore(Recorded())
    answered = RunstoreJournal(runstore).record_notice(
        "warning", {"code": "step_near_limit"}, story_id="223f9973", card_id="4957ac74", phase="spec", attempt=2)
    assert (answered, runstore.sent) == (None, [RecordNotice(
        "warning", {"code": "step_near_limit"}, story_id="223f9973", card_id="4957ac74", phase="spec", attempt=2)])


@pytest.mark.parametrize("answer", [
    pytest.param(RecordRefused("StoreBusyError", "busy"), id="busy"),
    pytest.param(RecordRefused("NoRunOpenError", "no run"), id="no run"),
])
def test_a_refused_notice_is_not_raised(answer) -> None:
    assert RunstoreJournal(StubRunstore(answer)).record_notice("warning", {"code": "step_near_limit"}) is None


def test_an_error_the_runstore_raises_on_a_notice_propagates() -> None:
    raised = ValueError("'phase_upsert' is not a notice kind")
    with pytest.raises(ValueError) as caught:
        RunstoreJournal(StubRunstore(raised)).record_notice("phase_upsert", {})
    assert caught.value is raised
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_runstore_journal.py`
Expected: the 4 new tests FAIL with `AttributeError: 'RunstoreJournal' object has no attribute 'record_notice'`; the
others pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/adapters/runstore_journal.py`:

Replace line 1 `from typing import Protocol` with:

```python
from collections.abc import Mapping
from typing import Protocol
```

Add `RecordNotice,` to the `unlit.modules.runstore.contract` import, between `RecordAttempt,` and `RecordPhase,`.

Add to `_Runstore`, after `record_attempt`:

```python

    def record_notice(self, cmd: RecordNotice) -> RecordRowResult: ...
```

Replace the class docstring with:

```python
    """`StepJournal`, `CheckpointJournal`, `PhaseJournal` and `Notices` over the run store: each write is a `runstore`
    command. Every write but a notice raises the store's refusal; a notice ignores a refusal."""
```

Add after `record_attempt` (before `def _settle`):

```python
    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, object],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record a notice of `kind` with `payload` and the given coordinates in the run this process holds. A refusal
        (the store busy after its retries, or no run held) is ignored; any error the store raises propagates."""
        self._runstore.record_notice(
            RecordNotice(kind, payload, story_id=story_id, card_id=card_id, phase=phase, attempt=attempt)
        )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_runstore_journal.py`
Expected: all pass.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/adapters/runstore_journal.py tests/modules/workflow/adapters/test_runstore_journal.py
git commit -m "feat(workflow): the run journal records a notice and ignores a refusal of it"
```

(If Task 1 was not committed because of `dead-code`, add its two files to this commit only if `xarch check --strict`
is now clean; otherwise keep them for Task 4.)

---

### Task 3: The scripted agent's `Exits` takes a duration

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (`Exits` at lines 82–87, `play` docstring lines 141–142, `_ended` line 229)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (after
  `test_an_exiting_launch_prints_its_output_and_writes_no_result`, about line 167)

**Interfaces:**
- Consumes: nothing new.
- Produces: `Exits(code: int, output: str, duration: float = 0.0)`; its outcome is
  `Outcome(argv, code, False, duration, stdout_path)`. Task 4 uses `Exits(0, "", 1500.0)`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/harness/application/test_scripted_agent.py`, after
`test_an_exiting_launch_prints_its_output_and_writes_no_result`, add:

```python
def test_an_exiting_launch_answers_its_duration() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [Exits(0, "", 1500.0)]}).play(argv, CWD, LOG)

    assert (outcome, result.exists()) == (Outcome(argv, 0, False, 1500.0, LOG), False)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py::test_an_exiting_launch_answers_its_duration`
Expected: FAIL with `TypeError: Exits.__init__() takes 3 positional arguments but 4 were given`.

- [ ] **Step 3: Write the implementation**

In `tests/fakes/scripted_agent.py`, replace the `Exits` class with:

```python
@dataclass(frozen=True)
class Exits:
    """Write no result file, append `output` to `stdout_path` (its folders made), and exit `code` after `duration`
    seconds."""

    code: int
    output: str
    duration: float = 0.0
```

In the `play` docstring, replace

```
`Exits` writes no result file, appends its
        `output` to `stdout_path` (its folders made) and answers `Outcome(argv, code, False, 0.0, stdout_path)`.
```

with

```
`Exits` writes no result file, appends its
        `output` to `stdout_path` (its folders made) and answers `Outcome(argv, code, False, duration, stdout_path)`.
```

In `_ended`, replace the last line

```python
    return Outcome(argv, played.code, False, 0.0, stdout_path)
```

with

```python
    return Outcome(argv, played.code, False, played.duration, stdout_path)
```

- [ ] **Step 4: Run the file to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: all pass (the existing `Exits(1, ...)` test still answers `0.0`).

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "test(fakes): a scripted exit answers how long it ran"
```

---

### Task 4: The `Notices` port, the runner flags near-limit attempts, and the wiring

**Files:**
- Create: `unlit/modules/workflow/application/ports/notices.py`
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (imports lines 23–36, class docstring lines
  55–59, `__init__` lines 61–87, `run` docstring lines 89–119, `_attempt` lines 252–262, new helper after `_judge`)
- Modify: `unlit/bootstrap/app.py:639-643` (`agent_runner` in `_workflow`)
- Modify: `unlit/bootstrap/ports.py:126-128` (`WorkflowPorts` docstring only)
- Modify: `tests/modules/workflow/application/wired.py:254-257` (`agent_runner` in `walk_service`)
- Test: `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Consumes: `NEAR_LIMIT_SHARE`, `near_limit_warning` (Task 1); `RunstoreJournal.record_notice` (Task 2);
  `Exits(code, output, duration)` (Task 3); `ProcessEnd.timed_out: bool`, `ProcessEnd.duration: float`
  (`unlit/modules/workflow/domain/dispatch.py:121`); `Dispatch.timeout: float` (always `> 0`).
- Produces: `class Notices(Protocol)` with
  `record_notice(self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None, card_id: str | None = None,
  phase: str | None = None, attempt: int | None = None) -> None` (cards 8.2 and 9.3 use it; the signature is fixed);
  `AgentRunnerService.__init__(..., notices: Notices, ...)`, required keyword.

- [ ] **Step 1: Check where the port goes**

Run: `uv run xarch where unlit/modules/workflow/application/ports/notices.py`
Expected: `part: application/ports/ in module 'workflow'`. It names `tests/modules/workflow/application/ports/test_notices.py`
as its test, but no sibling port has one and the folder does not exist; only create it if `xarch check --strict` asks.

- [ ] **Step 2: Write the failing runner tests**

In `tests/modules/workflow/application/services/test_agent_runner.py`:

Add this import, sorted between the `logic.limit_wait` and `ports.dispatch_files` imports:

```python
from unlit.modules.workflow.application.ports.notices import Notices
```

After `LIMIT_HIT = Exits(1, "You've hit your session limit\n")` (about line 175), add:

```python
LONG_SETTINGS = replace(SETTINGS_AT, harness_timeout=1800.0)
NEAR_LIMIT_1 = "phase 'explore': attempt 1 ran 25.0 of 30.0 min (83% of its limit)"
NEAR_LIMIT_2 = "phase 'explore': attempt 2 ran 25.0 of 30.0 min (83% of its limit)"
```

After `exits_3_with_a_result` (about line 196), add:

```python
def runs_long(n: int, text: str = VALID) -> Acts:
    """Attempt `n` of `explore` writes `text` as its result, then exits 0 after 1500 seconds."""

    def write() -> None:
        result_at(n).write_text(text, encoding="utf-8")

    return Acts(write, Exits(0, "", 1500.0))


def near_limit(text: str, n: int, timeout: float = 1800.0) -> tuple[str, int, dict[str, object]]:
    return ("explore", n, {"code": "step_near_limit", "text": text, "duration": 1500.0, "timeout": timeout})
```

Change `a_wired_rig`: add the keyword `notices: Notices | None = None` after `source: Source | None = None`, and pass
`notices=ports.journal if notices is None else notices` to `AgentRunnerService`. The whole function becomes:

```python
def a_wired_rig(stack: ExitStack, plays: Sequence[Play] = (Garbles(VALID),), *, folders: Iterable[Path] = (),
                files: Mapping[Path, str] | None = None, settings: RunnerSettings = SETTINGS_AT, role: str = "explorer",
                clock: FakeClock | None = None, sleeper: FakeSleeper | None = None, stop: StopSignal | None = None,
                cancelled: Callable[[], bool] | None = None, source: Source | None = None,
                notices: Notices | None = None) -> WiredRig:
    w = wired(now=NOW, plays={"explore": plays}, sleeper=sleeper)
    ports = w.app.ports.workflow
    if source is not None:
        _recorded(w, source)
    place = stack.enter_context(running(w, RUN_ID))
    assert place.folder == RUN_AT
    for folder in folders:
        folder.mkdir(parents=True)
    for path, text in (files or {}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    clock = w.fakes.clock if clock is None else clock
    w.fakes.sleeper.clock = clock
    touched = Touched(ports.dispatch_files)
    agent = AgentRunnerService(roles=ports.roles, launcher=ports.launcher, journal=ports.journal,
                               attempts=AttemptService(touched), gates=GateEvaluationService(), clock=clock,
                               settings=settings, sleeper=w.fakes.sleeper, stop=StopSignal() if stop is None else stop,
                               recorded=ports.recorded, cancelled=cancelled,
                               notices=ports.journal if notices is None else notices)
    return WiredRig(agent, w, touched, ports.roles.load(role), clock)
```

After `_events` (about line 330), add:

```python
def notices_in(rig: WiredRig) -> list[tuple[str, int, dict[str, object]]]:
    return [(row.phase, row.attempt, row.payload) for row in _events(rig, "warning")]
```

Append at the end of the file:

```python
def test_an_attempt_that_used_most_of_its_limit_is_flagged_and_recorded(stack):
    rig = a_wired_rig(stack, (runs_long(1),), settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (result, rig.agent.warnings, notices_in(rig)) == (PRODUCED, [NEAR_LIMIT_1], [near_limit(NEAR_LIMIT_1, 1)])


def test_a_timed_out_attempt_is_not_flagged(stack):
    rig = a_wired_rig(stack, (TimesOut(1800.0),), settings=LONG_SETTINGS)

    outcome = ran_in(rig, explore(passing, retry=None))

    assert (outcome[0], [w for w in rig.agent.warnings if "of its limit" in w], notices_in(rig)) == (HE, [], [])


def test_a_refused_notice_does_not_fail_the_phase(stack):
    holding_no_run = wired(now=NOW).app.ports.workflow.journal
    rig = a_wired_rig(stack, (runs_long(1),), settings=LONG_SETTINGS, notices=holding_no_run)

    result = rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (result, rig.agent.warnings, phases_in(rig), notices_in(rig)) == (
        PRODUCED, [NEAR_LIMIT_1], [("explore", S), ("explore", "done")], [])


def test_each_long_attempt_is_flagged_by_itself(stack):
    rig = a_wired_rig(stack, (runs_long(1, INVALID), runs_long(2)), settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, attempts_in(rig), rig.agent.warnings, notices_in(rig)) == (
        PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)], [NEAR_LIMIT_1, NEAR_LIMIT_2],
        [near_limit(NEAR_LIMIT_1, 1), near_limit(NEAR_LIMIT_2, 2)])


def test_the_share_is_of_the_attempts_effective_timeout(stack):
    settings = replace(LONG_SETTINGS, harness_timeouts={"explore": 1600.0})
    rig = a_wired_rig(stack, (runs_long(1),), settings=settings)
    text = "phase 'explore': attempt 1 ran 25.0 of 26.7 min (94% of its limit)"

    rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (rig.agent.warnings, notices_in(rig)) == ([text], [near_limit(text, 1, 1600.0)])


def test_a_short_attempt_is_not_flagged(stack):
    rig = a_wired_rig(stack, settings=LONG_SETTINGS)

    rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (rig.agent.warnings, notices_in(rig)) == ([], [])
```

Notes for the engineer:
- `_events` already asserts that every picked row carries `STORY` and `CARD_ID`, so `notices_in` checks the story and
  card of every notice.
- `TimesOut(1800.0)` with `retry=None` is not redispatched: the one-shot redispatch skips timed-out calls.
- In `test_each_long_attempt_is_flagged_by_itself`, `explore(passing)` has `RETRY = Retry(2, ("schema_invalid",
  "gate_failed"))`, so the invalid first result is retried once.

- [ ] **Step 3: Run the runner tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.ports.notices'`.

- [ ] **Step 4: Create the port**

Create `unlit/modules/workflow/application/ports/notices.py`:

```python
from collections.abc import Mapping
from typing import Protocol


class Notices(Protocol):
    """Where notices about a run (warnings, limits, costs) are recorded."""

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, object],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record a notice of `kind` with `payload` and the given coordinates on the run this process holds. Never raises
        when the store refuses the write (busy after its retries, or no run held); any other error propagates."""
        ...
```

- [ ] **Step 5: Run the runner tests again**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: FAIL; every test that builds a rig fails with
`TypeError: AgentRunnerService.__init__() got an unexpected keyword argument 'notices'`.

- [ ] **Step 6: Implement the runner change**

In `unlit/modules/workflow/application/services/agent_runner.py`:

After the `limit_wait` import block (ends line 29), add:

```python
from unlit.modules.workflow.application.logic.near_limit import near_limit_warning
```

After `from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher` add:

```python
from unlit.modules.workflow.application.ports.notices import Notices
```

(keep the ports imports sorted: `agent_launcher`, `notices`, `phase_journal`, ...).

Replace the class docstring (lines 55–59) with:

```python
    """Runs one agent phase of a card to a terminal outcome.

    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch, every
    usage-limit wait, every attempt that ran near its limit and every reused or declined recorded attempt.
    """
```

In `__init__`, add the keyword `notices: Notices,` after `recorded: RecordedRuns,` (before `cancelled`), and
`self._notices = notices` after `self._recorded = recorded`.

In the `run` docstring, replace the paragraph

```
        Each brief carries `phase.instructions` and the engine notes of `phase.notes`; each attempt's timeout is the
        run's entry for the phase, else `phase.limit`, else the run's `harness_timeout`, else the default. A note name
        that is no engine note fails the phase as any other exception after `started` does.
```

with

```
        Each brief carries `phase.instructions` and the engine notes of `phase.notes`; each attempt's timeout is the
        run's entry for the phase, else `phase.limit`, else the run's `harness_timeout`, else the default. A note name
        that is no engine note fails the phase as any other exception after `started` does. A launched attempt that did
        not time out and ran at least `NEAR_LIMIT_SHARE` of its timeout, whatever its outcome, appends
        `near_limit_warning` to `warnings` and records a `warning` notice with the code `step_near_limit`, that text,
        its duration and its timeout, under the card's story and card, the phase and the attempt's number; a store that
        refuses the notice changes nothing else.
```

In `_attempt`, replace the end (lines 256–262)

```python
        self._record_attempt(
            phase.name,
            AttemptRecord(
                n, dispatch, verdict.status, end.exit_code, end.duration, prompt_path, dispatch.result_path, stdout_path
            ),
        )
        return n, verdict
```

with

```python
        self._record_attempt(
            phase.name,
            AttemptRecord(
                n, dispatch, verdict.status, end.exit_code, end.duration, prompt_path, dispatch.result_path, stdout_path
            ),
        )
        if not end.timed_out:
            self._flag_near_limit(phase.name, n, end.duration, dispatch.timeout)
        return n, verdict
```

After `_judge` (before `_check_cancelled`), add:

```python
    def _flag_near_limit(self, phase_name: str, n: int, duration: float, timeout: float) -> None:
        text = near_limit_warning(phase_name, n, duration, timeout)
        if text is None:
            return
        self.warnings.append(text)
        self._notices.record_notice(
            "warning",
            {"code": "step_near_limit", "text": text, "duration": duration, "timeout": timeout},
            story_id=self._settings.story_id,
            card_id=self._settings.card_id,
            phase=phase_name,
            attempt=n,
        )
```

The `run` docstring names `NEAR_LIMIT_SHARE` in backticks only; do not import it (ruff would flag it unused).

- [ ] **Step 7: Wire it in bootstrap**

In `unlit/bootstrap/app.py`, `_workflow`'s `agent_runner` (lines 639–643) becomes:

```python
    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates, clock=clock,
            settings=settings, sleeper=sleeper, stop=stop, recorded=ports.recorded, notices=ports.journal,
            cancelled=ThreadBridge.cancelled,
        )
```

In `unlit/bootstrap/ports.py`, the `WorkflowPorts` docstring (lines 127–128) becomes:

```python
    """The adapters the workflow module's services run on, one object each: the very objects they hold. `journal` is
    the one object that serves as the phase, step and checkpoint journal and as `Notices`."""
```

- [ ] **Step 8: Wire it in the test wiring**

In `tests/modules/workflow/application/wired.py`, `walk_service`'s `agent_runner` (lines 254–257) becomes:

```python
    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates,
            clock=fakes.clock, settings=settings, sleeper=fakes.sleeper, stop=stop, recorded=ports.recorded,
            notices=ports.journal,
        )
```

- [ ] **Step 9: Run the runner tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: all pass, the six new tests included.

- [ ] **Step 10: Run the tests that build the runner through the wiring, one file at a time**

These are every test file that uses `walk_service` or `no_wait_controller` from `wired.py` (found with
`grep -rlE "walk_service|no_wait_controller" tests --include=*.py`). Run each on its own:

```bash
timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_walk_service.py
timeout 600 uv run pytest -q tests/modules/workflow/application/test_ensure_worktree.py
timeout 600 uv run pytest -q tests/modules/workflow/application/test_merge_tip.py
timeout 600 uv run pytest -q tests/modules/workflow/application/test_refresh_repository.py
timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_declared.py
timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_subtask.py
timeout 600 uv run pytest -q tests/modules/workflow/application/test_wired.py
```

Expected: each passes. Also re-run the two files of Tasks 1 and 2:

```bash
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_near_limit.py
timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_runstore_journal.py
```

Expected: both pass. Do not run any folder or the whole suite.

- [ ] **Step 11: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If `xarch` asks for `tests/modules/workflow/application/ports/test_notices.py`, stop and report it
rather than adding a test that asserts how a port is called.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/workflow/application/ports/notices.py unlit/modules/workflow/application/services/agent_runner.py \
  unlit/bootstrap/app.py unlit/bootstrap/ports.py tests/modules/workflow/application/wired.py \
  tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): an attempt that used 80% of its limit is flagged"
```

(Add Task 1's files here too if they were held back for `dead-code`.)

---

## Self-review against the spec

- §2.1 rule and text → Task 1 (all three spec examples plus the over-limit case).
- §2.2 port, fixed signature → Task 4 Step 4.
- §2.3 adapter: sends `RecordNotice`, `Recorded`/`RecordRefused` return `None`, controller errors propagate, class
  docstring → Task 2.
- §2.4 runner: required `notices`, effective `dispatch.timeout`, every outcome, each attempt by itself, timed-out not
  flagged, adopted not launched (the flag lives in `_attempt`, which `adopt` never calls), refusal changes nothing,
  records unchanged, both docstrings → Task 4 Steps 2 and 6.
- §2.5 wiring: `app.py`, `ports.py` docstring, `wired.py` → Task 4 Steps 7–8.
- §3 error paths: just under (Task 1), past the timeout (Task 1), timed out (Task 4), refused (Task 2 and Task 4),
  a raised store error propagates (Task 2).
- §4.1–4.4 tests → Tasks 1, 2, 4 (Step 10 lists the seven wiring files). Deviations in 4.2 (`Exits` duration instead of
  `Ends(Outcome)`, the second app's journal instead of a hand-built `RunstoreJournal`) are explained above and kept to
  what `xarch` allows.
- §6 out of scope: `DEFAULT_TIMEOUT`, `timeout_for`, digests, `SCHEMA_VERSION`, gate phases untouched.
- Size: about 60 lines of code and 120 of tests, under 300.

---

## The spec

````markdown
# 4.3 workflow: an attempt that used most of its limit is flagged — design

## 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review), never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it. Run only the test files this spec names, plus `uv run ruff check`
and `uv run xarch check --strict`. The run's own verify step runs the full gate after review. The reviewer does not
run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

The test files to run are:

- `tests/modules/workflow/application/logic/test_near_limit.py`
- `tests/modules/workflow/application/services/test_agent_runner.py`
- `tests/modules/workflow/adapters/test_runstore_journal.py`
- the test files that build `AgentRunnerService` through `tests/modules/workflow/application/wired.py` (see 5.4),
  one file at a time.

## 1. What it delivers

An agent attempt that did not time out and ran for at least 80% of its timeout:

1. adds a warning to the runner's `warnings`, so the warning is in the subtask's report and in the run's;
2. records a `warning` notice on the run, with the attempt's story, card, phase and attempt number.

Inherited from the parent design,
`docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`:

- §4, lines 97–110: the rule, the warning text, the payload, "a timed-out attempt is not flagged", "any workflow's
  phase is flagged the same way", and "the built-in limit, the order of precedence and the workflow digests do not
  change".
- §12, lines 537–545: `warning` is a notice kind written through `RecordNotice`; a `warning` payload is
  `{"code", "text", ...}` and `step_near_limit` is one of its codes.

Inherited from the parent plan,
`docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`:

- Global Constraints, lines 20–42 (repeated in section 7 below), with `NEAR_LIMIT_SHARE = 0.8` verbatim (line 36).
- Task 4.3, lines 385–415: the files, the interfaces, the tests, the failure to expect, and the commit message.

## 2. Observable behaviour

### 2.1 The rule and the text

`unlit/modules/workflow/application/logic/near_limit.py` exports:

- `NEAR_LIMIT_SHARE = 0.8`.
- `near_limit_warning(phase: str, n: int, duration: float, timeout: float) -> str | None`.
  - It returns `None` when `duration < NEAR_LIMIT_SHARE * timeout`.
  - Otherwise it returns
    `phase '<phase>': attempt <n> ran <duration/60:.1f> of <timeout/60:.1f> min (<percent:.0f>% of its limit)`,
    where `percent = duration / timeout * 100`.
  - Examples: `("spec", 1, 1440.0, 1800.0)` gives
    `phase 'spec': attempt 1 ran 24.0 of 30.0 min (80% of its limit)`; `1439.0` of `1800.0` gives `None`;
    `1800.0` of `1800.0` gives `... ran 30.0 of 30.0 min (100% of its limit)`.
  - The function is pure: it reads no clock and does no I/O.

The parent design §4 (line 101) writes the percent as `<percent>%`. The plan (Task 4.3, line 398) fixes the format
as `<percent:.0f>`. This spec follows the plan.

### 2.2 The port

`unlit/modules/workflow/application/ports/notices.py` declares the Protocol `Notices` with one method:

```python
def record_notice(self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
                  card_id: str | None = None, phase: str | None = None, attempt: int | None = None) -> None: ...
```

Contract: the notice is recorded on the run the process holds. The method never raises when the store refuses the
write (the store is busy after its retries, or the process holds no run). Any other error propagates. Cards 8.2 and
9.3 use this port later, so its signature is fixed here.

### 2.3 The adapter

`RunstoreJournal` (`unlit/modules/workflow/adapters/runstore_journal.py`) implements `Notices`:

- `record_notice(...)` sends one
  `RecordNotice(kind, payload, story_id=..., card_id=..., phase=..., attempt=...)` to the runstore. The command is
  `unlit/modules/runstore/contract/commands.py:252`, made by card 1.1.
- `Recorded()` returns `None`.
- `RecordRefused` of any kind (`StoreBusyError`, `NoRunOpenError`) returns `None`. It does not raise `JournalBusy`
  or `EngineError`. This is unlike the other writes of `RunstoreJournal`, which go through `_settle`.
- An exception that the controller raises (`LeaseLostError`, or `ValueError` for a kind that is not a notice)
  propagates without change.
- The class docstring says that every write except a notice raises on a refusal, and that a notice ignores a
  refusal.

### 2.4 The runner

`AgentRunnerService.__init__` takes a new keyword argument, `notices: Notices`. It is required, with no default.

After each launched attempt of an agent phase, when the attempt ended with `end.timed_out` false:

- `near_limit_warning(phase.name, n, end.duration, dispatch.timeout)` is computed. `dispatch.timeout` is the
  attempt's effective timeout. The order of precedence of `timeout_for` does not change.
- When the result is not `None`:
  - the text is appended to `self.warnings`;
  - `notices.record_notice("warning", {"code": "step_near_limit", "text": <text>, "duration": end.duration,
    "timeout": dispatch.timeout}, story_id=settings.story_id, card_id=settings.card_id, phase=phase.name,
    attempt=n)` is called.
- This happens whatever the attempt's outcome is (`ok`, `schema_invalid`, `gate_failed`, a failed exit, a usage-limit
  hit). The flag depends only on how long the process ran. Each attempt is checked by itself, so a phase with
  two long attempts gets two warnings and two notices.
- An attempt with `end.timed_out` true is never flagged, even when its duration is at or above the share. It
  already fails as `harness_error` with `timed_out` (parent §4, line 107).
- A recorded attempt that is adopted from an earlier run is not launched, so it is not flagged.
- A store refusal of the notice does not change the phase's outcome, its result, its records or the warning in
  `self.warnings`.
- The phase's own records (`phase_upsert`, attempt rows) do not change.

The class docstring's list of what `warnings` collects gets "every attempt that ran near its limit". The `run()`
docstring says that an attempt that did not time out and ran at least `NEAR_LIMIT_SHARE` of its timeout adds the
near-limit warning and records a `step_near_limit` warning notice.

### 2.5 Wiring

- `unlit/bootstrap/app.py` (`_workflow`, about lines 639–645) passes `notices=ports.journal` to
  `AgentRunnerService`. The one `RunstoreJournal` serves every journal port.
- The `WorkflowPorts.journal` docstring (`unlit/bootstrap/ports.py`, about line 126) adds that the same object
  serves as `Notices`.
- `tests/modules/workflow/application/wired.py` (about line 255) also builds `AgentRunnerService`. It must pass
  `notices=ports.journal`. Without it, every test that walks through it fails with a `TypeError`. The card's file
  list does not name this file, but the change is needed.

## 3. Error paths

| Condition | Behaviour |
|---|---|
| `duration` just under the share (1439 of 1800 s) | no warning, no notice |
| `duration` above the timeout and not timed out (the process exited at the deadline) | flagged, percent above 100 |
| attempt timed out | no warning, no notice; the phase fails `harness_error` as before |
| the store refuses the notice (busy, no run held) | warning still in `warnings`; the phase goes on as if recorded |
| `LeaseLostError` from the store | propagates, like every other journal write |

## 4. Tests

The tests run real code and fake only the edges (parent plan Global Constraints, line 27). No `Fake*` class is
added.

### 4.1 `tests/modules/workflow/application/logic/test_near_limit.py` (new) — unit tier

This is the unit tier because the function is pure: no I/O and no clock. It follows the pattern of
`test_limit_wait.py`. One test function is parametrised with `pytest.param(..., id=...)`:

| id | phase, n, duration, timeout | expected |
|---|---|---|
| `80 percent flags` | `"spec", 1, 1440.0, 1800.0` | `"phase 'spec': attempt 1 ran 24.0 of 30.0 min (80% of its limit)"` |
| `just under does not` | `"spec", 1, 1439.0, 1800.0` | `None` |
| `the whole limit flags at 100` | `"task", 2, 1800.0, 1800.0` | `"phase 'task': attempt 2 ran 30.0 of 30.0 min (100% of its limit)"` |

Another test checks that `NEAR_LIMIT_SHARE == 0.8`.

Expected failure before the code exists: `ModuleNotFoundError: No module named
'unlit.modules.workflow.application.logic.near_limit'`.

### 4.2 `tests/modules/workflow/application/services/test_agent_runner.py` — integration tier

This is the integration tier because the tests use the real `wired` app, the real runstore in a hold
(`running(w, RUN_ID)`) and the real `RunstoreJournal`. Only the `claude` CLI (scripted plays), the clock and the
sleeper are faked. `a_wired_rig` gains a keyword `notices` that defaults to `ports.journal`, and it passes the value
on to `AgentRunnerService`. The settings use `replace(SETTINGS_AT, harness_timeout=1800.0)`.

- `test_an_attempt_that_used_most_of_its_limit_is_flagged_and_recorded`: the play is an `Acts` whose `effect` writes
  the valid result file itself (`Ends` writes nothing, so the effect must), with `then=Ends(...)` answering an outcome of exit 0, `timed_out=False` and `duration=1500.0`. The phase
  returns its result. `rig.agent.warnings` contains
  `"phase 'explore': attempt 1 ran 25.0 of 30.0 min (83% of its limit)"`. `_events(rig, "warning")` holds exactly
  one row, with `row.phase == "explore"`, `row.attempt == 1` and the story and card (`_events` asserts those), and
  the payload `{"code": "step_near_limit", "text": <the same text>, "duration": 1500.0, "timeout": 1800.0}`.
- `test_a_timed_out_attempt_is_not_flagged`: the play is `TimesOut(1800.0)`, with no retry left. The phase fails
  `harness_error` as before. No warning that contains `of its limit` is in `rig.agent.warnings`, and
  `_events(rig, "warning") == []`.
- `test_a_refused_notice_does_not_fail_the_phase`: the same 1500 s play. `notices` is a `RunstoreJournal` over the
  runstore controller of a second `wired(...)` app that holds no run, so the real controller answers
  `RecordRefused` (`NoRunOpenError`). The phase returns its result, the warning is in `rig.agent.warnings`, the
  phase is recorded `done`, and `_events(rig, "warning") == []`.

Expected failure before the code exists: a `ModuleNotFoundError` for `near_limit` from the import. After that
import exists, a `TypeError` for the unexpected keyword `notices`.

### 4.3 `tests/modules/workflow/adapters/test_runstore_journal.py` — unit tier

This is the unit tier because the adapter's mapping from a port call to a command and a result is tested against
the existing `StubRunstore`, which is not a `Fake*`. It gets a `record_notice(self, cmd)` method in the same style
as its other methods.

- `test_record_notice_sends_the_notice`: `record_notice("warning", {"code": "step_near_limit"}, story_id="223f9973",
  card_id="4957ac74", phase="spec", attempt=2)` sends exactly
  `[RecordNotice("warning", {"code": "step_near_limit"}, story_id="223f9973", card_id="4957ac74", phase="spec",
  attempt=2)]` and returns `None`.
- `test_a_refused_notice_is_not_raised`, parametrised over `RecordRefused("StoreBusyError", "busy")` and
  `RecordRefused("NoRunOpenError", "no run")`: `record_notice` returns `None` and raises nothing.

The plan must check the field order of `RecordNotice` and the field names of `RecordRefused` against
`unlit/modules/runstore/contract/` before it writes these literals.

### 4.4 Tests that change only because of the constructor

The tests that reach `AgentRunnerService` through `tests/modules/workflow/application/wired.py` get no new
assertions. The plan must name each test file that imports `wired.py`'s walk service (find them with `grep -rl`),
and run them one file at a time, never as a folder.

## 5. Files

- Create: `unlit/modules/workflow/application/logic/near_limit.py`,
  `unlit/modules/workflow/application/ports/notices.py`,
  `tests/modules/workflow/application/logic/test_near_limit.py`.
- Modify: `unlit/modules/workflow/application/services/agent_runner.py`,
  `unlit/modules/workflow/adapters/runstore_journal.py`, `unlit/bootstrap/app.py`, `unlit/bootstrap/ports.py`
  (docstring only), `tests/modules/workflow/application/wired.py` (constructor argument),
  `tests/modules/workflow/application/services/test_agent_runner.py`,
  `tests/modules/workflow/adapters/test_runstore_journal.py`.
- Before creating a file, run `uv run xarch where <path>`. `notices.py` is named by `agent_runner.py` in this
  card, which satisfies the `dead-code` guard. Sibling ports have no port tests of their own, so no
  `test_notices.py` is required unless `xarch check --strict` asks for one.
- Expected size: about 150 changed lines, under the 300-line limit.

## 6. Out of scope

- The built-in limit (`DEFAULT_TIMEOUT = 1800.0`, `unlit/modules/workflow/domain/dispatch.py:16`) stays. The
  order of precedence in `timeout_for` stays.
- No workflow digest changes. `SCHEMA_VERSION` stays 1.
- The README part "Time limits" is card 12.2.
- The other users of `Notices` are later cards: `mark_repaired` and `mark_not_repaired` (story 11), `governor_limit`
  (8.2), and `step_cost` (9.3).
- The `warning`, `governor_limit` and `step_cost` event kinds and `RecordNotice` already exist (card 1.1) and are
  not changed.
- Showing warnings in `unlit status` or `unlit watch` is not in this card. They show what the store holds.
- Gate (deterministic) phases are not checked. Parent §4 is about agent attempts only.

## 7. Global constraints (parent plan, lines 20–42)

- At most about 300 changed lines of code and tests. The card is green on its own.
- All three gates are green before the commit: `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`. This card's implement and review steps run only the named tests, ruff and xarch
  (section 0). The verify step runs the full gate.
- Run `uv run xarch where <path>` before creating a file. A new port must be named by another file of the app in
  the same card.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only. Each touched
  docstring is updated to the new contract.
- Tests fake only the edges. No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- `tests/scenario/` is not edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- When a test is renamed or removed, update every row of `docs/project/engine-test-map/` that names it. No rename
  is expected.
- No test asserts on the wall clock.
- `NEAR_LIMIT_SHARE = 0.8`.
- Commit message: `feat(workflow): an attempt that used 80% of its limit is flagged`.
````
<!-- task-pipeline: validated -->
