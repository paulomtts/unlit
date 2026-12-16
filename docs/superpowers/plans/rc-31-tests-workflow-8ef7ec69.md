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

---

# RC.31 tests(workflow): `wired.py` and `check_flows` run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the workflow tests a `wired(...)` support that builds the real `WorkflowController` through `bootstrap/` over the edge fakes from keyword-given state, an autouse sandbox fixture, and move `test_check_flows.py` onto it.

**Architecture:** `tests/modules/workflow/application/wired.py` validates every given keyword first (nothing written on a bad one), builds `fake_edges(...)` with the scripted git, commands, agent, clock and a seeded `FakeIdSource`, calls `wired_app`, writes the given cards through the real CLI (`init`, `add`) and `workflow_board.set_status`, then writes the given files, folders and links. `FakeIdSource` gains one keyword, `then_count`, in its own commit, so the given card ids come out of the board and every later id is fresh.

**Tech Stack:** Python 3, pytest, typer `CliRunner`, the repository's `tests/fakes/` edge fakes, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-31-tests-workflow-8ef7ec69.md` (copied in full above this plan).

## Global Constraints

- Nothing in `unlit/` changes.
- Workflow tests keep `FakeGitPort` (argv script), `FakeCommandRunner`, `FakeSleeper`, `FakeClock`; no fake is added for `unlit`'s own code, disk or SQLite.
- Disk and SQLite are real, in `SANDBOX`; `fresh_sandbox()` runs in an autouse fixture of the folder's `conftest.py`.
- A migrated test keeps its path, function name and row ids; a gone id is listed under `Dropped:` in the commit body (none here).
- `uv run pytest -q --durations=10 <files>`: any test over 1 s is fixed or named in the report.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); docstrings state the contract only; no test asserts on the wall clock.
- `tests/fakes/fake_id_source.py` changes only for the needed knob, as its own small commit with its own test.
- `wired.py` must not import the `board`, `projects`, `harness` or `runstore` contracts or domains; it reaches them only through `App` (`cli`, `workflow_board`, `ports`).
- Every commit carries the `Plan-Hash: <hash>` trailer your brief gives (`## plan_hash`), and `Co-Authored-By` lines as your harness asks.
- Gates, all green before each commit: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never loosen the profile, a guard, a gate or an existing test. Never edit `tests/scenario/`.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

### Where the code wins over the spec (report these in the run's note)

1. **The knob's test does not go to `tests/acceptance/test_edges.py`.** `uv run xarch where tests/acceptance/test_edges.py` says the acceptance tier "may not import" fakes. `FakeIdSource` is already tested in `tests/modules/projects/application/test_wired_edges.py` (`test_an_id_source_given_ids_answers_them_then_stops`), so the knob's test goes there.
2. **A `todo` card with an unreleased blocker reads `blocked`.** The board derives `blocked` (`unlit/modules/board/application/logic/derived_status.py:8-13`): `show` answers `blocked` for a stored `todo` card whose blocker is not `done`/`merged`/`canceled`/`archived` (or whose parent reads `blocked`). So "`status` equal to `c.status`" holds for every card except a `todo` card the board derives as `blocked`; the cards test pins both cases.
3. **Two commits, not one.** Task 2 (the support) and Task 3 (the migration) each end with a commit; Task 3's commit carries the spec's subject `tests(workflow): wired.py and check_flows run the real code`.
4. **Two more refused cards.** `wired` also refuses a card id given twice and a UUID text that is not in canonical lower-case form (the board would store `str(UUID(...))`, not the given text); both are `ValueError`s naming the card id, raised before anything is written.

## Review Focus

1. **A path that escapes the sandbox lexically** (`SANDBOX / ".." / "x"`) or a relative path (`Path("notes.md")`) given in `files`, `folders` or `links`: a person expects `ValueError`, not a file written next to the sandbox or in the working directory. Pinned in Task 2's `test_a_path_outside_the_sandbox_is_refused_and_nothing_is_written` rows.
2. **A bad entry next to good ones** (a valid file plus a card with a bad id): a person expects nothing at all to be written, not a half-built state. Pinned in Task 2's refused-card test (it gives a valid file too and asserts `SANDBOX` is empty).
3. **Ids drawn after the given cards** (a comment, a run id): a person expects them never to collide with a given card id or the project id. Pinned in Task 1's counting test and Task 2's cards test (`comment_add` answers an id not among the given ones).
4. **A card id given twice, or in upper case**: a person expects `ValueError` naming the card, not an SQLite integrity error or a card stored under another id. Pinned in Task 2's refused-card rows.
5. **A card title or description that begins with `-`**: a person expects it stored as given, not parsed as a CLI option. `wired` passes `--title=<title>`; pinned in Task 2's cards test (the `WAITING` card's title is `-unblocked`).

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `tests/fakes/fake_id_source.py` | modify | `FakeIdSource(*ids, then_count=False)`: after the given ids, count fresh ids skipping every given one |
| `tests/modules/projects/application/test_wired_edges.py` | modify | the knob's test, next to the existing `FakeIdSource` tests |
| `tests/modules/workflow/application/conftest.py` | create | autouse `fresh_sandbox()` for the folder and its sub-folders |
| `tests/modules/workflow/application/wired.py` | create | `REPO`, `WT`, `BRANCH`, `BASE`, `Wired`, `wired(...)`, `controller(**given)`, `relocated(...)` |
| `tests/modules/workflow/application/test_wired.py` | create | one test per behavior of spec section 4 |
| `tests/modules/workflow/application/test_check_flows.py` | modify | `controller().check_flows(when)` in place of `walk_parts().controller` |

---

### Task 1: `FakeIdSource` counts on past its given ids

**Files:**
- Modify: `tests/fakes/fake_id_source.py` (whole file, 14 lines)
- Test: `tests/modules/projects/application/test_wired_edges.py` (add after `test_an_id_source_given_ids_answers_them_then_stops`, around line 68)

**Interfaces:**
- Consumes: nothing new.
- Produces: `FakeIdSource(*ids: UUID, then_count: bool = False)`. With `then_count=True` it answers the given ids in order, then `UUID(int=1)`, `UUID(int=2)`, ... without end, skipping every given id. `FakeIdSource(*ids)` and `FakeIdSource()` behave exactly as today.

- [ ] **Step 1: Write the failing test**

Add to `tests/modules/projects/application/test_wired_edges.py`, right after `test_an_id_source_given_ids_answers_them_then_stops`:

```python
def test_an_id_source_that_counts_on_answers_its_ids_then_fresh_ones_without_end():
    ids = FakeIdSource(UUID(int=2), FIRST, then_count=True)

    drawn = [ids.new() for _ in range(200)]

    assert drawn[:5] == [UUID(int=2), FIRST, UUID(int=1), UUID(int=3), UUID(int=4)]
    assert (len(set(drawn)), drawn.count(FIRST), drawn.count(UUID(int=2))) == (200, 1, 1)
```

(`FIRST` is `UUID(int=101)`, defined at the top of the file; 200 draws pass it, so the test proves it is skipped.)

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_wired_edges.py -k counts_on`
Expected: FAIL with `TypeError: FakeIdSource.__init__() got an unexpected keyword argument 'then_count'`

- [ ] **Step 3: Write minimal implementation**

Replace the whole of `tests/fakes/fake_id_source.py` with:

```python
from collections.abc import Iterator
from itertools import chain, count
from uuid import UUID


class FakeIdSource:
    """`IdSource`: given ids, `new` answers them in order and then raises `StopIteration`, or, with `then_count=True`,
    goes on with `UUID(int=1)`, `UUID(int=2)`, and so on without end, skipping every given id; given none, it answers
    `UUID(int=1)`, `UUID(int=2)`, and so on without end. Each instance counts from 1 on its own."""

    def __init__(self, *ids: UUID, then_count: bool = False) -> None:
        given = frozenset(ids)
        counted = (UUID(int=n) for n in count(1) if UUID(int=n) not in given)
        self._ids: Iterator[UUID] = chain(ids, counted) if then_count or not ids else iter(ids)

    def new(self) -> UUID:
        return next(self._ids)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_wired_edges.py`
Expected: PASS (the new test and the three existing `FakeIdSource` tests: `test_an_id_source_with_no_ids_counts`, `test_two_id_sources_count_each_from_one`, `test_an_id_source_given_ids_answers_them_then_stops`).

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/fakes/fake_id_source.py tests/modules/projects/application/test_wired_edges.py
git commit -m "tests: the id fake counts on past its given ids, skipping them

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 2: `wired.py`, its `conftest.py` and `test_wired.py`

**Files:**
- Create: `tests/modules/workflow/application/conftest.py`
- Create: `tests/modules/workflow/application/wired.py`
- Test: `tests/modules/workflow/application/test_wired.py`

**Interfaces:**
- Consumes: `FakeIdSource(*ids, then_count=True)` (Task 1); `tests.fakes.edges`: `SANDBOX`, `REPO`, `NOW`, `FakeEdges`, `fake_edges(*, now, **fakes)`, `wired_app(fakes)`, `fresh_sandbox()`; `FakeGitPort(answers)` and `Answer` from `tests/fakes/fake_git.py`; `FakeCommandRunner(answers, *, directories=...)`; `FakeProcessLauncher(*, agent=...)`; `ScriptedAgent(plays)`, `Play`, `Passes`, `Garbles` from `tests/fakes/scripted_agent.py`; `App` (`unlit/bootstrap/app.py:214`, fields `cli`, `workflow_board`, `workflow`); `BoardModuleBoard.show(card_id, *, repo_dir)`, `.roots(*, repo_dir)`, `.set_status(card_id, status, *, repo_dir)`, `.comment_add(card_id, body, *, repo_dir)` (`unlit/modules/workflow/adapters/board_module_board.py`); workflow `Card` (`unlit/modules/workflow/domain/board.py:6`).
- Produces (used by Task 3 and the twenty later cards):
  - `REPO: Path` (`= tests.fakes.edges.REPO`), `WT: Path` (`REPO / ".claude/worktrees/m1/task-9"`), `BRANCH = "m1/task-9"`, `BASE = "main"`;
  - `@dataclass(frozen=True) class Wired: workflow: WorkflowController; app: App; fakes: FakeEdges; agent: ScriptedAgent` with class attributes `REPO`, `WT`, `BRANCH`, `BASE`;
  - `wired(git=None, files=None, folders=(), links=None, commands=(), plays=None, cards=(), now=NOW) -> Wired`;
  - `controller(**given: Any) -> WorkflowController` (`wired(**given).workflow`);
  - `relocated(recording: Any, prefix: str) -> Any`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where tests/modules/workflow/application/wired.py tests/modules/workflow/application/conftest.py tests/modules/workflow/application/test_wired.py`
Expected: each is "integration tier", "fakes: may import tests/fakes/", "test code: from tests/modules/workflow/ only".

- [ ] **Step 2: Write the conftest**

Create `tests/modules/workflow/application/conftest.py`:

```python
"""Every test of `workflow`'s integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

- [ ] **Step 3: Write the failing tests**

Create `tests/modules/workflow/application/test_wired.py`:

```python
"""`wired`: the real workflow controller, built by `bootstrap/` over the edge fakes, from a starting state given as
keywords."""
import copy
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.edges import NOW, SANDBOX
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.scripted_agent import Garbles, Passes, ScriptedAgent
from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, controller, relocated, wired
from unlit.bootstrap.app import App
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import BoardError, GitError

LATER = datetime(2030, 2, 3, 4, 5, 6, tzinfo=UTC)
MILESTONE = "00000000-0000-0000-0000-00000000a001"
STORY = "00000000-0000-0000-0000-00000000a002"
DONE = "00000000-0000-0000-0000-00000000a003"
WAITING = "00000000-0000-0000-0000-00000000a004"
HELD = "00000000-0000-0000-0000-00000000a005"
CARDS = (
    Card(id=MILESTONE, title="M", status="todo"),
    Card(id=STORY, title="S", status="in_progress", parent_id=MILESTONE, description="The story."),
    Card(id=DONE, title="Finished", status="done", parent_id=STORY),
    Card(id=WAITING, title="-unblocked", status="todo", parent_id=STORY, blocked_by=[DONE]),
    Card(id=HELD, title="Held", status="todo", parent_id=MILESTONE, blocked_by=[STORY]),
)


def test_a_bare_wiring_is_the_real_controller_over_empty_edge_fakes():
    w = wired()

    assert (isinstance(w, Wired), isinstance(w.app, App), isinstance(w.workflow, WorkflowController)) == (True, True, True)
    assert (w.workflow is w.app.workflow, isinstance(controller(), WorkflowController)) == (True, True)
    assert (w.fakes.clock.now(), type(w.fakes.git), w.fakes.launcher.agent is w.agent) == (NOW, FakeGitPort, True)
    assert (REPO.is_dir(), list(REPO.iterdir()), REPO.is_relative_to(SANDBOX)) == (True, [], True)
    assert (w.REPO, w.WT, w.BRANCH, w.BASE) == (REPO, WT, BRANCH, BASE)
    assert (WT, BRANCH, BASE) == (REPO / ".claude/worktrees/m1/task-9", "m1/task-9", "main")
    with pytest.raises(LookupError):
        w.fakes.git.run(["git", "status"])
    with pytest.raises(AssertionError):
        w.fakes.commands.run(["true"], str(REPO), None)
    with pytest.raises(BoardError):
        w.app.workflow_board.roots(repo_dir=REPO)


def test_files_folders_and_links_are_written_under_the_sandbox():
    text, data, folder, link = REPO / "docs/a.md", REPO / "bin/blob", WT / "src", REPO / "latest"

    w = wired(files={text: "héllo\n", data: b"\x00\xff"}, folders=[folder], links={link: WT})

    assert (text.read_text(encoding="utf-8"), data.read_bytes()) == ("héllo\n", b"\x00\xff")
    assert (folder.is_dir(), w.fakes.commands.is_directory(str(folder))) == (True, True)
    assert w.fakes.commands.is_directory(str(REPO)) is False
    assert (link.is_symlink(), link.readlink()) == (True, WT)


@pytest.mark.parametrize("given, bad", [
    pytest.param({"files": {SANDBOX.parent / "outside.txt": "x"}}, SANDBOX.parent / "outside.txt", id="a file outside"),
    pytest.param({"files": {SANDBOX / ".." / "escaped.txt": "x"}}, SANDBOX / ".." / "escaped.txt",
                 id="a file that climbs out"),
    pytest.param({"files": {Path("relative.txt"): "x"}}, Path("relative.txt"), id="a relative file"),
    pytest.param({"folders": [SANDBOX.parent / "elsewhere"]}, SANDBOX.parent / "elsewhere", id="a folder outside"),
    pytest.param({"links": {SANDBOX.parent / "link": WT}}, SANDBOX.parent / "link", id="a link outside"),
])
def test_a_path_outside_the_sandbox_is_refused_and_nothing_is_written(given, bad):
    with pytest.raises(ValueError, match=re.escape(str(bad))):
        wired(files={REPO / "good.txt": "kept?"} | given.get("files", {}),
              **{key: value for key, value in given.items() if key != "files"})

    assert (list(SANDBOX.iterdir()), bad.exists()) == ([], False)


def test_git_and_commands_answer_from_their_scripts():
    failure = GitError("no such ref", argv=["rev-parse", "nope"], exit_code=128)
    refused = OSError("no such program")
    w = wired(
        git={("rev-parse", "HEAD"): "abc123\n", ("rev-parse", "nope"): failure, ("fetch",): ["", "fetched\n"]},
        commands=[(["pytest"], CommandResult(1, "1 failed", "")), (["ruff"], refused)],
    )

    assert (w.fakes.git.run(["rev-parse", "HEAD"]), w.fakes.git.run(["fetch"]), w.fakes.git.run(["fetch"])) == (
        "abc123\n", "", "fetched\n")
    with pytest.raises(GitError, match="no such ref") as raised:
        w.fakes.git.run(["rev-parse", "nope"])
    assert raised.value is failure
    assert w.fakes.commands.run(["uv", "run", "pytest", "-q"], str(REPO), None) == CommandResult(1, "1 failed", "")
    with pytest.raises(OSError, match="no such program") as stopped:
        w.fakes.commands.run(["uv", "run", "ruff", "check"], str(REPO), None)
    assert stopped.value is refused


def test_plays_script_the_agent_the_launcher_plays():
    plays = {"plan": [Garbles("not json"), Passes()]}

    w = wired(plays=plays)

    assert (isinstance(w.agent, ScriptedAgent), w.agent.plays, w.fakes.launcher.agent is w.agent) == (True, plays, True)


def test_now_sets_the_clock():
    assert wired(now=LATER).fakes.clock.now() == LATER


def test_cards_are_on_the_real_board_with_their_ids_parents_and_statuses():
    w = wired(cards=CARDS, now=LATER)

    shown = [w.app.workflow_board.show(card.id, repo_dir=REPO) for card in CARDS]
    assert [(card.id, card.title, card.parent_id, card.description, card.blocked_by, card.status) for card in shown] == [
        (MILESTONE, "M", None, None, [], "todo"),
        (STORY, "S", MILESTONE, "The story.", [], "in_progress"),
        (DONE, "Finished", STORY, None, [], "done"),
        (WAITING, "-unblocked", STORY, None, [DONE], "todo"),
        (HELD, "Held", MILESTONE, None, [STORY], "blocked"),
    ]
    assert {card.created_at for card in shown} == {LATER.isoformat()}
    roots = w.app.workflow_board.roots(repo_dir=REPO)
    assert [(root.id, [(child.id, [leaf.id for leaf in child.children]) for child in root.children]) for root in roots] == [
        (MILESTONE, [(STORY, [DONE, WAITING]), (HELD, [])]),
    ]
    assert w.app.workflow_board.tree(STORY, repo_dir=REPO).id == STORY
    assert w.app.workflow_board.comment_add(STORY, "a note", repo_dir=REPO) not in {card.id for card in CARDS}


@pytest.mark.parametrize("cards, named", [
    pytest.param([Card(id="t1", title="T", status="todo")], "t1", id="an id that is no UUID text"),
    pytest.param([Card(id=MILESTONE.upper(), title="M", status="todo")], MILESTONE.upper(),
                 id="an id that is no canonical UUID text"),
    pytest.param([Card(id=STORY, title="S", status="todo", parent_id=MILESTONE),
                  Card(id=MILESTONE, title="M", status="todo")], STORY, id="a parent given later"),
    pytest.param([Card(id=STORY, title="S", status="todo", blocked_by=[DONE]),
                  Card(id=DONE, title="D", status="done")], STORY, id="a blocker given later"),
    pytest.param([Card(id=MILESTONE, title="M", status="blocked")], MILESTONE, id="a blocked status"),
    pytest.param([Card(id=MILESTONE, title="M", status="todo"), Card(id=MILESTONE, title="Again", status="todo")],
                 MILESTONE, id="an id given twice"),
])
def test_a_card_the_board_cannot_hold_is_refused(cards, named):
    with pytest.raises(ValueError, match=re.escape(named)):
        wired(cards=cards, files={REPO / "good.txt": "kept?"})

    assert list(SANDBOX.iterdir()) == []


def test_relocated_replaces_the_prefix_and_leaves_the_recording_as_it_was():
    recording = {"/rec/repo": ["/rec/repo/a", ("x /rec/repo/b", 3)], "none": None, "deep": {"cwd": "/rec/repo"},
                 "ratio": 1.5, "ok": True}
    before = copy.deepcopy(recording)

    answer = relocated(recording, "/rec/repo")

    assert answer == {str(REPO): [f"{REPO}/a", (f"x {REPO}/b", 3)], "none": None, "deep": {"cwd": str(REPO)},
                      "ratio": 1.5, "ok": True}
    assert recording == before
    with pytest.raises(ValueError, match="prefix"):
        relocated(recording, "")
```

Notes for the engineer:
- `HELD` is blocked by `STORY` (stored `in_progress`, not released), so the board derives `blocked` for it; `WAITING` is blocked by `DONE` (released), so it reads `todo`. That is the board's rule (`derived_status.py`), not `wired`'s.
- The card ids rise in the order they are added, so the children order in `roots` holds whether the board orders by insertion or by id.
- The bad-path test passes the good file together with the bad entry, so "nothing written" covers the good entry too.

- [ ] **Step 4: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_wired.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'tests.modules.workflow.application.wired'`.

- [ ] **Step 5: Write `wired.py`**

Create `tests/modules/workflow/application/wired.py`:

```python
"""The real workflow controller, built by `bootstrap/` over the edge fakes, from a starting state given as keywords."""
import json
import os
from collections.abc import Iterable, Mapping, Sequence
from contextlib import chdir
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
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult

WT: Path = REPO / ".claude/worktrees/m1/task-9"
"""A card's worktree path inside `REPO`; nothing makes it."""

BRANCH = "m1/task-9"
"""The card branch the worktree `WT` checks out."""

BASE = "main"
"""The base branch of `REPO`."""

__all__ = ["BASE", "BRANCH", "REPO", "WT", "Wired", "controller", "relocated", "wired"]


@dataclass(frozen=True)
class Wired:
    """The wired program: its real `workflow` controller (`app.workflow`), the whole `app`, the edge `fakes` it runs
    over, and the scripted `agent` its launcher plays; `REPO`, `WT`, `BRANCH` and `BASE` read as the module's."""

    workflow: WorkflowController
    app: App
    fakes: FakeEdges
    agent: ScriptedAgent
    REPO: ClassVar[Path] = REPO
    WT: ClassVar[Path] = WT
    BRANCH: ClassVar[str] = BRANCH
    BASE: ClassVar[str] = BASE


def wired(
    git: Mapping[tuple[str, ...], Answer | Sequence[Answer]] | None = None,
    files: Mapping[Path, bytes | str] | None = None,
    folders: Iterable[Path] = (),
    links: Mapping[Path, Path] | None = None,
    commands: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    cards: Iterable[Card] = (),
    now: datetime = NOW,
) -> Wired:
    """The program as `wired_app` builds it over new edge fakes, with `REPO` made and this state:

    `git` scripts `FakeGitPort`; `files` are written (a `str` as UTF-8, `bytes` as they are), `folders` made and `links`
    made as symlinks to their values, parents made; `folders` are the directories `FakeCommandRunner` knows, and
    `commands` its answers; `plays` script the `ScriptedAgent` the launcher plays; the clock reads `now`. Given `cards`
    are put, in order, with their ids, on the board of a project registered at `REPO`, through the real `init` and `add`
    and `workflow_board.set_status`; ids drawn later are fresh and never equal a given one. With no cards no project is
    registered.

    Raises `ValueError` naming the path or the card, before anything is written, for a path of `files`, `folders` or
    `links` (key) that is not absolute and under `SANDBOX`, and for a card whose id is not a canonical UUID text or is
    given twice, whose `parent_id` or a `blocked_by` id is not a card given before it, or whose status is `blocked`.
    """
    files, links, folders, cards = dict(files or {}), dict(links or {}), list(folders), list(cards)
    for path in [*files, *folders, *links]:
        _inside(path)
    _checked(cards)
    agent = ScriptedAgent(plays)
    fakes = fake_edges(
        now=now,
        ids=_ids(cards),
        git=FakeGitPort(git),
        commands=FakeCommandRunner(commands, directories=[str(folder) for folder in folders]),
        launcher=FakeProcessLauncher(agent=agent),
    )
    REPO.mkdir(parents=True, exist_ok=True)
    app = wired_app(fakes)
    _boarded(app, cards)
    _written(files, folders, links)
    return Wired(app.workflow, app, fakes, agent)


def controller(**given: Any) -> WorkflowController:
    """`wired(**given).workflow`."""
    return wired(**given).workflow


def relocated(recording: Any, prefix: str) -> Any:
    """A copy of the JSON-shaped `recording` (`dict`, `list`, `tuple`, `str`, other scalars) of the same shape, with every
    occurrence of `prefix` in every string, keys included, replaced by `str(REPO)`; `recording` is left as it was. An
    empty `prefix` raises `ValueError`."""
    if not prefix:
        raise ValueError("relocated() needs a non-empty prefix")
    if isinstance(recording, str):
        return recording.replace(prefix, str(REPO))
    if isinstance(recording, dict):
        return {relocated(key, prefix): relocated(value, prefix) for key, value in recording.items()}
    if isinstance(recording, list):
        return [relocated(item, prefix) for item in recording]
    if isinstance(recording, tuple):
        return tuple(relocated(item, prefix) for item in recording)
    return recording


def _inside(path: Path) -> None:
    if not (Path(path).is_absolute() and Path(os.path.abspath(path)).is_relative_to(SANDBOX)):
        raise ValueError(f"{path} is not under the sandbox {SANDBOX}")


def _checked(cards: Sequence[Card]) -> None:
    earlier: set[str] = set()
    for card in cards:
        if not _is_uuid_text(card.id):
            raise ValueError(f"card {card.id!r}: its id is not a canonical UUID text")
        if card.id in earlier:
            raise ValueError(f"card {card.id!r}: its id is given twice")
        unknown = [each for each in (card.parent_id, *card.blocked_by) if each is not None and each not in earlier]
        if unknown:
            raise ValueError(f"card {card.id!r}: {', '.join(unknown)} is not a card given before it")
        if card.status == "blocked":
            raise ValueError(f"card {card.id!r}: 'blocked' is derived by the board; give blocked_by instead")
        earlier.add(card.id)


def _is_uuid_text(text: str) -> bool:
    try:
        return str(UUID(text)) == text
    except ValueError:
        return False


def _ids(cards: Sequence[Card]) -> FakeIdSource:
    if not cards:
        return FakeIdSource()
    given = {card.id for card in cards}
    project = next(UUID(int=n) for n in count(1) if str(UUID(int=n)) not in given)
    return FakeIdSource(project, *(UUID(card.id) for card in cards), then_count=True)


def _boarded(app: App, cards: Sequence[Card]) -> None:
    if not cards:
        return
    with chdir(REPO):
        _invoked(app, ["init"])
        for card in cards:
            args = ["add", f"--title={card.title}"]
            if card.description is not None:
                args.append(f"--description={card.description}")
            if card.parent_id is not None:
                args.append(f"--parent={card.parent_id}")
            args.extend(f"--blocked-by={blocker}" for blocker in card.blocked_by)
            added = _invoked(app, args)["id"]
            if added != card.id:
                raise AssertionError(f"the board added {added}, not the given card {card.id}")
    for card in cards:
        if card.status != "todo":
            app.workflow_board.set_status(card.id, card.status, repo_dir=REPO)


def _invoked(app: App, args: list[str]) -> dict[str, Any]:
    result = CliRunner().invoke(app.cli, args, obj=app)
    if result.exit_code != 0:
        raise AssertionError(f"unlit {' '.join(args)} exited {result.exit_code}: {result.stdout}")
    return json.loads(result.stdout)["data"]


def _written(files: Mapping[Path, bytes | str], folders: Sequence[Path], links: Mapping[Path, Path]) -> None:
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    for link, target in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
```

Notes for the engineer:
- `REPO` is imported from `tests.fakes.edges` and re-exported (listed in `__all__`), so `from tests.modules.workflow.application.wired import REPO` works and ruff sees it used.
- The cards are written before the files: `show` syncs documents of the repository, and a `.md` file written first could draw an id between `init` and the first `add`. The `then_count` tail covers draws that come after.
- The init/add id count (one each; a description draws none) is confirmed by the `added != card.id` check, which the cards test exercises with a description.
- If `xarch check --strict` refuses `typer.testing` in this part, stop and report it (do not loosen the profile); `tests/modules/runs/application/test_wired_card.py` uses it in the same tier today.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/test_wired.py`
Expected: PASS, every test; no test over 1 s (name any in the report if one is).

If `test_cards_are_on_the_real_board_with_their_ids_parents_and_statuses` fails on the `roots` order, print `roots` and check the board's order before changing anything: the spec says "in the board's own order", so the expected list follows the board, but the given ids and the insertion order already agree.

- [ ] **Step 7: Check that the sandbox fixture changes no other outcome**

Run: `timeout 600 uv run pytest -q tests/modules/workflow`
Expected: PASS, no failure and no error: the old-rig tests of `tests/modules/workflow` pass with the autouse sandbox fixture in place.

- [ ] **Step 8: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Fix every `fix:` line `xarch` prints (for example a docstring it requires) without loosening anything.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/conftest.py tests/modules/workflow/application/wired.py \
  tests/modules/workflow/application/test_wired.py
git commit -m "tests(workflow): wired builds the real controller over the edge fakes

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 3: `test_check_flows.py` runs the real controller

**Files:**
- Modify: `tests/modules/workflow/application/test_check_flows.py:5` (the import) and `:29` (the call)

**Interfaces:**
- Consumes: `controller(**given) -> WorkflowController` from `tests/modules/workflow/application/wired.py` (Task 2); `WorkflowController.check_flows(cmd: CheckFlows) -> CheckFlowsResult` (`unlit/modules/workflow/application/controller.py:140`).
- Produces: nothing new.

- [ ] **Step 1: Record the collection before the change**

Run: `uv run pytest -q --collect-only tests/modules/workflow/application/test_check_flows.py > /tmp/rc31-before.txt; cat /tmp/rc31-before.txt`
Expected: four ids: `test_check_flows[a flow that resolves]`, `test_check_flows[every refused flow, in the profile's order, keyed as the profile names it]`, `test_check_flows[with no fix cap, fix is no step]`, `test_check_flows[with a fix cap, the checked flow has fix]`.

- [ ] **Step 2: Migrate the file**

In `tests/modules/workflow/application/test_check_flows.py`, replace the line

```python
from tests.modules.workflow.application.helpers import walk_parts
```

with

```python
from tests.modules.workflow.application.wired import controller
```

and replace the last line of `test_check_flows`

```python
    assert walk_parts().controller.check_flows(when) == then
```

with

```python
    assert controller().check_flows(when) == then
```

Leave the module docstring, the constants, every `pytest.param` row and `assert when.flows == given` as they are.

- [ ] **Step 3: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/test_check_flows.py tests/modules/workflow/application/test_wired.py`
Expected: PASS; no test over 1 s (name any in the report).

- [ ] **Step 4: Flip one `FlowsChecked` row and see it fail on the real result**

Temporarily change the first row's `then` from `FlowsChecked()` to `FlowsRefused(())`.
Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_check_flows.py -k "a flow that resolves"`
Expected: FAIL, the assertion showing `FlowsChecked()` as the real result. Put the row back.

- [ ] **Step 5: Flip one `FlowsRefused` row and see it fail on the real result**

Temporarily change the third row's `then` to `FlowsChecked()`.
Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_check_flows.py -k "with no fix cap"`
Expected: FAIL, the assertion showing the real `FlowsRefused((DeclarationProblem('workflow.task.step.fix', 'is not a step of this flow'),))`. Put the row back.

- [ ] **Step 6: Compare the collection after the change**

Run: `uv run pytest -q --collect-only tests/modules/workflow/application/test_check_flows.py > /tmp/rc31-after.txt; diff /tmp/rc31-before.txt /tmp/rc31-after.txt && echo identical`
Expected: `identical` (if only a timing line differs, compare the ids alone: `grep '::' /tmp/rc31-*.txt`). So no `Dropped:` list.

- [ ] **Step 7: Confirm nothing is to be deleted and no map row moves**

Run: `grep -rn "walk_parts\|from tests.modules.workflow.application.helpers" tests | grep -v test_check_flows | head -3; grep -rn "test_check_flows" docs/project/engine-test-map/ ; git diff --stat -- tests/architecture/test_fakes_are_edges.py`
Expected: the first command lists other users of `helpers.py` (so it stays); the second prints nothing; the third prints nothing (`LEGACY_WORKFLOW` and `LEGACY_MOCKS` unchanged).

- [ ] **Step 8: Run the architecture tests and the gates**

Run: `timeout 300 uv run pytest -q tests/architecture && timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/test_check_flows.py
git commit -m "tests(workflow): wired.py and check_flows run the real code

check_flows runs through the real WorkflowController, wired by bootstrap/
over the edge fakes. The four row ids are unchanged.

Plan-Hash: <the ## plan_hash of your brief>"
```

---

## Self-review against the spec

| Spec item | Task |
|---|---|
| §1.1 `wired.py`, real controller from keywords | Task 2 |
| §1.2 `conftest.py` empties the sandbox | Task 2, Steps 2 and 7 |
| §1.3 `test_check_flows.py` through `controller()`, four ids | Task 3 |
| §4.1 constants, also on `Wired` | Task 2 (`test_a_bare_wiring...`) |
| §4.2 every keyword and the outside-path error | Task 2 (`files...`, `path_outside...`, `git_and_commands...`, `plays...`, `now...`) |
| §4.3 cards, ids, parents, statuses, fresh later ids, error paths | Task 1 (knob), Task 2 (cards tests) |
| §4.4 `relocated` | Task 2 |
| §5 conftest scope | Task 2, Steps 2 and 7 |
| §6.1 flips, collect lists, no deletions | Task 3, Steps 1, 4-7 |
| §6.2 nine tests of `test_wired.py` | Task 2, Step 3 (the bare test also covers `controller()`) |
| §6.3 durations, architecture tests, gates, commit subject | Task 2 Steps 6, 8; Task 3 Steps 3, 8, 9 |
| §7 out of scope (`busy`, other batches) | not planned |

Deviations from the spec, where the code wins, are listed under "Where the code wins over the spec".

The planner ran the code of Tasks 1-3 once in a scratch copy (then removed it): `test_wired.py` (18 tests), `test_check_flows.py` and `test_wired_edges.py` passed in 0.5 s, the slowest test 0.15 s; `tests/modules/workflow` and `tests/architecture` passed (5434 tests); `ruff check` and `xarch check --strict` were clean.

<!-- task-pipeline: validated -->
