<!-- The spec this plan implements, prepended whole; the plan starts at the next level-1 heading. -->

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

---

# RC.34 walk_resume, walk_checked run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `test_walk_resume.py` (11 tests) and `test_walk_checked.py` (14 tests) off `walk_rig.py`. After the move they walk `CARD`'s subtask on the real `WorkflowController` that `wired(...)` builds over the edge fakes, in a run held through `running(w)`. Every path, function name and test id stays.

**Architecture:** `ScriptedAgent` gets one new play, `Acts`: it calls an effect at a launch, then plays a normal play. A new support file, `tests/modules/workflow/application/task_walk.py`, holds the `task` walk: sandbox constants, the git answers and agent plays a passing walk needs, `tasking(...)` / `walk(...)` / `rebuilt(...)`, and reads of the run's checkpoints and events through the real ports. The two test files are then rewritten on top of it.

**Tech Stack:** Python 3, pytest, `uv`, `xarch`; the real `bootstrap/` app over `tests/fakes/edges.py`; SQLite and disk in `SANDBOX`.

**Spec:** `docs/superpowers/specs/rc-34-tests-workflow-d42e8f2b.md` (the full spec is prepended below, under "The spec").

## Global Constraints

- Gates, all three green on every commit: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`. Tool directives (`# noqa`, `# type: ignore`, `# pragma:`) are allowed.
- A docstring states only the contract: what a caller can rely on. No history, no implementation, no comparison with `am`.
- No test outside `tests/scenario/` asserts on the wall clock.
- Workflow tests keep `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper` and `FakeClock`. The other workflow fakes and the three journal mocks go from these two files.
- The edges are the ten of D §4.1 plus `Mock(spec=Reexec)`. Do not add a fake for `unlit`'s own code, for disk or for SQLite.
- Keep every test's path, function name and id. A test id that goes away is listed under `Dropped:`. This card drops none.
- `walk_rig.py`, `helpers.py`, the `services/*_answers.py` files, every legacy fake and the `LEGACY_*` tuples in `tests/architecture/test_fakes_are_edges.py` stay unchanged.
- Do not change `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, `tests/fakes/edges.py`, `tests/fakes/fake_board_port.py`, the profile, a guard, a gate or an existing test.
- Do not change `unlit/` unless a migrated test finds a real bug (spec section 7). Such a bug is fixed with the test as its proof, and it gets a section in `docs/project/engine-deviations.md` when it deviates from `am`.
- Where the card, the spec or this plan disagrees with the code about what exists, the code wins, and the commit body says so.
- Before you edit any file, run `uv run xarch where <file>` on it.
- Every commit message ends with the trailer line `Plan-Hash: <the plan_hash in your brief>`, as a separate paragraph after the body.
- Process safety: never use `pkill`, `killall` or a pattern `kill`. Stop a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **`Crash` swallowed or wrapped on its way up.** `Crash` is now raised inside `ScriptedAgent.play`, below `HarnessLauncher` and `ThreadBridge`. A person would expect a process death to leave `walk_subtask` as `Crash`. This is pinned by `test_a_killed_walk_resumes_at_the_phase_it_died_in`, the first test Task B migrates. If it fails, stop and report (spec section 5).
2. **A crashed walk that leaves the run held.** The next `walk(w)` would then raise `LeaseHeldError` instead of resuming. This is pinned by every resume row. `walk` holds through `running(w)`, which releases on any exception (Task B, `walk`).
3. **A second app that cannot write into a run the first app holds.** Each app has its own `RunHolds` (`DbRunHolds._open`), so `wired_app(w.fakes).workflow` cannot walk inside `running(w)`. This is pinned by `test_a_resume_by_a_newly_built_controller_walks_its_own_services`, through `rebuilt(w)` (Task B, Task C).
4. **An `Acts` whose `then` is `Ends`.** A person would expect the effect to run, then the launch to answer that outcome and write nothing. This is pinned by `test_an_acting_launch_whose_then_ends_answers_that_outcome` (Task A).
5. **A list answer of `FakeGitPort` used up by a later recheck.** The walk would then raise `LookupError` instead of reaching the fix gate. This is pinned by the two `recheck_over_work_no_commit_holds` rows: their `FIX_STATUS` lists have exactly one item per status call (Task D). A row that raises `LookupError` has an item missing; add the item, do not loosen the row.

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `tests/fakes/scripted_agent.py` | modify | add the play `Acts` and add it to `Play` |
| `tests/modules/harness/application/test_scripted_agent.py` | modify | three tests of `Acts` |
| `tests/modules/workflow/application/task_walk.py` | create | the shared `task` walk: constants, `task_git`, `task_plays`, `tasking`, `walk`, `rebuilt`, `summary`, `saved`, `turn_phase`, `head_seq`, `steps_after`, `agents_after`, `events_after`, `roles`, `briefs`, `crash` |
| `tests/modules/workflow/application/test_walk_resume.py` | rewrite | 11 tests on `task_walk` |
| `tests/modules/workflow/application/test_walk_checked.py` | rewrite | 14 tests on `task_walk` |

### Where this plan follows the code instead of spec §4.2 / §4.3

- **No `walk(..., controller=...)`. Use `rebuilt(w)` instead.** `running(w)` holds the run through `w.app`'s own `RunHolds` (`unlit/modules/runstore/adapters/db_run_holds.py`: `self._open` and the `ContextVar` belong to one instance). A controller from `wired_app(w.fakes)` writes its journal through a different `RunHolds`, which holds nothing, so it cannot walk inside `w`'s hold. `rebuilt(w)` returns `Wired(app.workflow, app, w.fakes, w.agent)` for a new `app = wired_app(w.fakes)`. `walk(rebuilt(w), ...)` then holds the run and walks through the same new app, over the same edges, sandbox and SQLite. The final commit body says so.
- **`SPEC_PATH` and `PLAN_PATH`** come from `document_paths(declared_workflows(<a Wired over wired_app(fake_edges())>).task(), CARD)`, computed when the module is imported. Building the app writes nothing to disk (checked: `SANDBOX` does not exist afterwards). The paths are `docs/superpowers/specs/the-engine-s-loop-6215a331.md` and `docs/superpowers/plans/the-engine-s-loop-6215a331.md`.
- **`PLAN_HASH`** is `plan_hash(f"The scripted plan at {PLAN_PATH}.\n{VALIDATED_MARKER}\n".encode())`. The plan phase writes `The scripted plan at <path>.\n` (`_documented` in `scripted_agent.py`), and `mark_validated` appends `marker_suffix(text)`, which is `VALIDATED_MARKER + "\n"` here because the text already ends with `\n`. The value today is `7f1326b2`.
- **An `Acts` effect that needs `w`** (for example, putting `CLEAN_CHECK` first in `w.fakes.commands.answers`) is set after `tasking` returns, as `w.agent.plays["fix"] = [...]`. `ScriptedAgent.plays` is a plain dict that `play` reads on every launch. An effect that needs only paths is given through `tasking(plays=...)`.
- **`task_git()`** puts `**finished(str(WT))` first. `finished` scripts the same argv as `FIX_STATUS` (`status --porcelain --untracked-files=all`). The explicit `FIX_STATUS: ""` comes after it and wins, so a test's own `FIX_STATUS` override is never shadowed.
- **`summary(result)`** is added to `task_walk.py`. It gives the `SubtaskSummary` of a `SubtaskWalked`, or raises `AssertionError` naming the result.
- **`crash()`** is added to `task_walk.py`. It raises `Crash()` and is the effect of every crash row in both files.
- **`turn_phase(saved)`** is added to `task_walk.py`: the phase of `NextTurn.of(saved.checkpoint.agent)`, or `None`.
- **Probed while planning.** `task_walk.py` as written in Task B, over a minimal `Acts`, was run once in this tree and then removed. A clean walk ends `done` with `docs_commit.plan_hash == 7f1326b2`. A `Crash` at `plan` leaves `walk_subtask` as `Crash`, and the resume ends `done` from `plan`. A `Crash` from the `uv` answer has the killed head `verify`, and the resume's steps are `["verify", "mark_done"]`. `walk(rebuilt(w), resume_from=...)` ends `done`. Ruff passes on the file.
- **`ScriptedAgent` gets a third test of `Acts`** (Review Focus 4), in addition to the two the spec names.

---

### Task A: The play `Acts`

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (the play classes at lines 51-82, the `ScriptedAgent` docstring at 85-93, `play` at 99-145)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (the import block at lines 11-20; new tests after `test_an_ended_play_writes_nothing_and_answers_its_outcome`, line 143)

**Interfaces:**
- Consumes: nothing new.
- Produces: `Acts(effect: Callable[[], None], then: Passes | Answers | Garbles | Ends = Passes())`, a frozen dataclass in `tests.fakes.scripted_agent`. `Play = Passes | Answers | Garbles | Ends | Acts`.

- [ ] **Step 1: Check where the files sit**

Run: `uv run xarch where tests/fakes/scripted_agent.py && uv run xarch where tests/modules/harness/application/test_scripted_agent.py`
Expected: the first is a fake (edge support), the second a test, integration tier.

- [ ] **Step 2: Write the failing tests**

In `tests/modules/harness/application/test_scripted_agent.py`, replace the import block

```python
from tests.fakes.scripted_agent import (
    EXPLORE_SUMMARY,
    AgentLaunch,
    Answers,
    Ends,
    Garbles,
    Passes,
    ScriptedAgent,
    both_sides,
)
```

with

```python
from tests.fakes.scripted_agent import (
    EXPLORE_SUMMARY,
    Acts,
    AgentLaunch,
    Answers,
    Ends,
    Garbles,
    Passes,
    ScriptedAgent,
    both_sides,
)
```

Insert these after `test_an_ended_play_writes_nothing_and_answers_its_outcome` (which ends at about line 151, with `assert not LOG.exists()`):

```python
class Died(BaseException):
    """A process death an effect raises; nothing may catch it."""


def _dies() -> None:
    raise Died()


def test_an_acting_launch_runs_its_effect_then_plays_its_then() -> None:
    argv, _, result = _brief()
    seen: list[int] = []
    agent = ScriptedAgent({"review": [Acts(lambda: seen.append(len(agent.launches)), Answers(RED))]})

    outcome = agent.play(argv, CWD, LOG)

    assert (seen, _read(result), outcome) == ([1], RED, Outcome(argv, 0, False, 0.0, LOG))
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review answers\n"


def test_an_effect_that_raises_propagates_and_writes_nothing() -> None:
    argv, brief, result = _brief()
    agent = ScriptedAgent({"review": [Acts(_dies)]})

    with pytest.raises(Died):
        agent.play(argv, CWD, LOG)

    assert agent.launches == [AgentLaunch("review", "reviewer", CWD, brief)]
    assert (result.exists(), LOG.exists()) == (False, False)


def test_an_acting_launch_whose_then_ends_answers_that_outcome() -> None:
    argv, _, result = _brief()
    ended = Outcome(argv, 3, False, 4.0, LOG)
    seen: list[str] = []

    outcome = ScriptedAgent({"review": [Acts(lambda: seen.append("acted"), Ends(ended))]}).play(argv, CWD, LOG)

    assert (seen, outcome, result.exists(), LOG.exists()) == (["acted"], ended, False, False)
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: a collection error, `ImportError: cannot import name 'Acts' from 'tests.fakes.scripted_agent'`.

- [ ] **Step 4: Add `Acts`**

In `tests/fakes/scripted_agent.py`, change the import line

```python
from collections.abc import Mapping, Sequence
```

to

```python
from collections.abc import Callable, Mapping, Sequence
```

Replace

```python
Play = Passes | Answers | Garbles | Ends
"""What the agent does on one launch."""
```

with

```python
@dataclass(frozen=True)
class Acts:
    """Call `effect`, then play `then` as if it were the launch's play. The launch is recorded before `effect` is
    called; whatever `effect` raises, any `BaseException`, propagates out of `ScriptedAgent.play`, and then no result
    file and no `stdout_path` line are written."""

    effect: Callable[[], None]
    then: Passes | Answers | Garbles | Ends = Passes()


Play = Passes | Answers | Garbles | Ends | Acts
"""What the agent does on one launch."""
```

In the `ScriptedAgent` class docstring, replace

```python
    phase's own values (see `play`).
    """

    def __init__(
```

with

```python
    phase's own values (see `play`). An `Acts` launch calls its effect, then plays its `then` (see `Acts`).
    """

    def __init__(
```

In the `play` docstring, replace

```python
        `Ends` writes nothing and answers its outcome. A brief with no `-p` sentence in `argv`, no `# phase:`/`# role:`
```

with

```python
        `Ends` writes nothing and answers its outcome. `Acts` calls its `effect` once the launch is recorded, then acts
        out its `then` as this launch's play; what `effect` raises propagates, and nothing is written. A brief with no
        `-p` sentence in `argv`, no `# phase:`/`# role:`
```

Then rewrap the rest of that paragraph so no line is longer than the file's limit (120). The rest of the paragraph is `head, or no result contract with a path and a \`json\` fence raises \`LookupError\` before anything is recorded; a missing brief file raises \`FileNotFoundError\`; a schema property the agent cannot fill raises \`ValueError\`.`, unchanged in wording.

In the body of `play`, replace

```python
        chosen = _chosen(self.plays.get(phase, ()), launch)
        if isinstance(chosen, Ends):
```

with

```python
        chosen = _chosen(self.plays.get(phase, ()), launch)
        if isinstance(chosen, Acts):
            chosen.effect()
            chosen = chosen.then
        if isinstance(chosen, Ends):
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: all pass (the old tests and the 3 new ones).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "test(fakes): the scripted agent acts at a launch" -m "Acts calls an effect at a launch, then plays its then. The card puts the knob's tests in tests/acceptance/test_edges.py; that file tests the app's edges, and ScriptedAgent's own tests live in tests/modules/harness/application/test_scripted_agent.py, so the tests go there (the code wins)." -m "Plan-Hash: <the plan_hash in your brief>"
```

---

### Task B: `task_walk.py`, proved by one clean walk and one crash

**Files:**
- Create: `tests/modules/workflow/application/task_walk.py`
- Modify: `tests/modules/workflow/application/test_walk_resume.py` (only `test_a_killed_walk_resumes_at_the_phase_it_died_in` and `test_resuming_a_done_checkpoint_launches_nothing`; the other 9 tests stay on `Rig` until Task C)

**Interfaces:**
- Consumes: `Acts`, `Answers`, `Passes`, `Play`, `ScriptedAgent` (Task A); `wired`, `running`, `declared_workflows`, `Wired`, `REPO`, `WT`, `BRANCH`, `BASE` (`wired.py`); `fake_edges`, `wired_app` (`tests/fakes/edges.py`).
- Produces (module `tests.modules.workflow.application.task_walk`):
  - constants: `STORY: str`, `CARD: Card`, `CARD_ID: str`, `SUBTASK: Subtask`, `COMMANDS: tuple[str, ...]`, `GREEN: CommandResult`, `GATE_CONTEXT: Mapping[str, object]`, `CHECKER: tuple[str, ...]`, `TASK_AGENT_ROLES: tuple[str, ...]`, `SPEC_PATH: str`, `PLAN_PATH: str`, `PLAN_HASH: str`, `FIX_STATUS`, `HIDDEN_FLAGS`, `PROTECTED_LISTED`, `PROTECTED_IGNORED`, `PROTECTED_COMMITTED`, `LOCAL_BASE` (each `tuple[str, ...]`), `class Crash(BaseException)`
  - `crash() -> None`
  - `task_git() -> dict[tuple[str, ...], Answer | Sequence[Answer]]`
  - `task_plays() -> dict[str, list[Play]]`
  - `tasking(**given: Any) -> Wired`
  - `walk(w: Wired, **changes: Any) -> tuple[WalkSubtaskResult, RunPlace]`
  - `rebuilt(w: Wired) -> Wired`
  - `summary(result: WalkSubtaskResult) -> SubtaskSummary`
  - `saved(w: Wired, run_id: str = "run-1") -> SavedCheckpoint`
  - `turn_phase(checkpoint: SavedCheckpoint) -> str | None`
  - `head_seq(w: Wired, run_id: str = "run-1") -> int`
  - `steps_after(w: Wired, seq: int, run_id: str = "run-1") -> list[str]`
  - `agents_after(w: Wired, seq: int, run_id: str = "run-1") -> list[str]`
  - `events_after(w: Wired, seq: int, run_id: str = "run-1") -> list[Any]`
  - `roles(w: Wired) -> list[str]`
  - `briefs(w: Wired, phase: str) -> list[str]`

- [ ] **Step 1: Check where the files sit**

Run: `uv run xarch where tests/modules/workflow/application/task_walk.py && uv run xarch where tests/modules/workflow/application/test_walk_resume.py`
Expected: `support, integration tier` (new), and a test, integration tier. `task_walk.py` may import `tests/fakes/`, `tests/modules/workflow/`, `bootstrap/`, `kernel/`, and the workflow module's controller, services, logic, domain, ports and contract. It may not import `adapters/` or another module's `contract/` or `domain/`. A `RunCheckpoint` and an `EventRow` are read by attribute and never imported.

- [ ] **Step 2: Write the two probe tests (failing: `task_walk` does not exist)**

In `tests/modules/workflow/application/test_walk_resume.py`, add these imports to the import block:

```python
from tests.fakes.scripted_agent import Acts, Passes
from tests.modules.workflow.application import task_walk
```

Replace the whole function `test_a_killed_walk_resumes_at_the_phase_it_died_in` with:

```python
def test_a_killed_walk_resumes_at_the_phase_it_died_in():
    w = task_walk.tasking(plays={"plan": [Acts(task_walk.crash), Passes()]})
    with pytest.raises(task_walk.Crash):
        task_walk.walk(w)
    killed = task_walk.saved(w)
    mark = task_walk.head_seq(w)

    result, _ = task_walk.walk(w, resume_from=killed)

    summary = task_walk.summary(result)
    assert (summary.status, summary.resumed_at, task_walk.turn_phase(killed)) == ("done", "plan", "plan")
    assert task_walk.roles(w) == [*TASK_AGENT_ROLES[:4], *TASK_AGENT_ROLES[3:]]
    assert task_walk.steps_after(w, mark) == ["mark_validated", "docs_commit", "verify", "mark_done"]
```

Replace the whole function `test_resuming_a_done_checkpoint_launches_nothing` with:

```python
def test_resuming_a_done_checkpoint_launches_nothing():
    w = task_walk.tasking()
    first, _ = task_walk.walk(w)
    done = task_walk.saved(w)
    mark = task_walk.head_seq(w)

    again, _ = task_walk.walk(w, resume_from=done)

    latest = task_walk.saved(w)
    assert (task_walk.summary(again).status, task_walk.summary(again).resumed_at, task_walk.summary(again).results) == (
        "done", None, task_walk.summary(first).results)
    assert (task_walk.steps_after(w, mark), task_walk.roles(w), latest.seq - done.seq, latest.checkpoint.reason) == (
        [], list(TASK_AGENT_ROLES), 1, "done")
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/test_walk_resume.py`
Expected: a collection error, `ImportError: cannot import name 'task_walk'`.

- [ ] **Step 4: Create `task_walk.py`**

Create `tests/modules/workflow/application/task_walk.py`:

```python
"""The `task` walk of one card's subtask on the real workflow controller `wired` builds over the edge fakes, in a held
run: the sandbox values the walk meets, the git answers and the agent plays with which it passes, and the reads of what
it left in the run's records."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.fakes.edges import fake_edges, wired_app
from tests.fakes.fake_git import Answer
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.workflow.application.services import docs_commit_answers
from tests.modules.workflow.application.services.integrate_answers import (
    absent,
    add,
    counted,
    finished,
    listing,
    origin_probe,
    refs_argv,
)
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from tests.modules.workflow.application.wired import (
    BASE,
    BRANCH,
    REPO,
    WT,
    Wired,
    declared_workflows,
    running,
    wired,
)
from unlit.modules.workflow.application.logic.docs_commit import SUBJECT_TEMPLATE, TRAILER_PREFIX, plan_hash
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.plan_check import VALIDATED_MARKER
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    Card,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.command_result import CommandResult

STORY = "b4c2c86a"
"""The story the walked card belongs to."""

CARD = Card(id="6215a331-2bbe-4093-b12c-242769c5049a", title="The engine's loop", status="in_progress")
"""The walked card; `tasking` puts it on the real board `in_progress`."""

CARD_ID = CARD.id


@dataclass(frozen=True)
class Subtask:
    """The facts of the walked card's subtask: its id, its branch and base, and its worktree in the sandbox."""

    card_id: str = CARD_ID
    branch: str = BRANCH
    base_branch: str = BASE
    worktree_path: Path | None = WT


SUBTASK = Subtask()

COMMANDS = ("uv run pytest -q",)
"""The walk's verification commands."""

GREEN = CommandResult(0, "1 passed\n", "")
"""A passing suite."""

GATE_CONTEXT: Mapping[str, object] = {
    "suite_cmds": list(COMMANDS),
    "allow_no_verification": False,
    "caller_provided": False,
    "provided_verification": None,
}
"""The extra context of every walk, unless a test gives another."""

CHECKER = ("chk --format findings",)
"""The checker commands of a checked walk; their argv shares no token with `COMMANDS`."""

TASK_AGENT_ROLES = ("explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder", "reviewer")
"""The roles of the `task` workflow's agent phases, in order."""


def _documents() -> dict[str, str]:
    fakes = fake_edges()
    app = wired_app(fakes)
    return document_paths(declared_workflows(Wired(app.workflow, app, fakes, ScriptedAgent())).task(), CARD)


_DOCUMENTS = _documents()
SPEC_PATH = _DOCUMENTS["spec_path"]
"""The spec's path relative to `WT`, as the real `task` workflow names it for `CARD`."""

PLAN_PATH = _DOCUMENTS["plan_path"]
"""The plan's path relative to `WT`, as the real `task` workflow names it for `CARD`."""

PLAN_HASH = plan_hash(f"The scripted plan at {PLAN_PATH}.\n{VALIDATED_MARKER}\n".encode("utf-8"))
"""The hash of the plan's bytes once the scripted planner wrote it and `mark_validated` signed it off."""

_REPO = str(REPO)
_WT = str(WT)

PROTECTED_LISTED = (
    "-C", _WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
    "--exclude-per-directory=.gitignore", "--", "unlit.toml", ".gitignore",
)
"""The listing a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

PROTECTED_IGNORED = (
    "-C", _WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
    "--exclude-per-directory=.gitignore", "--", "unlit.toml", ".gitignore",
)
"""The untracked, ignored files a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

PROTECTED_COMMITTED = (
    "-C", _WT, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--", "unlit.toml",
    ".gitignore",
)
"""The tree entries a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

HIDDEN_FLAGS = ("-C", _WT, "--no-replace-objects", "ls-files", "-v", "-z")
"""The index listing with its flags that the fixer's commit gate asks git for in `WT`."""

FIX_STATUS = ("-C", _WT, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
"""The status the fixer's commit gate asks git for in `WT`."""

LOCAL_BASE = ("-C", _REPO, "rev-parse", "--verify", "--quiet", "refs/heads/main")
"""The probe for a local base ref in `REPO`."""


class Crash(BaseException):
    """A process death; nothing may catch it."""


def crash() -> None:
    """Raise `Crash()`: the effect of an `Acts` that kills the walk at a launch."""
    raise Crash()


def task_git() -> dict[tuple[str, ...], Answer | Sequence[Answer]]:
    """What git answers a `task` walk over `REPO`: the branches `BASE` and `BRANCH`, only `REPO` registered, on `BASE`,
    no `origin/main` and no local base ref, `WT` added on `BRANCH` with one commit on it; the spec and the plan neither
    ignored, committed on `main` with the trailer `Plan-Hash: PLAN_HASH`; a check's fingerprint finds `unlit.toml` listed
    but not committed, the index hides nothing, the fix status is clean, and a merge in `WT` is finished."""
    return {
        **finished(_WT),
        PROTECTED_LISTED: "unlit.toml\0",
        PROTECTED_IGNORED: "",
        PROTECTED_COMMITTED: "",
        HIDDEN_FLAGS: "",
        FIX_STATUS: "",
        refs_argv(_REPO): refs(BASE, BRANCH),
        listing(_REPO): porcelain((_REPO, BASE)),
        origin_probe(_REPO): absent(origin_probe(_REPO)),
        LOCAL_BASE: absent(LOCAL_BASE),
        add(_REPO, _WT, BRANCH): "",
        counted(_WT): "1\n",
        docs_commit_answers.ignore(SPEC_PATH, _WT): docs_commit_answers.not_ignored(SPEC_PATH, _WT),
        docs_commit_answers.ignore(PLAN_PATH, _WT): docs_commit_answers.not_ignored(PLAN_PATH, _WT),
        **docs_commit_answers.on_main("1" * 40, _WT),
        ("-C", _WT, "add", "--", SPEC_PATH, PLAN_PATH): "",
        ("-C", _WT, "diff", "--cached", "--name-only", "--", SPEC_PATH, PLAN_PATH): f"{SPEC_PATH}\n{PLAN_PATH}\n",
        ("-C", _WT, "commit", "-m", SUBJECT_TEMPLATE.format(title=CARD.title), "-m", f"{TRAILER_PREFIX}{PLAN_HASH}",
         "--", SPEC_PATH, PLAN_PATH): "",
    }


def task_plays() -> dict[str, list[Play]]:
    """The plays with which a `task` walk passes, `WT` being no `git` work tree: `implement` answers `PLAN_HASH`, and
    `review` one commit, tagged, under `PLAN_HASH`; every other phase passes."""
    return {
        "implement": [Answers({"plan_hash": PLAN_HASH})],
        "review": [Answers({"commit_count": 1, "tagged_count": 1, "plan_hash": PLAN_HASH})],
    }


def tasking(**given: Any) -> Wired:
    """`wired(git=task_git(), folders=[WT], commands=[(["uv"], GREEN)], plays=task_plays(), cards=[CARD])`, each keyword
    replaced by `given`'s, but `plays` merged phase by phase over `task_plays()`. The run `run-1` is held and released
    once before it returns, so the run store knows it."""
    plays = {**task_plays(), **given.pop("plays", {})}
    defaults: dict[str, Any] = {"git": task_git(), "folders": [WT], "commands": [(["uv"], GREEN)], "cards": [CARD]}
    w = wired(**(defaults | given | {"plays": plays}))
    with running(w):
        pass
    return w


def walk(w: Wired, **changes: Any) -> tuple[WalkSubtaskResult, RunPlace]:
    """`SUBTASK` walked once by `w.workflow` in the run `run-1`, held for the walk by `running(w)`: the walk's result and
    the run's place. The command is a `task` walk of `STORY` in `REPO` with the `direct` launcher, `COMMANDS`, `CARD` and
    `GATE_CONTEXT`, each field of `changes` replacing its own. A `BaseException` from the walk propagates once the hold
    is released."""
    with running(w) as run:
        fields: dict[str, Any] = {
            "workflow": "task", "story_id": STORY, "subtask": SUBTASK, "repo_dir": REPO, "run": run,
            "agents": AgentSettings("direct"), "commands": COMMANDS, "card": CARD, "extra_context": GATE_CONTEXT,
        }
        result = w.workflow.walk_subtask(WalkSubtask(**(fields | changes)))
    return result, run


def rebuilt(w: Wired) -> Wired:
    """A second program built by `wired_app` over `w`'s edge fakes, sandbox and SQLite, with `w`'s scripted agent: its
    controller is new and walks the runs it holds itself."""
    app = wired_app(w.fakes)
    return Wired(app.workflow, app, w.fakes, w.agent)


def summary(result: WalkSubtaskResult) -> SubtaskSummary:
    """The summary of a `SubtaskWalked`; `AssertionError` naming the result for any other."""
    if not isinstance(result, SubtaskWalked):
        raise AssertionError(f"the walk did not end SubtaskWalked: {result!r}")
    return result.summary


def saved(w: Wired, run_id: str = "run-1") -> SavedCheckpoint:
    """`CARD`'s latest checkpoint in the run `run_id`, read through `w`'s run records, as a walk resumes from it;
    `AssertionError` when the run holds none, or one without a saved time."""
    found = w.app.ports.runs.records.run_checkpoint(run_id, CARD_ID)
    if found is None or found.saved_at is None:
        raise AssertionError(f"the run {run_id} holds no resumable checkpoint of {CARD_ID}: {found!r}")
    floor = found.floor
    return SavedCheckpoint(
        found.run_id,
        found.card_id,
        found.seq,
        CheckpointRecord(
            found.workflow,
            found.digest,
            found.reason,
            dict(found.agent),
            found.saved_at,
            None if floor is None else Adoption(floor.phase, floor.loop, floor.source_run, floor.floor),
        ),
    )


def turn_phase(checkpoint: SavedCheckpoint) -> str | None:
    """The phase of the turn `checkpoint` runs next; `None` when it names none."""
    turn = NextTurn.of(checkpoint.checkpoint.agent)
    return None if turn is None else turn.phase


def _events(w: Wired, run_id: str) -> list[Any]:
    return list(w.app.ports.runstore.events_reader.read_run(run_id, None, None, None, None).rows)


def head_seq(w: Wired, run_id: str = "run-1") -> int:
    """The highest `seq` of the run's events; 0 when it has none."""
    return max((row.seq for row in _events(w, run_id)), default=0)


def _started(w: Wired, seq: int, kind: str, run_id: str) -> list[str]:
    return [
        row.payload["name"] for row in _events(w, run_id)
        if row.seq > seq and row.kind == "phase_upsert" and row.payload.get("kind") == kind
        and row.payload.get("status") == "started"
    ]


def steps_after(w: Wired, seq: int, run_id: str = "run-1") -> list[str]:
    """The name of every step recorded `started` in the run above `seq`, in order."""
    return _started(w, seq, "deterministic", run_id)


def agents_after(w: Wired, seq: int, run_id: str = "run-1") -> list[str]:
    """The name of every agent phase recorded `started` in the run above `seq`, in order."""
    return _started(w, seq, "agent", run_id)


def events_after(w: Wired, seq: int, run_id: str = "run-1") -> list[Any]:
    """Every event of the run above `seq` but the bookkeeping of its holds (kinds starting `lease_` or `claim_`), in
    order."""
    return [row for row in _events(w, run_id) if row.seq > seq and not row.kind.startswith(("lease_", "claim_"))]


def roles(w: Wired) -> list[str]:
    """The role of every launch the agent played, in order."""
    return [launch.role for launch in w.agent.launches]


def briefs(w: Wired, phase: str) -> list[str]:
    """The text of the brief of every launch of `phase`, in order."""
    return [launch.brief.read_text(encoding="utf-8") for launch in w.agent.launches if launch.phase == phase]
```

- [ ] **Step 5: Run the probe tests**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_resume.py -k "done_checkpoint or died_in"`
Expected: 2 passed.

How to read a failure:
- `LookupError: no git answer scripted for [...]` on the `commit` argv: `PLAN_HASH` is wrong. Compare the trailer in that argv with `PLAN_HASH`. Fix the bytes `PLAN_HASH` hashes so they match what is on disk at `WT / PLAN_PATH` after `mark_validated` (read the file in the sandbox). Do not hard-code the hash.
- Another `LookupError` argv: add that argv to `task_git()`. Use a builder of `services/*_answers.py` over `_REPO`/`_WT` when one makes it, else write it out as `LOCAL_BASE` is written. No key may name `/abs/...`.
- `AssertionError: the walk did not end SubtaskWalked` or an `escalated` summary: read `detail`. Fix the play in `task_plays()` that the failing gate needs (the code wins), and write that down for the final commit body.
- `test_a_killed_walk_...` does not raise `Crash` (it is swallowed, or it comes out wrapped in another exception): **stop and report.** This is Review Focus 1 and spec section 5. Either it is a bug of spec section 7, or the crash rows need another edge. Never keep a crash row alive with a new fake.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` refuses an import of `task_walk.py`, see Step 1 for what it may import, and fix the import, not the guard.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/task_walk.py tests/modules/workflow/application/test_walk_resume.py
git commit -m "tests(workflow): task_walk walks a card's subtask through task on the real code" -m "The shared task walk of Tasks 34 to 36. Two rows of test_walk_resume.py walk it: a clean walk, and a crash at plan that leaves walk_subtask as Crash." -m "Plan-Hash: <the plan_hash in your brief>"
```

---

### Task C: `test_walk_resume.py` on the real code

**Files:**
- Rewrite: `tests/modules/workflow/application/test_walk_resume.py`

**Interfaces:**
- Consumes from `task_walk` (Task B): `COMMANDS`, `GREEN`, `PLAN_HASH`, `STORY`, `TASK_AGENT_ROLES`, `CARD_ID`, `Crash`, `crash`, `tasking`, `walk`, `rebuilt`, `summary`, `saved`, `turn_phase`, `head_seq`, `steps_after`, `events_after`, `roles`. From `scripted_agent`: `Acts`, `Answers`, `Passes`.
- Produces: nothing for other tasks.

- [ ] **Step 1: Record the ids before**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_checked.py > /tmp/before.txt; tail -3 /tmp/before.txt`
Expected: `25 tests collected`.

- [ ] **Step 2: Write the new file**

Replace the whole content of `tests/modules/workflow/application/test_walk_resume.py` with:

```python
"""Use case: a walk killed or parked part-way through `task`, resumed from its last checkpoint, on the real controller
over the edge fakes in a held run."""

import dataclasses

import pytest

from tests.fakes.scripted_agent import Acts, Answers, Passes
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    COMMANDS,
    GREEN,
    PLAN_HASH,
    STORY,
    TASK_AGENT_ROLES,
    Crash,
    crash,
    events_after,
    head_seq,
    rebuilt,
    roles,
    saved,
    steps_after,
    summary,
    tasking,
    turn_phase,
    walk,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import CheckpointMismatched
from unlit.modules.workflow.domain.checkpoint import NextTurn

OTHER_DIGEST = "0" * 64
BLOCKED = {"blockers": True, "reason": "the spec skips the read shim"}
IMPLEMENTED = Answers({"plan_hash": PLAN_HASH})


class SpyStop(StopSignal):
    """A `StopSignal` recording every `register` and `unregister` in `calls`."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def register(self, agent) -> None:
        self.calls.append("register")
        super().register(agent)

    def unregister(self, agent) -> None:
        self.calls.append("unregister")
        super().unregister(agent)


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


def test_a_killed_walk_resumes_at_the_phase_it_died_in():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    mark = head_seq(w)

    result, _ = walk(w, resume_from=killed)

    assert (summary(result).status, summary(result).resumed_at, turn_phase(killed)) == ("done", "plan", "plan")
    assert roles(w) == [*TASK_AGENT_ROLES[:4], *TASK_AGENT_ROLES[3:]]
    assert steps_after(w, mark) == ["mark_validated", "docs_commit", "verify", "mark_done"]


def test_a_walk_killed_in_a_step_resumes_at_that_step():
    w = tasking(commands=[(["uv"], Crash())])
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    w.fakes.commands.answers = [(["uv"], GREEN)]
    mark = head_seq(w)

    result, _ = walk(w, resume_from=killed)

    assert (summary(result).status, turn_phase(killed), steps_after(w, mark)[0]) == ("done", "verify", "verify")


def test_a_loop_count_survives_a_resume():
    w = tasking(plays={"validate_spec": [Answers(BLOCKED)], "spec": [Passes(), Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)

    result, _ = walk(w, resume_from=killed)

    assert NextTurn.of(killed.checkpoint.agent) == NextTurn("spec", 1)
    assert (summary(result).status, summary(result).failed_phase) == ("escalated", "validate_spec")
    assert (roles(w).count("spec_author"), roles(w).count("spec_critic")) == (3, 2)


def test_a_walk_killed_twice_resumes_each_time_from_its_own_turn():
    w = tasking(plays={"spec": [Acts(crash), Passes()], "implement": [Acts(crash, IMPLEMENTED), IMPLEMENTED]})
    with pytest.raises(Crash):
        walk(w)
    first = saved(w)
    with pytest.raises(Crash):
        walk(w, resume_from=first)
    second = saved(w)

    result, _ = walk(w, resume_from=second)

    assert (turn_phase(first), turn_phase(second), summary(result).status) == ("spec", "implement", "done")
    assert [roles(w).count(role) for role in TASK_AGENT_ROLES] == [1, 2, 1, 1, 1, 2, 1]


def test_a_resume_by_a_newly_built_controller_walks_its_own_services():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    start = head_seq(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    mark = head_seq(w)

    result, _ = walk(rebuilt(w), resume_from=killed)

    latest = saved(w)
    turn = w.app.ports.runs.records.run_checkpoint("run-1", CARD_ID, turn_only=True)
    digest = killed.checkpoint.digest
    assert (summary(result).status, latest.checkpoint.digest, turn.digest, latest.seq > killed.seq) == (
        "done", digest, digest, True)
    assert (steps_after(w, start)[:3], steps_after(w, mark)) == (
        ["worktree", "mark_in_progress", "plan_check"], ["mark_validated", "docs_commit", "verify", "mark_done"])


def test_a_parked_walk_resumes_to_done():
    stop = StopSignal()
    w = tasking(plays={"explore": [Acts(lambda: stop.trigger(STORY))]})
    walk(w, stop=stop)
    mark = head_seq(w)

    result, _ = walk(w, resume_from=saved(w))

    assert (summary(result).status, summary(result).resumed_at, saved(w).checkpoint.reason) == (
        "done", "mark_in_progress", "done")
    assert steps_after(w, mark)[0] == "mark_in_progress"
    assert roles(w) == list(TASK_AGENT_ROLES)


def test_a_walk_parked_before_it_began_resumes_to_done():
    w = tasking()
    walk(w, stop=triggered())
    parked = saved(w)

    result, _ = walk(w, resume_from=parked)

    assert (parked.checkpoint.agent["is_paused"], parked.checkpoint.reason, parked.seq) == (True, "parked", 0)
    assert (summary(result).status, summary(result).resumed_at, roles(w)) == ("done", "worktree", list(TASK_AGENT_ROLES))


def test_a_parked_walk_resumed_under_a_fired_stop_parks_again():
    stop = StopSignal()
    w = tasking(plays={"explore": [Acts(lambda: stop.trigger(STORY))]})
    walk(w, stop=stop)
    parked = saved(w)
    mark = head_seq(w)

    result, _ = walk(w, resume_from=parked, stop=triggered())

    again = saved(w)
    found = summary(result)
    assert (found.status, found.before_phase, found.resumed_at) == ("stopped", "mark_in_progress", "mark_in_progress")
    assert (again.seq - parked.seq, again.checkpoint.reason, steps_after(w, mark), roles(w)) == (
        1, "parked", [], ["explorer"])


def test_resuming_a_done_checkpoint_launches_nothing():
    w = tasking()
    first, _ = walk(w)
    done = saved(w)
    mark = head_seq(w)

    again, _ = walk(w, resume_from=done)

    latest = saved(w)
    assert (summary(again).status, summary(again).resumed_at, summary(again).results) == (
        "done", None, summary(first).results)
    assert (steps_after(w, mark), roles(w), latest.seq - done.seq, latest.checkpoint.reason) == (
        [], list(TASK_AGENT_ROLES), 1, "done")


def test_a_refused_resume_leaves_the_card_walkable_and_never_registers():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w)
    kept = saved(w)
    forged = dataclasses.replace(kept, checkpoint=dataclasses.replace(kept.checkpoint, digest=OTHER_DIGEST))
    spy = SpyStop()
    mark = head_seq(w)

    refused, _ = walk(w, resume_from=forged, stop=spy)
    left = (events_after(w, mark), saved(w).seq)
    fresh, _ = walk(w)

    assert isinstance(refused, CheckpointMismatched)
    assert (left, spy.calls) == (([], kept.seq), [])
    assert summary(fresh).status == "done"


def test_a_crashed_checkpoint_keeps_the_walks_commands():
    w = tasking(plays={"plan": [Acts(crash)]})
    with pytest.raises(Crash):
        walk(w)

    assert saved(w).kept_commands() == list(COMMANDS)
```

Notes for this step:
- `test_a_walk_killed_in_a_step_resumes_at_that_step` dies in `verify` and not in `mark_in_progress`. No edge is called inside `mark_in_progress` (the board is real SQLite). `verify` calls `FakeCommandRunner`, which raises the scripted `Crash`. The final commit body says so.
- `test_a_resume_by_a_newly_built_controller_walks_its_own_services`: only the latest checkpoint can be read through a port. So "every checkpoint of the resumed walk has the killed digest" becomes this: the latest checkpoint and the latest `turn` checkpoint both carry the killed digest, and `seq` grew. The final commit body says so.
- `SpyStop` stays. `StopSignal` is the value the caller hands the walk (`WalkSubtask.stop`), not a port. `SpyStop` records the walk's calls on the caller's own object, so it is no fake of a port, and the guard does not list it.

- [ ] **Step 3: Run the file**

Run: `timeout 900 uv run pytest -q tests/modules/workflow/application/test_walk_resume.py`
Expected: 11 passed. If a row fails, follow spec section 7. When the real behavior is wrong, fix it in `unlit/`, with this row as its test. When the real behavior is right, the expectation follows the code, and you write down the change for the final commit body. Never weaken a row to make it pass.

- [ ] **Step 4: Flip each key expectation and see it fail (recipe step 4)**

Change one expectation at a time, run the one test, see it FAIL, then put the expectation back:
- `test_a_killed_walk_resumes_at_the_phase_it_died_in`: `"done"` → `"escalated"`.
- `test_a_walk_killed_in_a_step_resumes_at_that_step`: the `turn_phase(killed)` value `"verify"` → `"mark_in_progress"`.
- `test_a_parked_walk_resumes_to_done`: `"mark_in_progress"` (resumed_at) → `"worktree"`.
- `test_a_refused_resume_leaves_the_card_walkable_and_never_registers`: `isinstance(refused, CheckpointMismatched)` → `not isinstance(...)`.
- `test_a_crashed_checkpoint_keeps_the_walks_commands`: `list(COMMANDS)` → `["other"]`.

Run each with `uv run pytest -q tests/modules/workflow/application/test_walk_resume.py -k <name>`.
Expected: FAIL every time. A row that passes when flipped is fixed in its given, then flipped again. Restore every expectation, then run the file again: 11 passed.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/workflow/application/test_walk_resume.py
git commit -m "tests(workflow): walk_resume runs the real code" -m "Every row walks on the real controller in a held run, through task_walk. The step-crash row dies in verify, where an edge (FakeCommandRunner) can raise, not in mark_in_progress, whose board is real SQLite. The newly-built-controller row walks through rebuilt(w), a second app over the same edges, because a run is held per app; it reads the latest and the latest turn checkpoint, the only ones a port gives, instead of every checkpoint of the walk. SpyStop stays: it records calls on the caller's StopSignal, which is no port." -m "Plan-Hash: <the plan_hash in your brief>"
```

---

### Task D: `test_walk_checked.py` on the real code, then the whole card's checks

**Files:**
- Rewrite: `tests/modules/workflow/application/test_walk_checked.py`

**Interfaces:**
- Consumes from `task_walk` (Task B): `CARD_ID`, `CHECKER`, `FIX_STATUS`, `GATE_CONTEXT`, `GREEN`, `PROTECTED_COMMITTED`, `PROTECTED_IGNORED`, `PROTECTED_LISTED`, `Crash`, `crash`, `briefs`, `events_after`, `head_seq`, `roles`, `saved`, `steps_after`, `summary`, `task_git`, `tasking`, `walk`. From `wired`: `WT`, `Wired`, `declared_workflows`. From `scripted_agent`: `Acts`, `Garbles`, `Passes`.
- Produces: nothing for other tasks.

- [ ] **Step 1: Check where the file sits**

Run: `uv run xarch where tests/modules/workflow/application/test_walk_checked.py`
Expected: a test, integration tier.

- [ ] **Step 2: Write the new file**

Replace the whole content of `tests/modules/workflow/application/test_walk_checked.py` with:

```python
"""Use case: walk one subtask with a checker, through the checked `task` workflow or `repair`, on the real controller
over the edge fakes: a scripted agent, a scripted checker and the fix gates' git answers, in a held run."""

import json

import pytest

from tests.fakes.scripted_agent import Acts, Garbles, Passes
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    CHECKER,
    FIX_STATUS,
    GATE_CONTEXT,
    GREEN,
    PROTECTED_COMMITTED,
    PROTECTED_IGNORED,
    PROTECTED_LISTED,
    Crash,
    briefs,
    crash,
    events_after,
    head_seq,
    roles,
    saved,
    steps_after,
    summary,
    task_git,
    tasking,
    walk,
)
from tests.modules.workflow.application.wired import WT, Wired, declared_workflows
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.contract import CheckpointMismatched, RunPlace
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.command_result import CommandResult

MESSAGE = "the shim is untested"
FINDINGS = CommandResult(1, json.dumps({"findings": [{"message": MESSAGE}]}) + "\n", "")
CLEAN_CHECK = CommandResult(0, '{"findings": []}\n', "")
PROTECTED_CHANGED = ("phase 'fix' gate 'protected_untouched_gate' failed: blocked=protected, detail=the fixer changed "
                     "protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then "
                     "resume.")
UNCOMMITTED = ("phase 'fix' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so the branch "
               "would not hold it: M a.py")
RECHECK_UNCOMMITTED = ("phase 'recheck' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so "
                       "the branch would not hold it: ?? checked-ok")
OWN_FIX_PROTECTED = ("unlit.toml", ".unlit/prompts/fix.md", ".gitignore", ".unlit/.gitignore", ".unlit/prompts/.gitignore")
REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
REPORT = {
    "clean": False,
    "count": 1,
    "findings": [{"command": CHECKER[0], "message": MESSAGE, "file": None, "line": None, "rule": None, "fix": None,
                  "hint": None}],
    "detail": f"1 finding(s) from the check:\n- {MESSAGE}",
    "protected": {"unlit.toml": "missing | uncommitted"},
}


def attempts(run: RunPlace) -> str:
    """The folder of the card's attempts in `run`."""
    return f"{run.folder}/{CARD_ID}"


def capped(run: RunPlace) -> str:
    """The escalation of a recheck that still finds `MESSAGE` at the cap of 2 fixes."""
    return (f"phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:\n"
            f"- {MESSAGE}\nAll of them: {attempts(run)}/recheck.2/findings.json")


def checked(first: CommandResult, **given: object) -> Wired:
    """`tasking` whose checker answers `first` and whose suite is green, each keyword replaced by `given`'s."""
    return tasking(commands=[(["chk"], first), (["uv"], GREEN)], **given)


def cleans(w: Wired) -> Acts:
    """A launch after which every run of the checker prints `CLEAN_CHECK`."""
    return Acts(lambda: w.fakes.commands.answers.insert(0, (["chk"], CLEAN_CHECK)))


def test_a_clean_check_skips_the_fixer():
    w = checked(CLEAN_CHECK)
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.skipped) == ("done", None, ["fix", "recheck"])
    assert (roles(w).count("fixer"), steps_after(w, mark)[-3:]) == (0, ["check", "verify", "mark_done"])


def test_one_fix_then_the_subtask_is_done():
    w = checked(FINDINGS)
    w.agent.plays["fix"] = [cleans(w)]
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    assert (summary(result).status, summary(result).failed_phase) == ("done", None)
    assert (roles(w).count("fixer"), steps_after(w, mark)[-4:]) == (1, ["check", "recheck", "verify", "mark_done"])


def test_the_fixer_reads_the_findings_and_then_the_feedback():
    w = checked(FINDINGS)
    w.agent.plays["fix"] = [Passes(), cleans(w)]

    result, run = walk(w, check_commands=CHECKER)

    first, second = briefs(w, "fix")
    assert (summary(result).status, roles(w).count("fixer")) == ("done", 2)
    assert (MESSAGE in first, "## feedback" in first, "recheck.1" in first) == (True, False, False)
    assert ("## feedback" in second, f"{attempts(run)}/recheck.1/findings.json" in second) == (True, True)


def test_the_cap_escalates_at_recheck_with_the_findings():
    w = checked(FINDINGS)
    mark = head_seq(w)

    result, run = walk(w, check_commands=CHECKER, max_fixes=2)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "recheck", capped(run))
    assert (roles(w).count("fixer"), "verify" in steps_after(w, mark)) == (2, False)


def test_a_changed_protected_path_escalates_at_fix():
    toml = WT / "unlit.toml"
    w = checked(FINDINGS, files={toml: "max_fixes = 2\n"},
                plays={"fix": [Acts(lambda: toml.write_text("max_fixes = 5\n", encoding="utf-8"))]})
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "fix", PROTECTED_CHANGED)
    assert ("recheck" in steps_after(w, mark), "verify" in steps_after(w, mark)) == (False, False)


def test_a_fix_left_uncommitted_escalates_at_fix():
    w = checked(FINDINGS)
    w.agent.plays["fix"] = [Acts(lambda: w.fakes.git.answers.__setitem__(FIX_STATUS, " M a.py\n"))]
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "fix", UNCOMMITTED)
    assert "recheck" not in steps_after(w, mark)


def test_a_broken_checker_escalates_at_check():
    w = checked(CommandResult(1, "not json\n", ""))

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail.startswith("CheckError: ")) == ("escalated", "check", True)
    assert "printed no findings document" in found.detail
    assert roles(w).count("fixer") == 0


def test_a_resume_keeps_the_loop_count():
    w = checked(FINDINGS, plays={"fix": [Passes(), Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w, check_commands=CHECKER)
    killed = saved(w)

    result, _ = walk(w, check_commands=CHECKER, resume_from=killed)

    assert NextTurn.of(killed.checkpoint.agent) == NextTurn("fix", 1)
    assert (summary(result).status, summary(result).failed_phase, summary(result).resumed_at) == (
        "escalated", "recheck", "fix")
    assert roles(w).count("fixer") == 3


def test_a_resume_under_another_cap_is_mismatched():
    w = checked(FINDINGS, plays={"fix": [Acts(crash)]})
    with pytest.raises(Crash):
        walk(w, check_commands=CHECKER, max_fixes=2)
    kept = saved(w)
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER, max_fixes=3, resume_from=kept)

    assert result == CheckpointMismatched(mismatch_message(kept, "task", declared_workflows(w).task(3).digest()))
    assert (roles(w).count("fixer"), events_after(w, mark), saved(w).seq) == (1, [], kept.seq)


def test_repair_walks_from_a_seeded_report():
    w = checked(CLEAN_CHECK)
    mark = head_seq(w)

    result, _ = walk(w, workflow="repair", check_commands=CHECKER, extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (summary(result).status, summary(result).failed_phase) == ("done", None)
    assert (roles(w), steps_after(w, mark)) == (["fixer"], ["recheck"])
    assert MESSAGE in briefs(w, "fix")[0]


def test_a_repair_fix_with_its_own_prompt_runs_to_the_launcher_with_no_card():
    own_fix = {"step": {"fix": {"prompt": {"path": ".unlit/prompts/fix.md", "text": "Fix what the check found."}}}}
    listings = {(*listing[:-2], *OWN_FIX_PROTECTED): answer
                for listing, answer in ((PROTECTED_LISTED, "unlit.toml\0"), (PROTECTED_IGNORED, ""),
                                        (PROTECTED_COMMITTED, ""))}
    w = checked(CLEAN_CHECK, git={**task_git(), **listings})
    mark = head_seq(w)

    result, _ = walk(w, workflow="repair", check_commands=CHECKER, task_edits=own_fix, card=None,
                     extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (summary(result).status, summary(result).failed_phase) == ("done", None)
    assert (roles(w), steps_after(w, mark)) == (["fixer"], ["recheck"])
    assert "Fix what the check found." in briefs(w, "fix")[0]
    assert "## plan_hash" not in briefs(w, "fix")[0]


def test_a_repair_fix_whose_on_fail_names_a_task_step_escalates_at_fix():
    w = checked(CLEAN_CHECK, plays={"fix": [Garbles("not json")]})

    result, run = walk(w, workflow="repair", check_commands=CHECKER,
                       task_edits={"step": {"fix": {"on_fail": "review"}}},
                       extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (summary(result).status, summary(result).failed_phase, roles(w)) == ("escalated", "fix", ["fixer", "fixer"])
    assert summary(result).detail == (
        f"{attempts(run)}/fix.2/result.json is not valid JSON: Expecting value: line 1 column 1 (char 0)")
    assert saved(w).checkpoint.reason == "escalated"


def test_a_recheck_over_work_no_commit_holds_escalates_at_recheck_at_the_cap():
    w = checked(FINDINGS, git={**task_git(), FIX_STATUS: ["", "?? checked-ok\n"]})
    w.agent.plays["fix"] = [cleans(w)]
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER, max_fixes=1)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "recheck", RECHECK_UNCOMMITTED)
    assert "verify" not in steps_after(w, mark)


def test_a_recheck_over_work_no_commit_holds_sends_the_fixer_back_below_the_cap():
    w = checked(FINDINGS, git={**task_git(), FIX_STATUS: ["", "?? checked-ok\n", "", ""]})
    w.agent.plays["fix"] = [cleans(w)]

    result, _ = walk(w, check_commands=CHECKER, max_fixes=2)

    assert (summary(result).status, roles(w).count("fixer")) == ("done", 2)
    assert "the fix is not committed" in briefs(w, "fix")[1]
```

`REPAIR_REFUSED` keeps its value, as the spec asks, although no row reads it (the old file did not read it either). `ruff` does not flag an unused module constant.

- [ ] **Step 3: Run the file**

Run: `timeout 900 uv run pytest -q tests/modules/workflow/application/test_walk_checked.py`
Expected: 14 passed. A failing row is handled as in Task C Step 3 (spec section 7). If a `FIX_STATUS` list raises `LookupError` (Review Focus 5), the walk asks git for that status once more than the old rig did. Add one `""` item for the extra call, and write the reason down for the commit body.

- [ ] **Step 4: Flip each key expectation and see it fail (recipe step 4)**

Change one expectation at a time, run the one test, see it FAIL, then put it back:
- `test_one_fix_then_the_subtask_is_done`: fixer count `1` → `2`.
- `test_the_cap_escalates_at_recheck_with_the_findings`: `"recheck"` → `"fix"`.
- `test_a_changed_protected_path_escalates_at_fix`: `"fix"` → `"recheck"`.
- `test_a_fix_left_uncommitted_escalates_at_fix`: `UNCOMMITTED` → `PROTECTED_CHANGED`.
- `test_a_broken_checker_escalates_at_check`: `"check"` → `"recheck"`.
- `test_a_recheck_over_work_no_commit_holds_escalates_at_recheck_at_the_cap`: `RECHECK_UNCOMMITTED` → `UNCOMMITTED`.
- `test_a_resume_under_another_cap_is_mismatched`: `.task(3)` → `.task(2)`.
- `test_the_fixer_reads_the_findings_and_then_the_feedback`: `"## feedback" in second` expected `True` → `False`.

Run each with `uv run pytest -q tests/modules/workflow/application/test_walk_checked.py -k <name>`.
Expected: FAIL every time. A row that passes when flipped is fixed in its given. Restore every expectation, then run the file again: 14 passed.

- [ ] **Step 5: The ids are the same as before**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_checked.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt && echo SAME`
Expected: `SAME` (25 ids). If `/tmp/before.txt` is gone, compare the test names with the committed files of before Task C instead: `diff <(git show HEAD~2:tests/modules/workflow/application/test_walk_resume.py HEAD~2:tests/modules/workflow/application/test_walk_checked.py | grep -o '^def test_[a-z_]*') <(cat tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_checked.py | grep -o '^def test_[a-z_]*') && echo SAME` (HEAD~2 is the Task B commit when Tasks C and D each made one commit; check with `git log --oneline -4`).

- [ ] **Step 6: Nothing is deleted (recipe step 7)**

Run: `grep -rlw walk_rig tests/ | sort` and `grep -rlwE "FakeBoardPort|FakeFiles|FakeSuiteLogs|FakeAgentLauncher|FakeDispatchFiles|FakeRecordedRuns|FakeRepoDocReader|FakeRepositoryLock|FakeScratch" tests/ | sort`
Expected: `walk_rig` is still imported by `test_walk_task.py`, `test_walk_declared.py` and `test_walk_exactly_once.py`. Every legacy fake still has users. Neither `test_walk_resume.py` nor `test_walk_checked.py` appears in either list. Delete nothing.

- [ ] **Step 7: Durations (recipe step 8)**

Run: `timeout 900 uv run pytest -q --durations=10 tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_checked.py tests/modules/harness/application/test_scripted_agent.py`
Expected: all pass. Write down every test over 1 s with its time, for the final report. Each walk builds an app and SQLite, and the resume rows walk two or three times, so some are expected. Fix one only when a cause in this card's code is plain (for example, an extra `tasking` or an extra walk). Otherwise name it.

- [ ] **Step 8: Architecture meta-tests and the gates**

Run: `uv run pytest -q tests/architecture && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. The rows of `docs/project/engine-test-map/test_resume.md`, `test_cancellation.md` and `test_stop_bridge.md` name these files' function names, which are kept, so no row changes.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/test_walk_checked.py
git commit -m "tests(workflow): walk_resume, walk_checked run the real code" -m "Both files walk CARD's subtask on the real WorkflowController built by wired() over the edge fakes, in a run held through running(w), through tests/modules/workflow/application/task_walk.py. They import no walk_rig, FakeBoardPort, FakeFiles, FakeSuiteLogs, FakeCommandRunner or FakeGitPort." -m "- The step-crash row of walk_resume dies in verify (FakeCommandRunner raises), not in mark_in_progress, whose board is real SQLite.
- The newly-built-controller row resumes through rebuilt(w), a second app over the same edges, since a run is held per app; it reads the latest and the latest turn checkpoint instead of every checkpoint of the walk.
- SpyStop stays: it records the walk's calls on the caller's StopSignal, which is no port.
- The knob's tests are in tests/modules/harness/application/test_scripted_agent.py, not tests/acceptance/test_edges.py.
- <one line for each other place the code won, from Tasks B to D; delete this line when there is none>" -m "Plan-Hash: <the plan_hash in your brief>"
```

No `Dropped:` line: every id is kept.

---

## Self-Review

1. **Spec coverage.** §4.1 → Task A, with the two named tests plus one for Review Focus 4. §4.2 → Task B (every name the spec lists; `controller=` replaced by `rebuilt`, see "Where this plan follows the code"). §4.3 mapping → used in Tasks C and D. §4.4 (11 rows) → Task C. §4.5 (14 rows) → Task D. §5 error paths: crash at a launch (C rows 1, 3, 4, 5, 10, 11; D rows 8, 9), crash in a step (C row 2), stop (C rows 6, 7, 8), mismatch (C row 10, D row 9), critic and garble (C row 3, D row 12), checker states (D rows 1-7), protected, uncommitted and recheck (D rows 5, 6, 13, 14). "Propagation seen first" → Task B Step 5. §6 none dropped → Task D Step 5. §7 → Task C Step 3 and Task D Step 3. §8 recipe steps 1, 4, 7, 8 and 9 → Task C Step 1, C Step 4 / D Step 4, D Step 6, D Step 7, D Step 9.
2. **Placeholders.** The only angle-bracket fields are `<the plan_hash in your brief>` (a value the executor has) and the commit body's "other places the code won" line. That line is filled from what Tasks B to D wrote down, or deleted.
3. **Types.** `walk` returns `(WalkSubtaskResult, RunPlace)` in every task; `saved` returns `SavedCheckpoint`; `turn_phase` takes a `SavedCheckpoint`; `steps_after`, `agents_after` and `events_after` take `(w, seq)`; `cleans(w)` returns `Acts`; `checked(first, **given)` returns `Wired`.
4. **Review Focus.** Five lines, each pinned by a named test.

---
<!-- task-pipeline: validated -->
