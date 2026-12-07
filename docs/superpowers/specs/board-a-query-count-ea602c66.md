# Board: a query-count test in place of the scale test

Card `ea602c66`, child of "Board follow-ups" (`e56e0679`).

## 1. Intent

The scale test (`tests/acceptance/test_scale.py`, removed in `0d98964`; its last content is
`git show 0d98964^:tests/acceptance/test_scale.py`) timed `import`, `list`, `tree` and `next` on a
board of 3,001 cards against wall-clock budgets. It failed the per-card gate whenever another run
shared the machine, so it was dropped. What it guarded is still worth guarding: the phase 02
mistake of doing work once per card instead of once per command.

This card replaces it with a test that counts work, not seconds:

- `list`, `tree` and `next` run the **same number of database statements** on a board of 1,000
  cards as on a board of 10;
- a full `import` loads the store's graph **once**, whatever the size of the snapshot.

The answer is the same on an idle machine and a busy one.

**This is not a test-only card.** Two of the claims are false today, so production code changes
for the test to pass. Measured during exploration (flat board, one parent and N-1 children, no
comments or refs), from 10 cards to 1,000:

| Command | 10 cards | 1,000 cards | Cause |
|---|---|---|---|
| `list` | 44 | 4,004 | four reads per card in `CardService._detail` |
| `next` (no `--limit`) | 40 | 4,000 | the same four reads per ready card |
| `next --limit 1` | 8 | 8 | already constant |
| `tree` | 4 | 4 | already constant |
| `import` | 136 | 10,036 | graph loaded 2 times at both sizes; the rest of the per-entity work is out of scope (section 6) |

`unlit/modules/board/application/services/card_service.py`, `_detail` (the last method of the
class), runs `repo.children(card.id)`, `comments.on(card.id)`, `refs.outgoing(card.id)` and
`refs.incoming(card.id)` for every card it describes. `list_cards` and `next_cards` call it once per
card. `graph` and `child_index` are already built once per command.

`ImportService.load` (`application/services/import_service.py`) calls `links.reindex_all`, which
loads the graph (`application/services/link_service.py:37-43`), then loads it again with
`self._cards.graph().keys()` for `import_report`'s `known` ids.

## 2. Inherited constraints

- The gates are `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict`, and
  every card leaves all three green (`CLAUDE.md`, "Gates"; phase 03 design
  `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` §3, lines 54-56).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (`CLAUDE.md`,
  "Rules for every card"; design §3, line 59).
- Never loosen the profile, a guard, a gate or an existing test (`CLAUDE.md`, "Rules for every
  card"). Tightening `test_import_board.py`'s graph-load count from 2 to 1 is allowed: it
  strengthens the test.
- No test asserts on the wall clock (`docs/project/testing.md:311`;
  `tests/architecture/test_no_wall_clock.py`). The new test counts statements; it times nothing.
- The scale lesson of phase 02 is named as a risk control in design §11, line 266. This card
  replaces the time budget that lesson produced for the board with a count; it does not touch the
  engine's own budget, which belongs to milestone 4.
- Tiers follow `docs/project/testing.md:34-46`: an acceptance test builds the app through
  `bootstrap/` and runs commands (lines 41, 87-90); an integration test drives the controller over
  `tests/fakes/`; adapter tests live in `tests/modules/board/adapters/`.
- The `am` deviation rule (`docs/project/engine-deviations.md`) covers the engine. These board
  reads are not engine code, so no deviation section is written.

## 3. Behavior

### 3.1 Output is unchanged

The envelope and exit code of every board command stay byte-for-byte the same, with one
exception for ties (section 3.4). In particular, each `CardDetail` that `list`, `next`, `add`,
`show`, `update`, `block` and `unblock` return still carries:

- `children`: the ids of the cards whose parent is this card, oldest `created_at` first;
- `comments`: the card's comments, `created_at` ascending, then in the order they were stored;
- `refs`: the references the card makes, every `explicit` one before every `link` one, then
  ascending by target id. A target that is no entity keeps `kind` and `title` as `None`. A target
  owned by another project is still described;
- `referenced_by`: the references made to the card **from any project**, `explicit` before `link`,
  then ascending by source id.

### 3.2 `list` and `next` cost the same at every size

For a project of any size, `list` (with or without `--status` and `--parent`) and `next` (with or
without `--limit` and `--parent`) each run a number of database statements that does not depend
on:

- how many cards the project holds, or how many the command returns;
- how many comments, blockers, children, outgoing or incoming refs those cards have.

The four per-card reads become project-wide reads, one each per command, grouped by card in
memory:

| Per-card read today | Replaced by |
|---|---|
| `CardRepo.children(card_id)` | a new `CardRepo` read: every card of the project by parent id, children in the order of section 3.4 |
| `CommentRepo.on(card_id)` | the existing `CommentRepo.in_project(project_id)`, which already has the order of 3.1 |
| `RefRepo.outgoing(card_id)` | a new `RefRepo` read: every reference whose **source** is an entity of the project, each described as `outgoing` describes it, in `outgoing`'s order per source |
| `RefRepo.incoming(card_id)` | a new `RefRepo` read: every reference whose **target** is an entity of the project, sources from any project, each described as `incoming` describes it, in `incoming`'s order per target |

Each new port method gets a contract-only docstring in the style of its neighbours, a fake in
`tests/fakes/` (`xarch` reports a fake that is missing a port method), and adapter tests. The names
are the planner's choice. `children`, `on`, `outgoing` and `incoming` stay: other callers (`show`
via `LinkService`, `add`, `_stored_detail`, comments) still use them.

A single-card path (`add`, `show`, `update`, `block`, `unblock`) may keep its per-card reads, or
use the bulk reads, whichever keeps the code simplest. Only `list` and `next` are bound by the
count.

### 3.3 `tree` stays constant

`tree` is already constant (4 statements at both sizes). The new test pins that, so a later
change cannot add per-card reads to it without failing.

### 3.4 Order of children with equal `created_at`

`children` today orders by `created_at` alone, so cards that share a timestamp come out in an
order SQLite does not define. The bulk read and `children` both order such ties **by id,
ascending**, so `list` and `show` agree for the same card. The `children` docstring in
`application/ports/card_repo.py` says so. Where timestamps differ, nothing changes.

### 3.5 `import` loads the graph once

One `import` (one file, any number of entries, cards, issues, documents and comments) calls
`CardRepo.graph()` exactly once. That one load serves both the relinking of every imported entity
and the report's `known` ids. Relinking writes only `refs` rows, so it never changes the set of
entity ids, which makes sharing the load safe. A straightforward shape: `reindex_all` takes the
graph, or returns the one it loaded, and `load` hands that graph's keys to `import_report`. The
planner chooses the shape, and `reindex_all`'s docstring stays true.

The import report is unchanged.

### 3.6 Error paths

No error path changes. A failing `list`/`next`/`tree`/`import` reports the same error type,
message and exit code as before (unknown card for `--parent`, a card of another project, a folder
with no project, a refused snapshot). Errors raised before the data reads, such as
`required_project` and `_check_in_project`, still come first, so a failing command does no bulk
read.

## 4. Tests

### 4.1 Acceptance: `tests/acceptance/test_query_count.py` (new)

**Tier: acceptance.** The claim is about a whole command through the real wiring and the real
SQLite file, built by `bootstrap/` (`testing.md:41`). Only there does a statement count mean
something: fakes run no SQL. The file imports nothing from `tests/fakes/` or from any other test
file.

**How it counts.** Before the app opens its first connection, the test wraps `sqlite3.connect`
with `monkeypatch` so every new connection gets `set_trace_callback` appending each statement to
a list. `SqliteClient` keeps one connection per thread (`unlit/infra/sql/client.py:22-24`), so the
hook must be in place before the first command. Simplest: build the app inside the test, after
patching, with `build_app(Settings.from_env({"XDG_DATA_HOME": ...}))`, one app per board size in
its own `tmp_path` subfolder. The snapshot file is imported from a fresh folder the test
`monkeypatch.chdir`s into (as the old test did), and the later commands run from that same folder,
which the import registers as the project's. For test 1 the count covers only the command under
test: the list is cleared after the import has run (so connection open, PRAGMAs and migrations are
already behind it), and that command is compared at both sizes. Test 2 counts during the `import`
itself.

**The boards.** A snapshot builder in the style of the old test (`brd_export: 2`, one project,
fixed `OLD` timestamps, ids from a counter). It builds a board of exactly 10 cards and one of
exactly 1,000 cards. Every per-card path has data to read at both sizes: nested cards (a milestone,
stories, tasks), so `children` is non-empty; blockers, so some cards are ready and some blocked;
some `done`; comments on some cards; at least one `explicit` ref in the snapshot's `refs`; and a
description holding a `[[<id>]]` link, so `link` refs and `referenced_by` are non-empty.

**Tests** (names state outcomes; each table uses `pytest.param` with `id`s):

1. `test_a_command_runs_as_many_statements_on_a_thousand_cards_as_on_ten`, parametrized over
   - `pytest.param(["list"], id="list")`
   - `pytest.param(["list", "--status", "todo"], id="list --status")`
   - `pytest.param(["tree"], id="tree")`
   - `pytest.param(["next"], id="next")`

   For each, the number of statements the command runs on the 1,000-card board equals that on the
   10-card board, and both counts are greater than zero, which proves the trace hook saw the
   command. Each run also has exit code 0 and an empty stderr, and the command really saw
   the board: `list` returns 10 and 1,000 cards, `tree` one root, `next` a non-empty list. Without
   that check a broken board would pass by doing nothing. On failure, the message shows both
   counts.
2. `test_an_import_loads_the_graph_once_whatever_its_size`, parametrized over the two sizes with
   `pytest.param(10, id="10 cards")` and `pytest.param(1000, id="1000 cards")`. During `import`,
   exactly one statement is the graph's edge read, the one that starts with
   `SELECT card_id, blocks_on_id FROM blocked_by` (an `ORDER BY` follows, so match the start, not
   the whole text; it is the second statement of `DbCardRepo.graph`, `adapters/db_card_repo.py:112`). This marker is
   unambiguous: `_GRAPH`'s `COALESCE` also appears in the refs reads. The report's `imported`
   equals the board size.

The test does **not** assert a constant total count for `import`: its per-entity work (section 6)
stays linear.

### 4.2 Integration: `tests/modules/board/application/`

**Tier: integration.** These tests drive the controller over `tests/fakes/` and prove the outcome
of the reshaped services: the same `CardDetail`s as before, each with exactly its own data.

3. `test_import_board.py::test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are`:
   change `assert len(loads) == 2` to `== 1`. This tightens the test; nothing else in it changes.
4. `test_list_cards.py` (new test): **listing several cards gives each card exactly its own
   children, comments, refs and referenced_by**. The board has at least two cards with children
   and comments; a ref from one listed card to the other; a ref to an id that is no entity
   (`kind`/`title` `None`); an `explicit` and a `link` ref to the same target (`explicit` first); and
   a ref **from a card of another project** to a listed card (it appears in `referenced_by`).
   Assert the whole `CardDetail` tuple, or each card's four fields, in order.
5. `test_next_cards.py` (new test): the same grouping holds for `next`: two ready cards, each with
   its own comments and refs, and `--limit 1` returns the first with its own data. A test in this
   file that already covers part of this is extended rather than duplicated.

### 4.3 Adapter tests: `tests/modules/board/adapters/`

**Tier: adapter** (`tests/modules/board/adapters/`, against a real SQLite file in `tmp_path` like
their neighbours). Each new port method is a new SQL translation; these tests prove the query
itself: filter, order, and description of the other end.

6. `test_db_card_repo.py`: the new children read returns, for a project, each parent's children
   oldest `created_at` first, ties by id ascending. It leaves out cards of another project and
   parents with no children. Also: `children` orders tied `created_at` by id ascending
   (section 3.4).
7. `test_db_ref_repo.py`: the new outgoing read returns the references whose source is an entity
   of the project, grouped by source, each group in `outgoing`'s order. It describes a target owned
   by another project, keeps a target that is no entity with `kind`/`title` `None`, and leaves out
   references made by another project's entities.
8. `test_db_ref_repo.py`: the new incoming read returns the references whose target is an entity of
   the project, from sources of any project, grouped by target, each group in `incoming`'s order.
   It leaves out references to another project's entities, and references to ids that are no
   entity.

### 4.4 Fakes

The fakes in `tests/fakes/fake_card_repo.py` and `tests/fakes/fake_ref_repo.py` gain the new
methods with the same contract (order and filtering), and the fake `children`, which today sorts by
`created_at` alone, orders ties by id as section 3.4 says, so the integration tests of 4.2 hold for the
fakes as for the adapters. A fake that orders differently from its adapter would let 4.2 pass while
4.1 fails, and the other way round.

## 5. Review focus for the planner

- **Incoming refs cross projects.** Filtering the incoming read on the *source's* project drops refs
  from other projects without any error. The filter is on the listed (target) end.
- **Outgoing targets that are no entity** must survive the bulk read (a `LEFT JOIN`, not a `JOIN`,
  on the target side).
- **`list --parent X`, `list --status S` and `next --parent X`** return a subset. The bulk reads stay
  project-wide, and each returned card looks up only its own group, with an empty tuple when it
  has none.
- **A card with no comments, no refs and no children** gets `()` for each field, never a missing
  key or `None`.
- **The trace hook runs before the first connection.** Installed after it, the hook counts
  nothing, and test 1 passes on every command by reporting 0 = 0. The non-empty-output assertions
  of test 1 do not catch this, so test 1 also asserts that each count is greater than zero.

## 6. Out of scope

- **Import's other per-entity work**: `_require_unowned` (one `owner()` per entity and per
  comment), and `LinkService._relink` (owner, get, `comments.on` and one relink transaction per
  entity). It stays linear. The card asks only for one graph load, and the test asserts nothing
  about import's total count.
- `show`, `add`, `update`, `block`, `unblock`, `export`, issues, documents, comments and tags
  commands: no count is asserted for them.
- Any time budget, the engine's scale risk (design §11, line 266, milestone 4), soak tests.
- Restoring `tests/acceptance/test_scale.py` in any form.
- Indexes or schema migrations. The bulk reads use existing columns; whether to add an index is
  not this card's concern, because the count does not depend on it.
- Sibling work under "Board follow-ups" (`e56e0679`): none exists yet. Anything a later card adds
  there is outside this one.
