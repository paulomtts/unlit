# 9.3 workflow: a step records its cost — design spec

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
