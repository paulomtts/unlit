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
