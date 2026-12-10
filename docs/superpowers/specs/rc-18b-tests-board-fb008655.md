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
