# RC.03 guard: every fake is an edge or is listed as still to remove — spec

Card `d1cd1b76`, story SA (Foundations) of milestone M09 (Real-code tests). Parent design:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on branch `docs/real-code-tests-spec` (commit `f649c345`),
cited below as *design*, by section and line. Parent plan: `docs/superpowers/plans/2026-12-09-real-code-tests.md` on the
same branch, cited as *plan*; this card is its Task 3.

## Intent

The milestone removes fifty fakes over many cards. This card adds the ratchet that drives it: a guard in
`tests/architecture/` that fails when `tests/fakes/` holds a `Fake*` class that is neither one of the ten edges nor on
a list of fakes still to remove, when a listed fake no longer exists (so the lists only shrink), and when an
integration test mocks a port by `spec=` that is neither the edge `Reexec` nor on a list of mocks still to remove. On
the day it lands it passes against the tree as it is: it changes nothing else.

## Inherited constraints

| Constraint | Source |
|---|---|
| The guard reads `tests/fakes/` and fails unless the `Fake*` classes are exactly `EDGES \| LEGACY`; `EDGES` the ten of 4.1, `LEGACY` the fifty still to remove, one tuple per module | design §6, l. 444-447 |
| A task that removes a fake removes its name from `LEGACY`; a listed name with no class fails; a new non-edge fake fails at once | design §6, l. 447-448 |
| It also fails on a `Mock(spec=...)` in `tests/modules/*/application/` whose spec is not in `EDGE_MOCKS` (`Reexec`) or `LEGACY_MOCKS` | design §6, l. 449-450 |
| Written up from `docs/project/artifacts/guards/_template.md` | design §6, l. 443-444 |
| The ten edges: `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses` | design §4.1, l. 215-228 |
| The fifty to remove, with the module of each port | design §4.2 l. 230-253, §4.3 l. 255-278, §4.4 l. 280-298 |
| The seven own-port mocks to remove; after the milestone only `Mock(spec=Reexec)` stays | design §4.5, l. 300-307 |
| `stand-ins`, `dead-code`, `tiers`, `scenario-coverage` and the audit meta-tests stay as they are | design §6, l. 451-452 |
| Gates green at the end of the card; no `#` comments; docstrings state the contract only; the profile and `tests/architecture/test_rules.py` are not edited | plan, Global Constraints, l. 20-36 |
| Out of milestone scope: `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, `xarch`, any behaviour of `unlit` | design §10, l. 508-516 |

`uv run xarch where tests/architecture/test_fakes_are_edges.py` (run in explore): guard tier; may not import fakes;
test code from `tests/architecture/` only; litmus "reads the source tree and fails on a rule". So the file uses only
`ast`, `pathlib` and `pytest`, and imports nothing from `unlit` or `tests`.

## Observable behaviour

### What the guard reads

- **Fake classes.** Every file `tests/fakes/*.py` (not recursive; `__init__.py` included) is parsed with `ast`. The fake
  classes are the names of the **top-level** `class` statements whose name starts with `Fake`. Classes nested in a
  function or another class are not counted; top-level classes not starting with `Fake` (today `StoredCard`,
  `StoredComment`, `OutboxRow`, `ListedRun`, `StoredRun`) are not counted. The file name plays no part
  (`fake_git.py` holds `FakeGitPort`).
- **Mocked specs.** Every file matching `tests/modules/*/application/**/*.py` is parsed. A mocked spec is found for each
  call whose callee is the name `Mock` or an attribute ending in `.Mock` (`mock.Mock`, `unittest.mock.Mock`) and that
  has a keyword `spec=`. Its value is reduced to its last name: `Reexec` → `Reexec`, `ports.Reexec` → `Reexec`. A
  `spec=` value that is neither a name nor an attribute (a string, a call, a subscript) is reported as its source text
  (`ast.unparse`), so it can never match a listed name and the guard fails on it rather than skipping it.

### The lists (module-level tuples of `str`)

| Tuple | Contents today |
|---|---|
| `EDGES` | `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses` (10) |
| `LEGACY_RUNS` | `FakeSubtaskWalker`, `FakeWorkflowSteps`, `FakeRunSettings`, `FakeGraphRunner`, `FakeSubtaskDriver`, `FakeRunRecords`, `FakeOutboxRecords`, `FakeRunsBoard`, `FakeRunDetacher`, `FakeIsolationProbe` (10) |
| `LEGACY_WORKFLOW` | `FakeAgentLauncher`, `FakeRecordedRuns`, `FakeRepositoryLock`, `FakeSubtaskEngine`, `FakeStopCheck`, `FakeFiles`, `FakeDispatchFiles`, `FakeSuiteLogs`, `FakeScratch`, `FakeRepoDocReader`, `FakeRoleFiles` (11) |
| `LEGACY_SHARED` | `FakeBoardPort` (1; a `workflow` port, but every module's tests use it and Task 77 deletes it) |
| `LEGACY_HARNESS` | `FakeRunFolders`, `FakeLogTail`, `FakeProjectLocks` (3) |
| `LEGACY_BOARD` | `FakeCurrentProject`, `FakeCardRepo`, `FakeCommentRepo`, `FakeDocumentRepo`, `FakeIssueRepo`, `FakeRefRepo`, `FakeTagRepo`, `FakeBoardLoader`, `FakeDocumentBackups`, `FakeSourceFiles`, `FakeSnapshotFile` (11) |
| `LEGACY_PROJECTS` | `FakeProjectRepo`, `FakeDataFolder` (2) |
| `LEGACY_PROFILE` | `FakeProfileFile` (1) |
| `LEGACY_RUNSTORE` | `FakeStatusReader`, `FakeRunsReader`, `FakeEventsReader`, `FakeLogsReader`, `FakeWatchReader`, `FakeControlRequests`, `FakeRunHolds`, `FakeRunReads`, `FakeBackups`, `FakeAttemptFiles`, `FakeRepoFolders` (11) |
| `EDGE_MOCKS` | `Reexec` |
| `LEGACY_MOCKS` | `CheckpointJournal`, `DetachFiles`, `DocumentBackups`, `PhaseJournal`, `RunJournal`, `StepJournal`, `StoreFolders` (7, design §4.5) |

10 + 50 = 60, which is what `tests/fakes/` holds today (verified with an `ast` walk at HEAD `31371663`: 60 `Fake*`
top-level classes, all distinct). The mocked specs found today are exactly `EDGE_MOCKS ∪ LEGACY_MOCKS` (verified: 8
names, `Reexec` used 6 times).

### Outcomes

1. Today's tree: all tests of the file pass.
2. A new top-level `Fake*` class in `tests/fakes/` that is in no tuple: the class-equality test fails, and pytest's set
   diff names the extra class.
3. A name in a `LEGACY_*` tuple (or `EDGES`) whose class is gone: the same test fails and names the missing class. A
   card that deletes a fake must delete its name in the same commit.
4. A name listed twice, in one tuple or across two: the no-duplicate test fails.
5. A `Mock(spec=X)` in an application test with `X` not in `EDGE_MOCKS ∪ LEGACY_MOCKS`: the mock test fails and names
   `X`.
6. A name in `LEGACY_MOCKS` that no application test mocks any more: the mock-shrink test fails and names it. A card
   that removes the last such mock removes its name in the same commit (design §6, "the list only shrinks", applied to
   the mocks as well).
7. The guard does not import `unlit` or `tests`; it reads files only.

### The guard page

`docs/project/artifacts/guards/fakes-are-edges.md`, copied from `_template.md` with every section filled in the way
`no-wall-clock.md` is:

- **Title:** `# Guard: every fake is an edge or is listed as still to remove`, with the quote line kept.
- **Refuses:** a top-level `Fake*` class in `tests/fakes/` that is not an edge and not listed as still to remove; a
  listed name whose class is gone; a name listed twice; a `Mock(spec=...)` in `tests/modules/*/application/` whose spec
  is not `Reexec` or listed in `LEGACY_MOCKS`; a name in `LEGACY_MOCKS` nobody mocks.
- **Why:** tests run real code and fake only the edges (the outside world: child processes and the `claude` CLI,
  `git`, the clock and sleeping, random ids). A fake of `unlit`'s own code, disk or SQLite proves the fake, not the
  code, and drifts from the real adapter unnoticed.
- **Caught by:** `tests/architecture/test_fakes_are_edges.py`.
- **Standard:** Review only.
- **When it fires:** what each failure means and the fix: write the test over the real adapter built by `bootstrap/`
  (never add a fake for own code, disk or SQLite, never add a name to `EDGES` or a `LEGACY_*` tuple); when a card
  deletes a fake or the last mock of a port, delete its name from the tuple in the same commit. The `LEGACY_*` tuples
  and `LEGACY_MOCKS` only shrink; the milestone's last task deletes them. Never loosen the guard.

The page holds no personal path or private name (the repository is public).

## Tests

All in `tests/architecture/test_fakes_are_edges.py`, **guard tier**: they read the source tree and fail on a rule
(`xarch where` litmus), import no project code and run in milliseconds under `uv run pytest -q`.

| Test | Proves |
|---|---|
| `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` | `fake_classes() == set(EDGES) \| legacy()` (outcomes 1-3) |
| `test_no_fake_is_listed_twice` | the concatenation of `EDGES` and the eight `LEGACY_*` tuples has no repeat (outcome 4) |
| `test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move` | `mocked_specs() <= set(EDGE_MOCKS) \| set(LEGACY_MOCKS)` (outcome 5) |
| `test_every_mock_listed_as_still_to_move_is_still_mocked` | `set(LEGACY_MOCKS) <= mocked_specs()` (outcome 6) |
| `test_a_top_level_fake_class_is_found` (parametrized over sources) | the class detector, on an `ast` of a source string: `class FakeX:` found; `class StoredCard:` not; a `Fake*` class nested in a function or class not |
| `test_a_mock_spec_is_found_by_its_last_name` (parametrized) | the mock detector, on source strings: `Mock(spec=Reexec)` → `Reexec`; `Mock(spec=ports.Reexec)` → `Reexec`; `mock.Mock(spec=RunJournal)` → `RunJournal`; `Mock(spec="Reexec")` → `'Reexec'` (quoted, so never a listed name); `Mock()` and `Other(spec=X)` → nothing |

The detector self-tests follow `tests/architecture/test_one_fork_site.py` (parametrized sources over private helpers
that take an `ast` tree); they stop the walk from silently finding nothing and the guard passing for that reason.

The plan's three tests are kept by name; the mock-shrink test and the two detector self-tests are added by this spec
(design §6, "the list only shrinks"; plan l. 123 and l. 542 already have later cards remove a mock's name when its last
use goes). So plan Task 3 step 2's "Expected: 3 passed" becomes: 4 tests plus the parametrized cases of the two
detector tests, all passed (the plan states the count; the code wins).

Verification by hand (plan Task 3 step 2, not a test): delete one name from a `LEGACY_*` tuple, see the first test fail
naming it, put it back; the file ends unchanged.

## Out of scope

- Deleting or changing any fake, mock or test outside the new file: the batch tasks of the milestone.
- The guard's final form (deleting the `LEGACY_*` tuples and `LEGACY_MOCKS`, `FakeBoardPort`): plan Task 77. Task 77
  deletes `test_every_mock_listed_as_still_to_move_is_still_mocked` with `LEGACY_MOCKS`, as it deletes
  `test_no_fake_is_listed_twice` with the tuples; the guard page names that test so Task 77 finds it.
- Catching `MagicMock`, `NonCallableMock`, `create_autospec`, a positional spec or `spec_set=`: the card defines the
  guard on calls named `Mock` with `spec=`; none of the others appears in `tests/modules/*/application/` today. Task 77
  may widen it.
- Mocks outside `tests/modules/*/application/` (`tests/cli/`, adapter unit tests, `tests/acceptance/`): design §10.
- The profile's `fakes.only` list and the `stand-ins` guard (`architecture/unlit/unlit.yaml`): plan Task 1 only.
- An index of guard pages: none exists (`docs/project/testing.md` only says a project guard is written up from the
  template), so none is updated.
- `tests/scenario/`, `tests/soak/`, `xarch`, any code in `unlit/`.

## Notes for the planner

- One task suffices: the test file and the page, then the gates. Model the file on `test_one_fork_site.py` and
  `test_no_wall_clock.py`: module docstring `"""Guard: ..."""`, `PROJECT = Path(__file__).parents[2]`,
  `ast.parse(path.read_text(encoding="utf-8"))`, small private helpers with contract docstrings, no `#` comments.
- `legacy()` returns the union of the eight `LEGACY_*` tuples as a `set[str]`; `fake_classes()` and `mocked_specs()`
  return `set[str]`. Public names are those the card's interface fixes (`EDGES`, the `LEGACY_*` tuples, `EDGE_MOCKS`,
  `LEGACY_MOCKS`); later cards delete names from them by hand.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Commit message:
  `guard: every fake is an edge or is listed as still to remove`.

## Review Focus

1. A detector that finds nothing (wrong glob, wrong root, `**` not matching the files directly under `application/`)
   makes the subset test pass for the wrong reason: the detector self-tests and the equality test (60 classes) and the
   mock-shrink test (7 names found) pin it.
2. A `spec=` given as a string or expression silently skipped: reported by its source text instead.
3. A `Fake*` helper class nested inside a fake miscounted as a fake: only top-level classes count.
4. A stale `LEGACY_MOCKS` entry kept forever: the mock-shrink test.
5. The step-2 mutation left in the file: the file must end with all 50 legacy names.

---

# RC.03 guard: every fake is an edge or is listed as still to remove — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A guard test, `tests/architecture/test_fakes_are_edges.py`, that fails when `tests/fakes/` holds a `Fake*`
class that is neither one of the ten edges nor listed as still to remove, when a listed fake is gone, when a name is
listed twice, and when an application test mocks by `spec=` a port that is neither `Reexec` nor listed as still to
move (or a listed mock is no longer used); plus its guard page. It passes on today's tree.

**Architecture:** One guard-tier test file that reads the source tree with `ast` and `pathlib` only (no import of
`unlit` or `tests`), modelled on `tests/architecture/test_one_fork_site.py`: module-level tuples of names, small
private detectors over an `ast` tree, four tree tests and two parametrized detector self-tests. One Markdown page in
`docs/project/artifacts/guards/`, filled in from `_template.md` the way `no-wall-clock.md` is.

**Tech Stack:** Python 3.13 (`ast`, `pathlib`), `pytest`, `uv`, the gates `uv run pytest -q`, `uv run ruff check`,
`uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/rc-03-guard-every-fake-d1cd1b76.md` (prepended above). Parent design and plan:
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (§4.1-4.5, §6) and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Task 3).

## Global Constraints

- Only two files are added: `tests/architecture/test_fakes_are_edges.py` and
  `docs/project/artifacts/guards/fakes-are-edges.md` (plus the spec and this plan, committed by the workflow). No other
  file changes: no fake, mock, test, profile (`architecture/unlit/unlit.yaml`) or `tests/architecture/test_rules.py`.
- The guard imports only `ast`, `pathlib` and `pytest`; nothing from `unlit` or `tests` (guard tier, `xarch where`).
- No `#` comments in `tests/`; docstrings state the contract only.
- `ruff.toml`: line length 140; `PT006` wants `pytest.mark.parametrize("source, found", ...)` (a comma-separated
  string, not a tuple).
- Public names fixed by the card: `EDGES`, `LEGACY_RUNS`, `LEGACY_WORKFLOW`, `LEGACY_SHARED`, `LEGACY_HARNESS`,
  `LEGACY_BOARD`, `LEGACY_PROJECTS`, `LEGACY_PROFILE`, `LEGACY_RUNSTORE`, `EDGE_MOCKS`, `LEGACY_MOCKS`, and the
  helpers `legacy()`, `fake_classes()`, `mocked_specs()`, each returning `set[str]`.
- 10 edges + 50 legacy fakes = the 60 top-level `Fake*` classes in `tests/fakes/` at `31371663`; mocked specs today =
  `Reexec` + the 7 `LEGACY_MOCKS`.
- The repository is public: no personal path or private name in the page or the commit.
- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit subject `guard: every fake is an edge or is listed as still to remove`, with the `Plan-Hash` trailer.
- Never loosen the profile, a guard, a gate or an existing test.

## Review Focus

1. A detector that silently finds nothing (wrong root, a glob that misses files directly under `application/`): the
   guard's subset test would pass for the wrong reason. Pinned by the equality test (60 classes must be found), the
   mock-shrink test (all 7 `LEGACY_MOCKS` must be found) and the detector self-tests (Step 1 of Task 1).
2. A `spec=` given as a string (`Mock(spec="Reexec")`) or expression skipped instead of reported: pinned by the
   self-test case "a string, by its source text", which expects `"'Reexec'"` (quoted, so it never matches a listed
   name).
3. A `Fake*` helper class nested in a function or in another fake counted as a fake: pinned by the self-test cases
   "a fake class nested in a function" and "a fake class nested in a class".
4. A stale `LEGACY_MOCKS` entry kept forever: pinned by `test_every_mock_listed_as_still_to_move_is_still_mocked`.
5. The Step 5 mutation left in the file (a legacy name deleted and not restored): pinned by Step 5's `grep -c`, which
   must print `58`, and by the equality test in Step 5's re-run and Step 7's full pytest.

---

### Task 1: The guard `test_fakes_are_edges.py` and its page

**Files:**
- Create: `tests/architecture/test_fakes_are_edges.py`
- Create: `docs/project/artifacts/guards/fakes-are-edges.md`
- Read only (models): `tests/architecture/test_one_fork_site.py`, `docs/project/artifacts/guards/_template.md`,
  `docs/project/artifacts/guards/no-wall-clock.md`
- Test: `tests/architecture/test_fakes_are_edges.py` (it is the test)

**Interfaces:**
- Consumes: nothing from an earlier task. Base commit `31371663` (RC.02).
- Produces, for later cards of the milestone (they delete names by hand): module-level tuples of `str` `EDGES`,
  `LEGACY_RUNS`, `LEGACY_WORKFLOW`, `LEGACY_SHARED`, `LEGACY_HARNESS`, `LEGACY_BOARD`, `LEGACY_PROJECTS`,
  `LEGACY_PROFILE`, `LEGACY_RUNSTORE`, `EDGE_MOCKS`, `LEGACY_MOCKS`; functions `legacy() -> set[str]`,
  `fake_classes() -> set[str]`, `mocked_specs() -> set[str]`; tests
  `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`, `test_no_fake_is_listed_twice`,
  `test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move`,
  `test_every_mock_listed_as_still_to_move_is_still_mocked`, `test_a_top_level_fake_class_is_found`,
  `test_a_mock_spec_is_found_by_its_last_name`. Plan Task 77 deletes the `LEGACY_*` tuples, `LEGACY_MOCKS`,
  `test_no_fake_is_listed_twice` and `test_every_mock_listed_as_still_to_move_is_still_mocked`.

- [ ] **Step 0: Baseline: gates green, keep the Plan-Hash**

```bash
mkdir -p /tmp/rc03
git status --short
uv run ruff check
uv run xarch check --strict 2>&1 | grep -E "^OK|violation"
timeout 900 uv run pytest -q > /tmp/rc03/pytest-before.txt 2>&1; tail -1 /tmp/rc03/pytest-before.txt
git log --format='%h %s %(trailers:key=Plan-Hash)' -3
```

Expected: `git status` shows no change under `tests/` or `docs/project/`; ruff prints `All checks passed!`; xarch prints
`OK: no violations`; pytest ends `N passed` (note `N`, and any `skipped`/`deselected` counts). Keep the `<hex>` of the
newest `Plan-Hash` on this branch (the commit of this spec and plan, made by the workflow) for Step 8.

- [ ] **Step 1: Write the failing tests**

Create `tests/architecture/test_fakes_are_edges.py` with exactly this content (the tests first; the lists and helpers
come in Step 3):

```python
"""Guard: every `Fake*` class in `tests/fakes/` is an edge or is listed as still to remove, and an integration test
mocks by `spec=` only the edge `Reexec` or a port listed as still to move."""

import ast
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]


def test_every_fake_is_an_edge_or_is_listed_as_still_to_remove():
    assert fake_classes() == set(EDGES) | legacy()


def test_no_fake_is_listed_twice():
    listed = [name for names in (EDGES, *_LEGACY_TUPLES) for name in names]
    assert [name for name in listed if listed.count(name) > 1] == []


def test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move():
    assert mocked_specs() - set(EDGE_MOCKS) - set(LEGACY_MOCKS) == set()


def test_every_mock_listed_as_still_to_move_is_still_mocked():
    assert set(LEGACY_MOCKS) - mocked_specs() == set()


@pytest.mark.parametrize("source, found", [
    pytest.param("class FakeX:\n    pass\n", {"FakeX"}, id="a top-level fake class"),
    pytest.param("class StoredCard:\n    pass\n", set(), id="a top-level class not named Fake"),
    pytest.param("def make():\n    class FakeY:\n        pass\n", set(), id="a fake class nested in a function"),
    pytest.param("class FakeZ:\n    class FakeInner:\n        pass\n", {"FakeZ"}, id="a fake class nested in a class"),
])
def test_a_top_level_fake_class_is_found(source, found):
    assert _top_level_fakes(ast.parse(source)) == found


@pytest.mark.parametrize("source, found", [
    pytest.param("Mock(spec=Reexec)\n", {"Reexec"}, id="a name"),
    pytest.param("Mock(spec=ports.Reexec)\n", {"Reexec"}, id="an attribute"),
    pytest.param("mock.Mock(spec=RunJournal)\n", {"RunJournal"}, id="Mock through its module"),
    pytest.param("Mock(spec=\"Reexec\")\n", {"'Reexec'"}, id="a string, by its source text"),
    pytest.param("Mock()\n", set(), id="no spec"),
    pytest.param("Other(spec=X)\n", set(), id="not Mock"),
])
def test_a_mock_spec_is_found_by_its_last_name(source, found):
    assert _mock_specs(ast.parse(source)) == found
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: FAIL, 14 tests failed (4 tree tests and 10 parametrized cases), each with
`NameError: name '...' is not defined` (`fake_classes`, `EDGES`, `_top_level_fakes`, `_mock_specs`, ...).

- [ ] **Step 3: Write the lists and the detectors**

Replace the whole file `tests/architecture/test_fakes_are_edges.py` with exactly this content (the tests of Step 1 are
unchanged at the bottom):

```python
"""Guard: every `Fake*` class in `tests/fakes/` is an edge or is listed as still to remove, and an integration test
mocks by `spec=` only the edge `Reexec` or a port listed as still to move."""

import ast
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
FAKES = PROJECT / "tests" / "fakes"
APPLICATION_TESTS = "tests/modules/*/application/**/*.py"

EDGES = (
    "FakeClock",
    "FakeIdSource",
    "FakeSleeper",
    "FakePolls",
    "FakeGitPort",
    "FakeCommandRunner",
    "FakeProcessLauncher",
    "FakeProbeRunner",
    "FakeDetacher",
    "FakeProcesses",
)

LEGACY_RUNS = (
    "FakeSubtaskWalker",
    "FakeWorkflowSteps",
    "FakeRunSettings",
    "FakeGraphRunner",
    "FakeSubtaskDriver",
    "FakeRunRecords",
    "FakeOutboxRecords",
    "FakeRunsBoard",
    "FakeRunDetacher",
    "FakeIsolationProbe",
)

LEGACY_WORKFLOW = (
    "FakeAgentLauncher",
    "FakeRecordedRuns",
    "FakeRepositoryLock",
    "FakeSubtaskEngine",
    "FakeStopCheck",
    "FakeFiles",
    "FakeDispatchFiles",
    "FakeSuiteLogs",
    "FakeScratch",
    "FakeRepoDocReader",
    "FakeRoleFiles",
)

LEGACY_SHARED = ("FakeBoardPort",)

LEGACY_HARNESS = (
    "FakeRunFolders",
    "FakeLogTail",
    "FakeProjectLocks",
)

LEGACY_BOARD = (
    "FakeCurrentProject",
    "FakeCardRepo",
    "FakeCommentRepo",
    "FakeDocumentRepo",
    "FakeIssueRepo",
    "FakeRefRepo",
    "FakeTagRepo",
    "FakeBoardLoader",
    "FakeDocumentBackups",
    "FakeSourceFiles",
    "FakeSnapshotFile",
)

LEGACY_PROJECTS = (
    "FakeProjectRepo",
    "FakeDataFolder",
)

LEGACY_PROFILE = ("FakeProfileFile",)

LEGACY_RUNSTORE = (
    "FakeStatusReader",
    "FakeRunsReader",
    "FakeEventsReader",
    "FakeLogsReader",
    "FakeWatchReader",
    "FakeControlRequests",
    "FakeRunHolds",
    "FakeRunReads",
    "FakeBackups",
    "FakeAttemptFiles",
    "FakeRepoFolders",
)

EDGE_MOCKS = ("Reexec",)

LEGACY_MOCKS = (
    "CheckpointJournal",
    "DetachFiles",
    "DocumentBackups",
    "PhaseJournal",
    "RunJournal",
    "StepJournal",
    "StoreFolders",
)

_LEGACY_TUPLES = (
    LEGACY_RUNS,
    LEGACY_WORKFLOW,
    LEGACY_SHARED,
    LEGACY_HARNESS,
    LEGACY_BOARD,
    LEGACY_PROJECTS,
    LEGACY_PROFILE,
    LEGACY_RUNSTORE,
)


def _top_level_fakes(tree: ast.Module) -> set[str]:
    """The names of the module's top-level `class` statements that start with `Fake`."""
    return {node.name for node in tree.body if isinstance(node, ast.ClassDef) and node.name.startswith("Fake")}


def _is_mock(function: ast.expr) -> bool:
    """Whether a callee is the name `Mock` or an attribute named `Mock` (`mock.Mock`, `unittest.mock.Mock`)."""
    return (isinstance(function, ast.Name) and function.id == "Mock") or (
        isinstance(function, ast.Attribute) and function.attr == "Mock")


def _spec_name(value: ast.expr) -> str:
    """The last name of a `spec=` value that is a name or an attribute, else the value's source text."""
    if isinstance(value, ast.Name):
        return value.id
    if isinstance(value, ast.Attribute):
        return value.attr
    return ast.unparse(value)


def _mock_specs(tree: ast.AST) -> set[str]:
    """The spec of every `Mock(spec=...)` call in the tree, by `_spec_name`."""
    return {
        _spec_name(keyword.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and _is_mock(node.func)
        for keyword in node.keywords
        if keyword.arg == "spec"
    }


def legacy() -> set[str]:
    """Every fake listed as still to remove, across the `LEGACY_*` tuples."""
    return {name for names in _LEGACY_TUPLES for name in names}


def fake_classes() -> set[str]:
    """Every top-level `Fake*` class of the files directly in `tests/fakes/`."""
    return {name for path in FAKES.glob("*.py") for name in _top_level_fakes(ast.parse(path.read_text(encoding="utf-8")))}


def mocked_specs() -> set[str]:
    """Every spec mocked by `Mock(spec=...)` in `tests/modules/*/application/`, at any depth."""
    return {spec for path in PROJECT.glob(APPLICATION_TESTS) for spec in _mock_specs(ast.parse(path.read_text(encoding="utf-8")))}


def test_every_fake_is_an_edge_or_is_listed_as_still_to_remove():
    assert fake_classes() == set(EDGES) | legacy()


def test_no_fake_is_listed_twice():
    listed = [name for names in (EDGES, *_LEGACY_TUPLES) for name in names]
    assert [name for name in listed if listed.count(name) > 1] == []


def test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move():
    assert mocked_specs() - set(EDGE_MOCKS) - set(LEGACY_MOCKS) == set()


def test_every_mock_listed_as_still_to_move_is_still_mocked():
    assert set(LEGACY_MOCKS) - mocked_specs() == set()


@pytest.mark.parametrize("source, found", [
    pytest.param("class FakeX:\n    pass\n", {"FakeX"}, id="a top-level fake class"),
    pytest.param("class StoredCard:\n    pass\n", set(), id="a top-level class not named Fake"),
    pytest.param("def make():\n    class FakeY:\n        pass\n", set(), id="a fake class nested in a function"),
    pytest.param("class FakeZ:\n    class FakeInner:\n        pass\n", {"FakeZ"}, id="a fake class nested in a class"),
])
def test_a_top_level_fake_class_is_found(source, found):
    assert _top_level_fakes(ast.parse(source)) == found


@pytest.mark.parametrize("source, found", [
    pytest.param("Mock(spec=Reexec)\n", {"Reexec"}, id="a name"),
    pytest.param("Mock(spec=ports.Reexec)\n", {"Reexec"}, id="an attribute"),
    pytest.param("mock.Mock(spec=RunJournal)\n", {"RunJournal"}, id="Mock through its module"),
    pytest.param("Mock(spec=\"Reexec\")\n", {"'Reexec'"}, id="a string, by its source text"),
    pytest.param("Mock()\n", set(), id="no spec"),
    pytest.param("Other(spec=X)\n", set(), id="not Mock"),
])
def test_a_mock_spec_is_found_by_its_last_name(source, found):
    assert _mock_specs(ast.parse(source)) == found
```

Notes for the implementer:
- `FAKES.glob("*.py")` is not recursive, and includes `__init__.py`: the spec reads every file directly in
  `tests/fakes/`.
- `PROJECT.glob("tests/modules/*/application/**/*.py")`: `**` matches zero or more folders, so files directly in
  `application/` are read too.
- `_spec_name` returns `ast.unparse(value)` for a value that is not a name or attribute, so a string spec comes back as
  `'Reexec'` with its quotes and fails the subset test rather than being skipped.
- Each tree test compares sets, so a failure prints pytest's set diff naming the offending class or spec.

- [ ] **Step 4: Run the tests to verify they pass, and lint them**

```bash
timeout 300 uv run pytest -q tests/architecture/test_fakes_are_edges.py
uv run ruff check tests/architecture/test_fakes_are_edges.py
```

Expected: `14 passed`; ruff `All checks passed!`. If the equality test fails, read the set diff: a name in
"Extra items in the left set" is a class in `tests/fakes/` missing from the lists, one in "the right set" a listed name
with no class. The spec's lists were verified against `31371663`; if the tree differs, stop and report it instead of
editing a tuple to fit.

- [ ] **Step 5: Prove the ratchet by hand, then restore**

```bash
cp tests/architecture/test_fakes_are_edges.py /tmp/rc03/guard.py
python3 - <<'PYEOF'
from pathlib import Path
path = Path("tests/architecture/test_fakes_are_edges.py")
text = path.read_text(encoding="utf-8")
assert text.count('    "FakeRoleFiles",\n') == 1
path.write_text(text.replace('    "FakeRoleFiles",\n', ""), encoding="utf-8")
PYEOF
timeout 300 uv run pytest -q tests/architecture/test_fakes_are_edges.py 2>&1 | grep -E "Extra items|'FakeRoleFiles'|passed|failed"
cp /tmp/rc03/guard.py tests/architecture/test_fakes_are_edges.py
grep -c '^    "Fake' tests/architecture/test_fakes_are_edges.py
timeout 300 uv run pytest -q tests/architecture/test_fakes_are_edges.py
```

Expected: the mutated run prints `E         Extra items in the left set:`, `E         'FakeRoleFiles'` and
`1 failed, 13 passed`; after the restore, `grep -c` prints `58` (the 60 names minus `FakeBoardPort` and
`FakeProfileFile`, which sit on one line each as one-element tuples) and the run prints `14 passed`.

- [ ] **Step 6: Write the guard page**

Create `docs/project/artifacts/guards/fakes-are-edges.md` with exactly this content:

```markdown
# Guard: every fake is an edge or is listed as still to remove

> What does this guard refuse, and why?

## Refuses

A top-level `Fake*` class in `tests/fakes/` that is not an edge (`EDGES`) and not listed as still to remove (a
`LEGACY_*` tuple); a listed name whose class is gone; a name listed twice; a `Mock(spec=...)` in
`tests/modules/*/application/` whose spec is not `Reexec` (`EDGE_MOCKS`) or listed in `LEGACY_MOCKS`; and a name in
`LEGACY_MOCKS` that no application test mocks any more.

## Why

Tests run real code and fake only the edges: the outside world, that is child processes and the `claude` CLI, `git`,
the clock and sleeping, and random ids. A fake of `unlit`'s own code, of disk or of SQLite proves the fake, not the
code, and drifts from the real adapter unnoticed.

## Caught by

`tests/architecture/test_fakes_are_edges.py`

## Standard

Review only.

## When it fires

- `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`, "Extra items in the left set": a new fake. Write the
  test over the real adapter built by `bootstrap/` instead. Never add a fake for own code, disk or SQLite, and never
  add a name to `EDGES` or to a `LEGACY_*` tuple.
- The same test, "Extra items in the right set": a listed fake whose class is gone. Delete its name from its `LEGACY_*`
  tuple in the same commit that deletes the class.
- `test_no_fake_is_listed_twice`: delete the second listing.
- `test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move`: a new mock of a port. Run the real
  adapter instead; never add a name to `EDGE_MOCKS` or `LEGACY_MOCKS`. A spec shown in quotes or as an expression is a
  `spec=` that is not a class name: pass the class.
- `test_every_mock_listed_as_still_to_move_is_still_mocked`: the last mock of a port is gone. Delete its name from
  `LEGACY_MOCKS` in the same commit.

The `LEGACY_*` tuples and `LEGACY_MOCKS` only shrink. The milestone's last task deletes them, with
`test_no_fake_is_listed_twice` and `test_every_mock_listed_as_still_to_move_is_still_mocked`. Never loosen the guard.
```

- [ ] **Step 7: Run the gates**

```bash
uv run ruff check
uv run xarch check --strict 2>&1 | grep -E "^OK|violation"
timeout 900 uv run pytest -q > /tmp/rc03/pytest-after.txt 2>&1; tail -1 /tmp/rc03/pytest-after.txt
git status --short
```

Expected: ruff `All checks passed!`; xarch `OK: no violations`; pytest ends with `N + 14 passed` (the `N` of Step 0
plus 14) and the same skipped/deselected counts; `git status` lists exactly the two new files (and the spec and plan if
the workflow has not committed them yet: leave those alone, do not add them).

- [ ] **Step 8: Commit**

Replace `<hex>` with the value kept in Step 0.

```bash
git add tests/architecture/test_fakes_are_edges.py docs/project/artifacts/guards/fakes-are-edges.md
git commit -F - <<'MSGEOF'
guard: every fake is an edge or is listed as still to remove

tests/architecture/test_fakes_are_edges.py fails when tests/fakes/
holds a top-level Fake* class that is not one of the ten edges and not
in a LEGACY_* tuple, when a listed fake is gone, when a name is listed
twice, when an application test mocks by spec= a port that is not
Reexec or in LEGACY_MOCKS, and when a LEGACY_MOCKS name is no longer
mocked. The lists only shrink; it passes on today's tree.

Beyond the parent plan's three tests: the mock-shrink test and two
detector self-tests, so a detector that finds nothing cannot pass.

Plan-Hash: <hex>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSGEOF
git log -1 --format='%h %s %(trailers:key=Plan-Hash)'
```

Expected: the commit is created; the last line prints its short hash, the subject and `Plan-Hash: <hex>`.

---

## Self-review against the spec

- What the guard reads: fake classes (top-level, `Fake*`, every file directly in `tests/fakes/`) in `_top_level_fakes`
  and `fake_classes`; mocked specs (`Mock`/`*.Mock`, keyword `spec=`, last name or source text) in `_is_mock`,
  `_spec_name`, `_mock_specs`, `mocked_specs` (Step 3).
- The lists: every tuple of the spec's table, with the same names and counts (10, 10, 11, 1, 3, 11, 2, 1, 11; 1; 7).
- Outcomes 1-3: `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`; 4: `test_no_fake_is_listed_twice`;
  5: `test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move`; 6:
  `test_every_mock_listed_as_still_to_move_is_still_mocked`; 7: the imports of Step 3 (`ast`, `pathlib`, `pytest`).
- Detector self-tests: every case of the spec's table, plus "a fake class nested in a class" (the spec names both
  nestings). The subset/shrink tests assert a set difference `== set()` so pytest names the offending spec.
- The guard page: every section of `_template.md`, with the spec's Refuses, Why, Caught by, Standard and When it fires;
  it names the two tests Task 77 deletes. No personal path or name.
- Hand verification of plan Task 3 step 2: Step 5, with the restore checked by `grep -c` and a re-run.
- Out of scope: no other file changes (Step 7's `git status`).
- Dry run while writing this plan: the Step 3 file was placed at `tests/architecture/test_fakes_are_edges.py` on
  `31371663`: `14 passed`, ruff clean, `xarch check --strict` `OK: no violations`; with `FakeRoleFiles` deleted, one
  failure naming `'FakeRoleFiles'`; the file was then removed.
<!-- task-pipeline: validated -->
