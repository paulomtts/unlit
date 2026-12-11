# RC.18a tests(board): update_document, update_card run the real code

Card `f5ce403d`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 18. It is cut by files into RC.18a (this card: `test_update_document.py`, `test_update_card.py`) and RC.18b
(`test_delete_card.py`, `test_show_card.py`). "The migration recipe" applies whole. RC.14 wrote the rig
`tests/modules/board/application/wired.py`; RC.15 to RC.17b moved earlier files onto it and set the pattern this card
follows (closest precedent: RC.17b, `ecea3746`, `test_add_document.py`).

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These two files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds. They run over `wired(...)`, with real SQLite and real disk in the sandbox. Only the edges are fake.

`test_update_document.py` (204 lines) and `test_update_card.py` (213 lines): 417 lines, 105 collected ids. All 105 pass
on the old rig today.

Every test keeps its path, its function name and its ids. No id is expected to go (`Dropped: none`). `wired.py` gains
one behavior: it can store a parent cycle (section 4).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Tests run real code and fake only the edges (the ten of 4.1 plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for own code, disk or SQLite. | design 3.1 (l. 53-91), 4.1-4.4 (l. 215-299) |
| `wired(**given)` / `controller(**given)` write the state through the real controllers and `App.ports`. Every root and every path of a row is under `SANDBOX`. | design 5.2-5.3 (l. 341-402); plan Story C "Interfaces" (l. 546-569) |
| If `wired(...)` lacks a state the files need, the task adds it to `wired.py`, written through the real controller or `App.ports`. | plan recipe step 3 (l. 96 ff.) |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`. | design 7 (l. 457-475); plan recipe step 6 |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (through the controller, a port of `App.ports`, or disk). | design 7; plan recipe step 5; plan Story C l. 570 |
| Each file is seen failing with its expected outcome flipped, one row per `Result` variant. | plan recipe step 4; plan Review Focus 2 (l. 38 ff.) |
| A fake or helper with no user left is deleted with its port test and its `LEGACY_BOARD` entry. | plan recipe step 7 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8 (l. 476-494); plan recipe step 8 |
| No `#` comments; docstrings state the contract only; no wall clock; profile, guards, gates and existing tests are not loosened. | plan Global Constraints (l. 20 ff.); `CLAUDE.md` |
| Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/`. | `uv run xarch where tests/modules/board/application/test_update_card.py` (tier: integration) |
| Where the card, the design or the plan disagree with the code about a name, a signature or a count, the code wins. | card rules |

## 3. What exists now (verified in this checkout)

- Both files import from `tests.modules.board.application.helpers` (the fake rig): `test_update_document.py` imports
  `Wired`, `controller`, `wired`; `test_update_card.py` imports `controller`, `wired`.
- `test_update_document.py` imports `ROOT` and `AWAY_ROOT` from `tests.modules.board.builders`, where they are
  `/r/home` and an `/r/...` sibling. `wired()` cannot write under `/r` (`PermissionError`). `wired.py` exports its own
  `ROOT = REPO / "home"` and `AWAY_ROOT`.
- `test_update_card.py` defines `HERE = Path("/r/home")`.
- `test_update_document.py` constants pointing outside the sandbox: `OUT = Path("/elsewhere/x.md")` (used in the
  "--path outside the root" rows of both tests, and as `LINKED_OUT`'s source and link target), and
  `ESCAPING_GIVEN`'s source `Path("/r/outside.md")` (the file `ROOT / "../outside.md"` names). `Escaped` rows name the
  root as `"/r/home"`.
- Rows with `"current": None` (two): update_document "outside every project" (`{"current": None}`); update_card
  "outside every project before any other check" (`{"cards": _home(C1), "current": None}`). Both have `cwd`
  `/elsewhere`, outside both sandbox roots.
- `Escaped` names the resolved project root, as RC.17a's and RC.17b's `HOME_AT = str(ROOT.resolve())` shows; the
  escaping path is named as typed.
- Fake reads (`wired.Wired` has only `board` and `app`):
  - `test_update_document.py`:
    - `_held(wiring)` reads `wiring.documents.in_project(HOME.id)`, `.in_project(AWAY.id)`, `wiring.backups.stored`,
      `wiring.sources.files` (used by `test_a_refused_update_writes_nothing`).
    - `wiring.backups.stored`: `test_an_edited_source_is_backed_up_by_update`, `test_update_syncs_only_its_own_document`.
    - `wiring.documents.in_project`, `.named`, `.get`: `test_a_renamed_document_is_found_at_its_new_path_and_stem`,
      `test_update_syncs_only_its_own_document`, `test_a_title_is_stored_before_an_escaping_stored_path_fails_the_sync`.
    - `wiring.refs.stored`: `test_updating_a_document_reindexes_what_its_change_names`.
  - `test_update_card.py`: `wiring.refs.stored` in `test_a_refused_update_reindexes_nothing`. Every other assertion
    goes through the board controller (`update`, `show`).
- The real `DocumentRepo` port has `in_project`, `named`, `get` (`unlit/modules/board/application/ports/document_repo.py`).
- The real `CardRepo` port has `update(card_id, changes)` with no cycle check
  (`unlit/modules/board/application/ports/card_repo.py:45`).
- `wired._parents_first` (`wired.py`) places cards whose parent is never placed last, with their `parent_id` set. For
  the update_card row "under a card hanging off a stored cycle fails closed" (`LOOP_K1` under `K2`, `LOOP_K2` under
  `K1`) this makes `cards.add` fail with `sqlite3.IntegrityError: FOREIGN KEY constraint failed`. This is the one row
  of the 105 that fails after a mechanical swap. Adding `K1` with no parent, `K2` under `K1`, then
  `cards.update(K1_ID, {"parent_id": K2_ID})` stores the cycle, and the row then answers `Cyclic(C1_ID, K1_ID)`.
- Read precedents (private helpers, one copy per file): `_backups()` and `_stored_rows(wiring)` in
  `test_add_document.py:54-69`.
- No row of `docs/project/engine-test-map/` names either file.
- `helpers.py` and all eleven board fakes keep users after this card (`test_delete_card.py`, `test_show_card.py`,
  `test_import_board.py`).

## 4. Behavior: `wired.py`

`wired(cards=...)` can store a cycle of parents:

- A card whose parent is one of the given cards but is never placed by the parents-first order (a card on a cycle, or
  a card under one) is added with `parent_id=None`. After every card of `cards` is added, its parent is set through
  `app.ports.board.cards.update(card_id, {"parent_id": parent_id})`, so the store holds the given `parent_id`.
- A card whose parent is not among the given cards is still added as given, last, so the store's error
  (`sqlite3.IntegrityError`) is still raised for a parent that exists nowhere. This is the existing contract and does
  not change.
- Cards whose parents can be placed are written exactly as today (same order, same calls).
- The `wired()` docstring states the new case: a card whose parent is given but lies on a cycle is added without its
  parent, and the parent is set once every card is written. Contract only, no implementation detail beyond that.

Nothing else in `wired.py` changes; no keyword is added.

## 5. Behavior: the two files

Common to both:

- Import `controller`, `wired` (where used), `Wired` (where a helper is typed with it), `ROOT` and `AWAY_ROOT` (where
  used) from `tests.modules.board.application.wired`, in place of `helpers` and of `builders`' `ROOT`/`AWAY_ROOT`.
  Every other name still comes from `builders`, which does not change. `test_update_document.py` also imports `DATA`
  and `REPO` from `tests.fakes.edges`.
- Every `"current": None` key is removed. The row keeps its `cwd` `Path("/elsewhere")` and its `then`
  `Outside("/elsewhere")`: the real registry finds no project there.
- Every other parametrized row keeps its `given`, its `when` and its `then`, except as listed below.

### 5.1 `test_update_document.py`

- `OUT = REPO / "x.md"`: a real sandbox file outside `ROOT`. New constant `HOME_AT = str(ROOT.resolve())`.
- `ESCAPING_GIVEN`'s source becomes `REPO / "outside.md"` (the file the stored path `../outside.md` names from
  `ROOT = REPO / "home"`).
- Row "outside every project": `given` `{}`.
- `Escaped` rows: "--path outside the root" becomes `Escaped(str(OUT), HOME_AT)`; "--path through a symlink inside to
  a file outside, named as typed" becomes `Escaped("docs/link.md", HOME_AT)`; "a stored path escaping the root" becomes
  `Escaped("../outside.md", HOME_AT)`; the same in
  `test_a_title_is_stored_before_an_escaping_stored_path_fails_the_sync`.
- `_held(wiring)` reads the real state: `wiring.app.ports.board.documents.in_project(HOME.id)` and `(AWAY.id)`,
  `_backups()`, and `_files()`, a sorted tuple of `(path, bytes)` for every file under `REPO` (symlinks to files
  included as their target's bytes; a dangling link is not a file). The refused-write rows compare it before and
  after.
- `wiring.backups.stored` becomes `_backups()`; the expected dicts stay (`{D1_ID: V2}`, `{D1_ID: X, D2_ID: X}`).
- `wiring.documents.X(...)` becomes `wiring.app.ports.board.documents.X(...)`; the expected values stay.
- `wiring.refs.stored` becomes `_stored_rows(wiring)`; the expected sets stay. The `STALE` rows link to `GHOST`, which
  the real `refs` table accepts (no foreign key on `dst_id`, as RC.17a found).
- Private helpers of this file, copied from `test_add_document.py`, not moved into `wired.py`:
  - `_backups() -> dict[str, bytes]`: each file under `DATA / "unlit" / "docs"`, keyed by its stem; `{}` when the
    folder does not exist.
  - `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]`: `{(src, ref.id, ref.origin)}` over
    `wiring.app.ports.board.refs.outgoing_in(HOME.id)` and `(AWAY.id)`.
  - `_files() -> tuple[tuple[Path, bytes], ...]`: new, described above.

### 5.2 `test_update_card.py`

- `HERE = ROOT` (from `wired`). `Path` stays imported for `/elsewhere`.
- Row "outside every project before any other check": `given` `{"cards": _home(C1)}`.
- Row "under a card hanging off a stored cycle fails closed": unchanged; it passes once `wired.py` stores the cycle
  (section 4) and must answer `Cyclic(C1_ID, K1_ID)` from the real service's cycle walk.
- `test_a_refused_update_reindexes_nothing`: `wiring.refs.stored` becomes `_stored_rows(wiring)` (same private helper
  as in 5.1, copied); the expected `{(C1_ID, GHOST, "link")}` stays. The row must reach `Derived` (status `blocked`),
  so the link in the new description is not indexed.

## 6. Error paths

- A given the real stores refuse fails inside `wired(...)` with the store's error; it is not skipped. After section 4
  only a parent that exists nowhere is refused; none is expected in these files.
- An unknown keyword (a `current` left behind) raises `TypeError` from `wired`, so a missed key shows at once.
- A `sources` or `links` path outside the sandbox (a leftover `/r/...` or `/elsewhere/...`) fails with
  `PermissionError` or writes outside the sandbox; section 5 removes every such path. A `sources` path that already
  exists raises `FileExistsError`; the sandbox is empty before every test.
- Refusals each file covers over the real service, each seen reaching its own path:
  - update_document: `Outside`, `Untracked` (unknown id, a card's id), `Abroad` (title, path, sync only, before the
    path rules), `Escaped` (absolute path outside, symlink inside to a file outside, stored path escaping the root),
    `Plain`, `Sourceless`, `Taken`, `Ambiguous`. The refused-write rows read the real document store, the backups
    folder and the files under `REPO` after the refusal.
  - update_card: `Outside` (before every check), `Missing` (unknown card, prefix, issue id, unknown or empty parent),
    `Foreign` (card or parent of another project, before status and clear), `Derived` (blocked, before a bad parent),
    `Invalid` (before a cycle), `Cyclic` (self, child, grandchild, a stored cycle). The refused-write rows read each
    card back through `show`.

## 7. Tests that prove it

Every test is an integration test of `tests/modules/board/application/` (tier: integration: it drives the real
`BoardController` from `bootstrap/` over real SQLite and real disk in the sandbox, per design 5 and `AGENTS.md`). No
new test function is added. The `wired.py` change of section 4 is proven by the update_card row "under a card hanging
off a stored cycle fails closed" (it fails with `IntegrityError` without it and answers `Cyclic(C1_ID, K1_ID)` with
it); the unchanged case "a parent given nowhere still raises" is the existing contract.

1. The 105 ids pass over real code: `uv run pytest -q --durations=10
   tests/modules/board/application/test_update_document.py tests/modules/board/application/test_update_card.py`.
2. Recipe step 4, by hand and not committed: flip one row per `Result` variant and read the failure, which must show
   the real outcome the id names; then restore it. Variants:
   - update_document: `Amended`, `Outside`, `Untracked`, `Abroad`, `Escaped` (each of its three rows, since each
     reaches a different escape path), `Plain`, `Sourceless`, `Taken`, `Ambiguous`; plus one id of each other test
     (for the backups, documents, files and refs reads, flip an expected byte, document or row).
   - update_card: `Updated`, `Outside`, `Missing`, `Foreign`, `Derived`, `Invalid`, `Cyclic` (including the stored
     cycle row); plus one id of `test_a_refused_update_writes_nothing`, `test_an_update_is_stored_and_keeps_the_creation_time`,
     `test_a_refused_update_reindexes_nothing`.
   - For each `test_a_refused_update_writes_nothing` row of both files, print the real result once and check it is the
     refusal the id names (Review Focus 2: a refused-write row that is refused earlier than its id says proves
     nothing).
   A row that still passes flipped does not reach its path; its `given` is fixed.
3. `uv run pytest -q tests/modules/board/application`: the files still on `helpers.py` and those already moved pass,
   so the `wired.py` change breaks no earlier card.
4. `uv run pytest -q tests/architecture`: the fakes guard and the map rows.

## 8. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the two files> > /tmp/before.txt`; after, the same into `/tmp/after.txt`,
  then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for every board fake the files reached (`FakeCardRepo`, `FakeDocumentRepo`,
  `FakeRefRepo`, `FakeDocumentBackups`, `FakeSourceFiles`, `FakeCurrentProject`, and the others `helpers.py` builds),
  and `grep -rl "application.helpers" tests`: each still has users; nothing is deleted and `LEGACY_BOARD` stays.
- `--durations=10`: no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): update_document, update_card run the real code`, a body naming the removed
  `current` keys, the sandbox paths and the `wired.py` cycle change, `Dropped: none` (or the dropped ids), and the
  `Plan-Hash` trailer.

## 9. Decisions

- **D1.** `"current": None` is removed rather than reproduced: the real `CurrentProject` answers by `cwd`, and
  `/elsewhere` is outside every sandbox root, as in RC.15 to RC.17b.
- **D2.** Paths outside the root become sandbox paths under `REPO` but outside `ROOT`, chosen so each escaping path
  names a real file (`REPO / "outside.md"` is `ROOT / "../outside.md"`).
- **D3.** The stored-cycle row is kept, not dropped: a cycle is a real state of the real store (`cards.update` has no
  cycle check), so `wired.py` learns to write it (recipe step 3). Dropping it as `fake-only` would be wrong.
- **D4.** The read helpers stay private to each file, as in RC.17a and RC.17b. `_files()` replaces the fake source
  store's dict with the real files under `REPO`.
- **D5.** If `--collect-only` disagrees with the counts in section 1, the collected ids win.

## 10. Out of scope

- RC.18b's files (`test_delete_card.py`, `test_show_card.py`) and Task 19 (`test_import_board.py`); `helpers.py`, the
  eleven board fakes, their port tests and `LEGACY_BOARD` (all still have users).
- Earlier, landed board files, except that they must stay green after the `wired.py` change.
- `tests/modules/board/builders.py`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`.
- Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.
- Any change in `unlit/`, unless a real-code test finds a bug (then fixed with a test and, if it deviates from `am`,
  written up in `docs/project/engine-deviations.md`). None is expected.
- `docs/project/engine-test-map/`: no row names these files.
