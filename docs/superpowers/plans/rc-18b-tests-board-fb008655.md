# RC.18b tests(board): delete_card, show_card run the real code

Card `fb008655`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 18, second card of its split. RC.18a (`f5ce403d`, landed as `7ef752b6`) migrated `test_update_document.py` and
`test_update_card.py`; this card migrates `test_delete_card.py` and `test_show_card.py`. "The migration recipe" applies
whole. RC.14 wrote the rig `tests/modules/board/application/wired.py`; RC.15 to RC.18a moved earlier files onto it and
set the pattern this card follows (closest precedent: RC.18a, `7ef752b6`, `test_update_document.py`).

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These two files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds. They run over `wired(...)`, with real SQLite and real disk in the sandbox. Only the edges are fake.

`test_delete_card.py` (225 lines) and `test_show_card.py` (230 lines): 455 lines, 90 collected ids. All 90 pass on the
old rig today.

Every test keeps its path, its function name and its ids. No id is expected to go (`Dropped: none`). `wired.py` does
not change. No file in `unlit/` changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Tests run real code and fake only the edges (the ten of 4.1 plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for own code, disk or SQLite. | design 3.1 (l. 53-91), 4.1-4.4 (l. 215-299) |
| `wired(**given)` / `controller(**given)` write the state through the real controllers and `App.ports`. Every root and every path of a row is under `SANDBOX`. | design 5.2-5.3 (l. 341-402); plan Story C "Interfaces" |
| If `wired(...)` lacks a state the files need, the task adds it to `wired.py`, written through the real controller or `App.ports`. | plan recipe step 3 |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`. | design 7 (l. 457-475); plan recipe step 6 |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (through the controller, a port of `App.ports`, or disk). | design 7; plan recipe step 5; plan Story C ("A test that read `Wired.cards`, ...") |
| Each file is seen failing with its expected outcome flipped, one row per `Result` variant. | plan recipe step 4; plan Review Focus 2 |
| A fake or helper with no user left is deleted with its port test and its `LEGACY_BOARD` entry. | plan recipe step 7 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8 (l. 476-494); plan recipe step 8 |
| No `#` comments; docstrings state the contract only; no wall clock; profile, guards, gates and existing tests are not loosened. | plan Global Constraints; `CLAUDE.md` |
| Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/`. | `uv run xarch where tests/modules/board/application/test_show_card.py` (tier: integration) |
| Where the card, the design or the plan disagree with the code about a name, a signature or a count, the code wins. | card rules |

## 3. What exists now (verified in this checkout)

- Both files import `controller, wired` from `tests.modules.board.application.helpers` (the fake rig), line 8.
- Both define `HERE = Path("/r/home")`. `test_delete_card.py` imports `ROOT` from `tests.modules.board.builders`;
  `test_show_card.py` imports `ROOT` and `AWAY_ROOT` from there. Those are `/r/home` and `/r/away` (`builders.py:50-51`);
  `wired()` cannot write under `/r`. `wired.py` exports `ROOT = REPO / "home"` and `AWAY_ROOT = REPO / "away"`
  (`wired.py:20,23`) and `Wired`, whose only fields are `board` and `app`.
- Rows with `"current": None` (three), each with `cwd` `Path("/elsewhere")` and `then` `Outside("/elsewhere")`:
  - delete: "outside every project, before any other check" (`{"cards": FAMILY, "current": None}`);
  - show: "outside every project even a known issue is refused" (`{"issues": ((HOME.id, I1_HOME),), "current": None}`);
  - show: "outside every project even a known card is refused (brd test_cli.py:395)"
    (`{"cards": ((HOME.id, C1),), "current": None}`).
- `Escaped("../outside.md", "/r/home")` in three show rows: "a document whose stored path escapes the root", "a card
  whose project holds an escaping document (brd views.py:86)", "an issue whose project holds an escaping document".
  `Escaped` names the resolved project root (`HOME_AT = str(ROOT.resolve())`, as in RC.17a to RC.18a). A trial swap
  showed these rows reach `Escaped` with no file at `REPO / "outside.md"`: the sync refuses the stored path before it
  reads it, so no source is given.
- `test_show_card.py` builds `NOTES_PATH = ROOT / "docs" / "notes.md"` and uses `AWAY_ROOT / "docs" / "notes.md"` and
  `ROOT / "docs" / "a.md"`, `"b.md"` as `sources` keys; `test_delete_card.py` uses `ROOT / "docs" / "notes.md"` in
  `test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source`.
- Fake reads (attributes `Wired` no longer has):
  - `test_delete_card.py`:
    - `test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source`: `wiring.backups.stored`,
      `wiring.sources.files`.
    - `test_a_refused_delete_of_another_projects_document_removes_nothing`: `wiring.documents.in_project(AWAY.id)`,
      `wiring.backups.stored`.
    - `test_a_deleted_card_leaves_no_reference_to_it_and_none_of_its_own`,
      `test_a_deleted_issue_leaves_no_reference_to_it_and_none_of_its_own`,
      `test_a_deleted_document_leaves_no_reference_to_it_and_none_of_its_own`: `wiring.refs.stored`.
  - `test_show_card.py`: `test_showing_a_card_syncs_its_projects_documents_and_no_others` reads
    `wiring.backups.stored`, `wiring.documents.in_project(HOME.id)` and `(AWAY.id)`.
- One given the real store refuses: `test_deleting_a_blocker_frees_the_card_it_blocked` gives `_home(C1, C2)`, and
  `C2` has `parent_id=P1_ID` with no `P1` given. The fake accepted it; the real `cards` table refuses it
  (`sqlite3.IntegrityError: FOREIGN KEY constraint failed`, raised inside `wired()`, `db_card_repo.py:28`). A trial
  swap showed this is the only row of the 90, other than the seven fake reads, that fails.
- A trial mechanical swap (rig import, sandbox roots, `current` keys removed, `HOME_AT`) passed the other 83 ids;
  the slowest call was 0.16 s. A second trial with the whole of section 4 applied (the `P1` given, the read helpers,
  the moved reads) passed all 90 ids, slowest call 0.11 s; the only lint finding was a line over 140 characters when
  `wiring.app.ports.board.documents` was spelled out twice on one line, which the local `documents` of section 4.2
  avoids.
- Read precedents (private helpers, one copy per file): `_backups()`, `_files()`, `_stored_rows(wiring)` in
  `test_update_document.py:133-147`.
- `wired(backups=...)` writes through `app.ports.board.backups`; the files land under `DATA / "unlit" / "docs"`, named
  by the document id, which `_backups()` keys by stem. `REPO` and `DATA` are siblings under `SANDBOX`
  (`tests/fakes/edges.py:30,33`), so `_files()` over `REPO` does not see the backups or the database.
- No row of `docs/project/engine-test-map/` names either file.
- `helpers.py` and the eleven board fakes keep a user after this card: `test_import_board.py` (Task 19, RC.19).

## 4. Behavior: the two files

Common to both:

- Import `controller`, `wired`, `Wired` (where a helper is typed with it), `ROOT` and `AWAY_ROOT` (where used) from
  `tests.modules.board.application.wired`, in place of `helpers` and of `builders`' `ROOT`/`AWAY_ROOT`. Every other
  name still comes from `builders`, which does not change. Import `DATA` and `REPO` from `tests.fakes.edges` where a
  read helper needs them.
- `HERE = ROOT`. `Path` stays imported for `Path("/elsewhere")`.
- Every `"current": None` key is removed. The row keeps its `cwd` `Path("/elsewhere")` and its `then`
  `Outside("/elsewhere")`: the real registry finds no project there.
- Every other parametrized row keeps its `given`, its `when` and its `then`, except as listed below.

### 4.1 `test_delete_card.py`

- Row "outside every project, before any other check": `given` `{"cards": FAMILY}`.
- `test_deleting_a_blocker_frees_the_card_it_blocked`: the cards become `_home(C1, P1, C2)`, so `C2`'s parent is
  stored (decision D2). The edge, the delete of `C2_ID` and the expected `Shown(a_shown_detail(C1))` stay.
- `test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source`: `source = ROOT / "docs" / "notes.md"`
  (the rig's `ROOT`). The assertion reads `(wiring.board.show(ShowCard(HERE, D1_ID)), _backups(), _files())` and
  expects `(Missing(D1_ID), {DA_ID: NOTES}, ((source, NOTES),))`.
- `test_a_refused_delete_of_another_projects_document_removes_nothing`: reads
  `(wiring.app.ports.board.documents.in_project(AWAY.id), _backups())` and expects `((a_doc(DA_ID),), {DA_ID: NOTES})`.
- The three "leaves no reference" tests: `wiring.refs.stored` becomes `_stored_rows(wiring)`; the expected `set()`
  stays. These tests must first be seen storing the given refs (recipe step 4: flip the expectation to the given set
  before the delete is read, or assert a non-empty `_stored_rows` once, by hand), so an empty answer is not an empty
  store from the start.
- Private helpers, copied from `test_update_document.py`, not moved into `wired.py`: `_backups()`, `_files()`,
  `_stored_rows(wiring: Wired)` (definitions in section 4.3).

### 4.2 `test_show_card.py`

- `NOTES_PATH = ROOT / "docs" / "notes.md"` with the rig's `ROOT`; every `AWAY_ROOT / "docs" / "notes.md"` uses the
  rig's `AWAY_ROOT`; `ROOT / "docs" / "a.md"` and `"b.md"` use the rig's `ROOT`.
- New constant `HOME_AT = str(ROOT.resolve())`. The three `Escaped` rows become `Escaped("../outside.md", HOME_AT)`.
  Their `given` stays (`ESCAPING`, no source).
- Rows "outside every project even a known issue is refused" and "... a known card is refused (brd
  test_cli.py:395)": `given` `{"issues": ((HOME.id, I1_HOME),)}` and `{"cards": ((HOME.id, C1),)}`.
- `test_showing_a_card_syncs_its_projects_documents_and_no_others`: reads
  `(shown, _backups(), documents.in_project(HOME.id), documents.in_project(AWAY.id))` with
  `documents = wiring.app.ports.board.documents`; the expected
  `(Shown(a_shown_detail(C1)), {D1_ID: CHANGED, DA_ID: NOTES}, (REVISED,), (a_doc(DA_ID),))` stays.
- Private helper `_backups()` (section 4.3). `_files()` and `_stored_rows` are not needed here and are not added.

### 4.3 The read helpers (same text as `test_update_document.py`)

- `_backups() -> dict[str, bytes]`: each file under `DATA / "unlit" / "docs"`, keyed by its stem; `{}` when the folder
  does not exist.
- `_files() -> tuple[tuple[Path, bytes], ...]`: a sorted tuple of `(path, bytes)` for every file under `REPO`.
- `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]`: `{(src, ref.id, ref.origin)}` over
  `wiring.app.ports.board.refs.outgoing_in(HOME.id)` and `(AWAY.id)`.

## 5. Error paths

- A given the real stores refuse fails inside `wired(...)` with the store's error; it is not skipped. After section
  4.1 none is expected in these files.
- An unknown keyword (a `current` left behind) raises `TypeError` from `wired`, so a missed key shows at once.
- A `sources` path outside the sandbox (a leftover `/r/...`) fails with `PermissionError`; section 4 removes every
  such path. A `sources` path that already exists raises `FileExistsError`; the sandbox is empty before every test
  (`conftest.py`).
- Refusals each file covers over the real service, each seen reaching its own path:
  - delete: `Outside` (before every check, with the whole `FAMILY` stored), `Missing` (unknown, prefix, empty id),
    `Foreign` (a card of another project, with cascade, with children), `Elsewhere` (another project's issue),
    `Abroad` (another project's document), `Parental` (children, no cascade). The refused-delete tests read every
    given card back through `show`, the other project's issue through `show`, and the other project's document and
    backup through the real store and the backups folder.
  - show: `Outside` (a known card, a known issue), `Missing` (unknown, prefix), `Escaped` (the document itself, a
    card of its project, an issue of its project). The rows "another project's escaping document does not stop this
    project's card" and "a card of another project syncs its owner, not the current project" must answer `Shown`
    over real sync, so the sync is scoped to the entity's owner.

## 6. Tests that prove it

Every test is an integration test of `tests/modules/board/application/` (tier: integration: it drives the real
`BoardController` from `bootstrap/` over real SQLite and real disk in the sandbox, per design 5 and `AGENTS.md`). No
new test function is added and no row is added.

1. The 90 ids pass over real code: `uv run pytest -q --durations=10
   tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py`.
2. Recipe step 4, by hand and not committed: flip one row per `Result` variant and read the failure, which must show
   the real outcome the id names; then restore it. Variants:
   - delete: `Deleted` (a leaf, a subtree in order, an issue, a document, the escaping document), `Outside`,
     `Missing`, `Foreign`, `Elsewhere`, `Abroad`, `Parental`; plus one id of each standalone test (for the backups,
     documents, files and refs reads, flip an expected byte, document or row). For the three "leaves no reference"
     tests, check once that `_stored_rows(wiring)` holds the given refs before the delete.
   - show: `Shown`, `Viewed`, `Displayed` (synced, updated, lost), `Escaped` (each of its three rows), `Outside`
     (both rows), `Missing`; plus one id of each standalone test.
   - For each `test_a_refused_delete_deletes_nothing` row, print the real result of the delete once and check it is
     the refusal the id names (Review Focus 2: a row refused earlier than its id says proves nothing).
   A row that still passes flipped does not reach its path; its `given` is fixed.
3. `test_deleting_a_blocker_frees_the_card_it_blocked` is first seen blocked: before the delete, `show(C1_ID)` reads
   `status="blocked"` with `C2` as its blocker (by hand), so the unblocked answer after the delete is the delete's
   doing.
4. `uv run pytest -q tests/modules/board/application`: every board file passes.
5. `uv run pytest -q tests/architecture`: the fakes guard and the map rows.

## 7. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the two files> > /tmp/before.txt`; after, the same into `/tmp/after.txt`,
  then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for every board fake `helpers.py` builds, and
  `grep -rl "application.helpers" tests`: each still has a user (`test_import_board.py`); nothing is deleted and
  `LEGACY_BOARD` stays.
- `--durations=10`: no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): delete_card, show_card run the real code`, a body naming the removed
  `current` keys, the sandbox paths, the `P1` added to the blocker test's given, `Dropped: none` (or the dropped ids),
  and the `Plan-Hash` trailer.

## 8. Decisions

- **D1.** `"current": None` is removed rather than reproduced: the real `CurrentProject` answers by `cwd`, and
  `/elsewhere` is outside every sandbox root, as in RC.15 to RC.18a.
- **D2.** The blocker test's given gains `P1` rather than a parentless `C2`: `C2` stays the card every other test
  names, and a child whose parent is stored is a state the real store holds. The test's id and assertion still name
  what it proves (deleting a blocker frees the card it blocked).
- **D3.** The three escaping show rows get no source at `REPO / "outside.md"`: the real sync refuses the stored path
  before it reads it, as the trial showed. If the executor finds otherwise, the source is given as in
  `test_update_document.py`'s `ESCAPING_GIVEN`.
- **D4.** The read helpers stay private to each file, as in RC.17a to RC.18a.
- **D5.** If `--collect-only` disagrees with the counts in section 1, the collected ids win.

## 9. Out of scope

- Task 19 (`test_import_board.py`), `helpers.py`, the eleven board fakes, their port tests and `LEGACY_BOARD` (all
  still have a user); RC.18a's files and every earlier, landed board file.
- `tests/modules/board/application/wired.py`, `tests/modules/board/builders.py`, `tests/fakes/edges.py`,
  `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`.
- Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.
- Any change in `unlit/`, unless a real-code test finds a bug (then fixed with a test and, if it deviates from `am`,
  written up in `docs/project/engine-deviations.md`). None is expected.
- `docs/project/engine-test-map/`: no row names these files.

---

# RC.18b tests(board): delete_card, show_card run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_delete_card.py` and `test_show_card.py` drive the real `BoardController` over `wired(...)`, with real SQLite and real disk in the sandbox, every one of their 90 ids kept.

**Architecture:** Each file swaps its `helpers` import and its `builders` `ROOT`/`AWAY_ROOT` for `tests/modules/board/application/wired.py`, sets `HERE = ROOT`, drops every `"current": None` key, names `Escaped` roots by the resolved sandbox root, and turns each read of a fake into a real read (the backups folder under `DATA`, the files under `REPO`, `wiring.app.ports.board.documents`, `wiring.app.ports.board.refs.outgoing_in`). The blocker test gains the parent `P1` its child `C2` names. `wired.py`, `builders.py`, `helpers.py` and `unlit/` do not change.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-18b-tests-board-fb008655.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (through the controller, a port of `App.ports`, or disk).
- Tests run real code and fake only the edges; disk and SQLite are real in the sandbox; no fake is added for own code, disk or SQLite.
- Every root and every path of a row is under `SANDBOX`; `Path("/elsewhere")` stays as the outside `cwd`.
- Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/`.
- `wired.py`, `helpers.py`, `builders.py`, `tests/fakes/edges.py`, every fake, `LEGACY_BOARD` and everything under `unlit/` stay unchanged.
- Never loosen the profile, a guard, a gate or an existing test. No wall clock in a test.
- Any test over 1 s in `--durations=10` is fixed or named in the report.
- Line length limit (ruff): 140.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. **A refused delete refused earlier than its id says** (e.g. "a foreign card with children and cascade" answering `Missing` because the given was not written): the row would pass `test_a_refused_delete_deletes_nothing` while proving nothing. Pinned by Step 6, which prints the real result of each of its 8 rows. Verified while writing this plan: `Missing` ×3 (unknown, prefix, empty), `Foreign` ×4, `Parental` ×1.
2. **An empty refs store from the start**: the three "leaves no reference" tests expect `set()`; if `wired(refs=...)` stored nothing, they pass vacuously. Pinned by Step 7, which reads `_stored_rows(wiring)` before the delete (verified non-empty: two rows each).
3. **The blocker test freed by nothing**: if `C1` were never blocked over real code, the unblocked answer after the delete proves nothing. Pinned by Step 7, which asserts `C1` reads `blocked` by `C2` before the delete (verified).
4. **An escaping stored path named against the resolved sandbox root**: `Escaped` names `str(ROOT.resolve())`; a leftover `"/r/home"` fails. The real sync refuses the stored path before it reads it, so no `REPO / "outside.md"` source is needed (spec D3). Pinned by the three `Escaped` ids in Step 5 and their flip in Step 6.
5. **Sync scoped to the entity's owner**: a card of AWAY or a HOME card next to AWAY's escaping document must answer `Shown`, and showing a HOME card must not rewrite AWAY's backup or row. Pinned by the rows "another project's escaping document does not stop this project's card", "a card of another project syncs its owner, not the current project", and `test_showing_a_card_syncs_its_projects_documents_and_no_others` (real backups and real document rows) in Step 5, and its flip in Step 6.

## File Structure

- Modify: `tests/modules/board/application/test_delete_card.py` — import swap (`ROOT`, `Wired`, `controller`, `wired` from `wired`; `DATA`, `REPO` from `edges`; `ROOT` out of the `builders` list), `HERE = ROOT`, one `"current": None` removed, private `_backups()`, `_files()`, `_stored_rows()`, `P1` added to the blocker test's given, five fake-read assertions made real.
- Modify: `tests/modules/board/application/test_show_card.py` — import swap (`AWAY_ROOT`, `ROOT`, `controller`, `wired` from `wired`; `DATA` from `edges`; `AWAY_ROOT`, `ROOT` out of the `builders` list), `HERE = ROOT`, `HOME_AT`, three `Escaped` expectations, two `"current": None` removed, private `_backups()`, one fake-read assertion made real.
- Unchanged: `wired.py`, `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: `test_delete_card.py` and `test_show_card.py` on `wired.py`

One task: the two files are one migration, committed once with the message of spec section 7. The tests already exist and pass on the fake rig; the RED of this card is the swap itself (Step 3 shows the old fake reads failing over the new rig) and the flips of Step 6 (recipe step 4).

**Files:**
- Modify: `tests/modules/board/application/test_delete_card.py:6,23,51,72,83,142,171-172,178,193,199,205`
- Modify: `tests/modules/board/application/test_show_card.py:8,11,32,58,132-137,142,147,212,216`

**Interfaces:**
- Consumes (unchanged, from `tests/modules/board/application/wired.py`): `ROOT: Path` (`REPO / "home"`), `AWAY_ROOT: Path` (`REPO / "away"`), `Wired(board: BoardController, app: App)`, `wired(**given) -> Wired`, `controller(**given) -> BoardController`. Keywords used: `cards`, `issues`, `documents`, `sources`, `backups`, `edges`, `refs`, `tags`, `comments`, `others`. An unknown keyword (e.g. `current`) raises `TypeError`.
- Consumes (unchanged, from `tests/fakes/edges.py`): `DATA: Path` (backups are files `DATA / "unlit" / "docs" / <document id>.*`), `REPO: Path` (`DATA` is not under it).
- Consumes (real ports, unchanged): `app.ports.board.documents.in_project(project_id: str) -> tuple[Document, ...]`; `app.ports.board.refs.outgoing_in(project_id: str) -> Mapping[str, tuple[Reference, ...]]` (`Reference.id`, `Reference.origin`).
- Produces: private helpers only. `test_delete_card.py`: `_backups() -> dict[str, bytes]`, `_files() -> tuple[tuple[Path, bytes], ...]`, `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]`. `test_show_card.py`: `_backups() -> dict[str, bytes]`.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `90 tests collected in ...`. If the count differs, the collected ids win (spec D5).

- [ ] **Step 2: Swap the rig in both files (imports, `HERE`, `current`, sandbox roots)**

In `tests/modules/board/application/test_delete_card.py`, replace
```python
from tests.modules.board.application.helpers import controller, wired
```
with
```python
from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
```
In the `from tests.modules.board.builders import (...)` list, delete the line
```python
    ROOT,
```
(between `P1_ID,` and `UNKNOWN,`). Replace
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
```
`Path` stays imported (`Path("/elsewhere")`, and `_files()` below). Replace
```python
    pytest.param({"cards": FAMILY, "current": None}, _delete(P1_ID, cwd=Path("/elsewhere")), Outside("/elsewhere"),
```
with
```python
    pytest.param({"cards": FAMILY}, _delete(P1_ID, cwd=Path("/elsewhere")), Outside("/elsewhere"),
```

In `tests/modules/board/application/test_show_card.py`, replace
```python
from tests.modules.board.application.helpers import controller, wired
```
with
```python
from tests.fakes.edges import DATA
from tests.modules.board.application.wired import AWAY_ROOT, ROOT, controller, wired
```
In the `from tests.modules.board.builders import (...)` list, delete the line `    AWAY_ROOT,` (after `AWAY,`) and the line `    ROOT,` (after `NOW,`). Replace
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
HOME_AT = str(ROOT.resolve())
```
`NOTES_PATH = ROOT / "docs" / "notes.md"`, every `AWAY_ROOT / "docs" / "notes.md"` and `ROOT / "docs" / "a.md"`, `"b.md"` stay as written: they now resolve to the rig's sandbox roots.

Replace each of the three occurrences of
```python
Escaped("../outside.md", "/r/home")
```
with
```python
Escaped("../outside.md", HOME_AT)
```
(rows "a document whose stored path escapes the root", "a card whose project holds an escaping document (brd views.py:86)", "an issue whose project holds an escaping document"; their `given` stays `ESCAPING`, no source).

Replace
```python
    pytest.param({"issues": ((HOME.id, I1_HOME),), "current": None}, ShowCard(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
```
with
```python
    pytest.param({"issues": ((HOME.id, I1_HOME),)}, ShowCard(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
```
and
```python
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, ShowCard(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
```
with
```python
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
```
Check none is left: `grep -n '"current"\|/r/' tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py` prints nothing.

- [ ] **Step 3: Run both files; see what the swap alone leaves failing (RED)**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py 2>&1 | grep -E "^FAILED|passed|failed"
```
Expected: `7 failed, 83 passed`, the failures being exactly:
- `test_delete_card.py::test_deleting_a_blocker_frees_the_card_it_blocked` — `sqlite3.IntegrityError: FOREIGN KEY constraint failed` inside `wired(...)` (`C2`'s parent `P1` is not given);
- `test_delete_card.py::test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source`, `::test_a_refused_delete_of_another_projects_document_removes_nothing`, `::test_a_deleted_card_leaves_no_reference_to_it_and_none_of_its_own`, `::test_a_deleted_issue_leaves_no_reference_to_it_and_none_of_its_own`, `::test_a_deleted_document_leaves_no_reference_to_it_and_none_of_its_own` — `AttributeError: 'Wired' object has no attribute ...` (`backups`, `documents` or `refs`);
- `test_show_card.py::test_showing_a_card_syncs_its_projects_documents_and_no_others` — `AttributeError: 'Wired' object has no attribute 'backups'`.

Any other failure means Step 2 is wrong; fix it before going on.

- [ ] **Step 4: Make the seven tests real**

In `tests/modules/board/application/test_delete_card.py`, directly above `def _delete(card_id: str, cascade: bool = False, cwd: Path = HERE) -> DeleteCard:`, insert (two blank lines after it):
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


```

In `test_deleting_a_blocker_frees_the_card_it_blocked`, replace
```python
    board = controller(cards=_home(C1, C2), edges=((C1_ID, C2_ID),))
```
with
```python
    board = controller(cards=_home(C1, P1, C2), edges=((C1_ID, C2_ID),))
```

In `test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source`, replace
```python
    assert (wiring.board.show(ShowCard(HERE, D1_ID)), wiring.backups.stored, wiring.sources.files) == (
        Missing(D1_ID), {DA_ID: NOTES}, {source: NOTES})
```
with
```python
    assert (wiring.board.show(ShowCard(HERE, D1_ID)), _backups(), _files()) == (Missing(D1_ID), {DA_ID: NOTES}, ((source, NOTES),))
```
(`source = ROOT / "docs" / "notes.md"` stays; `ROOT` is now the rig's.)

In `test_a_refused_delete_of_another_projects_document_removes_nothing`, replace
```python
    assert (wiring.documents.in_project(AWAY.id), wiring.backups.stored) == ((a_doc(DA_ID),), {DA_ID: NOTES})
```
with
```python
    assert (wiring.app.ports.board.documents.in_project(AWAY.id), _backups()) == ((a_doc(DA_ID),), {DA_ID: NOTES})
```

In each of `test_a_deleted_card_leaves_no_reference_to_it_and_none_of_its_own`, `test_a_deleted_issue_leaves_no_reference_to_it_and_none_of_its_own` and `test_a_deleted_document_leaves_no_reference_to_it_and_none_of_its_own`, replace
```python
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), wiring.refs.stored) == (Shown(a_shown_detail(C1)), set())
```
with
```python
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), _stored_rows(wiring)) == (Shown(a_shown_detail(C1)), set())
```

In `tests/modules/board/application/test_show_card.py`, directly above `def test_showing_a_card_syncs_its_projects_documents_and_no_others():`, insert (two blank lines after it):
```python
def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


```
In that test, replace
```python
    assert (shown, wiring.backups.stored, wiring.documents.in_project(HOME.id), wiring.documents.in_project(AWAY.id)) == (
```
with
```python
    documents = wiring.app.ports.board.documents
    assert (shown, _backups(), documents.in_project(HOME.id), documents.in_project(AWAY.id)) == (
```
The expected tuple on the next line stays.

- [ ] **Step 5: Run both files with durations (GREEN)**

Run:
```bash
timeout 600 uv run pytest -q --durations=10 tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py 2>&1 | tail -14
```
Expected: `90 passed`; no line of the durations table over `1.00s` (the trial's slowest call was about 0.10 s). A test over 1 s is fixed or named in the report.

- [ ] **Step 6: Flip one row per `Result` variant and read the failure (recipe step 4; by hand, not committed)**

For each item below, change only the expected value, run the single id, check the failure shows the real outcome the id names, then restore the line exactly. Run a single id as:
```bash
timeout 300 uv run pytest -q "tests/modules/board/application/test_delete_card.py::test_delete_card[a leaf card with cascade]" 2>&1 | grep -E "assert|passed|failed"
```
`test_delete_card.py`:
- `[a leaf card with cascade]`: `Deleted((C1_ID,))` → `Deleted(())`; failure shows `Deleted(ids=('c1c1…',))`.
- `[a subtree, in brd's order (brd test_core.py:357, test_cli.py:564)]`: `Deleted(FAMILY_ORDER)` → `Deleted(tuple(reversed(FAMILY_ORDER)))`; failure shows the real children-first order.
- `[an issue, cascade ignored]`, `[a document, cascade ignored]`, `[delete does not sync: an escaping document is deleted]`: `Deleted((X,))` → `Deleted(())`.
- `[outside every project, before any other check]`: `Outside("/elsewhere")` → `Outside("/x")`; failure shows `Outside(cwd='/elsewhere')`.
- `[an empty id is unknown]`: `Missing("")` → `Missing("x")`.
- `[a foreign card with children is refused as foreign]`: `Foreign(F1_ID, AWAY)` → `Foreign(F1_ID, HOME)`.
- `[another project's issue with cascade]`: `Elsewhere(IA_ID, AWAY)` → `Elsewhere(IA_ID, HOME)`.
- `[another project's document with cascade]`: `Abroad(DA_ID, AWAY)` → `Abroad(DA_ID, HOME)`.
- `[a card with children, no cascade (brd test_core.py:349, test_cli.py:553)]`: `Parental(P1_ID)` → `Parental(C1_ID)`.
- `test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source`: `{DA_ID: NOTES}` → `{DA_ID: b"x"}`, then (restored) `((source, NOTES),)` → `((source, b"x"),)`; each failure shows the real bytes.
- `test_a_refused_delete_of_another_projects_document_removes_nothing`: `(a_doc(DA_ID),)` → `()`; failure shows the AWAY document row.
- `test_a_refused_delete_of_another_projects_issue_deletes_nothing`, `test_deleted_cards_are_gone_and_the_others_are_kept`, `test_a_deleted_issue_frees_the_card_it_blocked_and_is_listed_no_more`, `test_a_card_held_by_two_issues_stays_held_by_the_one_left`, `test_a_deleted_document_no_longer_shows_among_a_cards_blockers`, `test_a_deleted_target_vanishes_from_a_refs_list_while_another_is_kept`: flip the expected `Shown`/`Viewed`/`Missing`/`Filed` (e.g. `Shown(a_shown_detail(C1))` → `Shown(a_shown_detail(C1, status="blocked"))`); each fails.
- `test_a_deleted_card_leaves_no_link_to_it_brd_test_refs_py_95`, `test_a_deleted_document_leaves_no_link_from_a_card_naming_its_stem_brd_test_documents_py_250`: `== ()` → `== (None,)`; each fails.

`test_show_card.py` (rows of `test_show_card[...]`):
- `[a card of this project is shown with its owner (brd test_cli.py:416)]`: `HOME` → `AWAY` in the expected detail.
- `[an issue of this project is viewed with its owner]`: `a_viewed_detail(I1_HOME)` → `a_viewed_detail(I1_HOME, AWAY)`.
- `[a document of this project, synced (brd test_cli.py:1224)]`, `[a changed source shows updated, its new hash and time]`, `[a lost document has no content]`: change the state argument (`"synced"`/`"updated"`/`"lost"`) of `a_displayed_detail` to another one (for the first, add `"lost", None`); each fails showing the real state.
- Each of the three `Escaped` rows: `HOME_AT` → `"/r/home"`; failure shows `Escaped(path='../outside.md', root='<sandbox>/repo/home')`.
- Both `Outside` rows: `Outside("/elsewhere")` → `Outside("/x")`.
- `[an unknown id is missing (brd test_cli.py:452)]`: `Missing("nope")` → `Missing("x")`.
- `test_showing_a_card_syncs_its_projects_documents_and_no_others`: `{D1_ID: CHANGED, DA_ID: NOTES}` → `{D1_ID: CHANGED, DA_ID: CHANGED}`, then (restored) `(a_doc(DA_ID),)` → `()`; each fails showing AWAY's untouched backup or row.
- `test_showing_a_card_sees_a_link_from_a_document_edited_on_disk_brd_test_cli_docs_py_72`, `test_showing_a_document_sees_a_link_from_one_synced_after_it`: `== (Reference(...),)` → `== ()`; each fails.

A row that still passes flipped does not reach its path; fix its `given`. After restoring, `git diff --stat` shows only the Step 2 and Step 4 changes.

Then print the real result of every `test_a_refused_delete_deletes_nothing` row (Review Focus 1), and see the blocker
and the stored refs before the delete (Review Focus 2 and 3). Create `tests/modules/board/application/test_zz_probe.py`
(deleted at the end of Step 7, never committed):
```python
import pytest

from tests.modules.board.application import test_delete_card as t
from tests.modules.board.application.wired import controller, wired
from tests.modules.board.builders import D1_ID, HOME, I1_ID, a_doc, a_shown_detail
from unlit.modules.board.contract import Blocker, ShowCard, Shown

ISSUE_REFS = ((t.C1_ID, I1_ID, "explicit"), (I1_ID, t.C1_ID, "explicit"))
DOC_REFS = ((t.C1_ID, D1_ID, "explicit"), (D1_ID, t.C1_ID, "link"))


@pytest.mark.parametrize("cards, when", [p.values for p in t.test_a_refused_delete_deletes_nothing.pytestmark[0].args[1]])
def test_probe(cards, when):
    print("\nREFUSED", type(controller(cards=cards).delete(when)).__name__)


def test_blocked_before_the_delete():
    board = controller(cards=t._home(t.C1, t.P1, t.C2), edges=((t.C1_ID, t.C2_ID),))
    blocked = Shown(a_shown_detail(t.C1, status="blocked", blockers=(Blocker(t.C2_ID, "card", HOME, "Second child", "todo", False),)))
    assert board.show(ShowCard(t.HERE, t.C1_ID)) == blocked


def test_card_refs_stored_before_the_delete():
    assert t._stored_rows(wired(cards=t._home(t.C1, t.P1), refs=t.TWO_WAYS)) == set(t.TWO_WAYS)


def test_issue_refs_stored_before_the_delete():
    assert t._stored_rows(wired(cards=t._home(t.C1), issues=((HOME.id, t.I1),), refs=ISSUE_REFS)) == set(ISSUE_REFS)


def test_document_refs_stored_before_the_delete():
    assert t._stored_rows(wired(cards=t._home(t.C1), documents=((HOME.id, a_doc()),), refs=DOC_REFS)) == set(DOC_REFS)
```
Run:
```bash
timeout 300 uv run pytest -q -s tests/modules/board/application/test_zz_probe.py -k test_probe 2>&1 | grep -E "REFUSED|passed|failed"
```
Expected, in row order: `Missing`, `Missing`, `Missing`, `Foreign`, `Foreign`, `Foreign`, `Foreign`, `Parental`, then
`8 passed, 4 deselected`.

- [ ] **Step 7: See the blocker and the stored refs before the delete (Review Focus 2 and 3; by hand, not committed)**

Run the other four probes of the file from Step 6, then delete it:
```bash
timeout 300 uv run pytest -q tests/modules/board/application/test_zz_probe.py -k "not test_probe" 2>&1 | tail -3; rm tests/modules/board/application/test_zz_probe.py; git status --short
```
Expected: `4 passed, 8 deselected` (`C1` reads `blocked` by `C2` before any delete; each of the three "leaves no
reference" givens stores its two refs, so the `set()` after the delete is the delete's doing). `git status --short` then
lists only the two test files (and the untracked spec and plan, if not yet committed).

- [ ] **Step 8: Ids unchanged, fakes still used, whole board directory green**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt
```
Expected: only the last line (`90 tests collected in <time>`) differs, by its time. Any id line gone goes under `Dropped:` in the commit.

Run:
```bash
grep -rl "board.application.helpers" tests; for f in FakeBoardLoader FakeCardRepo FakeCommentRepo FakeCurrentProject FakeDocumentBackups FakeDocumentRepo FakeIssueRepo FakeRefRepo FakeSnapshotFile FakeSourceFiles FakeTagRepo; do echo "$f: $(grep -rlw $f tests | grep -v '/fakes/' | grep -v 'test_fake_' | tr '\n' ' ')"; done
```
Expected: the first grep prints `tests/modules/board/application/test_import_board.py` only; each fake still names `tests/modules/board/application/helpers.py` (whose user is `test_import_board.py`). Nothing is deleted; `LEGACY_BOARD` stays.

Run:
```bash
timeout 900 uv run pytest -q tests/modules/board/application tests/architecture 2>&1 | tail -3
```
Expected: all pass, no failure.

- [ ] **Step 9: Gates**

Run:
```bash
timeout 1800 uv run pytest -q 2>&1 | tail -3 && uv run ruff check && uv run xarch check --strict
```
Expected: pytest all pass; `All checks passed!`; `xarch` reports no violation.

- [ ] **Step 10: Commit**

```bash
git add tests/modules/board/application/test_delete_card.py tests/modules/board/application/test_show_card.py
git commit -m "$(cat <<'EOF'
tests(board): delete_card, show_card run the real code

The two files drive the real BoardController over wired(...), with
real SQLite and real disk in the sandbox. HERE is the sandbox root
ROOT, and "current": None is removed (one row in test_delete_card,
two in test_show_card): the real CurrentProject answers Outside for
/elsewhere. Sources live under the rig's ROOT and AWAY_ROOT, and
Escaped names the resolved sandbox root.

test_deleting_a_blocker_frees_the_card_it_blocked gives P1, the
parent its C2 names, so the real cards table stores the child.

Fake reads become real reads: backups through the files under
DATA/unlit/docs, documents through App.ports.board.documents, refs
through App.ports.board.refs.outgoing_in over both projects, and a
deleted document's kept source through every file under REPO.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the hash the run gives this plan>
EOF
)"
```
The `Plan-Hash` trailer is the one the run records for this plan (see the `docs_commit` commit that added this file:
`git log -1 --format=%B -- docs/superpowers/plans/rc-18b-tests-board-fb008655.md | grep Plan-Hash`). If an id was
dropped, replace `Dropped: none` with the list in the form `<id>: fake-only` or `<id>: moved to <test id>`.
<!-- task-pipeline: validated -->
