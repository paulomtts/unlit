# RC.31 tests(workflow): `wired.py` and `check_flows` run the real code

Card `8ef7ec69`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 31, and "The
migration recipe". The first card of Story F: it gives the workflow tests the real app over the edge fakes, and moves the
first file onto it.

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited below as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P (line)**.

## 1. Goal

After this card:

1. `tests/modules/workflow/application/wired.py` exists and gives a workflow test the real `WorkflowController`, built by
   `bootstrap/` over the edge fakes, from a starting state given as keywords (D §5.3 lines 398-401; P Story F
   "Interfaces", line 629 onward).
2. `tests/modules/workflow/application/conftest.py` exists and empties the sandbox before every test of that folder and
   its sub-folders (D §5.3 line 394).
3. `tests/modules/workflow/application/test_check_flows.py` runs `check_flows` through that real controller, with its
   four ids unchanged and nothing dropped.

Nothing in `unlit/` changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Workflow tests keep `FakeGitPort` (argv script), `FakeCommandRunner`, `FakeSleeper`, `FakeClock`; every other fake of the workflow goes | D §5.5 line 436; P Story F, first paragraph |
| The edges are the ten of D §4.1 plus `Mock(spec=Reexec)`; no fake is added for `unlit`'s own code, disk or SQLite | D §4.1 lines 215-228; P Global Constraints line 31 |
| Disk and SQLite are real, in `SANDBOX`; `fresh_sandbox()` runs in an autouse fixture of the module's `conftest.py` | D §5.3 lines 364-396 |
| `wired(**given)` / `controller(**given)` call `wired_app` and write starting state through the real controllers and `App.ports` | D §5.3 lines 398-401 |
| The agent is a `ScriptedAgent` played by `FakeProcessLauncher(agent=...)`; `plays` maps a phase to its plays | D §5.4 lines 403-430 |
| A test keeps its path, function name and row ids; a gone id is listed under `Dropped:` | D §7 line 461-468; P line 29 |
| `uv run pytest -q --durations=10 <files>`: any test over 1 s is fixed or named | D §8 line 488; recipe step 8 |
| No `#` comments; docstrings state the contract only; no wall clock in tests | CLAUDE.md; `tests/architecture/test_no_wall_clock.py` |
| `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py` change only for a needed knob, as its own small commit with a test in `tests/acceptance/test_edges.py` | card, "Out of scope for this card" |
| A step of the card fits well inside 30 minutes; a larger card is split and the split reported | P Global Constraints lines 33-34 |

Where the card and the code disagree, the code wins (card rules). Two such points are settled here:

- `NOW` of `tests/fakes/edges.py` is 2026-01-01 UTC, not the 2026-12-03 of the old `helpers.py`. `wired` uses the edges'
  `NOW`.
- The workflow `Card` is `unlit/modules/workflow/domain/board.py:6`; the board assigns card ids from the edges'
  `IdSource` (`unlit/modules/board/application/services/card_service.py:61`), so a given card id must be a UUID text
  (section 4.3).

## 3. Files

| File | Action | `xarch where` |
|---|---|---|
| `tests/modules/workflow/application/wired.py` | create | support, integration tier; may import the workflow module's controller, services, logic, domain, ports and contract, `kernel/`, `bootstrap/`, `tests/fakes/`, and test code from `tests/modules/workflow/` only |
| `tests/modules/workflow/application/conftest.py` | create | as above |
| `tests/modules/workflow/application/test_check_flows.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_wired.py` | create | test, integration tier (section 6) |
| `tests/fakes/fake_id_source.py` + `tests/acceptance/test_edges.py` | knob, own commit, only if needed (section 4.3) | edge fake |

`wired.py` must not import the `board`, `projects`, `harness` or `runstore` contracts or domains (`xarch where`). It
reaches them only through `App` (its `cli`, `workflow_board`, `ports`).

## 4. Observable behavior of `wired.py`

### 4.1 Constants

Module-level, and also readable as attributes of every `Wired`:

| Name | Value |
|---|---|
| `REPO` | `tests.fakes.edges.REPO` (`SANDBOX / "repo"`) |
| `WT` | `REPO / ".claude/worktrees/m1/task-9"` |
| `BRANCH` | `"m1/task-9"` |
| `BASE` | `"main"` |

All paths are under `SANDBOX`. `wired.py` does not import `services/worktree_answers.py` (deleted by Task 51).

### 4.2 `wired(...) -> Wired` and `controller(**given) -> WorkflowController`

Signature (P Story F "Interfaces"), minus `busy` (section 7):

```python
def wired(
    git: Mapping[tuple[str, ...], Answer | Sequence[Answer]] | None = None,
    files: Mapping[Path, bytes | str] | None = None,
    folders: Iterable[Path] = (),
    links: Mapping[Path, Path] | None = None,
    commands: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    cards: Iterable[Card] = (),
    now: datetime = NOW,
) -> Wired: ...

def controller(**given: Any) -> WorkflowController: ...   # wired(**given).workflow
```

`Wired` is a frozen dataclass: `workflow: WorkflowController`, `app: App`, `fakes: FakeEdges`, `agent: ScriptedAgent`,
plus the constants of 4.1.

What a caller can rely on, keyword by keyword:

| Keyword | Observable result |
|---|---|
| (none) | `w.app` is `wired_app(w.fakes)`; `w.workflow is w.app.workflow`; `w.fakes.clock.now() == NOW`; `w.fakes.git` is a `FakeGitPort` with no answers (any argv raises `LookupError`); `w.fakes.commands` has no answers (any command raises `AssertionError`); `w.fakes.launcher.agent is w.agent`; `REPO` exists as an empty folder; no project is registered |
| `git` | `w.fakes.git` is `FakeGitPort(git)`: each argv answers as scripted |
| `files` | each path exists with that content (`str` written UTF-8, `bytes` as is), parent folders made |
| `folders` | each folder exists (parents made); `w.fakes.commands.is_directory(str(folder))` is `True` for each |
| `links` | each key is a symlink to its value |
| `commands` | `w.fakes.commands` is `FakeCommandRunner(commands, directories=...)`: the first pair whose tokens are all in an argv answers it (raised when an exception) |
| `plays` | `w.agent` is `ScriptedAgent(plays)` and is the agent of `w.fakes.launcher` |
| `cards` | see 4.3 |
| `now` | `w.fakes.clock.now() == now` |

Error paths (the call raises, nothing of the bad entry is written):

- a path in `files`, `folders` or `links` (key) not under `SANDBOX` → `ValueError` naming the path.

### 4.3 `cards`

The given workflow `Card`s are put on the real board of a project registered at `REPO`, through the real program
(`app.cli` `init` and `add` run with `REPO` as working directory; a status other than `todo` written through
`app.workflow_board.set_status`). Afterwards, for every given card `c`:

- `w.app.workflow_board.show(c.id, repo_dir=REPO)` answers the same `id`, `title`, `parent_id`, `description` and
  `blocked_by`, and `status` equal to `c.status`;
- `w.app.workflow_board.tree(...)` / `roots(...)` nest the cards by `parent_id`, in the board's own order.

Given cards are added in order; ids are the ones given. The board draws its ids from the edges' `IdSource`, so `wired`
seeds it: the project's id first, then each card's id, in order. Ids drawn after that (a comment, a run) are fresh UUIDs
never equal to a given one, without end. `FakeIdSource` today cannot answer that (given ids, it answers them and then
raises `StopIteration`; given none, it counts `UUID(int=1)`, `UUID(int=2)`, ... which may equal a given id), so the knob
is needed: it is added to `FakeIdSource` as its own small commit, with a test in `tests/acceptance/test_edges.py` (card
scope rule), and the existing behaviour of `FakeIdSource(*ids)` and `FakeIdSource()` is kept unchanged for its 14
current users. Only `init` (the project id) and `add` (the card id) draw ids while cards are written.
`created_at` is the board's own (the fake clock's `now`), not the given one.

Error paths (`ValueError` naming the card id, raised before any card is written):

- an `id` that is not a UUID text (later batches that use ids such as `"t1"` change those constants to UUID texts; the
  test ids stay);
- a `parent_id` or a `blocked_by` id that is neither a card given earlier in `cards` nor absent (`None`);
- `status == "blocked"` (the board derives it; a test gives `blocked_by` instead).

Any other status the board refuses (not one of its stored statuses) is not pre-checked by `wired` (it may not import the
board's domain): the real `BoardError` of `set_status` propagates, and is not part of `test_a_card_the_board_cannot_hold_is_refused`.

### 4.4 `relocated(recording, prefix: str) -> recording`

A pure function for the replay tests (Tasks 37-42). `recording` is a JSON-shaped value (`dict`, `list`, `tuple`, `str`,
other scalars). The answer has the same shape, with every occurrence of `prefix` in every string (keys included)
replaced by `str(REPO)`. The given value is not changed; the recording files are never edited. A later card whose
recording has another shape (a dataclass `Case`) widens it in its own task (recipe step 3).

## 5. `conftest.py`

One autouse fixture that calls `tests.fakes.edges.fresh_sandbox()`, the same as
`tests/modules/runs/application/conftest.py`. It applies to `tests/modules/workflow/application/` and every sub-folder
(`services/`, `logic/`, `ports/`). Observable: every such test starts with `SANDBOX` existing and empty. Tests still on
the old rig do not touch `SANDBOX`, so the fixture changes none of their outcomes.

## 6. Tests that prove it

### 6.1 `test_check_flows.py` (migrated; integration tier: it drives `CheckFlows` through the real controller)

- Import `controller` from `tests.modules.workflow.application.wired` in place of `walk_parts`; the call becomes
  `controller().check_flows(when)`. The rows, the `assert when.flows == given` line and the four ids stay:
  `a flow that resolves`, `every refused flow, in the profile's order, keyed as the profile names it`,
  `with no fix cap, fix is no step`, `with a fix cap, the checked flow has fix`.
- Recipe step 4: flip one `FlowsChecked` row and one `FlowsRefused` row, see each fail showing the real result, put them
  back.
- Recipe step 7: `helpers.py`, `walk_rig.py` and every workflow fake keep other users, so nothing is deleted;
  `LEGACY_WORKFLOW` and `LEGACY_MOCKS` in `tests/architecture/test_fakes_are_edges.py` are unchanged. No row of
  `docs/project/engine-test-map/` names `test_check_flows`.
- Commit body: no `Dropped:` list (before/after collect lists are equal).

### 6.2 `test_wired.py` (new; integration tier)

Why this tier: every case builds the real app through `bootstrap/` over the edge fakes and reads the state back through
real reads (the board's `workflow_board`, the disk), which is what the integration tier may touch. It proves the support
the next twenty cards rely on, so that a migrated test cannot pass because `wired` built the wrong state (Review Focus 2).
Each test is one behavior of section 4:

| Test | Proves |
|---|---|
| `test_a_bare_wiring_is_the_real_controller_over_empty_edge_fakes` | the "(none)" row of 4.2 |
| `test_files_folders_and_links_are_written_under_the_sandbox` | `files` (str and bytes), `folders` (and `is_directory`), `links` |
| `test_a_path_outside_the_sandbox_is_refused_and_nothing_is_written` | 4.2 error path |
| `test_git_and_commands_answer_from_their_scripts` | `git`, `commands` |
| `test_plays_script_the_agent_the_launcher_plays` | `plays` |
| `test_now_sets_the_clock` | `now` |
| `test_cards_are_on_the_real_board_with_their_ids_parents_and_statuses` | 4.3, a three-level tree with one `in_progress`, one `done`, one `blocked_by` card |
| `test_a_card_the_board_cannot_hold_is_refused` (parametrized: non-UUID id, parent given later, status `blocked`) | 4.3 error paths, nothing on the board |
| `test_relocated_replaces_the_prefix_and_leaves_the_recording_as_it_was` | 4.4 |

If `FakeIdSource` gains a knob, its own test goes to `tests/acceptance/test_edges.py`.

### 6.3 Checks (recipe step 8 and 9)

- `uv run pytest -q --durations=10 tests/modules/workflow/application/test_check_flows.py
  tests/modules/workflow/application/test_wired.py`: all pass; any test over 1 s fixed or named in the report.
- before/after `--collect-only` of `test_check_flows.py`: identical.
- `uv run pytest -q tests/architecture`, then the three gates: `uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- Commit `tests(workflow): wired.py and check_flows run the real code`, with the `Plan-Hash` trailer.

## 7. Out of scope

- **`busy`.** The plan lists it in Task 31's interface, but the code makes it unsafe to build now: the real lock
  (`HarnessRepositoryLock` → `ProcessLock`, `unlit/modules/harness/adapters/process_lock.py`) waits
  `LOCK_TIMEOUT_SECONDS = 600` on the real `time.monotonic` and the real sleep, because `bootstrap/` builds
  `ProcessLocks(data_dir)` without the edges (`unlit/bootstrap/app.py:575`). A busy row would wait 600 s of wall clock.
  D §5.1 line 337 says such a clock or sleep "is filled from `edges.clock` or `edges.sleeper`". That `bootstrap/` fix,
  with `busy` and its test, is its own card, before the first card that needs `busy` (the `RepositoryLockTimeoutError`
  rows of Tasks 37 and 41). No file of this card needs it (recipe step 3: a later card adds the keyword it needs).
- The service-test path ("a service test builds its service from `Wired.app.ports.workflow`") needs no code here:
  `App.ports.workflow` exists already (`unlit/bootstrap/ports.py:124-139`).
- The other batches of Story F (Tasks 32-51) and their files; `helpers.py`, `walk_rig.py`, the workflow fakes, the port
  tests, `LEGACY_WORKFLOW`, `LEGACY_MOCKS` (Task 51).
- Every other module's tests; `tests/fakes/edges.py` and `tests/fakes/scripted_agent.py` (no change needed);
  `tests/fakes/fake_board_port.py` (RC.77); `tests/scenario/`, `tests/soak/`, `tests/acceptance/` (except a knob's test),
  `tests/cli/`; any change in `unlit/`; the profile `architecture/unlit/unlit.yaml`; `pytest-xdist`.

## 8. Handoff notes for the planner

- Model `conftest.py` on `tests/modules/runs/application/conftest.py`; model the CLI writes on
  `tests/modules/runs/application/test_wired_card.py:38-58` (`CliRunner().invoke(app.cli, [...], obj=app)` with the
  working directory at `REPO`; use `contextlib.chdir`, not `monkeypatch`, since `wired` is not a fixture).
- `init` draws one id (the project's, `project_service.py:24`) and each `add` one (the card's, `card_service.py:61`);
  a description draws none more. Confirm with a test rather than assuming it.
- `FakeCommandRunner` takes `answers` positionally and `directories=` by keyword (`tests/fakes/fake_command_runner.py`).
- Run `uv run xarch where` on every new file before writing it, and `uv run xarch check --strict` before the commit.
