# RC.34 tests(workflow): walk_resume, walk_checked run the real code

Card `d42e8f2b`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 34, and "The
migration recipe".

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P**;
- the RC.33 spec in this tree, `docs/superpowers/specs/rc-33-tests-workflow-29f4057a.md`, cited as **RC.33 §n**.

## 1. Goal

After this card the two files

| File | Lines | Ids |
|---|---|---|
| `tests/modules/workflow/application/test_walk_resume.py` | 203 | 11 |
| `tests/modules/workflow/application/test_walk_checked.py` | 219 | 14 |

walk `CARD`'s subtask on the real `WorkflowController` built by `wired(...)` over the edge fakes, in a run held through
`running(w)`, and keep every path, function name and test id (no id is dropped, section 6). They assert only on a
`Result`, a raised `BaseException`, a real read (the run's checkpoints through `w.app.ports.runs.records`, the run's
events through `w.app.ports.runstore.events_reader`, a brief file, a file under `WT`), or what an edge fake recorded
(`ScriptedAgent.launches`, `FakeCommandRunner.calls`). Neither file imports `walk_rig.py`, `FakeBoardPort`, `FakeFiles`,
`FakeSuiteLogs`, `FakeCommandRunner` (directly) or `FakeGitPort` (directly) any more. Nothing in `unlit/` changes unless
a real-code test finds a bug (section 7).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Workflow tests keep `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper`, `FakeClock`; the other workflow fakes and the three journal mocks go | D §5.5 (line 436); P Story F, first paragraph |
| Edges are the ten of D §4.1 plus `Mock(spec=Reexec)`; no fake is added for `unlit`'s own code, disk or SQLite | D §4.1 (lines 215-228) |
| Disk and SQLite are real in `SANDBOX`; `conftest.py` empties it before every test | D §5.3 (lines 364-396) |
| The agent is `ScriptedAgent` behind `FakeProcessLauncher`; a scripted launcher result becomes a play, a scripted end `Ends(outcome)`, an assertion on `launcher.calls`/`.prompts` one on `agent.launches` and the brief file | D §5.4 (line 403); P recipe bullets |
| An assertion on a mocked journal becomes a read of the recorded run | P recipe bullets |
| A scripted `FakeBoardPort` state becomes cards on the real board | P recipe bullets |
| A failure of the outside world is injected at the edge, else a real sandbox condition; a fake-only case is deleted and named | D §3.1 (lines 80-88); recipe step 6 |
| A test keeps its path, function name and row ids; a gone id is listed under `Dropped:` | D §7 (lines 457-468) |
| `pytest --durations=10 <files>`: any test over 1 s is fixed or named | D §8 (line 488); recipe step 8 |
| A needed `ScriptedAgent` knob is its own small commit with a test | card "Out of scope" |
| No `#` comments; docstrings state the contract; no wall clock in tests | `CLAUDE.md`; `tests/architecture/test_no_wall_clock.py` |
| `walk_rig.py`, `helpers.py`, the `services/*_answers.py` files and every legacy fake stay (later cards use them; Task 51 deletes them) | P Task 51; RC.33 §2 |
| Where card, spec or plan and the code disagree about what exists, the code wins | card rules |

## 3. Files

| File | Action | `xarch where` |
|---|---|---|
| `tests/fakes/scripted_agent.py` | modify: the play `Acts` (section 4.1) | fake (edge support) |
| `tests/modules/harness/application/test_scripted_agent.py` | modify: two tests of `Acts` | test, integration tier |
| `tests/modules/workflow/application/task_walk.py` | create: the shared `task` walk support (section 4.2) | support, integration tier |
| `tests/modules/workflow/application/test_walk_resume.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_walk_checked.py` | modify | test, integration tier |

The card says the knob's test goes in `tests/acceptance/test_edges.py`; that file tests the app's edges, and
`ScriptedAgent`'s own tests live in `tests/modules/harness/application/test_scripted_agent.py`. The code wins: the `Acts`
tests go there, and the commit says so.

`task_walk.py` is new: `uv run xarch where tests/modules/workflow/application/task_walk.py` says "support, integration
tier", may import the workflow module's controller, services, logic, domain, ports, contract, `kernel/`, `bootstrap/`,
`tests/fakes/` and `tests/modules/workflow/`. Not `adapters/`, not another module's `contract/` or `domain/` (a
`RunCheckpoint` or an `EventRow` is read by attribute, never imported). Run `uv run xarch where` on every file before
editing it.

## 4. Observable behavior

`REPO`, `WT`, `BRANCH`, `BASE` are those of `wired.py` (`SANDBOX/repo`, `SANDBOX/repo/.claude/worktrees/m1/task-9`,
`m1/task-9`, `main`).

### 4.1 The play `Acts` (its own commit, first)

The old rig acted at a launch (raise a `Crash`, trigger a stop, write a file, change a git or checker answer).
`ScriptedAgent` has no such play, and `FakeProcessLauncher.answers` cannot target one phase. One knob covers all:

- `Acts(effect: Callable[[], None], then: Passes | Answers | Garbles | Ends = Passes())`, a frozen dataclass in
  `tests/fakes/scripted_agent.py`; `Play` becomes `Passes | Answers | Garbles | Ends | Acts`.
- Contract: on a launch whose play is `Acts`, the launch is recorded in `launches` first, then `effect()` is called,
  then `then` is played exactly as if it were the launch's play. An exception (any `BaseException`) raised by `effect`
  propagates out of `play`; the launch stays recorded, and no result file and no `stdout_path` line are written.
- The `ScriptedAgent` and `Acts` docstrings say this; nothing else of `ScriptedAgent` changes.

Tests (integration tier, as the file's other tests; they drive `ScriptedAgent.play` over a real brief file):

- `test_an_acting_launch_runs_its_effect_then_plays_its_then`: with `plays={"<phase>": [Acts(effect, Answers({...}))]}`
  the effect ran once after the launch was recorded (the effect reads `len(agent.launches) == 1`), and the result file
  holds the `Answers` payload.
- `test_an_effect_that_raises_propagates_and_writes_nothing`: an effect raising a test-local `BaseException` subclass
  comes out of `play`; `launches` holds the launch; the result path and `stdout_path` do not exist.

### 4.2 `task_walk.py`: the shared `task` walk

Tasks 35 and 36 (walk_task, walk_exactly_once, walk_declared, walk_subtask) walk `task` too, so the script lives in one
support file. Its contract:

- **Constants**, sandbox-valued: `STORY = "b4c2c86a"`; `CARD = Card(id="6215a331-2bbe-4093-b12c-242769c5049a",
  title="The engine's loop", status="in_progress")`, `CARD_ID`; `SUBTASK`, a frozen dataclass satisfying
  `SubtaskFacts` with `card_id=CARD_ID, branch=BRANCH, base_branch=BASE, worktree_path=WT` (as RC.33's
  `test_walk_integrate.py` defines it); `COMMANDS = ("uv run pytest -q",)`; `GREEN = CommandResult(0, "1 passed\n",
  "")`; `GATE_CONTEXT` (as in `walk_rig.py`); `CHECKER = ("chk --format findings",)`; `TASK_AGENT_ROLES` (as in
  `walk_rig.py`); `SPEC_PATH`, `PLAN_PATH` from `document_paths(<the real task workflow>, CARD)`; `PLAN_HASH`, the
  `plan_hash` of the plan bytes the walk commits (the `ScriptedAgent` plan text
  `"The scripted plan at <PLAN_PATH>.\n"` as `mark_validated` leaves it with the validated marker; read
  `logic/plan_check.py` and the `mark_validated` step for the exact bytes); `FIX_STATUS`, `HIDDEN_FLAGS`,
  `PROTECTED_LISTED`, `PROTECTED_IGNORED`, `PROTECTED_COMMITTED` as in `walk_rig.py` but over `str(WT)`;
  `class Crash(BaseException)`, a process death nothing may catch.
- **`task_git() -> dict`**: what git answers a `task` walk over the sandbox paths, the same keys as
  `walk_rig.clean_git()` (worktree add on the existing branch, no origin, the docs commit of `SPEC_PATH` and
  `PLAN_PATH` with the `Plan-Hash: PLAN_HASH` trailer, a check's fingerprint finding `unlit.toml` listed but not
  committed, nothing hidden, a clean fix status, a finished merge), built with the parameterized builders of
  `services/worktree_answers.py`, `services/integrate_answers.py` and `services/docs_commit_answers.py` over
  `str(REPO)`/`str(WT)`; an argv no builder makes over a given path is written out in the file (as RC.33 §4.5 wrote
  `LOCAL_BASE`). No key names `/abs/...`.
- **`task_plays() -> dict[str, list[Play]]`**: the plays a passing walk needs because `WT` is no `git` work tree:
  `implement` answers `{"plan_hash": PLAN_HASH}`, `review` answers `{"commit_count": 1, "tagged_count": 1,
  "plan_hash": PLAN_HASH}`. Every other phase passes.
- **`tasking(**given) -> Wired`**: `wired(git=task_git(), folders=[WT], commands=[(["uv"], GREEN)],
  plays=task_plays(), cards=[CARD])`, each keyword replaced by `given` (`plays` merged per phase over `task_plays()`).
  `CARD` is on the real board `in_progress`, so `mark_in_progress` and `mark_done` write the real board. Before it
  returns, `tasking` holds and releases `running(w)` once, so `run-1` is known to the run store: `read_run` raises
  `UnknownRunError` for a run with no `events` and no `runs` row, and `task_walk.py` may not import that runstore
  error to catch it.
- **`walk(w, *, controller=None, **changes) -> tuple[WalkSubtaskResult, RunPlace]`**: `SUBTASK` walked once in run
  `run-1`, held for the walk by `running(w)`, through `controller` (default `w.workflow`) with the command
  `WalkSubtask(workflow="task", story_id=STORY, subtask=SUBTASK, repo_dir=REPO, run=run, agents=AgentSettings("direct"),
  commands=COMMANDS, card=CARD, extra_context=GATE_CONTEXT)`, `changes` applied. A `BaseException` from the walk
  propagates after the hold is released.
- **`saved(w, run_id="run-1") -> SavedCheckpoint`**: the card's latest checkpoint in the run, read through
  `w.app.ports.runs.records.run_checkpoint(run_id, CARD_ID)` and rebuilt as the workflow contract's
  `SavedCheckpoint(run_id, card_id, seq, CheckpointRecord(workflow, digest, reason, agent, saved_at, Adoption(...) or
  None))`, as `bootstrap/workflow_subtask_walker.py` `_saved` does. No checkpoint raises `AssertionError`.
- **`head_seq(w, run_id="run-1") -> int`** and **`steps_after(w, seq)`, `agents_after(w, seq)`, `events_after(w, seq)`**:
  the run's events read through `w.app.ports.runstore.events_reader.read_run(run_id, None, None, None, None)`:
  `head_seq` the highest `seq` of the run (0 with none); `steps_after` the names of `phase_upsert` events above `seq`
  whose payload `kind` is the deterministic kind and `status` is `started`, in order; `agents_after` the same for the
  agent kind; `events_after` every event above `seq` except the run's hold bookkeeping (event kinds starting
  `lease_` or `claim_`): `walk` holds the run, and `hold_run` inserts `lease_acquired`
  (`unlit/modules/runstore/adapters/db_run_store.py`), so an unfiltered read is never empty after a walk. Read the
  `PhaseRun` payload (`unlit/modules/runs/domain/models.py`: `kind` `agent`/`deterministic`, `status` `started`
  first) and the event kinds in the code before writing these.
- **`roles(w) -> list[str]`** the role of every `w.agent.launches` entry; **`briefs(w, phase) -> list[str]`** the text
  of the brief of each launch of `phase`, in order.

Each walk is bracketed by `mark = head_seq(w)` before and `steps_after(w, mark)` after: what one old `Walked` held.

### 4.3 Mapping of every old read

| Old (rig) | New (real) |
|---|---|
| `Rig(...)` | `w = tasking(...)` |
| `rig.walk(**c)` / `.result` / `.summary` | `result, run = walk(w, **c)`; `result.summary` of a `SubtaskWalked` |
| `ends={"<role>": [Crash(), ...]}` | `plays={"<phase>": [Acts(raise Crash), <then>...]}` |
| `results={"spec_critic": [criticised(True)]}` | `plays={"validate_spec": [Answers({"blockers": True, "reason": "the spec skips the read shim"})]}` |
| `results={"fixer": ["not json"]}` | `plays={"fix": [Garbles("not json")]}` |
| `on_launch={"explorer": stop_on_launch(stop)}` | `plays={"explore": [Acts(lambda: stop.trigger(STORY))]}` |
| `rig.launcher.launched()` / `.count(r)` | `roles(w)` / `roles(w).count(r)` |
| `fixer_prompts(rig)` | `briefs(w, "fix")` |
| `walked.latest()` | `saved(w)` read right after that walk |
| `walked.reasons()` | `saved(w).checkpoint.reason` (the latest), and the `seq` of the checkpoints the walk saved (`saved(w).seq` against the seq before the walk) |
| `walked.checkpoints == []` | `saved(w).seq` unchanged by the walk |
| `walked.step_names()` / `.steps == []` | `steps_after(w, mark)` / `== []` |
| `refused.agent_phases`, `.statuses` | `agents_after(w, mark) == []`; no `subtask_upsert` in `events_after(w, mark)` |
| `checker=[...]` sequence | `commands=[(["chk"], first), (["uv"], GREEN)]`; a later answer set by an `Acts` effect at a `fix` launch inserting `(["chk"], next)` first in `w.fakes.commands.answers` |
| `rig.git.answers[FIX_STATUS] = [...]` | `git={**task_git(), FIX_STATUS: [...]}` (FakeGitPort takes lists) |
| fixer writes `unlit.toml` / sets `FIX_STATUS` | `Acts` at `fix` writing `WT / "unlit.toml"` / setting `w.fakes.git.answers[FIX_STATUS]` |
| `ATTEMPTS = f"{RUN.folder}/{CARD_ID}"` | built from the `run` the walk yields, inside the test |
| `declared_over(...).task(3)` | `declared_workflows(w).task(3)` (`wired.py`) |
| "a newly built controller" | `wired_app(w.fakes).workflow` (`tests/fakes/edges.py`): a second app over the same edges and sandbox |

### 4.4 `test_walk_resume.py` (11 tests)

Every expected value keeps its meaning; where the real walk differs, the code wins and the commit says so.

- `test_a_killed_walk_resumes_at_the_phase_it_died_in`: `plan` plays `[Acts(crash), Passes()]`; the first walk raises
  `Crash`; resuming from `saved(w)` ends `("done", "plan")` with `head == "plan"`; `roles(w)` as before; the resumed
  walk's `steps_after` as before.
- `test_a_walk_killed_in_a_step_resumes_at_that_step`: `CrashingBoard` has no real counterpart (no edge is called
  inside `mark_in_progress`; the board is real SQLite). The id is kept by killing the walk in a step whose edge can be
  scripted: `commands=[(["uv"], Crash())]`; after the crash `w.fakes.commands.answers` is set to
  `[(["uv"], GREEN)]`; the resume ends `done`, and the killed head and the resumed walk's first step are `"verify"`,
  not `"mark_in_progress"`. The commit body names this change.
- `test_a_loop_count_survives_a_resume`: `validate_spec` criticises, `spec` plays `[Passes(), Acts(crash), Passes()]`;
  `NextTurn("spec", 1)` in the killed checkpoint; resumed `("escalated", "validate_spec")`; 3 `spec_author`, 2
  `spec_critic` launches.
- `test_a_walk_killed_twice_resumes_each_time_from_its_own_turn`: `spec` `[Acts(crash), Passes()]`, `implement`
  `[Acts(crash, Answers(plan_hash)), Answers(plan_hash)]`; heads `spec`, `implement`; counts per role as before.
- `test_a_resume_by_a_newly_built_controller_walks_its_own_services`: the resume runs through
  `walk(w, controller=wired_app(w.fakes).workflow, resume_from=...)`. Only the latest checkpoint is readable through a
  port, so "every checkpoint of the resumed walk has the killed digest" becomes: `saved(w)` and
  `run_checkpoint(..., turn_only=True)` after the resume both carry the killed digest, and `saved(w).seq` grew. The
  step lists of both walks as before. The commit names this narrower read.
- `test_a_parked_walk_resumes_to_done`: `stop = StopSignal()`, `explore` plays `[Acts(lambda: stop.trigger(STORY))]`;
  the parked walk with `stop=stop`; the resume ends `("done", "mark_in_progress")` with latest reason `done`; its first
  step `mark_in_progress`; `roles(w) == list(TASK_AGENT_ROLES)`.
- `test_a_walk_parked_before_it_began_resumes_to_done`: `stop=triggered()`; the parked checkpoint has
  `agent["is_paused"] is True`, reason `parked` and is the run's first (`seq` 0, the walk saved one); resume ends
  `("done", "worktree")`, all roles launched once.
- `test_a_parked_walk_resumed_under_a_fired_stop_parks_again`: summary `("stopped", "mark_in_progress",
  "mark_in_progress")`; the second walk saved exactly one checkpoint, reason `parked`; no step started; `roles(w) ==
  ["explorer"]`.
- `test_resuming_a_done_checkpoint_launches_nothing`: `("done", None, first results)`; no step started; roles as the
  first walk left them; the second walk saved one checkpoint, reason `done`.
- `test_a_refused_resume_leaves_the_card_walkable_and_never_registers`: the forged `SavedCheckpoint` with
  `OTHER_DIGEST`; the result is `CheckpointMismatched`; the refused walk wrote no event besides its hold's lease
  bookkeeping (`events_after(w, mark) == []`, stronger than the old four empty lists) and `saved(w).seq` is unchanged; `SpyStop` stays (decision below);
  `spy.calls == []`; a fresh walk ends `done`.
- `test_a_crashed_checkpoint_keeps_the_walks_commands`: `plan` plays `[Acts(crash)]`; `saved(w).kept_commands() ==
  list(COMMANDS)`.

**`SpyStop` stays.** `StopSignal` is the value the caller hands the walk (`WalkSubtask.stop`), not a port, and the walk
calls back on it; `SpyStop` records those calls on the caller's own object, as a callback spy does. It is no fake of a
port, the guard does not list it, and removing it would weaken a test whose id names the property ("never
registers"). No `CrashingBoard` survives.

### 4.5 `test_walk_checked.py` (14 tests)

Each test: `w = tasking(commands=[(["chk"], <first>), (["uv"], GREEN)], ...)`, `result, run = walk(w,
check_commands=CHECKER, ...)`. `FINDINGS`, `CLEAN_CHECK`, `MESSAGE`, `REPORT`, `OWN_FIX_PROTECTED`, `REPAIR_REFUSED` keep
their values; `ATTEMPTS`, `CAPPED` and the not-JSON detail are built from `run` inside the test.

| Test | Given | Expected (unchanged in meaning) |
|---|---|---|
| `test_a_clean_check_skips_the_fixer` | chk `CLEAN_CHECK` | done, skipped `["fix", "recheck"]`, 0 fixer, last steps `check, verify, mark_done` |
| `test_one_fix_then_the_subtask_is_done` | chk `FINDINGS`; `fix` `[Acts(chk→CLEAN_CHECK)]` | done, 1 fixer, last steps `check, recheck, verify, mark_done` |
| `test_the_fixer_reads_the_findings_and_then_the_feedback` | chk `FINDINGS`; `fix` `[Passes(), Acts(chk→CLEAN_CHECK)]` | done, 2 fixers; brief 1 has `MESSAGE`, no feedback, no `recheck.1`; brief 2 has `## feedback` and `<ATTEMPTS>/recheck.1/findings.json` |
| `test_the_cap_escalates_at_recheck_with_the_findings` | chk `FINDINGS`; `max_fixes=2` | `("escalated", "recheck", CAPPED)`, 2 fixers, no `verify` |
| `test_a_changed_protected_path_escalates_at_fix` | `files={WT/"unlit.toml": "max_fixes = 2\n"}`; `fix` `[Acts(write "max_fixes = 5\n")]` | `("escalated", "fix", PROTECTED_CHANGED)`; no `recheck`, no `verify` |
| `test_a_fix_left_uncommitted_escalates_at_fix` | `fix` `[Acts(git FIX_STATUS → " M a.py\n")]` | `("escalated", "fix", UNCOMMITTED)`; no `recheck` |
| `test_a_broken_checker_escalates_at_check` | chk `CommandResult(1, "not json\n", "")` | escalated at `check`, detail starts `CheckError: ` and holds "printed no findings document"; 0 fixer |
| `test_a_resume_keeps_the_loop_count` | `fix` `[Passes(), Acts(crash), Passes()]` | killed `NextTurn("fix", 1)`; resumed `("escalated", "recheck", "fix")`; 3 fixers |
| `test_a_resume_under_another_cap_is_mismatched` | `fix` `[Acts(crash)]`, `max_fixes=2`; resume with 3 | `CheckpointMismatched(mismatch_message(saved, "task", declared_workflows(w).task(3).digest()))`; 1 fixer; no event and no checkpoint from the resume |
| `test_repair_walks_from_a_seeded_report` | chk `CLEAN_CHECK`; `workflow="repair"`, `extra_context={**GATE_CONTEXT, "check": REPORT}` | done; `roles == ["fixer"]`; steps `["recheck"]`; `MESSAGE` in the fix brief |
| `test_a_repair_fix_with_its_own_prompt_runs_to_the_launcher_with_no_card` | git adds the three `OWN_FIX_PROTECTED` listings over `str(WT)`; `task_edits=own_fix`, `card=None` | done; `["fixer"]`; `["recheck"]`; the brief has "Fix what the check found." and no `## plan_hash` |
| `test_a_repair_fix_whose_on_fail_names_a_task_step_escalates_at_fix` | `fix` `[Garbles("not json")]`; `task_edits` on_fail `review` | `("escalated", "fix")`, 2 fixers; detail names `<ATTEMPTS>/fix.2/result.json`; latest reason `escalated` |
| `test_a_recheck_over_work_no_commit_holds_escalates_at_recheck_at_the_cap` | `FIX_STATUS: ["", "?? checked-ok\n"]`; chk FINDINGS then CLEAN via `Acts`; `max_fixes=1` | `("escalated", "recheck", RECHECK_UNCOMMITTED)`; no `verify` |
| `test_a_recheck_over_work_no_commit_holds_sends_the_fixer_back_below_the_cap` | `FIX_STATUS: ["", "?? checked-ok\n", "", ""]`; same checker; `max_fixes=2` | done, 2 fixers; "the fix is not committed" in brief 2 |

`card=None` walks with no card: `walk` passes `card=None` through `changes`.

## 5. Error paths

The files prove these error paths, each now reached through real code or an edge:

- a process death mid-phase (`Crash` from an `Acts` effect at a launch) and mid-step (`Crash` from `FakeCommandRunner` in
  `verify`), each propagating out of `walk_subtask` with the run's hold released;
- a stop fired at a launch or before the walk (the caller's `StopSignal`);
- a forged or other-cap checkpoint (`CheckpointMismatched`, before any write);
- a critic that blocks, a result that is not JSON (`Answers`, `Garbles`);
- a checker that finds, is clean, or prints garbage (`FakeCommandRunner`);
- a protected file changed (a real file under `WT`), a fix left uncommitted or a recheck over uncommitted work
  (`FakeGitPort` status answers).

**Propagation must be seen first.** The old rig raised `Crash` at `FakeAgentLauncher`; now it rises inside
`ScriptedAgent.play`, below `HarnessLauncher`, the harness launch service and `ThreadBridge`. The first migrated crash
test proves it comes out of `walk_subtask` as `Crash`. If it does not (it is swallowed or wrapped), the engineer stops
and reports: either it is a bug of section 7 (a process death must not be caught) or the crash rows need another
edge; a crash row is never kept alive with a new fake.

## 6. Dropped

None. Every id has a route through real code (section 4). If recipe step 4 shows a row that cannot reach its path,
the engineer stops and reports it.

## 7. A bug the real code shows

A migrated row that fails because real code behaves differently from the fake: when the real behavior is wrong, it is
fixed in `unlit/` in this card with the row as its test, and written up in `docs/project/engine-deviations.md` when it
deviates from `am`; when the real behavior is right, the expectation follows the code and the commit body says so.

## 8. Tests that prove it

All new and migrated tests are integration tier: each drives one use case through the real controller built by
`bootstrap/` over the edge fakes, with real disk and SQLite in the sandbox (`xarch where`).

- **`test_scripted_agent.py`, two new tests** (section 4.1), committed with `Acts` alone:
  `test(fakes): the scripted agent acts at a launch`.
- **Recipe step 1:** `uv run pytest --collect-only -q <the two files> > /tmp/before.txt` (25 ids).
- **Recipe step 4 (Review Focus 2):** flip and see the real outcome, then restore: in resume, the resumed `status` of
  one crash row, the `head` of the step-crash row, the `resumed_at` of one park row, the `CheckpointMismatched` of the
  refused row, the `kept_commands`; in checked, one `done` row's fixer count, each distinct `(status, failed_phase)`
  (`recheck` cap, `fix` protected, `fix` uncommitted, `check` broken, `recheck` uncommitted), the mismatch result, one
  brief assertion. A row that passes flipped is fixed in its `given`.
- **Recipe step 7:** nothing is deleted: `walk_rig.py` is still imported by `test_walk_task.py`,
  `test_walk_declared.py`, `test_walk_exactly_once.py`; every legacy fake keeps users (`grep -rlw` each);
  `LEGACY_WORKFLOW`, `LEGACY_SHARED`, `LEGACY_MOCKS` stay.
- **Recipe step 8:** `uv run pytest -q --durations=10 <the two files> tests/modules/harness/application/test_scripted_agent.py`;
  each walk builds an app and SQLite and the resume rows walk two or three times, so tests over 1 s are expected:
  each is fixed or named in the report. `--collect-only` after equals before. `uv run pytest -q tests/architecture`
  passes (the map rows of `docs/project/engine-test-map/test_resume.md`, `test_cancellation.md`,
  `test_stop_bridge.md` name these files' function names, which are kept, so no row changes).
- **Recipe step 9:** the three gates, then `tests(workflow): walk_resume, walk_checked run the real code`, body: no
  `Dropped:` line; a line each for the step-crash row moving to `verify`, the narrower checkpoint read of the
  newly-built-controller row, `SpyStop` kept, the knob's test file, and any other place the code won.

## 9. Out of scope

- The other files of Story F (Tasks 35 to 51) and their rigs; migrating them onto `task_walk.py`; deleting any fake,
  helper, rig, answers file or port test; the `LEGACY_*` tuples (Task 51).
- `wired(busy=...)` and any lock row; these files need none.
- `tests/fakes/edges.py`; `tests/fakes/scripted_agent.py` beyond `Acts`; `tests/fakes/fake_board_port.py` (RC.77).
- `test_walk_integrate.py` (RC.33): it keeps its own `Subtask` and constants.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; the profile; `pytest-xdist`; any `unlit/`
  change other than a bug of section 7.

## 10. Handoff notes for the planner

- **Size.** The knob, the shared support with its plan-hash work, and 25 tests are likely more than one 30-minute
  implement step. Cut four tasks: (A) `Acts` and its two tests, own commit; (B) `task_walk.py` with one clean `task`
  walk proving the script (`test_resuming_a_done_checkpoint_launches_nothing`'s first walk is the probe); (C)
  `test_walk_resume.py`; (D) `test_walk_checked.py`. If the implement step still cannot fit, the card splits into
  RC.34a (A, B, C) and RC.34b (D): report that; never drop a case to fit.
- Read before writing: `ScriptedAgent.play` (`tests/fakes/scripted_agent.py`), `AgentLaunch`; `wired.py`
  (`running`, `declared_workflows`); `walk_rig.clean_git()` (`tests/modules/workflow/walk_rig.py`) for the keys a
  `task` walk meets; RC.33's `integrate_git()` in `test_walk_integrate.py` as the model; `_saved` in
  `unlit/bootstrap/workflow_subtask_walker.py`; `RunRecords.run_checkpoint` in
  `unlit/bootstrap/runstore_run_records.py`; the `phase_upsert` payload in
  `unlit/modules/runstore/adapters/db_run_store.py` (`record_phase`).
- `PLAN_HASH` must be known before the walk (the commit argv carries the trailer): derive it from the exact bytes on
  disk after `mark_validated`. If it is wrong, the docs commit argv is unscripted and `FakeGitPort` says which argv it
  was asked; fix the constant from that.
- The crash tests need `Crash` to leave `with running(w)` with the hold released, so the next walk can hold `run-1`.
- The commit is made by the executing engineer, never by the spec or plan step.
