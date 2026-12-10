# RC.52 tests(runs): `wired.py`, `test_wired_card`, `test_card_branch_service` run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/wired.py` is the runs module's rig over the real code as `bootstrap/` wires
it (edge fakes, real `git` in a sandbox repository copied from one template per process), and `test_wired_card.py` and
`services/test_card_branch_service.py` run on it.

**Architecture:** `wired.py` holds the repository builder (`git`, `a_repository`, the profiles), the seeds
(`CardSeed` through the real CLI, `RunSeed` through the real store), `wired(...)` and its result `Wired` (the app, the
edge fakes, the agent, real reads, and the service builders `bootstrap/app.py::_runs` builds, over `app.ports.runs`).
The runs `conftest.py` also points `git` at no global or system configuration. The two existing test files keep their
paths, names and ids and are rewritten over `wired`.

**Tech Stack:** Python 3.13, `uv`, `pytest`, `typer.testing.CliRunner`, real `git` through `subprocess`, `ruff`,
`xarch`.

**Spec:** `docs/superpowers/specs/rc-52-tests-runs-wired-ce65f6b2.md`, prepended in full below under "The spec".
Its parents are read with `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Task 52, lines
693-755; the migration recipe, lines 96-140) and `git show
f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4.1, 5.2 to 5.5, 7, 8).

Every code block of this plan was run while planning: each stage of `wired.py` and `test_wired.py` was seen failing
first and then passing, `ruff check` and `xarch check --strict` were clean, the full suite passed (16071 tests, 174 s),
and each `test_refuse_misfit` row was seen failing with its outcome flipped. Copy the blocks as they are.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- The only fakes are the ten edges plus `Mock(spec=Reexec)`. No new `Fake*` class; no fake of `unlit`'s own code,
  disk or SQLite (RCT 4.1).
- A runs integration test imports only what `uv run xarch where <file>` lists: the runs module's own `controller`,
  `services`, `logic`, `domain`, `ports`, `contract`, plus `kernel`, `bootstrap`, `tests/fakes/`, and test code from
  `tests/modules/runs/` only. No board or projects `contract`, no `workflow.domain` (so no `CommandResult`).
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `fake-only` or `moved to <test id>` (RCT 7).
- Report any test over 1 s; suite budget 300 s; a file whose tests average over 150 ms is reported (RCT 8).
- Never edit `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile
  (`architecture/unlit/unlit.yaml`), `tests/architecture/test_rules.py`, `tests/fakes/edges.py`,
  `tests/fakes/scripted_agent.py`, `tests/modules/runs/application/services/board_seeds.py`,
  `tests/modules/runs/application/services/story_rig.py` or `tests/modules/runs/application/helpers.py`. Delete no
  fake, port test or `LEGACY_RUNS` entry (`FakeWorkflowSteps` keeps other users, `services/story_rig.py` among them).
- No `unlit/` change (none is needed; a bug the real code shows would be the only reason).
- Never run `git stash` bare; never `pkill`/`killall`; stop a stuck test with `timeout 300 uv run pytest ...`.
- Every commit message ends with the trailer `Plan-Hash: <the value of your brief's ## plan_hash>` and the
  `Co-Authored-By` line your session asks for.

## Review Focus

1. **A developer's own git configuration leaking into the sandbox** (commit signing, hooks, a default branch other
   than `main`): `git` must read only the repository's `.git/config`. Owned by Task 1,
   `test_git_reads_no_global_or_system_configuration` (it fails without the `conftest.py` change: it was seen listing
   `file:/home/mtts/.config/git/config`).
2. **A repository left dirty or off `main` after its branches are made**, which breaks the next `checkout` a run makes:
   Task 1, `test_a_repository_cuts_each_branch_from_the_ref_it_names` asserts `main` checked out and an empty
   `git status --porcelain` after a detached `origin/...` build and a stacked chain.
3. **A `cut_from` that names nothing** must fail loudly, not silently cut from `main`: Task 1,
   `test_a_cut_from_that_resolves_nowhere_is_a_git_error`.
4. **`Wired.run(id)` on a wired program that never recorded or started a run** must answer `None`, not
   `RecordsRefusedError("RepoDirError")` (the real store refuses every read until `locate`): Task 2,
   `test_a_run_the_store_never_recorded_reads_as_none`.
5. **A seed naming a blocker (not only a parent) that no earlier seed has**: Task 2,
   `test_a_card_seed_naming_no_earlier_seed_is_refused[a blocker no earlier seed has]`.

## Where the code and the spec disagree (found while planning; the code wins)

Name each in the commit body of the task that embodies it, and in the report, beside the spec's section 3 items.

10. **A `RunSeed` is recorded inside `records.hold(run.id, ())`.** Spec 4.2 says `record_run`, `record_story`,
    `record_subtask` after `locate`. The real `RunstoreRunRecords` refuses every write outside a hold with
    `RecordsRefusedError("NoRunOpenError", "this process holds no run to record into: ...")` (seen while planning).
    The hold's exit releases the lease, so the seeded run is free for a later resume. No `init` is needed for it.
11. **`a_repository`'s first test also covers `profile=None`.** The spec's table puts both in
    `test_a_repository_is_one_commit_on_main_with_the_profile_given`; the test calls `fresh_sandbox()` between the
    two builds, because `REPO` can be made once per sandbox.
12. **Three tests beyond the spec's table**: `test_git_reads_no_global_or_system_configuration`,
    `test_a_cut_from_that_resolves_nowhere_is_a_git_error`, `test_a_run_the_store_never_recorded_reads_as_none`
    (Review Focus 1, 3, 4).

---

## The spec

### RC.52 tests(runs): `wired.py`, `test_wired_card`, `test_card_branch_service` run the real code: design

Card `ce65f6b2` (milestone M09 Real-code tests, story SG Runs onto real code, the story's first card). Plan: Story G,
Task 52 of `docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 693-755, "The migration
recipe" lines 96-140). Parent spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit
`f649c345`), called **RCT** below. Neither file is in this checkout's tree: read them with `git show f649c345:<path>`.
RC.11 (`docs/superpowers/specs/rc-11-tests-runs-one-a97719cc.md`, commit `129f5324`) is on this branch and is the run
this card builds on.

#### 1. Goal

Make `tests/modules/runs/application/wired.py`: the runs module's rig over the real code, as `bootstrap/` wires it,
over the edge fakes, with real `git` in a sandbox repository. Story G's later cards (Tasks 53 to 76) migrate the runs
tests onto it. This card also moves the two runs test files of Task 52 onto it:

- `test_wired_card.py` (RC.11): its local helpers (`_git`, `_repository`, `_added`) move into `wired.py`, and the test
  becomes a call of `wired(...)`;
- `services/test_card_branch_service.py`: it runs `CardBranchService` over the real `WorkflowSteps` port in a real
  repository, not over `FakeWorkflowSteps`.

#### 2. Inherited constraints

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

#### 3. Where the code and the plan disagree (the code wins)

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

#### 4. Observable behaviour

All of it lives in `tests/modules/runs/application/wired.py` (`xarch where`: support, integration tier; may import
runs `controller`, `services`, `logic`, `domain`, `ports`, `contract`, `kernel`, `bootstrap`, `tests/fakes/`, and test
code from `tests/modules/runs/` only), except section 4.6.

##### 4.1 The repository: `a_repository`, `git`, the profiles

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

##### 4.2 Seeds

- `CardSeed(title: str, parent: str | None = None, blocked_by: Sequence[str] = (), status: str | None = None)`, frozen.
  `parent` and `blocked_by` name the titles of earlier seeds of the same `wired` call. A seed is added with `add
  --title <title> [--parent <id>] [--blocked-by <id>]...`; when `status` is given, `update <id> --status <status>`
  follows.
- `RunSeed(run: Run)`, frozen: `run` is recorded with `app.ports.runs.records.record_run(run)`, then each story with
  `record_story`, then each subtask of each story with `record_subtask(story.card_id, subtask)`. Before the first
  `RunSeed`, `wired` calls `app.ports.runs.records.locate(repository)`: the real `RunstoreRunRecords` refuses every
  project-scoped read (`load_run` among them) with `RecordsRefusedError("RepoDirError", ...)` until `locate` has run
  (`unlit/bootstrap/runstore_run_records.py:127-133, 256-259`).

##### 4.3 `wired`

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

##### 4.4 `Wired`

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

##### 4.5 `controller`

`controller(**given) -> RunsController`: `wired(**given).runs` (spec RCT 5.3 names `controller` beside `wired` in
every module's `wired.py`; no other module's `wired.py` is on this branch, so there is nothing to copy).

##### 4.6 The runs `conftest.py`

`tests/modules/runs/application/conftest.py` exists (RC.11). Its autouse fixture keeps calling `fresh_sandbox()` and
also sets `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1` through `monkeypatch.setenv`. Its docstring says
both. The fixture applies to `services/` below it too.

##### 4.7 `test_wired_card.py`, over `wired`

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

##### 4.8 `services/test_card_branch_service.py`, over real `git`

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

#### 5. Tests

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

#### 6. Error paths

- A `CardSeed` naming no earlier seed, or a repeated title: `ValueError` (section 4.3).
- A CLI call that fails while seeding: `AssertionError` with the CLI output.
- A `cut_from` that does not resolve, or any `git` failure while making the repository: `CalledProcessError`.
- An argv the test did not script reaches `FakeCommandRunner`: `AssertionError`, as before.
- A wired run that does not reach `done`: the `test_wired_card` assert fails and shows `result.report`.

#### 7. Speed

Run `uv run pytest -q --durations=10` over the three files. RC.11 measured 0.78 to 1.03 s for the wired card run with
`TMPDIR` on disk, the cost being SQLite commits (fsync), not `git`. `tests/fakes/edges.py` is not changed here, so the
sandbox stays where `tempfile.mkdtemp()` puts it. The report and the commit body give the time of each test over 1 s
and of `test_card_branch_service.py`'s average, and say where the time goes (`git` processes per repository build, or
the store). If `test_card_branch_service.py` averages over 150 ms, say so.

#### 8. Out of scope

- The other files of Story G (Tasks 53 to 76) and their builders/reads: `runs()`, `timeline(kept)`, `resumes()`,
  `flags()` (section 3, item 7).
- `services/board_seeds.py`, `services/story_rig.py`, `helpers.py`: unchanged (Task 76).
- Deleting any fake, port test or `LEGACY_RUNS` entry: none loses its last user here.
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py` and the other edge fakes: unchanged. A knob found to be
  needed is its own small commit with a test in `tests/acceptance/test_edges.py`.
- Moving the sandbox to RAM (`TMPDIR`): not in this card; reported only.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile, `tests/architecture/test_rules.py`,
  any change to `unlit/` other than a bug the real code shows (none is known).

#### 9. For the planner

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

---

## File structure

| File | Task | Responsibility |
|---|---|---|
| `tests/modules/runs/application/conftest.py` (modify) | 1 | the autouse fixture: an empty sandbox and `git` with no global or system config |
| `tests/modules/runs/application/wired.py` (create) | 1, 2, 3 | `SILENT_PROFILE`, `VERIFIED_PROFILE`, `TEMPLATE`, `git`, `a_repository` (Task 1); `CardSeed`, `RunSeed`, `Wired` with its reads, `wired`, `controller` (Task 2); the service builders of `Wired` (Task 3) |
| `tests/modules/runs/application/test_wired.py` (create) | 1, 2, 3 | the rig's own tests |
| `tests/modules/runs/application/test_wired_card.py` (rewrite) | 4 | the one card run, over `wired` |
| `tests/modules/runs/application/services/test_card_branch_service.py` (rewrite) | 5 | `CardBranchService` over the real `WorkflowSteps` port and real `git` |

`uv run xarch where` was run for each: `wired.py` is "support, integration tier", the two `test_*.py` files of
`application/` are "test, integration tier" mirroring `application/controller.py`, and
`services/test_card_branch_service.py` mirrors `application/services/`. All may import `tests/fakes/` and test code
from `tests/modules/runs/`.

Facts the code below relies on (checked while planning):

- `fresh_sandbox()` (`tests/fakes/edges.py`) renames `SANDBOX` (`<mkdtemp>/now`) to `now-<n>` inside the same
  `mkdtemp` folder, so `SANDBOX.parent / "template"` survives every test of the process.
- The CLI prints its JSON on stdout: `add` answers `{"ok": true, "data": {"id": ...}}`; a failure exits 1 with
  `{"ok": false, "error": ...}`. `init` and `add` read `Path.cwd()`, hence `contextlib.chdir`.
- `app.ports.runs.board.show(id, repo_dir=...)` reports a card blocked by an unfinished card as `blocked`, a card set
  `--status done` as `done`, every other seeded card as `todo`.
- `fake_edges` gives the app `edges.clock`, so `fakes.clock` is the `clock` `_runs` (`unlit/bootstrap/app.py:674-758`)
  builds every service with.

---

### Task 1: The sandbox repository — `git`, `a_repository`, the profiles, the conftest's git environment

**Files:**
- Modify: `tests/modules/runs/application/conftest.py` (whole file, 9 lines)
- Create: `tests/modules/runs/application/wired.py`
- Create: `tests/modules/runs/application/test_wired.py`

**Interfaces:**
- Consumes: `REPO`, `SANDBOX`, `fresh_sandbox` from `tests/fakes/edges.py`.
- Produces (in `tests.modules.runs.application.wired`): `SILENT_PROFILE: str = ""`,
  `VERIFIED_PROFILE: str = '[verify]\ncommands = ["true"]\n'`, `TEMPLATE: Path`,
  `git(repository: Path, *args: str) -> str`,
  `a_repository(branches: Mapping[str, Sequence[str]] | None = None, profile: str | None = SILENT_PROFILE, *, cut_from: Mapping[str, str] | None = None) -> Path`
  (answers `REPO`).

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/test_wired.py` with exactly this content:

```python
"""The runs rig: a sandbox repository from one template, cards on the real board, runs in the real store, the edges
scripted, and the services built as `bootstrap/` builds them."""
import subprocess

import pytest

from tests.fakes.edges import fresh_sandbox
from tests.modules.runs.application.wired import SILENT_PROFILE, a_repository, git


def test_a_repository_is_one_commit_on_main_with_the_profile_given():
    root = a_repository()
    made = (
        git(root, "log", "--format=%s", "main").split(),
        (root / "unlit.toml").read_text(encoding="utf-8"),
        git(root, "branch", "--show-current").strip(),
        git(root, "status", "--porcelain"),
    )
    fresh_sandbox()
    bare = a_repository(profile=None)

    assert (made, git(bare, "log", "--format=%s", "main").split(), (bare / "unlit.toml").exists()) == (
        (["profile", "first"], SILENT_PROFILE, "main", ""), ["first"], False,
    )


def test_git_reads_no_global_or_system_configuration():
    root = a_repository(profile=None)

    assert {line.split("\t")[0] for line in git(root, "config", "--show-origin", "--list").splitlines()} == {
        "file:.git/config",
    }


def test_a_repository_is_copied_from_one_template_per_process():
    first = git(a_repository(profile=None), "rev-parse", "main")
    fresh_sandbox()

    assert git(a_repository(profile=None), "rev-parse", "main") == first


def test_a_repository_cuts_each_branch_from_the_ref_it_names():
    root = a_repository(
        {"origin/m9/task-b": ["b1"], "m9/task-a": ["a1", "x=text"], "m9/task-c": ["c1"]},
        cut_from={"m9/task-c": "m9/task-a"},
    )

    assert (
        git(root, "rev-list", "--count", "main..m9/task-a").strip(),
        git(root, "rev-list", "--count", "m9/task-a..m9/task-c").strip(),
        git(root, "rev-list", "--count", "main..m9/task-c").strip(),
        git(root, "for-each-ref", "--format=%(refname)", "refs/remotes/").split(),
        git(root, "branch", "--list", "origin/*").strip(),
        git(root, "show", "m9/task-a:x"),
        git(root, "branch", "--show-current").strip(),
        git(root, "status", "--porcelain"),
    ) == ("2", "1", "3", ["refs/remotes/origin/m9/task-b"], "", "text", "main", "")


def test_a_cut_from_that_resolves_nowhere_is_a_git_error():
    with pytest.raises(subprocess.CalledProcessError):
        a_repository({"m9/task-c": ["c1"]}, cut_from={"m9/task-c": "gone"})


def test_two_branches_writing_one_path_conflict_when_merged():
    root = a_repository({"l": ["x=left"], "r": ["x=right"]})
    git(root, "checkout", "-q", "l")

    with pytest.raises(subprocess.CalledProcessError):
        git(root, "merge", "--no-edit", "r")
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: an error while collecting: `ModuleNotFoundError: No module named 'tests.modules.runs.application.wired'`.

- [ ] **Step 3: Write `wired.py`, its repository part**

Create `tests/modules/runs/application/wired.py` with exactly this content:

```python
"""The runs module's rig: the program as `bootstrap/` wires it, over the edge fakes, with real `git` in a sandbox
repository copied from one template per test process, and its starting state written through the real CLI and the
real run store."""
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from itertools import count
from pathlib import Path

from tests.fakes.edges import REPO, SANDBOX

SILENT_PROFILE = ""
"""An `unlit.toml` that sets nothing."""

VERIFIED_PROFILE = '[verify]\ncommands = ["true"]\n'
"""An `unlit.toml` whose one verify command is `true`."""

TEMPLATE: Path = SANDBOX.parent / "template"
"""The repository every `a_repository` copies, built once per test process beside `SANDBOX`."""

_FILES = count(1)


def git(repository: Path, *args: str) -> str:
    """Run `git -C <repository> <args>` as a child process and answer its stdout; a non-zero exit raises
    `subprocess.CalledProcessError`."""
    return subprocess.run(["git", "-C", str(repository), *args], check=True, capture_output=True, text=True).stdout


def a_repository(
    branches: Mapping[str, Sequence[str]] | None = None,
    profile: str | None = SILENT_PROFILE,
    *,
    cut_from: Mapping[str, str] | None = None,
) -> Path:
    """`REPO`, copied from `TEMPLATE` (`main` with one commit `first` and a `.gitignore` holding `.claude/`), left clean
    on `main`.

    `profile`, when not `None`, is committed on `main` as `unlit.toml`. Each branch of `branches`, in order, is cut from
    `cut_from.get(name, "main")` and gets one commit per message: `<path>=<text>` writes `text` as the whole of `path`,
    any other message adds a file no other commit adds. A name `origin/<rest>` is made as `refs/remotes/origin/<rest>`.
    `REPO` already existing raises `FileExistsError`; a `git` failure, a `cut_from` that resolves to nothing among them,
    raises `subprocess.CalledProcessError`.
    """
    shutil.copytree(_template(), REPO)
    if profile is not None:
        (REPO / "unlit.toml").write_text(profile, encoding="utf-8")
        git(REPO, "add", "unlit.toml")
        git(REPO, "commit", "-q", "-m", "profile")
    for name, messages in (branches or {}).items():
        _branch(name, (cut_from or {}).get(name, "main"), messages)
    git(REPO, "checkout", "-q", "main")
    return REPO


def _template() -> Path:
    if not TEMPLATE.exists():
        building = TEMPLATE.with_name(f"{TEMPLATE.name}-building")
        shutil.rmtree(building, ignore_errors=True)
        building.mkdir()
        git(building, "init", "-q", "-b", "main")
        git(building, "config", "user.email", "tester@example.invalid")
        git(building, "config", "user.name", "Tester")
        (building / ".gitignore").write_text(".claude/\n", encoding="utf-8")
        git(building, "add", "--all")
        git(building, "commit", "-q", "-m", "first")
        building.rename(TEMPLATE)
    return TEMPLATE


def _branch(name: str, base: str, messages: Sequence[str]) -> None:
    remote = name.startswith("origin/")
    if remote:
        git(REPO, "checkout", "-q", "--detach", base)
    else:
        git(REPO, "checkout", "-q", "-b", name, base)
    for message in messages:
        path, written, text = message.partition("=")
        target = REPO / path if written else REPO / f"commit-{next(_FILES)}.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text if written else f"{message}\n", encoding="utf-8")
        git(REPO, "add", "--all")
        git(REPO, "commit", "-q", "-m", message)
    if remote:
        git(REPO, "update-ref", f"refs/remotes/{name}", "HEAD")
```

- [ ] **Step 4: Run the tests: all but one pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: `1 failed, 5 passed`; the failure is `test_git_reads_no_global_or_system_configuration`, its set holding a
`file:<your home>/.config/git/config` (or `file:/etc/gitconfig`) entry beside `file:.git/config`. (On a machine with
no global or system git config this test passes already; the change of Step 5 is still required.)

- [ ] **Step 5: Point `git` at no global or system configuration in the runs conftest**

Replace the whole of `tests/modules/runs/application/conftest.py` with:

```python
"""Every test of `runs`' integration tier starts in an empty sandbox, with `git` reading no global or system
configuration (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`)."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    fresh_sandbox()
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py tests/modules/runs/application/test_wired_card.py`
Expected: `7 passed` (the six new tests and the untouched `test_wired_card.py`).

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/application/conftest.py tests/modules/runs/application/wired.py tests/modules/runs/application/test_wired.py
git commit -m "tests(runs): a sandbox repository copied from one template per process" -m "a_repository builds REPO from a template made once per test process beside SANDBOX: main with one
commit, a .gitignore holding .claude/, the profile committed when given, and each branch cut from the
ref cut_from names (origin/<name> as a remote-tracking ref; <path>=<text> commits write one path, so
two branches can conflict). The runs conftest sets GIT_CONFIG_GLOBAL=/dev/null and
GIT_CONFIG_NOSYSTEM=1 for every runs integration test.

Where the code and the plan disagree (the code wins):
5. a_repository gains cut_from: the plan's branches mapping cannot express a stacked chain or a
   fetched base.

Dropped: none" -m "Plan-Hash: <## plan_hash of your brief>"
```

---

### Task 2: `CardSeed`, `RunSeed`, `wired`, `Wired` and its reads, `controller`

**Files:**
- Modify: `tests/modules/runs/application/wired.py` (the import block; append the seeds, `Wired`, `wired`,
  `controller` and their helpers)
- Modify: `tests/modules/runs/application/test_wired.py` (the import block; append six tests)

**Interfaces:**
- Consumes: Task 1's `a_repository`, `REPO`; `fake_edges`, `wired_app`, `FakeEdges`, `NOW` of `tests/fakes/edges.py`;
  `FakeCommandRunner(answers, *, passing, directories)`, `FakeProbeRunner(answers)`, `FakeProcessLauncher(*, agent)`,
  `ScriptedAgent(plays)`, `Play`; `app.ports.runs` (`RunsPorts` of `unlit/bootstrap/ports.py:143-155`).
- Produces: `CardSeed(title: str, parent: str | None = None, blocked_by: Sequence[str] = (), status: str | None = None)`
  (frozen); `RunSeed(run: Run)` (frozen); `Wired` (frozen) with fields `runs: RunsController`, `app: App`,
  `fakes: FakeEdges`, `agent: ScriptedAgent`, `repository: Path`, `ids: Mapping[str, str]` and methods
  `statuses() -> dict[str, str]`, `posts() -> dict[str, list[str]]`, `run(run_id: str) -> Run | None`;
  `wired(cards=(), plays=None, commands=(), now=NOW, probes=None, recorded=(), repository=None, directories=()) -> Wired`;
  `controller(**given: Any) -> RunsController`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/test_wired.py`, replace the import block (from `import subprocess` down to the
blank lines before `def test_a_repository_is_one_commit_on_main_with_the_profile_given`) with:

```python
import subprocess
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import REPO, SANDBOX, fresh_sandbox
from tests.fakes.scripted_agent import Passes
from tests.modules.runs.application.wired import (
    SILENT_PROFILE,
    CardSeed,
    RunSeed,
    a_repository,
    git,
    wired,
)
from tests.modules.runs.builders import a_run, a_story_run, a_subtask_run
```

and append at the end of the file:

```python
def test_wired_adds_each_card_seed_through_the_real_board():
    w = wired(cards=[
        CardSeed("M"),
        CardSeed("S", parent="M"),
        CardSeed("A", parent="S"),
        CardSeed("B", parent="S", blocked_by=["A"]),
        CardSeed("D", parent="S", status="done"),
    ])
    tree = w.app.ports.runs.board.tree(w.ids["M"], repo_dir=w.repository)

    assert (
        w.statuses(),
        sorted(w.ids),
        [child.title for child in tree.children],
        [child.title for child in tree.children[0].children],
        w.app.ports.runs.board.show(w.ids["B"], repo_dir=w.repository).blocked_by,
    ) == (
        {"M": "todo", "S": "todo", "A": "todo", "B": "blocked", "D": "done"},
        ["A", "B", "D", "M", "S"],
        ["S"],
        ["A", "B", "D"],
        [w.ids["A"]],
    )


@pytest.mark.parametrize("cards, named", [
    pytest.param([CardSeed("C", parent="nope")], "'nope'", id="a parent no earlier seed has"),
    pytest.param([CardSeed("A"), CardSeed("C", blocked_by=["nope"])], "'nope'", id="a blocker no earlier seed has"),
    pytest.param([CardSeed("A"), CardSeed("A")], "'A'", id="a title used twice"),
])
def test_a_card_seed_naming_no_earlier_seed_is_refused(cards, named):
    with pytest.raises(ValueError, match=named):
        wired(cards=cards)


def test_a_run_seed_reads_back_through_the_real_store():
    a_repository()
    run = a_run([a_story_run("s1", [a_subtask_run("t1")])]).model_copy(update={"repo_dir": REPO})

    recorded = wired(recorded=[RunSeed(run)]).run(run.id)

    assert recorded is not None
    assert (
        recorded.id, recorded.status, [story.card_id for story in recorded.stories],
        [subtask.card_id for subtask in recorded.stories[0].subtasks],
    ) == (run.id, "escalated", ["s1"], ["t1"])


def test_a_run_the_store_never_recorded_reads_as_none():
    assert wired().run("20261006T120000Z-eee43099") is None


def test_posts_read_each_cards_comments():
    w = wired(cards=[CardSeed("M"), CardSeed("C", parent="M")])
    w.app.ports.runs.board.comment_add(w.ids["C"], "hello", repo_dir=w.repository)

    assert w.posts() == {"M": [], "C": ["hello"]}


def test_wired_scripts_the_edges_it_is_given():
    later = datetime(2026, 3, 1, tzinfo=UTC)
    plays = {"implement": [Passes()]}

    w = wired(
        plays=plays, commands=[(["probe-me"], RuntimeError("scripted"))], now=later, probes={"bwrap": 0},
        directories=[str(SANDBOX / "wt")],
    )

    with pytest.raises(RuntimeError, match="scripted"):
        w.fakes.commands.run(["probe-me"], str(w.repository), None)
    assert (
        w.fakes.clock.now(),
        w.fakes.probes.run(["bwrap", "--version"]),
        w.fakes.commands.run(["true"], str(w.repository), None).exit_code,
        w.fakes.commands.is_directory(str(SANDBOX / "wt")),
        w.fakes.launcher.agent is w.agent,
        w.agent.plays,
        w.repository,
    ) == (later, 0, 0, True, True, plays, REPO)


```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: an error while collecting: `ImportError: cannot import name 'CardSeed' from 'tests.modules.runs.application.wired'`.

- [ ] **Step 3: Write the seeds, `Wired`, `wired` and `controller`**

In `tests/modules/runs/application/wired.py`, replace the import block (from `import shutil` down to the blank lines
before `SILENT_PROFILE = ""`) with:

```python
import contextlib
import json
import shutil
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from tests.fakes.edges import NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import Play, ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.domain.models import Run
```

then insert, directly after the end of `_branch` (the last function of Task 1), with two blank lines before each
top-level definition:

```python
@dataclass(frozen=True)
class CardSeed:
    """A card `wired` adds to the board: `parent` and `blocked_by` name the titles of earlier seeds of the same call;
    `status`, when given, is set after the card is added."""

    title: str
    parent: str | None = None
    blocked_by: Sequence[str] = ()
    status: str | None = None


@dataclass(frozen=True)
class RunSeed:
    """A run `wired` records in the real store, with its stories and their subtasks."""

    run: Run


@dataclass(frozen=True)
class Wired:
    """The wired program of one test: `runs` is `app.runs`, `agent` the very agent the launcher plays, `ids` each
    seeded title's card id. The reads go through the real board and store; each builder makes new service objects
    over `app.ports.runs` and `fakes.clock`, as `bootstrap/` builds them."""

    runs: RunsController
    app: App
    fakes: FakeEdges
    agent: ScriptedAgent
    repository: Path
    ids: Mapping[str, str]

    def statuses(self) -> dict[str, str]:
        """Each seeded title with its card's status as the board shows it now."""
        board = self.app.ports.runs.board
        return {title: board.show(card, repo_dir=self.repository).status for title, card in self.ids.items()}

    def posts(self) -> dict[str, list[str]]:
        """Each seeded title with the bodies of its card's comments, oldest first."""
        board = self.app.ports.runs.board
        return {
            title: [comment.body for comment in board.comment_list(card, repo_dir=self.repository)]
            for title, card in self.ids.items()
        }

    def run(self, run_id: str) -> Run | None:
        """The run `run_id` as the store recorded it for this repository, or `None`."""
        records = self.app.ports.runs.records
        records.locate(self.repository)
        return records.load_run(run_id)


def wired(
    cards: Sequence[CardSeed] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Iterable[tuple[Sequence[str], object]] = (),
    now: datetime = NOW,
    probes: Mapping[str, int | BaseException] | None = None,
    recorded: Sequence[RunSeed] = (),
    repository: Path | None = None,
    directories: Iterable[str] = (),
) -> Wired:
    """The program over new edge fakes and real `git` in `repository` (`REPO`, made by `a_repository()` when missing,
    when none is given), with `cards` added to the board and `recorded` in the store.

    The agent plays `plays`; the command runner answers `commands`, then passes `["true"]`, and holds `directories`;
    the probe runner answers `probes`; the clock reads `now`. A seed naming no earlier seed, or a title used twice,
    raises `ValueError` before its CLI call; a CLI call that fails raises `AssertionError` with its output; a store
    refusal propagates.
    """
    root = repository if repository is not None else REPO if REPO.exists() else a_repository()
    agent = ScriptedAgent(plays)
    fakes = fake_edges(
        now=now,
        real_git=True,
        launcher=FakeProcessLauncher(agent=agent),
        commands=FakeCommandRunner(commands, passing=[["true"]], directories=directories),
        probes=FakeProbeRunner(dict(probes or {})),
    )
    app = wired_app(fakes)
    ids = _seeded(app, root, cards)
    _recorded(app, root, recorded)
    return Wired(app.runs, app, fakes, agent, root, ids)


def controller(**given: Any) -> RunsController:
    """The runs controller of `wired(**given)`."""
    return wired(**given).runs


def _seeded(app: App, root: Path, cards: Sequence[CardSeed]) -> dict[str, str]:
    ids: dict[str, str] = {}
    if not cards:
        return ids
    with contextlib.chdir(root):
        _invoked(app, "init")
        for seed in cards:
            _check(seed, ids)
            args = ["add", "--title", seed.title]
            if seed.parent is not None:
                args += ["--parent", ids[seed.parent]]
            for blocker in seed.blocked_by:
                args += ["--blocked-by", ids[blocker]]
            ids[seed.title] = json.loads(_invoked(app, *args))["data"]["id"]
            if seed.status is not None:
                _invoked(app, "update", ids[seed.title], "--status", seed.status)
    return ids


def _check(seed: CardSeed, ids: Mapping[str, str]) -> None:
    if seed.title in ids:
        raise ValueError(f"card seed title {seed.title!r} is used twice")
    named = [*([seed.parent] if seed.parent is not None else []), *seed.blocked_by]
    for title in named:
        if title not in ids:
            raise ValueError(f"card seed {seed.title!r} names {title!r}, which no earlier seed has")


def _invoked(app: App, *args: str) -> str:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    if result.exit_code != 0:
        raise AssertionError(f"unlit {' '.join(args)} exited {result.exit_code}: {result.output}")
    return result.stdout


def _recorded(app: App, root: Path, recorded: Sequence[RunSeed]) -> None:
    if not recorded:
        return
    records = app.ports.runs.records
    records.locate(root)
    for seed in recorded:
        with records.hold(seed.run.id, ()):
            records.record_run(seed.run)
            for story in seed.run.stories:
                records.record_story(story)
                for subtask in story.subtasks:
                    records.record_subtask(story.card_id, subtask)
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: `14 passed`.

- [ ] **Step 5: See the reads fail for the right reason (recipe step 4)**

One at a time, change an expected value and run the test, then put it back:
- in `test_wired_adds_each_card_seed_through_the_real_board`, `"B": "blocked"` to `"B": "todo"`: the failure shows the
  board's `blocked`;
- in `test_posts_read_each_cards_comments`, `["hello"]` to `[]`: the failure shows `['hello']`;
- in `test_a_run_seed_reads_back_through_the_real_store`, `"escalated"` to `"done"`: the failure shows `escalated`.

Run each with `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py -k <test name>`.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/wired.py tests/modules/runs/application/test_wired.py
git commit -m "tests(runs): wired seeds cards through the real CLI and runs through the real store" -m "wired(...) builds the program over new edge fakes and real git, adds each CardSeed with unlit init/add/update
(a seed naming no earlier seed, or a repeated title, is a ValueError), and records each RunSeed. Wired
reads the board's statuses and comments through app.ports.runs.board, and a run through the store.

Where the code and the plan disagree (the code wins):
1. Cards are seeded through the CLI (CliRunner, contextlib.chdir to the repository), not app.board:
   xarch refuses a board contract import in a runs test.
2. statuses() and posts() read app.ports.runs.board (show, comment_list), for the same reason.
3. CommandResult is not importable in a runs test: wired(commands=...) takes
   Iterable[tuple[Sequence[str], object]] and hands it to FakeCommandRunner as it is.
6. wired gains directories=, the worktree paths CommandRunner.is_directory answers.
7. runs(), timeline(kept), resumes() and flags() are left to their first consumer; run(run_id) reads
   one run through RunRecords.load_run after locate.
10. A RunSeed is recorded inside records.hold(run.id, ()): the real store refuses record_run outside a
    hold (NoRunOpenError).

Dropped: none" -m "Plan-Hash: <## plan_hash of your brief>"
```

---

### Task 3: The service builders of `Wired`

**Files:**
- Modify: `tests/modules/runs/application/wired.py` (the import block; insert sixteen methods into `Wired`)
- Modify: `tests/modules/runs/application/test_wired.py` (the import block; append one test)

**Interfaces:**
- Consumes: Task 2's `Wired`, `wired`; `app.ports.runs` and `fakes.clock`; `bootstrap/app.py::_runs` (lines 674-758)
  as the reference for each class, argument and order.
- Produces (methods of `Wired`, each building new service objects over the same ports):
  `drivers(run: Run) -> SubtaskDriveService`, `supervisors(run: Run, poster: RunCommentService) -> SuperviseService`,
  `integrations(run: Run) -> IntegrationService`, `preflights() -> StoryPreflightService`,
  `milestone_preflights() -> MilestonePreflightService`, `board_preflights() -> BoardPreflightService`,
  `card_preflights() -> CardPreflightService`, `engine() -> MilestoneEngineService`,
  `milestone_runs() -> MilestoneRunService`, `board_runs() -> BoardRunService`, `card_runs() -> CardRunService`,
  `task_resumes() -> TaskResumeService`, `detach_boards() -> DetachBoardService`, `hand_offs() -> HandOffService`,
  `detach_runs() -> DetachRunService`; private `_comments() -> CommentOutboxService`. Not `resumes()` or `flags()`
  (spec section 3, item 7).

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/test_wired.py`, replace the import block (from `import subprocess` down to the
blank lines before the first test) with:

```python
import subprocess
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import REPO, SANDBOX, fresh_sandbox
from tests.fakes.scripted_agent import Passes
from tests.modules.runs.application.wired import (
    SILENT_PROFILE,
    CardSeed,
    RunSeed,
    a_repository,
    git,
    wired,
)
from tests.modules.runs.builders import a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
```

and append at the end of the file:

```python
def test_every_service_builder_builds_over_the_apps_ports():
    w = wired()
    run = a_run().model_copy(update={"repo_dir": w.repository})
    ports = w.app.ports.runs
    poster = RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, run.id, "token",
    )

    built = {
        "drivers": w.drivers(run),
        "supervisors": w.supervisors(run, poster),
        "integrations": w.integrations(run),
        "preflights": w.preflights(),
        "milestone_preflights": w.milestone_preflights(),
        "board_preflights": w.board_preflights(),
        "card_preflights": w.card_preflights(),
        "engine": w.engine(),
        "milestone_runs": w.milestone_runs(),
        "board_runs": w.board_runs(),
        "card_runs": w.card_runs(),
        "task_resumes": w.task_resumes(),
        "detach_boards": w.detach_boards(),
        "hand_offs": w.hand_offs(),
        "detach_runs": w.detach_runs(),
    }

    assert {name: type(service) for name, service in built.items()} == {
        "drivers": SubtaskDriveService,
        "supervisors": SuperviseService,
        "integrations": IntegrationService,
        "preflights": StoryPreflightService,
        "milestone_preflights": MilestonePreflightService,
        "board_preflights": BoardPreflightService,
        "card_preflights": CardPreflightService,
        "engine": MilestoneEngineService,
        "milestone_runs": MilestoneRunService,
        "board_runs": BoardRunService,
        "card_runs": CardRunService,
        "task_resumes": TaskResumeService,
        "detach_boards": DetachBoardService,
        "hand_offs": HandOffService,
        "detach_runs": DetachRunService,
    }
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py -k every_service_builder`
Expected: FAIL with `AttributeError: 'Wired' object has no attribute 'drivers'`.

- [ ] **Step 3: Write the builders**

In `tests/modules/runs/application/wired.py`, replace the import block (from `import contextlib` down to the blank
lines before `SILENT_PROFILE = ""`) with:

```python
import contextlib
import json
import shutil
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from itertools import count
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from tests.fakes.edges import NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import Play, ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.models import Run
```

then insert these methods into `class Wired`, directly after its `run` method (still inside the class, before
`def wired(`), with one blank line between methods:

```python
    def drivers(self, run: Run) -> SubtaskDriveService:
        return SubtaskDriveService(self.app.ports.runs.walker(run))

    def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
        ports = self.app.ports.runs
        bases = BasesService(ports.steps, ports.walker(run), ports.records)
        lane = LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), self.drivers(run),
            StoryRecorderService, poster,
        )
        return SuperviseService(ports.graph, lane)

    def integrations(self, run: Run) -> IntegrationService:
        ports = self.app.ports.runs
        return IntegrationService(ports.steps, ports.walker(run), ports.records)

    def preflights(self) -> StoryPreflightService:
        ports = self.app.ports.runs
        return StoryPreflightService(
            ports.records, ports.board, self.fakes.clock, RepositoryUpkeepService(ports.steps),
            StoryCensusService(ports.steps),
        )

    def milestone_preflights(self) -> MilestonePreflightService:
        ports = self.app.ports.runs
        return MilestonePreflightService(
            ports.records, ports.board, self.fakes.clock, MilestoneResumeService(ports.records),
            RepositoryUpkeepService(ports.steps), StoryCensusService(ports.steps),
        )

    def board_preflights(self) -> BoardPreflightService:
        ports = self.app.ports.runs
        return BoardPreflightService(ports.records, ports.board, ports.steps, self.fakes.clock)

    def card_preflights(self) -> CardPreflightService:
        ports = self.app.ports.runs
        return CardPreflightService(ports.records, ports.board, self.fakes.clock, CardBranchService(ports.steps))

    def engine(self) -> MilestoneEngineService:
        ports = self.app.ports.runs
        comments = self._comments()
        return MilestoneEngineService(
            ports.records, PlanRecordService(ports.records), RepositoryUpkeepService(ports.steps),
            MilestoneResumeService(ports.records), comments, partial(RunCommentService, comments, self.fakes.clock),
            self.supervisors, self.integrations, self.fakes.clock, ports.steps.workflow_digests,
        )

    def milestone_runs(self) -> MilestoneRunService:
        return MilestoneRunService(self.milestone_preflights(), self.engine())

    def board_runs(self) -> BoardRunService:
        return BoardRunService(self.board_preflights(), self.milestone_runs().run_async, self.app.ports.runs.graph)

    def card_runs(self) -> CardRunService:
        ports = self.app.ports.runs
        return CardRunService(self.card_preflights(), ports.records, self.drivers, self._comments(), self.fakes.clock)

    def task_resumes(self) -> TaskResumeService:
        ports = self.app.ports.runs
        return TaskResumeService(
            ports.records, ports.board, self.drivers, self._comments(), self.fakes.clock, ports.steps.workflow_digests,
        )

    def detach_boards(self) -> DetachBoardService:
        return DetachBoardService(
            self.board_preflights(), self.board_runs(), self.app.ports.runs.detacher, self.fakes.clock,
        )

    def hand_offs(self) -> HandOffService:
        ports = self.app.ports.runs
        return HandOffService(ports.records, ports.detacher)

    def detach_runs(self) -> DetachRunService:
        ports = self.app.ports.runs
        return DetachRunService(
            self.card_runs(), self.card_preflights(), self.preflights(), self.milestone_preflights(), self.engine(),
            ports.records, ports.detacher, self.hand_offs(),
        )

    def _comments(self) -> CommentOutboxService:
        ports = self.app.ports.runs
        return CommentOutboxService(ports.outbox, ports.board, self.fakes.clock)


```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: `15 passed`.

- [ ] **Step 5: Check each builder against `_runs`**

Open `unlit/bootstrap/app.py:674-758` beside the builders and compare, one by one: the class, the arguments, their
order. The test above proves only the class and that nothing raises; the arguments are proved by the cards that
migrate each service's test file. Any difference is fixed in `wired.py`, never in `app.py`.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/wired.py tests/modules/runs/application/test_wired.py
git commit -m "tests(runs): Wired builds each runs service as bootstrap builds it" -m "drivers, supervisors, integrations, the four preflights, engine, milestone_runs, board_runs, card_runs,
task_resumes, detach_boards, hand_offs and detach_runs are built from app.ports.runs and the fake clock,
with the classes, arguments and order of bootstrap/app.py _runs.

Where the code and the plan disagree (the code wins):
7. resumes() and flags() need the workflow's agent phases (describe_workflows), which a runs test
   cannot import; their first consumer adds them.

Dropped: none" -m "Plan-Hash: <## plan_hash of your brief>"
```

---

### Task 4: `test_wired_card.py` over `wired`

**Files:**
- Modify: `tests/modules/runs/application/test_wired_card.py` (whole file)

**Interfaces:**
- Consumes: `wired`, `CardSeed`, `a_repository`, `VERIFIED_PROFILE` (Tasks 1, 2); `Wired.runs`, `Wired.ids`,
  `Wired.repository`, `Wired.statuses()`.
- Produces: nothing new.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/test_wired_card.py > /tmp/rc52-card-before.txt`

- [ ] **Step 2: Rewrite the test over `wired`**

Replace the whole of `tests/modules/runs/application/test_wired_card.py` with:

```python
"""One card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness` and `board`
code, wired by `bootstrap/`, over the edge fakes, with real `git` in a sandbox repository."""
from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import VERIFIED_PROFILE, CardSeed, a_repository, wired
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun

WORKTREE = REPO / ".claude/worktrees/t/task-c-00000000"


def test_a_card_runs_to_done_through_the_real_workflow_store_and_board() -> None:
    w = wired(
        cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")],
        repository=a_repository(profile=VERIFIED_PROFILE),
        directories=[str(WORKTREE)],
    )

    settled = w.runs.settle(
        SettleRun(w.repository, card=w.ids["C"], branch_prefix="t", base_branch="main", isolation="none"),
    )
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunCard(w.ids["C"], "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))

    assert isinstance(result, RunReported), result
    assert (result.report["status"], w.statuses()["C"]) == ("done", "done"), f"{result.report}"
```

The local helpers `_git`, `_repository` and `_added`, `GIT_ENV`, the `monkeypatch` parameter and the imports of
`json`, `subprocess`, `typer.testing`, `App` and the edge fakes are gone: `a_repository`, `wired` and the conftest
do their work.

- [ ] **Step 3: See it fail for the right reason (recipe step 4)**

Change `("done", "done")` to `("done", "todo")`, run
`timeout 300 uv run pytest -q tests/modules/runs/application/test_wired_card.py`, and read the failure: it shows
`('done', 'done')`, the board's real status. Put `("done", "done")` back.

- [ ] **Step 4: Run it to see it pass, timed**

Run: `timeout 300 uv run pytest -q --durations=3 tests/modules/runs/application/test_wired_card.py`
Expected: `1 passed`. Note its time for the report (about 0.9 s with the temp folder on disk while planning).

- [ ] **Step 5: Check the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/test_wired_card.py > /tmp/rc52-card-after.txt; diff /tmp/rc52-card-before.txt /tmp/rc52-card-after.txt`
Expected: no difference but pytest's timing in the summary line.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/test_wired_card.py
git commit -m "tests(runs): the wired card run is a call of wired" -m "test_a_card_runs_to_done_through_the_real_workflow_store_and_board keeps its path, name and id; its
repository, board seeds and edge fakes now come from a_repository(profile=VERIFIED_PROFILE) and wired(...).

Where the code and the plan disagree (the code wins):
4. test_wired_card.py stays a test file: its helpers moved into wired.py, the test is rewritten over
   wired(...).

Time: <seconds> s (pytest --durations); the cost is the run store's SQLite commits, not git.

Dropped: none" -m "Plan-Hash: <## plan_hash of your brief>"
```

---

### Task 5: `services/test_card_branch_service.py` over real `git` (the migration recipe)

**Files:**
- Modify: `tests/modules/runs/application/services/test_card_branch_service.py` (whole file)

**Interfaces:**
- Consumes: `wired(repository=...)`, `a_repository(branches, cut_from=...)`, `git` (Tasks 1, 2);
  `app.ports.runs.steps` (`WorkflowControllerSteps`, the real `WorkflowSteps`); `CardBranchService.refuse_misfit(root,
  *, branch, base_branch, worktree)`; `holds_other_work`, `lacks_base` of
  `unlit/modules/runs/application/logic/card_branch.py`.
- Produces: nothing new.

Why each row reaches its path over real `git` (`unlit/modules/runs/application/services/card_branch_service.py`):
`refuse_misfit` returns when `refs/heads/<CARD>` does not resolve, or when neither the base nor `origin/<base>`
does. Otherwise it lists `for-each-ref --merged refs/heads/<CARD> --no-merged <base> [--no-merged origin/<base>]
refs/heads/`; stack branches other than the card and the base in that list are "under" it and give
`holds_other_work`, naming the one with the fewest `rev-list --count <name>..<CARD>` commits. Else, when the base is a
stack branch and `merge-base --is-ancestor <origin/base or base> <CARD>` fails, `lacks_base`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_card_branch_service.py > /tmp/rc52-branch-before.txt`
Expected: eight test ids: seven `test_refuse_misfit[...]` and `test_a_git_that_cannot_list_the_branches_is_an_error`
(plus pytest's summary line).

- [ ] **Step 2: Rewrite the file over real `git`**

Replace the whole of `tests/modules/runs/application/services/test_card_branch_service.py` with:

```python
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import a_repository, git, wired
from unlit.modules.runs.application.logic.card_branch import holds_other_work, lacks_base
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.domain.errors import CardBranchError, WorkflowStepError

ROOT = REPO
WORKTREE = REPO / ".claude/worktrees/m9/task-c"
CARD = "m9/task-c"
A, B = "m9/task-a", "m9/task-b"


def checked(base: str = "main") -> str | None:
    service = CardBranchService(wired(repository=ROOT).app.ports.runs.steps)
    try:
        service.refuse_misfit(ROOT, branch=CARD, base_branch=base, worktree=WORKTREE)
    except CardBranchError as error:
        return str(error)
    return None


@pytest.mark.parametrize("branches, cut_from, base, refusal", [
    pytest.param({}, {}, "main", None, id="no branch yet"),
    pytest.param({CARD: ["c1"]}, {}, "gone", None, id="a base that resolves nowhere is left to the run"),
    pytest.param({CARD: ["c1"]}, {}, "main", None, id="only its own commits on a base that may have moved"),
    pytest.param(
        {A: ["a1"], B: ["b1", "b2"], CARD: []}, {B: A, CARD: B}, "main", holds_other_work(CARD, "main", B, [A, B]),
        id="stacked on two cards, run on main",
    ),
    pytest.param({B: ["b1"], CARD: ["c1"]}, {CARD: B}, B, None, id="stacked on its base"),
    pytest.param({B: ["b1"], CARD: ["c1"]}, {}, B, lacks_base(CARD, B, WORKTREE), id="a stack base it does not hold"),
    pytest.param(
        {f"origin/{B}": ["b1"], B: ["b2"], CARD: ["c1"]}, {B: f"origin/{B}", CARD: f"origin/{B}"}, B, None,
        id="a fetched base is what the branch is held against",
    ),
])
def test_refuse_misfit(branches, cut_from, base, refusal):
    a_repository(branches, cut_from=cut_from)

    assert checked(base) == refusal


def test_a_git_that_cannot_list_the_branches_is_an_error():
    a_repository({CARD: ["c1"]})
    text = SANDBOX / "blob.txt"
    text.write_text("not a commit\n", encoding="utf-8")
    git(REPO, "tag", "v", git(REPO, "hash-object", "-w", str(text)).strip())

    with pytest.raises(WorkflowStepError):
        checked("v")
```

The parametrisation carries the repository description (`branches`, `cut_from`), not a built repository: the
repository is made inside the test, after the autouse fixture emptied the sandbox. `FakeWorkflowSteps`, `listing`,
`count`, `ancestor`, `REF` and the old `a_repository` helper are gone; they only scripted the fake's argv.

- [ ] **Step 3: Run it to see it pass**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_card_branch_service.py`
Expected: `8 passed`, each test about 0.01 to 0.03 s.

- [ ] **Step 4: See each row fail for the right reason (recipe step 4)**

Create a scratch file `tests/modules/runs/application/services/test_zz_flipped.py` (deleted in Step 5) with:

```python
import pytest

from tests.modules.runs.application.services.test_card_branch_service import A, B, CARD, checked
from tests.modules.runs.application.wired import a_repository


@pytest.mark.parametrize("branches, cut_from, base, refusal", [
    pytest.param({}, {}, "main", "x", id="no branch yet"),
    pytest.param({CARD: ["c1"]}, {}, "gone", "x", id="a base that resolves nowhere is left to the run"),
    pytest.param({CARD: ["c1"]}, {}, "main", "x", id="only its own commits on a base that may have moved"),
    pytest.param({A: ["a1"], B: ["b1", "b2"], CARD: []}, {B: A, CARD: B}, "main", None, id="stacked on two cards, run on main"),
    pytest.param({B: ["b1"], CARD: ["c1"]}, {CARD: B}, B, "x", id="stacked on its base"),
    pytest.param({B: ["b1"], CARD: ["c1"]}, {}, B, None, id="a stack base it does not hold"),
    pytest.param(
        {f"origin/{B}": ["b1"], B: ["b2"], CARD: ["c1"]}, {B: f"origin/{B}", CARD: f"origin/{B}"}, B, "x",
        id="a fetched base is what the branch is held against",
    ),
    pytest.param({"cut": ["b1"], B: ["b2"], CARD: ["c1"]}, {B: "cut", CARD: "cut"}, B, None, id="the fetched row without origin"),
])
def test_flipped(branches, cut_from, base, refusal):
    a_repository(branches, cut_from=cut_from)

    assert checked(base) == refusal
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_zz_flipped.py 2>&1 | grep -E "^E  +AssertionError|failed"`
Expected: `8 failed`, and the failures show the real outcome each id names:
- `no branch yet`, `a base that resolves nowhere ...`, `only its own commits ...`, `stacked on its base`,
  `a fetched base ...`: `assert None == 'x'` (the service let the run through);
- `stacked on two cards, run on main`: the message `branch m9/task-c already holds the commits of m9/task-a,
  m9/task-b, ... --base-branch m9/task-b ...`;
- `a stack base it does not hold`: the message `branch m9/task-c already exists and does not hold base m9/task-b ...`;
- `the fetched row without origin` (the fetched row with `origin/m9/task-b` replaced by a local `cut` branch, so `B`
  and the card are cut from `main` plus `b1`): the `does not hold base m9/task-b` message. This proves the fetched row
  passes only because the service holds the branch against `origin/m9/task-b`.

For `test_a_git_that_cannot_list_the_branches_is_an_error`: in the test file, change `checked("v")` to
`checked("main")`, run `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_branch_service.py -k cannot_list`,
see `Failed: DID NOT RAISE <class '...WorkflowStepError'>`, and put `checked("v")` back. (With `v` a tag on a blob,
`for-each-ref --no-merged v` exits 129, "option `no-merged' must point to a commit", so `run_git` answers `None` and
the service raises `WorkflowStepError`; the real workflow answers `GitFailed` for it, checked while planning, so the
test is kept and nothing is dropped.)

- [ ] **Step 5: Delete the scratch file**

Run: `rm tests/modules/runs/application/services/test_zz_flipped.py && git status --short`
Expected: only `tests/modules/runs/application/services/test_card_branch_service.py` modified.

- [ ] **Step 6: Delete what nothing names (recipe step 7)**

Run: `grep -rlw FakeWorkflowSteps tests | wc -l`
Expected: a number above 0 (planning counted 17 files before this task, so 16 after): the fake keeps its users
(`services/story_rig.py` among them), so it, its port test and its `LEGACY_RUNS` entry stay. Delete nothing.

- [ ] **Step 7: Check the ids and the docs**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_card_branch_service.py > /tmp/rc52-branch-after.txt; diff /tmp/rc52-branch-before.txt /tmp/rc52-branch-after.txt`
Expected: no difference but pytest's timing in the summary line.

Run: `grep -rn "test_card_branch_service" docs/project/engine-test-map/; sed -n 1299,1301p docs/project/engine-deviations.md`
Expected: no test-map row; the deviation names `test_card_branch_service.py::test_refuse_misfit`, a name kept, so it
stays true and is not edited.

- [ ] **Step 8: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/test_card_branch_service.py
git commit -m "tests(runs): test_card_branch_service runs the real workflow steps and real git" -m "CardBranchService runs over app.ports.runs.steps of wired(repository=...), in a sandbox repository each row
describes with a_repository(branches, cut_from=...). Every row was seen failing with its outcome flipped;
the fetched row turns into lacks_base without origin/m9/task-b. The git that cannot list the branches is
a tag on a blob: for-each-ref --no-merged exits 129.

Where the code and the plan disagree (the code wins):
5. a_repository's cut_from expresses the stacked chain and the fetched base.
8. services/board_seeds.py is not rewritten: nineteen unmigrated files still seed FakeBoardPort with it.
9. Nothing is deleted: FakeWorkflowSteps still has other users (story_rig among them).

Time: <the file's average> s per test.

Dropped: none" -m "Plan-Hash: <## plan_hash of your brief>"
```

---

### Task 6: Gates and the time report

**Files:** none changed.

- [ ] **Step 1: Time the three files**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/test_wired.py tests/modules/runs/application/test_wired_card.py tests/modules/runs/application/services/test_card_branch_service.py`
Expected: `24 passed`. Write down each test over 1 s (planning saw only `test_a_card_runs_to_done_...`, about 0.9 s,
below 1 s), and `test_card_branch_service.py`'s average (planning saw about 0.02 s, well under 150 ms). Where the time
goes: the wired card's run store SQLite commits on a disk temp folder (`TMPDIR`), not `git`; a repository build is
one folder copy plus about 2 `git` processes per commit.

- [ ] **Step 2: The three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes (planning: 16071 passed in 174 s, inside the 300 s budget), `All checks passed!`,
`OK: no violations`.

- [ ] **Step 3: Report**

The report lists: the five commits; the deviations of spec section 3 (items 1 to 9) and of this plan (items 10 to 12);
`Dropped: none`; the times of Step 1; and that the sandbox stays where `tempfile.mkdtemp()` puts it (moving it to RAM
is out of scope).

---

## Self-review (done while planning)

1. **Spec coverage.** 4.1 `a_repository`, `git`, the profiles, the template: Task 1. 4.2 seeds: Task 2 (with
   deviation 10). 4.3 `wired`: Task 2. 4.4 `Wired`, reads: Task 2; builders: Task 3. 4.5 `controller`: Task 2. 4.6
   conftest: Task 1. 4.7: Task 4. 4.8: Task 5, every row id of its table, the blob tag, the fetched row's flip. 5,
   every test of the table: Tasks 1 to 5 (names exact). 6, error paths: `ValueError` (Task 2,
   `test_a_card_seed_naming_no_earlier_seed_is_refused`), `AssertionError` of a failing CLI call (written in
   `_invoked`; reached by no test of this card, as a valid seed never fails), `CalledProcessError` (Task 1), the
   unscripted argv (`FakeCommandRunner`, unchanged), the wired run's assert message (Task 4). 7, speed: Task 6. 8, out
   of scope: Global Constraints. 9, the suggested tasks: Tasks 1 to 6.
2. **Placeholders.** None in code; `<## plan_hash of your brief>` and `<seconds>` in commit messages are values the
   engineer reads at run time.
3. **Type consistency.** `a_repository(branches, profile, *, cut_from)`, `wired(..., repository, directories)`,
   `Wired.ids/statuses/posts/run`, the builder names: the same in every task, and checked by running each stage.
4. **Review Focus.** Five lines, each with its test in its owning task.
<!-- task-pipeline: validated -->
