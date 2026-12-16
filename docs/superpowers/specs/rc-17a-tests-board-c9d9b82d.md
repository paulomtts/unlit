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
