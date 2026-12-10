# RC.52 tests(runs): `wired.py`, `test_wired_card`, `test_card_branch_service` run the real code: design

Card `ce65f6b2` (milestone M09 Real-code tests, story SG Runs onto real code, the story's first card). Plan: Story G,
Task 52 of `docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 693-755, "The migration
recipe" lines 96-140). Parent spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit
`f649c345`), called **RCT** below. Neither file is in this checkout's tree: read them with `git show f649c345:<path>`.
RC.11 (`docs/superpowers/specs/rc-11-tests-runs-one-a97719cc.md`, commit `129f5324`) is on this branch and is the run
this card builds on.

## 1. Goal

Make `tests/modules/runs/application/wired.py`: the runs module's rig over the real code, as `bootstrap/` wires it,
over the edge fakes, with real `git` in a sandbox repository. Story G's later cards (Tasks 53 to 76) migrate the runs
tests onto it. This card also moves the two runs test files of Task 52 onto it:

- `test_wired_card.py` (RC.11): its local helpers (`_git`, `_repository`, `_added`) move into `wired.py`, and the test
  becomes a call of `wired(...)`;
- `services/test_card_branch_service.py`: it runs `CardBranchService` over the real `WorkflowSteps` port in a real
  repository, not over `FakeWorkflowSteps`.

## 2. Inherited constraints

- RCT 4.1 (lines 215-228): the only fakes are the ten edges plus `Mock(spec=Reexec)`. No new `Fake*` class; no fake of
  `unlit`'s own code, disk or SQLite.
- RCT 5.2 (lines 341-362): the services are built from `App.ports.runs` (`RunsPorts`, `unlit/bootstrap/ports.py:143-155`).
- RCT 5.3 (lines 364-401): `SANDBOX`, `DATA`, `REPO`, `NOW`, `fake_edges`, `wired_app`, `fresh_sandbox()`; "Each module
  has its own `wired(**given)` ... in `tests/modules/<module>/application/wired.py`. They call `wired_app`, write the
  starting state through the real controllers and `App.ports`".
- RCT 5.4 (lines 403-430): `ScriptedAgent`, `Play = Passes | Answers | Garbles | Ends`, played by
  `FakeProcessLauncher(agent=...)`.
- RCT 5.5 (lines 432-440): runs tests use real `git` (`real_git=True`) in a sandbox repository "copied from one template
  the rig builds once per process (`git init`, one commit)".
- RCT 7 (lines 457-474): a test keeps its path, function name and row ids; an id that goes is named under `Dropped:`;
  an assertion on an own-code fake becomes one on the `Result`, a real read, or an edge fake.
- RCT 8 (lines 476-493): report any test over 1 s; suite budget 300 s; first speed lever is fewer `git` processes.
- Plan Global Constraints (lines 20-36) and Review Focus (lines 38-52); the card's rules (no `#` comments, contract-only
  docstrings, `xarch where` before a new file, three gates green, `tests/scenario/` and the profile untouched).

## 3. Where the code and the plan disagree (the code wins)

The commit message and the report name each of these.

1. **Cards are seeded through the CLI, not through `app.board` or `app.ports.board`.** `xarch check --strict` refuses a
   board or projects `contract/` import in a runs test (RC.11 spec 3.1). `CardSeed`s are added with
   `CliRunner().invoke(app.cli, [...], obj=app)` (`init`, `add --title --parent --blocked-by`, `update --status`), with
   the current folder set to the repository by `contextlib.chdir` (the CLI reads `Path.cwd()`).
2. **Reads of the board go through the runs module's own port.** `statuses()` and `posts()` read
   `app.ports.runs.board` (`RunsBoard.show`, `RunsBoard.comment_list`), not the board controller, for the same reason.
3. **`CommandResult` is not importable in a runs test** (RC.11 spec 3.3). `wired(commands=...)` is annotated with the
   looser `Iterable[tuple[Sequence[str], object]]` and passed to `FakeCommandRunner(answers=...)` as it is. A test that
   needs a non-zero answer builds it where it may (a later card decides; this card needs none).
4. **`test_wired_card.py` stays a test file.** A test cannot live in `wired.py`, so "fold into it" means: the helpers
   move into `wired.py`, the test keeps its path, name and id and is rewritten over `wired(...)`.
5. **`a_repository` needs to say what a branch is cut from.** The plan's `branches: Mapping[str, Sequence[str]]` cannot
   express a stacked chain or a fetched base, which `test_card_branch_service.py` needs. `a_repository` gains a
   keyword `cut_from` (section 4.1). A branch name that starts `origin/` is a remote-tracking ref.
6. **`wired` gains `directories`.** The worktree path a run checks with `CommandRunner.is_directory` is test data
   (RC.11 passed it to `FakeCommandRunner(directories=...)`); `wired(directories=...)` passes it on.
7. **Members of the plan's `Wired` left to their first consumer.** No runs port lists recorded runs or reads the
   store's events, and the runstore contract is not importable in a runs test; the agent phases `resumes()` and
   `flags()` need come from `workflow.describe_workflows`, also not importable. So this card does **not** write
   `runs()`, `timeline(kept)`, `resumes()` or `flags()`. It writes `run(run_id)` (one recorded run, through
   `RunRecords.load_run`). The first card whose tests need one of the four adds it (Tasks 56, 58 and 61 are the
   likely ones), choosing a real read the profile allows (the CLI `runs` and `status` commands are candidates).
8. **`services/board_seeds.py` is not rewritten here.** Nineteen not-yet-migrated files seed a `FakeBoardPort` through
   it; rewriting it over `CardSeed` would break them. It stays as it is until Task 76 deletes or replaces it.
9. **Nothing is deleted.** `FakeWorkflowSteps` is still used by 18 files (`story_rig.fitting_branches` among them), so
   it, its port test and its `LEGACY_RUNS` entry stay.

## 4. Observable behaviour

All of it lives in `tests/modules/runs/application/wired.py` (`xarch where`: support, integration tier; may import
runs `controller`, `services`, `logic`, `domain`, `ports`, `contract`, `kernel`, `bootstrap`, `tests/fakes/`, and test
code from `tests/modules/runs/` only), except section 4.6.

### 4.1 The repository: `a_repository`, `git`, the profiles

- `SILENT_PROFILE = ""`: an `unlit.toml` that sets nothing (every `ProfileValues` field `None`, as the old rig's
  `a_silent_profile`).
- `VERIFIED_PROFILE = '[verify]\ncommands = ["true"]\n'`: a profile whose one verify command is `true`.
- `git(repository: Path, *args: str) -> str`: runs `git -C <repository> <args>` as a child process (the outside
  world), returns its stdout; a non-zero exit raises `subprocess.CalledProcessError`.
- `a_repository(branches: Mapping[str, Sequence[str]] | None = None, profile: str | None = SILENT_PROFILE, *,
  cut_from: Mapping[str, str] | None = None) -> Path` returns `REPO`, which it makes:
  - `REPO` is a copy of a template repository made once per test process, outside `SANDBOX` (for example
    `SANDBOX.parent / "template"`: the per-process `mkdtemp` folder that holds `SANDBOX`, which `fresh_sandbox()`
    only renames `SANDBOX` inside; the tier's "real `git` only in a repository in the sandbox" holds, as every `git`
    run is in that per-process folder). `REPO` already existing raises `FileExistsError` (`shutil.copytree`); each
    test makes it at most once, after the autouse fixture emptied the sandbox. The template is `git init -b main`, local
    `user.email`/`user.name`, a `.gitignore` holding `.claude/`, and one commit `first` on `main`. Two calls in one
    process give the same `main` commit id: the template is not rebuilt.
  - `profile` is written as `REPO / "unlit.toml"` and committed on `main` when it is not `None` (an empty string
    still writes the file); with `None` there is no `unlit.toml`. The template itself holds no `unlit.toml`.
  - Each branch of `branches`, in mapping order, is cut from `cut_from.get(name, "main")` (a branch made earlier in the
    same call, `main`, or any ref that resolves) and gets one commit per message listed, in order. An empty list makes
    the branch at the tip it is cut from.
  - A message of the form `<path>=<text>` writes `<text>` as the whole content of `<path>` in that commit; any other
    message adds a new file whose name is unique per branch and commit. So two branches that each write `x=...` with
    different texts conflict when merged, and any other pair does not.
  - A name `origin/<rest>` is made as `refs/remotes/origin/<rest>`, not as a local branch.
  - The work tree is left clean, on `main`.
  - A `cut_from` value that resolves to nothing raises `subprocess.CalledProcessError`.
- `git` runs with `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1` in every runs integration test: the runs
  `conftest.py` autouse fixture sets both with `monkeypatch.setenv` (section 4.6), so `wired.py` does not touch
  `os.environ`.

### 4.2 Seeds

- `CardSeed(title: str, parent: str | None = None, blocked_by: Sequence[str] = (), status: str | None = None)`, frozen.
  `parent` and `blocked_by` name the titles of earlier seeds of the same `wired` call. A seed is added with `add
  --title <title> [--parent <id>] [--blocked-by <id>]...`; when `status` is given, `update <id> --status <status>`
  follows.
- `RunSeed(run: Run)`, frozen: `run` is recorded with `app.ports.runs.records.record_run(run)`, then each story with
  `record_story`, then each subtask of each story with `record_subtask(story.card_id, subtask)`. Before the first
  `RunSeed`, `wired` calls `app.ports.runs.records.locate(repository)`: the real `RunstoreRunRecords` refuses every
  project-scoped read (`load_run` among them) with `RecordsRefusedError("RepoDirError", ...)` until `locate` has run
  (`unlit/bootstrap/runstore_run_records.py:127-133, 256-259`).

### 4.3 `wired`

```python
def wired(
    cards: Sequence[CardSeed] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Iterable[tuple[Sequence[str], object]] = (),
    now: datetime = NOW,
    probes: Mapping[str, int | BaseException] | None = None,
    recorded: Sequence[RunSeed] = (),
    repository: Path | None = None,
    directories: Iterable[str] = (),
) -> Wired: ...
```

- The repository is `repository`, or, when `None`, `REPO` as it is, made with `a_repository()` first when `REPO` does
  not exist.
- The edges: `fake_edges(now=now, real_git=True, launcher=FakeProcessLauncher(agent=agent),
  commands=FakeCommandRunner(commands, passing=[["true"]], directories=directories),
  probes=FakeProbeRunner(dict(probes or {})))`, with `agent = ScriptedAgent(plays)`. The app is `wired_app(fakes)`.
- When `cards` is not empty: `init`, then each seed in order, all with the current folder at the repository (restored
  afterwards). A seed whose `parent` or `blocked_by` names no earlier seed, or a title used twice, raises
  `ValueError` naming it, before any CLI call for that seed. A CLI call that exits non-zero raises `AssertionError`
  with its output.
- Then each `RunSeed` in order. A refusal of the store propagates as the store's error.

### 4.4 `Wired`

A frozen dataclass:

- `runs: RunsController` (`app.runs`), `app: App`, `fakes: FakeEdges`, `agent: ScriptedAgent` (the very object the
  launcher plays), `repository: Path`, `ids: Mapping[str, str]` (each seed's title to the id the board gave it).
- Reads:
  - `statuses() -> dict[str, str]`: each seeded title to its card's status now, by `app.ports.runs.board.show(id,
    repo_dir=repository).status`.
  - `posts() -> dict[str, list[str]]`: each seeded title to the bodies of its card's comments, in the board's order,
    by `app.ports.runs.board.comment_list`.
  - `run(run_id: str) -> Run | None`: `app.ports.runs.records.locate(repository)`, then
    `app.ports.runs.records.load_run(run_id)` (without the `locate`, a `Wired` with no `RunSeed` and no run started
    would raise `RecordsRefusedError`).
- Service builders, the names `Rig` has today, each built from `app.ports.runs` and `fakes.clock` exactly as
  `_runs(...)` of `unlit/bootstrap/app.py:674-758` builds it (same classes, same arguments, same order):
  `drivers(run)`, `supervisors(run, poster)`, `integrations(run)`, `preflights()` (the story preflight),
  `milestone_preflights()`, `board_preflights()`, `card_preflights()`, `engine()`, `milestone_runs()`, `board_runs()`,
  `card_runs()`, `task_resumes()`, `detach_boards()`, `hand_offs()`, `detach_runs()`. Each call builds new service
  objects over the same ports. `resumes()` and `flags()` are not written here (section 3, item 7).

### 4.5 `controller`

`controller(**given) -> RunsController`: `wired(**given).runs` (spec RCT 5.3 names `controller` beside `wired` in
every module's `wired.py`; no other module's `wired.py` is on this branch, so there is nothing to copy).

### 4.6 The runs `conftest.py`

`tests/modules/runs/application/conftest.py` exists (RC.11). Its autouse fixture keeps calling `fresh_sandbox()` and
also sets `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1` through `monkeypatch.setenv`. Its docstring says
both. The fixture applies to `services/` below it too.

### 4.7 `test_wired_card.py`, over `wired`

`test_a_card_runs_to_done_through_the_real_workflow_store_and_board` keeps its path, name and id.

- **Given:** `w = wired(cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")],
  repository=a_repository(profile=VERIFIED_PROFILE), directories=[str(WORKTREE)])`, with `WORKTREE` as today
  (`REPO / ".claude/worktrees/t/task-c-00000000"`).
- **When:** `w.runs.settle(SettleRun(w.repository, card=w.ids["C"], branch_prefix="t", base_branch="main",
  isolation="none"))`, then `w.runs.run(StartRun(...))` as today.
- **Then:** `isinstance(result, RunReported)` and `(result.report["status"], w.statuses()["C"]) == ("done", "done")`,
  with `result.report` in the assert message.
- The file no longer imports `subprocess`, `json`, `typer.testing`, `App` or the edge fakes, and no longer uses
  `monkeypatch`.

### 4.8 `services/test_card_branch_service.py`, over real `git`

The service is `CardBranchService(w.app.ports.runs.steps)` of `w = wired(repository=a_repository(...))`; `ROOT` is
`REPO`; `WORKTREE` is a sandbox path (`REPO / ".claude/worktrees/m9/task-c"`; it only appears in the message);
`CARD = "m9/task-c"`, `A = "m9/task-a"`, `B = "m9/task-b"` as today. The parametrised rows keep their ids; each row's
`given` becomes the `branches`/`cut_from` of `a_repository`:

| Row id | `branches` (`cut_from`) | base | Expected |
|---|---|---|---|
| `no branch yet` | none | `main` | `None` |
| `a base that resolves nowhere is left to the run` | `CARD: ["c1"]` | `gone` | `None` |
| `only its own commits on a base that may have moved` | `CARD: ["c1"]` | `main` | `None` |
| `stacked on two cards, run on main` | `A: ["a1"]`, `B: ["b1", "b2"]` (from `A`), `CARD: []` (from `B`) | `main` | `holds_other_work(CARD, "main", B, [A, B])` |
| `stacked on its base` | `B: ["b1"]`, `CARD: ["c1"]` (from `B`) | `B` | `None` |
| `a stack base it does not hold` | `B: ["b1"]`, `CARD: ["c1"]` (both from `main`) | `B` | `lacks_base(CARD, B, WORKTREE)` |
| `a fetched base is what the branch is held against` | `origin/B: ["b1"]`, `B: ["b2"]` (from `origin/B`), `CARD: ["c1"]` (from `origin/B`) | `B` | `None` |

- The parametrisation carries the repository description (`branches`, `cut_from`), not a built repository: the
  repository is made inside the test, after the autouse fixture empties the sandbox.
- In the fetched row, local `B` has a commit the card lacks, so the row passes only because the service holds the
  branch against `origin/B`. Recipe step 4 for it: with the `origin/B` branch removed (and `B`, `CARD` cut from
  `main` plus `b1`), the outcome becomes `lacks_base`.
- `test_a_git_that_cannot_list_the_branches_is_an_error` keeps its name. Its real condition: `a_repository({CARD:
  ["c1"]})`, then `git(REPO, "tag", "v", <blob>)` where `<blob>` is `git hash-object -w --stdin` of any text. The base
  `v` resolves (`rev-parse --verify`), `origin/v` does not, and `for-each-ref --no-merged v` exits 129 ("must point to
  a commit"; checked by hand with git on this machine), so `run_git` answers `None` and the service raises
  `WorkflowStepError`. If the real workflow does not answer `GitFailed` for that exit, the test is dropped as
  `Dropped: tests/modules/runs/application/services/test_card_branch_service.py::test_a_git_that_cannot_list_the_branches_is_an_error: fake-only`.
- The file no longer imports `FakeWorkflowSteps`, and `listing`, `count`, `ancestor` and the old `a_repository`
  helper go: they only scripted the fake's argv.
- `docs/project/engine-deviations.md:1301` names `test_refuse_misfit`; the name is kept, so the entry stays true. No
  row of `docs/project/engine-test-map/` names this file.

## 5. Tests

| Test | File | Tier and why |
|---|---|---|
| `test_a_repository_is_one_commit_on_main_with_the_profile_given` | `tests/modules/runs/application/test_wired.py` (new) | integration tier (`xarch where`: test, integration, mirrors `application/controller.py`; no other module's `test_wired.py` is on this branch): `main` has one commit plus the profile commit; `unlit.toml` reads `SILENT_PROFILE`; with `profile=None` there is no `unlit.toml`; `git status --porcelain` is empty |
| `test_a_repository_is_copied_from_one_template_per_process` | same | after `fresh_sandbox()`, a second `a_repository(profile=None)` has the same `main` commit id as the first |
| `test_a_repository_cuts_each_branch_from_the_ref_it_names` | same | `rev-list --count` between a stacked chain's branches; an `origin/x` name is `refs/remotes/origin/x` and no local branch; a `path=text` message writes `text` to `path` |
| `test_two_branches_writing_one_path_conflict_when_merged` | same | `a_repository({"l": ["x=left"], "r": ["x=right"]})`; `git merge` of `r` into `l` exits non-zero (proves the plan's merge-conflict lever) |
| `test_wired_adds_each_card_seed_through_the_real_board` | same | a milestone, a story under it, a card blocked by another, one seed with `status="done"`: `statuses()` gives every title its status; `ids` has every title; `app.ports.runs.board.tree(...)` shows the parent links |
| `test_a_card_seed_naming_no_earlier_seed_is_refused` | same | a `parent` that names no earlier seed and a title used twice each raise `ValueError` naming it |
| `test_a_run_seed_reads_back_through_the_real_store` | same | a `RunSeed(a_run(...))` with one story and one subtask, `repo_dir=REPO`: `run(id)` has its id, status, story card id and subtask card id |
| `test_posts_read_each_cards_comments` | same | a comment added through `app.ports.runs.board.comment_add` shows in `posts()` under the card's title |
| `test_wired_scripts_the_edges_it_is_given` | same | `now`, `probes`, `commands` and `plays` reach the fakes: `fakes.clock.now()`, `fakes.probes`, a scripted `fakes.commands.run(...)` answer, `fakes.launcher.agent is w.agent` |
| `test_every_service_builder_builds_over_the_apps_ports` | same | each builder of section 4.4 returns an instance of the class `_runs` builds for it; no builder raises. A smoke check: the real behaviour of each service is proved by the card that migrates its test file |
| `test_a_card_runs_to_done_through_the_real_workflow_store_and_board` | `tests/modules/runs/application/test_wired_card.py` (rewritten) | integration: section 4.7 |
| `test_refuse_misfit[<7 ids>]`, `test_a_git_that_cannot_list_the_branches_is_an_error` | `tests/modules/runs/application/services/test_card_branch_service.py` (migrated) | integration (`xarch where`): the service over the real `WorkflowSteps` port and real `git`, section 4.8 |

- Every test is first seen failing for the right reason (recipe step 4, Review Focus 2): for each `test_refuse_misfit`
  row with an expected refusal, the expected value is set to `None` and the run shows the real refusal; for each row
  expecting `None`, the expected value is set to a refusal and the run shows `None`. The fetched row is also checked
  as in section 4.8.
- The ids before and after (recipe steps 1 and 8) are the same, unless the blob-tag condition fails (section 4.8).

## 6. Error paths

- A `CardSeed` naming no earlier seed, or a repeated title: `ValueError` (section 4.3).
- A CLI call that fails while seeding: `AssertionError` with the CLI output.
- A `cut_from` that does not resolve, or any `git` failure while making the repository: `CalledProcessError`.
- An argv the test did not script reaches `FakeCommandRunner`: `AssertionError`, as before.
- A wired run that does not reach `done`: the `test_wired_card` assert fails and shows `result.report`.

## 7. Speed

Run `uv run pytest -q --durations=10` over the three files. RC.11 measured 0.78 to 1.03 s for the wired card run with
`TMPDIR` on disk, the cost being SQLite commits (fsync), not `git`. `tests/fakes/edges.py` is not changed here, so the
sandbox stays where `tempfile.mkdtemp()` puts it. The report and the commit body give the time of each test over 1 s
and of `test_card_branch_service.py`'s average, and say where the time goes (`git` processes per repository build, or
the store). If `test_card_branch_service.py` averages over 150 ms, say so.

## 8. Out of scope

- The other files of Story G (Tasks 53 to 76) and their builders/reads: `runs()`, `timeline(kept)`, `resumes()`,
  `flags()` (section 3, item 7).
- `services/board_seeds.py`, `services/story_rig.py`, `helpers.py`: unchanged (Task 76).
- Deleting any fake, port test or `LEGACY_RUNS` entry: none loses its last user here.
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py` and the other edge fakes: unchanged. A knob found to be
  needed is its own small commit with a test in `tests/acceptance/test_edges.py`.
- Moving the sandbox to RAM (`TMPDIR`): not in this card; reported only.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile, `tests/architecture/test_rules.py`,
  any change to `unlit/` other than a bug the real code shows (none is known).

## 9. For the planner

Write the plan in the `writing-plans` format. Suggested tasks, each with its tests first:

1. `conftest.py` git env; `wired.py` with `SILENT_PROFILE`, `VERIFIED_PROFILE`, `git`, `a_repository`; the four
   repository tests of `test_wired.py`.
2. `CardSeed`, `RunSeed`, `wired`, `Wired` with its reads, `controller`; the seed, read and edge tests.
3. The service builders and their smoke test.
4. `test_wired_card.py` over `wired`.
5. `services/test_card_branch_service.py` over real `git` (the migration recipe, steps 1 to 8), including the flipped
   runs of step 4.
6. Gates, the time report, and one commit per task with `Dropped:` (empty or as in section 4.8) and the section 3
   deviations in the body.
