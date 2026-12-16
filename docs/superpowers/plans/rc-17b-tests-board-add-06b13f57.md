# RC.17b tests(board): add_comment, add_document run the real code

Card `06b13f57`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 17. It is cut by files into RC.17a (`test_export_board.py`, `test_close_issue.py`, `test_list_documents.py`,
landed as `13bc8e04`) and RC.17b (this card). "The migration recipe" applies whole. RC.14 wrote the rig
`tests/modules/board/application/wired.py`; RC.15, RC.16a, RC.16b and RC.17a moved earlier files onto it and set the
pattern this card follows.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These two files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds. They run over `wired(...)`, with real SQLite and real disk in the sandbox. Only the edges are fake.

`test_add_comment.py` (168 lines, 33 collected ids) and `test_add_document.py` (181 lines, 44 ids): 349 lines, 77 ids.
All 77 pass on the old rig today.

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
| Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/`. | `uv run xarch where tests/modules/board/application/test_add_document.py` (tier: integration) |
| Where the card, the design or the plan disagree with the code about a name, a signature or a count, the code wins. | card rules |

## 3. What exists now (verified in this checkout)

- `test_add_comment.py` imports `controller` from `helpers.py`, the fake rig, and defines `HERE = Path("/r/home")`.
- `test_add_document.py` imports `controller` and `wired` from `helpers.py`, and `ROOT` from
  `tests.modules.board.builders`, where it is `Path("/r/home")`. It defines `ELSEWHERE = Path("/elsewhere/outside.md")`
  and writes `Path("/r/outside.md")` and `Path("/r/x.md")` as sources. Its `Escaped` rows name the root `"/r/home"`.
- `wired.py` exports `ROOT = REPO / "home"`, `AWAY_ROOT`, `HOME_RECORD`, `AWAY_RECORD`, `Wired(board, app)`, `wired`
  and `controller`. It accepts every keyword these files use (`cards`, `issues`, `others`, `comments`, `documents`,
  `refs`, `sources`, `links`, `backups`, `author`) except `current`. `author` defaults to `"alice"` and passes into
  `Settings(author=...)` (`wired.py:60,75`; `tests/fakes/edges.py:108`), so `author=None` is a real "no author anywhere".
- `wired()` with the `builders` `ROOT` (`/r/home`) tries to create `/r` and fails with `PermissionError`: `ROOT` must
  come from `wired`, not `builders`.
- Rows with `"current": None` (three): add_comment "outside every project"; add_document "outside every project", "the
  current project before the tags". Each has `cwd` `/elsewhere`, which is outside both sandbox roots.
- `Escaped` names the resolved project root (`document_service.py` `_root` is `sources.real(root)`), as RC.17a's
  `HOME_AT = str(ROOT.resolve())` shows. The escaping path is named as typed.
- Fake reads in `test_add_document.py` (`helpers.Wired` exposes `backups`, `documents`, `tags`, `refs`; `wired.Wired`
  has only `board` and `app`):
  - `wiring.backups.stored`: `test_an_added_document_is_backed_up_and_listed`,
    `test_a_refused_add_stores_no_document_and_no_backup`.
  - `wiring.documents.in_project(HOME.id)`: `test_a_refused_add_stores_no_document_and_no_backup`.
  - `wiring.tags.stored` (a set of `(entity_id, tag)`): `test_a_refused_add_stores_no_document_and_no_backup`,
    `test_an_added_documents_tags_are_stored_for_it`.
  - `wiring.refs.stored` (a set of `(src, dst, origin)`):
    `test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem`.
- `test_add_comment.py` has no fake read: every assertion goes through the board controller (`add_comment`,
  `list_comments`, `show`, `list_issues`, `list_cards`, `next_cards`, `update`, `update_issue`, `close_issue`,
  `block`, `unblock`).
- Read precedents (private helpers, one copy per file): `_backups()` and `_stored_rows(wiring)` in
  `test_list_documents.py`; `_stored_tags(wiring)` in `test_add_tags.py:19-21`.
- No row of `docs/project/engine-test-map/` names either file.
- `helpers.py` and all eleven board fakes keep users after this card (`test_update_document.py`, `test_update_card.py`,
  `test_delete_card.py`, `test_show_card.py`, `test_import_board.py`).

## 4. Behavior: `wired.py`

Unchanged. No keyword is added.

## 5. Behavior: the two files

Common to both:

- Import `controller`, `wired` (where used), `Wired` (where a helper is typed with it) and `ROOT` from
  `tests.modules.board.application.wired`, in place of `helpers`. `ROOT` is no longer imported from `builders`; every
  other name still comes from `builders`, which does not change. `test_add_document.py` also imports `REPO` and `DATA`
  from `tests.fakes.edges` (for `ELSEWHERE`, the dot-dot sources and `_backups()`).
- Every `"current": None` key is removed. A row that held only it becomes `{}`. The row keeps `cwd`
  `Path("/elsewhere")` and its `then` `Outside("/elsewhere")`: the real registry finds no project there.
- Every other parametrized row keeps its `given`, its `when` and its `then`, except as listed below.

### 5.1 `test_add_comment.py` (33 ids)

- `HERE = Path("/r/home")` becomes `HERE = ROOT`. `Path` stays imported for `/elsewhere`.
- Row "outside every project": `{**MINE, "current": None}` becomes `MINE`.
- Nothing else changes. The rows that must reach the real path: "no author anywhere" and "no author wins over an
  unknown id" (`Anonymous` from `Settings(author=None)`); "an own document" (`Mute("document")` for a document written
  through `others`); "another project's document" (`Alien(DA_ID, "document", AWAY)`); "a comment id is no entity"
  (`Nowhere(M1_ID)` with a real comment on `C1_ID`).

### 5.2 `test_add_document.py` (44 ids)

- `ELSEWHERE = Path("/elsewhere/outside.md")` becomes `ELSEWHERE = REPO / "outside.md"` (from `tests.fakes.edges`):
  a real file in the sandbox, outside `ROOT`. `HOME_AT = str(ROOT.resolve())` is a new module constant.
- Row "outside the root": `then` becomes `Escaped(str(ELSEWHERE), HOME_AT)` (the typed absolute path, computed from
  the constant, not a literal).
- Row "dot-dot out of the root, named as typed": `sources` `{REPO / "outside.md": NOTES}` (the file
  `ROOT / "docs/../../outside.md"` names), `then` `Escaped("docs/../../outside.md", HOME_AT)`.
- Row "dot-dot out from a subdirectory": `sources` `{REPO / "x.md": NOTES}` (the file `ROOT / "src" / "../../x.md"`
  names), `then` `Escaped("../../x.md", HOME_AT)`. `ROOT / "src"` need not exist.
- Row "a symlink inside to a file outside": `sources` `{ELSEWHERE: NOTES}`, `links` `{ROOT / "docs" / "link.md":
  ELSEWHERE}`, `then` `Escaped("docs/link.md", HOME_AT)`.
- Rows "outside every project", "the current project before the tags": `given` `{}`.
- `test_an_added_document_is_backed_up_and_listed`: `wiring.backups.stored` becomes `_backups()`; the expected
  `{NEW: NOTES}` stays.
- `test_a_refused_add_stores_no_document_and_no_backup`: the assertion becomes
  `(wiring.app.ports.board.documents.in_project(HOME.id), _backups(), _stored_tags(wiring)) == (kept, {}, set())`.
  Rows "same path" and "same stem" write `D1` through `documents.add` only (`wired.py:84-85`; a backup is written only
  by the `backups` keyword), so `_backups()` is `{}` for every row. Its "outside the root" row uses the sandbox
  `ELSEWHERE`.
- `test_an_added_documents_tags_are_stored_for_it`: `wiring.tags.stored` becomes `_stored_tags(wiring)`; the expected
  `{(NEW, "design"), (NEW, "wip")}` stays.
- `test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem`: `wiring.refs.stored` becomes
  `_stored_rows(wiring)`. The expected sets do not change. The row "a document whose backup names the stem is
  rescanned" writes its `backups` given through the real backups; the row "a text not naming the stem is not
  rescanned, its stale row kept" writes a link to `GHOST`, which the real `refs` table accepts (no foreign key on
  `dst_id`, as RC.17a found).
- Private helpers of this file, copied from the precedents and not moved into `wired.py`:
  - `_backups() -> dict[str, bytes]`: each file under `DATA / "unlit" / "docs"`, keyed by its stem; `{}` when the folder
    does not exist.
  - `_stored_tags(wiring: Wired) -> set[tuple[str, str]]`: `{(row.entity_id, row.tag)}` over
    `wiring.app.ports.board.tags.in_project(HOME.id)` and `(AWAY.id)`.
  - `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]`: `{(src, ref.id, ref.origin)}` over
    `wiring.app.ports.board.refs.outgoing_in(HOME.id)` and `.outgoing_in(AWAY.id)`.

## 6. Error paths

- A given the real stores refuse fails inside `wired(...)` with the store's error; it is not skipped. None is expected.
- An unknown keyword (a `current` left behind) raises `TypeError` from `wired`, so a missed key shows at once.
- A `sources` or `links` path outside the sandbox (a leftover `/r/...` or `/elsewhere/...`) fails with
  `PermissionError` or writes outside the sandbox; section 5 removes every such path. A `sources` path that already
  exists raises `FileExistsError`; the sandbox is empty before every test, so none is expected.
- Refusals each file covers over the real service:
  - add_comment: `Outside` (before everything), `Anonymous` (before an unknown id), `Nowhere` (unknown id, prefix, empty
    id, a comment id), `Alien` (another project's card, issue, document; owner before body and capability), `Mute`
    (an own document; capability before body), `Blank` (spaces, empty, newline, tab).
  - add_document: `Outside` (before tags), `Escaped` (absolute path, dot-dot, dot-dot from a subdirectory, symlink to
    outside), `Plain` (before uniqueness and tags), `Sourceless` (before uniqueness), `Taken` (path before stem, before
    tags), `Ambiguous` (same stem in another ascii case), `Malformed` (the raw first invalid tag).
  - Each refused-write test reads the real store, the real tags and the real backups folder after the refusal.

## 7. Tests that prove it

Every test is an integration test of `tests/modules/board/application/` (tier: integration: it drives the real
`BoardController` from `bootstrap/` over real SQLite and real disk in the sandbox, per design 5 and `AGENTS.md`). No
unit test and no new test function is added; the proof is the existing 77 ids passing over real code, each file seen
failing first.

1. The 77 ids pass over real code: `uv run pytest -q --durations=10
   tests/modules/board/application/test_add_comment.py tests/modules/board/application/test_add_document.py`.
2. Recipe step 4, by hand and not committed: flip one row per `Result` variant and read the failure, which must show
   the real outcome the id names; then restore it. Variants:
   - add_comment: `Commented`, `Outside`, `Anonymous`, `Nowhere`, `Alien`, `Mute`, `Blank`, plus one id of each
     standalone or parametrized test (`test_an_added_comment_is_listed_and_shown_and_the_card_is_unchanged`,
     `test_a_refused_comment_stores_nothing`, `test_every_detail_of_an_issue_carries_its_comment`,
     `test_every_detail_of_a_card_carries_its_comment`, `test_a_comments_links_become_its_entitys_references`);
   - add_document: `Tracked`, `Outside`, `Escaped` (each of its four rows, since each reaches a different escape
     path), `Plain`, `Sourceless`, `Taken`, `Ambiguous`, `Malformed`, plus one id of each other test (for the
     backups, tags and refs reads, flip the expected bytes, tag or row).
   A row that still passes flipped does not reach its path; its `given` is fixed (Review Focus 2).
3. `uv run pytest -q tests/modules/board/application`: the files still on `helpers.py` and those already moved pass.
4. `uv run pytest -q tests/architecture`: the fakes guard and the map rows.

## 8. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the two files> > /tmp/before.txt`; after, the same into `/tmp/after.txt`,
  then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for `FakeCardRepo`, `FakeIssueRepo`, `FakeRefRepo`, `FakeDocumentRepo`,
  `FakeCommentRepo`, `FakeTagRepo`, `FakeDocumentBackups`, `FakeSourceFiles`, `FakeCurrentProject`, and
  `grep -rl "application.helpers" tests`: each still has users; nothing is deleted and `LEGACY_BOARD` stays.
- `--durations=10`: no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): add_comment, add_document run the real code`, body naming the removed
  `current` keys and the sandbox paths, `Dropped: none` (or the dropped ids), and the `Plan-Hash` trailer.

## 9. Decisions

- **D1.** `"current": None` is removed rather than reproduced: the real `CurrentProject` answers by `cwd`, and
  `/elsewhere` is outside every sandbox root, as in RC.15 to RC.17a.
- **D2.** Paths outside the root become sandbox paths under `REPO` but outside `ROOT`, chosen so the escaping path of
  each row names the same real file it did on the fake (`REPO / "outside.md"` is `ROOT / "docs/../../outside.md"`;
  `REPO / "x.md"` is `ROOT / "src/../../x.md"`).
- **D3.** Fake reads become real reads: backups through the backups folder on disk, documents through
  `app.ports.board.documents`, tags through `app.ports.board.tags.in_project`, refs through
  `app.ports.board.refs.outgoing_in`, each over both projects where a project is not fixed.
- **D4.** The read helpers stay private to the file, as in RC.17a; `wired.py` is not changed.
- **D5.** If `--collect-only` disagrees with the counts in section 1, the collected ids win.

## 10. Out of scope

- RC.17a's files (landed) and the board files of Tasks 18-19 (`test_update_document.py`, `test_update_card.py`,
  `test_delete_card.py`, `test_show_card.py`, `test_import_board.py`); `helpers.py`, the eleven board fakes, their port
  tests and `LEGACY_BOARD` (all still have users).
- `wired.py` (no keyword needed), `tests/modules/board/builders.py`, `tests/fakes/edges.py`,
  `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`.
- Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.
- Any change in `unlit/`, unless a real-code test finds a bug (then fixed with a test and, if it deviates from `am`,
  written up in `docs/project/engine-deviations.md`). None is expected.

---

# RC.17b tests(board): add_comment, add_document run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_add_comment.py` and `test_add_document.py` drive the real `BoardController` over `wired(...)`, with real SQLite and real disk in the sandbox, every one of their 77 ids kept.

**Architecture:** No rig change: `tests/modules/board/application/wired.py` already accepts every keyword these files use except `current`, which goes. Each file swaps its `helpers` import (and `test_add_document.py` its `builders` `ROOT`) for `wired`, moves every path into the sandbox, and names `Escaped` roots by the resolved sandbox root. Reads of fakes (`wiring.backups.stored`, `wiring.documents`, `wiring.tags.stored`, `wiring.refs.stored`) become real reads: the backups folder on disk, `wiring.app.ports.board.documents`, `wiring.app.ports.board.tags.in_project` and `wiring.app.ports.board.refs.outgoing_in`.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-17b-tests-board-add-06b13f57.md` (prepended above).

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

1. **An escaping path refused by the real `inside_root`** (four `Escaped` rows): the root is named resolved (`HOME_AT`), the typed path is named as typed, and the source each escape names is a real file inside the sandbox but outside `ROOT` (`REPO / "outside.md"`, `REPO / "x.md"`). A source left at `/r/...` fails with `PermissionError` inside `wired`. Pinned by Step 4 (the four rows pass) and Step 6 (each flipped row shows `Escaped(path=..., root='<sandbox>/repo/home')`, with the absolute row's path `<sandbox>/repo/outside.md`).
2. **"No author anywhere" with the real settings**: `author=None` must reach `Settings(author=None)`, so the real service answers `Anonymous()` and, for an unknown id, `Anonymous()` before `Nowhere`. Pinned by the two `Anonymous` rows of `test_add_comment` passing in Step 4 and showing `Anonymous()` when flipped in Step 6, and by `test_a_refused_comment_stores_nothing[no author]`.
3. **A refused add leaves no trace on disk or in SQLite**: a refusal after the source file was read (`Taken`, `Ambiguous`, `Malformed`) must write no document row, no tag and no backup file. Pinned by `test_a_refused_add_stores_no_document_and_no_backup` reading `documents.in_project`, the real backups folder (`_backups()`) and the real tags of both projects (`_stored_tags`).
4. **A row that passes over real code without reaching its path**: pinned by Step 6, every id of both files failing with its `==` flipped. The sed flip misses the two-line assertion of `test_every_detail_of_a_card_carries_its_comment`, so that one is flipped by hand.
5. **A given the real store refuses** (a stale `link` ref to `GHOST`, a backup for `D1_ID`, a comment on `C1_ID`, an own document written through `others`): the fake took them; the real store must too, or the row fails inside `wired`. Pinned by `test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem` (rows "a text not naming the stem…", "a document whose backup names the stem…", "an issue body and a comment…") and `test_add_comment` rows "a comment id is no entity", "an own document" passing in Step 4.

## File Structure

- Modify: `tests/modules/board/application/test_add_comment.py` — import swap, `HERE = ROOT`, one `"current": None` removed.
- Modify: `tests/modules/board/application/test_add_document.py` — import swap (`ROOT` from `wired`, `DATA`/`REPO` from `edges`), sandbox `ELSEWHERE`, `HOME_AT`, `_backups()`, `_stored_tags()`, `_stored_rows()`, two `"current": None` removed, four `Escaped` rows, four fake-read assertions become real.
- Unchanged: `wired.py`, `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: Two board files on `wired.py`

One task: the two files are one mechanical migration and are committed once, with the message the spec gives (section 8). The "failing test" of this task is the flip of Step 6 (recipe step 4): the tests exist and pass on the fake rig; RED is seeing each id fail over real code with its expectation flipped.

**Files:**
- Modify: `tests/modules/board/application/test_add_comment.py:6,53,82`
- Modify: `tests/modules/board/application/test_add_document.py:7,21,45,53,82,84-91,118,128,146,152,181`

**Interfaces:**
- Consumes (unchanged, from `tests/modules/board/application/wired.py`): `ROOT: Path` (`REPO / "home"`),
  `Wired(board: BoardController, app: App)`, `wired(**given) -> Wired`, `controller(**given) -> BoardController`.
  Keywords used: `cards`, `issues`, `others`, `comments`, `documents`, `refs`, `sources`, `links`, `backups`, `author`
  (default `"alice"`; `None` means no author anywhere).
- Consumes (unchanged, from `tests/fakes/edges.py`): `DATA: Path` (`SANDBOX / "data"`; backups are files
  `DATA / "unlit" / "docs" / <id>.*`), `REPO: Path` (`SANDBOX / "repo"`).
- Consumes (real, unchanged): `wiring.app.ports.board.documents.in_project(project_id: str) -> tuple[Document, ...]`,
  `wiring.app.ports.board.tags.in_project(project_id: str)` (rows with `.entity_id`, `.tag`),
  `wiring.app.ports.board.refs.outgoing_in(project_id: str) -> Mapping[str, tuple[Reference, ...]]`
  (`Reference.id`, `Reference.origin`).
- Produces: private helpers in `test_add_document.py` only: `_backups() -> dict[str, bytes]`,
  `_stored_tags(wiring: Wired) -> set[tuple[str, str]]`, `_stored_rows(wiring: Wired) -> set[tuple[str, str, str]]`.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_add_{comment,document}.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `77 tests collected in ...`. If the count differs, the collected ids win (spec D5).

- [ ] **Step 2: Migrate `test_add_comment.py`**

In `tests/modules/board/application/test_add_comment.py`, replace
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
    pytest.param({**MINE, "current": None}, AddComment(Path("/elsewhere"), C1_ID, "x", "bob"), Outside("/elsewhere"),
```
with
```python
    pytest.param(MINE, AddComment(Path("/elsewhere"), C1_ID, "x", "bob"), Outside("/elsewhere"),
```
`Path` stays imported (it is still used for `/elsewhere`). Nothing else in this file changes.

- [ ] **Step 3a: Migrate `test_add_document.py` — imports, constants, helpers**

Replace
```python
from tests.modules.board.application.helpers import controller, wired
```
with
```python
from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
```
In the `from tests.modules.board.builders import (...)` block, delete the line
```python
    ROOT,
```
(it sits between `    NOW,` and `    a_card,`). Every other `builders` name stays.

Replace
```python
ELSEWHERE = Path("/elsewhere/outside.md")
```
with
```python
ELSEWHERE = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
```
Directly above `def _new(source_path: str, ...`, insert:
```python
def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _stored_tags(wiring: Wired) -> set[tuple[str, str]]:
    tags = wiring.app.ports.board.tags
    return {(row.entity_id, row.tag) for project in (HOME.id, AWAY.id) for row in tags.in_project(project)}


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


```
(two blank lines between each top-level definition, as ruff wants).

- [ ] **Step 3b: Migrate `test_add_document.py` — the rows of `test_add_document`**

Replace
```python
    pytest.param({"current": None}, AddDocument(Path("/elsewhere"), Path("a.md"), None), Outside("/elsewhere"),
```
with
```python
    pytest.param({}, AddDocument(Path("/elsewhere"), Path("a.md"), None), Outside("/elsewhere"),
```
Replace
```python
    pytest.param({"sources": {ELSEWHERE: NOTES}}, AddDocument(ROOT, ELSEWHERE, None), Escaped("/elsewhere/outside.md", "/r/home"),
```
with
```python
    pytest.param({"sources": {ELSEWHERE: NOTES}}, AddDocument(ROOT, ELSEWHERE, None), Escaped(str(ELSEWHERE), HOME_AT),
```
Replace
```python
    pytest.param({"sources": {Path("/r/outside.md"): NOTES}}, AddDocument(ROOT, Path("docs/../../outside.md"), None),
                 Escaped("docs/../../outside.md", "/r/home"), id="dot-dot out of the root, named as typed"),
    pytest.param({"sources": {Path("/r/x.md"): NOTES}}, AddDocument(ROOT / "src", Path("../../x.md"), None),
                 Escaped("../../x.md", "/r/home"), id="dot-dot out from a subdirectory"),
```
with
```python
    pytest.param({"sources": {REPO / "outside.md": NOTES}}, AddDocument(ROOT, Path("docs/../../outside.md"), None),
                 Escaped("docs/../../outside.md", HOME_AT), id="dot-dot out of the root, named as typed"),
    pytest.param({"sources": {REPO / "x.md": NOTES}}, AddDocument(ROOT / "src", Path("../../x.md"), None),
                 Escaped("../../x.md", HOME_AT), id="dot-dot out from a subdirectory"),
```
Replace
```python
                 AddDocument(ROOT, Path("docs/link.md"), None), Escaped("docs/link.md", "/r/home"),
```
with
```python
                 AddDocument(ROOT, Path("docs/link.md"), None), Escaped("docs/link.md", HOME_AT),
```
Replace
```python
    pytest.param({"current": None}, AddDocument(Path("/elsewhere"), Path("a.md"), None, ("bad tag",)), Outside("/elsewhere"),
```
with
```python
    pytest.param({}, AddDocument(Path("/elsewhere"), Path("a.md"), None, ("bad tag",)), Outside("/elsewhere"),
```
The symlink row's `given` (`{"sources": {ELSEWHERE: NOTES}, "links": {ROOT / "docs" / "link.md": ELSEWHERE}}`) is
unchanged text: it follows the new `ELSEWHERE`.

- [ ] **Step 3c: Migrate `test_add_document.py` — the four fake reads**

Replace
```python
    assert (wiring.backups.stored, wiring.board.list_documents(ListDocuments(ROOT, False))) == (
```
with
```python
    assert (_backups(), wiring.board.list_documents(ListDocuments(ROOT, False))) == (
```
Replace
```python
    assert (wiring.documents.in_project(HOME.id), wiring.backups.stored, wiring.tags.stored) == (kept, {}, set())
```
with
```python
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups(), _stored_tags(wiring)) == (kept, {}, set())
```
Replace
```python
    assert wiring.tags.stored == {(NEW, "design"), (NEW, "wip")}
```
with
```python
    assert _stored_tags(wiring) == {(NEW, "design"), (NEW, "wip")}
```
Replace
```python
    assert wiring.refs.stored == rows
```
with
```python
    assert _stored_rows(wiring) == rows
```

- [ ] **Step 3d: Nothing of the fake rig is left**

Run:
```bash
grep -nE '"current"|/r/|helpers|wiring\.(backups|documents|tags|refs)\b' tests/modules/board/application/test_add_{comment,document}.py
```
Expected: no output.

- [ ] **Step 4: Run both files over real code and compare the ids**

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_add_{comment,document}.py 2>&1 | tail -13
uv run pytest --collect-only -q tests/modules/board/application/test_add_{comment,document}.py > /tmp/after.txt
diff <(grep -v "collected in" /tmp/before.txt) <(grep -v "collected in" /tmp/after.txt)
```
Expected: `77 passed` (about 5 s; the slowest about 0.1 s, none over 1 s); the `diff` prints nothing.
A failure inside `wired(...)` (`PermissionError`: a path left outside the sandbox; `TypeError`: a `current` left;
a store error: a given the real store refuses) is fixed in the given, not by dropping the row.

- [ ] **Step 5: Lint and architecture**

Run:
```bash
uv run ruff check
uv run xarch check --strict > /dev/null 2>&1; echo "xarch exit $?"
timeout 400 uv run pytest -q tests/modules/board/application tests/architecture 2>&1 | tail -1
```
Expected: `All checks passed!`; `xarch exit 0`; `1227 passed` (the count of those two folders in this checkout).

- [ ] **Step 6: See every id fail with its expectation flipped (recipe step 4), then restore**

Stage the work so the flip can be undone from the index:
```bash
git add tests/modules/board/application/test_add_{comment,document}.py
```
Flip every top-level assertion of one file at a time (the last ` == ` of each one-line `    assert` becomes ` != `),
run it, read the failures, and restore it from the index:
```bash
cd tests/modules/board/application
for f in test_add_comment test_add_document; do
  sed -i 's/^\(    assert .*\) == /\1 != /' $f.py
  timeout 120 uv run pytest -q --tb=line $f.py > /tmp/flip-$f.txt 2>&1; echo "$f: $(tail -1 /tmp/flip-$f.txt)"
  git checkout -- $f.py
done
cd -
```
Expected: `test_add_comment: 32 failed, 1 passed`, `test_add_document: 44 failed`. The one comment pass is
`test_every_detail_of_a_card_carries_its_comment`, whose `==` sits on the assertion's second line; flip it by hand:
```bash
f=tests/modules/board/application/test_add_comment.py
sed -i 's/unblocked\.detail\.comments) == (/unblocked.detail.comments) != (/' $f
timeout 120 uv run pytest -q --tb=line $f -k a_card_carries_its_comment 2>&1 | tail -1
git checkout -- $f
git status --short tests
```
Expected: `1 failed, 32 deselected`; `git status` shows the two files staged (`M `) and no unstaged change.

Read `/tmp/flip-test_add_comment.txt` and `/tmp/flip-test_add_document.txt` for one row per `Result` variant and check
the real value on each line is the one the id names:
- add_comment: `Commented`, `Outside`, `Anonymous` (both rows), `Nowhere` (unknown id, prefix, empty id, the comment id
  `M1_ID`), `Alien` (card, issue, issue with empty body, document), `Mute` (both rows), `Blank` (four rows), plus one
  id of each of `test_an_added_comment_is_listed_and_shown_and_the_card_is_unchanged`,
  `test_a_refused_comment_stores_nothing`, `test_every_detail_of_an_issue_carries_its_comment`,
  `test_every_detail_of_a_card_carries_its_comment` (the hand flip), `test_a_comments_links_become_its_entitys_references`;
- add_document: `Tracked`, `Outside` (both rows), `Escaped` (each of the four rows), `Plain`, `Sourceless`, `Taken`,
  `Ambiguous`, `Malformed`, plus one id of each other test (the backups, tags and refs reads show the real dict/set).
Useful filter:
```bash
grep -ho "Escaped([^)]*)\|Outside([^)]*)\|Anonymous()\|Mute([^)]*)" /tmp/flip-test_add_{comment,document}.txt | sort | uniq -c
```
Expected: only `Outside(start='/elsewhere')`; four distinct `Escaped` lines, each with `root='<sandbox>/now/repo/home'`
and paths `'<sandbox>/now/repo/outside.md'`, `'docs/../../outside.md'`, `'../../x.md'`, `'docs/link.md'`;
`Anonymous()`; `Mute(kind='document')`.

A row whose real value is not the variant its id names does not reach its path: fix its given (not its `then`) and
repeat. If several rows need new givens, stop and report the split instead of dropping cases.

- [ ] **Step 7: Fakes still have users (recipe step 7), then the gates**

Run:
```bash
for fake in FakeCardRepo FakeIssueRepo FakeRefRepo FakeDocumentRepo FakeCommentRepo FakeTagRepo FakeDocumentBackups FakeSourceFiles FakeCurrentProject; do
  echo "$fake: $(grep -rlw $fake tests | grep -v '^tests/fakes/' | tr '\n' ' ')"; done
grep -rl "board.application.helpers" tests
```
Expected: each fake line names `tests/modules/board/application/helpers.py` (and
`tests/architecture/test_fakes_are_edges.py`); the second command lists `test_delete_card.py`, `test_import_board.py`,
`test_show_card.py`, `test_update_document.py`, `test_update_card.py`. Nothing is deleted; `LEGACY_BOARD` stays.

Then:
```bash
timeout 600 uv run pytest -q 2>&1 | tail -1
uv run ruff check
uv run xarch check --strict > /dev/null 2>&1; echo "xarch exit $?"
```
Expected: all pass, `All checks passed!`, `xarch exit 0`.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/board/application/test_add_{comment,document}.py
git commit -F - <<'EOF'
tests(board): add_comment, add_document run the real code

The two files drive the real BoardController over wired(...), with
real SQLite and real disk in the sandbox. HERE is the sandbox root
ROOT, and "current": None is removed (one add_comment row, two
add_document rows): the real CurrentProject answers Outside for
/elsewhere.

Paths outside the root are sandbox files under REPO: ELSEWHERE is
REPO / "outside.md", the dot-dot sources are REPO / "outside.md" and
REPO / "x.md", and Escaped names the resolved sandbox root.

Fake reads become real reads: backups through the files under
DATA/unlit/docs, documents through App.ports.board.documents, tags
through App.ports.board.tags.in_project and refs through
App.ports.board.refs.outgoing_in over both projects.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the Plan-Hash of the commit that added this plan>
EOF
```
Use the `Plan-Hash` value from the trailer of the `docs: add spec and plan for RC.17b ...` commit
(`git log -1 --format=%B -- docs/superpowers/plans/rc-17b-tests-board-add-06b13f57.md | grep Plan-Hash`).
Replace the `Co-Authored-By:` line with the attribution line your own harness gives for commits (the model that runs
this step), if it gives one. If Step 4 found a dropped id, replace `Dropped: none` with one `<id>: fake-only` or
`<id>: moved to <test id>` line per id. If a test was over 1 s in Step 4, name it in the body.

---

## Self-review against the spec

- §5 common edits (imports from `wired`, `ROOT` no longer from `builders`, `DATA`/`REPO` from `edges`, every
  `"current": None` removed, a row of only it → `{}`, `/elsewhere` cwd kept): Steps 2, 3a, 3b; checked by 3d.
- §5.1 add_comment: `HERE = ROOT`, the `current` key gone, `Path` kept (Step 2).
- §5.2 add_document: `ELSEWHERE`/`HOME_AT` (3a), the four `Escaped` rows with their sandbox sources (3b), the two
  `{}` rows (3b), the four fake reads (3c), the three private helpers (3a).
- §4 / §10: `wired.py` and everything out of scope untouched (File Structure, Global Constraints).
- §6 error paths: a left `current` raises `TypeError`, a left `/r/` path `PermissionError` (3d grep, Step 4); refusals
  per file read in Step 6.
- §7.1: Step 4. §7.2 flips: Step 6. §7.3-7.4: Step 5. §8: Steps 1, 4, 7, 8. §9 D1: Steps 2, 3b; D2: 3b; D3: 3a, 3c;
  D4: 3a (helpers private to the file); D5: Step 1.
- Verified before writing: these exact edits were applied in this worktree and then reverted: 77 passed in 5.4 s
  (slowest 0.10 s), ids identical to the baseline, ruff clean and `xarch check --strict` exit 0,
  `tests/modules/board/application` + `tests/architecture` 1227 passed, the Step 6 flips give 32 failed + 1 passed
  (the two-line assert, then failed by hand) and 44 failed, every `Outside` is `Outside(start='/elsewhere')`, the four
  `Escaped` rows name `<sandbox>/now/repo/home` as root, every fake still has `helpers.py` as a user.
<!-- task-pipeline: validated -->
