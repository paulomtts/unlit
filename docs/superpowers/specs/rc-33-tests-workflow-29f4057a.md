# RC.33 tests(workflow): walk_integrate, describe_workflows, check_worktree, explain_task run the real code

Card `29f4057a`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 33, and "The
migration recipe".

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P**;
- the RC.31 and RC.32 specs in this tree (`docs/superpowers/specs/rc-31-tests-workflow-8ef7ec69.md`,
  `rc-32-tests-workflow-e9790e56.md`), cited as **RC.31 §n**, **RC.32 §n**.

## 1. Goal

After this card the four files

| File | Lines | Ids |
|---|---|---|
| `tests/modules/workflow/application/test_check_worktree.py` | 142 | 15 |
| `tests/modules/workflow/application/test_describe_workflows.py` | 101 | 9 |
| `tests/modules/workflow/application/test_explain_task.py` | 147 | 9 |
| `tests/modules/workflow/application/test_walk_integrate.py` | 80 | 9 |

build the real `WorkflowController` through `wired(...)` / `controller(...)` of
`tests/modules/workflow/application/wired.py`, keep every path, function name and row id except the one named in
section 6, and assert only on a `Result`, a raised error, a real read (a file, the recorded run, the real role bundles,
the real declared workflows), or what an edge fake recorded (`FakeGitPort.calls`, `FakeCommandRunner.calls`,
`ScriptedAgent.launches`). None of the four imports `helpers.py`, `walk_rig.py`, `services/declared_workflows.py`,
`FakeFiles` or `FakeCommandRunner` any more. Nothing in `unlit/` changes unless a real-code test finds a bug (section 7).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Workflow tests keep `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper`, `FakeClock`; the other workflow fakes and the three journal mocks go | D §5.5 (line 436); P Story F, first paragraph |
| Edges are the ten of D §4.1 plus `Mock(spec=Reexec)`; no fake for `unlit`'s own code, disk or SQLite | D §4.1 (lines 215-228) |
| Disk and SQLite are real, in `SANDBOX`; `conftest.py` empties it before every test | D §5.3 (lines 364-396); RC.31 §5 |
| The agent is `ScriptedAgent` behind `FakeProcessLauncher`; a scripted launcher result becomes a play, an assertion on `launcher.prompts` one on `agent.launches` and the brief file | D §5.4 (line 403); P recipe bullets |
| An assertion on a mocked journal becomes a read of the recorded run (`app.runstore`) | P recipe bullets |
| A service a test needs is built from `Wired.app.ports.workflow` and the workflow services, as `bootstrap/app.py` builds it | P Story F "Interfaces", fourth bullet |
| A failure of the outside world is injected at the edge, else a real sandbox condition, else it moves to the adapter's unit test; a fake-only case is deleted and named | D §3.1 (lines 80-88); recipe step 6 |
| A test keeps its path, function name and row ids; a gone id is listed under `Dropped:` | D §7 (lines 457-468) |
| `pytest --durations=10 <files>`: any test over 1 s is fixed or named | D §8 (line 488); recipe step 8 |
| No `#` comments; docstrings state the contract; no wall clock in tests | `CLAUDE.md`; `tests/architecture/test_no_wall_clock.py` |
| `services/worktree_answers.py`, `services/integrate_answers.py`, `helpers.py`, `walk_rig.py`, `services/declared_workflows.py` stay as they are (later cards use them, Task 51 deletes them) | P Task 51; RC.32 §2 |
| Where card, spec or plan and the code disagree about what exists, the code wins | card rules |

## 3. Files

| File | Action | `xarch where` |
|---|---|---|
| `tests/modules/workflow/application/wired.py` | modify: add `declared_workflows(w)` and `running(w, run_id)` (section 4.1) | test support, integration tier |
| `tests/modules/workflow/application/test_wired.py` | modify: one test per new helper (section 8) | test, integration tier |
| `tests/modules/workflow/application/test_check_worktree.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_describe_workflows.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_explain_task.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_walk_integrate.py` | modify | test, integration tier |

Integration tier imports (`uv run xarch where`): controller, services, logic, domain, ports, contract, kernel,
`bootstrap/`, `tests/fakes/`, `tests/modules/workflow/`. Not `adapters/`. Run `uv run xarch where <file>` before editing
each file.

## 4. Observable behavior

`REPO`, `WT`, `BRANCH`, `BASE` are those of `wired.py` (`SANDBOX/repo`, `SANDBOX/repo/.claude/worktrees/m1/task-9`,
`m1/task-9`, `main`).

### 4.1 Two helpers in `wired.py`

The files need two pieces of real state `wired(...)` does not give today. Both go in `wired.py` because the walk files
of Tasks 34 to 36 and the service files of Tasks 37 to 48 need the same (recipe step 3: "it writes that state through
the real controller or `App.ports`").

- **`declared_workflows(w: Wired) -> DeclaredWorkflowsService`**: the declared-workflows service built exactly as
  `bootstrap/app.py` builds it (`unlit/bootstrap/app.py:619-633` in this tree: `WorktreeService`, `PlanCheckService`,
  `DocsCommitService` with `DocsBackfillService`, `RollupService`, `VerifyService`, `MergeGateService`, `CheckService`,
  and `ports.roles`), over `w.app.ports.workflow`, `w.fakes.git`, `w.fakes.commands` and `w.fakes.clock`. Contract:
  `declared_workflows(w).task(...)`, `.integrate()`, `.repair(...)` give the workflows `w.workflow` describes and
  explains, so their `digest()` equals the digest the controller reports for the same arguments.
- **`running(w: Wired, run_id: str = "run-1")`**: a context manager. On enter it holds the run `run_id` of `REPO`
  through the real runstore controller (`w.app.runstore.hold_run(HoldRun(REPO, run_id))`, which must answer `RunHeld`),
  opens its folder (`open_run_folder(OpenRunFolder(run_id))`) and yields `RunPlace(run_id, <that folder>)`. On exit,
  normal or by an exception, it releases the hold (`ReleaseRun(token)`), so the lease heartbeat thread stops before the
  next test empties the sandbox. A hold that is not `RunHeld` raises `AssertionError` naming the result. The
  `RunstoreJournal` refuses every write with no held run (`NoRunOpenError`, runstore controller), so a walk needs it.

Signatures follow the code where it differs (card rule): read `HoldRun`, `RunHeld`, `OpenRunFolder`, `ReleaseRun` in
`unlit/modules/runstore/contract/` and the constructor arguments in `bootstrap/app.py` before writing them.

### 4.2 `test_check_worktree.py` (14 rows + 1 standalone)

- `WT = "/case/wt"` and `ROOT` become `wired`'s `WT` (`ROOT = WT`, the text `str(WT)` where the git argvs and the
  runner's `cwd` need a string). `STATUS`, `HIDDEN`, `LISTING`, `IGNORED`, `TREE`, `GIT_FAILED` follow the new path.
- `a_tree()` becomes real files: `files={WT / "unlit.toml": PROFILE, WT / "pyproject.toml": b"project"}, folders=[WT]`.
- `a_git(changes)` returns the answer dict (not a `FakeGitPort`) and is passed as `wired(git=...)`.
- The row's `given` becomes `commands=given`; `runner.calls` becomes `w.fakes.commands.calls`; the `ran` column names
  `str(WT)` as the `cwd`, in the shape `FakeCommandRunner` records (`(argv, cwd, env)`).
- `"/case/missing"` becomes `REPO / "missing"` (never made); its `StepRefused` text names
  `PosixPath('<SANDBOX>/repo/missing')`, built from the path's `repr`, as `test_verify_suite.py` does. The relative row
  keeps `PosixPath('wt')`.
- `FINGERPRINT` and `ONLY_PROFILE` stay: they hash the bytes written, and `BLOB` is a scripted git answer.
- `test_an_unexpected_error_propagates`: `commands=[(["lint"], RuntimeError("boom"))]`, same tree and git; still
  raises `RuntimeError("boom")`.
- Every row has an edge route (git, commands) or a real sandbox route (missing folder): nothing is dropped.

### 4.3 `test_describe_workflows.py` (9 ids)

- `walk_parts().controller` becomes `controller()`.
- Every `declared().service` becomes `declared_workflows(w)` for a `w = wired()` (one per test is enough; the digest
  does not depend on state). The expected digests are thus computed by real code. `Workflow.digest` hashes phase names
  and arguments, not role text (`unlit/modules/workflow/domain/phases.py`), so the digests of the real role bundles
  equal those the fake ones gave; if they do not, the code wins and the expectation follows the real service.
- The `REFUSED` rows and `test_without_a_cap_the_command_is_today_s` keep their expectations.
- No drops.

### 4.4 `test_explain_task.py` (8 ids kept, 1 dropped)

- `explained(**fields)` and the refused test use `controller()`.
- The expected brief text is built from the **real** role bundles: `standing_text(roles.load(role), None, notes)` from
  `unlit/modules/workflow/application/logic/brief.py`, with `roles = wired().app.ports.workflow.roles` and `notes`
  `engine_notes(...)` where the old test passed them (else `None`). The real bundles of `coder`, `planner` and
  `spec_author` carry `methodology/` files, which `standing_text` includes; the test does not join system text and
  `PROCESS_SAFETY_BLOCK` by hand any more. `standing()` and the `bundle`/`role_files` imports go.
- The own agent step `security_review` (prompt text `SECURITY_TEXT`, no role bundle) keeps its expected text as the
  real code renders it; if `standing_text` does not apply to it, its expectation stays the hand-joined
  `SECURITY_TEXT` + `PROCESS_SAFETY_BLOCK` + notes, as today.
- `line.text.startswith(role_files().load(line.does).system)` becomes the same over `roles.load(line.does).system`.
- `TASK_DIGEST` stays a constant (it pins the built-in task's digest); the other digests come from
  `declared_workflows(w)` (section 4.1).
- `test_a_role_that_does_not_load_with_no_flow_propagates` is dropped (section 6).

### 4.5 `test_walk_integrate.py` (6 rows + 3 standalone)

Each test does `w = wired(folders=[WT], commands=[(["uv"], suite)], ...)` (every walk, rows and standalone tests:
`suite` is `GREEN = CommandResult(0, "1 passed\n", "")` unless the row says `RED`; the old `Rig` gave every walk the
folder `WT` and the runner's directory `WT`, and the real `VerifyService` refuses a worktree `FakeCommandRunner` does
not list as a directory), then `with running(w) as run:` walks
`w.workflow.walk_subtask(WalkSubtask(workflow="integrate", story_id=STORY, subtask=SUBTASK, repo_dir=REPO, run=run,
agents=AgentSettings("direct"), commands=("uv run pytest -q",), card=CARD, extra_context=context))`, where `context` is
`INTEGRATE_CONTEXT` unless the row's `when` gives an `extra_context`, which replaces it whole (the old
`{"extra_context": INTEGRATE_CONTEXT} | when`). `SUBTASK` is a frozen dataclass defined in the test file that satisfies
`SubtaskFacts` (`unlit/modules/workflow/domain/subtask.py`) with `card_id=CARD_ID`, `branch=BRANCH`,
`base_branch=BASE`, `worktree_path=WT` (the sandbox values of `wired.py`): `helpers.Subtask`'s default
`worktree_path` is `/abs/wt`, outside the sandbox, and the file may not import `helpers.py`.
`CARD` (id `6215a331-2bbe-4093-b12c-242769c5049a`, title "The engine's loop",
`in_progress`), `STORY`, `INTEGRATE_CONTEXT` keep their values, defined in the test file (they may be imported from
`walk_rig.py` while it exists only if nothing else of the rig is; defining them locally is preferred). The card need not
be on the board for `integrate`; it may be given as `cards=[CARD]` if the real walk needs it.

**Git script**, built in the test file over `str(REPO)` and `str(WT)` with the parameterized builders of
`services/integrate_answers.py` (`refs_argv`, `listing`, `origin_probe`, `absent`, `add`, `counted`, `finished`,
`in_progress`) and `porcelain`/`refs` of `services/worktree_answers.py`: the branch list holding `BASE` and `BRANCH`, a
worktree list holding only `REPO` on `BASE`, no `origin/main`, the local `refs/heads/main` probe (argv
`("-C", str(REPO), "rev-parse", "--verify", "--quiet", "refs/heads/main")`, written out in the test file: no builder of
`integrate_answers.py` makes it; `worktree_answers.VERIFY_LOCAL` names `/abs/repo`) answering `absent(<that argv>)`, the
`git worktree add` of `WT` on `BRANCH`, a commit count of `1`, then `finished(str(WT))` by default. Rows override the
merge-gate answers with `finished(str(WT))` or `in_progress(str(WT))` as today. Builders whose default names `/abs/...`
are always called with the sandbox path.

**Rows**

| Id (kept) | `wired` state | Expected (unchanged in meaning) |
|---|---|---|
| a resolver that finishes the merge ends done and verify runs in the worktree | default (`folders=[WT]`, `GREEN`, no plays) | `("done", None, None)`, 1 resolve launch |
| leftover markers are retried once with the gate's feedback then escalate | `files={WT/"a.js": MARKED}`, git with `finished` | `("escalated", "resolve", MARKERS_LEFT)`, 2 |
| a resolved claim without a finished merge is refused by the gate | `files={WT/"a.js": MARKED}`, git with `in_progress` | `("escalated", "resolve", NOT_FINISHED)`, 2 |
| a result that fails the schema twice escalates at resolve | `plays={"resolve": [Garbles("not json")]}` | `("escalated", "resolve", NOT_JSON)`, 2 |
| a clean resolve followed by a red suite escalates at verify | `suite` is `RED` | `("escalated", "verify", RED_SUITE)`, 1 |
| an extra context without merge_tip is refused before any dispatch | default; `when` gives `extra_context={"conflict_files": ["a.js"]}` | `WalkRefused("resolve", NO_MERGE_TIP)`, 0 |

- `WT` holds no `.git`, so a passing `ScriptedAgent` resolve does no git work and the markers stay (D §5.4).
- `NOT_JSON` names the real attempt file: `run.folder / CARD_ID / "resolve.2" / "result.json"` with `run` the place
  `running` yielded; it is built inside the test, not at module level.
- The launch count is `sum(launch.phase == "resolve" for launch in w.agent.launches)`.
- `test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card`: `w.fakes.commands.calls ==
  [(["uv", "run", "pytest", "-q"], str(WT), {"UNLIT_RUN_ID": "run-1", "UNLIT_CARD_ID": CARD_ID})]` (shape as the fake
  records it).
- `test_a_clean_integration_runs_its_suite_in_the_worktree`: the set of `cwd`s of `w.fakes.commands.calls` is
  `{str(WT)}`.
- `test_a_retried_resolve_is_briefed_with_the_gates_feedback`: `rig.launcher.prompts[i]` becomes
  `w.agent.launches[i].brief.read_text()` for `i` in `0, 1`: `MARKERS_LEFT` is absent from the first brief and present
  in the second.

## 5. Error paths

The error paths are those the files already prove, each now reached through real code or an edge:

- a git failure scripted on `FakeGitPort` (check_worktree `GIT_FAILED`);
- a command that cannot start or raises, scripted on `FakeCommandRunner` (check_worktree `FileNotFoundError`,
  `RuntimeError("boom")`);
- a missing or relative folder (check_worktree; real sandbox condition);
- a flow that does not resolve (describe_workflows, explain_task `REFUSED`; real declaration logic);
- an agent that writes an invalid result (walk_integrate `Garbles`), a merge gate that refuses (git answers), a red
  suite (`FakeCommandRunner`), a context missing `merge_tip` (real walk preflight).

A role bundle that does not load cannot be produced through the real `PackagedRoleFiles`: it reads the packaged
bundles outside the sandbox, and the integration tier may not import `adapters/` to point it elsewhere. That case is
dropped (section 6).

## 6. Dropped

- `tests/modules/workflow/application/test_explain_task.py::test_a_role_that_does_not_load_with_no_flow_propagates`:
  moved to `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises]`.
  No row of `docs/project/engine-test-map/` names this id (checked with `grep`), so no map row changes.

No other id goes. If recipe step 4 shows another row cannot reach its path over real code, the engineer stops and
reports it; a row is never kept alive with a new fake.

## 7. A bug the real code shows

If a migrated row fails because real code behaves differently from the fake and the real behavior is wrong, the bug is
fixed in `unlit/` in this card, with the migrated row (or a new one) as its test, and written up in
`docs/project/engine-deviations.md` when it deviates from `am`. If the real behavior is right and the fake was wrong,
the expectation follows the code and the commit body says so.

## 8. Tests that prove it

All files are integration tier: each drives one use case through the real controller built by `bootstrap/` over the
edge fakes, with real disk and SQLite in the sandbox.

- **`test_wired.py`, two new tests** (integration tier; they prove the support code the other files trust):
  - `test_declared_workflows_digests_what_the_controller_describes`: for `w = wired()`,
    `w.workflow.describe_workflows(DescribeWorkflows(max_fixes=2))` lists digests equal to
    `declared_workflows(w).task(2).digest()`, `.integrate().digest()`, `.repair(2).digest()`.
  - `test_running_holds_the_run_and_releases_it`: inside `with running(w) as run:` `run.run_id == "run-1"` and
    `run.folder` exists under `DATA`; after the block a second `hold_run(HoldRun(REPO, "run-1"))` answers `RunHeld`
    (the lease is free), and is released.
- **Recipe step 1:** `uv run pytest --collect-only -q <the four files> > /tmp/before.txt` (42 ids).
- **Recipe step 4 (Review Focus 2):** flip one expected outcome per `Result` variant, see the real outcome in the
  failure, put it back:
  - check_worktree: `WorktreeChecked` clean, `WorktreeChecked` with findings, `CheckUnrunnable` (cannot start; git
    status; hidden file), `StepRefused` (missing folder, no command); the standalone test with a green command;
  - describe_workflows: `WorkflowsDescribed` (one digest flipped), `TaskEditsRefused`;
  - explain_task: `TaskExplained` (one line's text flipped), `TaskEditsRefused`;
  - walk_integrate: `done`, each `escalated` row (`resolve` gate, schema, `verify`), `WalkRefused`; the launch count
    of one row; the brief assertion of the retried-resolve test.
  A row that passes with its outcome flipped is fixed in its `given`.
- **Recipe step 7:** `FakeFiles`, `FakeCommandRunner`, `FakeRoleFiles`, `FakeAgentLauncher`, `FakeBoardPort`,
  `FakeRecordedRuns`, `FakeRepositoryLock`, `FakeSuiteLogs`, `FakeDispatchFiles`, `FakeRepoDocReader`, `helpers.py`,
  `walk_rig.py`, `services/declared_workflows.py`, `services/integrate_answers.py`, `services/worktree_answers.py` keep
  users in later batches: `grep -rlw` each; nothing is deleted; `LEGACY_WORKFLOW`, `LEGACY_SHARED` and `LEGACY_MOCKS`
  in `tests/architecture/test_fakes_are_edges.py` stay unchanged.
- **Recipe step 8:** `uv run pytest -q --durations=10 <the four files> tests/modules/workflow/application/test_wired.py`
  all pass; any test over 1 s is fixed or named in the report (each walk builds an app and SQLite; the probe walk took
  about 1 s with startup). `--collect-only` after differs from before only by the dropped id.
  `uv run pytest -q tests/architecture` passes.
- **Recipe step 9:** the three gates, then one commit
  `tests(workflow): walk_integrate, describe_workflows, check_worktree, explain_task run the real code`, body:
  `Dropped: test_a_role_that_does_not_load_with_no_flow_propagates: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises]`,
  plus a line naming the two `wired.py` helpers and any place the code won over the card.

## 9. Out of scope

- `wired(busy=...)` and every lock row (RC.32 §0, §8); this card needs no lock refusal.
- The other files of Story F (Tasks 34 to 51) and their rigs; deleting any fake, helper, rig, answers file or port
  test; the `LEGACY_*` tuples (Task 51).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py` (except a needed knob as its own small commit with a test in
  `tests/acceptance/test_edges.py`), `tests/fakes/fake_board_port.py`.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; the profile; `pytest-xdist`; any `unlit/`
  change other than a bug of section 7.

## 10. Handoff notes for the planner

- Three tasks suit (Task Right-Sizing): (A) the two `wired.py` helpers with their `test_wired.py` tests;
  (B) `test_check_worktree.py`, `test_describe_workflows.py`, `test_explain_task.py` (path and wiring swap, real
  bundles, real digests); (C) `test_walk_integrate.py` (held run, git script over the sandbox paths, plays).
- Copy prior migrations: `test_verify_suite.py` (commands, `folders=[WT]`, `w.fakes.commands.calls`) and
  `test_explain_flow.py` (`controller()`).
- Read `FakeCommandRunner.calls`' tuple shape (`tests/fakes/fake_command_runner.py`) and `AgentLaunch`
  (`tests/fakes/scripted_agent.py:42`) before writing assertions.
- The integrate git script: read `walk_rig.clean_git()` (`tests/modules/workflow/walk_rig.py:241`) for the keys an
  integrate walk meets (`REFS`, `LIST`, `PROBE`, `VERIFY_LOCAL`, `add(WT, BRANCH)`, `rev_list()`, `finished()`); the
  task-only keys (docs commit, checker fingerprint) are not needed. `relocated()` maps one prefix to `REPO` only, and
  `WT` is not `REPO`'s sibling, so build the dict over the sandbox paths rather than relocating it.
- `running` must release the hold even when the walk raises, or the heartbeat thread outlives the test (Review Focus 3).
- The commit is made by the executing engineer, never by the spec or plan step.
