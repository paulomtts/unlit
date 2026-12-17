# M08 Run Ergonomics (re-cut) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Flag slow steps, let a resume change its bounds, stop a stuck story alone, wait out usage limits by default,
govern machine-wide how many agent steps and suites run at once, measure what a step costs, and re-apply board marks
that failed.

**Architecture:** A new module `unlit/modules/resources/` holds the governor: a ring file of load samples, a pure
control law replayed from it, and `flock` slot files. `workflow` claims a slot around each agent launch and each
suite through a port; `runstore` gains three event kinds for notices and costs; `runs` changes how a lane ends.

**Tech Stack:** Python 3.13, `flock` through `unlit/infra/file_lock.py`, `struct` and `zlib.crc32` for the ring,
`os.wait4`, SQLite (`runs.db`), `typer`, `pytest` with `pytest-xdist`, `xarch`.

**Spec:** `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`. Section numbers below are the
spec's.

## Global Constraints

- One task is one card. A card changes at most about 300 lines of code and tests; split it rather than exceed 500.
- Every card leaves all three gates green: `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`.
- Before creating or moving a file: `uv run xarch where <path>`. A new module needs its full skeleton
  (`closed-tree`); a port must be named by another file of the app in the same card (`dead-code`).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges: the `claude` CLI and other processes, `git`, the clock, sleeping, ids.
  `/proc` and `/sys` are files under `Settings.host_root`, written by the test into its sandbox. No `Fake*` class is
  added, and `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile` or `tmp_path` / the sandbox of `tests/fakes/edges.py`.
- A test renamed or removed: update every row of `docs/project/engine-test-map/` that names it, in the same card
  (`tests/architecture/test_map_rows_name_real_tests.py`).
- No test asserts on the wall clock; only `wait_until` (`tests/modules/runstore/wait.py`) waits on a deadline.
- The constants, verbatim from the spec: `NEAR_LIMIT_SHARE = 0.8`; `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0`,
  `MAX_LIMIT_WAITS = 5`, `UNKNOWN_RESET_RETRIES = 5`, `UNKNOWN_RESET_BACKOFF = 3600.0`; `SAMPLE_SECONDS = 15.0`,
  `RING_RECORDS = 240`, record of 64 bytes, `STALE_SECONDS = 120.0`, `MAX_AGE_SECONDS = 7200.0`,
  `FUTURE_SLACK_SECONDS = 60.0`; `FLOOR = 1`, `START_RAISE_RECORDS = 4`, `RAISE_RECORDS = 12`,
  `COOLDOWN_RECORDS = 20`, `CUT_PAUSE_RECORDS = 4`; `SLOT_POLL = 5.0`; reserve `max(1024, ram_mb // 10)`;
  `DEFAULT_COST_MB = {"agent": 1024, "gate": 2048}`, `COST_WINDOW = 50`, `COST_MINIMUM = 5`; `auto` caps 8 agents and
  4 gates; `gate_nice` default 10. The thresholds are the table of section 8.5.

## Review Focus

1. **A data folder on a file system without `flock`** (NFS): the claim must still grant, counted in-process, and say
   so once. Test in task 7.3 (`locks unavailable`).
2. **A machine file with a typo** (`gates_max = "two"`): the first step must fail naming the file and the key, not
   run ungoverned. Test in task 7.2 (`a broken machine file refuses the claim`).
3. **A wall clock set back an hour while steps wait**: the limit must hold, not raise early, and sampling must go
   on. Tests in tasks 6.3 and 7.3.
4. **A pause while a suite waits for a slot**: the run must park before that step, and the resume must run the step.
   Test in task 8.5.
5. **An `unlit status` while a claim is in flight**: the count may read one too many, never one too few, and status
   writes nothing. Test in task 7.1 (`a counting reader takes no slot`) and task 7.4.

## File Structure

```
unlit/modules/resources/                      new module (stories 5 to 7)
  domain/host.py sample.py limits.py errors.py
  application/logic/host_text.py ring_codec.py machine_config.py ceilings.py control_law.py step_cost.py
                    resources_view.py
  application/ports/host_reader.py sample_ring.py machine_file.py step_costs.py slot_files.py
  application/services/machine_service.py sampler_service.py governor_service.py
  application/controller.py
  adapters/folder_host_reader.py flock_sample_ring.py toml_machine_file.py runstore_step_costs.py
           flock_slot_files.py
  contract/commands.py results.py __init__.py
unlit/modules/workflow/                       stories 4, 8, 9
  application/logic/near_limit.py slot_wait.py step_cost.py
  application/ports/notices.py step_slots.py project_caps.py
  application/services/slot_wait.py           (agent_runner.py, step_runner.py, verify.py,
                                               suite_verdict_service.py, walk_service.py modified)
  adapters/resources_step_slots.py profile_project_caps.py
  domain/slots.py
unlit/modules/runstore/                       story 1: journal kinds, record_notice, step costs read
unlit/modules/runs/                           stories 2, 3, 11
  application/logic/resume_settings.py missing_marks.py
  application/services/mark_repair_service.py
unlit/modules/profile/                        task 8.7: three keys
unlit/kernel/usage.py                         task 9.1: ResourceUse
unlit/infra/child_processes.py                task 9.1: wait4
unlit/bootstrap/settings.py app.py            wiring; tests/fakes/edges.py: wired_app(governed=...)
unlit/cli/commands/resume.py run.py status.py
```

## How every task runs

Each task has the same five steps; the task text gives what is specific to it.

- [ ] **Step 1:** write the tests named under **Tests**, with the assertions given.
- [ ] **Step 2:** run them (`uv run pytest -q <the test files>`) and see them fail for the reason given under
  **Fails with**.
- [ ] **Step 3:** implement what **Interfaces: Produces** lists, in the files under **Files**; update each touched
  docstring so it states the new contract.
- [ ] **Step 4:** run the three gates; fix the code, not the check.
- [ ] **Step 5:** commit with the message under **Commit** and the trailers the card's branch needs.

## Stories and their edges

| # | Story | Tasks | Depends on |
|---|---|---|---|
| 1 | Run store: notices and step costs | 1.1, 1.2 | |
| 2 | Resume flags | 2.1 to 2.3 | |
| 3 | A stuck story stops alone | 3.1 to 3.3 | |
| 4 | Agent steps: the limit wait and the near-limit flag | 4.1 to 4.3 | 1 |
| 5 | Governor: the machine and its history | 5.1 to 5.4 | |
| 6 | Governor: the limit | 6.1 to 6.4 | 5, 1 |
| 7 | Governor: slots and claims | 7.1 to 7.4 | 6 |
| 8 | Steps hold slots | 8.1 to 8.8 | 7, 4 |
| 9 | Step cost and nice | 9.1 to 9.3 | 8 |
| 10 | `unlit status` shows the governor | 10.1 | 7 |
| 11 | Missed marks | 11.1 to 11.3 | 1, 3 |
| 12 | Documents | 12.1, 12.2 | all |

---

## Story 1: Run store: notices and step costs

### Task 1.1: A run records a notice

**Files:**
- Modify: `unlit/modules/runstore/domain/journal.py`, `adapters/db_run_store.py`, `adapters/db_run_holds.py`,
  `application/ports/run_holds.py`, `application/services/hold_service.py`, `application/controller.py`,
  `contract/commands.py`, `contract/__init__.py`
- Test: `tests/modules/runstore/adapters/test_db_run_store.py`, `tests/modules/runstore/application/test_record_row.py`,
  `tests/modules/runstore/application/test_watch.py`

**Interfaces:**
- Produces:
  - `EventKind` gains `"warning"`, `"governor_limit"`, `"step_cost"`; `NOTICE_KINDS: frozenset[str]` holds the three.
  - `DbRunStore.record_notice(kind: str, payload: Mapping[str, Any], *, story_id: str | None = None,
    card_id: str | None = None, phase: str | None = None, attempt: int | None = None) -> None`: one row of `events`
    in the writer's transaction, no journal line, no node row; a `kind` outside `NOTICE_KINDS` raises `ValueError`.
  - `RunHolds.record_notice(...)` with the same arguments, into the hold the calling context writes into.
  - `RecordNotice(kind, payload, story_id=None, card_id=None, phase=None, attempt=None)`;
    `RunstoreController.record_notice(cmd) -> RecordRowResult` (`Recorded()`, or `RecordRefused` for
    `StoreBusyError` and `NoRunOpenError`).

**Tests:**
- `test_a_notice_is_one_event_row_with_its_coordinates_and_no_node_row`: after `record_notice("warning",
  {"code": "x", "text": "t"}, story_id="s", card_id="c", phase="implement", attempt=2)` the newest event row has
  that kind, payload and coordinates, `source == "live"`, and the run's tree is unchanged.
- `test_a_kind_that_is_not_a_notice_is_refused`: `record_notice("run_upsert", {})` raises `ValueError`.
- `test_record_row.py`, rows `a notice is recorded` (`Recorded()`) and `a notice with no run held is refused`
  (`RecordRefused("NoRunOpenError", ...)`).
- `test_watch.py`, row `a notice is a line of the stream`: the line's `event` is `governor_limit`.

**Fails with:** `AttributeError: 'DbRunStore' object has no attribute 'record_notice'`.

**Commit:** `feat(runstore): a run records warning, governor_limit and step_cost events`

### Task 1.2: The newest step costs of the machine

**Files:**
- Create: `unlit/modules/runstore/adapters/db_step_costs_reader.py`,
  `application/ports/step_costs_reader.py`, `application/services/step_costs_service.py`
- Modify: `unlit/infra/sql/tables/events.py`, `unlit/modules/runstore/domain/published.py`,
  `application/controller.py`, `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
  `unlit/bootstrap/app.py`
- Test: `tests/modules/runstore/adapters/test_db_step_costs_reader.py`,
  `tests/modules/runstore/application/test_show_step_costs.py`, `tests/modules/runstore/adapters/test_runs_database.py`

**Interfaces:**
- Produces:
  - `EVENTS` gains `"CREATE INDEX IF NOT EXISTS events_kind_seq ON events (kind, seq)"`.
  - `StepCostEntry(kind: str, wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)` in `domain/published.py`.
  - `StepCostsReader.newest(kind: str, limit: int) -> list[Mapping[str, Any]]`: the payloads of the newest `limit`
    `step_cost` events whose payload's `class` is `kind`, of every run and project, newest first; `[]` with no file.
  - `ShowStepCosts(kind: str, limit: int = 50)`; `StepCostsShown(costs: tuple[StepCostEntry, ...])`,
    `StepCostsRefused(kind, message)`; `ShowStepCostsResult`; `RunstoreController.show_step_costs(cmd)`.
    The service drops a payload that lacks a field or holds a value that is not a positive number, and refuses a
    `limit` outside 1 to 500 with `ValueError`.

**Tests:** table of `test_show_step_costs.py`, ids `the newest of every run and project`, `another class is left
out`, `a payload that is not a cost is skipped`, `no database yet answers none`, `a busy store is refused`;
`test_the_events_have_an_index_by_kind` (the index is in `sqlite_master` after `open_db`, on a file made before it
too).

**Fails with:** `ImportError: cannot import name 'ShowStepCosts'`.

**Commit:** `feat(runstore): the newest step costs of a class, across runs and projects`

---

## Story 2: Resume flags

Spec section 5. The three tasks are tasks A3 and A4 of the plan of 2026-12-09, A3 cut in two.

### Task 2.1: The rules of a resume's bounds

**Files:**
- Create: `unlit/modules/runs/application/logic/resume_settings.py`
- Modify: `unlit/modules/runs/application/services/run_flags_service.py`, `unlit/modules/runs/contract/commands.py`
- Test: `tests/modules/runs/application/logic/test_resume_settings.py`,
  `tests/modules/runs/application/services/test_run_flags_service.py`, `tests/modules/runs/contract/test_commands.py`

**Interfaces:**
- Produces:
  - `with_resume_settings(run: Run, *, max_concurrent: int | None, max_limit_wait_hours: float | None) -> Run`:
    `run` itself when both are `None`, else a copy whose config holds the given ones.
  - `refuse_unbounded_run(run: Run, max_concurrent: int | None) -> None`: with a value, raises
    `RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one card")` for a
    `task` run, `... drives one story` for a run whose `config.story_id` is set.
  - `RunFlagsService.resume_bounds(max_concurrent: int | None, max_limit_wait_hours: float | None) -> None`: raises
    `RunFlagError("'--max-concurrent'", f"--max-concurrent must be at least 1, got {n}")` and
    `RunFlagError("'--max-limit-wait'", f"--max-limit-wait must be 0 or more, got {hours}")`.
  - `ResumeRun.max_concurrent: int | None = None`, `ResumeRun.max_limit_wait_hours: float | None = None`.

**Tests:** `test_no_value_given_answers_the_run_itself`;
`test_the_given_values_replace_the_recorded_ones_and_the_run_is_not_changed` (3 and 0.0 become 4 and 8.0, the
original keeps 3 and 0.0); `test_a_run_of_one_card_or_story_refuses_a_concurrency` (both texts);
`test_a_milestone_run_and_no_value_are_not_refused`; `test_resume_bounds` rows `zero stories`, `a negative wait`,
`both fine`.

**Fails with:** `ModuleNotFoundError: ...resume_settings`.

**Commit:** `feat(runs): the rules of a resume's concurrency and limit wait`

### Task 2.2: A resume carries the new bounds

**Files:**
- Modify: `unlit/modules/runs/application/controller.py`, `application/services/resume_service.py`,
  `milestone_run_service.py`, `milestone_preflight_service.py`
- Test: `tests/modules/runs/application/test_resume.py`,
  `tests/modules/runs/application/services/test_milestone_preflight_service.py`, `test_resume_service.py`

**Interfaces:**
- Consumes: task 2.1.
- Produces: `ResumeService.resume(..., max_concurrent: int | None = None, max_limit_wait_hours: float | None = None)`;
  `MilestoneRunService.run` and `MilestonePreflightService.preflight` take `resumed_max_concurrent: int | None = None`
  and `resumed_max_limit_wait_hours: float | None = None`, read only on a resume. The controller calls
  `resume_bounds` right after `resume_flags`; the service calls `refuse_unbounded_run` after
  `refuse_unresumable_workflow` and applies `with_resume_settings` before `resumed_run` on the `task` path; the
  preflight's resume branch applies it before it takes `max_concurrent` and builds `run_record`.

**Tests:** rows of `test_resume.py`: `--max-concurrent 4 on a milestone run recorded with 3` (the run row written at
the start holds `max_concurrent_stories == 4`); `--max-limit-wait 8 on a milestone run` and `on a card run`
(`max_limit_wait_hours == 8.0`); `a later resume with neither keeps both`; `zero stories is refused with nothing
located`; `a concurrency on a card run` and `on a story run` (`RunFlagRefused`, nothing held or written).
`test_a_resume_with_a_new_bound_plans_with_it` in the preflight's test.

**Fails with:** `TypeError: resume() got an unexpected keyword argument 'max_concurrent'`.

**Commit:** `feat(runs): a resume can replace the recorded concurrency and limit wait`

### Task 2.3: `unlit resume --max-concurrent` and `--max-limit-wait`

**Files:**
- Modify: `unlit/cli/commands/resume.py`
- Test: `tests/cli/commands/test_resume.py`

**Interfaces:**
- Produces: `--max-concurrent` (`int | None`, `metavar="<int>"`, `parser=whole_number`, help `How many stories run at
  once from here on, for a milestone run. Replaces the recorded value and is recorded; without it the run keeps the
  value it was started with.`) and `--max-limit-wait` (`float | None`, `min=0`, help `Hours a phase may wait for a
  harness usage limit to reset before it escalates. Replaces the recorded value and is recorded; without it the run
  keeps the value it was started with.`), both into `ResumeRun`.

**Tests:** `resume r1 --max-concurrent 4 --max-limit-wait 8` calls the controller with `ResumeRun("r1", Path("."),
max_concurrent=4, max_limit_wait_hours=8.0)`; with neither both are `None`; `--max-concurrent two` prints `Invalid
value for '--max-concurrent': 'two' is not a valid int.`; `--max-limit-wait -1` is a usage error; the help shows both.

**Fails with:** `No such option: --max-concurrent`.

**Commit:** `feat(cli): unlit resume takes --max-concurrent and --max-limit-wait`

---

## Story 3: A stuck story stops alone

Spec section 6.

### Task 3.1: The graph withholds only the dependents of a failed node

**Files:**
- Modify: `unlit/modules/runs/application/ports/graph_runner.py` (docstring),
  `unlit/modules/runs/adapters/grafo_graph_runner.py`
- Test: `tests/modules/runs/adapters/test_grafo_graph_runner.py`

**Interfaces:**
- Produces: `GraphRunner.run`: after a node raises an `Exception`, a node starts when every blocker answered, and
  never when one of its blockers, direct or not, raised or never started. `_Gates` keeps the set of failed and
  withheld node ids in place of `_failed`.

**Tests:** `test_after_an_error_no_node_that_has_not_started_starts` becomes
`test_after_an_error_a_node_that_does_not_depend_on_it_still_starts` (the unrelated node whose blocker answers after
the error runs and is in `succeeded`); `test_a_node_whose_blocker_raised_never_runs` gains a node two steps behind
the failed one; new `test_a_node_with_one_failed_and_one_answered_blocker_never_runs`.

**Fails with:** the renamed test: the unrelated node is not in `succeeded`.

**Commit:** `feat(runs): a failed node withholds only its dependents`

### Task 3.2: An escalating lane leaves the run's stop alone

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py`, `base_only_lane_service.py`,
  `supervise_service.py` (docstring only)
- Test: `tests/modules/runs/application/services/test_lane_service.py`, `test_base_only_lane_service.py`,
  `test_supervise_service.py`

**Interfaces:**
- Produces: no `stop.trigger` when a drive answers `escalated` or a base fails; the call stays in the
  `except Exception` path of `LaneService.run`.

**Tests:** `test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` becomes
`test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone` (`stop.triggered is False`);
`test_a_failed_base_escalates_the_story_at_base` also asserts the stop is not triggered;
`test_a_failed_base_escalates_at_base_and_triggers_the_stop` becomes `..._and_leaves_the_stop_alone`;
`test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` becomes
`test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending` (the other lane ends `done`);
`test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` stays: the stop is triggered.

**Fails with:** `assert stop.triggered is False`.

**Commit:** `feat(runs): a story that escalates stops alone`

### Task 3.3: The run ends when nothing can start, and a resume picks the stuck story up

**Files:**
- Test: `tests/modules/runs/application/test_run.py`, `tests/modules/runs/application/test_resume.py`

**Interfaces:**
- Consumes: tasks 3.1 and 3.2. No production code; if a test shows a path that keeps the run alive, fix it in the
  service that holds it and say so in the commit.

**Tests:** `test_a_stuck_story_stops_alone_and_the_run_ends_when_nothing_can_start`: board with stories A, B and C
blocked by A; the scripted agent escalates A's `implement` and passes B; the result's report has `status`
`escalated`, B `done`, C `pending`, A `escalated`, and the launcher's last launch belongs to B.
`test_a_resume_finishes_the_stuck_story_and_its_dependents`: `resume` of that run ends `done` with A, C and
Integrate run and B not launched again.

**Fails with:** passes only after 3.1 and 3.2; before them B ends `stopped`.

**Commit:** `test(runs): a stuck story stops alone, the run ends at once and resumes`

---

## Story 4: Agent steps: the limit wait and the near-limit flag

### Task 4.1: A limit with no reset time is retried hourly, five waits at most

**Files:**
- Modify: `unlit/modules/workflow/domain/dispatch.py`
- Test: `tests/modules/workflow/domain/test_dispatch.py`, `tests/modules/workflow/application/logic/test_limit_wait.py`,
  `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Produces: `MAX_LIMIT_WAITS = 5`, `UNKNOWN_RESET_RETRIES = 5`, `UNKNOWN_RESET_BACKOFF = 3600.0`. `limit_deadline`
  and `turn_allowance` are not edited.

**Tests:** the pins of the three constants; `test_limit_wait.py` rows `the sixth hit escalates` (`waits=6` gives
`(None, "...; the limit was still hit after 5 waits")`), `a hit with no reset waits an hour` (`now + 3600 s`),
`the sixth hit with no reset escalates`; `turn_allowance` for a cap of 5 is `5 * (18000.0 + 60.0)`; the rows of
`test_agent_runner.py` that count waits or sleep 900 s turn to the new values.

**Fails with:** `assert 6 == 5`.

**Commit:** `feat(workflow): a usage limit with no reset is retried hourly, five waits at most`

### Task 4.2: The limit wait defaults to five hours

**Files:**
- Modify: `unlit/modules/runs/domain/models.py`, `unlit/cli/commands/run.py` (the help of `--max-limit-wait`)
- Test: `tests/modules/runs/domain/test_models.py`, `test_settings.py`,
  `tests/modules/runs/application/logic/test_new_run_settings.py`, `tests/modules/runs/application/test_settle.py`,
  `tests/cli/commands/test_run.py`

**Interfaces:**
- Produces: `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0`. Help: `Hours a phase may wait for a harness usage limit to reset
  before it escalates; a wait does not use up an attempt. The default 5 waits up to five hours: to the stated reset,
  else an hour at a time. 0 never waits. Recorded in the run and kept on resume.` No service's own
  `max_limit_wait_hours: float = 0.0` parameter default is edited.

**Tests:** `RunConfig().max_limit_wait_hours == 5.0`, `RecordedSettings().max_limit_wait_hours == 5.0`;
`new_run_settings` with no flag gives 5.0 and with the flag 0 gives 0.0; `test_settle.py`: a settle with no flag
answers 5.0; a stored run payload that holds `0.0` loads as 0.0; the help pin.

**Fails with:** `assert 0.0 == 5.0`.

**Commit:** `feat(runs): the usage-limit wait defaults to five hours`

### Task 4.3: An attempt that used most of its limit is flagged

**Files:**
- Create: `unlit/modules/workflow/application/logic/near_limit.py`, `application/ports/notices.py`
- Modify: `unlit/modules/workflow/application/services/agent_runner.py`, `adapters/runstore_journal.py`,
  `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/application/logic/test_near_limit.py`,
  `tests/modules/workflow/application/services/test_agent_runner.py`,
  `tests/modules/workflow/adapters/test_runstore_journal.py`

**Interfaces:**
- Consumes: `RecordNotice` (1.1).
- Produces:
  - `NEAR_LIMIT_SHARE = 0.8`; `near_limit_warning(phase: str, n: int, duration: float, timeout: float) -> str | None`:
    `phase '<phase>': attempt <n> ran <duration/60:.1f> of <timeout/60:.1f> min (<percent:.0f>% of its limit)` when
    `duration >= NEAR_LIMIT_SHARE * timeout`, else `None`.
  - `Notices.record_notice(kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
    card_id: str | None = None, phase: str | None = None, attempt: int | None = None) -> None`: never raises for a
    refusal of the store; `RunstoreJournal` implements it.
  - `AgentRunnerService(..., notices: Notices)`: after an attempt that did not time out, the warning joins
    `warnings` and a `warning` notice is recorded with `{"code": "step_near_limit", "text", "duration", "timeout"}`.

**Tests:** table of `test_near_limit.py`: 1440 of 1800 s flags (`ran 24.0 of 30.0 min (80% of its limit)`), 1439 does
not, 1800 of 1800 flags at 100%; `test_an_attempt_that_used_most_of_its_limit_is_flagged_and_recorded` (the launcher
answers a duration of 1500 s; the warning is in `runner.warnings` and the run holds one `warning` event with the
attempt's coordinates); `test_a_timed_out_attempt_is_not_flagged`; `test_a_refused_notice_does_not_fail_the_phase`.

**Fails with:** `ModuleNotFoundError: ...near_limit`.

**Commit:** `feat(workflow): an attempt that used 80% of its limit is flagged`

---

## Story 5: Governor: the machine and its history

### Task 5.1: The module `resources` reads the machine's facts

**Files:**
- Create: the skeleton of `unlit/modules/resources/` with `domain/host.py`, `application/logic/host_text.py`,
  `application/ports/host_reader.py`, `application/services/machine_service.py`, `application/controller.py`,
  `adapters/folder_host_reader.py`, `contract/commands.py`, `contract/results.py`, `contract/__init__.py`
- Modify: `unlit/bootstrap/settings.py`, `unlit/bootstrap/app.py`, `tests/fakes/edges.py`
- Test: `tests/modules/resources/application/logic/test_host_text.py`,
  `tests/modules/resources/adapters/test_folder_host_reader.py`,
  `tests/modules/resources/application/test_show_resources.py` (with `wired.py` and `host_files.py` beside it), the
  test of `Settings.from_env`

**Interfaces:**
- Produces:
  - `Settings.resources: bool = True` (`False` when `UNLIT_RESOURCES` is `off`), `config_dir: Path | None = None`
    (`XDG_CONFIG_HOME/unlit`, else `HOME/.config/unlit`), `host_root: Path = Path("/")`,
    `temp_dir: Path = Path("/tmp")` (`TMPDIR` when set).
  - `wired_app(fakes=None, *, author="alice", governed: bool = False)`: `Settings(resources=governed,
    config_dir=SANDBOX / "config", host_root=SANDBOX / "host", ...)`; `App.resources: ResourcesController`.
  - `HostReader.read(path: str) -> str | None` (the text of the file at the absolute `path`, `None` when it cannot
    be read) and `names(folder: str) -> tuple[str, ...]` (sorted, `()` when it cannot be listed);
    `FolderHostReader(root: Path)` reads under `root`.
  - `HostFacts(cores: int, ram_mb: int, swap_mb: int, rotational: bool = False, temp_on_tmpfs: bool = False)`;
    `read_cores(online: str | None) -> int` (`"0-3,8-11"` is 8; unreadable is 4);
    `read_memory(meminfo: str | None) -> dict[str, int]` (kB by key).
  - `ShowResources()`; `ResourcesShown(view: dict[str, object])`, `ResourcesRefused(kind, message)`;
    `ShowResourcesResult`. With `resources` off the view is `{"mode": "off"}` and nothing is read; else it holds
    `"facts": {"cores", "ram_mb", "swap_mb", "rotational", "temp_on_tmpfs"}`.
  - `tests/modules/resources/application/host_files.py`: `write_host(root: Path, files: Mapping[str, str]) -> None`.

**Tests:** table of `test_host_text.py` for `read_cores` and `read_memory`; `test_a_file_under_the_root_is_read`,
`test_a_missing_file_is_none`, `test_a_folder_lists_its_names`; table of `test_show_resources.py`: `the governor off
shows only the mode`, `a machine of sixteen cores and 64 GiB`, `no proc at all gives the unknown machine` (4 cores,
8192 MB, 0 swap).

**Fails with:** `ModuleNotFoundError: No module named 'unlit.modules.resources'`.

**Commit:** `feat(resources): a module that reads the machine's cores, memory and swap`

### Task 5.2: The live load, the storage and the temp folder

**Files:**
- Modify: `unlit/modules/resources/domain/host.py`, `application/logic/host_text.py`,
  `application/services/machine_service.py`
- Test: `tests/modules/resources/application/logic/test_host_text.py`,
  `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Produces:
  - `HostLoad(load1: float | None, cpu_some10: float | None, mem_some10: float | None, mem_some60: float | None,
    mem_full10: float | None, io_some10: float | None, mem_available_mb: int | None, swap_used_mb: int | None)`,
    with `readable: bool` (any field set).
  - `read_load(loadavg, cpu, memory, io, meminfo: str | None) -> HostLoad`;
    `pressure(text: str | None, line: str, window: str) -> float | None` (`pressure(text, "some", "avg10")`);
    `is_rotational(flags: Mapping[str, str | None]) -> bool` (disk name to the text of its `rotational` file; `loop*`,
    `ram*`, `zram*`, `sr*` left out); `on_tmpfs(mounts: str | None, folder: str) -> bool` (longest mount point that
    holds `folder`).
  - `MachineService.load() -> HostLoad` (read at every call), `facts()` (read once) now fills `rotational` and
    `temp_on_tmpfs`; the view gains `"pressure"` (the load's fields).

**Tests:** table rows `a full machine`, `no pressure files falls back to loadavg and meminfo`, `a line with no avg10
is None`, `garbage is None`; `is_rotational`: `one spinning disk among SSDs`, `only loop devices`; `on_tmpfs`:
`/tmp on tmpfs`, `a longer mount wins`; `test_show_resources.py` row `the pressure is read at each call` (the files
change between two calls).

**Fails with:** `ImportError: cannot import name 'read_load'`.

**Commit:** `feat(resources): the live load, with a fallback when there is no pressure file`

### Task 5.3: The ring's record

**Files:**
- Create: `unlit/modules/resources/domain/sample.py`, `application/logic/ring_codec.py`
- Test: `tests/modules/resources/application/logic/test_ring_codec.py`

**Interfaces:**
- Produces:
  - `Sample(seq: int, at: float, load: HostLoad, agents_running: int, gates_running: int)` (`at` is Unix seconds);
    `RingRead(samples: tuple[Sample, ...], damaged: bool)` (samples in `seq` order).
  - `RING_RECORDS = 240`; `RECORD = struct.Struct("<HBBQdffffffIIHHII")` (64 bytes: magic `0x756C`, version 1, flags,
    seq, at, load1, cpu_some10, mem_some10, mem_some60, mem_full10, io_some10, mem_available_mb, swap_used_mb,
    agents_running, gates_running, reserved, CRC-32 of the first 60 bytes); a missing float is NaN, a missing
    integer `0xFFFFFFFF`.
  - `pack(sample: Sample) -> bytes`; `offset_of(seq: int) -> int`; `read_ring(data: bytes) -> RingRead`: an
    all-zero record is empty; a record that is neither empty nor valid at `offset_of(newest seq + 1)` is skipped;
    any other, or a `data` whose length is not `RING_RECORDS * 64`, sets `damaged` (empty `data` is an empty ring,
    not damage).

**Tests:** `test_a_sample_packs_to_64_bytes_and_reads_back`; `test_missing_values_read_back_as_none`;
`test_the_records_are_ordered_by_sequence_not_by_place` (seq 239, 240, 241 wrap); `test_a_torn_record_where_the_next
_write_goes_is_skipped`; `test_a_bad_record_elsewhere_is_damage`; `test_a_file_of_the_wrong_size_is_damage`;
`test_an_empty_file_is_an_empty_ring`.

**Fails with:** `ModuleNotFoundError: ...ring_codec`.

**Commit:** `feat(resources): the fixed record of the sample ring, with a checksum`

### Task 5.4: The ring file

**Files:**
- Create: `unlit/modules/resources/application/ports/sample_ring.py`, `adapters/flock_sample_ring.py`
- Test: `tests/modules/resources/adapters/test_flock_sample_ring.py` (with `ring_children.py` beside it for the
  bodies a forked child runs)

**Interfaces:**
- Consumes: `FlockFiles`, `read_ring`, `pack`, `offset_of`.
- Produces:
  - `SampleRing.read() -> RingRead` (no lock; a missing file is an empty ring);
    `SampleRing.append(next_sample: Callable[[Sample | None], Sample | None]) -> Sample | None`: takes the file's
    `flock` without waiting (`None` when another holds it), reads the ring, empties a damaged one, calls
    `next_sample` with the newest sample (or `None`), writes what it answers (a `None` answer writes nothing) at its
    offset, and releases.
  - `FlockSampleRing(path: Path, flocks: FlockFiles)`: the folder is created; the file is created at
    `RING_RECORDS * 64` zero bytes.

**Tests:** `test_an_appended_sample_is_read_back`; `test_the_241st_sample_overwrites_the_first`;
`test_a_writer_that_cannot_take_the_lock_writes_nothing` (a second descriptor holds the `flock`);
`test_a_second_process_appends_and_this_one_reads_it` (a child forked with `fork_session` appends seq 2);
`test_a_dead_writer_leaves_the_lock_free` (the child is killed while it holds the lock; `append` then succeeds);
`test_a_damaged_ring_is_emptied_by_the_next_writer`; `test_a_child_process_does_not_inherit_the_ring`.

**Fails with:** `ModuleNotFoundError: ...flock_sample_ring`.

**Commit:** `feat(resources): the sample ring, a flock-protected file one writer at a time`

---

## Story 6: Governor: the limit

### Task 6.1: The machine file and the ceilings

**Files:**
- Create: `unlit/modules/resources/domain/limits.py`, `domain/errors.py`, `application/logic/machine_config.py`,
  `application/logic/ceilings.py`, `application/ports/machine_file.py`, `adapters/toml_machine_file.py`
- Modify: `unlit/modules/resources/application/services/machine_service.py`, `application/controller.py`,
  `unlit/bootstrap/app.py`
- Test: `tests/modules/resources/application/logic/test_machine_config.py`, `test_ceilings.py`,
  `tests/modules/resources/adapters/test_toml_machine_file.py`,
  `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Produces:
  - `SlotKind = Literal["agent", "gate"]`; `MachineConfig(mode: Literal["adaptive", "fixed"] = "adaptive",
    agents_max: int | None = None, gates_max: int | None = None, gate_nice: int = 10)` (`None` is `auto`);
    `Ceilings(agent: int, gate: int)` with `of(kind) -> int`.
  - `read_machine_config(document: Mapping[str, object] | None) -> MachineConfig`, raising `MachineConfigError` with
    every `(key, message)`: `version` must be exactly 1; an unknown table or key is refused; `mode` is one of the
    two; `agents_max` and `gates_max` are an integer from 1 to 64 or `"auto"`; `gate_nice` an integer from 0 to 19.
  - `auto_ceilings(facts: HostFacts) -> Ceilings` and `ceilings(config, facts) -> Ceilings` (spec 8.2).
  - `MachineFile.document() -> Mapping[str, object] | None`, raising `MachineConfigError` for a file that is not TOML;
    `TomlMachineFile(folder: Path | None)` reads `config.toml` there (`None` folder or no file is `None`).
  - The view gains `"mode"` and `"ceilings": {"agent", "gate"}`; a broken file answers
    `ResourcesRefused("MachineConfigError", "<path>: resources.gates_max: must be an integer from 1 to 64 or \"auto\"")`.

**Tests:** table of `test_ceilings.py`: 16 cores and 64 GiB is (8, 4); 8 and 16 is (4, 2); 4 and 8 is (2, 1); 2 and 2
is (1, 1); 64 and 256 is (8, 4); tmpfs temp with 16 and 16 is gates 2; rotational with 16 and 64 is gates 2; an
explicit 12 wins over `auto`. Table of `test_machine_config.py`: `no file is the defaults`, `fixed with numbers`,
`a typo in gates_max`, `an unknown key`, `version 2`, `several problems come together`.

**Fails with:** `ModuleNotFoundError: ...machine_config`.

**Commit:** `feat(resources): the machine file and the ceilings it and the machine give`

### Task 6.2: The law: start, raise, hold

**Files:**
- Create: `unlit/modules/resources/application/logic/control_law.py`
- Modify: `unlit/modules/resources/domain/limits.py`
- Test: `tests/modules/resources/application/logic/test_control_law.py` (with `sample_rows.py` beside it:
  `calm(seq, at, running=...)`, `high(seq, at, signal=...)`, `plain(seq, at)`)

**Interfaces:**
- Produces:
  - `Costs(agent_mb: int, gate_mb: int)` with `of(kind)`;
    `LimitChange(seq: int, kind: SlotKind, old: int | None, new: int, reason: str, sample: Sample)`;
    `Reading(agent: int, gate: int, state: Literal["live", "stale", "empty", "damaged"],
    changes: tuple[LimitChange, ...], newest: Sample | None)` with `of(kind)`.
  - `read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading`.
    This task: the records that count (time filter, order by `seq`), the start at `FLOOR` with a change of reason
    `start` at the first record, `is_calm(sample, kind, facts, costs)`, the raise after `START_RAISE_RECORDS` calm
    records in a row (the first record counts) with the class full in one of them, never above the ceiling, the
    count starting again after a raise; the states `empty` (no record counts) and `stale` (the newest is older than `STALE_SECONDS`), which hold.
    A high record only ends the calm run here; task 6.3 makes it cut.

**Tests:** `test_an_empty_ring_is_the_floor_for_both_classes`; `test_the_first_record_starts_each_class_at_one`;
`test_four_calm_records_with_the_class_full_raise_it_by_one`; `test_calm_records_nobody_filled_raise_nothing`;
`test_a_record_that_is_neither_calm_nor_high_ends_the_calm_run`; `test_the_limit_never_passes_the_ceiling`;
`test_a_raise_needs_memory_for_one_more_step_at_its_cost`; `test_the_two_classes_are_raised_apart`;
`test_a_newest_record_older_than_two_minutes_is_stale_and_holds`;
`test_records_in_the_future_or_older_than_two_hours_do_not_count`;
`test_without_pressure_values_the_load_and_the_memory_decide`.

**Fails with:** `ModuleNotFoundError: ...control_law`.

**Commit:** `feat(resources): the control law starts at one and raises after a calm, full minute`

### Task 6.3: The law: cut, cooldown, breaks, damage

**Files:**
- Modify: `unlit/modules/resources/application/logic/control_law.py`
- Test: `tests/modules/resources/application/logic/test_control_law_cuts.py`

**Interfaces:**
- Produces, in `read_limits`: `high_reason(sample, earlier, kind, facts) -> str | None` (the table of spec 8.5, the
  first that holds in the order memory pressure, low memory, swapping, io pressure, cpu pressure, load); the cut to
  `max(FLOOR, min(limit, running) // 2)` with that reason; no raise for `COOLDOWN_RECORDS` and no cut for
  `CUT_PAUSE_RECORDS` after a cut; `RAISE_RECORDS` in place of `START_RAISE_RECORDS` once the class was cut in the
  window; a break (neighbours more than 120 s apart or out of time order) keeps the limit and starts the calm run
  again; `ring.damaged` gives `FLOOR` for both classes, the state `damaged` and one change of reason `ring damaged`
  per class whose limit was above the floor.

**Tests:** `test_memory_pressure_halves_what_ran_in_both_classes` (limit 4, running 4 gives 2; limit 8, running 2
gives 1); `test_cpu_and_io_pressure_cut_the_gates_and_leave_the_agents`; `test_a_cut_is_never_below_one`;
`test_no_second_cut_for_four_records` and `test_a_fifth_high_record_cuts_again`;
`test_no_raise_for_twenty_records_after_a_cut`; `test_after_a_cut_a_raise_needs_twelve_calm_records`;
`test_swap_that_grew_by_256_mb_over_four_records_cuts`; `test_low_memory_cuts`;
`test_a_gap_of_more_than_two_minutes_holds_the_limit_and_restarts_the_window`;
`test_a_clock_set_back_holds_the_limit_for_one_window`; `test_a_damaged_ring_is_the_floor_and_says_so`;
`test_the_same_ring_gives_the_same_reading_twice`.

**Fails with:** `test_memory_pressure_halves...`: the limit stays 4.

**Commit:** `feat(resources): the control law halves on pressure, cools down and holds over a break`

### Task 6.4: What a step of a class costs

**Files:**
- Create: `unlit/modules/resources/application/logic/step_cost.py`, `application/ports/step_costs.py`,
  `adapters/runstore_step_costs.py`
- Modify: `unlit/modules/resources/application/services/machine_service.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/resources/application/logic/test_step_cost.py`,
  `tests/modules/resources/adapters/test_runstore_step_costs.py`,
  `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Consumes: `ShowStepCosts`, `StepCostsShown`, `StepCostEntry` (1.2).
- Produces:
  - `StepUse(wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)` in `domain/limits.py`;
    `need_mb(use: StepUse) -> int` (`ceil(peak_rss_kb / 1024) * max(1, ceil(cpu_seconds / wall_seconds))`);
    `class_cost(uses: Sequence[StepUse], default: int) -> int` (the 90th percentile by nearest rank of the needs, or
    `default` with fewer than `COST_MINIMUM`); `DEFAULT_COST_MB`, `COST_WINDOW`, `COST_MINIMUM`.
  - `StepCosts.recent(kind: SlotKind) -> tuple[StepUse, ...]` (newest `COST_WINDOW`; `()` when the store refuses);
    `RunstoreStepCosts(runstore)`.
  - `MachineService.costs() -> Costs`; the view gains `"costs": {"agent_mb", "gate_mb"}`.

**Tests:** `need_mb`: 800 MB peak, 400 s CPU over 100 s wall is 3200; a CPU below the wall time keeps the peak.
`class_cost`: four measurements give the default; ten give the ninth smallest; table row `the costs come from the
recorded steps of every project` in `test_show_resources.py` (two runs of two repositories record `step_cost`
notices).

**Fails with:** `ModuleNotFoundError: ...step_cost`.

**Commit:** `feat(resources): the cost of a class is the 90th percentile of its measured steps`

---

## Story 7: Governor: slots and claims

### Task 7.1: The slot files

**Files:**
- Create: `unlit/modules/resources/application/ports/slot_files.py`, `adapters/flock_slot_files.py`
- Test: `tests/modules/resources/adapters/test_flock_slot_files.py` (with `slot_children.py` beside it)

**Interfaces:**
- Produces:
  - `SlotFiles.claim(kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]`:
    under the class's `gate.lock`, taken without waiting, counts the files `1 .. max(span, highest file)` others
    hold, calls `decide(running)`, and answers `(hold, running)` with a new positive `hold` when it said yes, else
    `(None, running)`; `(None, None)` when the gate lock is held elsewhere. No file stays held after a refusal.
  - `SlotFiles.release(hold: int) -> bool` (`False` for a hold it does not know);
    `running(kind, span) -> int` (probes without the gate lock, holds nothing afterwards);
    `held(kind) -> int` (this process's holds).
  - An `OSError` of a lock call other than "held" raises `SlotLocksUnavailable(text)` (`domain/errors.py`).
  - `FlockSlotFiles(folder: Path, flocks: FlockFiles)`: files `<folder>/<kind>/<n>.lock`; registers
    `os.register_at_fork(after_in_child=...)` once, which closes (never unlocks) every descriptor it holds and
    forgets its holds.

**Tests:** `test_a_claim_takes_the_lowest_free_file`; `test_the_count_is_the_files_others_hold`;
`test_a_refused_claim_keeps_no_file`; `test_a_release_frees_the_file_for_the_next_claim`;
`test_a_second_process_holds_a_slot_this_one_counts` (child by `fork_session`; with `decide = running < 1` this
process is refused); `test_a_dead_holder_frees_its_slot` (the child is killed with `SIGKILL`; the next claim is
granted); `test_a_forked_child_neither_keeps_nor_frees_its_parents_slot` (the parent claims, forks; while the child
lives the parent's slot counts once; after the parent releases, a claim is granted though the child still lives);
`test_a_started_program_does_not_inherit_a_slot` (a `Popen` child sleeps; release; the next claim is granted);
`test_a_gate_lock_held_elsewhere_means_try_again`; `test_a_counting_reader_takes_no_slot`;
`test_the_two_classes_do_not_share_files`.

**Fails with:** `ModuleNotFoundError: ...flock_slot_files`.

**Commit:** `feat(resources): slot files, counted by flock and freed by the kernel`

### Task 7.2: Claim and release, at the ceiling

**Files:**
- Create: `unlit/modules/resources/application/services/governor_service.py`
- Modify: `unlit/modules/resources/application/controller.py`, `contract/commands.py`, `contract/results.py`,
  `contract/__init__.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/resources/application/test_claim_slot.py`, `test_release_slot.py`

**Interfaces:**
- Produces:
  - `ClaimSlot(kind: SlotKind, ceiling: int | None = None)`;
    `SlotGranted(hold: int, changes: tuple[LimitChanged, ...] = ())`,
    `SlotWithheld(limit: int, running: int, reason: str, changes: tuple[LimitChanged, ...] = ())`,
    `SlotRefused(kind: str, message: str)`; `ClaimSlotResult`.
    `LimitChanged(kind: str, old: int | None, new: int, reason: str, inputs: dict[str, object])`.
  - `ReleaseSlot(hold: int)`; `SlotReleased()`, `SlotUnknown(hold)`; `ReleaseSlotResult`.
  - `GovernorService.claim(kind, ceiling)` and `release(hold)`. This task: with `resources` off, `SlotGranted(0)`
    and nothing touched (`release(0)` is `SlotReleased`); in `fixed` mode the limit is the machine's ceiling of the
    class; a claim is granted when `running < limit` and `slots.held(kind) < ceiling` (when one is given); reasons
    of a withheld claim: `limit`, `project ceiling`, `busy` (the gate lock was held; `running` is then -1). A
    broken machine file answers `SlotRefused("MachineConfigError", ...)`. Task 7.3 adds `adaptive`.

**Tests:** table of `test_claim_slot.py`, with `[resources] mode = "fixed"` written to the sandbox's `config.toml`:
`the governor off grants without a file`, `the first claim is granted`, `a claim at the machine's ceiling is
withheld` (`gates_max = 1`: `SlotWithheld(1, 1, "limit")`), `a release lets the next claim through`, `a project
ceiling counts this process's own slots` (`gates_max = 4`, `ceiling=1`: `SlotWithheld(4, 1, "project ceiling")`),
`the two classes are counted apart`, `a broken machine file refuses the claim`. Table of `test_release_slot.py`:
`a held slot is released`, `an unknown hold`, `the hold of the governor off`.

**Fails with:** `ImportError: cannot import name 'ClaimSlot'`.

**Commit:** `feat(resources): a step claims and releases a slot, machine-wide`

### Task 7.3: The adaptive claim

**Files:**
- Create: `unlit/modules/resources/application/services/sampler_service.py`
- Modify: `unlit/modules/resources/application/services/governor_service.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/resources/application/test_claim_slot_adaptive.py`

**Interfaces:**
- Consumes: `SampleRing`, `read_limits`, `MachineService`, `SlotFiles`, `Clock`.
- Produces:
  - `SamplerService.refresh() -> RingRead`: reads the ring; when its newest sample is `SAMPLE_SECONDS` old or older,
    or newer than now, appends one (`seq + 1`, the clock's time, `MachineService.load()`, the two `running` counts);
    answers the ring as it then reads. With no readable load it appends nothing.
  - `GovernorService`, in `adaptive` mode: `refresh()` at every claim and every release; the limit is
    `read_limits(...).of(kind)`; the admission check (spec 8.5); a load that is not readable gives the ceiling with
    the reason `no load reading`; `SlotLocksUnavailable` gives a grant counted in this process against the ceiling
    and, once, a change with the reason `locks unavailable: <error>`; `changes` holds every `LimitChange` of the
    reading whose `seq` is above the last this service reported, as `LimitChanged` with the inputs of spec 9.3.
    Reasons of a withheld claim: `limit`, `memory`, `project ceiling`, `busy`.

**Tests** (each writes the sandbox's host files, advances the fake clock by 15 s and claims again, as a waiting step
does): `test_the_first_step_of_a_class_starts_at_once_and_the_second_waits`;
`test_a_calm_minute_with_the_class_full_lets_the_second_step_start` (after four samples the claim is granted and its
`changes` hold `1 -> 2`, reason `calm`); `test_memory_pressure_halves_the_limit_and_names_the_reason`;
`test_a_running_step_is_never_asked_to_stop` (limit below running: the holds stay, new claims are withheld);
`test_a_ring_gone_stale_holds_until_the_claim_samples`; `test_a_clock_set_back_keeps_sampling_and_does_not_raise`;
`test_a_damaged_ring_falls_to_the_floor_and_heals`; `test_low_memory_withholds_a_second_step_at_any_limit`;
`test_a_machine_with_no_proc_runs_at_the_ceiling`; `test_every_change_is_reported_once`;
`test_two_samples_are_never_less_than_fifteen_seconds_apart`;
`test_a_folder_that_cannot_be_locked_counts_in_this_process_and_says_so_once` (the slots folder is replaced by a
file, so every lock call raises `OSError`).

**Fails with:** `test_the_first_step...`: the second claim is granted (no adaptive limit yet).

**Commit:** `feat(resources): the adaptive limit, sampled at the gate and replayed from the ring`

### Task 7.4: What `ShowResources` shows

**Files:**
- Create: `unlit/modules/resources/application/logic/resources_view.py`
- Modify: `unlit/modules/resources/application/services/governor_service.py`, `application/controller.py`
- Test: `tests/modules/resources/application/logic/test_resources_view.py`,
  `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Produces: `resources_view(mode, reading, running, ceilings, costs, load, facts) -> dict[str, object]` with the keys
  `mode`, `state` (`live`, `stale`, `empty`, `damaged`, `fixed`), `sampled_at` (ISO text or `None`), `limits`,
  `running`, `ceilings` (each `{"agent", "gate"}`), `costs`, `pressure`, `facts`. `GovernorService.view()` reads the
  ring and counts the slots; it appends no sample and takes no slot.

**Tests:** `test_show_resources.py` rows `two gates held of a limit of two`, `a stale ring says so`, `fixed mode
shows the ceilings as the limits`; `test_showing_writes_no_sample_and_holds_no_slot` (the ring's bytes and the slot
count are the same before and after).

**Fails with:** `KeyError: 'limits'`.

**Commit:** `feat(resources): the governor's live numbers as one view`

---

## Story 8: Steps hold slots

### Task 8.1: The steps' port to the governor

**Files:**
- Create: `unlit/modules/workflow/domain/slots.py`, `application/ports/step_slots.py`,
  `adapters/resources_step_slots.py`
- Modify: `unlit/modules/workflow/domain/errors.py`
- Test: `tests/modules/workflow/adapters/test_resources_step_slots.py`, `tests/modules/workflow/domain/test_slots.py`

**Interfaces:**
- Consumes: `ClaimSlot`, `ReleaseSlot` and their results (7.2).
- Produces:
  - `Seat(story_id: str | None, card_id: str | None, phase: str | None, attempt: int | None = None)`;
    `SlotAnswer(hold: int | None, limit: int, running: int, reason: str, changes: tuple[Mapping[str, object], ...])`
    with `granted: bool`; `StepCaps(agents_max: int | None = None, gates_max: int | None = None,
    gate_nice: int | None = None)`.
  - `StepSlots.claim(kind: str, ceiling: int | None) -> SlotAnswer` (raises `SlotsRefused` for `SlotRefused`),
    `release(hold: int) -> None`; `ResourcesStepSlots(resources)`. Each change is the `governor_limit` payload:
    `{"class", "old", "new", "reason", "inputs"}`.
  - `SlotWaitInterrupted(LimitWaitInterrupted)`; `SlotsRefused(EngineError)`.

**Tests:** table over a stub of the controller: `a grant`, `a withheld claim keeps its numbers and reason`, `the
changes become payloads`, `a refusal is raised with the file and the key`, `a release is passed on`.

**Fails with:** `ModuleNotFoundError: ...resources_step_slots`.

**Commit:** `feat(workflow): a port through which a step claims a slot`

### Task 8.2: Waiting for a slot

**Files:**
- Create: `unlit/modules/workflow/application/logic/slot_wait.py`, `application/services/slot_wait.py`
- Modify: `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/application/logic/test_slot_wait.py`,
  `tests/modules/workflow/application/services/test_slot_wait.py`

**Interfaces:**
- Consumes: `StepSlots` (8.1), `Notices` (4.3), `Sleeper`, `StopCheck`.
- Produces:
  - `SLOT_POLL = 5.0`; `SLOT_INTERRUPTED_DETAIL = "slot wait interrupted by a stop request"`;
    `slot_waiting_detail(kind: str, answer: SlotAnswer) -> str`:
    `waiting for a <kind> slot: <running> running, limit <limit> (<reason>)`.
  - `SlotWaitService(slots: StepSlots, notices: Notices, sleeper: Sleeper)` with
    `holding(kind: str, seat: Seat, *, ceiling: int | None, stop: StopCheck | None,
    waiting: Callable[[str | None], None]) -> ContextManager[None]`: claims; records each change as a
    `governor_limit` notice at the seat; while withheld, calls `waiting(detail)` when the detail is new, asks `stop`
    (when given) before each sleep of `SLOT_POLL` and, on a stop, calls `waiting(SLOT_INTERRUPTED_DETAIL)` and raises
    `SlotWaitInterrupted(seat.phase)`; once granted after a wait calls `waiting(None)`; releases on every exit of
    the block. A hold of 0 is not released.

**Tests** (the real `resources` module through the governed wiring; a slot is made busy by a claim the test itself
makes through `App.resources`, never by a stand-in):
`test_a_free_slot_is_held_for_the_block_and_given_back` (inside the block `ShowResources` counts 1, after it 0);
`test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises` (adaptive wiring, calm host files, the only
slot of the class held by the test: the fake sleeper's `sleeps` are nine times `5.0`, since the fourth sample,
written 45 s after the first, raises the limit; then the block runs; `waiting` got the detail `waiting for a gate slot: 1 running, limit 1 (limit)`, then `None`);
`test_each_limit_change_is_recorded_on_the_run` (the same run holds `governor_limit` events `null -> 1` (`start`)
and `1 -> 2` (`calm`) at the seat); `test_a_stop_ends_the_wait` (`mode = "fixed"`, ceiling 1, a stop already asked:
`waiting` got the detail, then `SLOT_INTERRUPTED_DETAIL`; `SlotWaitInterrupted` is raised; nothing slept);
`test_the_block_raising_still_gives_the_slot_back`; `test_with_the_governor_off_nothing_is_claimed_or_slept`.

**Fails with:** `ModuleNotFoundError: ...services.slot_wait`.

**Commit:** `feat(workflow): a step waits for its slot, says so and ends the wait on a stop`

### Task 8.3: An agent launch holds an `agent` slot

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py`, `unlit/modules/workflow/domain/dispatch.py`
  (`RunnerSettings.agents_max: int | None = None`), `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Consumes: `SlotWaitService.holding` (8.2).
- Produces: `AgentRunnerService(..., slots: SlotWaitService)`: `_attempt` wraps only `self._launcher.launch(...)` in
  `holding("agent", Seat(story, card, phase, n), ceiling=settings.agents_max, stop=self._stop, waiting=...)`, where
  `waiting` records the phase `started` with the detail given. `SlotWaitInterrupted` propagates as
  `LimitWaitInterrupted` does (it is one).

**Tests:** `test_a_launch_holds_an_agent_slot_and_gives_it_back` (the scripted agent's `Acts` effect asks
`ShowResources` during the launch: 1 agent running; after the phase: 0);
`test_a_withheld_launch_waits_and_the_phase_says_so` (the test holds the only agent slot, adaptive wiring: the
phase's recorded details are the waiting detail, then `None`, and the launch follows the raise to 2);
`test_a_stop_during_the_slot_wait_parks_the_phase` (`LimitWaitInterrupted` is raised, nothing launched);
`test_a_usage_limit_wait_holds_no_slot` (`mode = "fixed"`, `agents_max = 1`: the first attempt hits a usage limit,
and the attempt after the wait launches with no slot-waiting detail ever recorded, which it could not if the first
had kept the slot); `test_a_failed_launch_gives_the_slot_back`.

**Fails with:** `TypeError: AgentRunnerService.__init__() got an unexpected keyword argument 'slots'`.

**Commit:** `feat(workflow): an agent launch holds an agent slot`

### Task 8.4: A step can be heavy

**Files:**
- Modify: `unlit/modules/workflow/domain/declaration.py`, `domain/phases.py`,
  `application/logic/read_phase.py`, `application/services/declared_workflows_service.py`
- Test: `tests/modules/workflow/application/logic/test_read_phase.py`,
  `tests/modules/workflow/application/services/test_declared_workflows_service.py`, `test_declared_digest.py`

**Interfaces:**
- Produces: `StepEntry.heavy: bool = False`; `Step.heavy: bool = False`, not part of `Workflow.digest`;
  `read_phase` sets it from the entry; the registry's `run_suite` and `run_commands` are `heavy=True`.

**Tests:** `test_a_step_of_a_heavy_entry_is_heavy`; `test_verify_and_a_command_step_are_heavy_and_no_other_step_is`
(over the bundled `task`, `integrate` and a declared flow with a command step); the digest pins of
`test_declared_digest.py` stay as they are.

**Fails with:** `AttributeError: 'Step' object has no attribute 'heavy'`.

**Commit:** `feat(workflow): the suite steps are marked heavy`

### Task 8.5: A heavy step holds a `gate` slot

**Files:**
- Modify: `unlit/modules/workflow/application/services/step_runner.py`, `walk_service.py`,
  `unlit/modules/workflow/domain/step_run.py` (`StepSettings.gates_max: int | None = None`),
  `unlit/modules/workflow/adapters/workflow_compiler.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/application/services/test_step_runner.py`,
  `tests/modules/workflow/adapters/test_workflow_compiler.py`, `tests/modules/workflow/application/test_walk_task.py`

**Interfaces:**
- Produces: `StepRunnerService(..., slots: SlotWaitService, stop: StopCheck | None = None)`: for a `heavy` phase,
  `phase.run(**kwargs)` runs inside `holding("gate", Seat(story, card, phase.name), ceiling=settings.gates_max,
  stop=stop, waiting=...)`, `waiting` recording the phase `started` with the detail; `SlotWaitInterrupted`
  propagates with nothing more recorded. The step factory of `bootstrap` takes the walk's stop. `step_phase` of the
  compiler catches `SlotWaitInterrupted` and queues the same turn again, as `agent_phase` does for
  `LimitWaitInterrupted`.

**Tests:** `test_a_heavy_step_takes_a_gate_slot_and_gives_it_back` (after the step the file
`governor/slots/gate/1.lock` exists in the sandbox's data folder and `ShowResources` counts 0 gates);
`test_a_light_step_takes_none` (no `gate` folder exists); `test_a_withheld_suite_waits_and_the_phase_says_so` (the
test holds the only gate slot, adaptive wiring: the phase's recorded details are the waiting detail, then `None`,
and the command runs after the raise to 2); `test_a_stop_during_the_wait_records_the_interruption_and_raises`;
`test_a_step_whose_slot_wait_was_interrupted_is_queued_again`; `test_walk_task.py` row `a pause while verify waits
for a slot parks before verify, and the resume runs it`.

**Fails with:** `TypeError: StepRunnerService.__init__() got an unexpected keyword argument 'slots'`.

**Commit:** `feat(workflow): a suite holds a gate slot, and a pause ends its wait`

### Task 8.6: The verifications outside a walk hold a `gate` slot

**Files:**
- Modify: `unlit/modules/workflow/application/services/suite_verdict_service.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/application/test_verify_suite.py`

**Interfaces:**
- Produces: `SuiteVerdictService(..., slots: SlotWaitService)`: `verdict` runs the suite inside
  `holding("gate", Seat(None, None, None), ceiling=None, stop=None, waiting=lambda detail: None)`.

**Tests:** rows `the suite takes a gate slot and gives it back` (the file `governor/slots/gate/1.lock` exists
afterwards, 0 gates running), `a red suite gives the slot back`, `a suite that finds the slots full waits for the
limit to rise` (the test holds the only gate slot, adaptive wiring: nine sleeps of 5 s, then the suite runs).

**Fails with:** the first row: no slot file exists.

**Commit:** `feat(workflow): the base and the integrated branch are verified under a gate slot`

### Task 8.7: The profile's `[resources]` keys

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py`, `domain/published.py`, `application/logic/read_profile.py`
- Test: `tests/modules/profile/domain/test_settings.py`, `test_published.py`,
  `tests/modules/profile/application/logic/test_read_profile.py`, `tests/modules/profile/application/test_explain.py`,
  `tests/cli/commands/test_profile.py`

**Interfaces:**
- Produces: three settings, `resources.agents_max` (`Whole(1, 64)`, `the most agent steps one run of this repository
  runs at once`, unset `the machine's limit`), `resources.gates_max` (`Whole(1, 64)`, `the most verification suites
  one run of this repository runs at once`, unset `the machine's limit`), `resources.gate_nice` (`Whole(0, 19)`,
  `the niceness verification commands run at`, unset `the machine's value`);
  `Profile.agents_max: int | None = None`, `gates_max`, `gate_nice`; `as_document` gains a `resources` table only
  when one of the three is set.

**Tests:** rows `gates_max = 2 is read`, `gates_max = 0 is refused`, `gate_nice = 20 is refused`, `an unknown key of
resources is refused`, `a profile with no resources table has none in its document`; the list of keys that
`explain` and `unlit profile` show gains the three.

**Fails with:** `unknown key resources.gates_max`.

**Commit:** `feat(profile): a repository can lower the governor's ceilings and set the gate niceness`

### Task 8.8: A walk carries the repository's ceilings

**Files:**
- Create: `unlit/modules/workflow/application/ports/project_caps.py`, `adapters/profile_project_caps.py`
- Modify: `unlit/modules/workflow/application/services/walk_service.py`, `suite_verdict_service.py`,
  `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/adapters/test_profile_project_caps.py`,
  `tests/modules/workflow/application/test_walk_task.py`, `test_verify_suite.py`

**Interfaces:**
- Consumes: `Profile.agents_max`, `gates_max`, `gate_nice` (8.7); `StepCaps` (8.1).
- Produces: `ProjectCaps.caps(folder: Path) -> tuple[StepCaps, str | None]`: what `<folder>/unlit.toml` sets, read
  once per folder and process; a missing file is `(StepCaps(), None)`; a file that is invalid or unreadable is
  `(StepCaps(), "resources: <path> could not be read, no project ceiling applies: <reason>")`.
  `WalkService._deps` asks it for `cmd.repo_dir`, appends the warning, and sets `RunnerSettings.agents_max` and
  `StepSettings.gates_max`; `SuiteVerdictService.verdict` asks it for the worktree and passes `gates_max` as the
  ceiling.

**Tests:** table of `test_profile_project_caps.py` over a stub of the profile controller: `no file`, `two gates`,
`an invalid file warns and caps nothing`, `the file is read once`; `test_walk_task.py` row `a repository with
gates_max = 1 withholds a second suite of this process, naming the project ceiling` (the test holds one gate slot
through `App.resources`, the machine's ceiling is 4, a stop is already asked: the `verify` phase's recorded details
hold `waiting for a gate slot: 1 running, limit 4 (project ceiling)`); `test_verify_suite.py` row `the worktree's
gates_max is the ceiling of its verification`.

**Fails with:** `ModuleNotFoundError: ...profile_project_caps`.

**Commit:** `feat(workflow): a walk claims under its repository's ceilings`

---

## Story 9: Step cost and nice

### Task 9.1: A finished child reports what it used

**Files:**
- Create: `unlit/kernel/usage.py`
- Modify: `unlit/infra/child_processes.py`, `unlit/modules/harness/domain/outcome.py`,
  `unlit/modules/harness/adapters/direct_launcher.py`
- Test: `tests/kernel/test_usage.py`, `tests/modules/harness/adapters/test_direct_launcher.py`

**Interfaces:**
- Produces:
  - `ResourceUse(cpu_seconds: float, peak_rss_kb: int, wall_seconds: float)` in `kernel/usage.py`, frozen.
  - `ChildProcesses.start` and `run_captured` start a `Popen` subclass whose `_try_wait` reaps with `os.wait4` and
    keeps `(ru_utime + ru_stime, ru_maxrss)` on the process as `usage`; `ChildProcesses.usage(process) ->
    tuple[float, int] | None` (`None` when the hook did not run).
  - `ChildProcesses.run_measured(...) -> tuple[int | None, str, str, tuple[float, int] | None]`; `run_captured`
    answers its first three values.
  - `Outcome.usage: ResourceUse | None = None`; `DirectLauncher.run_direct` fills it, `wall_seconds` its `duration`.

**Tests:** `test_a_finished_process_reports_its_cpu_seconds_and_peak_memory` (a real `sys.executable -c` child that
holds 64 MiB and spins for 0.2 s of CPU: `usage.cpu_seconds >= 0.1` and `usage.peak_rss_kb >= 60000`);
`test_a_process_killed_at_its_timeout_still_has_an_outcome` (`usage` is a `ResourceUse` or `None`, `timed_out` is
true); `test_the_usage_counts_a_grandchild_the_child_waited_for`.

**Fails with:** `AttributeError: 'Outcome' object has no attribute 'usage'`.

**Commit:** `feat(harness): a finished agent process reports its CPU seconds and peak memory`

### Task 9.2: A command runs under `nice` and reports what it used

**Files:**
- Modify: `unlit/modules/workflow/domain/command_result.py`, `application/ports/command_runner.py`,
  `adapters/subprocess_command_runner.py`, `application/services/verify.py`, `step_runner.py`,
  `unlit/modules/workflow/domain/step_run.py`, `tests/fakes/fake_command_runner.py`
- Test: `tests/modules/workflow/adapters/test_subprocess_command_runner.py`,
  `tests/modules/workflow/application/services/test_verify.py`, `test_step_runner.py`

**Interfaces:**
- Consumes: `run_measured`, `ResourceUse` (9.1); `StepCaps.gate_nice` (8.8).
- Produces:
  - `CommandResult.usage: ResourceUse | None = None` (kept by `timed_out`).
  - `CommandRunner.run(argv, cwd, env, nice: int = 0) -> CommandResult`; `SubprocessCommandRunner` starts
    `["nice", "-n", str(nice), *argv]` when `nice > 0` and `nice` resolves on its `PATH`, else `argv`; it measures
    the wall time with the `monotonic` it is given and fills `usage`.
  - `FakeCommandRunner.run` takes `nice` and appends it to `niceness: list[int]`; `calls` keeps its three fields.
  - `VerifyService.run_suite(..., nice: int = 0)` and `run_commands(..., nice: int = 0)` pass it to every command;
    `NICE_PARAMETER = "nice"` is an engine value of `StepRunnerService`, from `StepSettings.gate_nice` (`None` leaves
    the step's default), set by `WalkService._deps` from the caps; with no project value the machine's `gate_nice`
    is used (`ResourcesStepSlots.gate_nice()` reads it from `ShowResources`' view, which gains `"gate_nice"`).

**Tests:** `test_a_command_runs_under_nice_and_is_reported_as_written` (a real child prints `os.nice(0)`: stdout is
`10`); `test_without_nice_on_the_path_the_command_runs_as_it_is`; `test_a_command_reports_its_resource_use`;
`test_a_timed_out_command_keeps_no_usage_it_does_not_have`; `test_the_suite_passes_the_niceness_to_every_command`
(`runner.niceness == [10, 10]`); `test_a_suite_step_gets_the_repositorys_niceness`.

**Fails with:** `TypeError: run() got an unexpected keyword argument 'nice'`.

**Commit:** `feat(workflow): verification commands run under nice and report what they used`

### Task 9.3: A step records its cost

**Files:**
- Create: `unlit/modules/workflow/application/logic/step_cost.py`
- Modify: `unlit/modules/workflow/domain/dispatch.py` (`ProcessEnd.usage: ResourceUse | None = None`),
  `adapters/harness_launcher.py`, `application/services/agent_runner.py`, `verify.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/workflow/application/logic/test_step_cost.py`,
  `tests/modules/workflow/application/services/test_agent_runner.py`, `test_verify.py`,
  `tests/modules/workflow/adapters/test_harness_launcher.py`

**Interfaces:**
- Consumes: `Notices` (4.3), `ResourceUse`, `Outcome.usage`, `CommandResult.usage`.
- Produces: `cost_payload(kind: str, use: ResourceUse) -> dict[str, object]` (`{"class", "wall_seconds",
  "cpu_seconds", "peak_rss_kb"}`); `suite_use(uses: Sequence[ResourceUse | None]) -> ResourceUse | None` (CPU and
  wall summed, the largest peak; `None` when none has a usage). `AgentRunnerService` records a `step_cost` notice
  with the attempt's four coordinates after a launch that has a usage. `VerifyService(runner, logs, notices)`
  records one for the suite with its `card`, after the last command that ran.

**Tests:** table of `test_step_cost.py`; `test_an_attempt_with_a_usage_records_its_cost` (the fake launcher's outcome
carries `ResourceUse(120.0, 800_000, 600.0)`; the run holds one `step_cost` event of class `agent`);
`test_an_attempt_with_no_usage_records_none`; `test_a_suite_records_one_cost_for_all_its_commands`;
`test_a_red_suite_still_records_its_cost`; `test_the_launchers_usage_reaches_the_process_end`.

**Fails with:** `ModuleNotFoundError: ...logic.step_cost`.

**Commit:** `feat(workflow): each agent attempt and each suite records what it cost`

---

## Story 10: `unlit status` shows the governor

### Task 10.1: The key `resources` of a live run

**Files:**
- Modify: `unlit/cli/commands/status.py`, `unlit/cli/dependencies.py`
- Test: `tests/cli/commands/test_status.py`, `tests/acceptance/test_status.py`

**Interfaces:**
- Consumes: `ShowResources`, `ResourcesShown`, `ResourcesRefused` (7.4).
- Produces: `resources_controller(ctx)`; for a `StatusShown` whose `data["control"]["lease"]` is live, `status` adds
  `data["resources"]`, the view, or `{"error": "<kind>: <message>"}` for a refusal; a run that is not live gets no
  such key and the controller is not asked.

**Tests:** rendering rows `a live run shows the governor's view`, `a run that is not live has no resources key and
asks nothing`, `a refused view is shown as its error`; acceptance row `the status of a live run names limits and
running for both classes`.

**Fails with:** `KeyError: 'resources'`.

**Commit:** `feat(cli): unlit status shows the governor's limits, counts and pressure for a live run`

---

## Story 11: Missed marks

### Task 11.1: Which marks the board missed, and their repair

**Files:**
- Create: `unlit/modules/runs/application/logic/missing_marks.py`,
  `unlit/modules/runs/application/services/mark_repair_service.py`
- Modify: `unlit/modules/runs/application/ports/run_records.py`, `unlit/bootstrap/runstore_run_records.py`
- Test: `tests/modules/runs/application/logic/test_missing_marks.py`,
  `tests/modules/runs/application/services/test_mark_repair_service.py`

**Interfaces:**
- Consumes: `RecordNotice` (1.1), `WorkflowSteps.set_card_status`, `RunsBoard.show`.
- Produces:
  - `Mark(card_id: str, status: str, was: str)`;
    `missing_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]`: `rows` are
    `(card id, run status)` in order, `board` each card's board status; the table of spec section 11; a card the
    board does not name is left out; statuses compare in lower case.
  - `RunRecords.record_notice(kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
    card_id: str | None = None) -> None`, a refusal of the store ignored.
  - `MarkRepairService(records: RunRecords, board: RunsBoard, steps: WorkflowSteps)` with
    `repair(story_id: str, subtask_ids: Sequence[str], root: Path) -> list[str]`: reads the story's subtask rows
    back from the run record, reads each card, writes each missing mark in order, and answers one warning per mark:
    `re-applied the mark '<status>' on <card>: the board said '<was>'` (notice code `mark_repaired`), or, when the
    board refuses (`CardStatusError`), `could not re-apply the mark '<status>' on <card>: <message>` (code
    `mark_not_repaired`). Any other exception propagates.

**Tests:** table of `test_missing_marks.py`: `done in the run and in_progress on the board`, `done and todo`, `done
and done`, `done and merged is left`, `started and todo`, `started and in_progress`, `pending and todo`, `a card the
board lacks`; `test_a_missed_done_mark_is_written_rolled_up_and_recorded` (real board: the story becomes `done`
too; one `warning` event); `test_a_second_repair_writes_nothing`; `test_a_board_that_refuses_again_is_a_warning`.

**Fails with:** `ModuleNotFoundError: ...missing_marks`.

**Commit:** `feat(runs): the marks the board missed, found from the run record and applied again`

### Task 11.2: Every lane ends with the repair

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py`, `unlit/bootstrap/app.py`
- Test: `tests/modules/runs/application/services/test_lane_service.py`

**Interfaces:**
- Consumes: `MarkRepairService.repair` (11.1).
- Produces: `LaneService(..., marks: MarkRepairService)`: a lane that drove subtasks calls
  `marks.repair(story.id, [every subtask id of the story], repo_dir)` once before it ends, whichever way it ends:
  before `recorder.done()` its warnings join the recorder's; on `LaneEscalated` and `LaneStopped` they are appended
  to the exception's outcome before it is raised again. A lane with no pending entry does not call it.

**Tests:** `test_a_done_lane_re_applies_a_missed_done_mark_and_warns`;
`test_an_escalated_lane_re_applies_marks_and_its_outcome_carries_the_warnings`;
`test_a_stopped_lane_re_applies_marks`; `test_a_lane_with_nothing_missed_writes_nothing_and_warns_nothing`;
`test_a_story_with_nothing_left_runs_no_repair`.

**Fails with:** `TypeError: LaneService.__init__() got an unexpected keyword argument 'marks'`.

**Commit:** `feat(runs): a lane ends by re-applying the marks its board missed`

### Task 11.3: The proof at the real edge

**Files:**
- Test: `tests/modules/runs/application/test_missed_marks.py`

**Interfaces:**
- Consumes: the whole of stories 3 and 11; `Acts` of `tests/fakes/scripted_agent.py`.
- No production code and no stand-in for `unlit`'s own code. The failure is a second, real `sqlite3` connection on
  the sandbox's board database (`DATA / "unlit" / "unlit.db"`) that runs `BEGIN IMMEDIATE`: the `Acts` effect of
  subtask 1's `review` opens it, the `Acts` effect of subtask 2's `explore` rolls it back and closes it. The two
  board writes in between (`mark_done`, the done comment) each wait the board's 10 s busy timeout and fail.

**Tests:** `test_a_mark_done_the_board_refused_is_applied_again_at_the_end_of_the_story`: a story of two subtasks is
run through the real controller; the report's warnings hold `best-effort phase 'mark_done' failed` and
`re-applied the mark 'done' on <subtask 1>: the board said 'in_progress'`; the board reads `done` for both subtasks
and for the story; the run holds exactly one `warning` event with the code `mark_repaired`.
`test_the_next_run_does_not_plan_the_repaired_subtask_again`: a second run of the milestone launches no agent for
subtask 1.

**Fails with:** before 11.2, the board reads `in_progress` for subtask 1.

**Commit:** `test(runs): a board locked during mark_done is repaired at the end of the story`

---

## Story 12: Documents

### Task 12.1: The deviations and the test map

**Files:**
- Modify: `docs/project/engine-deviations.md`, the rows of `docs/project/engine-test-map/` that the milestone's
  findings touch

**Interfaces:** the seven sections of spec section 15, each with the five bullets (`am`, `unlit`, Differs from,
Commit, Milestone 5), naming the commits of the tasks above and the tests that pin each.

**Tests:** `tests/architecture/test_map_rows_name_real_tests.py` and `test_findings_name_their_closing.py` stay green.

**Commit:** `docs: the deviations of M08`

### Task 12.2: The README, the architecture pages and the roadmap

**Files:**
- Modify: `README.md`, `docs/project/architecture.md` (the module `resources` in the tree and the list of modules),
  `docs/project/testing.md` (section 6: `/proc` is a folder under a root, in the row of disk), `docs/roadmap.html`
  (the JSON block: M08 done, what it changed), `CLAUDE.md` (the engine's modules name `resources`)

**Interfaces:** README parts: "Time limits" (the order of precedence, the keys, the flag, the near-limit flag);
"Usage limits" (the default of 5 hours); under "Runs", the stuck story and `resume --max-concurrent`
`--max-limit-wait`; "Resources" (the machine file, the profile's keys, `UNLIT_RESOURCES=off`, the event
`governor_limit`, the key `resources` of `unlit status`, what `auto` gives, that only new starts are withheld).

**Tests:** the three gates.

**Commit:** `docs: the README and the architecture pages say what M08 built`

---

## Self-review notes

- **Spec coverage.** Section 4: task 4.3. Section 5: 2.1 to 2.3. Section 6: 3.1 to 3.3. Section 7: 4.1, 4.2.
  Section 8: 5.1 to 7.3. Section 9: 7.1, 7.2, 7.4, 8.1 to 8.8, 10.1. Section 10: 1.2, 6.4, 9.1 to 9.3.
  Section 11: 11.1 to 11.3. Section 12: 1.1. Section 15: 12.1.
- **Types.** `SlotKind`, `Ceilings`, `Costs`, `Reading`, `LimitChange` are `resources`' own; `LimitChanged` is its
  contract's; `SlotAnswer`, `Seat`, `StepCaps` are `workflow`'s; `ResourceUse` is the kernel's; `StepUse` is the
  governor's reading of a recorded cost. `Notices.record_notice` (workflow) and `RunRecords.record_notice` (runs)
  both end in `RecordNotice`.
- **Sizes.** The estimate of each task is in the report that came with this plan; the largest are 5.1, 7.3 and 8.5
  at about 300 lines. If one grows past that while it is built, cut its tests' second half into a card of its own.
- **How a wait is tested without a thread.** A slot is made busy by a claim the test makes itself through
  `App.resources`. A wait that must end does so through the real law: with calm host files, each poll's fake sleep
  moves the fake clock 5 s, a sample is written every 15 s, and after four the limit rises. A wait that must be
  interrupted uses a stop already asked.
- **Known soft spots.** Task 11.3 waits about 20 s of real time (spec open question 2). Task 9.1 overrides a private
  method of `Popen` (spec open question 5). Task 9.2 touches seven files; if it passes 300 lines, cut the niceness
  (the port's `nice`, the engine value) from the usage (`CommandResult.usage`) into two cards.
