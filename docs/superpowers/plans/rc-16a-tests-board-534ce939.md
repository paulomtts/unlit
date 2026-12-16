# RC.16a tests(board): update_issue, delete_comment, restore_document, next_cards, list_cards run the real code

Card `534ce939`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 16, cut by files into RC.16a (this card) and RC.16b (`test_block_card.py`, `test_add_card.py`,
`test_open_issue.py`), with "The migration recipe" applied whole. RC.14 (`277430a2`) wrote the rig
`tests/modules/board/application/wired.py`; RC.15 (`8e2584e8`) added `issues`, `comments`, `edges`, `refs`, the
`"issue"` kind of `others` and parents-first card writing, and moved nine files onto it.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These five files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds, over `wired(...)`, with real SQLite and real disk in the sandbox and only the edges fake:

`test_update_issue.py` (17 ids), `test_delete_comment.py` (11), `test_restore_document.py` (29),
`test_next_cards.py` (24), `test_list_cards.py` (20): 489 lines, 101 collected ids today.

Every test keeps its path, its function name and its ids. No id is expected to go. `wired.py` gains the four keywords
`test_restore_document.py` needs (`documents`, `sources`, `links`, `backups`) and nothing else.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `wired(**given)` / `controller(**given)` keep the table keyword names where the state means the same thing, and write the state through the real controllers and `App.ports`; `sources`, `links`, `folders`, `backups` and `files` are written to disk under `SANDBOX`. A keyword a file needs is added to `wired.py` in the task that needs it. | design 5.3; plan Story C "Interfaces"; plan recipe step 3 |
| Every root and every path of a row is under `SANDBOX`. | plan Story C "Interfaces" |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`. | design 7; plan recipe step 6 |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (the board controller, a port of `App.ports`, a file's bytes). | design 7; plan recipe step 5 |
| Each file is seen failing with its expected outcome flipped, one row per `Result` variant (one assertion per standalone test). | plan recipe step 4; plan Review Focus 2 |
| A fake with no user left is deleted with its port test and its `LEGACY_BOARD` entry. | plan recipe step 7 |
| Disk and SQLite are real in the sandbox. No fake is added for `unlit`'s own code, disk or SQLite. | design 4.2-4.4 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8; plan recipe step 8 |
| `wired.py` may not import `unlit.modules.projects`; projects are registered through `app.ports.projects.repo`. | RC.14 spec, D1 |
| Test code imports only from `tests/modules/board/` and `tests/fakes/`; `bootstrap/` may be imported. | `uv run xarch where tests/modules/board/application/wired.py` |

## 3. What exists now (verified in this checkout)

- `wired.py` takes `registered`, `cards`, `others` (`"document"`, `"issue"`), `issues`, `comments`, `edges`, `tags`,
  `refs`, `now`, `ids`, `author`. It exports `ROOT = REPO / "home"`, `AWAY_ROOT = REPO / "away"`, `HOME_RECORD`,
  `AWAY_RECORD`, `Wired(board, app)`, `wired`, `controller`. `conftest.py` empties the sandbox before every test.
- The five files import `controller` (and `test_restore_document.py` also `wired`) from `helpers.py`. Four define
  `HERE = Path("/r/home")`; `test_restore_document.py` imports `ROOT` and `AWAY_ROOT` (`/r/home`, `/r/away`) from
  `builders` and uses `OUT = Path("/r/outside.md")`. None of these paths is under `SANDBOX`.
- Rows with `"current": None` (all with `cwd = Path("/elsewhere")`): `test_update_issue.py` "outside every project",
  `test_delete_comment.py` its "outside" row, `test_next_cards.py` its "outside" row, `test_list_cards.py`
  "outside every project (brd test_cli.py:395)", `test_restore_document.py` "outside every project" (given
  `{"current": None}`).
- Real wiring (`unlit/bootstrap/app.py`, `_board`): `sources = LocalSourceFiles(files)`;
  `backups = LocalDocumentBackups(files, settings.data_dir / "docs")`, one file `<document id>.md` per backup;
  `wired_app` sets `data_dir = DATA / "unlit"`, so backups live in `DATA / "unlit" / "docs"`.
  `app.ports.board.documents.add(project_id, document)` stores a document; `.in_project(project_id)` reads them back.
- `DocumentService.restore` (`unlit/modules/board/application/services/document_service.py:96-108`): project, then
  the document, then the backup (`ContentLost` before any containment check), then `require_inside` on the resolved
  source against the resolved root (`_root` = `real_path(root)` = `Path.resolve()`), then compare the source's hash and
  write the backup with `write_bytes` (parents created, a symlink followed). The `Escaped` result carries the resolved
  root as a string.
- Foreign keys: `refs.dst_id` and `blocked_by.blocks_on_id` have none, so refs and edges to `GHOST` are storable.
- No row of `docs/project/engine-test-map/` names any of the five files.
- `helpers.py` still serves RC.16b's three files and Tasks 17-19; every board fake keeps a user after this card.

## 4. Behavior: `wired.py` after the card

### 4.1 New keywords

| Keyword | Shape | Written with |
|---|---|---|
| `documents` | `Iterable[tuple[str, Document]]` (project id, document) | `app.ports.board.documents.add(project_id, document)` |
| `sources` | `Mapping[Path, bytes]` | each path's missing parent folders made, then the bytes written to the path |
| `links` | `Mapping[Path, Path]` (link, target) | each link's missing parent folders made, then a symlink at the link pointing to the target; the target need not exist |
| `backups` | `Mapping[str, bytes]` (document id, bytes) | `app.ports.board.backups.write(document_id, data)` |

Defaults are empty (`()` for `documents`, an empty mapping for the three others; no mutable default object).

### 4.2 Write order

projects, cards (parents first), others, issues, documents, comments, edges, tags, refs, then sources, then links,
then backups. Every entity row is stored before anything that references it (a tag or ref on a document); a source is
written before a link that may point at it.

### 4.3 Unchanged

`now`, `ids`, `author`, `registered`, the existing keywords, the exported names and `controller`. Keywords not listed
here (`owners`, `current`, `roots`, `files`, `refusal`, `folders`) are still not accepted. The docstring of `wired`
names the new keywords and where each is written.

## 5. Behavior: the five files

Common to all five:

- Import `controller` (and `wired` where used) and `ROOT` (and `AWAY_ROOT` where needed) from
  `tests.modules.board.application.wired`. `HERE = Path("/r/home")` becomes `HERE = ROOT`; in
  `test_restore_document.py` the `ROOT` and `AWAY_ROOT` imports move off `builders`. Every other name still comes
  from `builders`, which does not change.
- Every `"current": None` key is removed; the row keeps its `Path("/elsewhere")` `cwd`, which is outside every sandbox
  root, so the real registry answers `Outside("/elsewhere")`. In `test_restore_document.py` the given
  `{"current": None}` becomes `{}`.
- The `then` of every parametrized row stays as it is, except the `Escaped` root string (section 5.1).

Per file:

| File | Ids | Keywords used | Changes beyond the common ones |
|---|---|---|---|
| `test_update_issue.py` | 17 | issues, cards, refs (explicit), now | none; `test_a_refused_update_of_another_projects_issue_writes_nothing` and `test_after_a_refused_update_...` already read through `show` |
| `test_delete_comment.py` | 11 | cards, issues, comments, refs (link) | none; the three standalone tests already read through `list_comments` and `show` |
| `test_next_cards.py` | 24 | cards (child after parent via parents first), edges (to `GHOST`), comments, refs (explicit and link, to `GHOST`), others (`I1_OPEN`, issue kind) | none |
| `test_list_cards.py` | 20 | cards, edges, comments, refs (`CROSSED_REFS`: a `link` and an `explicit` row for one pair, one to `GHOST`) | none |
| `test_restore_document.py` | 29 | documents, sources, links, backups, tags | paths and reads of section 5.1 |

### 5.1 `test_restore_document.py`

Paths:

- `OUT = REPO / "outside.md"` (`REPO` from `tests.fakes.edges`): in the sandbox, outside both `ROOT` (`REPO / "home"`)
  and `AWAY_ROOT` (`REPO / "away"`). `"../outside.md"` and `"docs/../../outside.md"` from `ROOT` both resolve to it, as
  `/r/outside.md` did from `/r/home`.
- `A_AT`, `REAL_AT` and the deep path stay defined from `ROOT`, now the sandbox root.
- Every `Escaped(<source_path>, "/r/home")` becomes `Escaped(<source_path>, str(ROOT.resolve()))`, held in one module
  constant (for example `HOME_AT = str(ROOT.resolve())`). The real service answers the resolved root; on a machine
  whose temp folder has a symlink in its path the unresolved `str(ROOT)` would differ.

Reads after the call (recipe step 5):

| Test | Read today (a fake) | Read after (real) |
|---|---|---|
| `test_a_restore_writes_the_backups_bytes` (4 ids) | `wiring.sources.files[path] == V1` | `path.read_bytes() == V1` |
| `test_a_source_with_the_stored_hash_is_not_written_even_when_the_backup_differs` | `wiring.sources.files == {A_AT: V1}` | the repo snapshot (below) equals `{A_AT: V1}` |
| `test_a_refused_restore_writes_no_source` (6 ids) | `dict(wiring.sources.files)` before and after | the repo snapshot before the call equals the one after |
| `test_a_restore_changes_neither_the_row_nor_the_backup` | `(wiring.documents.in_project(HOME.id), wiring.backups.stored) == ((D1,), KEPT)` | `(wiring.app.ports.board.documents.in_project(HOME.id), <the backups snapshot>) == ((D1,), KEPT)` |

- **The repo snapshot**: a mapping of every path under `REPO` that is a symlink to its link target
  (`Path.readlink()`), and of every other regular file under it to its bytes; an empty mapping when `REPO` does not
  exist. It is the whole tree, like the fake's `.files`, so a write that lands on an unexpected path (a sibling, a link
  replaced by a file, the outside file) is seen. Symlinks are recorded as links, not followed, so the outside file is
  counted once, under its own path.
- **The backups snapshot**: `{p.stem: p.read_bytes()}` for every file in `DATA / "unlit" / "docs"` (`DATA` from
  `tests.fakes.edges`); empty when the folder does not exist. It is the whole set, like the fake's `.stored`.
- Both helpers are private functions in `test_restore_document.py`; nothing is added to `wired.py` for them.

## 6. Error paths

- A given the real stores refuse (a document of an unregistered project, a duplicate `(project_id, source_path)` in one
  project, a tag on a missing entity) fails inside `wired(...)` with the store's own error. It is not skipped.
- A `sources` path or `links` link that already exists makes `wired(...)` raise the filesystem's error (no silent
  overwrite); the sandbox is empty before every test, so no row hits it.
- An unknown keyword raises `TypeError`.
- Restore paths the rows cover on real disk: a missing source (`Restored`, file and missing folders created), a
  matching source (no write), a differing source (`Diverged`, or written with force), a symlink inside followed for the
  comparison and the write, a missing backup (`Unbacked`, checked before containment), `Untracked`, `Abroad`, and
  `Escaped` by `..` and by a symlink to a file outside the root.

## 7. Tests that prove the card

All are in the **integration tier**: they drive a use case through the real controller as `bootstrap/` wires it
(`uv run xarch where` on each file: integration tier).

1. The five files, every id green over `wired`. This proves the new keywords write documents, source files, symlinks
   and backups in a form the real document service reads back, and that the RC.15 keywords serve these files.
2. Recipe step 4, by hand and not committed: in each file flip one row per `Result` variant the file asserts and read
   the failure, which must show the real outcome the id names; then restore it. Variants per file:
   - update_issue: `Revised`, `Outside`, `Absent`, `Elsewhere`, plus both standalone tests;
   - delete_comment: `Erased`, `Outside`, `Unheard`, `Overseas`, plus the three standalone tests;
   - next_cards: `Ready`, `Outside`, `Missing`, `Foreign`;
   - list_cards: `Listed`, `Outside`;
   - restore_document: `Restored`, `Diverged`, `Unbacked`, `Outside`, `Untracked`, `Abroad`, `Escaped` (one by `..`,
     and the symlink row "a symlink at the source to a file outside, even with force"), the symlink row
     "a symlink at the source is followed for the comparison", plus one id of each of the four standalone tests (for
     example expect `EDIT` in place of `V1`, or `{}` for the snapshot).
   A row that still passes with its outcome flipped does not reach its path; its given is fixed (Review Focus 2).
3. The rows that prove the new rig branches:
   - `documents` and `backups`: every `Restored` row; `test_a_restore_changes_neither_the_row_nor_the_backup`;
   - `sources`: "matching is a no-op", "conflict", "force";
   - `links`: "a symlink at the source is followed for the comparison", "through a symlink inside, its target",
     "a symlink at the source to a file outside, even with force";
   - `documents` before `tags`: "the stored tags in the answer";
   - two projects' documents at one `source_path`: "foreign (brd test_project_scope.py:696)".
   No dedicated test of `wired.py` is added: it is test support, proved through the tests that use it (design 3.3).
4. `uv run pytest -q tests/modules/board/application`: the files still on `helpers.py` and the ten already moved still
   pass.
5. `uv run pytest -q tests/architecture`: the fakes guard (`wired.py` imports no own-code fake) and the map rows.

## 8. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the five files> > /tmp/before.txt`; after, the same into
  `/tmp/after.txt`, then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for `FakeCardRepo`, `FakeIssueRepo`, `FakeCommentRepo`, `FakeRefRepo`,
  `FakeTagRepo`, `FakeDocumentRepo`, `FakeCurrentProject`, `FakeSourceFiles`, `FakeDocumentBackups`: each still has
  users through `helpers.py`; nothing is deleted and `LEGACY_BOARD` stays.
- `uv run pytest -q --durations=10 <the five files>`: all pass; no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): update_issue, delete_comment, restore_document, next_cards, list_cards run
  the real code`, body naming the decisions of section 9 and `Dropped: none` (or the dropped ids), with the
  `Plan-Hash` trailer.

## 9. Decisions and deviations from the card's text

- **D1.** `links` makes symlinks on real disk; no fake source file system stands in for them (design 4.2: disk is
  real).
- **D2.** `Escaped` rows carry `str(ROOT.resolve())`, the root the real service reports, not `str(ROOT)`.
- **D3.** The snapshot of written sources is the whole `REPO` tree with symlinks recorded as links, and the backups are
  read as the whole backups folder, so neither refused-write assertion is weaker than the fake's whole-dict compare.
- **D4.** `OUT` moves to `REPO / "outside.md"`, the sandbox's counterpart of `/r/outside.md`, so every escape row
  still resolves to one file outside both roots.
- **D5.** If `uv run pytest --collect-only` disagrees with the counts in section 5, the collected ids win.

## 10. Out of scope

- RC.16b's files (`test_block_card.py`, `test_add_card.py`, `test_open_issue.py`) and the board files of Tasks 17-19;
  `helpers.py`, the eleven board fakes, their port tests and `LEGACY_BOARD` (all still have users).
- Keywords `owners`, `current`, `roots`, `files`, `refusal`, `folders` (added by the card that first needs them).
- `tests/modules/board/builders.py`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`.
- Any change in `unlit/`, unless a real-code test finds a bug (then it is fixed with a test and, if it deviates from
  `am`, written up in `docs/project/engine-deviations.md`). None is expected.
- The profile `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`,
  `tests/acceptance/`, `tests/cli/`.

## 11. Size

One pass: about 30 lines added to `wired.py`, import and given edits in four files, and the path and read changes of
section 5.1 in `test_restore_document.py`. Each step fits inside 30 minutes. If step 4 shows several rows that need
new givens, the executor reports the split instead of dropping cases.

---

# RC.16a tests(board): update_issue, delete_comment, restore_document, next_cards, list_cards run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Five board use-case test files drive the real `BoardController` over `wired(...)`, with real SQLite and real disk in the sandbox, every one of their 101 ids kept.

**Architecture:** `tests/modules/board/application/wired.py` gains four keywords: `documents` (through `app.ports.board.documents.add`), `sources` (new files on disk), `links` (symlinks on disk) and `backups` (through `app.ports.board.backups.write`). Four files only swap their import to `wired.py`, set `HERE = ROOT` and drop `"current": None`; `test_restore_document.py` also moves its paths into the sandbox, expects the resolved root in `Escaped`, and reads the disk (the whole `REPO` tree, the whole backups folder) where it read a fake.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-16a-tests-board-534ce939.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on).
- A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (the board controller, a port of `App.ports`, a file's bytes).
- Disk and SQLite are real in the sandbox. No fake is added for `unlit`'s own code, disk or SQLite.
- Every root and every path of a row is under `SANDBOX`.
- `wired.py` gains exactly `documents`, `sources`, `links`, `backups`; defaults are empty with no mutable default object; `owners`, `current`, `roots`, `files`, `refusal`, `folders` stay unaccepted.
- `wired.py` may not import `unlit.modules.projects`; test code imports only from `tests/modules/board/`, `tests/fakes/` (and `bootstrap/`).
- `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD` and everything under `unlit/` stay unchanged.
- Never loosen the profile, a guard, a gate or an existing test. No dedicated test of `wired.py` (design 3.3).
- Line length limit (ruff): 140.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. **A refused restore that writes somewhere other than the source path** (through a symlink onto `outside.md`, a sibling, a link replaced by a file): a reader expects no byte anywhere to change. Pinned by `_repo()` in Step 2, which snapshots the whole `REPO` tree with symlinks recorded as links, used by `test_a_refused_restore_writes_no_source` (6 ids) and `test_a_source_with_the_stored_hash_is_not_written_even_when_the_backup_differs`.
2. **A sandbox whose temp path passes through a symlink**: the real service reports the resolved root, so `Escaped(..., str(ROOT))` would fail on such a machine. Pinned by `HOME_AT = str(ROOT.resolve())` on the three `Escaped` rows in Step 2.
3. **A symlink given before the file it points to**: the link must still be followed. Pinned by the write order sources-then-links in Step 3 and the rows "a symlink at the source is followed for the comparison", "through a symlink inside, its target" and "a symlink at the source to a file outside, even with force" passing in Step 4.
4. **A given that would overwrite an existing file** (the same `sources` path twice across keywords, or a `links` link that is also a source): `wired` must raise, not overwrite silently. Pinned by `path.open("xb")` and `symlink_to` in Step 3 and the uncommitted probe in Step 7 (the spec forbids a dedicated test of `wired.py`).
5. **`cwd` outside every root after `"current": None` is removed**: `Path("/elsewhere")` must stay outside every sandbox root so the real registry answers `Outside("/elsewhere")`. Pinned by the five "outside" rows passing in Steps 4 and 6 and by Step 8's flips showing `Outside(start='/elsewhere')` as the real value.

## File Structure

- Modify: `tests/modules/board/application/wired.py` — the rig: four new keywords and their writers, docstring.
- Modify: `tests/modules/board/application/test_restore_document.py` — imports, sandbox paths, `HOME_AT`, the `_repo()` and `_backups()` reads.
- Modify: `tests/modules/board/application/test_update_issue.py`, `test_delete_comment.py`, `test_next_cards.py`, `test_list_cards.py` — import swap, `HERE = ROOT`, `"current": None` removed.
- Unchanged: `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: Five board files on `wired.py`

One task: the rig keywords and the files that need them land together and are committed once, with the message the spec gives (section 8).

**Files:**
- Modify: `tests/modules/board/application/wired.py:3-6,30,50-64,82-88`
- Modify: `tests/modules/board/application/test_restore_document.py` (whole file, 102 → 117 lines)
- Modify: `tests/modules/board/application/test_update_issue.py:8,25,49`
- Modify: `tests/modules/board/application/test_delete_comment.py:6,36,51`
- Modify: `tests/modules/board/application/test_next_cards.py:6,32,86`
- Modify: `tests/modules/board/application/test_list_cards.py:6,29,89`

**Interfaces:**
- Consumes (real, unchanged): `app.ports.board.documents.add(project_id: str, document: Document)`,
  `app.ports.board.documents.in_project(project_id: str) -> tuple[Document, ...]`,
  `app.ports.board.backups.write(document_id: str, data: bytes)` (`LocalDocumentBackups`, one file
  `DATA / "unlit" / "docs" / "<document_id>.md"`); `REPO`, `DATA` from `tests.fakes.edges`.
- Produces (in `tests/modules/board/application/wired.py`):
  `wired(*, registered=..., cards=(), others=(), issues=(), comments=(), edges=(), tags=(), refs=(),
  documents: Iterable[tuple[str, Document]] = (), sources: Mapping[Path, bytes] = _NOTHING,
  links: Mapping[Path, Path] = _NOTHING, backups: Mapping[str, bytes] = _NOTHING, now=builders.NOW,
  ids=(builders.AN_ID,), author="alice") -> Wired`; `controller(**given) -> BoardController`; `ROOT`, `AWAY_ROOT`,
  `HOME_RECORD`, `AWAY_RECORD`, `Wired(board, app)` unchanged.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `101 tests collected in ...`.

- [ ] **Step 2: Move `test_restore_document.py` onto `wired` (RED)**

Replace the whole of `tests/modules/board/application/test_restore_document.py` with:

```python
"""Use case: write a document's backup back to its source path, never over a differing source without force."""
import hashlib
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import AWAY_ROOT, ROOT, controller, wired
from tests.modules.board.builders import AWAY, D1_ID, DA_ID, HOME, a_doc, a_doc_detail
from unlit.modules.board.contract import Abroad, Diverged, Escaped, Outside, Restored, RestoreDocument, Unbacked, Untracked

V1 = b"v1"
V1_HASH = hashlib.sha256(V1).hexdigest()
EDIT = b"local edit"
SECRET = b"secret"
A_AT = ROOT / "docs" / "a.md"
REAL_AT = ROOT / "docs" / "real.md"
OUT = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
D1 = a_doc(D1_ID, "docs/a.md", content_hash=V1_HASH)
DEEP = a_doc(D1_ID, "deep/dir/a.md", content_hash=V1_HASH)
DA = a_doc(DA_ID, "docs/a.md", content_hash=V1_HASH)
HOME_D1 = ((HOME.id, D1),)
KEPT = {D1_ID: V1}
RESTORE = RestoreDocument(ROOT, D1_ID, False)
FORCE = RestoreDocument(ROOT, D1_ID, True)
AWAY_GIVEN = {"documents": ((HOME.id, D1), (AWAY.id, DA)), "sources": {AWAY_ROOT / "docs" / "a.md": EDIT}, "backups": {DA_ID: V1}}
CONFLICT = {"documents": HOME_D1, "sources": {A_AT: EDIT}, "backups": KEPT}
LINKED_OUT = {"documents": HOME_D1, "sources": {OUT: SECRET}, "links": {A_AT: OUT}, "backups": KEPT}


def _escaping(source_path: str, backups=KEPT) -> dict:
    return {"documents": ((HOME.id, a_doc(D1_ID, source_path, content_hash=V1_HASH)),), "sources": {OUT: SECRET}, "backups": backups}


def _repo() -> dict[Path, Path | bytes]:
    if not REPO.exists():
        return {}
    return {p: p.readlink() if p.is_symlink() else p.read_bytes() for p in REPO.rglob("*") if p.is_symlink() or p.is_file()}


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RESTORE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="missing source (brd test_documents.py:182)"),
    pytest.param({"documents": ((HOME.id, DEEP),), "backups": KEPT}, RESTORE, Restored(a_doc_detail(DEEP, "ok", "v1")),
                 id="recreates parent folders (brd test_documents.py:190)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}, "backups": KEPT}, RESTORE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="matching is a no-op (brd test_documents.py:211)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}, "backups": KEPT}, FORCE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="matching with force is a no-op too"),
    pytest.param(CONFLICT, RESTORE, Diverged("docs/a.md"), id="conflict (brd test_documents.py:199)"),
    pytest.param(CONFLICT, FORCE, Restored(a_doc_detail(D1, "ok", "v1")), id="force (brd test_documents.py:205)"),
    pytest.param({"documents": HOME_D1, "sources": {REAL_AT: EDIT}, "links": {A_AT: REAL_AT}, "backups": KEPT}, RESTORE,
                 Diverged("docs/a.md"), id="a symlink at the source is followed for the comparison"),
    pytest.param({"documents": HOME_D1}, RESTORE, Unbacked(D1_ID), id="lost (brd test_documents.py:218)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}}, RESTORE, Unbacked(D1_ID), id="no backup, source present and matching"),
    pytest.param({}, RestoreDocument(Path("/elsewhere"), D1_ID, False), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RestoreDocument(ROOT, "nope", False), Untracked("nope"), id="unknown"),
    pytest.param(AWAY_GIVEN, RestoreDocument(ROOT, DA_ID, True), Abroad(DA_ID, AWAY), id="foreign (brd test_project_scope.py:696)"),
    pytest.param(_escaping("../outside.md"), FORCE, Escaped("../outside.md", HOME_AT),
                 id="escape, even with force (brd test_documents.py:234)"),
    pytest.param(_escaping("docs/../../outside.md"), FORCE, Escaped("docs/../../outside.md", HOME_AT),
                 id="escape through docs, even with force"),
    pytest.param(LINKED_OUT, FORCE, Escaped("docs/a.md", HOME_AT), id="a symlink at the source to a file outside, even with force"),
    pytest.param(_escaping("../outside.md", backups={}), FORCE, Unbacked(D1_ID), id="no backup before containment"),
    pytest.param({"documents": HOME_D1, "backups": KEPT, "tags": ((D1_ID, "x"),)}, RESTORE,
                 Restored(a_doc_detail(D1, "ok", "v1", tags=("x",))),
                 id="the stored tags in the answer"),
])
def test_restore_document(given, when, then):
    assert controller(**given).restore_document(when) == then


@pytest.mark.parametrize("given, when, path", [
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RESTORE, A_AT, id="a missing source"),
    pytest.param({"documents": ((HOME.id, DEEP),), "backups": KEPT}, RESTORE, ROOT / "deep" / "dir" / "a.md", id="in missing folders"),
    pytest.param(CONFLICT, FORCE, A_AT, id="a differing source with force"),
    pytest.param({"documents": HOME_D1, "sources": {REAL_AT: EDIT}, "links": {A_AT: REAL_AT}, "backups": KEPT}, FORCE, REAL_AT,
                 id="through a symlink inside, its target"),
])
def test_a_restore_writes_the_backups_bytes(given, when, path):
    wiring = wired(**given)
    wiring.board.restore_document(when)
    assert path.read_bytes() == V1


def test_a_source_with_the_stored_hash_is_not_written_even_when_the_backup_differs():
    wiring = wired(documents=HOME_D1, sources={A_AT: V1}, backups={D1_ID: b"other"})
    assert (wiring.board.restore_document(FORCE), _repo()) == (Restored(a_doc_detail(D1, "ok", "other")), {A_AT: V1})


@pytest.mark.parametrize("given, when", [
    pytest.param(CONFLICT, RESTORE, id="conflict"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: EDIT}}, FORCE, id="lost, with force"),
    pytest.param(AWAY_GIVEN, RestoreDocument(ROOT, DA_ID, True), id="foreign, with force"),
    pytest.param(_escaping("../outside.md"), FORCE, id="escape"),
    pytest.param(_escaping("docs/../../outside.md"), FORCE, id="escape through docs"),
    pytest.param(LINKED_OUT, FORCE, id="a symlink to a file outside"),
])
def test_a_refused_restore_writes_no_source(given, when):
    wiring = wired(**given)
    before = _repo()
    wiring.board.restore_document(when)
    assert _repo() == before


def test_a_restore_changes_neither_the_row_nor_the_backup():
    wiring = wired(**CONFLICT)
    wiring.board.restore_document(FORCE)
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups()) == ((D1,), KEPT)
```

What changed against HEAD, so a reviewer can check it line by line: the two imports (`DATA`, `REPO` from
`tests.fakes.edges`; `AWAY_ROOT`, `ROOT`, `controller`, `wired` from `wired`; `ROOT`/`AWAY_ROOT` off `builders`);
`OUT = REPO / "outside.md"`; the new `HOME_AT`; the helpers `_repo()` and `_backups()`; the given `{"current": None}`
is now `{}`; the three `"/r/home"` in `Escaped` are `HOME_AT`; the four reads after the call (spec 5.1 table). Every
`then`, id and function name is unchanged.

Run:
```bash
timeout 120 uv run pytest -q tests/modules/board/application/test_restore_document.py 2>&1 | tail -3
```
Expected: FAIL — most ids error with `TypeError: wired() got an unexpected keyword argument 'documents'` (or
`'backups'`); `29` ids in total, none skipped.

- [ ] **Step 3: Add the four keywords to `wired.py` (GREEN)**

In `tests/modules/board/application/wired.py`:

Replace the imports
```python
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
```
with
```python
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any
```

Replace
```python
_EMPTY_HASH = hashlib.sha256(b"").hexdigest()
```
with
```python
_EMPTY_HASH = hashlib.sha256(b"").hexdigest()
_NOTHING: Mapping[Any, Any] = MappingProxyType({})
```

Replace the signature lines
```python
    refs: Iterable[tuple[str, str, str]] = (),
    now: datetime = builders.NOW,
```
with
```python
    refs: Iterable[tuple[str, str, str]] = (),
    documents: Iterable[tuple[str, Document]] = (),
    sources: Mapping[Path, bytes] = _NOTHING,
    links: Mapping[Path, Path] = _NOTHING,
    backups: Mapping[str, bytes] = _NOTHING,
    now: datetime = builders.NOW,
```

Replace the docstring of `wired` with:
```python
    """The app over `fake_edges` whose clock reads `now` and whose id source answers `ids`, with `registered` in the
    registry, and written through the real stores in this order: each `(project_id, card)` of `cards`, a card's parent
    before the card whatever the order given and a card whose parent is not given last; each
    `(project_id, entity_id, kind, title, status)` of `others`; each `(project_id, issue)` of `issues`; each
    `(project_id, document)` of `documents`; each comment of `comments`; each `(card_id, blocker_id)` edge of `edges`;
    each `(entity_id, tag)` of `tags`; each `(src_id, dst_id, origin)` of `refs`, an `explicit` one added and the `link`
    ones of a source stored together in the order given. Then, on disk: each `path: bytes` of `sources` written as a new
    file, its missing folders made; each `link: target` of `links` made a symlink to `target`, which need not exist, its
    missing folders made; each `document_id: bytes` of `backups` stored through the app's document backups.

    An `others` kind other than `"document"` or `"issue"`, and a `refs` origin other than `"explicit"` or `"link"`, raise
    `ValueError`; a state the stores refuse raises the store's error, and a `sources` path or `links` link that already
    exists raises `FileExistsError`."""
```

Replace
```python
    for project_id, issue in issues:
        app.ports.board.issues.open(project_id, issue)
    for comment in comments:
```
with
```python
    for project_id, issue in issues:
        app.ports.board.issues.open(project_id, issue)
    for project_id, document in documents:
        app.ports.board.documents.add(project_id, document)
    for comment in comments:
```

Replace
```python
    _write_refs(app, refs)
    return Wired(board=app.board, app=app)
```
with
```python
    _write_refs(app, refs)
    for path, data in sources.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    for link, target in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
    for document_id, data in backups.items():
        app.ports.board.backups.write(document_id, data)
    return Wired(board=app.board, app=app)
```

Documents go after issues and before comments, tags and refs (a tag or ref on a document needs its entity row);
sources go before links (a link may point at a source); backups go last. `open("xb")` and `symlink_to` raise
`FileExistsError` on an existing path, so nothing is overwritten silently.

- [ ] **Step 4: Run `test_restore_document.py` (GREEN)**

Run:
```bash
timeout 120 uv run pytest -q tests/modules/board/application/test_restore_document.py 2>&1 | tail -1
```
Expected: `29 passed`.

- [ ] **Step 5: Move the four other files onto `wired`**

In each of `test_update_issue.py`, `test_delete_comment.py`, `test_next_cards.py`, `test_list_cards.py` (all in
`tests/modules/board/application/`), replace
```python
from tests.modules.board.application.helpers import controller
```
with
```python
from tests.modules.board.application.wired import ROOT, controller
```
and replace
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
```
(`Path` stays imported: each file still uses `Path("/elsewhere")`.)

Then remove the `"current"` key of the one "outside" row of each file:

`test_update_issue.py:49` — replace
```python
    pytest.param({**_home(), "current": None}, UpdateIssue(Path("/elsewhere"), I1_ID, "x", None), Outside("/elsewhere"),
```
with
```python
    pytest.param(_home(), UpdateIssue(Path("/elsewhere"), I1_ID, "x", None), Outside("/elsewhere"),
```

`test_delete_comment.py:51` — replace
```python
    pytest.param({**MINE, "current": None}, DeleteComment(Path("/elsewhere"), M1_ID), Outside("/elsewhere"),
```
with
```python
    pytest.param(MINE, DeleteComment(Path("/elsewhere"), M1_ID), Outside("/elsewhere"),
```

`test_next_cards.py:86` — replace
```python
    pytest.param({"cards": _home(C1), "current": None}, NextCards(Path("/elsewhere"), None, UNKNOWN), Outside("/elsewhere"),
```
with
```python
    pytest.param({"cards": _home(C1)}, NextCards(Path("/elsewhere"), None, UNKNOWN), Outside("/elsewhere"),
```

`test_list_cards.py:89` — replace
```python
    pytest.param({"cards": _home(C1), "current": None}, ListCards(Path("/elsewhere"), None, None), Outside("/elsewhere"),
```
with
```python
    pytest.param({"cards": _home(C1)}, ListCards(Path("/elsewhere"), None, None), Outside("/elsewhere"),
```

No other line of these four files changes.

- [ ] **Step 6: Run the five files**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py 2>&1 | tail -1
```
Expected: `101 passed`.

- [ ] **Step 7: Ids, durations, lint, and the overwrite probe**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py 2>&1 | tail -14
uv run ruff check
grep -n "helpers import\|\"current\"\|/r/home\|/r/outside\|\.sources\.\|\.backups\.stored\|wiring\.documents" tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py
```
Expected: the `diff` prints nothing or only the `collected in N.NNs` line (no id line); `101 passed`, every
duration under 1 s (about 0.13 s at most); `All checks passed!`; the `grep` prints nothing. Any id line in the diff
goes under `Dropped:` in the commit body.

Then the uncommitted probe of Review Focus 4 (a given never overwrites a file):
```bash
timeout 120 uv run python - <<'EOF'
from tests.fakes.edges import fresh_sandbox
from tests.modules.board.application.wired import ROOT, wired

fresh_sandbox()
try:
    wired(sources={ROOT / "a.md": b"x"}, links={ROOT / "a.md": ROOT / "b.md"})
except FileExistsError as error:
    print("refused:", type(error).__name__)
EOF
```
Expected: `refused: FileExistsError`.

- [ ] **Step 8: See every file fail with its outcome flipped (recipe step 4), then restore**

Stage the work so the flip can be undone from the index:
```bash
git add tests/modules/board/application/wired.py tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py
```

Flip every assertion of one file at a time (`==` becomes `!=` on each top-level `assert`), run it, read the
failures, and restore it from the index:
```bash
cd tests/modules/board/application
for f in test_update_issue test_delete_comment test_restore_document test_next_cards test_list_cards; do
  sed -i 's/^\(    assert .*\) == /\1 != /' $f.py
  timeout 120 uv run pytest -q --tb=line $f.py > /tmp/flip-$f.txt 2>&1; echo "$f: $(tail -1 /tmp/flip-$f.txt)"
  git checkout -- $f.py
done
cd -
git status --short
```
Expected, one line per file: `17 failed`, `11 failed`, `29 failed`, `24 failed`, `20 failed` (every id fails, none
passes), and `git status` shows the six files staged (`M `) with no unstaged change.

Read `/tmp/flip-<file>.txt` for one row per `Result` variant and check the real value on the `!=` line is the one
the id names:
- update_issue: `Revised`, `Outside`, `Absent`, `Elsewhere`, plus both standalone tests;
- delete_comment: `Erased`, `Outside`, `Unheard`, `Overseas`, plus the three standalone tests;
- next_cards: `Ready`, `Outside`, `Missing`, `Foreign`;
- list_cards: `Listed`, `Outside`;
- restore_document: `Restored`, `Diverged`, `Unbacked`, `Outside`, `Untracked`, `Abroad`, `Escaped` (the `..` row and
  "a symlink at the source to a file outside, even with force", each with `root='<sandbox>/repo/home'` resolved),
  "a symlink at the source is followed for the comparison" (`Diverged`), plus one id of each of the four standalone
  tests (the bytes `b'v1'`, the `{PosixPath(...): ...}` snapshot, the `((Document(...),), {...})` pair).
Useful filter:
```bash
grep -o "Escaped([^)]*)\|Outside([^)]*)" /tmp/flip-test_restore_document.txt | sort | uniq -c
```
Expected: 5 each of the three `Escaped(path=..., root='.../now/repo/home')` and 5 `Outside(start='/elsewhere')`.

A row whose real value is not the variant its id names does not reach its path: fix its given (not its `then`) and
repeat. If several rows need new givens, stop and report the split instead of dropping cases.

- [ ] **Step 9: Fakes still have users (recipe step 7)**

Run:
```bash
for fake in FakeCardRepo FakeIssueRepo FakeCommentRepo FakeRefRepo FakeTagRepo FakeDocumentRepo FakeCurrentProject FakeSourceFiles FakeDocumentBackups; do
  echo "$fake: $(grep -rlw $fake tests | grep -v '^tests/fakes/' | tr '\n' ' ')"; done
```
Expected: each line names `tests/modules/board/application/helpers.py` (and `tests/architecture/test_fakes_are_edges.py`).
Nothing is deleted; `LEGACY_BOARD` stays.

- [ ] **Step 10: Gates**

Run:
```bash
timeout 600 uv run pytest -q 2>&1 | tail -1
uv run ruff check
uv run xarch check --strict 2>&1 | tail -1
uv run xarch where tests/modules/board/application/test_restore_document.py | grep -i tier
```
Expected: all pass (about 16056 tests, about 3.5 min), `All checks passed!`, `OK: no violations`; the tier line reads
`kind: test, integration tier`.

- [ ] **Step 11: Commit**

```bash
git add tests/modules/board/application/wired.py tests/modules/board/application/test_{update_issue,delete_comment,restore_document,next_cards,list_cards}.py
git commit -F - <<'EOF'
tests(board): update_issue, delete_comment, restore_document, next_cards, list_cards run the real code

wired.py gains documents, sources, links and backups. Documents are
stored through App.ports.board after the issues and before comments,
tags and refs; then source files and symlinks are made on real disk
under the sandbox, sources before links, neither overwriting a file;
then backups are stored through App.ports.board.backups.

restore_document's paths are in the sandbox: OUT is REPO/outside.md,
outside both roots. Escaped rows expect str(ROOT.resolve()), the root
the real service reports. The refused-write tests read the whole REPO
tree (symlinks recorded as links, not followed) and the whole backups
folder, so neither read is weaker than the fake's whole-dict compare.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the Plan-Hash of the commit that added this plan>
EOF
```
Use the `Plan-Hash` value from the trailer of the `docs: add spec and plan for RC.16a ...` commit
(`git log -1 --format=%B -- docs/superpowers/plans/rc-16a-tests-board-534ce939.md | grep Plan-Hash`).
Replace the `Co-Authored-By:` line with the attribution line your own harness gives for commits (the model that
runs this step), if it gives one.
If Step 7 found a dropped id, replace `Dropped: none` with one `<id>: fake-only` or `<id>: moved to <test id>` line
per id. If a test was over 1 s in Step 7, name it in the body.

---

## Self-review against the spec

- §4.1 keywords `documents`, `sources`, `links`, `backups`, their writers, empty defaults with no mutable default
  object (`()` and a read-only `MappingProxyType({})`): Step 3. §4.2 write order: Step 3. §4.3 unchanged names,
  unknown keyword → `TypeError` (keyword-only signature), docstring names the new keywords: Step 3.
- §5 common edits (import, `HERE = ROOT`, `"current"` removed, `{"current": None}` → `{}`): Steps 2 and 5. §5.1 `OUT`,
  `HOME_AT`, the four reads, `_repo()` and `_backups()` private to the file: Step 2.
- §6 error paths: a store refusal surfaces unchanged (no try/except in `wired`); an existing source or link raises
  `FileExistsError` (Step 3, probed in Step 7); the restore paths are the rows of Step 2.
- §7.1, 7.3-7.5: Steps 4, 6, 10. §7.2 flips: Step 8. §8 ids, step 7, durations, gates, commit: Steps 1, 7, 9-11.
- §9 D1-D5: Step 3 (D1), Step 2 (D2-D4), Step 7 (D5: the collected ids win; baseline was 101).
- Verified before writing: this exact `wired.py` and these edits were applied in this worktree and then reverted:
  101 passed (slowest 0.13 s), ids identical, every file's ids all fail under the Step 8 flip with the real values
  named above, full `uv run pytest -q` 16056 passed, ruff and `xarch check --strict` clean, every fake still has
  `helpers.py` as a user.
<!-- task-pipeline: validated -->
