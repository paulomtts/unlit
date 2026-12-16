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
