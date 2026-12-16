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
