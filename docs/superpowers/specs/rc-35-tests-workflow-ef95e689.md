# RC.35 tests(workflow): walk_exactly_once, walk_task run the real code

Card `ef95e689`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 35, and "The
migration recipe".

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P**;
- the RC.34 spec in this tree, `docs/superpowers/specs/rc-34-tests-workflow-d42e8f2b.md`, cited as **RC.34 §n**. Its
  section 2 (inherited constraints) and section 4.3 (mapping of every old rig read) bind this card unchanged and are
  not repeated here.

## 1. Goal

After this card the two files

| File | Lines | Ids today |
|---|---|---|
| `tests/modules/workflow/application/test_walk_task.py` | 242 | 18 |
| `tests/modules/workflow/application/test_walk_exactly_once.py` | 237 | 16 |

walk `CARD`'s subtask on the real `WorkflowController` built by `wired(...)` through `tasking(...)` and `walk(...)` of
`tests/modules/workflow/application/task_walk.py` (RC.34), and neither imports `tests/modules/workflow/walk_rig.py` any
more. They assert only on a `Result`, a raised `BaseException`, a real read (the run's checkpoints through
`w.app.ports.runs.records`, the run's events through `w.app.ports.runstore.events_reader`, a card through
`w.app.workflow_board.show`, a brief file, a file under `WT` or the run folder), or what an edge fake recorded
(`ScriptedAgent.launches`, `FakeCommandRunner.calls`, `FakeSleeper.sleeps`, `FakeProcessLauncher.calls`).

27 ids are kept; the 6 rows of `test_walk_task_is_busy` and `test_an_adoption_whose_record_fails_escalates_at_the_phase`
go, each `moved to` an adapter test (section 6a). Nothing in
`unlit/` changes unless a real-code test finds a bug (RC.34 §7 applies).

## 2. Inherited constraints

RC.34 §2 applies whole. In addition:

| Constraint | Source |
|---|---|
| A needed knob on `tests/fakes/scripted_agent.py` is its own small commit with a test | card "Out of scope" |
| If `wired(...)` lacks a keyword the files need, it is added to `wired.py` in this card, writing its state through the real code or `fake_edges` | P recipe step 3 |
| A row of `docs/project/engine-test-map/` naming a removed test is updated in this card | card rules |
| Card size: every step fits well inside 30 minutes; a larger card reports the split it needs and never drops a case to fit | card rules |
| The code wins where card, spec or plan disagree with it; say so in the commit | card rules |

## 3. Files

| File | Action | `xarch where` |
|---|---|---|
| `tests/fakes/scripted_agent.py` | modify: the play `Exits` (section 4.1), own commit | fake (edge support) |
| `tests/modules/harness/application/test_scripted_agent.py` | modify: one test of `Exits` | test, integration tier |
| `tests/modules/workflow/application/wired.py` | modify: the keyword `sleeper` (section 4.2) | support, integration tier |
| `tests/modules/workflow/application/task_walk.py` | modify: `TASK_STEPS`, `run_id` on `walk`, `statuses`, `Kept` (section 4.3) | support, integration tier |
| `tests/modules/workflow/application/test_walk_task.py` | modify (section 5) | test, integration tier |
| `tests/modules/workflow/application/test_walk_exactly_once.py` | modify (section 6) | test, integration tier |
| `docs/project/engine-test-map/test_engine.md`, `test_exactly_once.md`, `test_resume.md` | modify (section 7) | docs |

`test_walk_task.py` and `test_walk_exactly_once.py` may import the workflow module's controller, services, logic,
domain, ports, contract, `kernel/`, `bootstrap/`, `tests/fakes/` and `tests/modules/workflow/`: not another module's
`domain/` or `contract/`. So a test here can build no `unlit.modules.harness.domain.outcome.Outcome` and no
`unlit.kernel.limits.LimitHit` scripted end; the old `LIMITED` constant goes, and section 4.1 replaces it. Run
`uv run xarch where <path>` before editing each file.

## 4. Support changes

### 4.1 The play `Exits` (its own commit, first)

The usage-limit row needs a launch that exits non-zero with a limit line in its output. The harness reads a limit from
the launch's `stdout_path` (`unlit/modules/harness/application/services/launch_service.py:47`, `parse_limit` of
`logic/claude_limits.py`: a line starting `You've hit your <kind> limit`). `Ends(outcome)` cannot be built in a
workflow test (section 3), and its `stdout_path` is fixed before the launch.

- `Exits(code: int, output: str)`, a frozen dataclass in `tests/fakes/scripted_agent.py`; `Play` becomes
  `Passes | Answers | Garbles | Ends | Acts | Exits`, and `Acts.then` accepts `Exits` too.
- Contract: on a launch whose play is `Exits`, `output` is appended to `stdout_path` (its folders made), no result file
  is written, and the launch answers `Outcome(argv, code, False, 0.0, stdout_path)`. The launch is recorded as any.
- Test (`tests/modules/harness/application/test_scripted_agent.py`, next to the `Ends` tests; the card names
  `tests/acceptance/test_edges.py`, but `ScriptedAgent`'s own tests live in the harness file, as RC.34 §3 found; the
  code wins): `test_an_exiting_launch_prints_its_output_and_writes_no_result`: `Exits(1, "You've hit your session
  limit\n")` answers exit code 1 with that `stdout_path`, the log ends with the line, the result path does not exist.
- Commit: `test(fakes): the scripted agent exits with an output`.

### 4.2 `wired(..., sleeper=None)`

The row "a stop during a usage-limit wait" needs the sleeper to trigger the stop on its first sleep. `fake_edges`
already accepts `sleeper=`. Contract added to `wired`'s docstring: `sleeper`, when given, is the `FakeSleeper` of the
edges (a given sleeper is used as it is, not bound to the clock); otherwise `fake_edges`' default. `tasking(**given)`
passes it through unchanged (it already forwards every keyword).

`busy` is not added: no row of these files holds the repository lock (the plan lists it for later tasks).

### 4.3 `task_walk.py`

- `TASK_STEPS = ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "verify",
  "mark_done")`: the steps of a `task` walk, in order. Confirm the order against `steps_after(w, 0)` of one clean walk;
  the code wins.
- `walk(w, *, run_id: str = "run-1", **changes)`: the run held for the walk is `running(w, run_id)`. `tasking` keeps
  holding and releasing `run-1` only; a test that walks in `run-2` holds it first through `walk(..., run_id="run-2")`
  (the run store learns of `run-2` at that hold; if `read_run("run-2")` then raises `UnknownRunError`, `tasking`-style
  hold-and-release of `run-2` goes in the test before its first read, through `running(w, "run-2")`).
- `statuses(w, seq=0, run_id="run-1") -> list[str]`: the `status` of every `subtask_upsert` event of the run above
  `seq`, in order (the payload of `db_run_store.py:355`).
- `attempt_statuses(w, phase, run_id="run-1") -> list[str]`: the `status` of every `attempt_upsert` event of `phase` in
  the run, in order (`db_run_store.py:383`).
- `agent_rows(w, phase, run_id="run-1") -> list[str]`: the `status` of every agent `phase_upsert` event of `phase` in
  the run, in order.
- `class Kept`: a capture of the run's latest checkpoint at a launch. `Kept()` holds `w: Wired | None` (set by the test
  right after `tasking`), `run_id` (default `"run-1"`) and `saved: list[SavedCheckpoint]`. Calling it (an `Acts`
  effect) appends `saved(self.w, self.run_id)`. At a launch of an agent phase the latest checkpoint is that phase's
  `turn` (a turn is saved before it runs), so `kept.saved[i]` is the turn of the i-th kept launch, its floor that turn's
  `Adoption`.

**Prove the capture first.** The first `Kept` row run (section 6, row 1) asserts `turn_phase(kept.saved[0]) == "spec"`.
If reading the run store from inside a launch fails (the effect runs below `HarnessLauncher` and `ThreadBridge`; the
SQLite client opens a connection per call, so it is expected to work), the engineer stops and reports: every adoption
row depends on it, and no new fake may stand in.

Why the capture: the old `Faults(checkpoint={n: Crash()})` killed the walk at its n-th checkpoint save, so the store's
latest was the turn *before* the finished phase. No edge is called at a checkpoint save, so a real walk cannot die
there. A walk resumes from the `SavedCheckpoint` it is given (`CheckpointService.save` takes no seq from it; the store
numbers each save; `logic/resume.py` uses `seq` only in texts), so resuming from a kept earlier turn reproduces "the
store's latest is the turn before the finished phase" exactly. The kill then lands at the next launch
(`Acts(crash)`) or in `verify` (`commands=[(["uv"], Crash())]`, as RC.34 §4.4).

## 5. `test_walk_task.py` (18 ids → 12)

`w = tasking(...)`, `result, run = walk(w, ...)`. Old `walk_rig` constants that the file still needs and
`task_walk.py` lacks are built in the file: `BROKEN_REFS = GitError("fatal: not a git repository",
argv=list(refs_argv(str(REPO))), exit_code=128)`; `LINTED` becomes an `Answers` of `explore`. Every `StopSignal` is
built inside its test (the module-level `EXPLORE_STOP`, `LIMIT_STOP` go: shared state across tests, Review Focus 3); a
parametrized row that needs the stop in its plays carries a builder taking the stop.

| Test | Given (real) | Expected |
|---|---|---|
| `test_a_task_walk_runs_every_phase_in_order_and_ends_done` | `tasking()` | summary `("done", [], None)`; `roles(w) == list(TASK_AGENT_ROLES)`; `steps_after(w, 0) == list(TASK_STEPS)`; `saved(w).checkpoint.reason == "done"`; `statuses(w) == ["done"]`; `w.app.workflow_board.show(CARD_ID, repo_dir=REPO).status == "done"`. The old `reasons() == ["turn"] * 14 + ["done"]` becomes the latest reason plus `saved(w).seq == 14` if `seq` counts the card's checkpoints in the run from 0 (check); else the latest reason alone, named in the commit |
| `test_the_coder_and_the_reviewer_measure_...` row "with no origin the briefs name the base" | `tasking()` | `("done", ["main", "main"])` from `named_base` over `briefs(w, "implement") + briefs(w, "review")` |
| same, row "the briefs name the ref the card was cut from" | `git={**task_git(), origin_probe(_REPO): "a"*40 + "\n", counted(_WT, "origin/main"): "1\n", ...}` and every further stale-base argv the real `WorktreeService` asks once `origin/main` exists (run it; `FakeGitPort`'s `LookupError` names each unscripted argv; add it from `services/stale_base_*` answer builders or written out over `_REPO`) | `("done", ["origin/main", "origin/main"])` |
| `test_verify_runs_the_cards_commands_then_the_explore_phases_own` | `plays={"explore": [Answers({"verification": {"full_suite": list(COMMANDS), "typecheck": "uv run mypy", "lint": ["uv run ruff check"]}})]}` | `("done", [argv for argv, _, _ in w.fakes.commands.calls]) == ("done", [["uv","run","pytest","-q"], ["uv","run","mypy"], ["uv","run","ruff","check"]])` |
| `test_every_step_is_stamped_by_the_walks_clock` | every agent phase plays `Acts(lambda: w.fakes.clock.advance(60), <its task_plays() play or Passes()>)` | the `started_at` of each `started` step event and the `ended_at` of each `done` step event, from the `phase_upsert` payloads, both `== [NOW, +60, +60, +300, +300, +420, +420]` (`NOW` of `tests/fakes/edges.py`); status `done`. Read the payload keys in `db_run_store.py` `record_phase` |
| `test_every_agent_turn_outlives_the_launcher_timeout` | `kept = Kept()`; every agent phase plays `Acts(kept, <its task_plays() play or Passes()>)`; `agents=AgentSettings("direct", harness_timeout=3600.0)` | done; `len(kept.saved) == 7`; each kept turn's `timeout` (`agent["current_turn"]` or `agent["queue"][0]`, as the old `saved_turn`) `>= 3600.0 + LAUNCHER_MARGIN.total_seconds()`; every `w.fakes.launcher.calls[i][3]` (the launcher's timeout) `== 3600.0` |
| `test_walk_task_escalates` row "a blocked coder ..." | `plays={"implement": [Answers({"blocked": True, "blocked_reason": "the baseline suite was already red", "plan_hash": PLAN_HASH})]}` | then as today; wrote `(roles, steps_after(w, 0), saved(w).checkpoint.reason, turn_phase(saved(w)), statuses(w), stop.stop_requested()) == (BEFORE_IMPLEMENT, STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False)` |
| same, row "a reviewer blocker ..." | `plays={"review": [Answers({"commit_count": 1, "tagged_count": 1, "plan_hash": PLAN_HASH, "unresolved_blockers": ["the shim is untested"]})]}` | as today, same read |
| same, row "an ordinary step error ..." | `git={**task_git(), refs_argv(_REPO): BROKEN_REFS}` | `("escalated", "worktree", f"GitError: {BROKEN_REFS}")`; `([], ["worktree"], "escalated", None, ["escalated"], False)` |
| `test_walk_task_stops` row "a stop during explore's dispatch ..." | `plays={"explore": [Acts(lambda: stop.trigger(STORY))]}` | `("stopped", "mark_in_progress", "stopped before mark_in_progress")`; `(roles, steps_after, saved(w).checkpoint.reason, turn_phase(saved(w)), statuses(w)) == (["explorer"], ["worktree"], "parked", "mark_in_progress", ["stopped"])`; the old `["turn", "turn", "parked"]` as `seq == 2` under the same check as row 1 |
| same, row "a stop already triggered runs no phase" | `stop = triggered()` | `("stopped", "worktree", ...)`; `([], [], "parked", "worktree", ["stopped"])` |
| same, row "a stop during a usage-limit wait ..." | `sleeper=StoppingSleeper(stop)`; `plays={"explore": [Exits(1, "You've hit your session limit\n"), Passes()]}`; `agents=AgentSettings("direct", max_limit_wait_hours=1.0)` | `("stopped", "explore", "stopped before explore")`; `(["explorer"], ["worktree"], "parked", "explore", ["stopped"])`; `len(w.fakes.sleeper.sleeps) >= 1` |

`StoppingSleeper` stays in the file (a test-local subclass of the edge fake `FakeSleeper`, as today). If the real
limit path does not park before `explore` (a limit line in this shape is not read as a limit, or no sleep happens), the
engineer reads `launch_service.py` and `logic/limit_wait.py` and fixes the `output` or the settings; the expectation of
the row does not change without a stated reason.

## 6. `test_walk_exactly_once.py` (16 ids → 15)

Shared shape: `kept = Kept(); w = tasking(plays=...); kept.w = w`. A crash is `with pytest.raises(Crash): walk(w,
...)`. `SPEC_FLOOR = Adoption("spec", 0, "run-1", 0)` stays. `with_floor(saved, floor)` takes a `SavedCheckpoint`.
The idiom **"capture at spec, kill at validate_spec"** is `plays={"spec": [Acts(kept)], "validate_spec":
[Acts(crash), Passes()]}`.

| Test | Real route | Expected |
|---|---|---|
| `test_a_crash_after_the_dispatch_returned_adopts_on_resume` | capture at spec, kill at validate_spec; resume from `kept.saved[0]` | `(turn_phase(kept.saved[0]), kept.saved[0].checkpoint.floor) == ("spec", SPEC_FLOOR)`; resumed `("done", [reused_warning("spec", 1, "run-1")])`; `roles(w).count("spec_author") == 1`; `summary.results["spec"]` equals the spec result file's JSON (`run.folder / CARD_ID / "spec.1" / RESULT_NAME`) |
| `test_a_crash_after_the_done_row_does_not_dispatch_again` | same route (no edge lies between the `done` row and the next turn's save, so both old windows meet here; the commit says so) | `agent_rows(w, "spec") == ["started", "done"]` before the resume; resumed `("done", [reused_warning("spec", 1, "run-1")])`, 1 `spec_author` |
| `test_a_crash_after_the_last_agent_phase_adopts_and_the_walk_completes` | `plays={"review": [Acts(kept, <task_plays() review answers>)]}`, `commands=[(["uv"], Crash())]`; after the crash `w.fakes.commands.answers = [(["uv"], GREEN)]`; resume from `kept.saved[0]` | `("done", [reused_warning("review", 1, "run-1")])`; `(roles(w).count("reviewer"), steps_after(w, mark)) == (1, ["verify", "mark_done"])` |
| `test_a_second_crash_before_the_adopted_phase_finishes_still_adopts` | capture at spec, kill at validate_spec; walk 2 resumes from `kept.saved[0]` under `stop=triggered()` and parks at once (no edge lies between the resumed `spec` turn's save and its adoption, so a second *crash* cannot land there; a park is the real interruption in that window; the commit says so); walk 3 resumes from `saved(w)` | after walk 2: `(saved(w).checkpoint.reason, turn_phase(saved(w)), saved(w).checkpoint.floor) == ("parked", "spec", SPEC_FLOOR)` (the carried floor survived); walk 3 `("done", [reused_warning("spec", 1, "run-1")])`, 1 `spec_author` |
| `test_a_relaunch_adopts_once_from_the_earlier_run` | capture at spec, kill at validate_spec; walk 2 in `run-2` resumes from `kept.saved[0]` | `("done", [reused_warning("spec", 1, "run-1")])`; `agent_rows(w, "spec", "run-2") == ["done"]`; `attempt_statuses(w, "spec", "run-2") == []`; 1 `spec_author` |
| `test_an_adoption_whose_record_fails_escalates_at_the_phase` | **cannot** stay: the `RuntimeError` on the real journal's `done` write is fake-only | dropped: `moved to tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_adopt_error_escalates` |
| `test_a_damaged_result_is_declined_and_dispatched_again` | capture at spec, kill at validate_spec; write `b"not json"` to `run.folder / CARD_ID / "spec.1" / RESULT_NAME` (the run folder from `running(w)`'s `RunPlace`); resume from `kept.saved[0]` | status `done`, 2 `spec_author`; the one warning starts `"phase 'spec': attempt 1 of run run-1 was not reused ("` and ends `"); dispatching again"` |
| `test_a_step_caught_in_the_window_runs_again` | `commands=[(["uv"], Crash())]` kills in `verify` (no step before `spec` calls an edge that can raise a `BaseException`: `plan_check` reads files, `mark_in_progress` writes the real board; so the window is `verify`'s, not `plan_check`'s; the commit says so); answers reset to `GREEN`; resume from `saved(w)` | `(turn_phase(saved(w)), saved(w).checkpoint.floor) == ("verify", None)` after the crash; resumed `done`, `steps_after(w, mark)[0] == "verify"`; `roles(w) == list(TASK_AGENT_ROLES)` (each once) |
| `test_a_carried_adoption_does_not_outlive_a_step_head` | walk 1 in `run-1` to `done`; `(WT / PLAN_PATH).unlink()`; walk 2 in `run-2` parks before `mark_in_progress` (`explore` plays `[Passes(), Acts(lambda: stop.trigger(STORY))]`), a step head with no edge needed; walk 3 in `run-2` resumes from `with_floor(saved(w, "run-2"), SPEC_FLOOR)` with a fresh stop | walk 3 `("done", [])`; `roles(w).count("spec_author") == 2`. Before writing: `mark_in_progress` must accept a card that walk 1 left `done` on the real board; if the real board refuses, put the card back `in_progress` through `w.app.workflow_board.set_status` between walks 1 and 2 and say so |
| `test_a_crash_mid_dispatch_dispatches_again` | `plays={"spec": [Acts(crash), Passes()]}` | `saved(w).checkpoint.floor == SPEC_FLOOR`; `attempt_statuses(w, "spec") == ["started"]`; resumed `("done", [])`, 2 `spec_author` |
| `test_a_phase_finished_in_the_relaunch_is_adopted_from_it_not_dispatched_again` | `kept = Kept(run_id="run-2")`; `plays={"spec": [Acts(crash), Acts(kept)], "validate_spec": [Acts(crash), Passes()]}`; walk 1 dies at spec; walk 2 in `run-2` resumes from `saved(w)`, dispatches spec again (kept) and dies at validate_spec; walk 3 in `run-2` resumes from `kept.saved[0]` | `kept.saved[0].checkpoint.floor == Adoption("spec", 0, "run-2", 0)`; walk 3 `("done", [reused_warning("spec", 1, "run-2")])`, 2 `spec_author` |
| `test_a_looped_phase_dispatches_every_iteration_and_is_never_adopted` | `plays={"validate_spec": [Answers({"blockers": True, "reason": "the spec skips the read shim"}), Passes()], "spec": [Passes(), Acts(crash), Passes()]}`; resume from `saved(w)` | `saved(w).checkpoint.floor == Adoption("spec", 1, "run-1", 1)`; resumed `("done", [])`, 3 `spec_author` |
| `test_a_checkpoint_with_no_floor_dispatches_again` | capture at spec, kill at validate_spec; resume from `with_floor(kept.saved[0], None)` | `("done", [])`, 2 `spec_author` |
| `test_a_floorless_record_is_saved_again_with_a_fresh_floor` | `plays={"spec": [Acts(kept), Acts(kept)], "validate_spec": [Acts(crash), Passes()]}`; resume from `with_floor(kept.saved[0], None)`: the resumed walk dispatches spec again, and `kept.saved[1]` is its first save | resumed `done`; `kept.saved[1].checkpoint.floor == Adoption("spec", 0, "run-1", 1)` |
| `test_a_parked_walk_dispatches_the_next_phase_once` | `plays={"spec": [Acts(lambda: stop.trigger(STORY))]}`; parked walk with `stop`; resume from `saved(w)` with a fresh stop | `(summary.before_phase, saved(w).checkpoint.floor) == ("validate_spec", Adoption("validate_spec", 0, "run-1", 0))` after the park; resumed `("done", [])`; `(spec_critic, spec_author) == (1, 1)` |
| `test_a_mismatched_adoption_is_discarded` | `plays={"validate_spec": [Acts(crash), Passes()]}`; resume from `with_floor(saved(w), SPEC_FLOOR)` | `turn_phase(saved(w)) == "validate_spec"` after the crash; resumed `("done", [])`, 2 `spec_critic` |

`mark = head_seq(w)` is read before each walk whose steps are asserted (RC.34 §4.2).

## 6a. Dropped

`test_walk_task_is_busy` goes whole: every row injects `JournalBusy` into one chosen journal write through the mocked
journals of `walk_rig.Faults`. The real journal answers `JournalBusy` only on a `RecordRefused` of kind
`StoreBusyError` (`unlit/modules/workflow/adapters/runstore_journal.py`), which the store raises after `BusyRetry`
built over the real `time.monotonic`/`time.sleep` (`unlit/bootstrap/app.py:447`, `BusyRetry()` with its defaults)
and the writer's SQLite busy timeout (`WRITER_BUSY_TIMEOUT_SECONDS`, `unlit/modules/runstore/adapters/db_run_store.py:43`)
spent on every retry: no edge fake reaches it, a real busy database costs real wall-clock time per write, and it
cannot be aimed at one write. Each row is `moved to` the adapter tests that keep the contract:

| Id | Moved to |
|---|---|
| `test_walk_task_is_busy[a busy agent phase record stops the walk without writing]` | `tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_journal_busy_from_the_runner_propagates`, `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_journal_triggers_the_stop_and_propagates` |
| `...[a busy critic record never loops back]` | `test_workflow_compiler.py::test_a_journal_busy_from_the_runner_propagates` (a busy `review` with a `Goto` on-fail never loops) |
| `...[a busy step done record stops the walk]` | `test_workflow_compiler.py::test_a_journal_busy_from_the_step_runner_propagates` |
| `...[a busy turn checkpoint stops the walk]` | `test_pygents_engine.py::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`, `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` |
| `...[a busy parked checkpoint stops the walk]` | `test_pygents_engine.py::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`, `test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` |
| `...[a busy status record after a clean run triggers the stop]` | `test_pygents_engine.py::test_a_busy_status_record_triggers_the_stop` |

The controller's `JournalBusy` → `WalkBusy` mapping (`unlit/modules/workflow/application/controller.py:190`) stays
covered by `tests/modules/workflow/application/test_walk_subtask.py` (its `WalkBusy` row, Task 36's file). The engineer
confirms each target exists and asserts what the table says before listing it; a target that does not becomes "fake-only"
with the reason.

`test_an_adoption_whose_record_fails_escalates_at_the_phase` (section 6) is dropped the same way. Commit body:

```
Dropped: test_walk_task_is_busy[<id>]: moved to <test id>     (six lines)
Dropped: test_an_adoption_whose_record_fails_escalates_at_the_phase: moved to tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_adopt_error_escalates
```

Collected after: 34 − 7 = 27 ids. Every other id keeps its path, function name and row id.

## 7. Map rows

`tests/architecture/test_map_rows_name_real_tests.py` reads function names. Update:

- `docs/project/engine-test-map/test_engine.md:137-141` and the prose at `:178`: replace `W::test_walk_task_is_busy`
  with the targets of section 6a (row by row), keeping the other tests the row already names.
- `test_exactly_once.md:43`: `WX::test_an_adoption_whose_record_fails_escalates_at_the_phase` →
  `tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_adopt_error_escalates` (spell it out or add an
  alias as the file's header does).
- `test_exactly_once.md:23` and `test_resume.md:18`: the "`store.latest_checkpoint`" counterpart is no longer
  `Walked.latest()` in `walk_rig.py` for these files: name `saved()` in `tests/modules/workflow/application/task_walk.py`
  (the run's latest checkpoint through the run records) alongside it, since `test_walk_declared.py` still uses the rig.
- Every other row (`test_dispatch.md:41,74`, `test_compile.md:100`, `test_verify.md:121`, `test_stale_base.md:82`,
  `test_task.md:12,54`, `test_stop_bridge.md:30`, `test_resume.md:54,58,59`, `README.md:238`) names a kept function:
  read each and change only a note that now says something false (for example `test_dispatch.md:74` naming
  `FakeStopCheck` for the limit-wait row).

## 8. Error paths these files prove, after the change

- a process death at a launch (`Acts(crash)`) and in a step (`FakeCommandRunner` raising `Crash` in `verify`),
  each out of `walk_subtask` with the hold released;
- a stop fired at a launch, before the walk, during a usage-limit wait (`Exits` + `StoppingSleeper`);
- a blocked coder, a reviewer blocker, a critic loop (`Answers`); a broken `git` refs listing (`GitError`);
- a damaged result file (real disk), a missing plan file (real disk), a floorless or mismatched floor
  (`dataclasses.replace` on a real `SavedCheckpoint`), a relaunch in a second run (real run store).

## 9. Tests that prove it

All integration tier (`xarch where`: one use case through the real controller, edges faked, disk and SQLite real).

- **`Exits` test** (section 4.1), its own commit.
- **Recipe step 1:** `uv run pytest --collect-only -q <the two files> > /tmp/before.txt` (34 ids).
- **Recipe step 4 (Review Focus 2):** flip one expectation and see the real outcome, then restore: in walk_task, the
  done row's `TASK_STEPS`, one escalation `failed_phase` per row, each stop row's `before_phase`, the base-ref row's
  `named`, the clock list's last entry, the timeout floor; in exactly_once, the `reused_warning` of the first row, the
  spec count of the damaged row, the floor of the looped and floorless rows, the head of the window row, the
  `run-2` source of the relaunch rows, the warnings of the carried-adoption row. A row that passes flipped is fixed in
  its `given`.
- **Recipe step 7:** nothing is deleted: `walk_rig.py` keeps `test_walk_declared.py`; `services/worktree_answers.py`
  and the legacy fakes keep users (`grep -rlw` each); `LEGACY_*` stay.
- **Recipe step 8:** `uv run pytest -q --durations=10 <files>`; a real `task` walk costs ~1-1.5 s and the
  exactly-once rows walk two or three times: tests over 1 s are expected and are named in the report, not hidden.
  `diff /tmp/before.txt /tmp/after.txt` shows exactly the seven dropped ids. `uv run pytest -q tests/architecture`.
- **Recipe step 9:** the three gates, then `tests(workflow): walk_exactly_once, walk_task run the real code`, body:
  the `Dropped:` lines of section 6a and one line for each place the code won (the narrowed checkpoint-count reads,
  the merged done-row window, the park in the second-crash row, the `verify` window, `Exits` and its test file,
  `run_id` on `walk`, `sleeper` on `wired`).

## 10. Out of scope

- The other files of Story F (Tasks 36 to 51); deleting `walk_rig.py`, `helpers.py`, any answers file, fake, port
  test or `LEGACY_*` entry (Task 51).
- `wired(busy=...)`; `tests/fakes/edges.py`; `tests/fakes/scripted_agent.py` beyond `Exits`;
  `tests/fakes/fake_board_port.py` (RC.77).
- `tests/modules/workflow/adapters/` (the moved-to targets are read, not edited); `tests/scenario/`, `tests/soak/`,
  `tests/acceptance/`, `tests/cli/`; the profile; `pytest-xdist`; any `unlit/` change but a bug the real code shows.

## 11. Size and split

This card is larger than one 30-minute implement step: two support knobs, four helpers, 27 migrated ids of which
most walk two or three times, seven drops and three map files. The split it needs, along the file boundary (the two
parts share only `task_walk.py`'s small additions):

- **RC.35a** `test_walk_task.py`: section 4.1 (`Exits`), 4.2 (`sleeper`), from 4.3 `TASK_STEPS`, `statuses` and
  `Kept` (the timeout row uses it), section 5, the busy drops of 6a and the `test_engine.md` rows of section 7.
- **RC.35b** `test_walk_exactly_once.py`: from 4.3 `walk(run_id=)`, `attempt_statuses`, `agent_rows`; section 6, the
  adoption drop of 6a and the `test_exactly_once.md`/`test_resume.md` rows of section 7.

If the run keeps this card whole, the plan cuts it into the same two halves as tasks, each ending in its own green
commit (part A first, since part B uses `Kept`), so the review step can gate each; no case is dropped to fit.

## 12. Handoff notes for the planner

- Read first: `task_walk.py` (whole), `test_walk_resume.py` and `test_walk_checked.py` (the landed pattern),
  `walk_rig.py` (`Faults`, `Walked`, `clean_git`, the result builders), `ScriptedAgent.play`, `CheckpointService.save`,
  `logic/adoption.py` (`reused_warning`, the declined-attempt text), `db_run_store.py` (`record_phase`,
  `record_subtask`, `record_attempt`, the checkpoint reads at `:441-446`).
- Open checks the first task settles by running code, not by guessing: the `Kept` read inside a launch (section 4.3);
  whether `saved(w).seq` counts the card's checkpoints from 0 in a run; the step-event payload keys for the clock row;
  the extra stale-base argvs of the base-ref row; whether a limit line in `Exits` output reaches the limit wait;
  whether `mark_in_progress` accepts a `done` card.
- `w` must exist before an `Acts` effect uses it: an effect is a closure that reads `w` (or `kept.w`) when it runs, so
  `w = tasking(plays={... Acts(lambda: w.fakes.clock.advance(60)) ...})` works because the lambda looks `w` up at call
  time.
- The commit is made by the executing engineer, never by the spec or plan step.
