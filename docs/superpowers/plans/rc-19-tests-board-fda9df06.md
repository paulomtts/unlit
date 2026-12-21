# RC.19 tests(board): import_board run the real code

Card `fda9df06`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 19, the last card of the story. RC.14 wrote the rig `tests/modules/board/application/wired.py`; RC.15 to RC.18b
moved every other board file onto it (last: RC.18b, `7d37df0a`). This card migrates `test_import_board.py`, the last
user of `helpers.py`, then deletes `helpers.py`, the eleven board fakes, and the `LEGACY_BOARD` entries. "The migration
recipe" applies whole.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

`tests/modules/board/application/test_import_board.py` (370 lines, 47 collected ids, all passing on the old rig) drives
`BoardController.load` through the real controller that `bootstrap/` builds, over `wired(...)`, with real SQLite and real
disk in the sandbox. Only the edges are fake. After the file moves, nothing in `tests/` names a board fake of own code,
and the fakes guard lists none for `board`.

Every test keeps its path, its function name and its ids. No id is expected to go (`Dropped: none`). No file in
`unlit/` changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Tests run real code and fake only the edges (the ten of 4.1 plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for own code, disk or SQLite. | design 3.1 (l. 53-91), 4.1-4.4 (l. 215-299) |
| The eleven board fakes are classed as own code, SQLite or disk, each with its real replacement (`ProjectsCurrentProject`, `DbBoardLoader`, `LocalDocumentBackups`, `LocalSourceFiles`, `LocalSnapshotFile`, the `Db*Repo`s). | design 4.2-4.4 (l. 230-299) |
| `wired(**given)` / `controller(**given)` write the state through the real controllers and `App.ports`. Every root and every path of a row is under `SANDBOX`. `refusal` has no real counterpart: its rows are rebuilt from a snapshot the real loader refuses, or dropped as `fake-only`. | design 5.2-5.3 (l. 341-402); plan Story C "Interfaces" |
| If `wired(...)` lacks a state the file needs, the task adds it to `wired.py`, written through the real controller, `App.ports` or disk. | plan recipe step 3 |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:`. | design 7 (l. 457-475); plan recipe step 6 |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (a port of `App.ports`, or disk). | design 7; plan recipe step 5; plan Story C |
| Each `Result` variant is seen failing with its expected outcome flipped. | plan recipe step 4; plan Review Focus 2 |
| A fake or helper with no user left is deleted with its port test and its `LEGACY_BOARD` entry; `LEGACY_BOARD` ends empty. | plan recipe step 7; plan Story C table, Task 19 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8 (l. 476-494); plan recipe step 8 |
| No `#` comments; docstrings state the contract only; no wall clock; profile, guards, gates and existing tests are not loosened; `tests/architecture/test_rules.py` is not edited. | plan Global Constraints; `CLAUDE.md` |
| Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/` (and the module's own layers). | `uv run xarch where tests/modules/board/application/test_import_board.py` (tier: integration) |
| Where the card, the design or the plan disagree with the code about a name, a signature or a count, the code wins. | card rules |

## 3. What exists now (verified in this checkout, `7d37df0a`)

- `test_import_board.py:7` imports `controller, wired` from `tests.modules.board.application.helpers`; lines 8-35
  import `ROOT`, `AWAY_ROOT`, `HOME_RECORD`, `AWAY_RECORD` from `builders` (rooted at `/r/home`, `/r/away`,
  `builders.py:50-53`). `wired.py:20-30` exports sandbox-rooted `ROOT`, `AWAY_ROOT`, `HOME_RECORD`, `AWAY_RECORD`.
- It is the only user of `helpers.py` (`grep -rl "board.application.helpers" tests`). Each of the eleven fakes is named
  only by `helpers.py`, by the other board fakes, and by `tests/architecture/test_fakes_are_edges.py:63-75`
  (`LEGACY_BOARD`). Outside `tests/`, the names appear only in docs (old specs and plans, `docs/project/testing.md:301`,
  `docs/project/architecture.md:561`, `architecture/unlit/testing.md:142`, the profile's naming example at
  `architecture/unlit/unlit.yaml:600`), as examples of the naming rule; none is code.
- No port tests exist: `tests/modules/board/application/ports/` does not exist (the recipe's "with its port test" has
  nothing to delete).
- Keywords the file passes that `wired()` does not take: `files`, `current`, `folders`, `refusal`.
  - `files={FILE: obj}` with `FILE = Path("s.json")` (relative). `wired(sources={path: bytes})` already writes any
    file under the sandbox, its folders made.
  - `current=None` (with cwd `FRESH = Path("/r/fresh")`): the real `CurrentProject.at(cwd)` finds no project for a
    cwd outside every registered root; the cwd need not exist (`db_project_repo.py:52-61`).
  - `current=AWAY` (line 335, a two-entry snapshot): a multi-entry load ignores the cwd
    (`import_service.py:67-69`).
  - `folders={"/elsewhere/source", ...}`: the real `SourceFiles.folder` checks the disk; `/elsewhere` is outside the
    sandbox and the repository is public.
  - `refusal="FOREIGN KEY constraint failed"` (the parametrized row at line 147 and the tests at lines 219 and 318):
    no fake loader is left.
- `SOURCE`/`OTHER` records and `SOURCE_RECORD`/`OTHER_RECORD` (lines 61-65) are rooted at `/elsewhere/...`; the
  `Held` row (line 175) expects `"/r/away"`; the `FRESH` rows expect `"/r/fresh"`.
- Fake reads (attributes `Wired` no longer has): `.cards.get/owner/graph`, `.issues.get`, `.documents.get`,
  `.current.registered()`, `.backups.stored`, `.comments.stored`, `.tags.stored`, `.refs.stored`; and the spy test
  (line 250) patches `board.cards.graph`.
- A trial swap (section 4 applied, not committed) passed all 47 ids, the slowest call 0.14 s. It showed:
  - the comment read in `test_every_record_is_stored_as_the_snapshot_holds_it_a_blocked_child_as_todo` comes back in
    the store's order (`comments.in_project` orders by `created_at`, then rowid, `db_comment_repo.py:8`): `M1` (`OLD`)
    before `M2` (`LATER`), the reverse of the fake's insertion order;
  - a comment whose `entity_id` is `GHOST` passes every precheck and the real loader refuses it with
    `sqlite3.IntegrityError: FOREIGN KEY constraint failed` (`comments.entity_id REFERENCES entities(id)`,
    `infra/sql/tables/comments.py:4`; foreign keys on, `infra/sql/client.py:87`), mapped to
    `Inconsistent("FOREIGN KEY constraint failed")` with the transaction rolled back. With the ghost comment removed,
    the same row answers `Imported(...)`: the ghost is what the refusal rests on;
  - `registered()` (ordered by `created_at`) returns `HOME_RECORD, AWAY_RECORD, SOURCE_RECORD` in the order the
    tests expect, though `AWAY_RECORD` and `SOURCE_RECORD` share `created_at` `LATER` (the tie falls to rowid, and
    `AWAY` is registered first by `wired()`);
  - the mechanical spelling `board.app.ports.board.<repo>` puts nine lines over the 140-character limit; local
    names avoid it (section 4.4).
- No row of `docs/project/engine-test-map/` names this file. `docs/project/board-parity.md:190` names
  `test_a_snapshot_recording_no_project_lands_in_the_current_project`, which keeps its name.

## 4. Behavior

### 4.1 `wired.py` gains `folders`

- New keyword `folders: Iterable[Path] = ()`. After `links` and before `backups`, each path of `folders` is made a
  folder with its missing parents; a path that already exists is accepted (`exist_ok=True`), so a folder that also
  holds a `sources` file is not an error.
- The `wired` docstring gains, in the "Then, on disk" sentence: "each path of `folders` made a folder, its missing
  parents made". Contract only.
- No `files`, `current`, `refusal` or `roots` keyword is added (decisions D1 to D3).

### 4.2 The constants and the snapshot file

- Imports: `controller`, `wired`, `Wired`, `ROOT`, `AWAY_ROOT`, `HOME_RECORD`, `AWAY_RECORD` from
  `tests.modules.board.application.wired`; `DATA`, `REPO`, `SANDBOX` from `tests.fakes.edges`; every other name from
  `builders` as now. `Path` is no longer needed if nothing else uses it; `json` is imported.
- `FILE = SANDBOX / "s.json"`; `FRESH = REPO / "fresh"`; `SOURCE_ROOT = str(REPO / "source")`;
  `OTHER_ROOT = str(REPO / "other")`. `SOURCE`, `OTHER`, `SOURCE_RECORD`, `OTHER_RECORD` use `SOURCE_ROOT` and
  `OTHER_ROOT`.
- A private `_json(snapshot: object) -> dict[Path, bytes]` returns `{FILE: json.dumps(snapshot).encode()}`. Every
  `files={FILE: x}` (in `_given`, `_load`, `_load_all`, the rows, and the tests that call `wired` directly) becomes
  `sources=_json(x)`.
- Every `"/r/fresh"` becomes `str(FRESH)`; the `Held` row's `"/r/away"` becomes `str(AWAY_ROOT)`.
- Row "a missing file is unreadable (brd test_cli.py:724)": `then` becomes
  `Unreadable(str(FILE), f"[Errno 2] No such file or directory: '{FILE}'")`; its `given` stays `{}`.

### 4.3 The given that changes meaning

- Every `current=None` is removed; the row or test keeps `ImportBoard(FRESH, FILE)`, which is outside every
  registered root.
- `test_entries_are_placed_by_record_the_working_directory_ignored`: `current=AWAY` is replaced by the command
  `ImportBoard(AWAY_ROOT, FILE)`, so the working directory still names a project other than the one the entries land
  in; `folders={"/elsewhere/source"}` becomes `folders=(REPO / "source",)`.
- The two cross-entry tests (`test_edges_and_references_across_entries_connect_whatever_their_order`,
  `test_links_are_rebuilt_across_entries`): `folders=(REPO / "source", REPO / "other")`.
- The refusal cases: a new constant `GHOST_NOTE = _comment(M2_ID, GHOST)`, a comment on an entity nothing stores.
  - Row "a load the store refuses is inconsistent (brd test_snapshot.py:158)": `given` `_given(REFUSED)` with
    `REFUSED = _entry(<FULL's cards, issues, documents>, comments=[_comment(), GHOST_NOTE])`; `then` stays
    `Inconsistent("FOREIGN KEY constraint failed")`.
  - `test_a_refused_load_puts_an_earlier_backup_back_byte_for_byte_and_removes_a_new_one`: the entry gains
    `comments=[GHOST_NOTE]`; `refusal` goes; the expected `(Inconsistent(...), {D1_ID: b"old \xff"})` stays.
  - `test_a_refused_replacement_keeps_every_old_entity_and_puts_every_backup_back`: same; the expected tuple stays.
    Here the wipe of `HOME` runs inside the refused transaction and is rolled back by SQLite, so `C3` and `D1` being
    read back is now a real rollback.
- Every other row and test keeps its `given`, `when` and `then`.

### 4.4 The reads

- `board.<repo>` becomes the same repo of `board.app.ports.board`; a test that reads more than once takes a local
  (`ports = board.app.ports.board`) so no line passes 140 characters.
- `board.current.registered()` becomes `ports.current.registered()`.
- `board.backups.stored` becomes `_backups()`: each file under `DATA / "unlit" / "docs"`, keyed by its stem, `{}`
  when the folder does not exist (the text of `test_update_document.py:133-137`).
- `board.comments.stored` becomes `ports.comments.in_project(HOME.id)`. In
  `test_every_record_is_stored_as_the_snapshot_holds_it_a_blocked_child_as_todo` the expected tuple becomes
  `(Comment(M1_ID, I1_ID, "claude", "first", OLD), Comment(M2_ID, C1_ID, "claude", "second", LATER))`, the store's
  order (decision D4). In `test_an_agreed_replacement_removes_the_old_contents_and_keeps_the_registry_record` the
  expected `()` stays.
- `board.tags.stored` becomes `{(row.entity_id, row.tag) for row in ports.tags.in_project(HOME.id)}`; expected
  `{(I1_ID, "#Odd")}` stays.
- `board.refs.stored` becomes `_stored_rows(board)`: `{(src, ref.id, ref.origin)}` over
  `refs.outgoing_in(project_id)` for `HOME.id`, `AWAY.id`, `SOURCE_ID` and `OTHER_ID`, so the cross-entry tests see
  the refs of the projects the import registers.
- The spy test keeps its id and its two assertions: it patches `board.app.ports.board.cards.graph`, the same
  `DbCardRepo` instance the link service holds, with a call-counting wrapper around the real method (decision D5).
- `_backups` and `_stored_rows` are private to the file, defined after the tests, as in RC.17a to RC.18b.

### 4.5 The deletions (recipe step 7)

Once `grep -rl "board.application.helpers" tests` and `grep -rlw <Fake> tests` show no user outside the files below:

- delete `tests/modules/board/application/helpers.py`;
- delete `tests/fakes/fake_card_repo.py`, `fake_comment_repo.py`, `fake_document_repo.py`, `fake_issue_repo.py`,
  `fake_ref_repo.py`, `fake_tag_repo.py`, `fake_board_loader.py`, `fake_current_project.py`,
  `fake_document_backups.py`, `fake_source_files.py`, `fake_snapshot_file.py`;
- `tests/architecture/test_fakes_are_edges.py`: `LEGACY_BOARD = ()`, kept in `_LEGACY_TUPLES`.
  `LEGACY_MOCKS` keeps `"DocumentBackups"` (`tests/modules/projects/` still mocks it).
- The docs that use `FakeDocumentRepo` as a naming example (section 3) are not edited: they illustrate the naming rule,
  not a file, and the profile is edited only in plan Task 1.

## 5. Error paths

- A given the real stores refuse fails inside `wired(...)` with the store's error. None is expected.
- A leftover `files`, `current` or `refusal` keyword raises `TypeError` from `wired`, so a missed key shows at once.
- A path outside the sandbox (a leftover `/r/...` or `/elsewhere/...` as a `sources` key or a folder) fails with
  `PermissionError` or `OSError`; section 4.2 removes every such path. The sandbox is empty before every test
  (`conftest.py`).
- The refusals the file covers, each over the real service and each seen reaching its own path: `Unreadable` (no file),
  `Corrupt` (unknown format, repeated id, repeated stem, repeated path, malformed record, each before a non-empty
  target where the id says so), `Inconsistent` (the store refuses the load; the backups and the replaced project's
  rows come back), `Owned`, `Repeated`, `Occupied` (not agreed, agreed to another project only, one of two targets
  agreed), `Held`, `Rootless`.
- A deleted fake still imported anywhere fails collection; the fakes guard
  (`test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`) fails if a fake file is left behind with
  `LEGACY_BOARD` empty, or if `LEGACY_BOARD` still names a deleted fake.

## 6. Tests that prove it

Every test of the file is an integration test of `tests/modules/board/application/` (tier: integration: it drives the
real `BoardController` from `bootstrap/` over real SQLite and real disk in the sandbox, per design 5 and `AGENTS.md`).
No test function and no row is added. `wired.py`'s `folders` is proven by the three tests that use it: each answers
`Rootless` without its folders (checked by hand, step 2).

1. The 47 ids pass over real code: `uv run pytest -q --durations=10
   tests/modules/board/application/test_import_board.py`.
2. Recipe step 4, by hand and not committed: flip one row or test per `Result` variant and read the failure, which must
   show the real outcome the id names; then restore it. Variants: `Imported` (the empty current project; a new
   project from `FRESH`; a replaced recorded id), `Unreadable`, `Corrupt`, `Inconsistent`, `Owned`, `Repeated`,
   `Occupied`, `Held`, `Rootless`; plus one assertion of each standalone test. In addition:
   - each of the three refusal cases, run once with `GHOST_NOTE` removed, answers `Imported`: the refusal rests on
     the ghost comment, not on an earlier precheck (Review Focus 2);
   - each test given `folders`, run once without them, answers `Rootless`;
   - the spy test, with the wrapper counting, sees `len(loads) == 1` fail when expected as `0`.
   A row that still passes flipped does not reach its path; its `given` is fixed.
3. `uv run pytest -q tests/modules/board`: every board file passes after the deletions.
4. `uv run pytest -q tests/architecture`: the fakes guard (`LEGACY_BOARD` empty, no board fake file left) and the map
   rows.

## 7. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q tests/modules/board/application/test_import_board.py > /tmp/before.txt`;
  after, the same into `/tmp/after.txt`, then `diff`. Expected: empty.
- `--durations=10`: no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): import_board run the real code`, a body naming the `folders` keyword added
  to `wired.py`, the `files` given written through `sources`, the removed `current` keys, the ghost comment that
  replaces `refusal`, the comment order now the store's, the deleted `helpers.py` and eleven fakes, `LEGACY_BOARD`
  emptied, `Dropped: none` (or the dropped ids), and the `Plan-Hash` trailer.

## 8. Decisions

- **D1.** `files` is written through the existing `sources` keyword with a private `_json` helper, rather than a new
  `files` keyword: `sources` already writes bytes to any sandbox path, and the plan's keyword list is overruled by the
  code (card rule "the code wins").
- **D2.** `current` is not reproduced: the real `CurrentProject` answers by `cwd`. `current=None` becomes a cwd
  outside every root (`FRESH`); `current=AWAY` becomes the command's cwd `AWAY_ROOT`.
- **D3.** `refusal` is rebuilt, not dropped: a comment on a ghost entity is a snapshot the real loader refuses with the
  same message, so the three cases keep their ids and gain a real rollback.
- **D4.** The comment read keeps a tuple, with the expectation in the store's order, rather than a set: the order is
  the store's contract (`created_at`, then rowid), and a set would hide a duplicate.
- **D5.** The spy test stays: wrapping a real method to count calls fakes no code, and no guard forbids it. If the
  reviewer judges it a fake of own code, it is dropped as
  `Dropped: test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are: fake-only` and the
  link assertion it carries is already covered by `test_links_are_rebuilt_after_the_load_against_the_whole_import`.
- **D6.** `folders` goes into `wired.py` (plan keyword list) rather than a local `mkdir`, so the given stays a keyword
  of `wired` as in every other board file.
- **D7.** If `--collect-only` disagrees with the counts in section 1, the collected ids win.

## 9. Out of scope

- Every other board test file (already on `wired.py`), `tests/modules/board/builders.py`, `tests/fakes/edges.py`,
  `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py` (deleted by RC.77).
- `LEGACY_MOCKS`, and every other module's `LEGACY_*` tuple and fakes.
- The docs and the profile that use `FakeDocumentRepo` as a naming example.
- Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.
- Any change in `unlit/`, unless a real-code test finds a bug (then fixed with a test and, if it deviates from `am`,
  written up in `docs/project/engine-deviations.md`). None is expected: the trial passed all 47 ids.
- `docs/project/engine-test-map/`: no row names this file.

---

# RC.19 tests(board): import_board run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_import_board.py` drives the real `BoardController.load` over `wired(...)`, with real SQLite and real disk in the sandbox, every one of its 47 ids kept; then `helpers.py`, the eleven board fakes and the `LEGACY_BOARD` entries are deleted.

**Architecture:** `wired.py` gains one keyword, `folders`. The test file swaps its `helpers` import and its `builders` roots for `wired.py`, writes each snapshot as JSON bytes through `sources`, moves every path under the sandbox, replaces `current` by the command's cwd, replaces the fake `refusal` by a comment on a ghost entity that the real loader refuses with `FOREIGN KEY constraint failed`, and turns each read of a fake into a real read (`board.app.ports.board.<repo>`, the backups folder under `DATA`). With no user left, the rig and fakes go. No file in `unlit/` changes.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-19-tests-board-fda9df06.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (a port of `App.ports`, or disk).
- Tests run real code and fake only the edges; disk and SQLite are real in the sandbox; no fake is added for own code, disk or SQLite.
- Every root and every path of a row is under `SANDBOX`.
- Test code imports only from `tests/modules/board/`, `tests/fakes/` and `bootstrap/` (and the module's own layers).
- `builders.py`, `tests/fakes/edges.py`, `tests/architecture/test_rules.py`, `LEGACY_MOCKS` and everything under `unlit/` stay unchanged. The docs and the profile that use `FakeDocumentRepo` as a naming example are not edited.
- Never loosen the profile, a guard, a gate or an existing test. No wall clock in a test.
- Any test over 1 s in `--durations=10` is fixed or named in the report.
- Line length limit (ruff): 140.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. **A refusal that rests on an earlier precheck, not on the store**: the three refusal cases must answer `Inconsistent` because SQLite refuses the ghost comment, not because some precheck refused the snapshot first. Pinned by Step 6a: with `GHOST_NOTE` removed, each answers `Imported` (verified while writing this plan: all three do).
2. **`folders` that the tests do not actually need**: if the three cross-entry tests passed without `folders`, the keyword proves nothing. Pinned by Step 6b: without `folders` they answer `Rootless` (verified: all four ids fail with `Rootless`).
3. **A leftover path outside the sandbox** (`/r/...`, `/elsewhere/...`, a relative `s.json`): the import would read or register a real path on the host. Pinned by the expectations of Step 2 (`str(FRESH)`, `str(AWAY_ROOT)`, `SOURCE_ROOT`, `Unreadable(str(FILE), ...)`), which fail if any path is not the sandbox path, and by the grep of Step 3.
4. **A refused replacement that leaves the old project half-wiped**: `test_a_refused_replacement_keeps_every_old_entity_and_puts_every_backup_back` now reads `C3` and `D1` from real SQLite after a real rollback, and the backups from disk. Pinned by that test in Step 4 and its flip in Step 6c.
5. **Comment order the store does not promise**: the comment read is a tuple in the store's order (`created_at`, then rowid): `M1` (`OLD`) before `M2` (`LATER`). A set would hide a duplicate; the fake's insertion order would fail. Pinned by `test_every_record_is_stored_as_the_snapshot_holds_it_a_blocked_child_as_todo` in Step 4.

## File Structure

- Modify: `tests/modules/board/application/wired.py` — new keyword `folders: Iterable[Path] = ()`, made after `links` and before `backups`; one docstring clause.
- Modify: `tests/modules/board/application/test_import_board.py` — whole file replaced by the text of Step 2 (same tests, same names, same ids).
- Modify: `tests/architecture/test_fakes_are_edges.py` — `LEGACY_BOARD = ()`, kept in `_LEGACY_TUPLES`.
- Delete: `tests/modules/board/application/helpers.py`; `tests/fakes/fake_card_repo.py`, `fake_comment_repo.py`, `fake_document_repo.py`, `fake_issue_repo.py`, `fake_ref_repo.py`, `fake_tag_repo.py`, `fake_board_loader.py`, `fake_current_project.py`, `fake_document_backups.py`, `fake_source_files.py`, `fake_snapshot_file.py`.

---

### Task 1: `test_import_board.py` on `wired.py`, the old rig deleted

One task, one commit (spec section 7). The tests already exist and pass on the fake rig; the RED of this card is the file over the new rig before `wired.py` has `folders` (Step 3), and the by-hand flips of Step 6 (recipe step 4).

**Files:**
- Modify: `tests/modules/board/application/wired.py:55-56` (signature), `:69-71` (docstring), `:101-104` (body)
- Modify: `tests/modules/board/application/test_import_board.py` (whole file)
- Modify: `tests/architecture/test_fakes_are_edges.py:63-75`
- Delete: the twelve files listed under File Structure

**Interfaces:**
- Consumes (from `tests/modules/board/application/wired.py`): `ROOT: Path` (`REPO / "home"`), `AWAY_ROOT: Path` (`REPO / "away"`), `HOME_RECORD`, `AWAY_RECORD` (`ProjectRecord`s rooted at those), `Wired(board: BoardController, app: App)`, `wired(**given) -> Wired`, `controller(**given) -> BoardController`. Keywords used: `cards`, `issues`, `documents`, `comments`, `edges`, `refs`, `sources: Mapping[Path, bytes]`, `backups: Mapping[str, bytes]`, and the new `folders`. An unknown keyword (`files`, `current`, `refusal`) raises `TypeError`.
- Consumes (from `tests/fakes/edges.py`): `SANDBOX: Path`, `DATA: Path` (backups are files `DATA / "unlit" / "docs" / <document id>.*`), `REPO: Path` (`SANDBOX / "repo"`, made by nothing).
- Consumes (real ports on `board.app.ports.board`, a `BoardPorts`): `cards.get(id) -> Card | None`, `cards.owner(id) -> Owner | None`, `cards.graph() -> Mapping[str, Node]` (`Node.blocked_by`), `issues.get(id) -> Issue | None`, `documents.get(id) -> Document | None`, `comments.in_project(project_id) -> tuple[Comment, ...]` (ordered by `created_at`, then rowid), `tags.in_project(project_id) -> tuple[EntityTag, ...]` (`EntityTag.entity_id`, `.tag`), `refs.outgoing_in(project_id) -> Mapping[str, tuple[Reference, ...]]` (`Reference.id`, `.origin`), `current.registered() -> tuple[ProjectRecord, ...]` (ordered by `created_at`, then rowid).
- Produces: `wired(..., folders: Iterable[Path] = (), ...)`: each path made a folder with its missing parents, an existing one accepted. In the test file, private helpers only: `_json(snapshot: object) -> dict[Path, bytes]`, `_backups() -> dict[str, bytes]`, `_stored_rows(board: Wired) -> set[tuple[str, str, str]]`.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_import_board.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `47 tests collected in ...`. If the count differs, the collected ids win (spec D7).

- [ ] **Step 2: Replace `test_import_board.py` with its real-code text**

Overwrite `tests/modules/board/application/test_import_board.py` with exactly this text (every test keeps its name, its parameters and its ids; what changed is listed in the commit body of Step 9):

```python
"""Use case: import a one-project snapshot into the current project, or into the working directory registered as a new
project when it is in none, everything checked before anything is written and the links rebuilt after."""
import json
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO, SANDBOX
from tests.modules.board.application.wired import AWAY_RECORD, AWAY_ROOT, HOME_RECORD, ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    C2_ID,
    C3_ID,
    D1_ID,
    D2_ID,
    D3_ID,
    GHOST,
    HOME,
    I1_ID,
    I2_ID,
    K1_ID,
    LATER,
    M1_ID,
    M2_ID,
    NOW,
    OLD,
    a_card,
    a_comment,
    a_doc,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Card,
    Comment,
    Corrupt,
    Held,
    ImportBoard,
    Imported,
    ImportedProject,
    ImportReport,
    Inconsistent,
    Issue,
    Occupied,
    Owned,
    Owner,
    ProjectRecord,
    Removed,
    Repeated,
    Replacement,
    Rootless,
    Unreadable,
)

FILE = SANDBOX / "s.json"
FRESH = REPO / "fresh"
SOURCE_ROOT = str(REPO / "source")
OTHER_ROOT = str(REPO / "other")
SOURCE_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
SOURCE = {"id": SOURCE_ID, "name": "source", "root_path": SOURCE_ROOT, "created_at": LATER}
OTHER_ID = "5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f"
OTHER = {"id": OTHER_ID, "name": "other", "root_path": OTHER_ROOT, "created_at": OLD}
SOURCE_RECORD = ProjectRecord(SOURCE_ID, "source", SOURCE_ROOT, LATER)
OTHER_RECORD = ProjectRecord(OTHER_ID, "other", OTHER_ROOT, OLD)
BOTH = ImportBoard(ROOT, FILE, (HOME.id, AWAY.id))
ZERO = Removed(0, 0, 0, 0)
UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"


def _node(card_id: str, children=(), title: str = "t", status: str = "todo", blocked_by=(), description: str | None = None) -> dict:
    return {"id": card_id, "title": title, "description": description, "status": status, "blocked_by": list(blocked_by),
            "created_at": OLD, "updated_at": LATER, "children": list(children)}


def _issue(issue_id: str = I1_ID, **more) -> dict:
    return {"id": issue_id, "title": "Bug", "body": None, "status": "open", "close_reason": None, "created_at": OLD,
            "updated_at": LATER, **more}


def _document(document_id: str = D1_ID, source_path: str = "docs/notes.md", content: str | None = "# Notes\n", **more) -> dict:
    return {"id": document_id, "title": "Notes", "source_path": source_path, "content": content, "content_hash": "stale",
            "created_at": OLD, "updated_at": LATER, **more}


def _comment(comment_id: str = M1_ID, entity_id: str = C1_ID, body: str = "a note", created_at: str = OLD) -> dict:
    return {"id": comment_id, "entity_id": entity_id, "author": "claude", "body": body, "created_at": created_at}


def _entry(project: dict = SOURCE, cards=(), issues=(), documents=(), comments=(), tags=(), refs=()) -> dict:
    return {"project": dict(project), "cards": list(cards), "issues": list(issues), "documents": list(documents),
            "comments": list(comments), "tags": list(tags), "refs": list(refs)}


def _v2(*entries: dict) -> dict:
    return {"brd_export": 2, "projects": list(entries)}


def _json(snapshot: object) -> dict[Path, bytes]:
    return {FILE: json.dumps(snapshot).encode()}


def _given(entry: dict, **more) -> dict:
    return {"sources": _json(_v2(entry)), **more}


def _report(project: ProjectRecord, registered: bool, cards: int = 0, issues: int = 0, documents: int = 0, comments: int = 0,
            not_found: int = 0, removed: Removed = ZERO) -> ImportReport:
    imported = cards + issues + documents
    line = ImportedProject(project, registered, imported, cards, issues, documents, comments, removed)
    return ImportReport(imported, cards, issues, documents, comments, (line,), not_found)


def _load(entry: dict, when: ImportBoard = ImportBoard(ROOT, FILE), **given):
    board = wired(sources=_json(_v2(entry)), **given)
    return board, board.board.load(when)


def _load_all(entries, when: ImportBoard = ImportBoard(ROOT, FILE), **given):
    board = wired(sources=_json(_v2(*entries)), **given)
    return board, board.board.load(when)


def _line(project: ProjectRecord, registered: bool, cards: int = 0, removed: Removed = ZERO) -> ImportedProject:
    return ImportedProject(project, registered, cards, cards, 0, 0, 0, removed)


BLOCKED = _entry(cards=[_node(C1_ID, blocked_by=[C2_ID])], refs=[{"src_id": C1_ID, "dst_id": C2_ID}])
BLOCKER = _entry(project=OTHER, cards=[_node(C2_ID)])
FULL = _entry(cards=[_node(C1_ID, [_node(C2_ID)])], issues=[_issue()], documents=[_document()], comments=[_comment()])
HELD = ((HOME.id, a_card(C3_ID)),)
AGREED = ImportBoard(ROOT, FILE, (HOME.id,))
FULL_ADDED = Removed(2, 1, 1, 1)
GHOST_NOTE = _comment(M2_ID, GHOST)
REFUSED = _entry(cards=[_node(C1_ID, [_node(C2_ID)])], issues=[_issue()], documents=[_document()], comments=[_comment(), GHOST_NOTE])


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_given(FULL), ImportBoard(ROOT, FILE), Imported(_report(HOME_RECORD, False, 2, 1, 1, 1)),
                 id="a snapshot lands in the empty current project (brd test_snapshot.py:634)"),
    pytest.param(_given(_entry()), ImportBoard(FRESH, FILE),
                 Imported(_report(ProjectRecord(SOURCE_ID, "source", str(FRESH), LATER), True)),
                 id="from a folder in no project it registers the folder with the recorded id (brd test_snapshot.py:499)"),
    pytest.param(_given(_entry(project={**SOURCE, "id": HOME.id})), ImportBoard(FRESH, FILE),
                 Imported(_report(ProjectRecord(str(AN_ID), "source", str(FRESH), LATER), True)),
                 id="a recorded id already registered is replaced by a fresh one (brd test_snapshot.py:520)"),
    pytest.param({}, ImportBoard(ROOT, FILE), Unreadable(str(FILE), f"[Errno 2] No such file or directory: '{FILE}'"),
                 id="a missing file is unreadable (brd test_cli.py:724)"),
    pytest.param({"sources": _json({"hello": 1})}, ImportBoard(ROOT, FILE), Corrupt(UNKNOWN),
                 id="an unknown format is corrupt (brd test_snapshot.py:148)"),
    pytest.param(_given(_entry(cards=[_node(C1_ID), _node(C1_ID)])), ImportBoard(ROOT, FILE), Corrupt("snapshot contains duplicate ids"),
                 id="a repeated entity id is corrupt"),
    pytest.param(_given(REFUSED), ImportBoard(ROOT, FILE),
                 Inconsistent("FOREIGN KEY constraint failed"), id="a load the store refuses is inconsistent (brd test_snapshot.py:158)"),
    pytest.param(_given(_entry(cards=[_node(C3_ID)]), cards=((AWAY.id, a_card(C3_ID)),)), ImportBoard(ROOT, FILE), Owned(C3_ID, AWAY),
                 id="an entity id another project owns (brd test_snapshot.py:610)"),
    pytest.param(_given(FULL, cards=((AWAY.id, a_card(C3_ID)),), comments=(a_comment(M1_ID, C3_ID),)), ImportBoard(ROOT, FILE),
                 Repeated(M1_ID, AWAY), id="a comment id stored on another project's entity"),
    pytest.param(_given(FULL, cards=HELD, comments=(a_comment(M2_ID, C3_ID),)), ImportBoard(ROOT, FILE),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 1), FULL_ADDED),)),
                 id="a current project holding a card and a comment on it, not agreed (brd test_snapshot.py:923, brd test_cli.py:712)"),
    pytest.param(_given(_entry(cards=[_node(C1_ID)]), cards=((HOME.id, a_card(C1_ID)),)), ImportBoard(ROOT, FILE),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 0), Removed(1, 0, 0, 0)),)),
                 id="an id the current project owns itself is no clash: the project is not empty"),
    pytest.param(_given(FULL, cards=HELD), ImportBoard(ROOT, FILE, (AWAY.id,)),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 0), FULL_ADDED),)),
                 id="agreeing to another project only is no agreement"),
    pytest.param(_given(_entry(cards=[_node(C1_ID), _node(C1_ID)]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot contains duplicate ids"),
                 id="repeated ids are answered before a non-empty target (brd test_snapshot.py:1007)"),
    pytest.param(_given(_entry(documents=[_document(), _document(D2_ID, "other/NOTES.md")]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot has two documents with stem NOTES"),
                 id="a repeated document stem is answered before a non-empty target (brd test_snapshot.py:1089)"),
    pytest.param(_given(_entry(documents=[_document(), _document(D2_ID)]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot has two documents with path docs/notes.md"),
                 id="a repeated document path is answered before a non-empty target (brd test_snapshot.py:1089)"),
    pytest.param(_given(_entry(cards=[_node(C2_ID)]), cards=(*HELD, (AWAY.id, a_card(C2_ID)))), ImportBoard(ROOT, FILE),
                 Owned(C2_ID, AWAY), id="an id another project owns is answered before a non-empty target"),
    pytest.param(_given(_entry(cards=[{"id": C1_ID}]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("malformed snapshot: KeyError: 'title'"), id="a malformed snapshot is answered before a non-empty target"),
    pytest.param({"sources": _json(_v2(_entry(project={**SOURCE, "root_path": str(AWAY_ROOT)}), _entry(project=OTHER)))},
                 ImportBoard(ROOT, FILE), Held(ProjectRecord(SOURCE_ID, "source", str(AWAY_ROOT), LATER), AWAY_RECORD),
                 id="a recorded root another project holds (brd test_snapshot.py:793)"),
    pytest.param({"sources": _json(_v2(_entry(), _entry(project=OTHER)))}, ImportBoard(ROOT, FILE), Rootless((SOURCE_RECORD, OTHER_RECORD)),
                 id="recorded roots with no folder (brd test_snapshot.py:743)"),
])
def test_import_board(given, when, then):
    assert controller(**given).load(when) == then


def test_a_project_the_import_registers_is_stored_as_the_report_names_it():
    board, result = _load(_entry(), ImportBoard(FRESH, FILE))
    record = ProjectRecord(SOURCE_ID, "source", str(FRESH), LATER)
    assert (board.app.ports.board.current.registered(), result.report.projects[0].project) == ((HOME_RECORD, AWAY_RECORD, record), record)


def test_from_a_subfolder_the_entry_lands_in_the_current_project_its_recorded_root_ignored():
    board, result = _load(_entry(cards=[_node(C1_ID)]), ImportBoard(ROOT / "src" / "deep", FILE))
    ports = board.app.ports.board
    assert (result, ports.current.registered(), ports.cards.owner(C1_ID)) == (
        Imported(_report(HOME_RECORD, False, 1)), (HOME_RECORD, AWAY_RECORD), HOME)


def test_every_record_is_stored_as_the_snapshot_holds_it_a_blocked_child_as_todo():
    child = _node(C2_ID, title="Child", status="blocked", blocked_by=[I1_ID], description="d")
    entry = _entry(cards=[_node(C1_ID, [child], title="Parent")],
                   issues=[_issue(body="b", status="closed", close_reason="wontfix")],
                   comments=[_comment(M2_ID, C1_ID, "second", LATER), _comment(M1_ID, I1_ID, "first")],
                   tags=[{"entity_id": I1_ID, "tag": "#Odd"}],
                   refs=[{"src_id": C1_ID, "dst_id": I1_ID, "origin": "explicit"}, {"src_id": C2_ID, "dst_id": GHOST, "origin": "link"}])
    board, _ = _load(entry)
    ports = board.app.ports.board
    assert (ports.cards.get(C1_ID), ports.cards.get(C2_ID), ports.cards.graph()[C2_ID].blocked_by, ports.issues.get(I1_ID)) == (
        Card(C1_ID, "Parent", None, "todo", None, OLD, LATER), Card(C2_ID, "Child", "d", "todo", C1_ID, OLD, LATER), (I1_ID,),
        Issue(I1_ID, "Bug", "b", "closed", "wontfix", OLD, LATER))
    stored = _stored_rows(board)
    assert (ports.comments.in_project(HOME.id), {(row.entity_id, row.tag) for row in ports.tags.in_project(HOME.id)},
            {row for row in stored if row[2] == "explicit"}, (C2_ID, GHOST, "link") in stored) == (
        (Comment(M1_ID, I1_ID, "claude", "first", OLD), Comment(M2_ID, C1_ID, "claude", "second", LATER)), {(I1_ID, "#Odd")},
        {(C1_ID, I1_ID, "explicit")}, False)


def test_each_documents_content_becomes_its_backup():
    _load(_entry(documents=[_document()]))
    assert _backups() == {D1_ID: b"# Notes\n"}


def test_a_refused_load_puts_an_earlier_backup_back_byte_for_byte_and_removes_a_new_one():
    entry = _entry(documents=[_document(), _document(D2_ID, "docs/other.md", "# Other\n")], comments=[GHOST_NOTE])
    _, result = _load(entry, backups={D1_ID: b"old \xff"})
    assert (result, _backups()) == (Inconsistent("FOREIGN KEY constraint failed"), {D1_ID: b"old \xff"})


def test_a_document_without_content_leaves_an_existing_backup_alone_and_keeps_its_hash():
    board, _ = _load(_entry(documents=[_document(content=None, content_hash="abc")]), backups={D1_ID: b"kept"})
    assert (_backups(), board.app.ports.board.documents.get(D1_ID).content_hash) == ({D1_ID: b"kept"}, "abc")


def test_a_blocker_stored_in_another_project_is_found():
    _, result = _load(_entry(cards=[_node(C1_ID, blocked_by=[C3_ID])]), cards=((AWAY.id, a_card(C3_ID)),))
    assert result.report.not_found_edges == 0


def test_a_ghost_blocker_and_a_ghost_explicit_ref_are_stored_and_counted_a_link_ref_is_not():
    entry = _entry(cards=[_node(C1_ID, blocked_by=[GHOST])],
                   refs=[{"src_id": C1_ID, "dst_id": GHOST}, {"src_id": C1_ID, "dst_id": M2_ID, "origin": "link"}])
    board, result = _load(entry)
    assert (result.report.not_found_edges, board.app.ports.board.cards.graph()[C1_ID].blocked_by,
            (C1_ID, GHOST, "explicit") in _stored_rows(board)) == (2, (GHOST,), True)


def test_links_are_rebuilt_after_the_load_against_the_whole_import():
    entry = _entry(cards=[_node(C1_ID, description="see [[notes]]")], issues=[_issue()], documents=[_document()],
                   comments=[_comment(M1_ID, C1_ID, f"about [[{I1_ID}]]")])
    board, _ = _load(entry)
    assert {row for row in _stored_rows(board) if row[2] == "link"} == {(C1_ID, D1_ID, "link"), (C1_ID, I1_ID, "link")}


def test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are(monkeypatch):
    entry = _entry(cards=[_node(C1_ID, description="see [[notes]]"), _node(C2_ID), _node(C3_ID)], issues=[_issue()],
                   documents=[_document()], comments=[_comment(M1_ID, C1_ID, f"about [[{I1_ID}]]")])
    board = wired(sources=_json(_v2(entry)))
    cards = board.app.ports.board.cards
    loads = []
    graph = cards.graph
    monkeypatch.setattr(cards, "graph", lambda: loads.append(1) or graph())
    board.board.load(ImportBoard(ROOT, FILE))
    assert len(loads) == 1
    assert {row for row in _stored_rows(board) if row[2] == "link"} == {(C1_ID, D1_ID, "link"), (C1_ID, I1_ID, "link")}


@pytest.mark.parametrize("snapshot", [
    pytest.param({"brd_export": 1, "cards": [_node(C1_ID)]}, id="format 1 (brd test_snapshot.py:538)"),
    pytest.param([_node(C1_ID)], id="a bare tree list (brd test_snapshot.py:125)"),
    pytest.param({"ok": True, "data": [_node(C1_ID)]}, id="a tree envelope (brd test_cli.py:685)"),
])
def test_a_snapshot_recording_no_project_registers_the_working_directory_under_its_name(snapshot):
    board = wired(sources=_json(snapshot))
    result = board.board.load(ImportBoard(FRESH, FILE))
    record = ProjectRecord(str(AN_ID), "fresh", str(FRESH), NOW.isoformat())
    ports = board.app.ports.board
    assert (result, ports.current.registered(), ports.cards.owner(C1_ID)) == (
        Imported(_report(record, True, 1)), (HOME_RECORD, AWAY_RECORD, record), Owner(str(AN_ID), "fresh"))


def test_a_snapshot_recording_no_project_lands_in_the_current_project():
    board = wired(sources=_json({"brd_export": 1, "cards": [_node(C1_ID)]}))
    ports = board.app.ports.board
    assert (board.board.load(ImportBoard(ROOT, FILE)), ports.cards.owner(C1_ID), ports.current.registered()) == (
        Imported(_report(HOME_RECORD, False, 1)), HOME, (HOME_RECORD, AWAY_RECORD))


def test_an_envelope_around_format_2_is_unwrapped():
    board = wired(sources=_json({"ok": True, "data": _v2(_entry(cards=[_node(C1_ID)]))}))
    assert board.board.load(ImportBoard(ROOT, FILE)) == Imported(_report(HOME_RECORD, False, 1))


def test_an_agreed_replacement_removes_the_old_contents_and_keeps_the_registry_record():
    entry = _entry(project={**SOURCE, "name": "renamed"}, cards=[_node(C1_ID)])
    board, result = _load(entry, AGREED, cards=HELD, issues=((HOME.id, an_issue_value(I2_ID)),), comments=(a_comment(M2_ID, C3_ID),))
    ports = board.app.ports.board
    assert (result, ports.cards.get(C3_ID), ports.issues.get(I2_ID), I2_ID in ports.cards.graph(), ports.comments.in_project(HOME.id),
            ports.cards.owner(C1_ID), ports.current.registered()) == (
        Imported(_report(HOME_RECORD, False, 1, removed=Removed(1, 1, 0, 1))), None, None, False, (), HOME, (HOME_RECORD, AWAY_RECORD))


@pytest.mark.parametrize("given, then", [
    pytest.param({"cards": (*HELD, (AWAY.id, a_card(C2_ID)))}, Owned(C2_ID, AWAY),
                 id="an entity of a project not replaced (brd test_snapshot.py:1052)"),
    pytest.param({"cards": (*HELD, (AWAY.id, a_card(K1_ID))), "comments": (a_comment(M1_ID, K1_ID),)}, Repeated(M1_ID, AWAY),
                 id="a comment of a project not replaced (brd test_snapshot.py:1052)"),
])
def test_with_the_target_agreed_what_another_project_owns_is_still_refused_and_nothing_is_written(given, then):
    board, result = _load(FULL, AGREED, **given)
    cards = board.app.ports.board.cards
    assert (result, cards.get(C3_ID), cards.get(C1_ID), _backups()) == (then, a_card(C3_ID), None, {})


def test_after_an_agreed_replacement_old_backups_go_new_content_stays_and_other_projects_keep_theirs():
    entry = _entry(documents=[_document(D2_ID, "docs/two.md", "# Two\n")])
    held = ((HOME.id, a_doc(D1_ID)), (HOME.id, a_doc(D2_ID, "docs/old-two.md")), (AWAY.id, a_doc(D3_ID, "docs/away.md")))
    board, _ = _load(entry, AGREED, documents=held, backups={D1_ID: b"one", D2_ID: b"old two", D3_ID: b"away"})
    assert (_backups(), board.app.ports.board.documents.get(D1_ID)) == ({D2_ID: b"# Two\n", D3_ID: b"away"}, None)


def test_a_replacement_bringing_a_document_back_without_content_discards_its_old_backup():
    board, _ = _load(_entry(documents=[_document(content=None, content_hash="abc")]), AGREED, documents=((HOME.id, a_doc(D1_ID)),),
                     backups={D1_ID: b"old"})
    assert (_backups(), board.app.ports.board.documents.get(D1_ID).content_hash) == ({}, "abc")


def test_a_refused_replacement_keeps_every_old_entity_and_puts_every_backup_back():
    entry = _entry(cards=[_node(C1_ID)], documents=[_document(), _document(D2_ID, "docs/other.md", "# Other\n")], comments=[GHOST_NOTE])
    board, result = _load(entry, AGREED, cards=HELD, documents=((HOME.id, a_doc(D1_ID)),), backups={D1_ID: b"old \xff"})
    ports = board.app.ports.board
    assert (result, ports.cards.get(C3_ID), ports.documents.get(D1_ID), ports.cards.get(C1_ID), _backups()) == (
        Inconsistent("FOREIGN KEY constraint failed"), a_card(C3_ID), a_doc(D1_ID), None, {D1_ID: b"old \xff"})


def test_another_projects_blocker_and_reference_into_a_replaced_project_survive_it():
    board, result = _load(_entry(cards=[_node(C1_ID)]), AGREED, cards=(*HELD, (AWAY.id, a_card(C2_ID))), edges=((C2_ID, C3_ID),),
                          refs=((C2_ID, C3_ID, "explicit"),))
    cards = board.app.ports.board.cards
    assert (result.report.not_found_edges, cards.get(C3_ID), cards.graph()[C2_ID].blocked_by,
            (C2_ID, C3_ID, "explicit") in _stored_rows(board)) == (0, None, (C3_ID,), True)


def test_entries_are_placed_by_record_the_working_directory_ignored():
    by_id = _entry(project={**SOURCE, "id": HOME.id, "name": "renamed", "root_path": "/x"})
    board, result = _load_all([by_id, _entry(cards=[_node(C1_ID)])], ImportBoard(AWAY_ROOT, FILE), folders=(REPO / "source",))
    ports = board.app.ports.board
    assert (result, ports.current.registered(), ports.cards.owner(C1_ID)) == (
        Imported(ImportReport(1, 1, 0, 0, 0, (_line(HOME_RECORD, False), _line(SOURCE_RECORD, True, 1)), 0)),
        (HOME_RECORD, AWAY_RECORD, SOURCE_RECORD), Owner(SOURCE_ID, "source"))


def test_ids_may_move_between_two_agreed_replacements():
    entries = [_entry(project={**SOURCE, "id": HOME.id, "root_path": "/x/a"}, cards=[_node(C2_ID)]),
               _entry(project={**SOURCE, "id": AWAY.id, "root_path": "/x/b"}, cards=[_node(C1_ID)])]
    board, result = _load_all(entries, BOTH, cards=((HOME.id, a_card(C1_ID)), (AWAY.id, a_card(C2_ID))))
    one = Removed(1, 0, 0, 0)
    cards = board.app.ports.board.cards
    assert (result, cards.owner(C2_ID), cards.owner(C1_ID)) == (
        Imported(ImportReport(2, 2, 0, 0, 0, (_line(HOME_RECORD, False, 1, one), _line(AWAY_RECORD, False, 1, one)), 0)), HOME, AWAY)


def test_agreeing_to_one_of_two_non_empty_targets_replaces_neither():
    entries = [_entry(project={**SOURCE, "id": HOME.id, "root_path": "/x/a"}),
               _entry(project={**SOURCE, "id": AWAY.id, "root_path": "/x/b"})]
    board, result = _load_all(entries, AGREED, cards=((HOME.id, a_card(C1_ID)), (AWAY.id, a_card(C2_ID))))
    one = Removed(1, 0, 0, 0)
    cards = board.app.ports.board.cards
    assert (result, cards.get(C1_ID), cards.get(C2_ID)) == (
        Occupied((Replacement(HOME_RECORD, one, ZERO), Replacement(AWAY_RECORD, one, ZERO))), a_card(C1_ID), a_card(C2_ID))


@pytest.mark.parametrize("entries", [pytest.param([BLOCKED, BLOCKER], id="the blocked entry first (brd test_snapshot.py:843)"),
                                     pytest.param([BLOCKER, BLOCKED], id="the blocked entry last")])
def test_edges_and_references_across_entries_connect_whatever_their_order(entries):
    board, result = _load_all(entries, folders=(REPO / "source", REPO / "other"))
    assert (result.report.not_found_edges, board.app.ports.board.cards.graph()[C1_ID].blocked_by,
            (C1_ID, C2_ID, "explicit") in _stored_rows(board)) == (0, (C2_ID,), True)


def test_links_are_rebuilt_across_entries():
    entries = [_entry(cards=[_node(C1_ID, description=f"see [[{C2_ID}]]")]), _entry(project=OTHER, cards=[_node(C2_ID)])]
    board, _ = _load_all(entries, folders=(REPO / "source", REPO / "other"))
    assert (C1_ID, C2_ID, "link") in _stored_rows(board)


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _stored_rows(board: Wired) -> set[tuple[str, str, str]]:
    refs = board.app.ports.board.refs
    every = {src: made for project_id in (HOME.id, AWAY.id, SOURCE_ID, OTHER_ID) for src, made in refs.outgoing_in(project_id).items()}
    return {(src, ref.id, ref.origin) for src, made in every.items() for ref in made}
```

What changed against the old text, so a reviewer can check it line by line:
- imports: `json`; `DATA, REPO, SANDBOX` from `tests.fakes.edges`; `AWAY_RECORD, AWAY_ROOT, HOME_RECORD, ROOT, Wired, controller, wired` from `wired`; `AWAY_RECORD`, `AWAY_ROOT`, `HOME_RECORD`, `ROOT` removed from the `builders` list.
- constants: `FILE = SANDBOX / "s.json"`, `FRESH = REPO / "fresh"`, `SOURCE_ROOT`, `OTHER_ROOT` under `REPO`; `GHOST_NOTE`, `REFUSED`.
- `_json` new; `_given`, `_load`, `_load_all` and every direct `wired(...)` call pass `sources=_json(...)`.
- every `current=None` removed; `current=AWAY` replaced by `ImportBoard(AWAY_ROOT, FILE)`; `folders` sandbox paths.
- `refusal=` removed: the parametrized row uses `_given(REFUSED)`, the two standalone refusal tests add `comments=[GHOST_NOTE]` to the entry.
- the expectations `"/r/fresh"` → `str(FRESH)`, `"/r/away"` → `str(AWAY_ROOT)`, the `Unreadable` row names `str(FILE)`; the comment tuple is in the store's order (`M1` then `M2`).
- reads: `board.<repo>` → `board.app.ports.board.<repo>` (a local `ports` or `cards` where a test reads more than once); `board.backups.stored` → `_backups()`; `board.comments.stored` → `ports.comments.in_project(HOME.id)`; `board.tags.stored` → a set over `ports.tags.in_project(HOME.id)`; `board.refs.stored` → `_stored_rows(board)`; the spy patches `board.app.ports.board.cards`.

- [ ] **Step 3: Run the file to see it fail on the missing `folders` keyword (RED)**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/board/application/test_import_board.py 2>&1 | tail -8
```
Expected: `4 failed, 43 passed`. The four failures are `test_entries_are_placed_by_record_the_working_directory_ignored`, both ids of `test_edges_and_references_across_entries_connect_whatever_their_order`, and `test_links_are_rebuilt_across_entries`, each with `TypeError: wired() got an unexpected keyword argument 'folders'`.

Then check that no host path is left in the file:
```bash
grep -nE '"/r/|/elsewhere|Path\("s\.json"\)|files=|"files"|current=|refusal=' tests/modules/board/application/test_import_board.py
```
Expected: no output.

- [ ] **Step 4: Add `folders` to `wired.py` (GREEN)**

In `tests/modules/board/application/wired.py`, in the signature of `wired`, replace
```python
    links: Mapping[Path, Path] = _NOTHING,
    backups: Mapping[str, bytes] = _NOTHING,
```
with
```python
    links: Mapping[Path, Path] = _NOTHING,
    folders: Iterable[Path] = (),
    backups: Mapping[str, bytes] = _NOTHING,
```
In the docstring, replace
```python
    missing folders made; each `document_id: bytes` of `backups` stored through the app's document backups.
```
with
```python
    missing folders made; each path of `folders` made a folder, its missing parents made; each `document_id: bytes` of
    `backups` stored through the app's document backups.
```
In the body, replace
```python
    for link, target in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
    for document_id, data in backups.items():
```
with
```python
    for link, target in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    for document_id, data in backups.items():
```
(`Iterable` is already imported from `collections.abc` on line 4.)

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_import_board.py 2>&1 | tail -14
```
Expected: `47 passed`; no call over 1 s (the slowest was about 0.10 s while writing this plan). Name any test over 1 s in the report.

- [ ] **Step 5: Compare the ids**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_import_board.py > /tmp/after.txt
diff <(grep '::' /tmp/before.txt) <(grep '::' /tmp/after.txt) && echo SAME
```
Expected: `SAME` (`Dropped: none`).

- [ ] **Step 6: Flip each outcome by hand and read the real failure (not committed)**

Keep a copy first: `cp tests/modules/board/application/test_import_board.py /tmp/rc19_good.py`. After each flip, run
`timeout 300 uv run pytest -q tests/modules/board/application/test_import_board.py 2>&1 | grep -E "^E  |FAILED|passed|failed"`, read that the failure shows the real outcome the id names, then restore with `cp /tmp/rc19_good.py tests/modules/board/application/test_import_board.py`.

a. The ghost is what the refusal rests on. Run:
```bash
sed -i 's/, comments=\[GHOST_NOTE\])/)/; s/comments=\[_comment(), GHOST_NOTE\])/comments=[_comment()])/' tests/modules/board/application/test_import_board.py
```
Expected: the row "a load the store refuses is inconsistent (brd test_snapshot.py:158)", `test_a_refused_load_puts_an_earlier_backup_back_byte_for_byte_and_removes_a_new_one` and `test_a_refused_replacement_keeps_every_old_entity_and_puts_every_backup_back` fail, each showing `Imported(report=...)` where `Inconsistent(reason='FOREIGN KEY constraint failed')` was expected. Restore.

b. `folders` is what the cross-entry tests need. Run:
```bash
sed -i 's/, folders=(REPO \/ "source", REPO \/ "other"))/)/; s/, ImportBoard(AWAY_ROOT, FILE), folders=(REPO \/ "source",))/, ImportBoard(AWAY_ROOT, FILE))/' tests/modules/board/application/test_import_board.py
```
Expected: the four tests of Step 3 fail: one shows `Rootless(projects=(ProjectRecord(... 'source' ...),))`, the others fail on `'Rootless' object has no attribute 'report'` or an empty `_stored_rows`. Restore.

c. One row or test per `Result` variant: edit its expected value by hand to another variant (for example `then` → `Imported(_report(HOME_RECORD, False))`, or for `Imported` rows `then` → `Corrupt("x")`), run, read the actual value, restore. Do it for:
- `Imported`: the row "a snapshot lands in the empty current project (brd test_snapshot.py:634)"; the row "from a folder in no project it registers the folder with the recorded id (brd test_snapshot.py:499)" (actual root is `str(FRESH)`); the row "a recorded id already registered is replaced by a fresh one (brd test_snapshot.py:520)" (actual id is `AN_ID`).
- `Unreadable`: "a missing file is unreadable (brd test_cli.py:724)" (actual names the sandbox `s.json`).
- `Corrupt`: "an unknown format is corrupt (brd test_snapshot.py:148)", and one "... before a non-empty target" row.
- `Inconsistent`: "a load the store refuses is inconsistent (brd test_snapshot.py:158)".
- `Owned`: "an entity id another project owns (brd test_snapshot.py:610)".
- `Repeated`: "a comment id stored on another project's entity".
- `Occupied`: "a current project holding a card and a comment on it, not agreed (brd test_snapshot.py:923, brd test_cli.py:712)".
- `Held`: "a recorded root another project holds (brd test_snapshot.py:793)" (actual names `str(AWAY_ROOT)`).
- `Rootless`: "recorded roots with no folder (brd test_snapshot.py:743)".
- One assertion of each standalone test (change one expected element; e.g. `{D1_ID: b"old \xff"}` → `{}`).
- The spy test: change `assert len(loads) == 1` to `assert len(loads) == 0`; expected failure `assert 1 == 0`.

A row that still passes flipped does not reach its path: fix its `given`, rerun Step 4. Restore the file after the last flip and confirm `diff /tmp/rc19_good.py tests/modules/board/application/test_import_board.py` prints nothing.

- [ ] **Step 7: Delete the old rig, the eleven fakes and the `LEGACY_BOARD` entries**

First confirm no user is left outside the files to delete:
```bash
grep -rl "board.application.helpers" tests unlit
grep -rlwE "FakeCurrentProject|FakeCardRepo|FakeCommentRepo|FakeDocumentRepo|FakeIssueRepo|FakeRefRepo|FakeTagRepo|FakeBoardLoader|FakeDocumentBackups|FakeSourceFiles|FakeSnapshotFile" tests unlit
```
Expected: the first prints nothing (Step 2 removed the last import); the second prints only `helpers.py`, the eleven `tests/fakes/fake_*.py` files below, and `tests/architecture/test_fakes_are_edges.py`.

Delete:
```bash
git rm -q tests/modules/board/application/helpers.py \
  tests/fakes/fake_card_repo.py tests/fakes/fake_comment_repo.py tests/fakes/fake_document_repo.py \
  tests/fakes/fake_issue_repo.py tests/fakes/fake_ref_repo.py tests/fakes/fake_tag_repo.py \
  tests/fakes/fake_board_loader.py tests/fakes/fake_current_project.py tests/fakes/fake_document_backups.py \
  tests/fakes/fake_source_files.py tests/fakes/fake_snapshot_file.py
```

In `tests/architecture/test_fakes_are_edges.py`, replace
```python
LEGACY_BOARD = (
    "FakeCurrentProject",
    "FakeCardRepo",
    "FakeCommentRepo",
    "FakeDocumentRepo",
    "FakeIssueRepo",
    "FakeRefRepo",
    "FakeTagRepo",
    "FakeBoardLoader",
    "FakeDocumentBackups",
    "FakeSourceFiles",
    "FakeSnapshotFile",
)
```
with
```python
LEGACY_BOARD = ()
```
Leave `LEGACY_BOARD` in `_LEGACY_TUPLES`, and leave `"DocumentBackups"` in `LEGACY_MOCKS` (`tests/modules/projects/` still mocks it).

Rerun the second grep. Expected: only `tests/architecture/test_fakes_are_edges.py`, at its line `pytest.param("class FakeB:\n    a: FakeCardRepo\n", ...)`: a string input of the guard's own test, not a use; it stays.

- [ ] **Step 8: Run the board tests, the architecture tests and the gates**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/board tests/architecture 2>&1 | tail -3
```
Expected: all pass (the fakes guard sees no board fake file and an empty `LEGACY_BOARD`).

Run:
```bash
timeout 900 uv run pytest -q 2>&1 | tail -3; uv run ruff check; uv run xarch check --strict 2>&1 | tail -3; echo "xarch exit $?"
```
Expected: `... passed` with no failure (16056 passed while writing this plan), `All checks passed!`, and `xarch` exiting 0.

- [ ] **Step 9: Commit**

```bash
git add -A tests/modules/board/application/wired.py tests/modules/board/application/test_import_board.py \
  tests/modules/board/application/helpers.py tests/fakes tests/architecture/test_fakes_are_edges.py
git commit -m "$(cat <<'EOF'
tests(board): import_board run the real code

test_import_board drives the real BoardController.load over
wired(...), with real SQLite and real disk in the sandbox.

wired() gains folders: each path made a folder, its missing parents
made. The snapshot file is written through sources as JSON bytes
under SANDBOX, and every root (FRESH, SOURCE, OTHER) is under REPO.
The current keys are removed: current=None becomes a cwd outside
every root, current=AWAY the command's cwd AWAY_ROOT.

refusal is replaced by a comment on a ghost entity, which the real
loader refuses with FOREIGN KEY constraint failed; the refused
replacement is now a real SQLite rollback. The comment read is in
the store's order (created_at, then rowid).

Fake reads become real reads through App.ports.board and the backups
under DATA/unlit/docs.

helpers.py and the eleven board fakes have no user left and are
deleted; LEGACY_BOARD is empty.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the hash the run gives this plan>
EOF
)"
```
The `Plan-Hash` trailer is the one the run records for this plan (see the `docs_commit` commit that added this file:
`git log -1 --format=%B -- docs/superpowers/plans/rc-19-tests-board-fda9df06.md | grep Plan-Hash`). If an id was
dropped, replace `Dropped: none` with the list in the form `<id>: fake-only` or `<id>: moved to <test id>`.

---

## Self-review against the spec

- 4.1 `folders` in `wired.py`, its docstring clause, placed after `links` and before `backups`: Step 4.
- 4.2 imports, `FILE`, `FRESH`, `SOURCE_ROOT`, `OTHER_ROOT`, `_json`, `sources=_json(...)`, `str(FRESH)`, `str(AWAY_ROOT)`, the `Unreadable` row: Step 2, checked by Step 3's grep.
- 4.3 `current` removed, `ImportBoard(AWAY_ROOT, FILE)`, `folders` paths, `GHOST_NOTE`, `REFUSED`, the two refusal tests: Step 2; proven by Step 6a and 6b.
- 4.4 the reads (`ports` locals, `_backups`, `comments.in_project` in the store's order, the tag set, `_stored_rows` over four projects, the spy on `board.app.ports.board.cards`), the helpers after the tests: Step 2.
- 4.5 deletions and `LEGACY_BOARD = ()`, `LEGACY_MOCKS` kept, docs not edited: Step 7.
- 5 error paths: `TypeError` on a leftover keyword (Step 3 shows it for `folders`); every refusal variant flipped in Step 6c.
- 6 tests 1-4: Steps 4, 6, 8.
- 7 checks: Steps 1, 5, 4 (`--durations=10`), 8, 9.
- 8 D5: the spy test stays; if the reviewer judges it a fake of own code, it is dropped as `test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are: fake-only` and named under `Dropped:`.
- The text of Step 2 and Step 4 was run whole while writing this plan: 47 passed, ids identical, ruff clean, full gates green, every flip of 6a and 6b failing as stated; the worktree was then put back to `7d37df0a`.
<!-- task-pipeline: validated -->
