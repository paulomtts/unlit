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

---

# RC.18a tests(board): update_document, update_card run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_update_document.py` and `test_update_card.py` drive the real `BoardController` over `wired(...)`, with real SQLite and real disk in the sandbox, every one of their 105 ids kept.

**Architecture:** Each file swaps its `helpers` import (and `test_update_document.py` its `builders` `ROOT`/`AWAY_ROOT`) for `tests/modules/board/application/wired.py`, moves every path into the sandbox, names `Escaped` roots by the resolved sandbox root, and turns each read of a fake into a real read (the backups folder on disk, the files under `REPO`, `wiring.app.ports.board.documents`, `wiring.app.ports.board.refs.outgoing_in`). `wired.py` learns one thing: a card on (or under) a parent cycle is added without its parent, and the parent is set through `cards.update` once every card is written, so the stored-cycle row of `test_update_card` can be built in real SQLite.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-18a-tests-board-f5ce403d.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (through the controller, a port of `App.ports`, or disk).
- Tests run real code and fake only the edges; disk and SQLite are real in the sandbox; no fake is added for own code, disk or SQLite.
- Every root and every path of a row is under `SANDBOX`; `Path("/elsewhere")` stays as the outside `cwd`.
- Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/`.
- `helpers.py`, `builders.py`, `tests/fakes/edges.py`, every fake, `LEGACY_BOARD` and everything under `unlit/` stay unchanged. `wired.py` changes only as section 4 says; no keyword is added.
- Never loosen the profile, a guard, a gate or an existing test. No wall clock in a test.
- Any test over 1 s in `--durations=10` is fixed or named in the report.
- Line length limit (ruff): 140.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. **A refused-write row refused earlier than its id says** (e.g. "taken path, with a title" refused as `Outside` because the root is wrong): the row would pass while proving nothing. Pinned by Step 9, which prints the real result of every `test_a_refused_update_writes_nothing` row of both files and of `test_a_refused_update_reindexes_nothing`. Verified while writing this plan: the doc rows answer `Abroad` ×3, `Escaped` (absolute `.../repo/x.md`), `Plain`, `Sourceless`, `Taken`, `Ambiguous`, `Escaped("../outside.md", ...)`; the card rows answer `Missing`, `Foreign` ×2, `Derived`, `Invalid`, `Missing`, `Cyclic`; the reindex row answers `Derived()`.
2. **The stored parent cycle in real SQLite**: `LOOP_K1` under `K2` and `LOOP_K2` under `K1` cannot both be inserted with their parent (`sqlite3.IntegrityError: FOREIGN KEY constraint failed`). Pinned by Step 3 (RED with that error) and Step 5 (GREEN, `Cyclic(C1_ID, K1_ID)` from the real cycle walk), and by Step 8's flip of that row.
3. **A parent given nowhere must still raise** after the `wired.py` change (existing contract): `_parents_first` keeps such a card as given and places it last. Pinned by Step 6, the whole `tests/modules/board/application` directory staying green (earlier files rely on the order), and by the code of Step 4 keeping `unknown` rows unchanged.
4. **An escaping path named against the resolved sandbox root**: `Escaped` names the root resolved (`HOME_AT`) and the path as typed; each escape names a real file in the sandbox outside `ROOT` (`REPO / "x.md"`, `REPO / "outside.md"`). A leftover `/r/...` or `/elsewhere/...` source fails with `PermissionError` inside `wired`. Pinned by Step 7 (the four `Escaped` ids pass) and Step 8 (each flipped shows `Escaped(path=..., root='<sandbox>/repo/home')`).
5. **A refused update leaves the disk untouched**: the fake compared its own source dict; the real check is every file under `REPO`, read through symlinks (`_files()`), with the document rows of both projects and the real backups folder. Pinned by `test_a_refused_update_writes_nothing` (9 rows) in Step 7, and its flip in Step 8.

## File Structure

- Modify: `tests/modules/board/application/wired.py` — `_parents_first` returns the cards in write order and the parents to set later; `wired()` sets those parents through `cards.update`; the docstring states the case.
- Modify: `tests/modules/board/application/test_update_card.py` — import swap, `HERE = ROOT`, one `"current": None` removed, private `_stored_rows`, one fake read made real.
- Modify: `tests/modules/board/application/test_update_document.py` — import swap (`ROOT`, `AWAY_ROOT` from `wired`; `DATA`, `REPO` from `edges`), sandbox `OUT` and escaping source, `HOME_AT`, private `_backups()`, `_files()`, `_stored_rows()`, real `_held`, one `"current": None` removed, four `Escaped` expectations, five fake-read assertions made real.
- Unchanged: `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: Two board files on `wired.py`, with stored parent cycles

One task: the two files and the rig change are one migration, committed once with the message of spec section 8. The rig change has its own RED (Step 3) and GREEN (Step 5); the rest of the RED is the flip of Step 8 (recipe step 4): the tests exist and pass on the fake rig, and each must be seen failing over real code with its expectation flipped.

**Files:**
- Modify: `tests/modules/board/application/wired.py:62-64,78-79,105-116`
- Modify: `tests/modules/board/application/test_update_card.py:7,45,62-66,124,213`
- Modify: `tests/modules/board/application/test_update_document.py:7-23,44,68,106,116-117,124,133-135,160,167-168,175,180-181,204`

**Interfaces:**
- Consumes (unchanged, from `tests/modules/board/application/wired.py`): `ROOT: Path` (`REPO / "home"`), `AWAY_ROOT: Path` (`REPO / "away"`), `Wired(board: BoardController, app: App)`, `wired(**given) -> Wired`, `controller(**given) -> BoardController`. Keywords used: `cards`, `issues`, `documents`, `sources`, `links`, `backups`, `edges`, `refs`, `tags`, `comments`.
- Consumes (unchanged, from `tests/fakes/edges.py`): `DATA: Path` (`SANDBOX / "data"`; backups are files `DATA / "unlit" / "docs" / <document id>.*`), `REPO: Path` (`SANDBOX / "repo"`; `DATA` is not under it).
- Consumes (real ports, unchanged): `app.ports.board.cards.add(project_id: str, card: Card) -> None`; `app.ports.board.cards.update(card_id: str, changes: Mapping[str, str | None]) -> None` (writes exactly the named columns, no cycle check); `app.ports.board.documents.in_project(project_id: str) -> tuple[Document, ...]`, `.named(project_id: str, stem: str) -> Document | None`, `.get(document_id: str) -> Document | None`; `app.ports.board.refs.outgoing_in(project_id: str) -> Mapping[str, tuple[Reference, ...]]` (`Reference.id`, `Reference.origin`).
- Produces: `wired._parents_first(cards: Iterable[tuple[str, Card]]) -> tuple[list[tuple[str, Card]], dict[str, str]]` (private to `wired.py`). Private helpers in the test files only: `_backups() -> dict[str, bytes]`, `_files() -> tuple[tuple[Path, bytes], ...]`, `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]` in `test_update_document.py`; `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]` in `test_update_card.py`.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_update_document.py tests/modules/board/application/test_update_card.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `105 tests collected in ...`. If the count differs, the collected ids win (spec D5).

- [ ] **Step 2: Migrate `test_update_card.py`**

In `tests/modules/board/application/test_update_card.py`, replace
```python
from tests.modules.board.application.helpers import controller, wired
```
with
```python
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
```
Replace
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
```
`Path` stays imported (it is still used for `/elsewhere`).

Directly above `def _update(card_id: str, ...`, insert:
```python
def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


```
(two blank lines after it, before `def _update`).

Replace
```python
    pytest.param({"cards": _home(C1), "current": None}, _update(C1_ID, status="blocked", cwd=Path("/elsewhere")),
```
with
```python
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="blocked", cwd=Path("/elsewhere")),
```
At the end of `test_a_refused_update_reindexes_nothing`, replace
```python
    assert wiring.refs.stored == {(C1_ID, GHOST, "link")}
```
with
```python
    assert _stored_rows(wiring) == {(C1_ID, GHOST, "link")}
```
Nothing else in this file changes.

- [ ] **Step 3: Run `test_update_card.py`; see the stored-cycle row fail (RED)**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/board/application/test_update_card.py 2>&1 | tail -5
```
Expected: `1 failed, 58 passed`, the failure being `test_update_card[under a card hanging off a stored cycle fails closed]` with `sqlite3.IntegrityError: FOREIGN KEY constraint failed` raised inside `wired(...)` at `app.ports.board.cards.add`. Any other failure means a step above is wrong; fix it before going on.

- [ ] **Step 4: Teach `wired.py` to store a parent cycle**

In `tests/modules/board/application/wired.py`, replace the whole function
```python
def _parents_first(cards: Iterable[tuple[str, Card]]) -> list[tuple[str, Card]]:
    pending = list(cards)
    ordered: list[tuple[str, Card]] = []
    placed: set[str] = set()
    while pending:
        ready = [row for row in pending if row[1].parent_id is None or row[1].parent_id in placed]
        if not ready:
            return ordered + pending
        ordered.extend(ready)
        placed.update(card.id for _, card in ready)
        pending = [row for row in pending if row[1].id not in placed]
    return ordered
```
with
```python
def _parents_first(cards: Iterable[tuple[str, Card]]) -> tuple[list[tuple[str, Card]], dict[str, str]]:
    pending = list(cards)
    given = {card.id for _, card in pending}
    ordered: list[tuple[str, Card]] = []
    placed: set[str] = set()
    while pending:
        ready = [row for row in pending if row[1].parent_id is None or row[1].parent_id in placed]
        if not ready:
            looped = [(project_id, card) for project_id, card in pending if card.parent_id in given]
            unknown = [(project_id, card) for project_id, card in pending if card.parent_id not in given]
            later = {card.id: card.parent_id for _, card in looped if card.parent_id is not None}
            return ordered + [(project_id, replace(card, parent_id=None)) for project_id, card in looped] + unknown, later
        ordered.extend(ready)
        placed.update(card.id for _, card in ready)
        pending = [row for row in pending if row[1].id not in placed]
    return ordered, {}
```
(`replace` is already imported from `dataclasses` at the top of `wired.py`.)

In `wired()`, replace
```python
    for project_id, card in _parents_first(cards):
        app.ports.board.cards.add(project_id, card)
```
with
```python
    in_order, parents_later = _parents_first(cards)
    for project_id, card in in_order:
        app.ports.board.cards.add(project_id, card)
    for card_id, parent_id in parents_later.items():
        app.ports.board.cards.update(card_id, {"parent_id": parent_id})
```
In the `wired()` docstring, replace the two lines
```python
    registry, and written through the real stores in this order: each `(project_id, card)` of `cards`, a card's parent
    before the card whatever the order given and a card whose parent is not given last; each
    `(project_id, entity_id, kind, title, status)` of `others`; each `(project_id, issue)` of `issues`; each
```
with
```python
    registry, and written through the real stores in this order: each `(project_id, card)` of `cards`, a card's parent
    before the card whatever the order given, a card whose parent is given but lies on a cycle (or under one) added
    without its parent, which is set once every card of `cards` is written, and a card whose parent is not given last;
    each `(project_id, entity_id, kind, title, status)` of `others`; each `(project_id, issue)` of `issues`; each
```
Nothing else in `wired.py` changes. A card whose parent is in no given card is still written as given, last, so the store still raises `sqlite3.IntegrityError` for it.

- [ ] **Step 5: Run `test_update_card.py` again (GREEN)**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/board/application/test_update_card.py 2>&1 | tail -3
```
Expected: `59 passed`.

- [ ] **Step 6: The `wired.py` change breaks no earlier file**

Run:
```bash
timeout 900 uv run pytest -q tests/modules/board/application 2>&1 | tail -3
```
Expected: every test passes except those of `test_update_document.py`, which is still on `helpers.py` and so also passes (the fake rig is untouched). If an earlier file fails, the `unknown` rows of `_parents_first` are not written as given; compare with Step 4.

- [ ] **Step 7: Migrate `test_update_document.py` and run both files**

In `tests/modules/board/application/test_update_document.py`, replace
```python
from tests.modules.board.application.helpers import Wired, controller, wired
```
with
```python
from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import AWAY_ROOT, ROOT, Wired, controller, wired
```
In the `from tests.modules.board.builders import (...)` block, delete the line `    AWAY_ROOT,` (between `    AWAY,` and `    C1_ID,`) and the line `    ROOT,` (between `    NOW,` and `    a_card,`). Every other `builders` name stays.

Replace
```python
OUT = Path("/elsewhere/x.md")
```
with
```python
OUT = REPO / "x.md"
HOME_AT = str(ROOT.resolve())
```
Replace
```python
ESCAPING_GIVEN = {"documents": ESCAPING, "sources": {Path("/r/outside.md"): X}, "backups": KEPT}
```
with
```python
ESCAPING_GIVEN = {"documents": ESCAPING, "sources": {REPO / "outside.md": X}, "backups": KEPT}
```
(`LINKED_OUT` needs no edit: it uses `OUT` for both the source and the link target.)

In the rows of `test_update_document`, replace
```python
    pytest.param({"current": None}, UpdateDocument(Path("/elsewhere"), D1_ID, None, None), Outside("/elsewhere"),
```
with
```python
    pytest.param({}, UpdateDocument(Path("/elsewhere"), D1_ID, None, None), Outside("/elsewhere"),
```
Replace
```python
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, OUT, None), Escaped("/elsewhere/x.md", "/r/home"), id="--path outside the root"),
    pytest.param(LINKED_OUT, UpdateDocument(ROOT, D1_ID, Path("docs/link.md"), None), Escaped("docs/link.md", "/r/home"),
```
with
```python
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, OUT, None), Escaped(str(OUT), HOME_AT), id="--path outside the root"),
    pytest.param(LINKED_OUT, UpdateDocument(ROOT, D1_ID, Path("docs/link.md"), None), Escaped("docs/link.md", HOME_AT),
```
Replace
```python
    pytest.param(ESCAPING_GIVEN, UpdateDocument(ROOT, D1_ID, None, None), Escaped("../outside.md", "/r/home"),
```
with
```python
    pytest.param(ESCAPING_GIVEN, UpdateDocument(ROOT, D1_ID, None, None), Escaped("../outside.md", HOME_AT),
```
Replace the whole function
```python
def _held(wiring: Wired) -> tuple:
    return (wiring.documents.in_project(HOME.id), wiring.documents.in_project(AWAY.id), dict(wiring.backups.stored),
            dict(wiring.sources.files))
```
with
```python
def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _files() -> tuple[tuple[Path, bytes], ...]:
    return tuple(sorted((p, p.read_bytes()) for p in REPO.rglob("*") if p.is_file()))


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


def _held(wiring: Wired) -> tuple:
    documents = wiring.app.ports.board.documents
    return documents.in_project(HOME.id), documents.in_project(AWAY.id), _backups(), _files()
```
(`Path.is_file()` follows a symlink, so a link to a file counts with its target's bytes and a dangling link is skipped.)

In `test_an_edited_source_is_backed_up_by_update`, replace
```python
    assert wiring.backups.stored == {D1_ID: V2}
```
with
```python
    assert _backups() == {D1_ID: V2}
```
In `test_a_renamed_document_is_found_at_its_new_path_and_stem`, replace
```python
    assert (wiring.documents.in_project(HOME.id), wiring.documents.named(HOME.id, "NEW"), wiring.documents.named(HOME.id, "old")) == (
        (renamed,), renamed, None)
```
with
```python
    documents = wiring.app.ports.board.documents
    assert (documents.in_project(HOME.id), documents.named(HOME.id, "NEW"), documents.named(HOME.id, "old")) == ((renamed,), renamed, None)
```
In `test_update_syncs_only_its_own_document`, replace
```python
    assert (wiring.documents.get(D2_ID), wiring.backups.stored) == (D2_AT_B, {D1_ID: X, D2_ID: X})
```
with
```python
    assert (wiring.app.ports.board.documents.get(D2_ID), _backups()) == (D2_AT_B, {D1_ID: X, D2_ID: X})
```
Replace the body of `test_a_title_is_stored_before_an_escaping_stored_path_fails_the_sync`
```python
    assert (wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, "Better")), wiring.documents.get(D1_ID)) == (
        Escaped("../outside.md", "/r/home"), _d1("../outside.md", "Better", updated_at=STAMP))
```
with
```python
    assert (wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, "Better")), wiring.app.ports.board.documents.get(D1_ID)) == (
        Escaped("../outside.md", HOME_AT), _d1("../outside.md", "Better", updated_at=STAMP))
```
In `test_updating_a_document_reindexes_what_its_change_names`, replace
```python
    assert wiring.refs.stored == rows
```
with
```python
    assert _stored_rows(wiring) == rows
```
Then check no `/r/`, `"current"` or fake read is left, and run both files:
```bash
grep -nE '"/r/|/elsewhere/|"current"|wiring\.(documents|backups|sources|refs)\b|application\.helpers' tests/modules/board/application/test_update_document.py tests/modules/board/application/test_update_card.py
timeout 600 uv run pytest -q --durations=10 tests/modules/board/application/test_update_document.py tests/modules/board/application/test_update_card.py 2>&1 | tail -15
uv run ruff check tests/modules/board/application
```
Expected: the `grep` prints nothing; `105 passed`, no duration over 1 s (about 0.15 s each when this plan was written); `All checks passed!`.

- [ ] **Step 8: See every `Result` variant fail when flipped (recipe step 4; not committed)**

For each id below, change its expected value by hand in the file, run only that id, read the failure, and restore the line exactly. The failure's left side must show the real outcome the id names (e.g. `Escaped(path='../outside.md', root='<sandbox>/repo/home')`, `Cyclic(card_id='c1…', parent_id='k1…')`). A row that still passes flipped does not reach its path; fix its `given`.

Run each with:
```bash
timeout 300 uv run pytest -q "tests/modules/board/application/test_update_document.py::test_update_document[--path outside the root]" 2>&1 | grep -E "^E" | head -5
```
(substitute the file, test name and id).

- `test_update_document.py::test_update_document`, one id per variant, flipping `then` (for example to `Untracked("flip")`):
  `rename: path and stem, the title kept (brd test_documents.py:145)` (`Amended`), `outside every project` (`Outside`), `unknown (brd test_documents.py:177)` (`Untracked`), `foreign, title (brd test_project_scope.py:688)` (`Abroad`), `--path outside the root`, `--path through a symlink inside to a file outside, named as typed`, `a stored path escaping the root (brd test_documents.py:234)` (`Escaped`, all three), `--path not markdown` (`Plain`), `--path absent` (`Sourceless`), `--path taken` (`Taken`), `--path to a taken stem (brd test_documents.py:163)` (`Ambiguous`).
- `test_update_document.py`, one id of each other test: `test_a_refused_update_writes_nothing[taken path, with a title]` (change `assert _held(wiring) == before` to `!=`), `test_an_edited_source_is_backed_up_by_update` (expect `{D1_ID: X}`), `test_a_renamed_document_is_found_at_its_new_path_and_stem` (expect `None` for `"NEW"`), `test_update_syncs_only_its_own_document` (expect `{D1_ID: X}`), `test_a_title_is_stored_before_an_escaping_stored_path_fails_the_sync` (title `"Worse"`), `test_updating_a_document_reindexes_what_its_change_names[a changed source reindexes the document]` (expect `set()`).
- `test_update_card.py::test_update_card`, flipping `then`: `a new description` (`Updated`), `outside every project before any other check (brd test_cli.py:395)` (`Outside`), `an unknown card (brd test_core.py:332)` (`Missing`), `a card of another project (brd test_cli.py:938, test_project_scope.py:217)` (`Foreign`), `blocked is refused (brd test_cli.py:521, test_core.py:289)` (`Derived`), `an unknown status (brd test_core.py:681)` (`Invalid`), `under its own child (brd test_cli.py:626, test_core.py:295)` and `under a card hanging off a stored cycle fails closed` (`Cyclic`; flip to `Cyclic(C1_ID, K2_ID)`).
- `test_update_card.py`, one id of each other test: `test_a_refused_update_writes_nothing[a cycle]` (change `==` to `!=`), `test_an_update_is_stored_and_keeps_the_creation_time` (expect `status="todo"`), `test_a_refused_update_reindexes_nothing` (expect `set()`).

Afterwards `git diff --stat` must show only the three files of this task, and Step 7's run must again show `105 passed`.

- [ ] **Step 9: Print the real refusal of every refused-write row (Review Focus 1; not committed)**

Write this probe (it lives only for this step):
```bash
cat > tests/modules/board/application/test_zz_probe.py <<'EOF'
import pytest

from tests.modules.board.application import test_update_card as c
from tests.modules.board.application import test_update_document as d
from tests.modules.board.application.wired import controller, wired


def _rows(fn):
    return [m for m in fn.pytestmark if m.name == "parametrize"][0].args[1]


@pytest.mark.parametrize("p", [pytest.param(r, id=r.id) for r in _rows(d.test_a_refused_update_writes_nothing)])
def test_doc(p):
    given, when = p.values
    print("DOC", p.id, "->", wired(**given).board.update_document(when))


@pytest.mark.parametrize("p", [pytest.param(r, id=r.id) for r in _rows(c.test_a_refused_update_writes_nothing)])
def test_card(p):
    cards, when = p.values
    print("CARD", p.id, "->", controller(cards=cards).update(when))


def test_reindex():
    w = wired(cards=c._home(c.C1, c.C2), refs=((c.C1_ID, c.GHOST, "link"),))
    print("REINDEX ->", w.board.update(c._update(c.C1_ID, description=f"[[{c.C2_ID}]]", status="blocked")))
EOF
uv run pytest -q -s -p no:cacheprovider tests/modules/board/application/test_zz_probe.py 2>&1 | grep -oE "(DOC|CARD|REINDEX).*" | cut -c1-150
rm tests/modules/board/application/test_zz_probe.py
```
Expected, in order: DOC `foreign, title …`, `foreign, path`, `foreign, sync only` → `Abroad(...)`; `outside the root, with a title` → `Escaped(path='<sandbox>/repo/x.md', ...)`; `not markdown, with a title` → `Plain(path='notes.txt')`; `absent, with a title` → `Sourceless(path='docs/ghost.md')`; `taken path, with a title` → `Taken(source_path='docs/b.md', ...)`; `taken stem, with a title` → `Ambiguous(stem='a', ...)`; `a stored path escaping the root` → `Escaped(path='../outside.md', ...)`. CARD `an unknown card` → `Missing(card_id='nope')`; `a card of another project …` and `a parent of another project …` → `Foreign(...)`; `blocked` → `Derived()`; `an unknown status` → `Invalid(status='cancelled')`; `an unknown parent` → `Missing(card_id='nope')`; `a cycle` → `Cyclic(...)`. `REINDEX -> Derived()`. The probe file must be gone afterwards (`git status --short` shows no `test_zz_probe.py`).

- [ ] **Step 10: Ids, fakes, and the wider suite**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_update_document.py tests/modules/board/application/test_update_card.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt | grep -v "collected in"
for f in FakeCardRepo FakeIssueRepo FakeRefRepo FakeDocumentRepo FakeCommentRepo FakeTagRepo FakeDocumentBackups FakeSourceFiles FakeCurrentProject; do echo "$f $(grep -rlw $f tests | wc -l)"; done
grep -rl "application.helpers" tests
timeout 900 uv run pytest -q tests/modules/board/application tests/architecture 2>&1 | tail -2
```
Expected: the `diff` prints only the `---`/`<`/`>` pair of the timing line or nothing (no id gone, so `Dropped: none`); every fake prints a count of at least 2; `grep` lists `test_delete_card.py`, `test_show_card.py`, `test_import_board.py` (and other users), so nothing is deleted and `LEGACY_BOARD` stays; the run ends `... passed` with no failure (1227 passed when this plan was written).

- [ ] **Step 11: Gates**

Run:
```bash
timeout 1800 uv run pytest -q 2>&1 | tail -2 && uv run ruff check && uv run xarch check --strict 2>&1 | tail -3; echo exit=$?
```
Expected: all three green, `exit=0`.

- [ ] **Step 12: Commit**

```bash
git add tests/modules/board/application/wired.py tests/modules/board/application/test_update_document.py tests/modules/board/application/test_update_card.py
git commit -F - <<'EOF'
tests(board): update_document, update_card run the real code

The two files drive the real BoardController over wired(...), with
real SQLite and real disk in the sandbox. HERE is the sandbox root
ROOT, and "current": None is removed (one row in each file): the real
CurrentProject answers Outside for /elsewhere.

Paths outside the root are sandbox files under REPO: OUT is
REPO / "x.md", the escaping stored path's source is REPO / "outside.md",
and Escaped names the resolved sandbox root.

Fake reads become real reads: backups through the files under
DATA/unlit/docs, documents through App.ports.board.documents, refs
through App.ports.board.refs.outgoing_in over both projects, and a
refused update's untouched sources through every file under REPO.

wired() can store a parent cycle: a card whose given parent lies on a
cycle (or under one) is added without it, and the parent is set
through cards.update once every card is written. A parent given
nowhere still raises the store's error.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the hash the run gives this plan>
EOF
```
The `Plan-Hash` trailer is the one the run records for this plan (see the `docs_commit` commit that added this file: `git log -1 --format=%B -- docs/superpowers/plans/rc-18a-tests-board-f5ce403d.md | grep Plan-Hash`). If an id was dropped, replace `Dropped: none` with the list in the form `<id>: fake-only` or `<id>: moved to <test id>`.
<!-- task-pipeline: validated -->
