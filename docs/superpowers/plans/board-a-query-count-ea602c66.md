# Board: a query-count test in place of the scale test — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `list` and `next` run the same number of SQL statements on a 1,000-card board as on a 10-card board, `tree` stays constant, and one `import` loads the store's graph once, pinned by an acceptance test that counts statements instead of timing them.

**Architecture:** Three new project-wide reads (`CardRepo.children_in`, `RefRepo.outgoing_in`, `RefRepo.incoming_in`) plus the existing `CommentRepo.in_project` replace the four per-card reads `CardService._detail` does for `list` and `next`; the service groups them by card in memory. `LinkService.reindex_all` answers the graph it loaded, and `ImportService.load` reuses its keys for the report. A new acceptance test wraps `sqlite3.connect` with a trace callback and compares statement counts.

**Tech Stack:** Python 3.13, SQLite (`sqlite3`), Typer/Click `CliRunner`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/board-a-query-count-ea602c66.md` (reproduced in full below the header).

## Global Constraints

- Gates, all three green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Never loosen the profile, a guard, a gate or an existing test. Tightening `test_import_board.py`'s graph-load count from 2 to 1 is allowed.
- No test asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`). The new test counts statements; it times nothing.
- `tests/scenario/` is frozen; the pinned `am` checkout is read, never edited.
- The acceptance test file imports nothing from `tests/fakes/` or from any other test file.
- The envelope and exit code of every board command stay byte-for-byte the same, except the order of children with equal `created_at`, which becomes ascending by id.
- No index or schema migration. No deviation section in `docs/project/engine-deviations.md` (board code, not engine code).
- Line length 140 (`ruff.toml`).
- Do not run `pkill`/`killall`; stop a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **Incoming refs cross projects.** A reference from a card of another project to a listed card must appear in that card's `referenced_by`; the bulk incoming read filters on the *target's* project. Pinned by Task 2's `test_incoming_in_...` (an `IA` issue of `AWAY` referencing `C1`) and Task 3's list row (`F1` of `AWAY` referencing `K2`).
2. **Outgoing targets that are no entity** keep `kind`/`title` `None` (a `LEFT JOIN` on the target side). Pinned by Task 2's `test_outgoing_in_...` (`GHOST`) and Task 3's list row (`P1 -> GHOST`).
3. **`list --parent X`, `list --status S`, `next --parent X`, `next --limit N`** return a subset: each returned card still gets exactly its own group. Pinned by Task 3's `list --parent` row and `next --limit 1` row, and the acceptance `list --status` param.
4. **A card with no comments, no refs and no children** gets `()` for each field, never a missing key or `None`. Pinned by Task 3's list row (`G1`).
5. **The trace hook runs before the first connection**; installed late it counts 0 = 0 and passes vacuously. Pinned by Task 3's acceptance assertion that both counts are greater than zero.

---

## The spec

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

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/board/application/ports/card_repo.py` | modify | `children` docstring (ties by id); new `children_in` |
| `unlit/modules/board/adapters/db_card_repo.py` | modify | `children` orders ties by id; new `children_in` SQL |
| `tests/fakes/fake_card_repo.py` | modify | fake `children` ties by id; new `children_in` |
| `tests/modules/board/adapters/test_db_card_repo.py` | modify | adapter tests for both |
| `tests/modules/board/application/test_show_card.py` | modify | one row: tied children shown by id |
| `unlit/modules/board/application/ports/ref_repo.py` | modify | new `outgoing_in`, `incoming_in` |
| `unlit/modules/board/adapters/db_ref_repo.py` | modify | their SQL |
| `tests/fakes/fake_ref_repo.py` | modify | their fakes |
| `tests/modules/board/adapters/test_db_ref_repo.py` | modify | adapter tests |
| `unlit/modules/board/application/services/card_service.py` | modify | `list_cards`/`next_cards` use the bulk reads through `_details` |
| `tests/modules/board/application/test_list_cards.py` | modify | rows: each card gets exactly its own data |
| `tests/modules/board/application/test_next_cards.py` | modify | rows: the same for `next`, with and without `--limit 1` |
| `tests/acceptance/test_query_count.py` | create | statement counts for `list`/`tree`/`next`; graph loads for `import` |
| `unlit/modules/board/application/services/link_service.py` | modify | `reindex_all` answers the graph it loaded |
| `unlit/modules/board/application/services/import_service.py` | modify | `load` reuses that graph's keys |
| `tests/modules/board/application/test_import_board.py` | modify | `len(loads) == 2` becomes `== 1` |

Every path below is relative to the worktree root. Run every command from the worktree root.

---

### Task 1: `CardRepo` — children ordered by id on ties, and a project-wide children read

**Files:**
- Modify: `unlit/modules/board/application/ports/card_repo.py` (method `children`, and a new method after it)
- Modify: `unlit/modules/board/adapters/db_card_repo.py` (method `children`, and a new method after it)
- Modify: `tests/fakes/fake_card_repo.py` (method `children`, and a new method after it)
- Test: `tests/modules/board/adapters/test_db_card_repo.py` (append after `test_a_card_with_no_children_has_none`)
- Test: `tests/modules/board/application/test_show_card.py` (one constant and one table row)

**Interfaces:**
- Consumes: nothing new.
- Produces: `CardRepo.children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]` — each parent card id of the project mapped to its children's ids, oldest `created_at` first, ties ascending by id; a parent with no children is not a key; `{}` for a project with none. `CardRepo.children(card_id)` now orders ties by id. Task 3 calls `children_in`.

- [ ] **Step 1: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_card_repo.py`, directly after `test_a_card_with_no_children_has_none` (around line 137), add:

```python
def test_children_sharing_a_created_at_come_back_by_id(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    for child_id in ("f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2", "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"):
        repo.add(HOME.id, _card(child_id, CARD.id, "2026-11-28T20:10:17+00:00"))
    assert repo.children(CARD.id) == ("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2")


def test_children_in_maps_each_parent_of_the_project_to_its_children_oldest_first_then_by_id(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    tied_high = _card("f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2", CARD.id, "2026-11-28T20:10:17+00:00")
    tied_low = _card("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", CARD.id, "2026-11-28T20:10:17+00:00")
    oldest = _card("f3f3f3f3-f3f3-4f3f-8f3f-f3f3f3f3f3f3", CARD.id, "2026-11-28T20:10:16+00:00")
    grandchild = _card("f4f4f4f4-f4f4-4f4f-8f4f-f4f4f4f4f4f4", oldest.id, "2026-11-28T20:10:19+00:00")
    for card in (tied_high, tied_low, oldest, grandchild):
        repo.add(HOME.id, card)
    far = _card("e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1")
    repo.add(AWAY.id, far)
    repo.add(AWAY.id, _card("e2e2e2e2-e2e2-4e2e-8e2e-e2e2e2e2e2e2", far.id))
    assert (repo.children_in(HOME.id), repo.children_in(AWAY.id)) == (
        {CARD.id: (oldest.id, tied_low.id, tied_high.id), oldest.id: (grandchild.id,)},
        {far.id: ("e2e2e2e2-e2e2-4e2e-8e2e-e2e2e2e2e2e2",)},
    )


def test_children_in_of_a_project_without_children_is_empty(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    assert (repo.children_in(HOME.id), repo.children_in(AWAY.id)) == ({}, {})
```

- [ ] **Step 2: Write the failing integration row**

In `tests/modules/board/application/test_show_card.py`, directly after the line `FAMILY = ((HOME.id, C1), (HOME.id, K2), (HOME.id, K1))`, add:

```python
TIED = ((HOME.id, C1), (HOME.id, a_card(id=K2_ID, title="Newer child", parent_id=C1_ID, created_at="2026-02-01T00:00:00+00:00")),
        (HOME.id, K1))
```

and in the `test_show_card` table, directly after the row whose id is `"its children are listed oldest first (brd test_cli.py:430)"`, add the row:

```python
    pytest.param({"cards": TIED}, ShowCard(HERE, C1_ID), Shown(a_shown_detail(C1, (K1_ID, K2_ID), HOME)),
                 id="children sharing a created_at are listed by id"),
```

(`K1` is created at `2026-02-01T00:00:00+00:00`, so the two children tie; the fake stores `K2` first.)

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest tests/modules/board/adapters/test_db_card_repo.py tests/modules/board/application/test_show_card.py -q`
Expected: FAIL — the two `children_in` tests with `AttributeError: 'DbCardRepo' object has no attribute 'children_in'`; the show row with `children=('f2f2…', 'f1f1…')` against `('f1f1…', 'f2f2…')`. `test_children_sharing_a_created_at_come_back_by_id` fails too when SQLite returns the rows in insertion order (it usually does); if it happens to pass, go on: Step 5 makes the order defined rather than incidental.

- [ ] **Step 4: Implement the port, the adapter and the fake**

In `unlit/modules/board/application/ports/card_repo.py`, replace the `children` method with these two methods:

```python
    def children(self, card_id: str) -> tuple[str, ...]:
        """The ids of the cards whose parent is `card_id`, oldest `created_at` first, then ascending by id; `()` when there
        are none. Reads only."""
        ...

    def children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]:
        """Each card of the project whose id is `project_id` that has children, by id, with the ids of its children in
        the order `children` answers them; a card without children is no key, and a project without any answers `{}`.
        Reads only."""
        ...
```

In `unlit/modules/board/adapters/db_card_repo.py`, replace the `children` method with:

```python
    def children(self, card_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            rows = connection.execute("SELECT id FROM cards WHERE parent_id = ? ORDER BY created_at, id", (card_id,)).fetchall()
        return tuple(row["id"] for row in rows)

    def children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]:
        with self._client.connect() as connection:
            rows = connection.execute(
                "SELECT cards.id, cards.parent_id FROM cards JOIN entities ON entities.id = cards.id "
                "WHERE entities.project_id = ? AND cards.parent_id IS NOT NULL ORDER BY cards.created_at, cards.id",
                (project_id,),
            ).fetchall()
        grouped: dict[str, list[str]] = {}
        for row in rows:
            grouped.setdefault(row["parent_id"], []).append(row["id"])
        return {parent_id: tuple(child_ids) for parent_id, child_ids in grouped.items()}
```

(`Mapping` is already imported at the top of that file.)

In `tests/fakes/fake_card_repo.py`, replace the `children` method with:

```python
    def children(self, card_id: str) -> tuple[str, ...]:
        stored = sorted((card for _, card in self._cards.values()), key=lambda card: (card.created_at, card.id))
        return tuple(card.id for card in stored if card.parent_id == card_id)

    def children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]:
        stored = sorted((card for owner_id, card in self._cards.values() if owner_id == project_id and card.parent_id is not None),
                        key=lambda card: (card.created_at, card.id))
        grouped: dict[str, list[str]] = {}
        for card in stored:
            grouped.setdefault(card.parent_id, []).append(card.id)
        return {parent_id: tuple(child_ids) for parent_id, child_ids in grouped.items()}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest tests/modules/board/adapters/test_db_card_repo.py tests/modules/board/application/test_show_card.py -q`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (`xarch` reports a fake missing a port method; the fake now has `children_in`.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/board/application/ports/card_repo.py unlit/modules/board/adapters/db_card_repo.py tests/fakes/fake_card_repo.py tests/modules/board/adapters/test_db_card_repo.py tests/modules/board/application/test_show_card.py
git commit -m "feat(board): children of a project in one read, ties ordered by id"
```

---

### Task 2: `RefRepo` — project-wide outgoing and incoming reads

**Files:**
- Modify: `unlit/modules/board/application/ports/ref_repo.py` (two new methods after `incoming`)
- Modify: `unlit/modules/board/adapters/db_ref_repo.py` (a SQL template, two methods, one helper)
- Modify: `tests/fakes/fake_ref_repo.py` (two methods, one helper)
- Test: `tests/modules/board/adapters/test_db_ref_repo.py` (append after `test_an_entity_without_references_and_an_unknown_id_have_none`)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `RefRepo.outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]` — each entity of the project that makes a reference, by id, with exactly what `outgoing(id)` answers for it.
  - `RefRepo.incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]` — each entity of the project a reference is made to (from any project), by id, with exactly what `incoming(id)` answers for it.
  - Task 3 calls both.

- [ ] **Step 1: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_ref_repo.py`, directly after `test_an_entity_without_references_and_an_unknown_id_have_none`, add:

```python
def test_outgoing_in_groups_by_source_the_references_the_projects_entities_make(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    _link(path, C1.id, C2.id)
    repo.add(C1.id, IA.id)
    repo.add(C1.id, GHOST)
    repo.add(C2.id, DA.id)
    repo.add(IA.id, C1.id)
    home = repo.outgoing_in(HOME.id)
    assert (home, repo.outgoing_in(AWAY.id)) == (
        {C1.id: (Reference(GHOST, None, None, "explicit"), Reference(IA.id, "issue", "Far issue", "explicit"), TO_C2,
                 Reference(C2.id, "card", "Second", "link")),
         C2.id: (Reference(DA.id, "document", "Far notes", "explicit"),)},
        {IA.id: (Reference(C1.id, "card", "First", "explicit"),)},
    )
    assert home == {entity_id: repo.outgoing(entity_id) for entity_id in (C1.id, C2.id)}


def test_incoming_in_groups_by_target_the_references_made_to_the_projects_entities_from_any_project(repo: DbRefRepo, path: Path):
    repo.add(C2.id, C1.id)
    _link(path, C2.id, C1.id)
    repo.add(IA.id, C1.id)
    repo.add(DA.id, C2.id)
    repo.add(C1.id, IA.id)
    repo.add(C1.id, GHOST)
    home = repo.incoming_in(HOME.id)
    assert (home, repo.incoming_in(AWAY.id)) == (
        {C1.id: (Reference(IA.id, "issue", "Far issue", "explicit"), Reference(C2.id, "card", "Second", "explicit"),
                 Reference(C2.id, "card", "Second", "link")),
         C2.id: (Reference(DA.id, "document", "Far notes", "explicit"),)},
        {IA.id: (Reference(C1.id, "card", "First", "explicit"),)},
    )
    assert home == {entity_id: repo.incoming(entity_id) for entity_id in (C1.id, C2.id)}


def test_a_project_whose_entities_make_and_receive_no_reference_has_empty_groups(repo: DbRefRepo):
    repo.add(C1.id, GHOST)
    assert (repo.outgoing_in(AWAY.id), repo.incoming_in(AWAY.id), repo.incoming_in(HOME.id)) == ({}, {}, {})
```

What these pin: the outgoing read describes a target owned by another project (`IA`, `DA`), keeps a target that is no entity with `None` kind and title (`GHOST`), and leaves out references made by another project's entities (`IA -> C1` is not in `HOME`'s answer). The incoming read keeps sources of any project (`IA`, `DA` of `AWAY` into `HOME`), leaves out references to another project's entities (`C1 -> IA` is not in `HOME`'s answer) and to ids that are no entity (`C1 -> GHOST` is in no answer). Order inside a group is `explicit` before `link`, then ascending by the other end's id (`GHOST` = `6a6a…` < `IA` = `9a9a…` < `C2` = `c2c2…`).

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: FAIL — the three new tests with `AttributeError: 'DbRefRepo' object has no attribute 'outgoing_in'` (or `'incoming_in'`).

- [ ] **Step 3: Implement the port**

In `unlit/modules/board/application/ports/ref_repo.py`, change the first import line to `from collections.abc import Mapping, Sequence`, and directly after the `incoming` method add:

```python
    def outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        """Each entity of the project whose id is `project_id` that makes a reference, by id, with the references it
        makes exactly as `outgoing` answers them; an entity that makes none is no key, and a project whose entities make
        none answers `{}`. Reads only."""
        ...

    def incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        """Each entity of the project whose id is `project_id` that a reference is made to, from any project, by id, with
        those references exactly as `incoming` answers them; an entity no reference is made to is no key, and a project
        none is made to answers `{}`. Reads only."""
        ...
```

- [ ] **Step 4: Implement the adapter**

In `unlit/modules/board/adapters/db_ref_repo.py`:

Change the first import line to `from collections.abc import Mapping, Sequence`.

Directly after the line `_INCOMING = _ENDS.format(start="dst_id", end="src_id")`, add:

```python
_PROJECT_ENDS = (
    "SELECT refs.{start} AS listed, refs.{end} AS id, other.kind AS kind, "
    "COALESCE(cards.title, issues.title, documents.title) AS title, refs.origin AS origin FROM refs "
    "JOIN entities AS mine ON mine.id = refs.{start} AND mine.project_id = ? "
    "LEFT JOIN entities AS other ON other.id = refs.{end} LEFT JOIN cards ON cards.id = refs.{end} "
    "LEFT JOIN issues ON issues.id = refs.{end} LEFT JOIN documents ON documents.id = refs.{end} "
    "ORDER BY refs.{start}, refs.origin, refs.{end}"
)
_OUTGOING_IN = _PROJECT_ENDS.format(start="src_id", end="dst_id")
_INCOMING_IN = _PROJECT_ENDS.format(start="dst_id", end="src_id")
```

(The project filter is an inner `JOIN` on the *listed* end — the source for outgoing, the target for incoming — so a source of another project still reaches an incoming group, and a target that is no entity still reaches an outgoing group through the `LEFT JOIN`s.)

Directly after the `incoming` method of `DbRefRepo`, add:

```python
    def outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(_OUTGOING_IN, project_id)

    def incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(_INCOMING_IN, project_id)
```

Directly after the `_ends` method, add:

```python
    def _grouped(self, sql: str, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        with self._client.connect() as connection:
            rows = connection.execute(sql, (project_id,)).fetchall()
        grouped: dict[str, list[Reference]] = {}
        for row in rows:
            grouped.setdefault(row["listed"], []).append(Reference(id=row["id"], kind=row["kind"], title=row["title"],
                                                                   origin=row["origin"]))
        return {entity_id: tuple(references) for entity_id, references in grouped.items()}
```

- [ ] **Step 5: Implement the fake**

In `tests/fakes/fake_ref_repo.py`, directly after the `incoming` method, add:

```python
    def outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(project_id, 0)

    def incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(project_id, 1)
```

and directly after `_owned_by`, add:

```python
    def _grouped(self, project_id: str, listed: int) -> Mapping[str, tuple[Reference, ...]]:
        other = 1 - listed
        graph = self._cards.graph()
        grouped: dict[str, list[Reference]] = {}
        for row in sorted(self._cards.refs, key=lambda row: (row[listed], row[2], row[other])):
            if self._owned_by(row[listed], project_id):
                grouped.setdefault(row[listed], []).append(_reference(graph, row[other], row[2]))
        return {entity_id: tuple(references) for entity_id, references in grouped.items()}
```

(`Mapping` is already imported in that file. A row is `(src_id, dst_id, origin)`, so index `0` lists by source and `1` by target; sorting on `(origin, other end)` inside a group is the order `outgoing`/`incoming` use.)

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: PASS.

- [ ] **Step 7: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/board/application/ports/ref_repo.py unlit/modules/board/adapters/db_ref_repo.py tests/fakes/fake_ref_repo.py tests/modules/board/adapters/test_db_ref_repo.py
git commit -m "feat(board): a project's outgoing and incoming references in one read each"
```

---

### Task 3: `list` and `next` read each card's data once per command

**Files:**
- Create: `tests/acceptance/test_query_count.py`
- Modify: `unlit/modules/board/application/services/card_service.py` (`add`, `show`, `list_cards`, `next_cards`, `_stored_detail`, `_detail`; new `_details` and module function `_assembled`)
- Test: `tests/modules/board/application/test_list_cards.py` (imports, constants, two table rows)
- Test: `tests/modules/board/application/test_next_cards.py` (imports, constants, two table rows)

**Interfaces:**
- Consumes: `CardRepo.children_in(project_id) -> Mapping[str, tuple[str, ...]]` (Task 1); `RefRepo.outgoing_in(project_id)` and `RefRepo.incoming_in(project_id) -> Mapping[str, tuple[Reference, ...]]` (Task 2); existing `CommentRepo.in_project(project_id) -> tuple[Comment, ...]`.
- Produces: no new public name. `CardService._detail(card, owner, graph)` loses its `index` parameter; `CardService._details(cards, owner, graph) -> tuple[CardDetail, ...]` is new. Task 4 appends to `tests/acceptance/test_query_count.py` and reuses its `statements` fixture, `_imported` helper and `_snapshot` builder.

- [ ] **Step 1: Pin the grouping in the integration tables (these pass today)**

In `tests/modules/board/application/test_list_cards.py`, replace the `from tests.modules.board.builders import ...` line with:

```python
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    G1_ID,
    GHOST,
    HOME,
    K1_ID,
    K2_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    P1_ID,
    UNKNOWN,
    a_card,
    a_comment,
    a_detail,
)
```

Directly after the line `EARLIER_DONE = Blocker(C1_ID, "card", HOME, "Earlier", "done", True)`, add:

```python
G1 = a_card(id=G1_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-05-01T00:00:00+00:00")
ON_P1 = a_comment(id=M1_ID, entity_id=P1_ID, body="on the parent")
ON_K1 = a_comment(id=M2_ID, entity_id=K1_ID, body="first on the child")
ON_K1_AGAIN = a_comment(id=MA_ID, entity_id=K1_ID, body="again", created_at=LATER)
CROSSED_REFS = ((P1_ID, K1_ID, "link"), (P1_ID, K1_ID, "explicit"), (P1_ID, GHOST, "explicit"), (F1_ID, K2_ID, "explicit"))
K1_DETAIL = a_detail(K1, (G1_ID,), comments=(ON_K1, ON_K1_AGAIN),
                     referenced_by=(Reference(P1_ID, "card", "Parent", "explicit"), Reference(P1_ID, "card", "Parent", "link")))
K2_DETAIL = a_detail(K2, referenced_by=(Reference(F1_ID, "card", "Far", "explicit"),))
```

`_home` is defined below these constants, so the `given` dicts that use it go in the table rows, not in constants. At the end of the `test_list_cards` table (after the row whose id is `"each detail answers its references both ways"`), add:

```python
    pytest.param({"cards": (*_home(P1, K1, K2, G1), (AWAY.id, F1)), "comments": (ON_P1, ON_K1, ON_K1_AGAIN),
                  "refs": CROSSED_REFS},
                 ListCards(HERE, None, None),
                 Listed((a_detail(P1, (K1_ID, K2_ID), comments=(ON_P1,),
                                  refs=(Reference(GHOST, None, None, "explicit"), Reference(K1_ID, "card", "Older child", "explicit"),
                                        Reference(K1_ID, "card", "Older child", "link"))),
                         K1_DETAIL, K2_DETAIL, a_detail(G1))),
                 id="listing several cards gives each exactly its own children, comments, refs and referenced_by"),
    pytest.param({"cards": (*_home(P1, K1, K2, G1), (AWAY.id, F1)), "comments": (ON_P1, ON_K1, ON_K1_AGAIN),
                  "refs": CROSSED_REFS},
                 ListCards(HERE, None, P1_ID), Listed((K1_DETAIL, K2_DETAIL)),
                 id="a filtered list gives each listed card exactly its own data"),
```

What the first row pins: two cards with children (`P1`, `K1`) and with comments; a ref from one listed card to another (`P1 -> K1`); a ref to an id that is no entity (`P1 -> GHOST`, `None` kind and title); an `explicit` and a `link` ref to the same target (`explicit` first); a ref from a card of another project (`F1` of `AWAY` -> `K2`) in `referenced_by`; and a card with nothing (`G1`) whose four fields are `()`.

In `tests/modules/board/application/test_next_cards.py`, add `M1_ID,` and `M2_ID,` to the builders import (after `LATER,`) and `a_comment,` (after `a_card,`), keeping one name per line. Directly after the line `F1 = a_card(id=F1_ID, title="Far")`, add:

```python
ON_C1 = a_comment(id=M1_ID, entity_id=C1_ID, body="on the first")
ON_C2 = a_comment(id=M2_ID, entity_id=C2_ID, body="on the second")
OWN_DATA = {"cards": (*((HOME.id, card) for card in (C1, C2)), (AWAY.id, F1)), "comments": (ON_C1, ON_C2),
            "refs": ((C1_ID, C2_ID, "explicit"), (C2_ID, GHOST, "link"), (F1_ID, C1_ID, "explicit"))}
C1_OWN = a_detail(C1, comments=(ON_C1,), refs=(Reference(C2_ID, "card", "Second", "explicit"),),
                  referenced_by=(Reference(F1_ID, "card", "Far", "explicit"),))
C2_OWN = a_detail(C2, comments=(ON_C2,), refs=(Reference(GHOST, None, None, "link"),),
                  referenced_by=(Reference(C1_ID, "card", "First", "explicit"),))
```

At the end of the `test_next_cards` table (after the row whose id is `"a ready card answers its references, one to no entity does not hold it back"`), add:

```python
    pytest.param(OWN_DATA, NextCards(HERE, None, None), Ready((C1_OWN, C2_OWN)),
                 id="each ready card answers exactly its own comments and references"),
    pytest.param(OWN_DATA, NextCards(HERE, 1, None), Ready((C1_OWN,)),
                 id="a limit keeps the first ready card with its own data"),
```

- [ ] **Step 2: Run the integration tables**

Run: `timeout 600 uv run pytest tests/modules/board/application/test_list_cards.py tests/modules/board/application/test_next_cards.py -q`
Expected: PASS. These rows pin the outcome the reshaping in Step 5 must keep; they pass on the per-card reads too. If one fails, the expected value is wrong — fix the row, not the code, before going on.

- [ ] **Step 3: Write the failing acceptance test**

Create `tests/acceptance/test_query_count.py`:

```python
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

OLD = "2026-01-02T03:04:05.000006+00:00"
PROJECT_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
SHAPES = {10: (3, 2), 1000: (27, 36)}


def _id(number: int) -> str:
    return f"{number:08x}-0000-4000-8000-{number:012x}"


def _node(number: int, status: str, blocked_by: list[str], children: list[dict], description: str | None = None) -> dict:
    return {"id": _id(number), "title": f"card {number}", "description": description, "status": status, "blocked_by": blocked_by,
            "created_at": OLD, "updated_at": OLD, "children": children}


def _snapshot(size: int) -> dict:
    """A `brd_export: 2` snapshot of one project holding exactly `size` cards: a milestone, its stories and their tasks,
    with blockers, done tasks, comments, explicit refs and description links."""
    story_count, task_count = SHAPES[size]
    number = 1
    stories: list[dict] = []
    comments: list[dict] = []
    refs: list[dict] = []
    previous = None
    for _ in range(story_count):
        number += 1
        story = number
        tasks = []
        for task in range(task_count):
            number += 1
            blockers = [_id(previous)] if task == 0 and previous is not None else []
            if task % 3 == 1 and task != task_count - 1:
                blockers = [_id(story + 1)]
            status = "done" if task == task_count - 1 else "todo"
            tasks.append(_node(number, status, blockers, []))
            if task % 5 == 0:
                comments.append({"id": _id(100000 + number), "entity_id": _id(number), "author": "claude",
                                 "body": f"note on {number}", "created_at": OLD})
        refs.append({"src_id": _id(story), "dst_id": _id(story + 1)})
        link = None if previous is None else f"after [[{_id(previous)}]]"
        stories.append(_node(story, "todo", [], tasks, link))
        previous = story
    milestone = _node(1, "todo", [], stories, f"starts with [[{_id(2)}]]")
    entry = {"project": {"id": PROJECT_ID, "name": "counted", "root_path": "/elsewhere/counted", "created_at": OLD},
             "cards": [milestone], "issues": [], "documents": [], "comments": comments, "tags": [], "refs": refs}
    return {"brd_export": 2, "projects": [entry]}


@pytest.fixture
def statements(monkeypatch) -> list[str]:
    seen: list[str] = []
    connect = sqlite3.connect

    def traced(*args, **kwargs):
        connection = connect(*args, **kwargs)
        connection.set_trace_callback(seen.append)
        return connection

    monkeypatch.setattr(sqlite3, "connect", traced)
    return seen


def _imported(tmp_path: Path, monkeypatch, size: int) -> Callable[[list[str]], object]:
    folder = tmp_path / f"board-{size}"
    work = folder / "work"
    work.mkdir(parents=True)
    (work / "s.json").write_text(json.dumps(_snapshot(size)), encoding="utf-8")
    monkeypatch.chdir(work)
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(folder / "data")}))

    def run(args: list[str]) -> object:
        result = CliRunner().invoke(app.cli, args, obj=app)
        assert (result.exit_code, result.stderr) == (0, ""), result.output
        return json.loads(result.stdout)["data"]
    return run


@pytest.mark.parametrize("args, saw_the_board", [
    pytest.param(["list"], lambda data, size: len(data) == size, id="list"),
    pytest.param(["list", "--status", "todo"], lambda data, size: 0 < len(data) < size, id="list --status"),
    pytest.param(["tree"], lambda data, size: len(data) == 1, id="tree"),
    pytest.param(["next"], lambda data, size: len(data) > 0, id="next"),
])
def test_a_command_runs_as_many_statements_on_a_thousand_cards_as_on_ten(args, saw_the_board, statements, tmp_path, monkeypatch):
    counts, seen = {}, {}
    for size in SHAPES:
        run = _imported(tmp_path, monkeypatch, size)
        run(["import", "s.json"])
        statements.clear()
        seen[size] = saw_the_board(run(args), size)
        counts[size] = len(statements)
    assert (seen, counts[10] > 0, counts[1000] == counts[10]) == ({10: True, 1000: True}, True, True), counts
```

How it works, so nothing in it is changed by accident:
- `statements` patches `sqlite3.connect` before `_imported` builds the app, so every connection the app opens (the `SqliteClient` keeps one per thread) traces each statement into the list. Patched late, the counts would be `0 = 0`; `counts[10] > 0` catches that.
- Each size gets its own data folder and working folder; `monkeypatch.chdir` moves into it before the import, which registers that folder as the project's, and the command under test runs from the same folder.
- The list is cleared after the import, so only the command under test is counted.
- `saw_the_board` proves the command really saw the board (`list` answers 10 and 1,000 cards; `list --status todo` a non-empty strict subset; `tree` one root; `next` something ready).
- The assertion message prints both counts on failure.

- [ ] **Step 4: Run it to verify it fails**

Run: `timeout 900 uv run pytest tests/acceptance/test_query_count.py -q`
Expected: `tree` PASS; `list`, `list --status` and `next` FAIL with the counts in the message, measured when this plan was written: `list` `{10: 44, 1000: 4004}`, `list --status` `{10: 32, 1000: 3896}`, `next` `{10: 8, 1000: 2384}`.

- [ ] **Step 5: Reshape `CardService`**

In `unlit/modules/board/application/services/card_service.py`:

1. Change the import `from unlit.modules.board.domain.published import Card, CardDetail, CardTree, DocumentDetail, IssueDetail, Owner` to:

```python
from unlit.modules.board.domain.published import Card, CardDetail, CardTree, Comment, DocumentDetail, IssueDetail, Owner, Reference
```

2. In `add`, replace `return self._detail(card, project, self._repo.graph(), None)` with:

```python
        return self._detail(card, project, self._repo.graph())
```

3. In `show`, replace `detail = self._detail(card, owner, self._repo.graph(), None)` with:

```python
        detail = self._detail(card, owner, self._repo.graph())
```

4. Replace the whole `list_cards` method with:

```python
    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        return self._details(cards, project, self._repo.graph())
```

5. Replace the whole `next_cards` method with:

```python
    def next_cards(self, cwd: Path, limit: int | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_in_project(project, parent_id)
        graph = self._repo.graph()
        ready = ready_cards(parent_id, self._repo.in_project(project.id, None, None), graph)
        return self._details(ready if limit is None else ready[:limit], project, graph)
```

6. In `_stored_detail`, replace `return self._detail(card, owner, self._repo.graph(), None)` with:

```python
        return self._detail(card, owner, self._repo.graph())
```

7. Replace the whole `_detail` method with these two methods:

```python
    def _detail(self, card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail:
        return _assembled(card, owner, graph, child_index(graph), self._repo.children(card.id), self._comments.on(card.id),
                          self._refs.outgoing(card.id), self._refs.incoming(card.id))

    def _details(self, cards: Sequence[Card], owner: Owner, graph: Mapping[str, Node]) -> tuple[CardDetail, ...]:
        index = child_index(graph)
        children = self._repo.children_in(owner.id)
        comments: dict[str, list[Comment]] = {}
        for comment in self._comments.in_project(owner.id):
            comments.setdefault(comment.entity_id, []).append(comment)
        refs, referenced_by = self._refs.outgoing_in(owner.id), self._refs.incoming_in(owner.id)
        return tuple(_assembled(card, owner, graph, index, children.get(card.id, ()), tuple(comments.get(card.id, ())),
                                refs.get(card.id, ()), referenced_by.get(card.id, ())) for card in cards)
```

8. Directly before the module function `_check_blocker`, add:

```python
def _assembled(card: Card, owner: Owner, graph: Mapping[str, Node], index: Mapping[str, list[str]], children: tuple[str, ...],
               comments: tuple[Comment, ...], refs: tuple[Reference, ...], referenced_by: tuple[Reference, ...]) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=resolve_status(card.id, graph, index),
                      blockers=blocker_entries(card.id, graph, index), comments=comments, refs=refs, referenced_by=referenced_by)
```

Why this keeps the output the same: `CommentRepo.in_project` orders by `created_at`, then storage order, the order `on` uses, and grouping keeps it per card; `children_in`, `outgoing_in` and `incoming_in` answer per key exactly what `children`, `outgoing` and `incoming` answer; a card with no group gets `()` from `.get(card.id, ())`. The bulk reads stay project-wide, so `--parent`/`--status`/`--limit` subsets work by lookup. Errors (`_project`, `_check_in_project`) still come before any data read. `_detail` is used by `add`, `show`, `update`, `block`, `unblock`, which keep their per-card reads.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest tests/acceptance/test_query_count.py tests/modules/board/application/test_list_cards.py tests/modules/board/application/test_next_cards.py tests/acceptance/test_cards.py -q`
Expected: PASS, all four params of the acceptance test included.

- [ ] **Step 7: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `tests/architecture/test_no_wall_clock.py` stays green: the new file reads no clock.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/board/application/services/card_service.py tests/acceptance/test_query_count.py tests/modules/board/application/test_list_cards.py tests/modules/board/application/test_next_cards.py
git commit -m "perf(board): list and next read each card's data once per command, pinned by a statement count"
```

---

### Task 4: `import` loads the graph once

**Files:**
- Modify: `unlit/modules/board/application/services/link_service.py` (`reindex_all`)
- Modify: `unlit/modules/board/application/services/import_service.py` (the last two lines of `load`)
- Modify: `tests/modules/board/application/test_import_board.py:258`
- Modify: `tests/acceptance/test_query_count.py` (one constant, one test)

**Interfaces:**
- Consumes: from Task 3, `tests/acceptance/test_query_count.py`'s `statements` fixture, `_imported(tmp_path, monkeypatch, size)` and `SHAPES`.
- Produces: `LinkService.reindex_all(self, entity_ids: Iterable[str]) -> Mapping[str, Node]` — answers the graph it loaded.

- [ ] **Step 1: Tighten the integration test**

In `tests/modules/board/application/test_import_board.py`, in `test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are`, change the last line from `assert len(loads) == 2` to:

```python
    assert len(loads) == 1
```

Nothing else in that test changes.

- [ ] **Step 2: Add the failing acceptance test**

In `tests/acceptance/test_query_count.py`, directly after the line `SHAPES = {10: (3, 2), 1000: (27, 36)}`, add:

```python
GRAPH_EDGES = "SELECT card_id, blocks_on_id FROM blocked_by"
```

and at the end of the file, add:

```python
@pytest.mark.parametrize("size", [pytest.param(10, id="10 cards"), pytest.param(1000, id="1000 cards")])
def test_an_import_loads_the_graph_once_whatever_its_size(size, statements, tmp_path, monkeypatch):
    run = _imported(tmp_path, monkeypatch, size)
    statements.clear()
    report = run(["import", "s.json"])
    loads = [statement for statement in statements if statement.startswith(GRAPH_EDGES)]
    assert (len(loads), report["imported"]) == (1, size)
```

`GRAPH_EDGES` is the start of the second statement of `DbCardRepo.graph` (`unlit/modules/board/adapters/db_card_repo.py`, method `graph`); an `ORDER BY` follows it, so the test matches the start. It counts graph loads unambiguously, unlike `_GRAPH`'s `COALESCE`, which the refs reads also contain.

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 900 uv run pytest tests/modules/board/application/test_import_board.py::test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are "tests/acceptance/test_query_count.py::test_an_import_loads_the_graph_once_whatever_its_size" -q`
Expected: FAIL — the integration test with `assert 2 == 1`; both acceptance params with `(2, 10) != (1, 10)` and `(2, 1000) != (1, 1000)`.

- [ ] **Step 4: Make `reindex_all` answer its graph**

In `unlit/modules/board/application/services/link_service.py`, replace the whole `reindex_all` method with:

```python
    def reindex_all(self, entity_ids: Iterable[str]) -> Mapping[str, Node]:
        """Reindex, in the order given, each entity whose id is in `entity_ids` exactly as `reindex` does, against one
        load of the store's graph taken when the call starts, and answer that load. Reindexing stores only references,
        so the load holds every entity id the store holds when the call ends."""
        graph = self._cards.graph()
        for entity_id in entity_ids:
            self._relink(entity_id, graph)
        return graph
```

(`Mapping` and `Node` are already imported in that file.)

- [ ] **Step 5: Reuse it in `ImportService.load`**

In `unlit/modules/board/application/services/import_service.py`, replace the last two lines of `load`:

```python
        self._links.reindex_all(entity_id for entry in entries for entity_id in entry.entity_ids())
        return import_report(placed, found, self._current.registered(), self._cards.graph().keys())
```

with:

```python
        graph = self._links.reindex_all(entity_id for entry in entries for entity_id in entry.entity_ids())
        return import_report(placed, found, self._current.registered(), graph.keys())
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest tests/modules/board/application/test_import_board.py tests/acceptance/test_query_count.py tests/acceptance/test_import.py -q`
Expected: PASS (the import report is unchanged, so `test_import.py` and the rest of `test_import_board.py` stay green).

- [ ] **Step 7: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/board/application/services/link_service.py unlit/modules/board/application/services/import_service.py tests/modules/board/application/test_import_board.py tests/acceptance/test_query_count.py
git commit -m "perf(board): one import loads the store's graph once"
```

---

## Self-review against the spec

| Spec section | Where |
|---|---|
| 3.1 output unchanged (children, comments, refs, referenced_by) | Task 3 Step 5; pinned by Task 3 Step 1 rows and existing tables |
| 3.2 `list`/`next` constant; four bulk reads; port docstrings, fakes, adapter tests; old per-card methods stay | Tasks 1, 2 (ports, adapters, fakes, tests), Task 3 (service, acceptance) |
| 3.3 `tree` pinned constant | Task 3 acceptance param `tree` |
| 3.4 ties by id in `children` and the bulk read; docstring | Task 1 Steps 1, 2, 4 |
| 3.5 import loads the graph once; `reindex_all` docstring stays true | Task 4 |
| 3.6 errors first, unchanged | Task 3 Step 5 keeps `_project`/`_check_in_project` before reads; existing error rows in `test_list_cards.py`/`test_next_cards.py` stay |
| 4.1 tests 1 and 2 | Task 3 Step 3, Task 4 Step 2 |
| 4.2 tests 3, 4, 5 | Task 4 Step 1, Task 3 Step 1 |
| 4.3 tests 6, 7, 8 | Task 1 Step 1, Task 2 Step 1 |
| 4.4 fakes | Task 1 Step 4, Task 2 Step 5 |
| 5 review focus | `## Review Focus` above, each line pinned |
<!-- task-pipeline: validated -->
