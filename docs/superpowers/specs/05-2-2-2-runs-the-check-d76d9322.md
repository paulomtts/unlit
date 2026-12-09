# 05.2.2.2 runs: the check use case

Card `d76d9322`, the second subtask of story S2 ("The check command", `963c6291`) of milestone M05.2 ("card rules"),
blocked by 05.2.2.1 (`fe4c68e5`, the shape check service). The parent design is
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited below as "design l. N"; the milestone plan is
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, cited as "plan l. N".

This card gives `ShapeCheckService` its use case: a command object, two result variants, the controller's method that
turns the service's answer and refusals into them, and the wiring that builds the service. No command reaches it yet:
card 05.2.2.3 does (design l. 264-265).

The card, the design (sections 4.3, 4.4) and the code agree; the explorer found no conflict, and none is settled here.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| `CheckShape(repo_dir, milestone=None)` in `unlit/modules/runs/contract/commands.py` | design l. 194 |
| `ShapeChecked(data)`, `CheckRefused(kind, message)`, `CheckResult` in `unlit/modules/runs/contract/results.py` | design l. 195 |
| `RunsController.check(cmd: CheckShape) -> CheckResult`, the service given as the keyword `check`, wired in `unlit/bootstrap/app.py` | design l. 196 |
| `RecordsRefusedError` → `CheckRefused(error.kind, error.message)`; `BoardError` → `CheckRefused("BoardError", str(error))`; a `ValueError` → `CheckRefused(type(error).__name__, str(error))`; anything else propagates; the service raises and builds no envelope | design l. 199-202 |
| The refusal kinds and texts are the service's: the store's kind and message, `BoardError`, `MilestoneNotFoundError`, `DependencyCycleError`, `CensusOrderError`, `CardShapeError` | design l. 173-181 |
| An answer is `{"milestones": [{"milestone_id", "title"}, ...]}`, passed through unchanged | design l. 165-171 |
| One new command and its two result variants; no new error type, exit code, event or flag | design l. 217-218; card |
| Nothing is written by `check` or its refusal | design l. 219-220 |
| The controller keyword is passed in `bootstrap/app.py` and in the tests' one controller helper in this card, so the tree is green with it alone | design l. 264-265; plan l. 97-103 |
| Tests: `tests/modules/runs/application/test_check.py`, integration tier, one Given/When/Then table with rows `checked`, `records-refused`, `board-failed`, `milestone-not-found`, `census-order`, `dependency-cycle`, `card-shape`, and `test_an_error_that_is_no_refusal_propagates` | design l. 235; plan l. 105-107; card |
| A refusal's test is written before its code and fails for the right reason; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | design l. 241; `CLAUDE.md`; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only | `CLAUDE.md` |
| Placement by the profile: `uv run xarch where <path>` before any new file | design l. 188-190; `AGENTS.md` |
| Gates green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/contract/commands.py`: `CheckShape`.
2. `unlit/modules/runs/contract/results.py`: `ShapeChecked`, `CheckRefused`, `CheckResult`.
3. `unlit/modules/runs/contract/__init__.py`: the four names imported and listed in `__all__`.
4. `unlit/modules/runs/application/controller.py`: the keyword-only argument `check: ShapeCheckService` and the method
   `check`.
5. `unlit/bootstrap/app.py`: `ShapeCheckService(records, board_port)` built in the runs builder and passed as `check=`
   to the one `RunsController(...)` there.
6. `tests/modules/runs/application/helpers.py`: `controller(rig)` passes `check=ShapeCheckService(rig.records,
   rig.board)`; its docstring names that the shape checks read `rig.records` and `rig.board`.
7. `tests/modules/runs/application/test_check.py` (new): section 5.

Out of scope:

- `ShapeCheckService` and its tests (card 05.2.2.1): read, never changed.
- The command `unlit/cli/commands/check.py`, its registration, any help text, the root help, the replay's help pin and
  the deviations' help section (card 05.2.2.3; design l. 197, l. 204-213).
- The CLI unit test and the acceptance tests (`tests/cli/commands/test_check.py`, `tests/acceptance/test_check.py`;
  card 05.2.2.3; design l. 236-238).
- The card run's refusal (card 05.2.1.1, design section 3).
- `README.md` and every other doc (card 05.2.3.1; design l. 268).
- Any edit to `domain/errors.py`, `tests/fakes/`, `board_seeds.py`, `story_rig.py` or `builders.py`, and to the texts
  any reused function gives.
- Everything of design section 9 (l. 301-308).

## 3. Behaviour

### 3.1 The command object

`CheckShape` is a frozen dataclass with `repo_dir: Path` and `milestone: str | None = None`. Its docstring, in the
style of `ResetRun`'s: check that the board of the repository `repo_dir` (as typed) has the shape a run accepts, for
the milestone `milestone` names (an id or a title substring) or, when `None`, for every open milestone; plan nothing.

### 3.2 The results

- `ShapeChecked`, frozen, `data: dict[str, object]`: the board passed; `data` is the answer, with `milestones` (each
  `milestone_id` and `title`, in judged order; empty when no milestone is open).
- `CheckRefused`, frozen, `kind: str`, `message: str`: the check refused the board or could not read it, and nothing
  was written: `kind` is the envelope's error type, `message` its text.
- `CheckResult = ShapeChecked | CheckRefused`, followed by a string docstring ("What checking a board's shape
  answers.").

All three classes and the alias are importable from `unlit.modules.runs.contract`.

### 3.3 The controller

`RunsController.__init__` takes one more keyword-only argument, `check: ShapeCheckService`, stored under a private
name that does not shadow the method.

`RunsController.check(cmd: CheckShape) -> CheckResult` calls the service once with `cmd.repo_dir` (as typed, not
resolved) and `cmd.milestone`, and answers:

| The service | The answer |
|---|---|
| returns `data` | `ShapeChecked(data)`, `data` unchanged |
| raises `RecordsRefusedError` | `CheckRefused(error.kind, error.message)` |
| raises `BoardError` | `CheckRefused("BoardError", str(error))` |
| raises a `ValueError` (`MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`) | `CheckRefused(type(error).__name__, str(error))` |
| raises anything else | the exception propagates, unchanged |

`RecordsRefusedError` and `BoardError` are `RuntimeError`s, not `ValueError`s, so the three clauses cannot overlap.
The method writes nothing and reads no clock, setting or run of its own.

Its docstring states that contract in the style of `reset`'s: what it answers in each variant, the kinds
(`MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `BoardError`, and the store's
own with its message alone), that nothing is written, and that any other exception propagates.

### 3.4 The wiring

`unlit/bootstrap/app.py` builds `ShapeCheckService(records, board_port)` from the same records and runs-board adapter
the other runs services of the builder use, and passes it as `check=`. With this card alone no command calls
`RunsController.check`; every existing command behaves as before.

## 4. Errors and edges

- A `ValueError` raised by the service that is not one of the four named kinds would still answer `CheckRefused` with
  its class name; the service raises none today, and the design's rule (design l. 200-201) is by base class, so the
  controller catches by base class.
- A `RuntimeError` that is neither `RecordsRefusedError` nor `BoardError` (and any `KeyError`, `OSError`, ...)
  propagates: the caller's crash path handles it, as for every other use case.
- The service's `CardShapeError` text for several milestones contains newlines; `CheckRefused.message` carries it
  verbatim.

## 5. Tests

All in `tests/modules/runs/application/test_check.py`, the integration tier (`uv run xarch where` gives it: it mirrors
`application/controller.py`, drives the real controller and services over `tests/fakes/`, and asserts on the result).
Module docstring: `"""Use case: check that a board has the shape a run accepts, and plan nothing."""`. Shape copied
from `tests/modules/runs/application/test_reset.py`: `rig = a_bare_rig()`, then `rig.records =
FakeRunRecords(rig.journal, ...)` and the board seeded through `rig.board.board` (seeds and texts from
`tests/modules/runs/application/services/board_seeds.py`, ids from `a_plan_id`), then `controller(rig).check(cmd)`.

`a_bare_rig()`'s board already holds the open root `MILESTONE` (titled `MILESTONE_TITLE`, no story). No row calls
`seed_milestone` again: `FakeBoardPort.add_card` raises `AssertionError` on a duplicate id. Each row adds only what is
listed below to that board.

### 5.1 `test_check`: one Given/When/Then table

| id | Given | When | Then |
|---|---|---|---|
| `checked` | a chained milestone (`seed_story(board, MILESTONE, 1, subtasks=2)`) | `CheckShape(FOLDER, MILESTONE)` | `ShapeChecked({"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]})` |
| `records-refused` | `located=RecordsRefusedError("RepoDirError", REPO_DIR)` | `CheckShape(FOLDER)` | `CheckRefused("RepoDirError", REPO_DIR)` |
| `board-failed` | `rig.board.down = True` | `CheckShape(FOLDER)` | `CheckRefused("BoardError", "the board is down")` |
| `milestone-not-found` | the chained milestone | `CheckShape(FOLDER, "nothing like it")` | `CheckRefused("MilestoneNotFoundError", <find_milestone's text>)` |
| `census-order` | two stories under `MILESTONE` that block each other | `CheckShape(FOLDER, MILESTONE)` | `CheckRefused("CensusOrderError", <flatten_milestone's text>)` |
| `dependency-cycle` | two more open milestones blocking each other (`seed_board_milestone`, 902 and 903) | `CheckShape(FOLDER)` | `CheckRefused("DependencyCycleError", <board_levels' text>)` |
| `card-shape` | an unchained story under `MILESTONE` (`seed_misshapen_story(board, MILESTONE, 1, "unchained")`) | `CheckShape(FOLDER, MILESTONE)` | `CheckRefused("CardShapeError", shape_refusal(...))` |

Each row's `given` holds the keyword arguments of `FakeRunRecords` and a named function that takes `rig.board` (the
`FakeRunsBoard`, so it can seed `rig.board.board` or set `down`). The columns are `given`, `when`, `then`, each row a
literal `pytest.param` with an `id`, and the test body has no branch or loop (`docs/project/testing.md`, section 5.2). The expected texts are pinned as literals or built from
`board_seeds.py`'s helpers exactly as `test_shape_check_service.py` pins them (for example `"no milestone card
matching \"nothing like it\" — root cards are: ..."`), never recomputed by calling the function under test. Why
integration: the row proves the controller's mapping over the real service, the only place both meet before the CLI.

### 5.2 `test_an_error_that_is_no_refusal_propagates`

Given a runs board whose `roots` raises `RuntimeError("not a refusal")` (a subclass of `FakeRunsBoard` defined in the
test file, overriding the public `roots`, assigned to `rig.board` before `controller(rig)`), when `check` is called,
then `pytest.raises(RuntimeError, match="not a refusal")`. `RuntimeError` is chosen because it is the base of both
caught refusals: it proves the clauses catch the subclasses only. Integration tier, for the reason above.

### 5.3 `test_a_check_locates_the_folder_as_given`

Given a chained milestone, when `check(CheckShape(FOLDER, MILESTONE))`, then `rig.records.located_from == [FOLDER]`:
the folder reaches the store as typed. Integration tier; same shape as `test_a_reset_locates_the_folder_as_given`.

### 5.4 Order and existing tests

Each test is written first and run red (the import of `CheckShape` fails, then the method is missing) before the code.
No existing test changes; adding `check=` in `helpers.py` keeps every existing controller test green. Any existing test
that turns red is a stop: the design (section 3.4) names only two tests the milestone turns, and neither is this card's.

## 6. Done when

- The table, the propagation test and the locate test pass; they failed before the code for the reason above.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- `ShapeCheckService`, its tests, the fakes and the seeds are byte-identical to the card's base.
