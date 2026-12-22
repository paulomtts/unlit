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
