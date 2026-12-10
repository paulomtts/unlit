# RC.14 tests(board): `wired.py` and `list_tags` run the real code

Card `601c5afe`, the first card of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story
C, Task 14, with "The migration recipe" applied to one file.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is
`docs/superpowers/plans/2026-12-09-real-code-tests.md` on the same branch.

## 1. Goal

The board's integration tier gets its real-code test rig: `tests/modules/board/application/wired.py`, beside the old
`helpers.py`. `test_list_tags.py` moves onto it. It drives `list_tags` through the real `BoardController` that
`bootstrap/` builds. SQLite and disk are real and in the sandbox. Only the edges are fake. All 11 ids stay.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Each module has `wired(**given)` and `controller(**given)` in `tests/modules/<module>/application/wired.py`. They call `wired_app`, write the starting state through the real controllers and `App.ports`, and keep the table keyword names where the state means the same thing. The file is new beside the old `helpers.py`. | design 5.3, l.398-401 |
| Each module's `application/conftest.py` calls `fresh_sandbox()` in an autouse fixture. | design 5.3, l.393-395 |
| `wired_app` is `build_app(Settings(data_dir=DATA / "unlit", author=author), fakes.edges())`. | design 5.3, l.396 |
| `wired(...)` may call `wired_app` and write state. It may not build a service or an adapter of another module. | design 9, l.503 |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:`. | design 7, l.459-468 |
| An assertion on a fake of own code becomes an assertion on the `Result` or on a real read. | design 7, l.461-463 |
| Disk and SQLite are real, in the sandbox. No fake for `unlit`'s own code. The board's eleven fakes are classified as "removed". | design 4.2-4.4, l.230-299 |
| Report any test over 1 s from `--durations=10`. | design 8, l.485-487 |
| `Wired` holds `board: BoardController` and `app: App`. Projects are registered, cards and entities are written through `app.ports.board`, and every root is under `SANDBOX`. | plan, Story C "Interfaces" |

## 3. What exists now (verified in this checkout)

- `tests/fakes/edges.py` provides `SANDBOX`, `DATA`, `REPO`, `fresh_sandbox()`, `fake_edges(*, now, real_git,
  **fakes)` and `wired_app(fakes, *, author)`. No module has a `wired.py` yet. This card writes the first one.
- `tests/modules/projects/application/conftest.py` is the conftest to copy: a module docstring and an autouse fixture
  `_empty_sandbox` that calls `fresh_sandbox()`. `tests/modules/board/application/` has no `conftest.py`.
- `uv run xarch where tests/modules/board/application/wired.py`: support, integration tier. It may import board's
  `application/controller.py`, `services/`, `logic/`, `domain/`, `ports/`, `contract/`, `kernel/` and `bootstrap/`. It
  may import `tests/fakes/`. It may import test code only from `tests/modules/board/`. **It may not import
  `unlit.modules.projects`**, so it cannot build `InitProject` or a projects `Project`.
- `App.ports.projects.repo` is `DbProjectRepo`. Its `register(project)` reads only `project.id`, `.name`,
  `.root_path` and `.created_at`. The board's `ProjectRecord` (`unlit/modules/board/domain/published.py`) has the same
  four fields, in the same order.
- The real current project comes from the command's `cwd`: `ProjectsCurrentProject.at(cwd)` →
  `projects.find_current` → the deepest registered root at or above `cwd`, found by string walk-up. The folder does
  not need to exist on disk.
- Foreign keys are on. `entities.project_id` references `projects(id)`. `cards.id`, `documents.id` and
  `tags.entity_id` reference `entities(id)`. `documents` is `UNIQUE (project_id, source_path)` and
  `UNIQUE (project_id, stem)`.
- `tests/modules/board/builders.py` has `ROOT = /r/home` and `AWAY_ROOT = /r/away`, which are not under `SANDBOX`. 27
  files that are not migrated yet use it. It does not change in this card.

## 4. Behavior: `tests/modules/board/application/wired.py`

### 4.1 Public names

- `ROOT: Path = REPO / "home"` and `AWAY_ROOT: Path = REPO / "away"`. They are the sandbox roots of `HOME` and `AWAY`.
  Neither one is above the other.
- `HOME_RECORD` and `AWAY_RECORD`: board `ProjectRecord`s with the id, name and `created_at` of
  `builders.HOME_RECORD` and `builders.AWAY_RECORD`, and with `root_path` set to `str(ROOT)` and `str(AWAY_ROOT)`.
- `@dataclass(frozen=True) class Wired`: `board: BoardController`, `app: App`.
- `wired(*, registered=(HOME_RECORD, AWAY_RECORD), cards=(), others=(), tags=(), now=builders.NOW,
  ids=(builders.AN_ID,), author="alice") -> Wired`.
- `controller(**given) -> BoardController`, which is `wired(**given).board`.

Each public name has a docstring that gives the contract only. There are no `#` comments.

### 4.2 What `wired(...)` does, in this order

1. It builds `app = wired_app(fake_edges(clock=FakeClock(now), ids=FakeIdSource(*ids)), author=author)`.
2. It writes each `registered` record with `app.ports.projects.repo.register(record)`. This passes a board
   `ProjectRecord` structurally (see section 6, D1).
3. It writes each `(project_id, card)` of `cards` with `app.ports.board.cards.add(project_id, card)`.
4. It writes each `others` row `(project_id, entity_id, kind, title, status)`:
   - `"document"`: `app.ports.board.documents.add(project_id, Document(id=entity_id, title=title,
     source_path=f"{entity_id}.md", stem=entity_id, content_hash=<sha256 of b"">, created_at=OLD, updated_at=OLD))`.
     The id is unique, so the stem and the source path are unique in each project.
   - Any other kind raises `ValueError` that names the kind. This guard is the one branch `test_list_tags` does not
     reach; it stops a later card from passing an `issue` row that is silently dropped.
5. It writes each `(entity_id, tag)` of `tags` with `app.ports.board.tags.add(entity_id, (tag,))`.
6. It returns `Wired(board=app.board, app=app)`.

The order is required by the foreign keys: projects first, then entities, then tags. The real code rejects a tag or
an entity whose owner does not exist (a SQLite integrity error). That is correct, and the rig does not hide it.

`edges` (blocking edges, `app.ports.board.cards.block`) and the `"issue"` kind of `others`
(`app.ports.board.issues.open(project_id, Issue(id=entity_id, title=title, body=None, status=status,
close_reason=None, created_at=OLD, updated_at=OLD))`) are not in this card: no row of `test_list_tags` needs them
(verified by a prototype of this rig, which passes all 11 rows with the keywords above). The first card of Tasks 15-19
that needs them adds them as written here, so that no code in `wired.py` is untested (see section 8).

### 4.3 Keywords that `wired(...)` does not take

`owners`, `current`, `edges`, `issues`, `comments`, `documents`, `sources`, `links`, `backups`, `roots`, `refs`, `files`,
`refusal` and `folders` are not accepted. An unknown keyword raises `TypeError`, which is normal Python behavior.

- `edges` is added by the first later card that needs it (section 4.2).
- `current` has no real counterpart. The current project is the one whose root is at or above the command's `cwd`.
  A row that wants "no current project" passes a `cwd` outside every root.
- `roots` is replaced by `registered`, whose `root_path`s are the roots.
- The other keywords are added by the card of Tasks 15-19 that first needs them (recipe step 3).

## 5. Behavior: `tests/modules/board/application/conftest.py`

It is a module docstring ("Every test of `board`'s integration tier starts in an empty sandbox.") and an autouse
fixture `_empty_sandbox() -> None` that calls `fresh_sandbox()`, like
`tests/modules/projects/application/conftest.py`.

This affects every file in the folder, including the 27 files that still use `helpers.py`. Those files do not touch
disk, so the fixture only adds about one `mkdir` and one `rename` per test. Their ids and their results do not change.

## 6. Decisions and deviations from the card's text

- **D1. How projects are registered.** The plan says "registered through `app.projects`". xarch forbids `wired.py`
  from importing `unlit.modules.projects`, so the code cannot build `InitProject`. Also, `init` takes its id and
  `created_at` from the edges, and the fixed `HOME`/`AWAY` ids and `OLD`/`LATER` times would then have to be scripted
  through the clock and the id source. The rig writes through `App.ports.projects.repo.register`, which is a port
  that `bootstrap/` hands out (design 5.2, 5.3 l.398-399, "through the real controllers and `App.ports`"). It passes
  the board `ProjectRecord`, which has the same fields. The code wins over the plan's wording. The commit message and
  the report say so. The profile is not edited.
- **D2. The two "outside" rows** drop their `"current": None` key and keep their ids and their `cwd`
  (`Path("/elsewhere")`). `/elsewhere` is outside every sandbox root, so the real code gives `Outside("/elsewhere")`.
- **D3. `ROOT` in `test_list_tags.py`** is imported from `wired`, not from `builders`. `HOME`, `AWAY`, the `*_ID`
  constants and `a_card` still come from `builders`.
- **D4.** If `builders.NOW` (the old rig's clock) has no effect on any row of `list_tags`, it stays the default of
  `now`, so later batches keep their expected timestamps.

## 7. `test_list_tags.py` after the card

The path, the function name `test_list_tags` and the 11 ids do not change. The only changes are the import
(`from tests.modules.board.application.wired import ROOT, controller`) and D2. The `assert controller(**given).list_tags(when)
== then` stays as it is. It already asserts the `Result` only.

Expected path of each id through the real `TagService`:

| Id | Real path | Outcome |
|---|---|---|
| one document's tags (brd test_tags.py:26) | document in HOME, tag `b` | `Labels` |
| ascending | tags `b`, `a` read back sorted | `Labels` |
| an own card, no capability check (brd cli/tags.py:52) | card in HOME, no tags | `Labels(C1_ID, ())` |
| every tag with its count, by tag (brd test_tags.py:42) | `DbTagRepo.counts(HOME)` | `Tally` |
| no tags (brd test_cli_social.py:46) | an empty count | `Tally(())` |
| only this project's entities count (brd test_project_scope.py:904) | AWAY's tags are left out | `Tally((x, 1),)` |
| outside every project, no id | `cwd` `/elsewhere` → no current project | `Outside` |
| outside every project, an id | same, before the id is looked up | `Outside` |
| an unknown id | not in the graph | `Nowhere` |
| foreign document (brd test_project_scope.py:596) | document owned by AWAY | `Alien(..., "document", AWAY)` |
| foreign card | card owned by AWAY | `Alien(..., "card", AWAY)` |

No id is dropped. The `Dropped:` list is empty, and the commit body says `Dropped: none`.

## 8. Tests that prove the card

All are in the **integration tier**, because they drive a use case through the real controller as `bootstrap/` wires
it (xarch where: "integration tier").

1. `tests/modules/board/application/test_list_tags.py::test_list_tags`, all 11 ids, green over `wired`. This proves
   that `wired` writes projects, cards, documents and tags in a form the real repositories and the real graph read
   back, and that the real current project is resolved from the sandbox roots.
2. Recipe step 4, done by hand and not committed: flip one row's expected outcome per `Result` variant (`Labels`,
   `Tally`, `Outside`, `Nowhere`, `Alien`), run it, and see the failure show the real outcome the id names. Then put
   it back. This proves that each row reaches its path (Review Focus 2).
3. `uv run pytest -q tests/modules/board/application`: the 27 files on `helpers.py` still pass with the new autouse
   conftest. This proves that the fixture does not disturb them.
4. `uv run pytest -q tests/architecture`: the guard (`test_fakes_are_edges.py`: `wired.py` imports no own-code fake)
   and the map rows. No row of `docs/project/engine-test-map/` names `test_list_tags`.

No dedicated test of `wired.py` itself is added. It is test support, and it is proved through the tests that use it
(design 3.3, the support row l.161). Every branch of `wired.py` except the `ValueError` guard of section 4.2 is reached
by `test_list_tags`.

## 9. Checks (recipe steps 1, 8, 9)

- Before: `uv run pytest --collect-only -q tests/modules/board/application/test_list_tags.py > /tmp/before.txt`.
  After: the same into `/tmp/after.txt`, then `diff`. The diff must be empty.
- `uv run pytest -q --durations=10 tests/modules/board/application/test_list_tags.py`: all pass, and no test takes
  more than 1 s.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor, not by the spec step): `tests(board): wired.py and test_list_tags.py run the real code`. The
  body says D1 (projects are registered through `App.ports.projects.repo`, not `app.projects`, because xarch forbids
  the projects import) and `Dropped: none`.

## 10. Error paths

- A state that the real stores refuse (a tag on an entity that does not exist, an entity of a project that is not
  registered, two documents with the same stem in one project) fails in `wired(...)` with the store's own error.
  It is not silently skipped.
- An `others` kind that is not handled raises `ValueError` that names the kind.
- An unknown keyword raises `TypeError`.

## 11. Out of scope

- The 27 other board test files, `helpers.py`, the eleven board fakes, their port tests and `LEGACY_BOARD`
  (Tasks 15-19. Recipe step 7 deletes nothing here, because every board fake still has users).
- The keywords listed in section 4.3, `edges` and the `"issue"` kind of `others`.
- `tests/modules/board/builders.py` (no change), `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`.
- Any change in `unlit/`, unless a real-code test finds a bug. None is expected.
- The profile `architecture/unlit/unlit.yaml`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.

## 12. Notes for later cards of Story C

40 rows in other board files use `current`. Each one must map to a `cwd`: under `ROOT` for HOME, under `AWAY_ROOT`
for AWAY (for example, `test_import_board.py:335` `current=AWAY`), and outside both roots for `None` (for example,
`test_add_ref.py:59`, `test_export_board.py:93`). These rows must use the sandbox `ROOT`/`AWAY_ROOT` from `wired`, not
the `builders` paths. `owners` (an `Owner` with no record) has no real counterpart that is separate from
`registered`, so each card maps it to `registered` records.


---

# RC.14 `wired.py` and `test_list_tags` on the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the board's integration tier its real-code rig, `tests/modules/board/application/wired.py`, and move `test_list_tags.py` onto it with all 11 ids unchanged.

**Architecture:** `wired(...)` builds the real app with `wired_app` over `fake_edges` (only the clock and the id source are scripted), writes the starting state through the real stores that `App.ports` hands out (projects registry, then cards, then documents, then tags, in foreign-key order), and returns the real `BoardController`. A new autouse `conftest.py` gives every test of the folder an empty sandbox, so each test gets a fresh SQLite file.

**Tech Stack:** Python 3, pytest, SQLite (real, in the sandbox), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-14-tests-board-wired-601c5afe.md` (copied in full above this plan).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) are the only exception. The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on): no history, no implementation, no comparison with `am` or the old `helpers.py`.
- `wired.py` may not import `unlit.modules.projects` (xarch: it may import board's controller/services/logic/domain/ports/contract, `kernel/`, `bootstrap/`, `tests/fakes/`, and test code only from `tests/modules/board/`).
- `wired(...)` may call `wired_app` and write state; it may not build a service or an adapter itself.
- No fake of `unlit`'s own code in `wired.py`; disk and SQLite are real, in the sandbox.
- `test_list_tags.py` keeps its path, its function name and its 11 ids. `Dropped: none`.
- Never loosen the profile, a guard, a gate or an existing test. Do not touch `tests/modules/board/builders.py`, `helpers.py`, `tests/fakes/`, `unlit/`, `tests/scenario/`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green.
- No test over 1 s in `--durations=10`.
- Never use `pkill`/`killall`/pattern kills; stop a stuck run with `timeout`.

## Review Focus

1. **State leaking between tests.** Every test must start on an empty database; without the autouse `_empty_sandbox` the second test's `register(HOME_RECORD)` hits a UNIQUE error. Pinned by Step 1.2 (conftest) and Step 1.9: the whole folder, 11 rows in one process, passes in any order.
2. **A row that passes for the wrong reason.** A row's expected `Result` could match by accident (for example `Tally(())` when nothing was written at all). Pinned by the by-hand flip of Step 1.7: one row per variant (`Labels`, `Tally`, `Outside`, `Nowhere`, `Alien`) is flipped and the failure must show the real outcome.
3. **A `cwd` outside every root.** `/elsewhere` must resolve to no current project, not to HOME by a stale default. Pinned by the two "outside" rows (D2) and the `Outside` flip in Step 1.7.
4. **Cross-project scope.** AWAY's tags must not count in HOME's tally, and a HOME `cwd` looking at an AWAY entity gets `Alien`. Pinned by rows "only this project's entities count" and "foreign document"/"foreign card", and by the `Alien` flip in Step 1.7.
5. **A state the stores refuse is hidden.** A tag on a missing entity or an unhandled `others` kind must fail loudly, never be dropped. The `ValueError` guard has no row in this card (spec section 8: no dedicated test of `wired.py`); Step 1.8 checks it by hand in a REPL one-liner and the code raises instead of skipping, so a later card that passes `"issue"` gets an error, not a silent pass.

---

### Task 1: `wired.py`, the board's `application/conftest.py`, and `test_list_tags.py` on the real code

**Files:**
- Create: `tests/modules/board/application/conftest.py`
- Create: `tests/modules/board/application/wired.py`
- Modify: `tests/modules/board/application/test_list_tags.py:6-7` (imports) and `:29-30` (the two "outside" rows)
- Test: `tests/modules/board/application/test_list_tags.py::test_list_tags` (integration tier, all 11 ids)

**Interfaces:**
- Consumes (all exist already):
  - `tests.fakes.edges`: `REPO: Path`, `fresh_sandbox() -> None`, `fake_edges(*, now=NOW, real_git=False, **fakes) -> FakeEdges`, `wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice") -> App`.
  - `tests.fakes.fake_clock.FakeClock(now: datetime)`, `tests.fakes.fake_id_source.FakeIdSource(*ids: UUID)`.
  - `tests.modules.board.builders`: `NOW`, `AN_ID`, `OLD`, `HOME_RECORD`, `AWAY_RECORD` (board `ProjectRecord(id, name, root_path, created_at)`), `HOME`, `AWAY`, `C1_ID`, `D1_ID`, `D2_ID`, `D3_ID`, `DA_ID`, `F1_ID`, `a_card`.
  - `unlit.bootstrap.app.App` with `.board: BoardController` and `.ports.projects.repo.register(project)`, `.ports.board.cards.add(project_id: str, card: Card)`, `.ports.board.documents.add(project_id: str, document: Document)`, `.ports.board.tags.add(entity_id: str, tags: Sequence[str])`.
- Produces (later board cards, Tasks 15-19, rely on these exact names):
  - `ROOT: Path` (`REPO / "home"`), `AWAY_ROOT: Path` (`REPO / "away"`).
  - `HOME_RECORD: ProjectRecord`, `AWAY_RECORD: ProjectRecord` (builders' ids, names, `created_at`; sandbox `root_path`).
  - `@dataclass(frozen=True) class Wired: board: BoardController; app: App`.
  - `wired(*, registered=(HOME_RECORD, AWAY_RECORD), cards=(), others=(), tags=(), now=builders.NOW, ids=(builders.AN_ID,), author="alice") -> Wired`.
  - `controller(**given: Any) -> BoardController`.

- [ ] **Step 1.1: Record the collected ids before any change**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_list_tags.py | grep '::' > /tmp/rc14-before.txt
wc -l /tmp/rc14-before.txt
```
Expected: `11 /tmp/rc14-before.txt`. (The `grep '::'` keeps only the test ids; the summary line holds a timing that changes run to run.)

- [ ] **Step 1.2: Add the folder's autouse sandbox fixture**

Create `tests/modules/board/application/conftest.py` with exactly:

```python
"""Every test of `board`'s integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

Run: `timeout 600 uv run pytest -q tests/modules/board/application`
Expected: all pass (the 27 files still on `helpers.py` do not touch disk; the fixture changes nothing for them).

- [ ] **Step 1.3: Point `test_list_tags.py` at the new rig (RED)**

In `tests/modules/board/application/test_list_tags.py` replace these two import lines:

```python
from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, D2_ID, D3_ID, DA_ID, F1_ID, HOME, ROOT, a_card
```

with:

```python
from tests.modules.board.application.wired import ROOT, controller
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, D2_ID, D3_ID, DA_ID, F1_ID, HOME, a_card
```

and replace the two "outside" rows (D2: drop the `"current": None` key, keep ids and `cwd`):

```python
    pytest.param({"current": None}, ListTags(Path("/elsewhere"), None), Outside("/elsewhere"), id="outside every project, no id"),
    pytest.param({"others": (D1,), "current": None}, ListTags(Path("/elsewhere"), D1_ID), Outside("/elsewhere"),
                 id="outside every project, an id"),
```

with:

```python
    pytest.param({}, ListTags(Path("/elsewhere"), None), Outside("/elsewhere"), id="outside every project, no id"),
    pytest.param({"others": (D1,)}, ListTags(Path("/elsewhere"), D1_ID), Outside("/elsewhere"),
                 id="outside every project, an id"),
```

Nothing else in the file changes. The full file after the edit is:

```python
"""Use case: list one entity's tags, or every tag of the current project with how many entities hold it."""
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, controller
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, D2_ID, D3_ID, DA_ID, F1_ID, HOME, a_card
from unlit.modules.board.contract import Alien, Labels, ListTags, Nowhere, Outside, TagCount, Tally

D1 = (HOME.id, D1_ID, "document", "Notes", None)
D2 = (HOME.id, D2_ID, "document", "Two", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
D3_AWAY = (AWAY.id, D3_ID, "document", "Farther", None)
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
SCOPED = {"others": (D1, DA, D3_AWAY), "tags": ((D1_ID, "x"), (DA_ID, "x"), (D3_ID, "x"), (D3_ID, "y"))}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"others": (D1,), "tags": ((D1_ID, "b"),)}, ListTags(ROOT, D1_ID), Labels(D1_ID, ("b",)),
                 id="one document's tags (brd test_tags.py:26)"),
    pytest.param({"others": (D1,), "tags": ((D1_ID, "b"), (D1_ID, "a"))}, ListTags(ROOT, D1_ID), Labels(D1_ID, ("a", "b")),
                 id="ascending"),
    pytest.param(CARD, ListTags(ROOT, C1_ID), Labels(C1_ID, ()), id="an own card, no capability check (brd cli/tags.py:52)"),
    pytest.param({"others": (D1, D2), "tags": ((D1_ID, "x"), (D1_ID, "y"), (D2_ID, "x"))}, ListTags(ROOT, None),
                 Tally((TagCount("x", 2), TagCount("y", 1))), id="every tag with its count, by tag (brd test_tags.py:42)"),
    pytest.param({"others": (D1,)}, ListTags(ROOT, None), Tally(()), id="no tags (brd test_cli_social.py:46)"),
    pytest.param(SCOPED, ListTags(ROOT, None), Tally((TagCount("x", 1),)),
                 id="only this project's entities count (brd test_project_scope.py:904)"),
    pytest.param({}, ListTags(Path("/elsewhere"), None), Outside("/elsewhere"), id="outside every project, no id"),
    pytest.param({"others": (D1,)}, ListTags(Path("/elsewhere"), D1_ID), Outside("/elsewhere"),
                 id="outside every project, an id"),
    pytest.param({}, ListTags(ROOT, "nope"), Nowhere("nope"), id="an unknown id"),
    pytest.param(SCOPED, ListTags(ROOT, DA_ID), Alien(DA_ID, "document", AWAY), id="foreign document (brd test_project_scope.py:596)"),
    pytest.param({"cards": ((AWAY.id, a_card(id=F1_ID)),)}, ListTags(ROOT, F1_ID), Alien(F1_ID, "card", AWAY), id="foreign card"),
])
def test_list_tags(given, when, then):
    assert controller(**given).list_tags(when) == then
```

- [ ] **Step 1.4: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_list_tags.py`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.modules.board.application.wired'`.

- [ ] **Step 1.5: Write `wired.py` (GREEN)**

Create `tests/modules/board/application/wired.py` with exactly:

```python
"""The board's controller as `bootstrap/` wires it, over the edge fakes, from a starting state written through the
real stores in the sandbox."""
import hashlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
from uuid import UUID

from tests.fakes.edges import REPO, fake_edges, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.board import builders
from unlit.bootstrap.app import App
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.domain.published import Card, Document, ProjectRecord

ROOT = REPO / "home"
"""The sandbox root of `builders.HOME`; a `cwd` at or under it makes HOME the current project."""

AWAY_ROOT = REPO / "away"
"""The sandbox root of `builders.AWAY`; neither root is above the other."""

HOME_RECORD = replace(builders.HOME_RECORD, root_path=str(ROOT))
"""HOME as the registry stores it, rooted at `ROOT`."""

AWAY_RECORD = replace(builders.AWAY_RECORD, root_path=str(AWAY_ROOT))
"""AWAY as the registry stores it, rooted at `AWAY_ROOT`."""

_EMPTY_HASH = hashlib.sha256(b"").hexdigest()


@dataclass(frozen=True)
class Wired:
    """The board's real controller and the app it was wired in, whose `ports` a test may read after the call."""

    board: BoardController
    app: App


def wired(
    *,
    registered: Sequence[ProjectRecord] = (HOME_RECORD, AWAY_RECORD),
    cards: Iterable[tuple[str, Card]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    tags: Iterable[tuple[str, str]] = (),
    now: datetime = builders.NOW,
    ids: tuple[UUID, ...] = (builders.AN_ID,),
    author: str | None = "alice",
) -> Wired:
    """The app over `fake_edges` whose clock reads `now` and whose id source answers `ids`, with `registered` in the
    registry, each `(project_id, card)` of `cards`, each `(project_id, entity_id, kind, title, status)` of `others`
    and each `(entity_id, tag)` of `tags` written through the real stores, in that order.

    An `others` kind other than `"document"` raises `ValueError`; a state the stores refuse raises the store's error."""
    app = wired_app(fake_edges(clock=FakeClock(now), ids=FakeIdSource(*ids)), author=author)
    for record in registered:
        app.ports.projects.repo.register(record)
    for project_id, card in cards:
        app.ports.board.cards.add(project_id, card)
    for project_id, entity_id, kind, title, _status in others:
        if kind != "document":
            raise ValueError(f"wired() cannot write an entity of kind {kind!r}")
        app.ports.board.documents.add(project_id, Document(
            id=entity_id, title=title, source_path=f"{entity_id}.md", stem=entity_id, content_hash=_EMPTY_HASH,
            created_at=builders.OLD, updated_at=builders.OLD,
        ))
    for entity_id, tag in tags:
        app.ports.board.tags.add(entity_id, (tag,))
    return Wired(board=app.board, app=app)


def controller(**given: Any) -> BoardController:
    """The board controller of `wired(**given)`."""
    return wired(**given).board
```

Notes for the engineer:
- `app.ports.projects.repo.register(record)` receives a board `ProjectRecord`; `DbProjectRepo.register` reads only `.id`, `.name`, `.root_path`, `.created_at`, which `ProjectRecord` has (spec D1). Do **not** import anything from `unlit.modules.projects` — xarch forbids it.
- The order (projects, cards, documents, tags) is required by the foreign keys. Do not catch the store's errors.
- `builders.NOW` stays the default of `now` (spec D4).

- [ ] **Step 1.6: Run the test to see it pass, and check durations**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_list_tags.py`
Expected: `11 passed`; every duration under 1 s (a prototype ran each row in about 0.15 s or less). If any row is over 1 s, name it in the report.

- [ ] **Step 1.7: By-hand flip, one row per `Result` variant (not committed)**

For each flip below: edit the one expected value in `test_list_tags.py`, run the given command, check the failure's `assert` line shows the real outcome named in "Expected", then put the line back exactly as in Step 1.3.

| Variant | Edit (in the `then` of id …) | Run | Expected failure shows |
|---|---|---|---|
| `Labels` | `one document's tags (brd test_tags.py:26)`: `Labels(D1_ID, ("b",))` → `Labels(D1_ID, ("z",))` | `uv run pytest -q tests/modules/board/application/test_list_tags.py -k "one and document"` | `Labels(entity_id='d0d0d0d0-…', tags=('b',))` |
| `Tally` | `only this project's entities count …`: `Tally((TagCount("x", 1),))` → `Tally(())` | `… -k "only and project"` | `Tally(counts=(TagCount(tag='x', count=1),))` |
| `Outside` | `outside every project, an id`: `Outside("/elsewhere")` → `Nowhere("/elsewhere")` | `… -k "outside and an"` | `Outside(start='/elsewhere')` |
| `Nowhere` | `an unknown id`: `Nowhere("nope")` → `Nowhere("other")` | `… -k "unknown"` | `Nowhere(entity_id='nope')` |
| `Alien` | `foreign card`: `Alien(F1_ID, "card", AWAY)` → `Alien(F1_ID, "card", HOME)` | `… -k "foreign and card"` | `Alien(entity_id='e1e1e1e1-…', kind='card', owner=Owner(id='bbbbbbbb-…', name='away'))` |

(The exact field names in the repr follow the contract dataclasses; what matters is that the left side of the failed `==` is the real outcome above.) After the five flips run `git diff tests/modules/board/application/test_list_tags.py` and confirm it shows only the Step 1.3 changes.

- [ ] **Step 1.8: By-hand check of the error paths (not committed)**

Run:
```bash
uv run python -c "
from tests.fakes.edges import fresh_sandbox; fresh_sandbox()
from tests.modules.board.application.wired import wired
from tests.modules.board.builders import HOME, I1_ID
try:
    wired(others=((HOME.id, I1_ID, 'issue', 't', 'open'),))
except ValueError as e:
    print('ValueError:', e)
fresh_sandbox()
try:
    wired(tags=(('no-such-entity', 'x'),))
except Exception as e:
    print(type(e).__name__, e)
fresh_sandbox()
try:
    wired(current=None)
except TypeError as e:
    print('TypeError:', e)
"
```
Expected: three lines — `ValueError: wired() cannot write an entity of kind 'issue'`, `IntegrityError FOREIGN KEY constraint failed`, and `TypeError: wired() got an unexpected keyword argument 'current'`. Nothing is silently skipped.

- [ ] **Step 1.9: Ids unchanged, folder and architecture green**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_list_tags.py | grep '::' > /tmp/rc14-after.txt
diff /tmp/rc14-before.txt /tmp/rc14-after.txt && echo IDS-UNCHANGED
timeout 600 uv run pytest -q tests/modules/board/application tests/architecture
```
Expected: `IDS-UNCHANGED`, then all pass (prototype: 1227 passed). `tests/architecture/test_fakes_are_edges.py` passes: `wired.py` imports no own-code fake.

- [ ] **Step 1.10: Run the three gates**

Run:
```bash
timeout 1200 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: pytest all pass; ruff `All checks passed!`; xarch `OK: no violations`. If `ruff` flags the import order or a line length, fix it in `wired.py`/`conftest.py` (never by a `# noqa`).

- [ ] **Step 1.11: Commit**

```bash
git add tests/modules/board/application/conftest.py tests/modules/board/application/wired.py tests/modules/board/application/test_list_tags.py
git commit -m "tests(board): wired.py and test_list_tags.py run the real code

The board's integration tier gets wired.py: the real BoardController that
bootstrap/ builds, over the edge fakes, with projects, cards, documents and
tags written through the real stores in the sandbox. An autouse conftest
gives every test of the folder an empty sandbox. test_list_tags.py runs on
it; its two outside rows drop the current key and keep their cwd.

Projects are registered through App.ports.projects.repo, not app.projects:
xarch forbids wired.py from importing unlit.modules.projects, so it cannot
build InitProject. The board ProjectRecord has the four fields register reads.

Dropped: none"
```

(If the run's card branch requires a `Plan-Hash` trailer on hand commits, add the trailer the run gives you on its own line after `Dropped: none`.)

---

## Self-review against the spec

- 4.1 public names (`ROOT`, `AWAY_ROOT`, `HOME_RECORD`, `AWAY_RECORD`, `Wired`, `wired`, `controller`, docstrings, no comments): Step 1.5.
- 4.2 order 1-6 (wired_app over FakeClock/FakeIdSource; register; cards; documents with `f"{id}.md"`, stem = id, sha256 of `b""`, OLD/OLD; `ValueError` for other kinds; tags one by one; `Wired(board=app.board, app=app)`): Step 1.5; error paths checked in Step 1.8.
- 4.3 keywords not taken → `TypeError`: keyword-only signature in Step 1.5; checked in Step 1.8.
- 5 conftest: Step 1.2.
- 6 D1 (ports registration, commit body says so): Steps 1.5, 1.11. D2: Step 1.3. D3 (`ROOT` from `wired`): Step 1.3. D4 (`builders.NOW` default): Step 1.5.
- 7 path/name/ids unchanged, `Dropped: none`: Steps 1.1, 1.9, 1.11.
- 8 tests 1-4: Steps 1.6, 1.7, 1.9.
- 9 checks (collect diff, durations, gates, commit message): Steps 1.1, 1.6, 1.9, 1.10, 1.11.
- 10 error paths: Step 1.8.
- 11 out of scope: Global Constraints forbid touching those files.
- Placeholder scan: none. Type consistency: `Wired`, `wired`, `controller`, `ROOT` names match between Steps 1.3 and 1.5 and the Interfaces block.
- The full code of Step 1.5 was run as a prototype in this checkout: 11 passed, folder + architecture 1227 passed, `ruff check` and `xarch check --strict` clean.
<!-- task-pipeline: validated -->
