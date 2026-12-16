# RC.35 tests(workflow): walk_exactly_once, walk_task run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_walk_task.py` and `test_walk_exactly_once.py` walk `CARD`'s subtask on the real `WorkflowController`
through `tasking(...)`/`walk(...)` of `task_walk.py`. Neither file imports `walk_rig.py` any more. 27 ids are kept and
7 are dropped, each `moved to` an adapter test.

**Architecture:** The two files run through the RC.34 support (`wired.py`, `task_walk.py`), with a few additions: the
play `Exits` on `ScriptedAgent`, `wired(sleeper=)`, and in `task_walk.py` `TASK_STEPS`, `walk(run_id=)`, `headed`,
`statuses`, `attempt_statuses`, `agent_rows` and `Kept`. Every test asserts only on a `Result`, a raised
`BaseException`, a real read (run records, run events, the board, a file), or what an edge fake recorded. The work is
in two halves, A (`test_walk_task.py`) and B (`test_walk_exactly_once.py`). Each half ends in its own green commit.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`; the real SQLite run store under the sandbox.

**Spec:** `docs/superpowers/specs/rc-35-tests-workflow-ef95e689.md` (prepended below). It cites RC.34
(`docs/superpowers/specs/rc-34-tests-workflow-d42e8f2b.md`), and RC.34's §2 and §4.3 bind this card unchanged.

## What the planner settled by running code (the spec's open checks)

The planner ran every open check of spec §12 on the real code. It drafted every file below and ran it green (the 12
`test_walk_task.py` ids, the 15 `test_walk_exactly_once.py` ids, the new `Exits` test, all of
`tests/modules/workflow/application`, `ruff check`, `xarch check --strict`). Then it reverted the tree. The results:

| Open check | Result |
|---|---|
| `TASK_STEPS` order (`steps_after(w, 0)` of a clean walk) | `worktree, mark_in_progress, plan_check, mark_validated, docs_commit, verify, mark_done`: matches the spec |
| `saved(w).seq` after a clean walk | `14`: seq counts the card's checkpoints in the run from 0, so the done row asserts `seq == 14` |
| `seq` after a stop row parks (explore stop, limit stop) / a stop already triggered | `2` / `0` |
| `Kept` read inside a launch | works: at the `spec` launch, `saved(w)` is seq 4, turn `spec`, floor `Adoption("spec", 0, "run-1", 0)` |
| step event payload keys | `phase_upsert` payload has `name`, `kind` (`"deterministic"`/`"agent"`), `status`, `started_at`, `ended_at` (`"2026-01-01T00:01:00Z"`), `detail` |
| extra stale-base argvs of the base-ref row | none: `origin_probe(_REPO)` and `counted(_WT, "origin/main")` are enough |
| `Exits(1, "You've hit your session limit\n")` reaches the limit wait | yes: one sleep of `5.0`, parked before `explore` |
| kept turn timeouts at `harness_timeout=3600.0` | 3900.0 for six phases, 5400.0 for `implement`; each launcher timeout is `3600.0` |
| `mark_in_progress` on a card left `done` by walk 1 | accepted: no `set_status` is needed between walks |
| **adoption on resume** | **declined** unless the run's head is recorded. See "Code wins: the run head" below. |

### Code wins: the run head

A walk adopts a phase from a source run through `RecordedRuns.read`, which replays the run's events. The replay
refuses a journal with no `run_upsert` head, no `story_upsert` for the story, and no `subtask_upsert` for the card. Then
the adoption is declined with this warning:

```
phase 'spec': attempt ? of run run-1 was not reused (its events cannot be read: JournalError: journal line 3 is a phase_upsert but no run_upsert preceded it: the head of the journal is missing); dispatching again
```

In the program, the `runs` module records the run, the story and the subtask before it walks
(`card_run_service.py:110`). `running(w)` only holds the run. Thus every adoption row of `test_walk_exactly_once.py`
needs the head. `headed(w, run_id)` in `task_walk.py` records it through `w.app.ports.runs.records`
(`record_run`, `record_story`, `record_subtask`), which are the real adapters that `bootstrap/` wires.

An application-tier test may not import `unlit.modules.runs.contract` (`xarch check --strict` fails on it). The
integration tier may import `bootstrap/`, so `headed` takes `Run`, `StoryRun` and `SubtaskRun` from
`unlit.bootstrap.runstore_run_records`, the adapter whose methods take them. `xarch check --strict` passes with this import.
**The reviewer must judge this import** (Review Focus 1). If the import is refused, the other route is for `headed` to
go away and the adoption rows to be reported to the owner as needing a profile decision. Do not drop the rows.

`headed` is opt-in. Only `test_walk_exactly_once.py` calls it, so `statuses(w)` in `test_walk_task.py` does not see a
`pending` head row.

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen. The pinned `am` checkout is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test.
- A needed knob on `tests/fakes/scripted_agent.py` is its own small commit with a test.
- A row of `docs/project/engine-test-map/` that names a removed test is updated in this card.
- The code wins where the card, the spec or the plan disagrees with it. Say so in the commit.
- Nothing in `unlit/` changes.
- The gates, every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Every commit on the card branch carries the trailer `Plan-Hash: <the plan_hash of your brief>` (put it in with
  `git commit -m "<subject>" -m "<body>" -m "Plan-Hash: <hash>"`). Without it, the review's tagged count misses the
  commit.
- Run `uv run xarch where <path>` before you edit each file.
- Stop a stuck test with `timeout`, never with `pkill`/`killall`.

## Review Focus

1. **The `bootstrap` import in `headed`.** Does `from unlit.bootstrap.runstore_run_records import Run, StoryRun,
   SubtaskRun` count as "the real adapters, other modules included, as `bootstrap/` wires them", or does it get around
   the import guard? The adoption rows depend on it (Task 3).
2. **A row that passes when its expectation is flipped.** Each task has a flip step: flip the named expectation, see
   it fail with the real value, then restore it.
3. **A declined adoption that hides as a pass.** Without the head, every adoption row still ends `done`, with 2
   launches and an "attempt ? ... cannot be read" warning. Each adoption row asserts the exact `reused_warning(...)`,
   and the damaged-result row asserts `attempt 1` (not `?`). These pin it (Task 3).
4. **A limit line that is not read as a limit.** Then the walk does not park before `explore`. The limit row asserts
   `before_phase == "explore"` and exactly one sleep (Task 2).
5. **A `StopSignal` shared across parametrized rows.** Every stop is built inside its test. A row that needs the
   stop in its plays gets a builder that takes the stop (Task 2). The escalation rows assert
   `stop.stop_requested() is False` on a new stop.

---

## The spec (prepended)

````markdown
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
````

---

## File Structure

| File | Change | Task |
|---|---|---|
| `tests/fakes/scripted_agent.py` | the play `Exits` | 1 |
| `tests/modules/harness/application/test_scripted_agent.py` | one test of `Exits` | 1 |
| `tests/modules/workflow/application/wired.py` | the keyword `sleeper` | 2 |
| `tests/modules/workflow/application/task_walk.py` | `TASK_STEPS`, `statuses`, `Kept` (Task 2); `walk(run_id=)`, `headed`, `attempt_statuses`, `agent_rows` (Task 3) | 2, 3 |
| `tests/modules/workflow/application/test_walk_task.py` | rewritten on the real code: 18 ids → 12 | 2 |
| `docs/project/engine-test-map/test_engine.md` | busy rows 137-141 and the prose at 174-178 | 2 |
| `docs/project/engine-deviations.md` | the busy-journal section's pin list (lines 604-609) | 2 |
| `tests/modules/workflow/application/test_walk_exactly_once.py` | rewritten on the real code: 16 ids → 15 | 3 |
| `docs/project/engine-test-map/test_exactly_once.md`, `test_resume.md` | adoption row, `store.latest_checkpoint` row, Finding 2, the `Tests` preamble | 3 |

---

### Task 1: The play `Exits` (its own commit)

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (after `class Ends`, the `Acts.then` annotation, `Play`, the class and
  `play` docstrings, `play` after the `Ends` branch)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (import list; new test after
  `test_an_ended_play_writes_nothing_and_answers_its_outcome`)

**Interfaces:**
- Produces: `Exits(code: int, output: str)`, a frozen dataclass; `Play = Passes | Answers | Garbles | Ends | Acts | Exits`;
  `Acts.then: Passes | Answers | Garbles | Ends | Exits`. On a launch whose play is `Exits`, `output` is appended to
  `stdout_path` (its folders made), no result file is written, and the launch answers
  `Outcome(argv, code, False, 0.0, stdout_path)`. The launch is recorded like any other.

- [ ] **Step 1: Write the failing test**

In `tests/modules/harness/application/test_scripted_agent.py`, add `Exits,` to the import from
`tests.fakes.scripted_agent` between `Ends,` and `Garbles,`:

```python
from tests.fakes.scripted_agent import (
    EXPLORE_SUMMARY,
    Acts,
    AgentLaunch,
    Answers,
    Ends,
    Exits,
    Garbles,
    Passes,
    ScriptedAgent,
    both_sides,
)
```

Add this test right after `test_an_ended_play_writes_nothing_and_answers_its_outcome` (before `class Died`):

```python
def test_an_exiting_launch_prints_its_output_and_writes_no_result() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [Exits(1, "You've hit your session limit\n")]}).play(argv, CWD, LOG)

    assert (outcome, result.exists()) == (Outcome(argv, 1, False, 0.0, LOG), False)
    assert LOG.read_text(encoding="utf-8").splitlines()[-1] == "You've hit your session limit"
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py -k exiting`
Expected: collection error, `ImportError: cannot import name 'Exits' from 'tests.fakes.scripted_agent'`.

- [ ] **Step 3: Implement `Exits`**

In `tests/fakes/scripted_agent.py`, insert after `class Ends` (before `@dataclass(frozen=True) class Acts`):

```python
@dataclass(frozen=True)
class Exits:
    """Write no result file, append `output` to `stdout_path` (its folders made), and exit `code`."""

    code: int
    output: str
```

In `class Acts`, change the field:

```python
    then: Passes | Answers | Garbles | Ends | Exits = Passes()
```

Change `Play`:

```python
Play = Passes | Answers | Garbles | Ends | Acts | Exits
"""What the agent does on one launch."""
```

In `ScriptedAgent.play`, right after

```python
        if isinstance(chosen, Ends):
            return chosen.outcome
```

insert:

```python
        if isinstance(chosen, Exits):
            stdout_path.parent.mkdir(parents=True, exist_ok=True)
            with stdout_path.open("a", encoding="utf-8") as log:
                log.write(chosen.output)
            return Outcome(argv, chosen.code, False, 0.0, stdout_path)
```

Update the two docstrings so the contract names `Exits`:
- In the class docstring of `ScriptedAgent`, replace `An `Acts` launch calls its effect, then plays its `then` (see `Acts`).`
  with `An `Acts` launch calls its effect, then plays its `then` (see `Acts`); an `Exits` launch prints its output and
  exits its code (see `Exits`).` (wrap at 120 columns as the file does).
- In `play`'s docstring, replace the sentence `` `Ends` writes nothing and answers its outcome. `` with
  `` `Ends` writes nothing and answers its outcome. `Exits` writes no result file, appends its `output` to
  `stdout_path` (its folders made) and answers `Outcome(argv, code, False, 0.0, stdout_path)`. `` (re-wrap the paragraph
  to stay under the 140-column ruff limit).

- [ ] **Step 4: Run the test to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: all pass, the new one included.

- [ ] **Step 5: Gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "test(fakes): the scripted agent exits with an output" \
  -m "The card names tests/acceptance/test_edges.py for the test; ScriptedAgent's own tests live in tests/modules/harness/application/test_scripted_agent.py, so the code wins." \
  -m "Plan-Hash: <the plan_hash of your brief>"
```

---

### Task 2 (part A, RC.35a): `test_walk_task.py` runs the real code

**Files:**
- Modify: `tests/modules/workflow/application/wired.py` (imports; `wired` signature, docstring, `fake_edges` call)
- Modify: `tests/modules/workflow/application/task_walk.py` (import of `field`; `TASK_STEPS` after `TASK_AGENT_ROLES`;
  `statuses` and `Kept` at the end)
- Rewrite: `tests/modules/workflow/application/test_walk_task.py`
- Modify: `docs/project/engine-test-map/test_engine.md:137-141` and `:174-178`
- Modify: `docs/project/engine-deviations.md:604-609` (the pins of "A busy journal after the agent's run still triggers
  the stop")

**Interfaces:**
- Consumes: `Exits(code, output)` from Task 1; from `task_walk.py` (RC.34) `tasking`, `walk`, `saved`, `turn_phase`,
  `steps_after`, `events_after`, `roles`, `briefs`, `summary`, `task_git`, `task_plays`, `CARD_ID`, `COMMANDS`,
  `PLAN_HASH`, `STORY`, `TASK_AGENT_ROLES`, `_events` (private, used only inside `task_walk.py`).
- Produces (Task 3 uses `Kept`):
  - `wired(..., sleeper: FakeSleeper | None = None) -> Wired`;
  - `TASK_STEPS: tuple[str, ...]`;
  - `statuses(w: Wired, seq: int = 0, run_id: str = "run-1") -> list[str]`;
  - `@dataclass class Kept: w: Wired | None = None; run_id: str = "run-1"; saved: list[SavedCheckpoint]`; calling it
    appends `saved(self.w, self.run_id)`; `AssertionError` when `w` is still `None`.

- [ ] **Step 1: Record the ids before**

Run:
```bash
timeout 300 uv run pytest --collect-only -q tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_exactly_once.py | grep '::' > /tmp/rc35-before.txt; wc -l /tmp/rc35-before.txt
```
Expected: `34 /tmp/rc35-before.txt`.

- [ ] **Step 2: `wired(sleeper=)`**

In `tests/modules/workflow/application/wired.py`, add the import after the `FakeProcessLauncher` import:

```python
from tests.fakes.fake_sleeper import FakeSleeper
```

Add the keyword as the last parameter of `wired`:

```python
    now: datetime = NOW,
    sleeper: FakeSleeper | None = None,
) -> Wired:
```

Replace the docstring paragraph that starts `` `git` scripts `FakeGitPort` `` and ends `With no cards no project is
registered.` with:

```
    `git` scripts `FakeGitPort`; `files` are written (a `str` as UTF-8, `bytes` as they are), `folders` made and `links`
    made as symlinks to their values, parents made; `folders` are the directories `FakeCommandRunner` knows, and
    `commands` its answers; `plays` script the `ScriptedAgent` the launcher plays; the clock reads `now`; `sleeper`,
    when given, is the edges' `FakeSleeper` as it is (not bound to the clock), otherwise `fake_edges`' own. Given
    `cards` are put, in order, with their ids, on the board of a project registered at `REPO`, through the real `init`
    and `add` and `workflow_board.set_status`; ids drawn later are fresh and never equal a given one. With no cards no
    project is registered.
```

In the `fake_edges(...)` call, add after `launcher=FakeProcessLauncher(agent=agent),`:

```python
        **({} if sleeper is None else {"sleeper": sleeper}),
```

`tasking(**given)` passes `sleeper` through unchanged. `busy` is not added: no row here holds the repository lock.

- [ ] **Step 3: `TASK_STEPS`, `statuses`, `Kept` in `task_walk.py`**

Change `from dataclasses import dataclass` to:

```python
from dataclasses import dataclass, field
```

After the `TASK_AGENT_ROLES` constant and its docstring, add:

```python
TASK_STEPS = ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "verify", "mark_done")
"""The steps of a `task` walk, in order."""
```

At the end of the file, add:

```python


def statuses(w: Wired, seq: int = 0, run_id: str = "run-1") -> list[str]:
    """The `status` of every `subtask_upsert` event of the run above `seq`, in order."""
    return [row.payload["status"] for row in _events(w, run_id) if row.seq > seq and row.kind == "subtask_upsert"]


@dataclass
class Kept:
    """A capture of a run's latest checkpoint at a launch: called (as an `Acts` effect), it appends `saved(w, run_id)`
    to `saved`. `w` is set by the test once `tasking` built it. At a launch of an agent phase the latest checkpoint is
    that phase's turn, so `saved[i]` is the turn of the i-th kept launch. Called with no `w`, it raises
    `AssertionError`."""

    w: Wired | None = None
    run_id: str = "run-1"
    saved: list[SavedCheckpoint] = field(default_factory=list)

    def __call__(self) -> None:
        if self.w is None:
            raise AssertionError("Kept was called before the test set its w")
        self.saved.append(saved(self.w, self.run_id))
```

(Inside `__call__`, `saved` is the module function: a class attribute does not shadow a name in a method's scope.)

- [ ] **Step 4: Rewrite `test_walk_task.py`**

Replace the whole of `tests/modules/workflow/application/test_walk_task.py` with:

```python
"""Use case: walk one subtask through the whole `task` workflow, on the real controller over the edge fakes, in a held
run."""

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

import pytest

from tests.fakes.edges import NOW
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.scripted_agent import Acts, Answers, Exits, Passes, Play
from tests.modules.workflow.application.services.integrate_answers import counted, origin_probe, refs_argv
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    COMMANDS,
    PLAN_HASH,
    STORY,
    TASK_AGENT_ROLES,
    TASK_STEPS,
    Kept,
    briefs,
    events_after,
    roles,
    saved,
    statuses,
    steps_after,
    summary,
    task_git,
    task_plays,
    tasking,
    turn_phase,
    walk,
)
from tests.modules.workflow.application.wired import REPO, WT
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import AgentSettings
from unlit.modules.workflow.domain.errors import GitError
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN

TASK_AGENT_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
BROKEN_REFS = GitError("fatal: not a git repository", argv=list(refs_argv(str(REPO))), exit_code=128)
LINTED = Answers({"verification": {"full_suite": list(COMMANDS), "typecheck": "uv run mypy", "lint": ["uv run ruff check"]}})
LIMIT_LINE = "You've hit your session limit\n"


class StoppingSleeper(FakeSleeper):
    """A sleeper that triggers `stop` for the story on its first sleep."""

    def __init__(self, stop: StopSignal) -> None:
        super().__init__()
        self.stop = stop

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.stop.trigger(STORY)


def acting(effect: Callable[[], None]) -> dict[str, list[Play]]:
    """Every agent phase of `task` calling `effect` at its launch, then playing its `task_plays()` play (or passing)."""
    base = task_plays()
    return {phase: [Acts(effect, base[phase][0] if phase in base else Passes())] for phase in TASK_AGENT_PHASES}


def stamps(w: Any, status: str, key: str) -> list[datetime]:
    """The `key` time of every step event recorded `status` in the run, in order."""
    return [
        datetime.fromisoformat(row.payload[key]) for row in events_after(w, 0)
        if row.kind == "phase_upsert" and row.payload.get("kind") == "deterministic" and row.payload["status"] == status
    ]


def turn_timeout(agent: dict[str, Any]) -> float:
    return (agent.get("current_turn") or agent["queue"][0])["timeout"]


def named_base(brief: str) -> str:
    return brief.split("\n## base_branch\n", 1)[1].split("\n", 1)[0]


def test_a_task_walk_runs_every_phase_in_order_and_ends_done():
    w = tasking()

    result, _ = walk(w)

    found = summary(result)
    assert (found.status, found.warnings, found.failed_phase) == ("done", [], None)
    assert (roles(w), steps_after(w, 0)) == (list(TASK_AGENT_ROLES), list(TASK_STEPS))
    assert (saved(w).checkpoint.reason, saved(w).seq, statuses(w)) == ("done", 14, ["done"])
    assert w.app.workflow_board.show(CARD_ID, repo_dir=REPO).status == "done"


_ORIGIN = {
    origin_probe(str(REPO)): f"{'a' * 40}\n",
    counted(str(WT), "origin/main"): "1\n",
}


@pytest.mark.parametrize("git, named", [
    pytest.param({}, "main", id="with no origin the briefs name the base"),
    pytest.param(_ORIGIN, "origin/main", id="the briefs name the ref the card was cut from"),
])
def test_the_coder_and_the_reviewer_measure_the_card_against_the_ref_it_was_cut_from(git, named):
    w = tasking(git={**task_git(), **git})

    result, _ = walk(w)

    found = [named_base(text) for text in briefs(w, "implement") + briefs(w, "review")]
    assert (summary(result).status, found) == ("done", [named, named])


def test_verify_runs_the_cards_commands_then_the_explore_phases_own():
    w = tasking(plays={"explore": [LINTED]})

    result, _ = walk(w)

    assert (summary(result).status, [argv for argv, _, _ in w.fakes.commands.calls]) == (
        "done", [["uv", "run", "pytest", "-q"], ["uv", "run", "mypy"], ["uv", "run", "ruff", "check"]])


def test_every_step_is_stamped_by_the_walks_clock():
    w = tasking(plays=acting(lambda: w.fakes.clock.advance(60)))

    result, _ = walk(w)

    expected = [NOW + timedelta(seconds=seconds) for seconds in (0, 60, 60, 300, 300, 420, 420)]
    assert (summary(result).status, stamps(w, "started", "started_at"), stamps(w, "done", "ended_at")) == (
        "done", expected, expected)


def test_every_agent_turn_outlives_the_launcher_timeout():
    kept = Kept()
    w = tasking(plays=acting(kept))
    kept.w = w

    result, _ = walk(w, agents=AgentSettings("direct", harness_timeout=3600.0))

    assert (summary(result).status, [turn_phase(each) for each in kept.saved]) == ("done", list(TASK_AGENT_PHASES))
    assert min(turn_timeout(each.checkpoint.agent) for each in kept.saved) >= 3600.0 + LAUNCHER_MARGIN.total_seconds()
    assert [call[3] for call in w.fakes.launcher.calls] == [3600.0] * 7


BEFORE_IMPLEMENT = ["explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder"]
STEPS_BEFORE_IMPLEMENT = ["worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit"]
BLOCKED_CODER = Answers({"blocked": True, "blocked_reason": "the baseline suite was already red", "plan_hash": PLAN_HASH})
REVIEW_BLOCKER = Answers({"commit_count": 1, "tagged_count": 1, "plan_hash": PLAN_HASH,
                          "unresolved_blockers": ["the shim is untested"]})


@pytest.mark.parametrize("given, then, wrote", [
    pytest.param({"plays": {"implement": [BLOCKED_CODER]}},
                 ("escalated", "implement", "phase 'implement' gate 'implement_blocked_gate' failed: blocked=implement, "
                  "detail=the baseline suite was already red"),
                 (BEFORE_IMPLEMENT, STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False),
                 id="a blocked coder escalates at implement and review never runs"),
    pytest.param({"plays": {"review": [REVIEW_BLOCKER]}},
                 ("escalated", "review", "phase 'review' gate 'review_blockers_gate' failed: blocked=review, "
                  "detail=review left 1 unresolved blocker(s): the shim is untested"),
                 (list(TASK_AGENT_ROLES), STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False),
                 id="a reviewer blocker escalates at review and verify never runs"),
    pytest.param({"git": {**task_git(), refs_argv(str(REPO)): BROKEN_REFS}},
                 ("escalated", "worktree", f"GitError: {BROKEN_REFS}"),
                 ([], ["worktree"], "escalated", None, ["escalated"], False),
                 id="an ordinary step error escalates and never triggers the stop"),
])
def test_walk_task_escalates(given, then, wrote):
    stop = StopSignal()
    w = tasking(**given)

    result, _ = walk(w, stop=stop)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == then
    assert (roles(w), steps_after(w, 0), saved(w).checkpoint.reason, turn_phase(saved(w)), statuses(w),
            stop.stop_requested()) == wrote


def _explore_stops(stop: StopSignal) -> dict[str, Any]:
    return {"plays": {"explore": [Acts(lambda: stop.trigger(STORY))]}}


def _nothing(stop: StopSignal) -> dict[str, Any]:
    stop.trigger(STORY)
    return {}


def _limit_stops(stop: StopSignal) -> dict[str, Any]:
    return {"sleeper": StoppingSleeper(stop), "plays": {"explore": [Exits(1, LIMIT_LINE), Passes()]}}


@pytest.mark.parametrize("given, when, then, wrote", [
    pytest.param(_explore_stops, {},
                 ("stopped", "mark_in_progress", "stopped before mark_in_progress"),
                 (["explorer"], ["worktree"], "parked", "mark_in_progress", ["stopped"], 2),
                 id="a stop during explore's dispatch parks before mark_in_progress"),
    pytest.param(_nothing, {},
                 ("stopped", "worktree", "stopped before worktree"),
                 ([], [], "parked", "worktree", ["stopped"], 0),
                 id="a stop already triggered runs no phase"),
    pytest.param(_limit_stops, {"agents": AgentSettings("direct", max_limit_wait_hours=1.0)},
                 ("stopped", "explore", "stopped before explore"),
                 (["explorer"], ["worktree"], "parked", "explore", ["stopped"], 2),
                 id="a stop during a usage-limit wait parks before the same phase"),
])
def test_walk_task_stops(given, when, then, wrote):
    stop = StopSignal()
    w = tasking(**given(stop))

    result, _ = walk(w, stop=stop, **when)

    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == then
    assert (roles(w), steps_after(w, 0), saved(w).checkpoint.reason, turn_phase(saved(w)), statuses(w),
            saved(w).seq) == wrote
    assert len(w.fakes.sleeper.sleeps) == (1 if given is _limit_stops else 0)
```

`test_walk_task_is_busy` goes whole (spec §6a). Each of its rows is listed in the commit body below.

- [ ] **Step 5: Run the file**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_task.py --durations=5`
Expected: `12 passed` (about 14 s; each walk is a whole real `task` walk; the slowest rows take over 1 s and are named
in the report).

- [ ] **Step 6: Flip checks (Review Focus 2)**

Do each flip below one at a time. Run the one test it touches and see it FAIL, showing the real value. Then restore it.
- done row: `list(TASK_STEPS)` → `list(TASK_STEPS[:-1])`;
- each escalation row: its `failed_phase` (`"implement"` → `"review"`, `"review"` → `"implement"`, `"worktree"` →
  `"verify"`);
- each stop row: its `before_phase` (`"mark_in_progress"` → `"worktree"`, `"worktree"` → `"explore"`, `"explore"` →
  `"worktree"`);
- the base-ref row: `"origin/main"` → `"main"`;
- the clock row: the last entry `420` → `421`;
- the timeout row: `[3600.0] * 7` → `[1800.0] * 7`.
A row that still passes when flipped proves nothing: fix its `given` until the flip fails.

- [ ] **Step 7: Map rows of `test_engine.md`**

First confirm that every target exists:
```bash
grep -n "def test_a_journal_busy_from_the_runner_propagates\|def test_a_journal_busy_from_the_step_runner_propagates" tests/modules/workflow/adapters/test_workflow_compiler.py
grep -n "def test_a_busy_journal_triggers_the_stop_and_propagates\|def test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation\|def test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status\|def test_a_busy_status_record_triggers_the_stop" tests/modules/workflow/adapters/test_pygents_engine.py
grep -n "def test_a_busy_refusal_is_journal_busy" tests/modules/workflow/adapters/test_runstore_journal.py
```
Expected: 7 lines found (`C` is `test_workflow_compiler.py` and `T` is `test_pygents_engine.py` in the file's header).

In `docs/project/engine-test-map/test_engine.md`, replace lines 137-141 (the five rows that name
`W::test_walk_task_is_busy`) with:

```
| `test_a_busy_store_error_from_an_agent_phase_stops_the_walk_without_writing:2814` | reshaped | `T::test_a_busy_journal_triggers_the_stop_and_propagates`, `T::test_a_busy_journal_with_no_stop_propagates`, `C::test_a_journal_busy_from_the_runner_propagates` | a busy agent phase record propagates out of the runner and triggers the stop; no edge fake reaches the real journal's busy answer, so there is no walk-level row |
| `test_a_busy_store_error_from_a_critic_never_loops_back:2862` | reshaped | `C::test_a_journal_busy_from_the_runner_propagates` | a busy `review` whose on-fail is a `Goto` propagates and never loops back |
| `test_a_busy_done_record_of_a_step_stops_the_walk_without_writing:2903` | reshaped | `C::test_a_journal_busy_from_the_step_runner_propagates` | |
| `test_a_busy_turn_checkpoint_stops_the_walk_without_writing:2944` | reshaped | `T::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`, `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` | a busy checkpoint write is `JournalBusy` and triggers the stop |
| `test_a_busy_parked_checkpoint_stops_the_walk_without_writing:2986` | reshaped | `T::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`, `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` | a busy checkpoint write is `JournalBusy` and triggers the stop |
```

Replace the prose bullet at lines 174-178:

```
- `T::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`,
  `T::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`,
  `T::test_a_busy_status_record_triggers_the_stop`, `T::test_a_busy_stopped_status_propagates_and_keeps_the_first_primary`
  and the row `a busy status record after a clean run triggers the stop` of `W::test_walk_task_is_busy`: a busy write
  after the agent's run (deviation "A busy journal after the agent's run still triggers the stop").
```

with:

```
- `T::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`,
  `T::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`,
  `T::test_a_busy_status_record_triggers_the_stop` and
  `T::test_a_busy_stopped_status_propagates_and_keeps_the_first_primary`: a busy write after the agent's run
  (deviation "A busy journal after the agent's run still triggers the stop").
```

In `docs/project/engine-deviations.md`, section "A busy journal after the agent's run still triggers the stop", the
**Differs from.** bullet (lines 604-609) still names the dropped row. Replace

```
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_status_record_triggers_the_stop` and the row
  `a busy status record after a clean run triggers the stop` of
  `tests/modules/workflow/application/test_walk_task.py::test_walk_task_is_busy`.
```

with

```
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_status_record_triggers_the_stop` and
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_stopped_status_propagates_and_keeps_the_first_primary`.
```

(the preceding line stays `` `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`, ``).
Then `grep -rn "test_walk_task_is_busy\|test_an_adoption_whose_record_fails" docs/project` must print nothing once
Task 3 is done (after Task 2 only `test_exactly_once.md:43` remains).

Read these rows and change only a note that is now false: `test_dispatch.md:74` (it names `test_walk_task_stops` for
the limit-wait row, which is still true: leave it), `test_compile.md:100`, `test_verify.md:121`,
`test_stale_base.md:82`, `test_task.md:12,54`, `test_stop_bridge.md:30`, `README.md:238`. The planner read each, and
each still names a kept function with a true note.

- [ ] **Step 8: Run the architecture meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture`
Expected: all green (`test_exactly_once.md:43` still names a test that exists until Task 3). If
`test_map_rows_name_real_tests.py` lists a `test_engine.md` line, fix that row.

- [ ] **Step 9: Gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit**

```bash
git add tests/modules/workflow/application/wired.py tests/modules/workflow/application/task_walk.py \
  tests/modules/workflow/application/test_walk_task.py docs/project/engine-test-map/test_engine.md \
  docs/project/engine-deviations.md
git commit -m "tests(workflow): walk_task runs the real code" -m "$(cat <<'EOF'
Dropped: test_walk_task_is_busy[a busy agent phase record stops the walk without writing]: moved to tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_journal_busy_from_the_runner_propagates, tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_journal_triggers_the_stop_and_propagates
Dropped: test_walk_task_is_busy[a busy critic record never loops back]: moved to tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_journal_busy_from_the_runner_propagates
Dropped: test_walk_task_is_busy[a busy step done record stops the walk]: moved to tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_journal_busy_from_the_step_runner_propagates
Dropped: test_walk_task_is_busy[a busy turn checkpoint stops the walk]: moved to tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation, tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy
Dropped: test_walk_task_is_busy[a busy parked checkpoint stops the walk]: moved to tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status, tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy
Dropped: test_walk_task_is_busy[a busy status record after a clean run triggers the stop]: moved to tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_status_record_triggers_the_stop

Code wins: the old reasons() == ["turn"] * 14 + ["done"] becomes the latest reason "done" and saved(w).seq == 14 (seq counts the card's checkpoints in the run from 0); the stop rows' ["turn", "turn", "parked"] becomes seq == 2, and ["parked"] seq == 0.
Code wins: wired(sleeper=) gives the edges a FakeSleeper as it is; the limit row's StoppingSleeper uses it.
Code wins: the usage-limit row exits with Exits(1, "You've hit your session limit\n"), which the real limit wait reads; Ends cannot be built in a workflow test.
Code wins: the base-ref row needs only origin_probe and counted(origin/main); the real WorktreeService asks nothing more.
EOF
)" -m "Plan-Hash: <the plan_hash of your brief>"
```

---

### Task 3 (part B, RC.35b): `test_walk_exactly_once.py` runs the real code

**Files:**
- Modify: `tests/modules/workflow/application/task_walk.py` (import of the run head models; `walk` signature,
  docstring and hold; `headed`, `attempt_statuses`, `agent_rows` at the end)
- Rewrite: `tests/modules/workflow/application/test_walk_exactly_once.py`
- Modify: `docs/project/engine-test-map/test_exactly_once.md` (Finding 2, row `store.latest_checkpoint`, `Tests`
  preamble, row at line 43), `docs/project/engine-test-map/test_resume.md:18`

**Interfaces:**
- Consumes: `Kept`, `statuses`, `TASK_STEPS` (Task 2); `tasking`, `saved`, `turn_phase`, `head_seq`, `steps_after`,
  `roles`, `summary`, `task_plays`, `crash`, `Crash`, `GREEN`, `PLAN_PATH`, `CARD_ID`, `STORY`, `TASK_AGENT_ROLES` (RC.34).
- Produces:
  - `walk(w: Wired, *, run_id: str = "run-1", **changes: Any) -> tuple[WalkSubtaskResult, RunPlace]`;
  - `headed(w: Wired, run_id: str = "run-1") -> None`;
  - `attempt_statuses(w: Wired, phase: str, run_id: str = "run-1") -> list[str]`;
  - `agent_rows(w: Wired, phase: str, run_id: str = "run-1") -> list[str]`.

- [ ] **Step 1: Write the new `test_walk_exactly_once.py` (it fails: the helpers do not exist yet)**

Replace the whole of `tests/modules/workflow/application/test_walk_exactly_once.py` with:

```python
"""Use case: an agent phase that finished before a crash is adopted on resume instead of dispatched again, exactly once,
on the real controller over the edge fakes, in a held run whose head is recorded."""

import dataclasses
import json

import pytest

from tests.fakes.scripted_agent import Acts, Answers, Passes
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    GREEN,
    PLAN_PATH,
    STORY,
    TASK_AGENT_ROLES,
    Crash,
    Kept,
    agent_rows,
    attempt_statuses,
    crash,
    head_seq,
    headed,
    roles,
    saved,
    steps_after,
    summary,
    task_plays,
    tasking,
    turn_phase,
    walk,
)
from tests.modules.workflow.application.wired import WT
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.adoption import reused_warning
from unlit.modules.workflow.contract import Adoption, SavedCheckpoint
from unlit.modules.workflow.domain.dispatch import RESULT_NAME

SPEC_FLOOR = Adoption("spec", 0, "run-1", 0)
KILLED_AT_VALIDATE_SPEC = {"validate_spec": [Acts(crash), Passes()]}


def with_floor(checkpoint: SavedCheckpoint, floor: Adoption | None) -> SavedCheckpoint:
    """`checkpoint`, its floor replaced by `floor`."""
    return dataclasses.replace(checkpoint, checkpoint=dataclasses.replace(checkpoint.checkpoint, floor=floor))


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


def kept_at_spec(**given):
    """A walk whose `spec` launch is kept and whose `validate_spec` launch dies once, its run's head recorded, and the
    capture: the spec turn is `kept.saved[0]` once the walk has died."""
    kept = Kept()
    w = tasking(plays={"spec": [Acts(kept)], **KILLED_AT_VALIDATE_SPEC}, **given)
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    return w, kept


def test_a_crash_after_the_dispatch_returned_adopts_on_resume():
    w, kept = kept_at_spec()

    result, run = walk(w, resume_from=kept.saved[0])

    found = summary(result)
    reused = json.loads((run.folder / CARD_ID / "spec.1" / RESULT_NAME).read_text(encoding="utf-8"))
    assert (turn_phase(kept.saved[0]), kept.saved[0].checkpoint.floor) == ("spec", SPEC_FLOOR)
    assert (found.status, found.warnings) == ("done", [reused_warning("spec", 1, "run-1")])
    assert (roles(w).count("spec_author"), found.results["spec"]) == (1, reused)


def test_a_crash_after_the_done_row_does_not_dispatch_again():
    w, kept = kept_at_spec()
    rows = agent_rows(w, "spec")

    result, _ = walk(w, resume_from=kept.saved[0])

    found = summary(result)
    assert rows == ["started", "done"]
    assert (found.status, found.warnings, roles(w).count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-1")], 1)


def test_a_crash_after_the_last_agent_phase_adopts_and_the_walk_completes():
    kept = Kept()
    w = tasking(plays={"review": [Acts(kept, task_plays()["review"][0])]}, commands=[(["uv"], Crash())])
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    w.fakes.commands.answers = [(["uv"], GREEN)]
    mark = head_seq(w)

    result, _ = walk(w, resume_from=kept.saved[0])

    found = summary(result)
    assert (found.status, found.warnings) == ("done", [reused_warning("review", 1, "run-1")])
    assert (roles(w).count("reviewer"), steps_after(w, mark)) == (1, ["verify", "mark_done"])


def test_a_second_crash_before_the_adopted_phase_finishes_still_adopts():
    w, kept = kept_at_spec()
    walk(w, resume_from=kept.saved[0], stop=triggered())
    parked = saved(w)

    result, _ = walk(w, resume_from=parked)

    found = summary(result)
    assert (parked.checkpoint.reason, turn_phase(parked), parked.checkpoint.floor) == ("parked", "spec", SPEC_FLOOR)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-1")], 1)


def test_a_relaunch_adopts_once_from_the_earlier_run():
    w, kept = kept_at_spec()
    headed(w, "run-2")

    result, _ = walk(w, run_id="run-2", resume_from=kept.saved[0])

    found = summary(result)
    assert (found.status, found.warnings) == ("done", [reused_warning("spec", 1, "run-1")])
    assert (agent_rows(w, "spec", "run-2"), attempt_statuses(w, "spec", "run-2")) == (["done"], [])
    assert roles(w).count("spec_author") == 1


def test_a_damaged_result_is_declined_and_dispatched_again():
    w, kept = kept_at_spec()
    (w.app.ports.harness.run_folders.run_folder("run-1") / CARD_ID / "spec.1" / RESULT_NAME).write_bytes(b"not json")

    result, _ = walk(w, resume_from=kept.saved[0])

    [warning] = summary(result).warnings
    assert (summary(result).status, roles(w).count("spec_author")) == ("done", 2)
    assert warning.startswith("phase 'spec': attempt 1 of run run-1 was not reused (")
    assert warning.endswith("); dispatching again")


def test_a_step_caught_in_the_window_runs_again():
    w = tasking(commands=[(["uv"], Crash())])
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    w.fakes.commands.answers = [(["uv"], GREEN)]
    mark = head_seq(w)

    result, _ = walk(w, resume_from=killed)

    assert (turn_phase(killed), killed.checkpoint.floor) == ("verify", None)
    assert (summary(result).status, steps_after(w, mark)[0]) == ("done", "verify")
    assert roles(w) == list(TASK_AGENT_ROLES)


def test_a_carried_adoption_does_not_outlive_a_step_head():
    stop = StopSignal()
    w = tasking(plays={"explore": [Passes(), Acts(lambda: stop.trigger(STORY))]})
    headed(w)
    walk(w)
    (WT / PLAN_PATH).unlink()
    headed(w, "run-2")
    walk(w, run_id="run-2", stop=stop)
    parked = saved(w, "run-2")

    result, _ = walk(w, run_id="run-2", resume_from=with_floor(parked, SPEC_FLOOR))

    found = summary(result)
    assert turn_phase(parked) == "mark_in_progress"
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 2)


def test_a_crash_mid_dispatch_dispatches_again():
    w = tasking(plays={"spec": [Acts(crash), Passes()]})
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    attempts = attempt_statuses(w, "spec")

    result, _ = walk(w, resume_from=killed)

    found = summary(result)
    assert (killed.checkpoint.floor, attempts) == (SPEC_FLOOR, ["started"])
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 2)


def test_a_phase_finished_in_the_relaunch_is_adopted_from_it_not_dispatched_again():
    kept = Kept(run_id="run-2")
    w = tasking(plays={"spec": [Acts(crash), Acts(kept)], **KILLED_AT_VALIDATE_SPEC})
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    headed(w, "run-2")
    with pytest.raises(Crash):
        walk(w, run_id="run-2", resume_from=saved(w))

    result, _ = walk(w, run_id="run-2", resume_from=kept.saved[0])

    found = summary(result)
    assert kept.saved[0].checkpoint.floor == Adoption("spec", 0, "run-2", 0)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-2")], 2)


def test_a_looped_phase_dispatches_every_iteration_and_is_never_adopted():
    w = tasking(plays={
        "validate_spec": [Answers({"blockers": True, "reason": "the spec skips the read shim"}), Passes()],
        "spec": [Passes(), Acts(crash), Passes()],
    })
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)

    result, _ = walk(w, resume_from=killed)

    found = summary(result)
    assert killed.checkpoint.floor == Adoption("spec", 1, "run-1", 1)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 3)


def test_a_checkpoint_with_no_floor_dispatches_again():
    w, kept = kept_at_spec()

    result, _ = walk(w, resume_from=with_floor(kept.saved[0], None))

    found = summary(result)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 2)


def test_a_floorless_record_is_saved_again_with_a_fresh_floor():
    kept = Kept()
    w = tasking(plays={"spec": [Acts(kept), Acts(kept)], **KILLED_AT_VALIDATE_SPEC})
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)

    result, _ = walk(w, resume_from=with_floor(kept.saved[0], None))

    assert summary(result).status == "done"
    assert kept.saved[1].checkpoint.floor == Adoption("spec", 0, "run-1", 1)


def test_a_parked_walk_dispatches_the_next_phase_once():
    stop = StopSignal()
    w = tasking(plays={"spec": [Acts(lambda: stop.trigger(STORY))]})
    headed(w)
    parked_result, _ = walk(w, stop=stop)
    parked = saved(w)

    result, _ = walk(w, resume_from=parked)

    found = summary(result)
    assert (summary(parked_result).before_phase, parked.checkpoint.floor) == (
        "validate_spec", Adoption("validate_spec", 0, "run-1", 0))
    assert (found.status, found.warnings) == ("done", [])
    assert (roles(w).count("spec_critic"), roles(w).count("spec_author")) == (1, 1)


def test_a_mismatched_adoption_is_discarded():
    w = tasking(plays=KILLED_AT_VALIDATE_SPEC)
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)

    result, _ = walk(w, resume_from=with_floor(killed, SPEC_FLOOR))

    found = summary(result)
    assert turn_phase(killed) == "validate_spec"
    assert (found.status, found.warnings, roles(w).count("spec_critic")) == ("done", [], 2)
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_exactly_once.py`
Expected: collection error, `ImportError: cannot import name 'agent_rows' from
'tests.modules.workflow.application.task_walk'`.

- [ ] **Step 3: `walk(run_id=)` in `task_walk.py`**

Replace the head of `walk` and its hold:

```python
def walk(w: Wired, *, run_id: str = "run-1", **changes: Any) -> tuple[WalkSubtaskResult, RunPlace]:
    """`SUBTASK` walked once by `w.workflow` in the run `run_id`, held for the walk by `running(w, run_id)`: the walk's
    result and the run's place. The command is a `task` walk of `STORY` in `REPO` with the `direct` launcher,
    `COMMANDS`, `CARD` and `GATE_CONTEXT`, each field of `changes` replacing its own. A `BaseException` from the walk
    propagates once the hold is released."""
    with running(w, run_id) as run:
```

(The rest of the body is unchanged. `tasking` still holds and releases `run-1` only.)

- [ ] **Step 4: `headed`, `attempt_statuses`, `agent_rows` in `task_walk.py`**

Add this import after the `from tests.modules.workflow.application.wired import (...)` block (ruff's isort puts it
before the other `unlit.` imports):

```python
from unlit.bootstrap.runstore_run_records import Run, StoryRun, SubtaskRun
```

At the end of the file, add:

```python


def headed(w: Wired, run_id: str = "run-1") -> None:
    """Record the head of the run `run_id` as the `runs` module records it before a walk: the run (a `task` run of `REPO`
    on `BASE`), the story `STORY` and `SUBTASK` under it, through `w`'s run records in a hold of the run. A walk adopts
    only from a run whose head is recorded."""
    records = w.app.ports.runs.records
    with running(w, run_id):
        records.record_run(Run(id=run_id, workflow="task", repo_dir=REPO, base_branch=BASE, branch_prefix="m1"))
        records.record_story(StoryRun(card_id=STORY, title=CARD.title, level=0))
        records.record_subtask(STORY, SubtaskRun(card_id=CARD_ID, branch=BRANCH, base_branch=BASE, worktree_path=WT))


def attempt_statuses(w: Wired, phase: str, run_id: str = "run-1") -> list[str]:
    """The `status` of every `attempt_upsert` event of `phase` in the run, in order."""
    return [row.payload["status"] for row in _events(w, run_id) if row.kind == "attempt_upsert" and row.phase == phase]


def agent_rows(w: Wired, phase: str, run_id: str = "run-1") -> list[str]:
    """The `status` of every agent `phase_upsert` event of `phase` in the run, in order."""
    return [
        row.payload["status"] for row in _events(w, run_id)
        if row.kind == "phase_upsert" and row.payload.get("kind") == "agent" and row.payload.get("name") == phase
    ]
```

Put `headed` before `statuses` if you want the run-shape helpers together. Order does not matter to the tests.

- [ ] **Step 5: Run the file**

Run: `timeout 400 uv run pytest -q tests/modules/workflow/application/test_walk_exactly_once.py --durations=5`
Expected: `15 passed` (about 25 s: most rows walk two or three times, so rows over 1 s are expected and named in the
report).

- [ ] **Step 6: Prove the head matters (Review Focus 3)**

Delete the `headed(w)` line inside `kept_at_spec` for one run. Run
`test_a_crash_after_the_dispatch_returned_adopts_on_resume` and see it FAIL, its warning saying
`its events cannot be read: JournalError: ...`. Then put the line back.

- [ ] **Step 7: Flip checks (Review Focus 2)**

Do each flip below one at a time. Run the test and see it FAIL, then restore:
- first row: `reused_warning("spec", 1, "run-1")` → `reused_warning("spec", 2, "run-1")`;
- damaged row: `("done", 2)` → `("done", 1)`;
- looped row: `Adoption("spec", 1, "run-1", 1)` → `Adoption("spec", 1, "run-1", 0)`;
- floorless row: `Adoption("spec", 0, "run-1", 1)` → `Adoption("spec", 0, "run-1", 0)`;
- window row: `steps_after(w, mark)[0]` expectation `"verify"` → `"mark_done"`;
- relaunch rows: `reused_warning("spec", 1, "run-2")` → `reused_warning("spec", 1, "run-1")`, and in
  `test_a_relaunch_adopts_once_from_the_earlier_run` `["done"]` → `["started", "done"]`;
- carried-adoption row: `[]` warnings → `[reused_warning("spec", 1, "run-1")]`.

- [ ] **Step 8: Map rows**

Confirm the target: `grep -n "def test_an_adopt_error_escalates" tests/modules/workflow/adapters/test_workflow_compiler.py`
(one line).

In `docs/project/engine-test-map/test_exactly_once.md`:

Replace line 43:
```
| `test_an_adopt_that_raises_escalates_like_a_dispatch_error:597` | reshaped | `WX::test_an_adoption_whose_record_fails_escalates_at_the_phase` | the adoption's `done` record raises |
```
with:
```
| `test_an_adopt_that_raises_escalates_like_a_dispatch_error:597` | reshaped | `tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_adopt_error_escalates` | an adoption that raises escalates at its phase; the real journal's `done` write cannot be made to raise from an edge, so there is no walk-level row |
```

Replace Finding 2 (lines 14-16):
```
2. The source run is read through the `RecordedRuns` port, here a fake folded from the earlier walks' journal writes
   (`Rig.record`); whether the journal file or the events are read is the adapter's
   ([test_dispatch.md](test_dispatch.md), Finding 6). None, by design.
```
with:
```
2. The source run is read through the `RecordedRuns` port over the real run store, whose replay needs the run's head:
   `WX` records it (`headed` in `tests/modules/workflow/application/task_walk.py`) as the `runs` module does before a
   walk; whether the journal file or the events are read is the adapter's
   ([test_dispatch.md](test_dispatch.md), Finding 6). None, by design.
```

Replace line 23 (the `store.latest_checkpoint` row) with:
```
| `store.latest_checkpoint` | `saved()` in `tests/modules/workflow/application/task_walk.py`, the card's latest checkpoint read through the run records of the real run store (`WX`); `Walked.latest()` in `tests/modules/workflow/walk_rig.py` for the files still on the rig, which keeps each checkpoint as the store does, its agent through `json.dumps` and `json.loads`; milestone 5 reads it from `runstore` |
```

In the `## Tests` preamble, replace `its `w` the step `plan_check`; a crash is a `BaseException` raised by the launcher or
a journal write.` with:
```
its `w` the step `plan_check` (here the window is `verify`'s: no step before `spec` calls an edge that can die); a crash
is a `BaseException` raised at a launch (`Acts(crash)`) or by the command runner in `verify`.
```

In `docs/project/engine-test-map/test_resume.md`, replace line 18 (the same `store.latest_checkpoint` row) with the
same new row text as above.

Read `test_resume.md:54,58,59` and `test_dispatch.md:41`. Each names a kept `WX` function, and the planner found the
notes still true. Leave them.

- [ ] **Step 9: Ids after, meta-tests, durations**

Run:
```bash
timeout 300 uv run pytest --collect-only -q tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_exactly_once.py | grep '::' > /tmp/rc35-after.txt
diff /tmp/rc35-before.txt /tmp/rc35-after.txt
timeout 300 uv run pytest -q tests/architecture
timeout 600 uv run pytest -q --durations=10 tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_exactly_once.py
```
Expected: the diff lists exactly 7 removed lines (the six `test_walk_task_is_busy[...]` ids and
`test_walk_exactly_once.py::test_an_adoption_whose_record_fails_escalates_at_the_phase`) and no added line;
architecture green; `27 passed`, the durations named in the report.

Recipe step 7 (nothing deleted): `grep -rlw walk_rig tests/` still lists `test_walk_declared.py` and others; leave
`walk_rig.py`, `services/worktree_answers.py`, the legacy fakes and `LEGACY_*` as they are.

- [ ] **Step 10: Gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 11: Commit**

```bash
git add tests/modules/workflow/application/task_walk.py tests/modules/workflow/application/test_walk_exactly_once.py \
  docs/project/engine-test-map/test_exactly_once.md docs/project/engine-test-map/test_resume.md
git commit -m "tests(workflow): walk_exactly_once, walk_task run the real code" -m "$(cat <<'EOF'
Dropped: test_an_adoption_whose_record_fails_escalates_at_the_phase: moved to tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_adopt_error_escalates

Code wins: a walk adopts only from a run whose head (run, story, subtask) is recorded; the runs module records it before a walk, so headed() in task_walk.py records it through the real run records, taking Run, StoryRun and SubtaskRun from unlit.bootstrap.runstore_run_records (an application test may not import the runs contract).
Code wins: walk(run_id=) holds the walk's run; the relaunch rows walk in run-2 after headed(w, "run-2").
Code wins: the old Faults(checkpoint=n) kill becomes a resume from a turn Kept at the spec launch: no edge is called at a checkpoint save, so a real walk cannot die there.
Code wins: the done-row window and the dispatch-returned window meet: no edge lies between the done row and the next turn's save.
Code wins: the second crash before the adopted phase finishes is a park (stop already triggered): no edge lies between the resumed spec turn's save and its adoption.
Code wins: the step window is verify's, not plan_check's: no step before spec calls an edge that can raise.
Code wins: mark_in_progress accepts the card walk 1 left done, so the carried-adoption row puts nothing back on the board.
EOF
)" -m "Plan-Hash: <the plan_hash of your brief>"
```

---

## Self-review against the spec

- §4.1 `Exits`: Task 1, its own commit, the test in the harness file (the code wins, named in the commit).
- §4.2 `wired(sleeper=)`: Task 2 Step 2; `busy` not added.
- §4.3 `TASK_STEPS`, `statuses`, `Kept` (Task 2); `walk(run_id=)`, `attempt_statuses`, `agent_rows` (Task 3); the
  "prove the capture first" check was settled by the planner (it works) and is re-proved by the timeout row in Task 2,
  whose seven kept turns name the seven agent phases.
- §5 rows: all 12 ids in Task 2 Step 4, including the limit row with `Exits` and `StoppingSleeper` and the clock row.
- §6 rows: all 15 ids in Task 3 Step 1. The capture idiom is `kept_at_spec`. The adoption drop is in the commit body.
  The head is the one addition the spec did not foresee ("Code wins: the run head").
- §6a drops: the six busy rows (Task 2 commit) and the adoption row (Task 3 commit); every target was confirmed to exist.
- §7 map rows: `test_engine.md` (Task 2 Step 7), `test_exactly_once.md` and `test_resume.md` (Task 3 Step 8).
- §9 recipe: before/after ids (Task 2 Step 1, Task 3 Step 9), flips (Task 2 Step 6, Task 3 Steps 6-7), durations
  and architecture (Task 3 Step 9), gates (each task).
- §11 split: Task 2 is RC.35a and Task 3 is RC.35b. Each ends in its own green commit, and part A comes first because
  part B uses `Kept`.
- The spec's `test_walk_task.py` timeout row asked for `len(kept.saved) == 7`. The plan asserts
  `[turn_phase(each) for each in kept.saved] == list(TASK_AGENT_PHASES)`, which is stronger: it covers the count and
  the order.
- The spec's mid-dispatch row reads `attempt_statuses(w, "spec") == ["started"]` before the resume. The plan reads it
  before the resume (the resumed walk adds rows).
- The spec's damaged-result row writes under `run.folder`. The walk that died returns no `RunPlace`, so the plan writes
  under `w.app.ports.harness.run_folders.run_folder("run-1")`, the folder `running(w)` yields.
<!-- task-pipeline: validated -->
