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
