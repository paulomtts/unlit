# RC.11 tests(runs): one card runs to done through the real code: design

Card `a97719cc` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 11 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 475-504). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), called **RCT** below. Neither file
is in this checkout's tree. Read them with `git show f649c345:<path>`. RC.09 and RC.10 (`ScriptedAgent`, its plays,
and its `implement`/`resolve` work with real `git`) are on this branch. Their designs are
`docs/superpowers/specs/rc-09-tests-a-scripted-6240ade3.md` and `rc-10-tests-the-fc90cfd0.md`.

## 1. Goal

One task card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness` and
`board` code, wired by `build_app`, over the edge fakes, with real `git` in a sandbox repository. The run ends `done`,
and a real read of the board shows the card `done`. This proves that the rig carries a whole run. Its time is the
number that Story G (Task 52 onward) plans with (plan lines 475-477 and 693-724).

When the explore step drove this run, it stopped at five places where an edge fake does not do what the real code
needs. This card closes each gap as a behaviour of an **edge fake** (`FakeProcesses`, `FakeCommandRunner`) or of the
agent stand-in (`ScriptedAgent`). Each gap gets its own test. It also closes one typing gap in `unlit/` that the test
shows (section 4.6).

## 2. Inherited constraints

- RCT 5.3 (lines 364-401): `SANDBOX`, `DATA`, `REPO`, `NOW`, `fake_edges(real_git=...)`, `wired_app`,
  `fresh_sandbox()`. Each module's `tests/modules/<module>/application/conftest.py` calls `fresh_sandbox()` in an
  autouse fixture.
- RCT 5.4 (lines 403-430): `Passes()` "writes a schema-shaped result that passes". Thus the fixes that let a passing
  run go through `explore`, `spec`, `plan` and `review` belong in `ScriptedAgent`, not in per-test `Answers`. The
  agent imports nothing from `tests/scenario/`. Read `tests/scenario/fake_claude.py` for reference only.
- RCT 5.5 (lines 432-440): runs tests use real `git` in a repository in the sandbox (`real_git=True`). The
  template-repository copy is Task 52's lever, not this card's.
- RCT 3.1 and 4.1 (lines 53-91, 215-228): the edges are the ten fakes of 4.1 plus `Mock(spec=Reexec)`. No fake of
  `unlit`'s own code, disk or SQLite. `tests/architecture/test_fakes_are_edges.py` allows no new `Fake*` class.
- RCT 2 (lines 24-49), fact 2: an integration test may import only what `controller/` may, plus `bootstrap/`
  (`architecture/unlit/unlit.yaml:252`, `tiers.integration.imports.also: [parts.bootstrap]`). The profile is not
  edited.
- RCT 8 (lines 476-493): each batch reports any test over 1 s. The suite budget is 300 s.
- Plan Global Constraints (lines 20-36) and the card's rules: no `#` comments; docstrings state the contract only;
  no wall clock in tests; `uv run xarch where <path>` before a new file; three gates green; never edit
  `tests/scenario/`, `tests/soak/`, the profile or `tests/architecture/test_rules.py`.

## 3. Where the code and the plan disagree (the code wins)

The commit message and the report must name each of these.

1. **Seeding through `app.board` / `app.projects` is refused.** The plan says "registers the project, adds one card
   through `app.board`". In a runs integration test, `xarch check --strict` refuses an import of the board or
   projects `contract/` ("a test of controller/ (integration tier) may not import contract/ of modules/board").
   The test seeds the project and the cards through the real CLI instead:
   `typer.testing.CliRunner().invoke(app.cli, [...], obj=app)`, as `tests/acceptance/test_checker_loop.py:84-86`
   does. This was checked: a runs test that imports `typer.testing`, `unlit.modules.runs.contract` and `tests.fakes.*`
   passes `xarch check --strict`.
2. **The card's status is read through the runs port.** The test reads it with
   `app.ports.runs.board.show(card_id, repo_dir=REPO).status`. This is the runs module's own `RunsBoard` port
   (`unlit/modules/runs/application/ports/runs_board.py`), which needs no board import.
3. **`CommandResult` cannot be imported in a runs test.** It lives in `unlit.modules.workflow.domain`. `xarch` refuses
   the import ("test domain/ of modules/workflow from the folder that mirrors it"; this was checked). So
   `FakeCommandRunner` gets a way to answer a command with exit 0 without the caller building a `CommandResult`
   (section 4.2).
4. **The card is a subtask.** A parentless card is refused (`ParentlessCard`), so the test adds a milestone, a story
   and then the card, as the bench in `test_checker_loop.py` does.
5. **A harness test cannot call the workflow gates.** `xarch check --strict` refuses an import of
   `unlit.modules.workflow.application.logic.gates` from `tests/modules/harness/application/` ("a test of controller/
   (integration tier) may not import logic/ of modules/workflow"; this was checked). So the `ScriptedAgent` tests of
   section 5 assert the values the agent writes, and the real `exploration_output_gate` and `review_gate` are proved
   only by the wired run, which goes through both. No test copies a gate's rule (no `len(...) >= 60` assert).

## 4. Observable behaviour

### 4.1 `FakeProcesses.pid()`

- `FakeProcesses(host, alive=None, *, pid=None).pid()` returns `pid` when given, else `os.getpid()`.
- `host()` and `alive()` are unchanged. The default `alive` map (this process's pid, alive) stays.
- The class docstring states the new method.
- Why: `Lease` (`unlit/modules/runstore/adapters/live_control.py:27-34,96`) calls `processes.pid()`. Without it the
  run fails with `AttributeError` before the first phase.

### 4.2 `FakeCommandRunner(passing=...)`

- A new keyword `passing: Iterable[Sequence[str]] = ()`. Each element is a `when` that is answered with
  `CommandResult(0, "", "")`. It is tried after every pair of `answers`, in the order given, with the same matching
  rule (every `when` token is an element of `argv`).
- A call still goes to `calls`, and an argv that matches nothing still raises `AssertionError`.
- The class docstring states the keyword.
- `directories` is unchanged. The test passes the worktree path as data (section 5).

### 4.3 `ScriptedAgent`: a passing `explore`

The play is `Passes()`, or `Answers(fields)` where `fields` does not name the field.

- `summary` is a fixed sentence of at least `MIN_SUMMARY_LENGTH` (60) characters that is not a placeholder
  (`unlit/modules/workflow/application/logic/gates.py:40-42,234-244`). Export it as a module constant,
  `EXPLORE_SUMMARY`.
- `verification.full_suite` is the JSON list in the brief's `## verification` section, copied exactly. When the brief
  has no such section, or the section is empty, it is `[]`. This is the value that `exploration_output_gate`
  (`gates.py:246-260`) compares with the provided suite.
- `refused` stays `false` and `reason` stays `null`, as before.

### 4.4 `ScriptedAgent`: a passing `spec` or `plan` writes its document

- A `spec` launch writes a file at `cwd / <## spec_path>`. A `plan` launch writes a file at `cwd / <## plan_path>`.
  The file's folders are made, and any old file is replaced. The content is one line that names the phase and the
  path.
- The result's `path` field is set to that same relative path.
- A brief with no such section, or an empty one, writes no document (the result is as before).
- The document is written whether or not `cwd` is a `git` work tree. It is not committed: `docs_commit` (a step of
  the real workflow) commits it.
- Why: `mark_validated` reads both documents and escalates with `FileNotFoundError` when either is missing.

### 4.5 `ScriptedAgent`: a passing `review` counts the branch

Only when `cwd` is a `git` work tree:

- `commit_count` is the number of commits `git rev-list <## base_branch>..HEAD` lists.
- `tagged_count` is the number of those commits whose message has the line `Plan-Hash: <## plan_hash>`.
- `porcelain` is the output of `git status --porcelain`, stripped (`""` after a clean implement).
- When the review schema has a top-level `plan_hash` property, it is the brief's `## plan_hash`.

Outside a work tree, a review keeps the generic passing payload (counts `0`). An `Answers(fields)` value always
overrides a computed one. A `git` command that fails here raises `subprocess.CalledProcessError`, and then no result
and no `stdout_path` line are written. This is the same rule RC.10 set for `implement`.

### 4.6 The runstore `Processes` port declares `pid`

`unlit/modules/runstore/application/ports/processes.py` declares `pid() -> int` ("This process's pid."), beside `host`
and `alive`. `Edges.processes` (`unlit/bootstrap/edges.py:56`) is typed by this port and is handed to `Lease`, whose
own Protocol needs `pid`. Without this, the port lies about what the wiring asks of it. `LocalProcesses.pid`
(`unlit/infra/processes.py:12`) already exists, so production behaviour does not change. This is not a deviation from
`am`, so `engine-deviations.md` does not change. If `xarch check --strict` refuses the added method, remove it, keep
4.1, and name the refusal in the report.

### 4.7 The wired run

`tests/modules/runs/application/test_wired_card.py::test_a_card_runs_to_done_through_the_real_workflow_store_and_board`:

- **Given:**
  - `fake_edges(real_git=True, launcher=FakeProcessLauncher(agent=ScriptedAgent()),
    commands=FakeCommandRunner(passing=[["true"]], directories=[str(WORKTREE)]))`, where
    `WORKTREE = REPO / ".claude/worktrees/t/task-c-00000000"`. The counting `FakeIdSource` and the title `C` make this
    path fixed.
  - `app = wired_app(fakes)`.
  - `REPO` holds a `git` repository: `git init -b main`, `user.email` and `user.name` set locally, `.gitignore` with
    `.claude/`, `unlit.toml` with `[verify]\ncommands = ["true"]`, and one commit. `git` is run with `subprocess` in
    the test file: it is the outside world, not a fake.
  - `monkeypatch.chdir(REPO)`, because `init` and `add` read `Path.cwd()`.
  - Through `CliRunner().invoke(app.cli, ..., obj=app)`: `init`, then `add --title M`, then `add --title S --parent
    <M>`, then `add --title C --parent <S>`. Each id is read from `json.loads(result.stdout)["data"]["id"]`.
- **When:**
  - `settled = app.runs.settle(SettleRun(REPO, card=cid, branch_prefix="t", base_branch="main",
    isolation="none"))`. It must be `RunSettled`.
  - Then `result = app.runs.run(StartRun(RunCard(cid, "t"), settled.root, settled.base_branch,
    commands=settled.settings.verify, launcher=settled.launcher))`. This mirrors `unlit/cli/commands/run.py:192-235`.
- **Then:**
  - `isinstance(result, RunReported)`.
  - `(result.report["status"], app.ports.runs.board.show(cid, repo_dir=REPO).status) == ("done", "done")`.

The test asserts only the `Result` and a real read. It never asserts what a fake recorded (RCT 7). The landed names
of the contract classes and fields win over the names here; where they differ, use the landed names and say so in the
commit.

## 5. Tests

| Test | File | Tier and why |
|---|---|---|
| `test_a_card_runs_to_done_through_the_real_workflow_store_and_board` | `tests/modules/runs/application/test_wired_card.py` (new) | integration: drives `runs` through its real controller, wired by `bootstrap/`, and asserts the `Result` and a real read (`xarch where`: integration tier, mirrors `runs/application/controller.py`) |
| `test_a_process_answers_its_own_pid_or_the_given_one` | `tests/modules/projects/application/test_wired_edges.py` | beside `test_this_process_is_alive_by_default`, where the edge bundle's fakes are tested |
| `test_a_passing_command_exits_zero_after_the_scripted_answers` | `tests/modules/projects/application/test_wired_edges.py` | same place; it checks that `passing` answers exit 0, that `answers` are tried first, and that an unmatched argv still raises `AssertionError` |
| `test_a_passing_explore_answers_the_summary_and_the_briefs_suite` | `tests/modules/harness/application/test_scripted_agent.py` | where `ScriptedAgent` is tested. The brief has `## verification` `["true"]`. Assert that the result's `summary` is `EXPLORE_SUMMARY` and `verification.full_suite` is `["true"]`; a brief with no `## verification` gives `[]`. The real `exploration_output_gate` is not called here (section 3, item 5); the wired test proves it passes |
| `test_a_passing_spec_or_plan_writes_its_document_in_cwd` | same | `cwd / spec_path` exists and the result's `path` is that path; the same for `plan` |
| `test_a_passing_review_counts_the_commits_and_trailers_on_the_branch` | same | a real repository, one implement commit with the trailer, then a review: `commit_count == tagged_count == 1` and `porcelain == ""`. The real `review_gate` is not called here (section 3, item 5); the wired test proves it passes |
| `test_a_review_outside_a_repository_keeps_the_generic_counts` | same | the counts are `0` and no `git` error is raised |

- `tests/modules/runs/application/conftest.py` (new): an autouse fixture that calls `fresh_sandbox()`. Copy
  `tests/modules/harness/application/conftest.py`, with "runs" in its docstring.
- The existing test that pins the generic rule (a string is `""`) keeps its strength. The new values are phase
  specific: they apply only to `explore.summary`, `spec`/`plan` `path` and the `review` counts. The `passing_payload`
  docstring and `ScriptedAgent.play`'s docstring state them.
- Each new test is first seen failing (RCT 7, plan Review Focus 2). The wired test is run before any rig fix, and its
  first failure is noted.
- Time (plan Task 11 Step 3): run `uv run pytest -q tests/modules/runs/application/test_wired_card.py --durations=1`
  and write the time in the commit body. The explore step measured 0.78 to 1.03 s with an on-disk `TMPDIR` (86 SQLite
  commits, about 0.64 s, fsync) and 0.09 s with `TMPDIR` on tmpfs; 28 `git` processes cost about 0.06 s. When the time
  is over 0.5 s, the commit body says the cost is the store's commits on a disk temp folder, not `git`. Task 52 keeps
  the sandbox in RAM and copies a template repository.

## 6. Error paths

- When a rig gap remains, the wired run escalates or fails. The test then fails on the `(status, status)` tuple. Give
  that assert a message with `result.report` so the escalation reason shows.
- A review whose `git` fails raises `CalledProcessError` out of `play` (section 4.5).
- `FakeCommandRunner` with an argv that is not scripted still raises `AssertionError` (section 4.2). A verify command
  the test did not expect fails the test. It does not pass silently.

## 7. Out of scope

- Migrating any runs test, `wired.py`, the template repository, and folding this test into Story G: these are Task 52
  and later.
- Any fake of `unlit`'s own code. A new `Fake*` class. Changes to `test_fakes_are_edges.py`, the profile or
  `test_rules.py`.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (RCT 10).
- Any change in `unlit/` other than the `pid` declaration of section 4.6.
- `pytest-xdist`. Starting a real run or calling `unlit run` against the real board.
- `ScriptedAgent` work for any phase other than `explore`, `spec`, `plan`, `review` (this card) and `implement`,
  `resolve` (RC.10).

## 8. Files

- Create: `tests/modules/runs/application/conftest.py`, `tests/modules/runs/application/test_wired_card.py`.
- Modify: `tests/fakes/fake_processes.py`, `tests/fakes/fake_command_runner.py`, `tests/fakes/scripted_agent.py`,
  `tests/modules/projects/application/test_wired_edges.py`, `tests/modules/harness/application/test_scripted_agent.py`,
  `unlit/modules/runstore/application/ports/processes.py`.
- Run `uv run xarch where` on each new file before creating it.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit: `tests(runs): one card runs to done through the real code`. The body has the time, the section 3
  deviations, and `Dropped:` none.
