# RC.17a tests(board): export_board, close_issue, list_documents run the real code

Card `c9d9b82d`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 17. It is cut by files into RC.17a (this card) and RC.17b (`test_add_comment.py`, `test_add_document.py`). "The
migration recipe" applies whole. RC.14 wrote the rig `tests/modules/board/application/wired.py`. RC.15 (`8e2584e8`),
RC.16a (`81fadd0d`) and RC.16b (`3727b0ee`) moved earlier files onto it and set the pattern this card follows.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These three files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds. They run over `wired(...)`, with real SQLite and real disk in the sandbox. Only the edges are fake.

`test_export_board.py` (15 collected ids), `test_close_issue.py` (24), `test_list_documents.py` (37): 471 lines, 76
ids. All 76 pass on the old rig today.

Every test keeps its path, its function name and its ids. No id is expected to go. `wired.py` does not change.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Tests run real code and fake only the edges (the ten of 4.1 plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for own code, disk or SQLite. | design 3.1 (l. 53-91), 4.1-4.4 (l. 215-299) |
| `wired(**given)` / `controller(**given)` write the state through the real controllers and `App.ports`. Every root and every path of a row is under `SANDBOX`. | design 5.2-5.3 (l. 341-402); plan Story C "Interfaces" (l. 546-569) |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`. | design 7 (l. 457-475); plan recipe step 6 |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (through the controller, a port of `App.ports`, or disk). | design 7; plan recipe step 5; plan Story C l. 570 |
| Each file is seen failing with its expected outcome flipped, one row per `Result` variant. | plan recipe step 4; plan Review Focus 2 |
| A fake or helper with no user left is deleted with its port test and its `LEGACY_BOARD` entry. | plan recipe step 7 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8 (l. 476-494); plan recipe step 8 |
| No `#` comments; docstrings state the contract only; no wall clock; profile, guards, gates and existing tests are not loosened. | plan Global Constraints; `CLAUDE.md` |
| Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/`. | `uv run xarch where tests/modules/board/application/test_export_board.py` (tier: integration) |
| Where the card, the design or the plan disagree with the code about a name, a signature or a count, the code wins. | card rules |

## 3. What exists now (verified in this checkout)

- `test_export_board.py` and `test_list_documents.py` import `controller` and `wired` from `helpers.py`, the fake rig.
  `test_close_issue.py` imports `controller` from it.
- `test_export_board.py` imports `ROOT`, `AWAY_ROOT`, `HOME_RECORD` and `AWAY_RECORD` from `tests.modules.board.builders`.
  There they are `/r/home`, `/r/away` and records rooted there. `test_list_documents.py` imports `ROOT` from
  `builders`. `test_close_issue.py` defines `HERE = Path("/r/home")`.
- `wired.py` exports `ROOT = REPO / "home"`, `AWAY_ROOT = REPO / "away"`, `HOME_RECORD`, `AWAY_RECORD` (the `builders`
  records rooted at those paths), `Wired(board, app)`, `wired` and `controller`. It accepts every keyword these files use
  (`registered`, `cards`, `issues`, `comments`, `edges`, `tags`, `refs`, `documents`, `sources`, `backups`, `now`)
  except `current`, which it does not have.
- Rows with `"current": None` (seven): export "every project from outside every project", "no registered project",
  "outside every project (brd test_snapshot.py:363)", "with everything, one escaping path refuses the whole export";
  close_issue "outside every project, before the reason"; list_documents "outside every project", "the current
  project before the tags".
- `SnapshotService.export` (`unlit/modules/board/application/services/snapshot_service.py:26-30`) asks for the current
  project only when `everything` is false. `required_project(start, found)` raises `NoCurrentProject(start)` with
  `start = str(cwd)`, not resolved. The controller answers it as `Outside(error.start)` (`controller.py:547-554`).
- `Escaped` names the resolved project root (`unlit/modules/board/application/logic/inside_root.py`), as
  `test_restore_document.py` shows with `HOME_AT = str(ROOT.resolve())`.
- Fake reads in these files (`helpers.Wired` exposes `documents`, `backups`, `refs`; `wired.Wired` has only `board` and
  `app`):
  - `wiring.backups.stored` (a dict of document id to bytes): export `test_each_exported_projects_documents_are_synced_before_its_entry_is_read`;
    list_documents `test_a_sync_writes_only_what_its_state_calls_for`, `test_another_projects_document_and_backup_are_untouched`,
    `test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays`, `test_an_invalid_tag_filter_syncs_nothing`.
  - `wiring.documents.get(id)` and `wiring.documents.in_project(pid)`: export
    `test_each_exported_projects_documents_are_synced_before_its_entry_is_read`,
    `test_a_document_whose_source_is_gone_exports_its_backup_and_keeps_its_hash`; list_documents
    `test_a_sync_writes_only_what_its_state_calls_for`, `test_another_projects_document_and_backup_are_untouched`,
    `test_an_invalid_tag_filter_syncs_nothing`.
  - `wiring.refs.stored` (a set of `(src, dst, origin)`): list_documents
    `test_listing_documents_reindexes_each_whose_source_changed`.
- The real `DocumentRepo` port has `get(document_id)` and `in_project(project_id)`
  (`ports/document_repo.py:13,38`). The real `RefRepo` port has `outgoing_in(project_id) -> Mapping[str,
  tuple[Reference, ...]]` (`ports/ref_repo.py:43`). The document backups are files `DATA / "unlit" / "docs" / <id>.*`,
  read by `_backups()` in `test_restore_document.py:38-42`.
- Real store facts: `blocked_by` has a foreign key on `card_id` only, so the edge `(C1_ID, GHOST)` is accepted;
  `refs.dst_id` has no foreign key, so the stale link `(D1_ID, GHOST, "link")` is accepted; every comment in these files
  targets an entity its given writes (`a_comment` defaults to `C1_ID`; `M2_ID` to `I1_ID`; `MA_ID` to `C3_ID`).
- No row of `docs/project/engine-test-map/` names any of the three files.
- `helpers.py` and all eleven board fakes keep users after this card (RC.17b and Tasks 18-19).

## 4. Behavior: `wired.py`

Unchanged. No keyword is added.

## 5. Behavior: the three files

Common to all three:

- Import `controller`, `wired` (where used), `Wired` (where a helper is typed with it), `ROOT`, `AWAY_ROOT`,
  `HOME_RECORD`, `AWAY_RECORD` (where used) from `tests.modules.board.application.wired`, in place of `helpers` and of
  the same names in `builders`. Every other name still comes from `builders`, which does not change.
- Every `"current": None` key is removed. A row that held only it becomes `{}`. A row whose `cwd` is `/elsewhere` keeps
  it: `/elsewhere` is outside both sandbox roots, so the real registry answers `Outside("/elsewhere")`.
- A path of a row that was outside the sandbox becomes one inside it: `Path("/r/outside.md")` becomes
  `REPO / "outside.md"` (from `tests.fakes.edges`). It is the same file that `ROOT / "../outside.md"` names, so the
  escaping rows still point at a real file outside the root. `wired()` writes `sources` to real disk, so no path
  outside the sandbox is written.
- An `Escaped` root becomes the resolved sandbox root: `"/r/home"` becomes `str(ROOT.resolve())`, `"/r/away"` becomes
  `str(AWAY_ROOT.resolve())`. Each file that needs it defines `HOME_AT` (and `AWAY_AT`) as module constants, as
  `test_restore_document.py` does.
- Every other parametrized row keeps its `given`, its `when` and its `then`.

### 5.1 `test_export_board.py` (15 ids)

- `NOTES_PATH` and `FAR_PATH` are built from the sandbox `ROOT` and `AWAY_ROOT`. The expected snapshots use the sandbox
  `HOME_RECORD` and `AWAY_RECORD`, because the real registry stores and returns those.
- Row "outside every project (brd test_snapshot.py:363)": the fake made `ROOT` belong to no project. Under real code
  `ROOT` is HOME's root. The row becomes `{"registered": (AWAY_RECORD,)}`, `ExportBoard(ROOT, False)`,
  `Outside(str(ROOT))`. HOME is not registered, so `ROOT` belongs to no project; the `when` stays the same. The id is
  kept. (The code wins on the exact `start` string: if the real controller names it differently, use what it names
  and say so in the commit body.)
- Row "a stored path escaping the root": `sources` `{REPO / "outside.md": CHANGED}`, `then`
  `Escaped("../outside.md", HOME_AT)`.
- Row "with everything, one escaping path refuses the whole export": `then` `Escaped("../outside.md", AWAY_AT)`.
- `test_each_exported_projects_documents_are_synced_before_its_entry_is_read`: `wiring.backups.stored[D1_ID]` becomes
  `_backups()[D1_ID]`. `wiring.documents.get(DA_ID)` becomes `wiring.app.ports.board.documents.get(DA_ID)`.
- `test_a_document_whose_source_is_gone_exports_its_backup_and_keeps_its_hash`: `wiring.documents.get(D1_ID)` becomes
  `wiring.app.ports.board.documents.get(D1_ID)`.
- `_backups() -> dict[str, bytes]`: a private helper of this file, the same as `test_restore_document.py:38-42` (each
  file under `DATA / "unlit" / "docs"`, keyed by its stem; `{}` when the folder does not exist).

### 5.2 `test_close_issue.py` (24 ids)

- `HERE = Path("/r/home")` becomes `HERE = ROOT`. `Path` stays imported for `/elsewhere`.
- The `current` key goes from the `Outside` row. Nothing else changes: every standalone test already reads through
  `show`, `list_issues` or `next_cards`.

### 5.3 `test_list_documents.py` (37 ids)

- `NOTES_PATH` and `BOTH_AT` are built from the sandbox `ROOT`.
- Rows "a stored path escaping the root", "a stored path climbing out through docs": `then` `Escaped(..., HOME_AT)`.
  The escaping rows (`ESCAPING`) use `{REPO / "outside.md": CHANGED}` as `sources`, including "the tags before the sync"
  and the escaping row of `test_a_sync_writes_only_what_its_state_calls_for`.
- `test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays`: `then` `Escaped("../outside.md", HOME_AT)`;
  `wiring.backups.stored` becomes `_backups()`. It relies on the real sync going in `created_at` order (D2 is `LATER`).
- `test_a_sync_writes_only_what_its_state_calls_for`, `test_another_projects_document_and_backup_are_untouched`,
  `test_an_invalid_tag_filter_syncs_nothing`: `wiring.documents.in_project(pid)` becomes
  `wiring.app.ports.board.documents.in_project(pid)`, and `wiring.backups.stored` becomes `_backups()`.
- `test_listing_documents_reindexes_each_whose_source_changed`: `wiring.refs.stored` becomes `_stored_rows(wiring)`, a
  private helper that reads `wiring.app.ports.board.refs.outgoing_in(HOME.id)` and `.outgoing_in(AWAY.id)` and answers
  `{(src, ref.id, ref.origin) for src, refs in both.items() for ref in refs}`. The expected sets do not change.
- `_backups()` as in 5.1, private to this file.

The two helpers stay private to each file and are not moved into `wired.py`: this card does not need to change
`wired.py`, and each is a few lines.

## 6. Error paths

- A given the real stores refuse fails inside `wired(...)` with the store's error; it is not skipped. None is expected
  (section 3, real store facts).
- An unknown keyword (a `current` left behind) raises `TypeError` from `wired`, so a missed key shows at once.
- A `sources` path that already exists raises `FileExistsError`; the sandbox is empty before every test, so none is
  expected.
- Refusals each file covers over the real service: export -> `Outside` (only when not `everything`), `Escaped` (a
  stored path escaping the root, with `everything` in another project); close_issue -> `Outside` before the reason,
  `Unreasoned` before an unknown or foreign id, `Absent` (unknown, a card id, a prefix), `Elsewhere`; list_documents ->
  `Outside` before the tags, `Malformed` before the sync, `Escaped` (escaping and climbing paths). Each refused-write
  test reads the real store or the real backups folder after the refusal.

## 7. Tests that prove it

Every test is an integration test of `tests/modules/board/application/` (tier: integration: it drives the real
`BoardController` from `bootstrap/` over real SQLite and real disk in the sandbox, per design 5 and `AGENTS.md`). No
unit test and no new test function is added; the proof is the existing 76 ids passing over real code, each file seen
failing first.

1. The 76 ids pass over real code: `uv run pytest -q --durations=10 tests/modules/board/application/test_export_board.py
   tests/modules/board/application/test_close_issue.py tests/modules/board/application/test_list_documents.py`.
2. Recipe step 4, by hand and not committed: flip one row per `Result` variant and read the failure, which must show
   the real outcome the id names; then restore it. Variants:
   - export_board: `Exported`, `Outside` (the rewritten row of 5.1), `Escaped` (both rows), plus each of the five
     standalone tests (for the two that read the backups or the document store, flip the expected bytes or document);
   - close_issue: `Closed`, `Outside`, `Unreasoned`, `Absent`, `Elsewhere`, plus each of the seven standalone tests;
   - list_documents: `Catalogued`, `Outside`, `Escaped`, `Malformed`, plus one id of each standalone test or
     parametrized function (for `test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays`, expect `KEPT`
     in place of `{D1_ID: CHANGED}`: it must fail, proving D1 was synced before D2 refused).
   A row that still passes flipped does not reach its path; its `given` is fixed (Review Focus 2).
3. Rows that prove the real store takes givens the fake took: `test_a_tree_keeps_a_blocker_of_another_project_and_one_that_is_no_entity_ascending`
   (edge to `GHOST`), `test_an_entry_holds_only_what_its_project_owns` (comments on a card, an issue and another
   project's card; tags; explicit and link refs), and the stale-ref rows of
   `test_listing_documents_reindexes_each_whose_source_changed` (link to `GHOST`).
4. `uv run pytest -q tests/modules/board/application`: the files still on `helpers.py` and those already moved pass.
5. `uv run pytest -q tests/architecture`: the fakes guard and the map rows.

## 8. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the three files> > /tmp/before.txt`; after, the same into
  `/tmp/after.txt`, then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for `FakeCardRepo`, `FakeIssueRepo`, `FakeRefRepo`, `FakeDocumentRepo`,
  `FakeCommentRepo`, `FakeTagRepo`, `FakeDocumentBackups`, `FakeSourceFiles`, `FakeCurrentProject`, and
  `grep -rl "application.helpers" tests`: each still has users; nothing is deleted and `LEGACY_BOARD` stays.
- `--durations=10`: no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): export_board, close_issue, list_documents run the real code`, body
  `Dropped: none` (or the dropped ids), the decisions of section 9, and the `Plan-Hash` trailer.

## 9. Decisions

- **D1.** `"current": None` is removed rather than reproduced: the real `CurrentProject` answers by `cwd`, and
  `/elsewhere` is outside every sandbox root, as in RC.15, RC.16a and RC.16b.
- **D2.** The export row "outside every project (brd test_snapshot.py:363)" keeps its id and its `when`; HOME is left
  out of `registered` so that `ROOT` is in no project. This keeps the row's meaning (a plain export from a folder of no
  project) without a fake.
- **D3.** Fake reads become real reads: backups through the backups folder on disk, documents through
  `app.ports.board.documents`, refs through `app.ports.board.refs.outgoing_in` over both projects.
- **D4.** If `--collect-only` disagrees with the counts in section 1, the collected ids win.

## 10. Out of scope

- RC.17b's files (`test_add_comment.py`, `test_add_document.py`) and the board files of Tasks 18-19; `helpers.py`, the
  eleven board fakes, their port tests and `LEGACY_BOARD` (all still have users).
- `wired.py` (no keyword needed), `tests/modules/board/builders.py`, `tests/fakes/edges.py`,
  `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`.
- Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.
- Any change in `unlit/`, unless a real-code test finds a bug (then fixed with a test and, if it deviates from `am`,
  written up in `docs/project/engine-deviations.md`). None is expected.

---

# RC.17a tests(board): export_board, close_issue, list_documents run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three board use-case test files drive the real `BoardController` over `wired(...)`, with real SQLite and real disk in the sandbox, every one of their 76 ids kept.

**Architecture:** No rig change: `tests/modules/board/application/wired.py` already accepts every keyword these files use except `current`, which goes. Each file swaps its `helpers` import (and the `builders` roots and records) for `wired`, moves every path into the sandbox, and names `Escaped` roots by the resolved sandbox root. Reads of fakes (`wiring.backups.stored`, `wiring.documents`, `wiring.refs.stored`) become real reads: the backups folder on disk, `wiring.app.ports.board.documents`, and `wiring.app.ports.board.refs.outgoing_in`.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-17a-tests-board-c9d9b82d.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on).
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

1. **A plain export from a folder of no project** (row "outside every project (brd test_snapshot.py:363)"): the fake made `ROOT` belong to no project; under real code `ROOT` is HOME's root, so leaving `registered` at its default would answer `Exported`, not `Outside`. The row registers only `AWAY_RECORD`. The real controller names the `start` as `str(ROOT)` (unresolved), verified. Pinned by Step 4 (the row passes) and Step 6 (its flip shows `Outside(start='.../repo/home')`).
2. **A sync that a refusal stops half-way**: D1 (created first) must be synced to disk before D2 (`LATER`, escaping) refuses, and the D1 backup must stay. Pinned by `test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays` reading the real backups folder (`_backups()`), and by Step 6's extra flip to `KEPT`, which must fail showing `{D1_ID: b'# New\n'}`.
3. **An escaping path refused by the real `inside_root`**: `Escaped` names the resolved root, not `/r/home`; a source written outside the root must be inside the sandbox (`REPO / "outside.md"`). Pinned by the four `Escaped` rows passing with `HOME_AT`/`AWAY_AT` in Step 4.
4. **A row that passes over real code without reaching its path**: pinned by Step 6, every id of every file failing with its `==` flipped. The sed flip misses the multi-line assertion of `test_an_entry_holds_only_what_its_project_owns`, so that one is flipped by hand.
5. **A given the real store refuses** (an edge to `GHOST`, a stale `link` ref to `GHOST`, comments on an issue and on another project's card): the fake took them; the real store must too, or the row fails inside `wired`. Pinned by `test_a_tree_keeps_a_blocker_of_another_project_and_one_that_is_no_entity_ascending`, `test_an_entry_holds_only_what_its_project_owns` and the three `STALE` rows of `test_listing_documents_reindexes_each_whose_source_changed` passing in Step 4.

## File Structure

- Modify: `tests/modules/board/application/test_export_board.py` — import swap, sandbox paths, `HOME_AT`/`AWAY_AT`/`OUT`, `_backups()`, four `"current": None` removed, the 363 row rewritten, two fake reads become real.
- Modify: `tests/modules/board/application/test_close_issue.py` — import swap, `HERE = ROOT`, one `"current": None` removed.
- Modify: `tests/modules/board/application/test_list_documents.py` — import swap, `OUT`/`HOME_AT`, `_backups()`, `_stored_rows()`, two `"current": None` removed, `Escaped` roots, four fake-read assertions and one refs assertion become real.
- Unchanged: `wired.py`, `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: Three board files on `wired.py`

One task: the three files are one mechanical migration and are committed once, with the message the spec gives (section 8). The "failing test" of this task is the flip of Step 6 (recipe step 4): the tests exist and pass on the fake rig; RED is seeing each id fail over real code with its expectation flipped.

**Files:**
- Modify: `tests/modules/board/application/test_export_board.py:8-35,54-55,66,84-95,143,154`
- Modify: `tests/modules/board/application/test_close_issue.py:8,48,78`
- Modify: `tests/modules/board/application/test_list_documents.py:7,20,44,75-79,96-98,111,117,123,129-130,142,162`

**Interfaces:**
- Consumes (unchanged, from `tests/modules/board/application/wired.py`): `ROOT: Path` (`REPO / "home"`),
  `AWAY_ROOT: Path` (`REPO / "away"`), `HOME_RECORD`, `AWAY_RECORD` (`ProjectRecord`s rooted there),
  `Wired(board: BoardController, app: App)`, `wired(**given) -> Wired`, `controller(**given) -> BoardController`.
  Keywords used: `registered`, `cards`, `issues`, `comments`, `edges`, `tags`, `refs`, `documents`, `sources`,
  `backups`, `now`.
- Consumes (unchanged, from `tests/fakes/edges.py`): `DATA: Path` (`SANDBOX / "data"`; the app's data dir is
  `DATA / "unlit"`, backups are files `DATA / "unlit" / "docs" / <id>.*`), `REPO: Path` (`SANDBOX / "repo"`).
- Consumes (real, unchanged): `wiring.app.ports.board.documents.get(document_id: str) -> Document | None`,
  `wiring.app.ports.board.documents.in_project(project_id: str) -> tuple[Document, ...]`,
  `wiring.app.ports.board.refs.outgoing_in(project_id: str) -> Mapping[str, tuple[Reference, ...]]`
  (`Reference.id`, `Reference.origin`).
- Produces: private helpers `_backups() -> dict[str, bytes]` (in `test_export_board.py` and `test_list_documents.py`)
  and `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]` (in `test_list_documents.py` only).

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_{export_board,close_issue,list_documents}.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `76 tests collected in ...`. If the count differs, the collected ids win (spec D4).

- [ ] **Step 2: Migrate `test_close_issue.py`**

In `tests/modules/board/application/test_close_issue.py`, replace
```python
from tests.modules.board.application.helpers import controller
```
with
```python
from tests.modules.board.application.wired import ROOT, controller
```
Replace
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
```
Replace
```python
    pytest.param({**_home(), "current": None}, CloseIssue(Path("/elsewhere"), I1_ID, "meh"), Outside("/elsewhere"),
```
with
```python
    pytest.param(_home(), CloseIssue(Path("/elsewhere"), I1_ID, "meh"), Outside("/elsewhere"),
```
`Path` stays imported (it is still used for `/elsewhere`).

- [ ] **Step 3a: Migrate `test_export_board.py` — imports and constants**

Replace
```python
from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import (
    AWAY,
    AWAY_RECORD,
    AWAY_ROOT,
    C1_ID,
```
with
```python
from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import AWAY_RECORD, AWAY_ROOT, HOME_RECORD, ROOT, controller, wired
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
```
In the same `builders` import list, delete the line `    HOME_RECORD,` (between `HOME,` and `I1_ID,`) and the line
`    ROOT,` (between `NOW,` and `a_card,`).

Replace
```python
FAR_PATH = AWAY_ROOT / "docs" / "notes.md"
```
with
```python
FAR_PATH = AWAY_ROOT / "docs" / "notes.md"
OUT = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
AWAY_AT = str(AWAY_ROOT.resolve())
```
Insert, right before `def _tree(card, children=()) -> CardTree:` (keeping two blank lines between top-level
definitions):
```python
def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}
```

- [ ] **Step 3b: Migrate `test_export_board.py` — rows and fake reads**

Replace the last five `pytest.param` rows of `test_export_board` (from the `{"current": None}` row with id "every project
from outside every project" to the end of the list) so the block reads:
```python
    pytest.param({}, ExportBoard(Path("/elsewhere"), True), Exported((_snapshot(HOME_RECORD), _snapshot(AWAY_RECORD))),
                 id="every project from outside every project (brd test_snapshot.py:354)"),
    pytest.param({"registered": ()}, ExportBoard(Path("/elsewhere"), True), Exported(()),
                 id="no registered project (brd test_snapshot.py:366)"),
    pytest.param({"registered": (AWAY_RECORD,)}, ExportBoard(ROOT, False), Outside(str(ROOT)),
                 id="outside every project (brd test_snapshot.py:363)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="../outside.md")),), "sources": {OUT: CHANGED}},
                 ExportBoard(ROOT, False), Escaped("../outside.md", HOME_AT),
                 id="a stored path escaping the root (brd documents.py:175)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID, source_path="../outside.md")),)},
                 ExportBoard(Path("/elsewhere"), True), Escaped("../outside.md", AWAY_AT),
                 id="with everything, one escaping path refuses the whole export"),
])
```
In `test_each_exported_projects_documents_are_synced_before_its_entry_is_read`, replace
```python
    assert ((mine.document, mine.state, mine.content), wiring.backups.stored[D1_ID], wiring.documents.get(DA_ID)) == (
```
with
```python
    assert ((mine.document, mine.state, mine.content), _backups()[D1_ID], wiring.app.ports.board.documents.get(DA_ID)) == (
```
In `test_a_document_whose_source_is_gone_exports_its_backup_and_keeps_its_hash`, replace
```python
    assert ((mine.document, mine.state, mine.content), wiring.documents.get(D1_ID)) == ((a_doc(), state, content), a_doc())
```
with
```python
    assert ((mine.document, mine.state, mine.content), wiring.app.ports.board.documents.get(D1_ID)) == ((a_doc(), state, content), a_doc())
```

- [ ] **Step 3c: Migrate `test_list_documents.py` — imports, constants, helpers**

Replace
```python
from tests.modules.board.application.helpers import controller, wired
```
with
```python
from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
```
In the `builders` import list, delete the line `    ROOT,` (between `NOW,` and `a_card,`).

Replace
```python
ESCAPING = ((HOME.id, a_doc(source_path="../outside.md")),)
```
with
```python
OUT = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
ESCAPING = ((HOME.id, a_doc(source_path="../outside.md")),)
```
Insert, right after the `AB = {...}` constant (two lines ending `(D2_ID, "x"))}`) and before
`@pytest.mark.parametrize("given, when, then", [`, with two blank lines around each function:
```python
def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}
```

- [ ] **Step 3d: Migrate `test_list_documents.py` — rows and fake reads**

Every one of these is a whole-file replacement of an exact string:
- `{Path("/r/outside.md"): CHANGED}` → `{OUT: CHANGED}` (three places: the rows "a stored path escaping the root (brd
  test_documents.py:236)", "the tags before the sync", "an escaping path leaves its backup (brd test_documents.py:236)").
- `"/r/home")` → `HOME_AT)` (three places: the two `Escaped` rows of `test_list_documents` and the one in
  `test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays`).
- `{"current": None}` → `{}` (two places: rows "outside every project" and "the current project before the tags").
- `wiring.documents.in_project` → `wiring.app.ports.board.documents.in_project` (three places).
- `wiring.backups.stored` → `_backups()` (four places).
- `wiring.refs.stored` → `_stored_rows(wiring)` (one place).

One way:
```bash
f=tests/modules/board/application/test_list_documents.py
sed -i -e 's|{Path("/r/outside.md"): CHANGED}|{OUT: CHANGED}|g' -e 's|"/r/home")|HOME_AT)|g' -e 's|{"current": None}|{}|g' \
  -e 's|wiring\.documents\.in_project|wiring.app.ports.board.documents.in_project|g' -e 's|wiring\.backups\.stored|_backups()|g' \
  -e 's|wiring\.refs\.stored|_stored_rows(wiring)|g' $f
```
After it, these lines read:
```python
    pytest.param({}, ListDocuments(Path("/elsewhere"), False), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"documents": ESCAPING, "sources": {OUT: CHANGED}, "backups": KEPT}, ListDocuments(ROOT, False),
                 Escaped("../outside.md", HOME_AT), id="a stored path escaping the root (brd test_documents.py:236)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="docs/../../outside.md")),)}, ListDocuments(ROOT, False),
                 Escaped("docs/../../outside.md", HOME_AT), id="a stored path climbing out through docs"),
```
```python
    pytest.param({"documents": ESCAPING, "sources": {OUT: CHANGED}, "backups": KEPT},
                 ListDocuments(ROOT, False, ("bad tag",)), Malformed("bad tag"), id="the tags before the sync"),
    pytest.param({}, ListDocuments(Path("/elsewhere"), False, ("bad tag",)), Outside("/elsewhere"),
                 id="the current project before the tags"),
```
```python
    pytest.param({"documents": ESCAPING, "sources": {OUT: CHANGED}, "backups": KEPT},
                 (a_doc(source_path="../outside.md"),), KEPT, id="an escaping path leaves its backup (brd test_documents.py:236)"),
])
def test_a_sync_writes_only_what_its_state_calls_for(given, documents, backups):
    wiring = wired(**given)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups()) == (documents, backups)


def test_another_projects_document_and_backup_are_untouched():
    wiring = wired(documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), sources={NOTES_PATH: CHANGED}, backups={DA_ID: NOTES})
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert (wiring.app.ports.board.documents.in_project(AWAY.id), _backups()) == ((a_doc(DA_ID),), {D1_ID: CHANGED, DA_ID: NOTES})


def test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays():
    wiring = wired(documents=((HOME.id, a_doc()), (HOME.id, a_doc(D2_ID, "../outside.md", created_at=LATER))),
                   sources={NOTES_PATH: CHANGED}, backups=KEPT)
    assert (wiring.board.list_documents(ListDocuments(ROOT, False)), _backups()) == (
        Escaped("../outside.md", HOME_AT), {D1_ID: CHANGED})
```
```python
def test_an_invalid_tag_filter_syncs_nothing():
    wiring = wired(documents=D1_HOME, sources={NOTES_PATH: CHANGED}, backups=KEPT)
    wiring.board.list_documents(ListDocuments(ROOT, False, ("bad tag",)))
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups()) == ((a_doc(),), KEPT)
```
```python
def test_listing_documents_reindexes_each_whose_source_changed(given, rows):
    wiring = wired(cards=((HOME.id, a_card(C1_ID)),), documents=D1_HOME, **given)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert _stored_rows(wiring) == rows
```
`Path` stays imported in both files (`/elsewhere`).

- [ ] **Step 3e: Nothing of the fake rig is left**

Run:
```bash
grep -nE 'application\.helpers|"current"|"/r/|wiring\.(backups|documents|refs)\b' tests/modules/board/application/test_{export_board,close_issue,list_documents}.py
```
Expected: no output.

- [ ] **Step 4: Run the three files (GREEN) and compare the ids**

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_{export_board,close_issue,list_documents}.py 2>&1 | tail -14
uv run pytest --collect-only -q tests/modules/board/application/test_{export_board,close_issue,list_documents}.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt && echo SAME
uv run ruff check tests/modules/board/application
```
Expected: `76 passed` (about 6 s; the slowest test about 0.2 s, none over 1 s), `SAME`, `All checks passed!`.
If ruff reports `I001` on an import line, run `uv run ruff check --fix tests/modules/board/application` and re-run.
If the 363 row fails with a differing `start` string, the code wins (spec 5.1): use the string the real controller
names and say so in the commit body.

- [ ] **Step 5: The neighbours still pass**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/board/application tests/architecture 2>&1 | tail -1
```
Expected: `1227 passed` (about 1 min), or more if other cards landed; no failure.

- [ ] **Step 6: See every id fail with its expectation flipped (recipe step 4), then restore**

Stage the work so the flip can be undone from the index:
```bash
git add tests/modules/board/application/test_{export_board,close_issue,list_documents}.py
```
Flip every top-level assertion of one file at a time (the last ` == ` of each one-line `    assert` becomes ` != `),
run it, read the failures, and restore it from the index:
```bash
cd tests/modules/board/application
for f in test_export_board test_close_issue test_list_documents; do
  sed -i 's/^\(    assert .*\) == /\1 != /' $f.py
  timeout 120 uv run pytest -q --tb=line $f.py > /tmp/flip-$f.txt 2>&1; echo "$f: $(tail -1 /tmp/flip-$f.txt)"
  git checkout -- $f.py
done
cd -
```
Expected: `test_export_board: 14 failed, 1 passed`, `test_close_issue: 24 failed`, `test_list_documents: 37 failed`.
The one export pass is `test_an_entry_holds_only_what_its_project_owns`, whose `==` sits on the assertion's second
line; flip it by hand:
```bash
f=tests/modules/board/application/test_export_board.py
sed -i 's/entry\.tags, entry\.refs) == (/entry.tags, entry.refs) != (/' $f
timeout 120 uv run pytest -q --tb=line $f -k only_what 2>&1 | tail -1
git checkout -- $f
```
Expected: `1 failed, 14 deselected`.

Then the extra flip of spec 7.2 for the refusal test (D1 synced before D2 refused):
```bash
f=tests/modules/board/application/test_list_documents.py
sed -i 's|Escaped("../outside.md", HOME_AT), {D1_ID: CHANGED})|Escaped("../outside.md", HOME_AT), KEPT)|' $f
timeout 120 uv run pytest -q $f -k refusal 2>&1 | grep -E "^E  .*At index|failed|passed"
git checkout -- $f
git status --short
```
Expected: `1 failed`, with `At index 1 diff: {'d0d0...': b'# New\n'} != {'d0d0...': b'# Notes\n'}`; `git status` shows
the three files staged (`M `) and no unstaged change.

Read `/tmp/flip-<file>.txt` for one row per `Result` variant and check the real value on each line is the one the id
names:
- export_board: `Exported`, `Outside` (the 363 row: `Outside(start='<sandbox>/repo/home')`), `Escaped` (both rows:
  `root` ends in `/repo/home` and `/repo/away`), plus the five standalone tests;
- close_issue: `Closed`, `Outside`, `Unreasoned`, `Absent`, `Elsewhere`, plus the seven standalone tests;
- list_documents: `Catalogued`, `Outside`, `Escaped`, `Malformed`, plus one id of each standalone or parametrized
  function.
Useful filter:
```bash
grep -o "Outside([^)]*)" /tmp/flip-test_{export_board,close_issue,list_documents}.txt | sort | uniq -c
```
Expected: `/tmp/flip-test_export_board.txt` shows only `Outside(start='<sandbox>/repo/home')`; the other two show only
`Outside(start='/elsewhere')`.

A row whose real value is not the variant its id names does not reach its path: fix its given (not its `then`) and
repeat. If several rows need new givens, stop and report the split instead of dropping cases.

- [ ] **Step 7: Fakes still have users (recipe step 7), then the gates**

Run:
```bash
for fake in FakeCardRepo FakeIssueRepo FakeRefRepo FakeDocumentRepo FakeCommentRepo FakeTagRepo FakeDocumentBackups FakeSourceFiles FakeCurrentProject; do
  echo "$fake: $(grep -rlw $fake tests | grep -v '^tests/fakes/' | tr '\n' ' ')"; done
grep -rl "application.helpers" tests | head -3
```
Expected: each fake line names `tests/modules/board/application/helpers.py` (and
`tests/architecture/test_fakes_are_edges.py`); the second command lists board files still on `helpers.py` (for
example `test_add_comment.py`). Nothing is deleted; `LEGACY_BOARD` stays.

Then:
```bash
timeout 600 uv run pytest -q 2>&1 | tail -1
uv run ruff check
uv run xarch check --strict 2>&1 | tail -1
uv run xarch where tests/modules/board/application/test_export_board.py | grep -i "kind:"
```
Expected: all pass (about 3.5 min), `All checks passed!`, `xarch` exits 0 with no violation; the kind line reads
`test, integration tier`.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/board/application/test_{export_board,close_issue,list_documents}.py
git commit -F - <<'EOF'
tests(board): export_board, close_issue, list_documents run the real code

The three files drive the real BoardController over wired(...), with
real SQLite and the real backups folder in the sandbox. "current": None
is removed: the real CurrentProject answers Outside for /elsewhere.
Paths outside the root are REPO / "outside.md", and Escaped names the
resolved sandbox root.

The export row "outside every project (brd test_snapshot.py:363)"
keeps its id and its when: HOME is left out of registered, so ROOT is
in no project and the answer is Outside(str(ROOT)).

Fake reads become real reads: backups through the files under
DATA/unlit/docs, documents through App.ports.board.documents, refs
through App.ports.board.refs.outgoing_in over both projects.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the Plan-Hash of the commit that added this plan>
EOF
```
Use the `Plan-Hash` value from the trailer of the `docs: add spec and plan for RC.17a ...` commit
(`git log -1 --format=%B -- docs/superpowers/plans/rc-17a-tests-board-c9d9b82d.md | grep Plan-Hash`).
Replace the `Co-Authored-By:` line with the attribution line your own harness gives for commits (the model that runs
this step), if it gives one. If Step 4 found a dropped id, replace `Dropped: none` with one `<id>: fake-only` or
`<id>: moved to <test id>` line per id. If a test was over 1 s in Step 4, name it in the body.

---

## Self-review against the spec

- §5 common edits (imports from `wired`, `"current": None` removed and a row of only it → `{}`, `/elsewhere` kept,
  `/r/outside.md` → `REPO / "outside.md"`, `Escaped` roots → `HOME_AT`/`AWAY_AT`): Steps 2, 3a-3d; checked by 3e.
- §5.1 export: sandbox `NOTES_PATH`/`FAR_PATH` and records (3a), row 363 with `registered=(AWAY_RECORD,)` and
  `Outside(str(ROOT))` (3b), both escaping rows (3b), the two fake reads (3b), `_backups()` (3a).
- §5.2 close_issue: `HERE = ROOT`, the `current` key gone, `Path` kept (Step 2).
- §5.3 list_documents: `NOTES_PATH`/`BOTH_AT` follow the sandbox `ROOT` (3c import), `Escaped` rows, `ESCAPING`
  sources including "the tags before the sync" and the sync row, the refusal test, the three `in_project` tests,
  `_stored_rows` (3c, 3d).
- §4 / §10: `wired.py` and everything out of scope untouched (File Structure, Global Constraints).
- §6 error paths: a left `current` raises `TypeError` (3e grep, Step 4); refusals per file read in Step 6.
- §7.1: Step 4. §7.2 flips: Step 6, including the `KEPT` flip. §7.3: Step 4 and Review Focus 5. §7.4-7.5: Step 5.
  §8: Steps 1, 4, 7, 8. §9 D1: Steps 2, 3b, 3d; D2: 3b; D3: 3b, 3d; D4: Step 1.
- Verified before writing: these exact edits were applied in this worktree and then reverted: 76 passed in 5.9 s
  (slowest 0.17 s), ids identical to the baseline, ruff and `xarch check --strict` clean,
  `tests/modules/board/application` + `tests/architecture` 1227 passed, the Step 6 flips give 14 failed + 1 passed
  (the multi-line assert, then failed by hand), 24 failed, 37 failed, the 363 row names `Outside(start='<sandbox>/repo/home')`,
  the `KEPT` flip fails showing D1's backup is `b'# New\n'`, every fake still has `helpers.py` as a user.
<!-- task-pipeline: validated -->
