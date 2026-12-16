## Spec: RC.33 tests(workflow): walk_integrate, describe_workflows, check_worktree, explain_task run the real code

Card `29f4057a`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 33, and "The
migration recipe".

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P**;
- the RC.31 and RC.32 specs in this tree (`docs/superpowers/specs/rc-31-tests-workflow-8ef7ec69.md`,
  `rc-32-tests-workflow-e9790e56.md`), cited as **RC.31 §n**, **RC.32 §n**.

### 1. Goal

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

### 2. Inherited constraints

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

### 3. Files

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

### 4. Observable behavior

`REPO`, `WT`, `BRANCH`, `BASE` are those of `wired.py` (`SANDBOX/repo`, `SANDBOX/repo/.claude/worktrees/m1/task-9`,
`m1/task-9`, `main`).

#### 4.1 Two helpers in `wired.py`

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

#### 4.2 `test_check_worktree.py` (14 rows + 1 standalone)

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

#### 4.3 `test_describe_workflows.py` (9 ids)

- `walk_parts().controller` becomes `controller()`.
- Every `declared().service` becomes `declared_workflows(w)` for a `w = wired()` (one per test is enough; the digest
  does not depend on state). The expected digests are thus computed by real code. `Workflow.digest` hashes phase names
  and arguments, not role text (`unlit/modules/workflow/domain/phases.py`), so the digests of the real role bundles
  equal those the fake ones gave; if they do not, the code wins and the expectation follows the real service.
- The `REFUSED` rows and `test_without_a_cap_the_command_is_today_s` keep their expectations.
- No drops.

#### 4.4 `test_explain_task.py` (8 ids kept, 1 dropped)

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

#### 4.5 `test_walk_integrate.py` (6 rows + 3 standalone)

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

### 5. Error paths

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

### 6. Dropped

- `tests/modules/workflow/application/test_explain_task.py::test_a_role_that_does_not_load_with_no_flow_propagates`:
  moved to `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises]`.
  No row of `docs/project/engine-test-map/` names this id (checked with `grep`), so no map row changes.

No other id goes. If recipe step 4 shows another row cannot reach its path over real code, the engineer stops and
reports it; a row is never kept alive with a new fake.

### 7. A bug the real code shows

If a migrated row fails because real code behaves differently from the fake and the real behavior is wrong, the bug is
fixed in `unlit/` in this card, with the migrated row (or a new one) as its test, and written up in
`docs/project/engine-deviations.md` when it deviates from `am`. If the real behavior is right and the fake was wrong,
the expectation follows the code and the commit body says so.

### 8. Tests that prove it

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

### 9. Out of scope

- `wired(busy=...)` and every lock row (RC.32 §0, §8); this card needs no lock refusal.
- The other files of Story F (Tasks 34 to 51) and their rigs; deleting any fake, helper, rig, answers file or port
  test; the `LEGACY_*` tuples (Task 51).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py` (except a needed knob as its own small commit with a test in
  `tests/acceptance/test_edges.py`), `tests/fakes/fake_board_port.py`.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; the profile; `pytest-xdist`; any `unlit/`
  change other than a bug of section 7.

### 10. Handoff notes for the planner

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

---

# RC.33 tests(workflow): walk_integrate, describe_workflows, check_worktree, explain_task run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_check_worktree.py`, `test_describe_workflows.py`, `test_explain_task.py` and `test_walk_integrate.py` build the real `WorkflowController` through `wired(...)` / `controller(...)`, keep 41 of their 42 ids (one dropped and named), and assert only on a `Result`, a raised error, a real read, or an edge fake's record.

**Architecture:** `wired.py` gains two helpers: `declared_workflows(w)` (the `DeclaredWorkflowsService` built as `bootstrap/app.py` builds it, over the wired app's ports and edge fakes) and `running(w, run_id)` (a context manager holding a run through the app's own run records, yielding its `RunPlace`, releasing on exit). The four files then swap `helpers.walk_parts`, `services/declared_workflows.py` and `walk_rig.Rig` for `wired`, with paths moved into `SANDBOX`. Nothing in `unlit/` changes.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-33-tests-workflow-29f4057a.md` (prepended above this plan, headings one level down).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- A test keeps its path, function name and row ids; the one gone id is listed under `Dropped:` in the commit body.
- Edges are the ten of D §4.1 plus `Mock(spec=Reexec)`; no fake for `unlit`'s own code, disk or SQLite.
- Disk and SQLite are real, in `SANDBOX`; `conftest.py` empties it before every test.
- No test asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`).
- `services/worktree_answers.py`, `services/integrate_answers.py`, `helpers.py`, `walk_rig.py`, `services/declared_workflows.py` stay as they are: do not edit or delete them.
- Do not delete any fake; do not touch `LEGACY_WORKFLOW`, `LEGACY_SHARED`, `LEGACY_MOCKS` in `tests/architecture/test_fakes_are_edges.py`.
- The integration tier may not import another module's `contract/` or `domain/` (`xarch check --strict`); `bootstrap/` objects reached through `w.app` are fine.
- Out of scope, untouched: everything in `unlit/`, `tests/fakes/`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile.
- `pytest --durations=10 <the four files> test_wired.py`: any test over 1 s is fixed or named in the report.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never loosen the profile, a guard, a gate or an existing test.

## Where the code won over the spec (read first)

The spec's section 4.1 says `running` calls `w.app.runstore.hold_run(HoldRun(...))`, `open_run_folder(OpenRunFolder(...))` and `release_run(ReleaseRun(...))`. That needs `from unlit.modules.runstore.contract import ...` in `wired.py`, and `uv run xarch check --strict` refuses it (checked while planning):

```
tests/modules/workflow/application/...: a test of controller/ (integration tier) may not import contract/ of modules/runstore
```

The guard is not loosened. The same real calls are reached through the adapters `bootstrap/` already built and `App.ports` exposes, so no import of another module is needed:

- `w.app.ports.runs.records` is `RunstoreRunRecords` (`unlit/bootstrap/runstore_run_records.py:118`), over the real runstore controller. `records.locate(REPO)` then `records.hold(run_id, ())` is a context manager that sends `HoldRun(REPO, run_id, ())`, yields the token when it answers `RunHeld`, and sends `ReleaseRun(token, failed)` in a `finally` (lines 135-154). A hold that is not `RunHeld` raises: `LeaseHeldError` (text `the lease of run run-1 is held by pid <pid> on this-host`), `ClaimHeldError` or `RecordsRefusedError`. So `running` raises the records' error, not `AssertionError` — it already names the refusal.
- `w.app.ports.harness.run_folders` is `RunstoreRunFolders`; `run_folder(run_id)` sends `OpenRunFolder(run_id)` and answers the `FolderOpened` path (`<DATA>/unlit/runs/<run_id>`).

Both were tried while planning: all six `integrate` rows end as the spec's table says (no `record_run`/`record_story` is needed before a walk), and a nested `running` of the same run raises `LeaseHeldError`. The commit body of Task 3 says so.

## Review Focus

1. **A walk row that passes for the wrong reason** — a git answer keyed on `/abs/...` instead of the sandbox path, so `FakeGitPort` raises `LookupError` and the walk ends somewhere unexpected that the row happens to match. Expected: every `Result` variant fails visibly when its expected value is flipped. Pinned by the outcome flips of Task 2 Step 6 and Task 3 Step 5.
2. **A hold left open after a walk that raises**: the lease heartbeat thread outlives the test and the next test's sandbox reset races it. Expected: `running` releases on any exit. Pinned by `test_running_releases_the_run_when_the_block_raises` (Task 1).
3. **A hold that is refused but used anyway** (the helper swallows a refusal and yields a place with no held run, so every journal write fails with `NoRunOpenError` and the row escalates for that reason). Expected: a refused hold raises before the block runs. Pinned by the nested hold in `test_running_holds_the_run_and_releases_it` (Task 1).
4. **The real role bundles carry text the old fake bundles did not** (`methodology/` files of `coder`, `planner`, `spec_author`). Expected: the explained text equals `standing_text` over the real bundle, methodology included. Pinned by `test_the_built_in_flow_is_fourteen_lines` and the `coder` line of `test_the_owners_flow_line_for_line` (Task 2).
5. **The retried resolve reading one brief file for both launches** (the second brief overwriting the first), so the feedback check would see the feedback in both. Expected: the two launches have two brief files, the first without `MARKERS_LEFT`, the second with it. Pinned by `test_a_retried_resolve_is_briefed_with_the_gates_feedback`, which also asserts the two brief paths differ (Task 3).

---

## Facts the engineer needs (read before Task 1)

- `tests/modules/workflow/application/wired.py`:
  - `REPO: Path` (= `SANDBOX/repo`, made by every `wired()`), `WT: Path` (= `REPO/.claude/worktrees/m1/task-9`, made only when given in `folders` or as a parent of a `files` key), `BRANCH = "m1/task-9"`, `BASE = "main"`.
  - `wired(git=..., files=..., folders=..., commands=..., plays=..., cards=...) -> Wired`; `w.workflow` is the real `WorkflowController`, `w.app` the `App`, `w.fakes.git` the `FakeGitPort` (unscripted argv raises `LookupError`), `w.fakes.commands` the `FakeCommandRunner`, `w.fakes.clock` the `FakeClock`, `w.agent` the `ScriptedAgent`.
  - `folders` makes the folders on disk and tells `FakeCommandRunner.is_directory` they exist. The real `VerifyService` and `CheckService` refuse a worktree the runner does not list, so every test that runs a command in `WT` passes `folders=[WT]`.
  - `controller(**given)` is `wired(**given).workflow`.
- Call `wired()` once per test: build every helper from that one `w`.
- `FakeCommandRunner.calls` is `list[tuple[list[str], str, dict[str, str] | None]]` — `(argv, cwd, env)`, `cwd` a `str` (`tests/fakes/fake_command_runner.py`).
- `ScriptedAgent.launches` is `list[AgentLaunch]`, `AgentLaunch(phase, role, cwd, brief)` with `brief` the `Path` of the brief file (`tests/fakes/scripted_agent.py:42`). With no play a phase passes; `Garbles(text)` writes `text` as the result.
- `standing_text(role: RoleBundle, instructions: str | None, notes: str | None) -> str` (`unlit/modules/workflow/application/logic/brief.py:36`): the role's system text, `PROCESS_SAFETY_BLOCK`, one part per methodology file, then `notes`, joined by blank lines, ending in one newline.
- `w.app.ports.workflow.roles` is the real `PackagedRoleFiles`; `.load(role)` answers the `RoleBundle`.
- `bootstrap/app.py:619-633` builds `DeclaredWorkflowsService(worktree, PlanCheckService(files), DocsCommitService(git, files, DocsBackfillService(git, scratch, clock)), rollup, verify, merge_gate, checks, roles)`.
- `uv run xarch where <file>` says each test file here is "test, integration tier, mirrors application/controller.py in module 'workflow'" and `wired.py` is "support, integration tier". Run it before editing each file.

---

### Task 1: `wired.py` gains `declared_workflows` and `running`

**Files:**
- Modify: `tests/modules/workflow/application/wired.py` (imports at lines 1-24, `__all__` at line 35, two functions after `controller` at line 96)
- Test: `tests/modules/workflow/application/test_wired.py` (imports at lines 3-18, three tests appended at the end)

**Interfaces:**
- Consumes: `wired()`, `Wired`, `REPO` (this file).
- Produces:
  - `declared_workflows(w: Wired) -> DeclaredWorkflowsService` — `.task(max_fixes=None, edits=None)`, `.integrate()`, `.repair(max_fixes, edits=None)`, each with `.digest() -> str`, equal to what `w.workflow` describes and explains.
  - `running(w: Wired, run_id: str = "run-1") -> AbstractContextManager[RunPlace]` (a `@contextmanager` generator annotated `-> Iterator[RunPlace]`) — yields `RunPlace(run_id, <DATA>/unlit/runs/<run_id>)` with the run held; releases on exit.

- [ ] **Step 0: Record the ids before any change (recipe step 1)**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/test_check_worktree.py tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py tests/modules/workflow/application/test_walk_integrate.py > /tmp/rc33-before.txt; tail -1 /tmp/rc33-before.txt
```
Expected: `42 tests collected`.

Also run `uv run xarch where tests/modules/workflow/application/wired.py` and `uv run xarch where tests/modules/workflow/application/test_wired.py`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/test_wired.py`, replace the imports block (lines 3-18, from `import copy` through `from unlit.modules.workflow.domain.errors import BoardError, GitError`) with:

```python
import copy
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, NOW, SANDBOX
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.scripted_agent import Garbles, Passes, ScriptedAgent
from tests.modules.workflow.application.wired import (
    BASE,
    BRANCH,
    REPO,
    WT,
    Wired,
    controller,
    declared_workflows,
    relocated,
    running,
    wired,
)
from unlit.bootstrap.app import App
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.contract import DescribeWorkflows
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import BoardError, GitError
```

(Keep the docstring at lines 1-2 as it is. Let `uv run ruff check --fix` re-sort if it asks.)

Append at the end of the file:

```python


def test_declared_workflows_digests_what_the_controller_describes():
    w = wired()
    service = declared_workflows(w)

    described = w.workflow.describe_workflows(DescribeWorkflows(max_fixes=2))

    assert [(each.name, each.digest) for each in described.workflows] == [
        ("task", service.task(2).digest()),
        ("integrate", service.integrate().digest()),
        ("repair", service.repair(2).digest()),
    ]


def test_running_holds_the_run_and_releases_it():
    w = wired()

    with running(w) as run:
        assert (run.run_id, run.folder.is_dir(), run.folder.is_relative_to(DATA)) == ("run-1", True, True)
        with pytest.raises(Exception, match="the lease of run run-1 is held by"), running(w):
            pass
    with running(w) as again:
        assert again == run


def test_running_releases_the_run_when_the_block_raises():
    w = wired()

    with pytest.raises(KeyError, match="boom"), running(w):
        raise KeyError("boom")
    with running(w, "run-1") as again:
        assert again.run_id == "run-1"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/test_wired.py`
Expected: collection error, `ImportError: cannot import name 'declared_workflows' from 'tests.modules.workflow.application.wired'`.

- [ ] **Step 3: Write the two helpers**

In `tests/modules/workflow/application/wired.py`, replace the import block (lines 2-24) with:

```python
import json
import os
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import chdir, contextmanager
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from pathlib import Path
from typing import Any, ClassVar
from uuid import UUID

from typer.testing import CliRunner

from tests.fakes.edges import NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_git import Answer, FakeGitPort
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import Play, ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import RunPlace
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult
```

Replace the `__all__` line with:

```python
__all__ = [
    "BASE", "BRANCH", "REPO", "WT", "Wired", "controller", "declared_workflows", "relocated", "running", "wired",
]
```

After `controller` (the function ending `return wired(**given).workflow`), insert:

```python


def declared_workflows(w: Wired) -> DeclaredWorkflowsService:
    """The declared workflows as `bootstrap/` builds them, over `w`'s workflow ports and its git, command runner and
    clock fakes: each workflow it gives digests as the one `w.workflow` describes and explains for the same
    arguments."""
    ports, git, runner = w.app.ports.workflow, w.fakes.git, w.fakes.commands
    return DeclaredWorkflowsService(
        WorktreeService(git, ports.files, ports.lock, StaleBaseService(git, ports.lock)),
        PlanCheckService(ports.files),
        DocsCommitService(git, ports.files, DocsBackfillService(git, ports.scratch, w.fakes.clock)),
        RollupService(ports.board),
        VerifyService(runner, ports.logs),
        MergeGateService(git, ports.files),
        CheckService(runner, ports.logs, ports.files, git),
        ports.roles,
    )


@contextmanager
def running(w: Wired, run_id: str = "run-1") -> Iterator[RunPlace]:
    """The run `run_id` of `REPO` held through `w`'s run records over the real run store, for the block: yields
    `RunPlace(run_id, <the run's folder>)`, the folder made by the run store, and releases the hold when the block
    ends, by an exception too. A hold the records refuse raises their error (a lease another live hold has raises
    `LeaseHeldError` naming its holder) and the block does not run."""
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(run_id, ()):
        yield RunPlace(run_id, w.app.ports.harness.run_folders.run_folder(run_id))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/test_wired.py`
Expected: all pass, the three new tests included.

Run: `uv run ruff check tests/modules/workflow/application/wired.py tests/modules/workflow/application/test_wired.py && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. If ruff reports `I001`, run `uv run ruff check --fix` on the two files and re-run.

- [ ] **Step 5: Prove the hold tests can fail**

Temporarily replace `with records.hold(run_id, ()):` in `running` with `with nullcontext():` (and add `nullcontext` to the `contextlib` import).

Run: `uv run pytest -q tests/modules/workflow/application/test_wired.py -k running`
Expected: FAIL in `test_running_holds_the_run_and_releases_it` with `DID NOT RAISE` (no hold, so the nested `running` is not refused). Put `with records.hold(run_id, ()):` back, drop `nullcontext` from the import, and re-run: PASS.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/workflow/application/wired.py tests/modules/workflow/application/test_wired.py
git commit -m "tests(workflow): wired gives the declared workflows and a held run" \
  -m "declared_workflows(w) builds the service as bootstrap/app.py does; running(w) holds the run through app.ports.runs.records (xarch keeps the runstore contract out of the workflow integration tier) and opens its folder through app.ports.harness.run_folders." \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
(If the run engine requires a `Plan-Hash` trailer on card branches, add the one it names; the workflow's own commit carries it otherwise.)

---

### Task 2: check_worktree, describe_workflows and explain_task run the real controller

Path and wiring swap, real role bundles and real digests. The code already behaves (each file's new form was run while planning and passed), so the RED step is the outcome flip (Step 6), which proves each row reaches the real controller.

**Files:**
- Modify: `tests/modules/workflow/application/test_check_worktree.py` (whole file)
- Modify: `tests/modules/workflow/application/test_describe_workflows.py` (whole file)
- Modify: `tests/modules/workflow/application/test_explain_task.py` (whole file)

**Interfaces:**
- Consumes: `wired`, `controller`, `declared_workflows`, `REPO`, `WT`, `Wired` from Task 1's `wired.py`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Check the tier of each file**

Run: `for f in test_check_worktree test_describe_workflows test_explain_task; do uv run xarch where tests/modules/workflow/application/$f.py; done`
Expected: each "test, integration tier".

- [ ] **Step 2: Rewrite `test_check_worktree.py`**

Replace the whole file with:

```python
"""Integration: a checker run once in a worktree, with no attempt folder, answered as a result through the controller."""

import hashlib
from pathlib import Path

import pytest

from tests.modules.workflow.application.wired import REPO, WT, wired
from unlit.modules.workflow.contract import (
    CheckUnrunnable,
    CheckWorktree,
    StepRefused,
    WorktreeChecked,
)
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import GitError

ROOT = WT
CWD = str(WT)
MISSING = REPO / "missing"
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = CommandResult(
    1, '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n', ""
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


BLOB = "100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad"
STATUS = ("-C", CWD, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
HIDDEN = ("-C", CWD, "--no-replace-objects", "ls-files", "-v", "-z")
LISTING = (
    "-C", CWD, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
    "--exclude-per-directory=.gitignore", "--",
)
IGNORED = (
    "-C", CWD, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
    "--exclude-per-directory=.gitignore", "--",
)
TREE = ("-C", CWD, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--")
ONLY_PROFILE = {"unlit.toml": f"file {sha(PROFILE)} | {BLOB}"}
FINGERPRINT = {"pyproject.toml": f"file {sha(b'project')} | uncommitted", "unlit.toml": f"file {sha(PROFILE)} | {BLOB}"}
NOT_COMMITTED = "the worktree holds work no commit holds, so the check would not judge what the branch holds: "
GIT_FAILED = GitError("fatal: not a git repository", argv=list(STATUS), exit_code=128)
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": ONLY_PROFILE}
NO_DOCUMENT = (
    'lint printed no findings document (one JSON object with a "findings" list): the output is not JSON: Expecting value:'
    " line 1 column 1 (char 0) (argv=['lint'])"
)
TREE_FILES = {ROOT / "unlit.toml": PROFILE, ROOT / "pyproject.toml": b"project"}

ROWS = [
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)), WorktreeChecked(CLEAN_REPORT),
                 [(["lint"], CWD, None)], {}, id="a clean check is checked and clean"),
    pytest.param([(["lint"], ONE_FINDING)], CheckWorktree(ROOT, ("lint",), protected=("pyproject.toml",)),
                 WorktreeChecked({
                     "clean": False,
                     "count": 1,
                     "findings": [{"command": "lint", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401",
                                   "fix": None, "hint": None}],
                     "detail": "1 finding(s) from the check:\n- a.py:3: unused import [F401]",
                     "protected": FINGERPRINT,
                 }),
                 [(["lint"], CWD, None)], {}, id="findings are checked, not unrunnable, and name no findings file"),
    pytest.param([(["lint-a"], NONE_FOUND), (["lint-b"], NONE_FOUND)], CheckWorktree(ROOT, ("lint-a", "lint-b")),
                 WorktreeChecked(CLEAN_REPORT), [(["lint-a"], CWD, None), (["lint-b"], CWD, None)], {},
                 id="two commands run in order"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope")), (["lint"], NONE_FOUND)],
                 CheckWorktree(ROOT, ("nope", "lint")),
                 CheckUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], CWD, None)], {}, id="a checker that cannot start is unrunnable naming it"),
    pytest.param([(["lint"], CommandResult(2, '{"findings": []}\n', ""))], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable("lint exited 2 but reported no finding (argv=['lint'])"),
                 [(["lint"], CWD, None)], {}, id="a checker that fails with no finding is unrunnable"),
    pytest.param([(["lint"], CommandResult(0, "not json\n", ""))], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable(NO_DOCUMENT), [(["lint"], CWD, None)],
                 {}, id="a checker that prints no findings document is unrunnable, not clean"),
    pytest.param([], CheckWorktree(MISSING, ("lint",)),
                 StepRefused(f"check.run needs an existing absolute worktree directory, got {MISSING!r}"),
                 [], {}, id="a worktree that does not exist is refused"),
    pytest.param([], CheckWorktree(Path("wt"), ("lint",)),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], {}, id="a relative worktree is refused"),
    pytest.param([], CheckWorktree(ROOT, ()),
                 StepRefused("check.run needs at least one checker command, got ()"),
                 [], {}, id="a checker with no command is refused"),
    pytest.param([], CheckWorktree(ROOT, ("  ",)),
                 StepRefused("check.run needs at least one checker command, got ('  ',)"),
                 [], {}, id="a checker of blank commands is refused"),
    pytest.param([], CheckWorktree(ROOT, ("lint",), protected=("../x",)),
                 StepRefused("a protected path must be a relative path inside the repository, got '../x'"),
                 [], {}, id="a protected path outside the repository is refused"),
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable(NOT_COMMITTED + "?? checked-ok; M a.py (staged)"), [],
                 {STATUS: "?? checked-ok\nM  a.py\n"}, id="uncommitted work is unrunnable before any checker runs"),
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable(
                     "git status cannot see unlit.toml (skip-worktree), so the branch may not hold what the tree does"
                 ), [], {HIDDEN: "H a.py\0S unlit.toml\0"},
                 id="a file the index hides from git status is unrunnable before any checker runs"),
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)), CheckUnrunnable(str(GIT_FAILED)), [],
                 {STATUS: GIT_FAILED}, id="a git failure is unrunnable"),
]


def a_git(changes: dict) -> dict:
    """A clean worktree whose `HEAD` holds `unlit.toml` and which lists `pyproject.toml` as not ignored, `changes`
    answered over it by argv."""
    return {
        STATUS: "",
        HIDDEN: "H unlit.toml\0",
        (*LISTING, "unlit.toml", ".gitignore"): "unlit.toml\0",
        (*LISTING, "unlit.toml", "pyproject.toml", ".gitignore"): "unlit.toml\0pyproject.toml\0",
        (*IGNORED, "unlit.toml", ".gitignore"): "",
        (*IGNORED, "unlit.toml", "pyproject.toml", ".gitignore"): "",
        (*TREE, "unlit.toml", ".gitignore"): f"100644 blob {BLOB.split()[1]}\tunlit.toml\0",
        (*TREE, "unlit.toml", "pyproject.toml", ".gitignore"): f"100644 blob {BLOB.split()[1]}\tunlit.toml\0",
        **changes,
    }


@pytest.mark.parametrize("given, when, then, ran, git", ROWS)
def test_check_worktree(given, when, then, ran, git):
    w = wired(git=a_git(git), files=TREE_FILES, folders=[ROOT], commands=given)

    result = w.workflow.check_worktree(when)

    assert (result, w.fakes.commands.calls) == (then, ran)


def test_an_unexpected_error_propagates():
    w = wired(git=a_git({}), files=TREE_FILES, folders=[ROOT], commands=[(["lint"], RuntimeError("boom"))])

    with pytest.raises(RuntimeError, match="boom"):
        w.workflow.check_worktree(CheckWorktree(ROOT, ("lint",)))
```

Run: `uv run pytest -q tests/modules/workflow/application/test_check_worktree.py`
Expected: `15 passed`.

- [ ] **Step 3: Rewrite `test_describe_workflows.py`**

Replace the whole file with:

```python
"""Integration: the declared workflows, each with its name, current digest and agent phases, through the controller."""

import pytest

from tests.modules.workflow.application.wired import controller, declared_workflows, wired
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    DescribeWorkflows,
    TaskEditsRefused,
    WorkflowDescription,
    WorkflowsDescribed,
)

TASK_AGENTS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


def test_the_task_then_the_integrate_workflow_with_their_digests_and_agent_phases() -> None:
    w = wired()
    service = declared_workflows(w)
    task, integrate = service.task(), service.integrate()
    described = w.workflow.describe_workflows(DescribeWorkflows())
    assert described == WorkflowsDescribed((
        WorkflowDescription("task", task.digest(), TASK_AGENTS),
        WorkflowDescription("integrate", integrate.digest(), agent_phase_names(integrate)),
    ))


def test_the_integrate_workflow_dispatches_the_resolver() -> None:
    described = controller().describe_workflows(DescribeWorkflows())
    assert described.workflows[1].agent_phases == ("resolve",)


def test_with_a_cap_the_checked_task_integrate_then_repair() -> None:
    w = wired()
    service = declared_workflows(w)
    described = w.workflow.describe_workflows(DescribeWorkflows(max_fixes=2))
    assert described == WorkflowsDescribed((
        WorkflowDescription("task", service.task(2).digest(), TASK_AGENTS + ("fix",)),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
        WorkflowDescription("repair", service.repair(2).digest(), ("fix",)),
    ))


def test_without_a_cap_the_command_is_today_s() -> None:
    assert DescribeWorkflows() == DescribeWorkflows(max_fixes=None)


QUICK = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}


def test_no_flow_is_today_s_answer() -> None:
    w = wired()
    service = declared_workflows(w)
    workflow = w.workflow

    assert DescribeWorkflows() == DescribeWorkflows(max_fixes=None, task_edits=None)
    assert workflow.describe_workflows(DescribeWorkflows(task_edits=None)) == WorkflowsDescribed((
        WorkflowDescription("task", service.task().digest(), TASK_AGENTS),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
    ))
    assert workflow.describe_workflows(DescribeWorkflows(2, None)) == workflow.describe_workflows(
        DescribeWorkflows(max_fixes=2))


def test_a_flow_is_described_with_its_task() -> None:
    w = wired()
    service = declared_workflows(w)
    workflow = w.workflow

    plain = workflow.describe_workflows(DescribeWorkflows(task_edits=QUICK))
    checked = workflow.describe_workflows(DescribeWorkflows(max_fixes=2, task_edits=QUICK))

    assert plain == WorkflowsDescribed((
        WorkflowDescription("task", service.task(None, QUICK).digest(), ("explore", "implement", "review")),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
    ))
    assert checked == WorkflowsDescribed((
        WorkflowDescription("task", service.task(2, QUICK).digest(), ("explore", "implement", "review", "fix")),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
        WorkflowDescription("repair", service.repair(2, QUICK).digest(), ("fix",)),
    ))


def test_a_flow_with_an_own_agent_step_describes_it() -> None:
    edits = {"step": {"audit": {"prompt": {"path": ".unlit/prompts/audit.md", "text": "Audit."}, "after": "review"}}}

    described = controller().describe_workflows(DescribeWorkflows(task_edits=edits))

    assert described.workflows[0].agent_phases == TASK_AGENTS + ("audit",)


REFUSED = [
    pytest.param({"steps": ["worktree"]}, DescribeWorkflows(task_edits={"steps": ["worktree"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'worktree' is placed by the engine and is not written"),)),
                 id="a flow writing an engine step is refused"),
    pytest.param({"steps": ["validate_plan"]}, DescribeWorkflows(2, {"steps": ["validate_plan"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),)),
                 id="a checked description of a flow missing a needed step is refused"),
]


@pytest.mark.parametrize("given, when, then", REFUSED)
def test_a_flow_that_does_not_resolve_is_refused(given, when, then) -> None:
    assert controller().describe_workflows(when) == then
```

Run: `uv run pytest -q tests/modules/workflow/application/test_describe_workflows.py`
Expected: `9 passed`.

- [ ] **Step 4: Rewrite `test_explain_task.py`**

Replace the whole file with:

```python
"""Integration: the run's `task` explained line by line, through the controller over the edge fakes and the real role
bundles."""

import pytest

from tests.modules.workflow.application.wired import Wired, controller, declared_workflows, wired
from unlit.modules.workflow.application.logic.brief import PROCESS_SAFETY_BLOCK, standing_text
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    ExplainTask,
    FlowLine,
    LeftOut,
    TaskEditsRefused,
    TaskExplained,
)

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
TASK_NAMES = ("worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
              "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done")
SECURITY_TEXT = "Look for secrets in the diff."
OWNERS = {
    "steps": ["explore", "implement", "security_review"],
    "step": {"security_review": {"prompt": {"path": ".unlit/prompts/security.md", "text": SECURITY_TEXT},
                                 "blocks": True, "on_fail": "implement"}},
}
OWN_INPUTS = ("card", "parent_story", "branch", "base_branch", "feedback")


def joined(*parts: str) -> str:
    """`parts` as a brief joins them: each stripped of newlines at both ends, one blank line between, one newline at
    the end."""
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def standing_of(w: Wired, role: str, notes: str | None = None) -> str:
    """What every brief of `role` holds before its prompt under `w`'s real role bundles, `notes` after it."""
    return standing_text(w.app.ports.workflow.roles.load(role), None, notes)


def engine(name: str, does: str, blocks: bool = True) -> FlowLine:
    return FlowLine(name, "engine", does, None, None, None, (), blocks, None, (), None)


def explained(w: Wired, **fields: object) -> TaskExplained:
    return w.workflow.explain_task(ExplainTask(**fields))


def test_the_owners_flow_line_for_line():
    w = wired()

    answer = explained(w, task_edits=OWNERS)

    assert answer == TaskExplained(
        flow=(
            engine("worktree", "ensure_worktree"),
            FlowLine("explore", "agent", "explorer", "built-in", None, None,
                     ("card", "parent_story", "repo_docs", "verification"), True, None, (),
                     standing_of(w, "explorer")),
            engine("mark_in_progress", "set_card_status", blocks=False),
            FlowLine("implement", "agent", "coder", "built-in", None, None, OWN_INPUTS, True, None,
                     ("no_plan", "no_spec", "no_plan_hash"),
                     standing_of(w, "coder", engine_notes(("no_plan", "no_spec", "no_plan_hash")))),
            FlowLine("security_review", "agent", "security_review", ".unlit/prompts/security.md", None, None,
                     OWN_INPUTS, True, "implement", ("one_shot",),
                     joined(SECURITY_TEXT, PROCESS_SAFETY_BLOCK, engine_notes(("one_shot",)))),
            engine("verify", "run_suite"),
            engine("mark_done", "set_card_status", blocks=False),
        ),
        left_out=(),
        warnings=(),
        digest=declared_workflows(w).task(None, OWNERS).digest(),
    )
    assert "## Engine notes" in answer.flow[4].text


def test_the_built_in_flow_is_fourteen_lines():
    w = wired()
    roles = w.app.ports.workflow.roles

    answer = explained(w)

    agents = [line for line in answer.flow if line.kind == "agent"]
    assert tuple(line.name for line in answer.flow) == TASK_NAMES
    assert (answer.left_out, answer.warnings, answer.digest) == ((), (), TASK_DIGEST)
    assert [(line.prompt, line.notes) for line in agents] == [("built-in", ())] * 7
    assert all(line.text == standing_of(w, line.does) for line in agents)
    assert all(line.text.startswith(roles.load(line.does).system) for line in agents)
    assert [line.does for line in answer.flow if line.kind == "engine"] == [
        "ensure_worktree", "set_card_status", "find_validated_plan", "mark_validated", "commit_documents", "run_suite",
        "set_card_status"]


def test_a_checked_explain_is_seventeen_lines():
    w = wired()

    answer = explained(w, max_fixes=2)

    names = tuple(line.name for line in answer.flow)
    lines = {line.name: line for line in answer.flow}
    assert names == TASK_NAMES[:12] + ("check", "fix", "recheck") + TASK_NAMES[12:]
    assert (lines["check"].kind, lines["check"].does) == ("engine", "run_check")
    assert (lines["fix"].kind, lines["fix"].does, lines["fix"].prompt) == ("agent", "fixer", "built-in")
    assert (lines["recheck"].does, lines["recheck"].on_fail) == ("run_check", "fix")
    assert answer.digest == declared_workflows(w).task(2).digest()


def test_what_the_flow_leaves_out_and_warns():
    answer = explained(wired(), task_edits={"remove": ["spec", "plan"], "verify": False})

    assert tuple(line.name for line in answer.flow) == (
        "worktree", "explore", "mark_in_progress", "implement", "review", "mark_done")
    assert answer.left_out == (LeftOut("validate_spec", "spec"), LeftOut("validate_plan", "plan"))
    assert answer.warnings == ("no verification: this flow has no verify step, so no suite runs on a subtask",)


def test_an_own_command_step_is_its_commands():
    edits = {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement", "blocks": False}}}

    lines = {line.name: line for line in explained(wired(), task_edits=edits).flow}

    assert lines["lint"] == FlowLine("lint", "command", "ruff check && ty check", None, None, None, (), False, None, (),
                                     None)


def test_a_built_in_step_with_a_model_and_a_limit_shows_them():
    w = wired()
    edits = {"step": {"implement": {"model": "opus", "timeout_minutes": 45}}}

    line = {line.name: line for line in explained(w, task_edits=edits).flow}["implement"]

    assert (line.does, line.model, line.minutes, line.prompt) == ("coder", "opus", 45.0, "built-in")
    assert line.text == standing_of(w, "coder")


REFUSED = [
    pytest.param({"steps": ["validate_plan"]}, ExplainTask(task_edits={"steps": ["validate_plan"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),)),
                 id="a flow missing a needed step is refused"),
    pytest.param({"steps": ["worktree"]}, ExplainTask(2, {"steps": ["worktree"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'worktree' is placed by the engine and is not written"),)),
                 id="a checked flow writing an engine step is refused"),
]


@pytest.mark.parametrize("given, when, then", REFUSED)
def test_a_flow_that_does_not_resolve_is_refused(given, when, then):
    assert controller().explain_task(when) == then
```

`test_a_role_that_does_not_load_with_no_flow_propagates` is gone (spec section 6): the real `PackagedRoleFiles` reads the packaged bundles outside the sandbox and the integration tier may not import `adapters/` to point it elsewhere; the case is proved by `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises]`.

Run: `uv run pytest -q tests/modules/workflow/application/test_explain_task.py`
Expected: `8 passed`.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check tests/modules/workflow/application && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. If ruff reports `I001` only, run `uv run ruff check --fix` on the three files.

- [ ] **Step 6: Flip one outcome per `Result` variant (recipe step 4)**

For each line below: make the edit, run the whole file (`uv run pytest -q tests/modules/workflow/application/<file>.py`), see exactly `1 failed`, the edited test or row, with the real outcome in the message; undo the edit, run the file again and see it all pass. A test that passes with its outcome flipped means the row does not reach its path: fix its `given`, never the expectation.

| File | Edit |
|---|---|
| check_worktree | row "a clean check is checked and clean": `CLEAN_REPORT` → `{**CLEAN_REPORT, "clean": False}` |
| check_worktree | row "findings are checked, ...": `"count": 1` → `"count": 2` |
| check_worktree | row "a checker that cannot start ...": `could not run nope` → `could not run lint` |
| check_worktree | row "a git failure is unrunnable": `CheckUnrunnable(str(GIT_FAILED))` → `CheckUnrunnable("x")` |
| check_worktree | row "a file the index hides ...": `cannot see unlit.toml` → `cannot see a.py` |
| check_worktree | row "a worktree that does not exist is refused": `{MISSING!r}` → `{ROOT!r}` |
| check_worktree | row "a checker with no command is refused": `got ()` → `got ('lint',)` |
| check_worktree | `test_an_unexpected_error_propagates`: `match="boom"` → `match="bang"` |
| describe_workflows | `test_with_a_cap_...`: `service.repair(2).digest()` → `service.repair(3).digest()` |
| describe_workflows | first `REFUSED` row: `'worktree' is placed` → `'explore' is placed` |
| explain_task | `test_a_built_in_step_with_a_model_...`: `standing_of(w, "coder")` → `standing_of(w, "reviewer")` |
| explain_task | `test_the_owners_flow_line_for_line`: `engine_notes(("one_shot",))` in the `security_review` line → `engine_notes(("no_plan",))` |
| explain_task | first `REFUSED` row: `needs the step 'plan'` → `needs the step 'spec'` |

After the last undo, confirm no flip is left behind: `uv run pytest -q tests/modules/workflow/application/test_check_worktree.py tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py` → `32 passed`.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/test_check_worktree.py tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py
git commit -m "tests(workflow): check_worktree, describe_workflows, explain_task run the real code" \
  -m "check_worktree runs over real files in the sandbox; the digests come from declared_workflows(w) and the explained texts from the real role bundles through standing_text." \
  -m "Dropped: test_a_role_that_does_not_load_with_no_flow_propagates: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises]" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
(If the run engine requires a `Plan-Hash` trailer on card branches, add the one it names.)

---

### Task 3: walk_integrate walks a held run over the real controller

**Files:**
- Modify: `tests/modules/workflow/application/test_walk_integrate.py` (whole file)

**Interfaces:**
- Consumes: `wired`, `running`, `Wired`, `REPO`, `WT`, `BRANCH`, `BASE` from Task 1's `wired.py`; `MARKED`, `absent`, `add`, `counted`, `finished`, `in_progress`, `listing`, `origin_probe`, `refs_argv` from `services/integrate_answers.py`; `porcelain`, `refs` from `services/worktree_answers.py`; `Garbles` from `tests/fakes/scripted_agent.py`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Check the tier**

Run: `uv run xarch where tests/modules/workflow/application/test_walk_integrate.py`
Expected: "test, integration tier".

- [ ] **Step 2: Rewrite `test_walk_integrate.py`**

Replace the whole file with:

```python
"""Use case: walk the integration of a story through the whole `integrate` workflow, on the real controller over the
edge fakes: a scripted agent, the merge gate's git answers and the suite's command answers, in a held run."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.fakes.scripted_agent import Garbles
from tests.modules.workflow.application.services.integrate_answers import (
    MARKED,
    absent,
    add,
    counted,
    finished,
    in_progress,
    listing,
    origin_probe,
    refs_argv,
)
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, running, wired
from unlit.modules.workflow.contract import (
    AgentSettings,
    Card,
    RunPlace,
    SubtaskWalked,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.command_result import CommandResult

STORY = "b4c2c86a"
CARD = Card(id="6215a331-2bbe-4093-b12c-242769c5049a", title="The engine's loop", status="in_progress")
CARD_ID = CARD.id
INTEGRATE_CONTEXT: Mapping[str, object] = {"merge_tip": "m5/story-a", "conflict_files": ["a.js"]}
COMMANDS = ("uv run pytest -q",)
GREEN = CommandResult(0, "1 passed\n", "")
RED = CommandResult(1, "", "1 failed\n")
LOCAL_BASE = ("-C", str(REPO), "rev-parse", "--verify", "--quiet", "refs/heads/main")
NOT_FINISHED = ("phase 'resolve' gate 'merge_completed_gate' failed: detail=The merge is not complete: a merge is still "
                "in progress (MERGE_HEAD exists); commit it. Conflict markers remain in: a.js. The working tree is not "
                "clean: UU a.js.")
MARKERS_LEFT = ("phase 'resolve' gate 'merge_completed_gate' failed: detail=The merge is not complete. Conflict markers "
                "remain in: a.js.")
RED_SUITE = ("phase 'verify' gate 'verification_passed_gate' failed: blocked=verification, detail=verification failed: "
             "uv run pytest -q — exit 1 — 1 failed")
NO_MERGE_TIP = ("phase 'resolve', parameter 'merge_tip': is declared as an input, but nothing in the context supplies it "
                "(it reads the context key 'merge_tip'; the context has: base, base_branch, branch, card, card_details, "
                "commands, conflict_files, feedback, parent_story_details, repo_dir, repo_documents, worktree)")


@dataclass(frozen=True)
class Subtask:
    """The facts of the walked card's subtask: its id, its branch and base, and its worktree in the sandbox."""

    card_id: str = CARD_ID
    branch: str = BRANCH
    base_branch: str = BASE
    worktree_path: Path | None = WT


SUBTASK = Subtask()


def integrate_git(merge: Mapping[tuple[str, ...], object] | None = None) -> dict[tuple[str, ...], object]:
    """What git answers an `integrate` walk over `REPO`: the branches `BASE` and `BRANCH`, only `REPO` registered, on
    `BASE`, no `origin/main` and no local base ref, `WT` added on `BRANCH` with one commit on it, then the merge gate's
    answers `merge` (a committed, clean merge when `None`)."""
    repo, worktree = str(REPO), str(WT)
    return {
        refs_argv(repo): refs(BASE, BRANCH),
        listing(repo): porcelain((repo, BASE)),
        origin_probe(repo): absent(origin_probe(repo)),
        LOCAL_BASE: absent(LOCAL_BASE),
        add(repo, worktree, BRANCH): "",
        counted(worktree): "1\n",
        **(finished(worktree) if merge is None else merge),
    }


def integrating(**given: object) -> Wired:
    """`wired` with `WT` made, `integrate_git()` and every `uv` command answering `GREEN`, each replaced by `given`."""
    return wired(**({"git": integrate_git(), "folders": [WT], "commands": [(["uv"], GREEN)]} | given))


def walked(w: Wired, extra_context: Mapping[str, object] = INTEGRATE_CONTEXT) -> tuple[WalkSubtaskResult, RunPlace]:
    """`SUBTASK` of `CARD` walked once through `integrate` by `w`'s controller in the run `run-1`, held for the walk:
    the walk's result and the run's place."""
    with running(w) as run:
        result = w.workflow.walk_subtask(WalkSubtask(
            workflow="integrate", story_id=STORY, subtask=SUBTASK, repo_dir=REPO, run=run,
            agents=AgentSettings("direct"), commands=COMMANDS, card=CARD, extra_context=extra_context,
        ))
    return result, run


def outcome(result: WalkSubtaskResult) -> object:
    """A `SubtaskWalked` as its summary's `(status, failed_phase, detail)`; any other result as it is."""
    if isinstance(result, SubtaskWalked):
        return (result.summary.status, result.summary.failed_phase, result.summary.detail)
    return result


def resolves(w: Wired) -> int:
    """How many times the agent played a `resolve` launch."""
    return sum(launch.phase == "resolve" for launch in w.agent.launches)


def not_json(run: RunPlace) -> tuple[str, str, str]:
    """The escalation of a resolve whose second result is not JSON, naming its result file in `run`."""
    return ("escalated", "resolve",
            f"{run.folder / CARD_ID / 'resolve.2' / 'result.json'} is not valid JSON: Expecting value: line 1 column 1 "
            "(char 0)")


@pytest.mark.parametrize("given, when, then, launches", [
    pytest.param({}, {}, ("done", None, None), 1,
                 id="a resolver that finishes the merge ends done and verify runs in the worktree"),
    pytest.param({"git": integrate_git(finished(str(WT))), "files": {WT / "a.js": MARKED}}, {},
                 ("escalated", "resolve", MARKERS_LEFT), 2,
                 id="leftover markers are retried once with the gate's feedback then escalate"),
    pytest.param({"git": integrate_git(in_progress(str(WT))), "files": {WT / "a.js": MARKED}}, {},
                 ("escalated", "resolve", NOT_FINISHED), 2,
                 id="a resolved claim without a finished merge is refused by the gate"),
    pytest.param({"plays": {"resolve": [Garbles("not json")]}}, {}, not_json, 2,
                 id="a result that fails the schema twice escalates at resolve"),
    pytest.param({"commands": [(["uv"], RED)]}, {}, ("escalated", "verify", RED_SUITE), 1,
                 id="a clean resolve followed by a red suite escalates at verify"),
    pytest.param({}, {"extra_context": {"conflict_files": ["a.js"]}}, WalkRefused("resolve", NO_MERGE_TIP), 0,
                 id="an extra context without merge_tip is refused before any dispatch"),
])
def test_walk_integrate(given, when, then, launches):
    w = integrating(**given)

    result, run = walked(w, **when)

    assert (outcome(result), resolves(w)) == (then(run) if callable(then) else then, launches)


def test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card():
    w = integrating()

    result, _ = walked(w)

    overlay = {"UNLIT_RUN_ID": "run-1", "UNLIT_CARD_ID": CARD_ID}
    assert (outcome(result), w.fakes.commands.calls) == (
        ("done", None, None), [(["uv", "run", "pytest", "-q"], str(WT), overlay)])


def test_a_clean_integration_runs_its_suite_in_the_worktree():
    w = integrating()

    result, _ = walked(w)

    assert (outcome(result), {cwd for _, cwd, _ in w.fakes.commands.calls}) == (("done", None, None), {str(WT)})


def test_a_retried_resolve_is_briefed_with_the_gates_feedback():
    w = integrating(git=integrate_git(finished(str(WT))), files={WT / "a.js": MARKED})

    result, _ = walked(w)

    briefs = [launch.brief for launch in w.agent.launches]
    assert (outcome(result), len(briefs), briefs[0] != briefs[1]) == (("escalated", "resolve", MARKERS_LEFT), 2, True)
    texts = [brief.read_text(encoding="utf-8") for brief in briefs]
    assert (MARKERS_LEFT in texts[0], MARKERS_LEFT in texts[1]) == (False, True)
```

Notes on what the walk does with this state (checked while planning):
- `WT` holds no `.git`, so a passing resolve does no git work and `MARKED` stays in `a.js`; the merge gate then reads the real file and finds the markers.
- No `record_run`/`record_story` is needed before the walk: the held run is enough for every journal write.
- `in_progress(str(WT))` replaces the `finished` answers whole; it holds every argv the gate asks during a merge in progress (`merge_head`, `status`, `diff_head`, `diff_unmerged`).

- [ ] **Step 3: Run the file**

Run: `uv run pytest -q tests/modules/workflow/application/test_walk_integrate.py`
Expected: `9 passed`.

If `test_a_retried_resolve_is_briefed_with_the_gates_feedback` fails on `briefs[0] != briefs[1]`, the two launches share a brief file: that is Review Focus 5, a real finding — stop and report it with the two paths (do not weaken the assertion). If a row ends elsewhere than its `then`, read the real outcome in the failure: a `LookupError` from `FakeGitPort` names an argv missing from `integrate_git` (add it there, over `str(REPO)` / `str(WT)`); any other difference goes by spec section 7.

- [ ] **Step 4: Lint and architecture**

Run: `uv run ruff check tests/modules/workflow/application/test_walk_integrate.py && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Flip one outcome per `Result` variant (recipe step 4)**

For each line: edit, run `uv run pytest -q tests/modules/workflow/application/test_walk_integrate.py`, see exactly `1 failed`, the edited test or row, showing the real value; undo, and see `9 passed`.

| Edit |
|---|
| first row: `("done", None, None)` → `("escalated", None, None)` |
| first row: launches `1` → `2` |
| "leftover markers" row: `MARKERS_LEFT` → `NOT_FINISHED` |
| "without a finished merge" row: `NOT_FINISHED` → `MARKERS_LEFT` |
| `not_json`: `'resolve.2'` → `'resolve.1'` |
| "red suite" row: `"verify"` → `"resolve"` |
| "without merge_tip" row: `WalkRefused("resolve", NO_MERGE_TIP)` → `WalkRefused("verify", NO_MERGE_TIP)` |
| `test_a_retried_resolve_...`: `(False, True)` → `(True, True)` |
| `test_the_integrate_verify_...`: `"UNLIT_RUN_ID": "run-1"` → `"run-2"` |

After the last undo: `uv run pytest -q tests/modules/workflow/application/test_walk_integrate.py` → `9 passed`.

- [ ] **Step 6: Fakes and helpers keep their users (recipe step 7)**

Run:
```bash
for name in FakeFiles FakeCommandRunner FakeRoleFiles FakeAgentLauncher FakeBoardPort FakeRecordedRuns FakeRepositoryLock FakeSuiteLogs FakeDispatchFiles FakeRepoDocReader; do printf '%s ' $name; grep -rlw $name tests --include=*.py | grep -v '^tests/fakes/' | wc -l; done
for mod in application.helpers walk_rig application.services.declared_workflows application.services.integrate_answers application.services.worktree_answers; do printf '%s ' $mod; grep -rl "tests.modules.workflow.$mod import" tests | wc -l; done
git diff --stat HEAD~2 -- tests/architecture/test_fakes_are_edges.py
```
Expected: every count is at least 1 (each keeps users in later batches); the last command prints nothing. Delete nothing.

- [ ] **Step 7: Durations, ids, architecture (recipe step 8)**

Run:
```bash
uv run pytest -q --durations=10 tests/modules/workflow/application/test_check_worktree.py tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py tests/modules/workflow/application/test_walk_integrate.py tests/modules/workflow/application/test_wired.py
```
Expected: all pass; no test over 1 s (each walk took about 0.55 s while planning). Name any test over 1 s in the report.

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/test_check_worktree.py tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py tests/modules/workflow/application/test_walk_integrate.py > /tmp/rc33-after.txt; diff /tmp/rc33-before.txt /tmp/rc33-after.txt
```
Expected: the diff shows only `< tests/modules/workflow/application/test_explain_task.py::test_a_role_that_does_not_load_with_no_flow_propagates` and the count line `42` → `41`.

Run: `uv run pytest -q tests/architecture` → all pass.

- [ ] **Step 8: The three gates (recipe step 9)**

Run, each to the end:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/test_walk_integrate.py
git commit -m "tests(workflow): walk_integrate, describe_workflows, check_worktree, explain_task run the real code" \
  -m "walk_integrate walks the real controller in a run held by wired.running, over a git script on the sandbox paths and ScriptedAgent plays; the four files no longer import helpers.py, walk_rig.py, services/declared_workflows.py, FakeFiles or FakeCommandRunner." \
  -m "wired.py gives declared_workflows(w) and running(w). The code won over the card: running holds the run through app.ports.runs.records and opens its folder through app.ports.harness.run_folders, because xarch keeps unlit.modules.runstore.contract out of the workflow integration tier; a refused hold raises the records' error (LeaseHeldError) instead of AssertionError." \
  -m "Dropped: test_a_role_that_does_not_load_with_no_flow_propagates: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises]" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
(If the run engine requires a `Plan-Hash` trailer on card branches, add the one it names.)

---

## Self-review against the spec

**Spec coverage**

| Spec | Task |
|---|---|
| §1 four files on `wired`, no `helpers.py`/`walk_rig.py`/`services/declared_workflows.py`/`FakeFiles`/`FakeCommandRunner` import | Tasks 2, 3 (full file contents carry none of them) |
| §3 `wired.py` + `test_wired.py` | Task 1 |
| §4.1 `declared_workflows(w)` | Task 1 Step 3; contract test Step 1 |
| §4.1 `running(w, run_id)` holds, opens the folder, yields `RunPlace`, releases on any exit | Task 1 Step 3 (through the records port; see "Where the code won") |
| §4.2 check_worktree: `WT`/`ROOT`, real files, git dict, `commands=given`, `w.fakes.commands.calls`, `REPO/"missing"` with `repr`, boom test | Task 2 Step 2 |
| §4.3 describe_workflows: `controller()`, digests from `declared_workflows(w)`, `REFUSED` kept | Task 2 Step 3 |
| §4.4 explain_task: real bundles through `standing_text`, own step hand-joined, `TASK_DIGEST` kept, other digests from `declared_workflows`, one id dropped | Task 2 Step 4 |
| §4.5 walk_integrate: `folders=[WT]`, `GREEN`/`RED`, `running`, `WalkSubtask` fields, local `SUBTASK` dataclass, local constants, git script over sandbox paths, rows table, `NOT_JSON` built per run, launch count, the three standalone tests | Task 3 Step 2 |
| §5 error paths | check_worktree rows (git, commands, folders), describe/explain `REFUSED`, walk rows (`Garbles`, gate, `RED`, `merge_tip`) |
| §6 dropped id, no map row | Task 2 Step 4 text and Step 7 commit; Task 3 Step 9 |
| §7 a bug the real code shows | Task 3 Step 3 instruction; none found while planning |
| §8 two `test_wired.py` tests | Task 1 Step 1 (plus a third, the release-on-raise test of Review Focus 2) |
| §8 recipe steps 1, 4, 7, 8, 9 | Task 1 Step 0; Task 2 Step 6 and Task 3 Step 5; Task 3 Steps 6, 7, 8, 9 |
| §9 out of scope | Global Constraints |

**Placeholder scan:** every code step carries the full code; no "TBD", "similar to", or undescribed edits.

**Type consistency:** `declared_workflows(w: Wired) -> DeclaredWorkflowsService` and `running(w: Wired, run_id: str = "run-1") -> Iterator[RunPlace]` are defined in Task 1 and used with those names and arguments in Tasks 2 and 3. `FakeCommandRunner.calls` is compared as `(argv, str cwd, env)` in Tasks 2 and 3. `AgentLaunch.phase` / `.brief` are used as `tests/fakes/scripted_agent.py:42` defines them.

**Review Focus:** each of the five lines has its test in the owning task: 1 → Task 2 Step 6, Task 3 Step 5; 2 → Task 1 `test_running_releases_the_run_when_the_block_raises`; 3 → Task 1 nested hold in `test_running_holds_the_run_and_releases_it`; 4 → Task 2 `test_the_built_in_flow_is_fourteen_lines` and `test_the_owners_flow_line_for_line`; 5 → Task 3 `test_a_retried_resolve_is_briefed_with_the_gates_feedback` (`briefs[0] != briefs[1]`).

**Spec departures (the code won):** `running` uses `app.ports.runs.records` and `app.ports.harness.run_folders` instead of importing the runstore contract, and a refused hold raises the records' error instead of `AssertionError`; `test_wired.py` gets three tests instead of two.
<!-- task-pipeline: validated -->
