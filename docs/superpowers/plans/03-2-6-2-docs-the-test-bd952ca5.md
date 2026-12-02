# 03.2.6.2 docs: the test map of milestone 2, checked against what was built — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rewrite the milestone-2 parts of `docs/project/engine-test-map/README.md` (the table with a total, its notes, `## Milestone 2: findings` with one entry and one closer per finding, the milestone-wide findings, the milestone-2 lines of `## Not yet brought over`). Also correct the few per-file map lines that no longer hold.

**Architecture:** Documentation only. A throwaway checker, `/tmp/bd952ca5/check_test_map.py`, is never committed. It reads the 19 milestone-2 pages, the `am` pin and the README, and runs M1-M4 of spec section 9 plus the `Source:` check (SRC), R3 and R5. Two throwaway scripts, also never committed, make the edits by exact text. Each one stops before writing if its old text is not found exactly once. Task 1 corrects the maps. Task 2 rebuilds the README's milestone-2 parts. Each task is red before green on the checker. The planner ran all of it on a sandbox copy of the folder and got `ALL OK 0`.

**Tech Stack:** Markdown; Python 3 standard library (`ast`, `re`, `pathlib`) for the throwaway scripts; the gates are `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/03-2-6-2-docs-the-test-bd952ca5.md`, prepended verbatim below under "The spec".

## Global Constraints

- Change no code and no test: nothing under `unlit/`, `tests/`, `pyproject.toml` or the profile. `git diff --stat` against the base shows only `docs/project/engine-test-map/*.md` (plus the spec and this plan, which the workflow commits).
- The pin is `/home/mtts/Code/agent-manager-pin` at `74cc2a0`: read, never edited, never imported.
- Nothing under `tests/scenario/` is edited (`tests/scenario/TEST_MAP.md` is frozen).
- The milestone-1 parts of the README (everything before `## Milestone 2: the files mapped`) and the milestone-1 maps are not edited. In `## Not yet brought over`, only the milestone-2 lines change (spec section 7).
- Do not edit `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`. Where the build differs from it, that is a milestone-wide finding.
- Every `left` row of a milestone-2 map names its reason, and none names a 03.2.x card (by number or id) or "a later card".
- Every count in the README is the checker's recount, never copied from the spec.
- Each entry of `## Milestone 2: findings` ends with exactly one closer: `Closed by card \`<id>\`.`, `Milestone 3.`/`Milestone 4.`/`Milestone 5.` (or `Milestones 3 and 5.`), `Milestone 2, the maintainer's call.`, or `None, by design.`; then the link `[<map>, Finding <n>](<map>#findings)`.
- R8: `am` is named only as the source; the engine's commands and variables are written `unlit`.
- The scripts live outside the worktree (`/tmp/bd952ca5/`) and are never committed. Run them with `python3 -I`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. Never loosen the profile, a guard, a gate or a test. If a gate fails on this markdown-only change, stop and say so in the result note.
- Process safety: no `pkill`, `killall` or `kill` by pattern. Bound long commands with `timeout` (for example `timeout 1200 uv run pytest -q`).

## Review Focus

1. **A count copied, not recounted, above all `Added` and the total.** The README's milestone-2 table must equal the checker's recount cell by cell, including `Added` = `added` rows + `## Added` bullets, and the `**Total**` row (1403, 866, 537, 168 at the base). R3 enforces it. Pinned by Task 2, Step 4; Task 2, Step 5 proves R3 catches a changed cell.
2. **A finding lost in the regrouping.** `test_writer.md` (26), `test_store.md` (10), `test_cli.md` (29) and `test_cli_read_only.md` (6) were split across card groups at the base. `outside_proof.md`'s Findings 4 and 5 were merged, and its 6 and 8 were missing. M2 compares, map by map, the numbered findings with the README's links (166 entries). Pinned by Task 2, Step 4; Task 2, Step 5 proves M2 catches a dropped entry.
3. **A closer copied from a map's prose instead of decided from the tree.** The base README's "Flagged for the maintainer", "Story S6", "the first card whose application code", "Carried to …", a bare "None." and "Flagged … Closed by" all go. R5 and M2 refuse every closer outside spec 5.3. The decisions that needed the tree are listed with their evidence in Task 2, Step 2, for the reviewer to re-check by hand.
4. **A cross-reference by item number.** "As item 123" and "item 13 below" are gone. An entry that needs another finding names it by map and number (`test_writer.md` Finding 26). M2 refuses `As item N` and `item N above/below`. Pinned by Task 2, Step 4.
5. **A reworded `left` row naming a test that does not prove it.** `test_store.md`'s `_checkpoint_from_row` row now names `test_db_checkpoints.py::test_latest_checkpoint_carries_its_floor` and `test_db_run_store.py::test_floored_and_floorless_rows_of_one_card_read_back_per_seq`. Task 1, Step 4 greps that both exist. M3 refuses any `left` row that names a card of this milestone.

---

## The spec (prepended verbatim)

# 03.2.6.2 docs: the test map of milestone 2, checked against what was built

Card `bd952ca5`, the closing subtask of story S6 of milestone 2 ("`runstore`"), after 03.2.6.1 (`f2717cab`, the outside
proof). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below, "design"), sections 5
(l. 95-119), 6 (l. 121-162) and 7 (l. 164-204). The milestone-1 counterpart of this card is
`docs/superpowers/specs/03-1-6-1-docs-the-bc54c9b2.md`; this card follows its conventions where this spec is silent.

This card edits markdown only: `docs/project/engine-test-map/README.md`, and a few lines of the per-file maps of
milestone 2 (section 6). It changes no code and no test: nothing under `unlit/`, `tests/`, `pyproject.toml` or the
profile.

"The pin" is the clean checkout of `am` at commit `74cc2a0`, `/home/mtts/Code/agent-manager-pin`. It is read, never
edited, never imported. "The tree" is this worktree's `unlit/` and `tests/`.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Every `am` test of the code a milestone brings over is listed against the `unlit` test or table row that proves the same thing, or as left with the reason | design l. 186-190 |
| The map is a document of the milestone's pull request and the maintainer reads it | design l. 189-190 |
| A behaviour no `unlit` test proves is a finding, not a footnote | design l. 191 |
| Milestone 2 lands the store, its writer thread, leases, checkpoints, outbox, control requests, and `status`, `runs`, `events`, `watch`, `logs`, `backup`; its proof is reshaped tests with the test map, and the first outside proof | design l. 172 |
| Milestones 3, 4, 5 own `harness`, `workflow`, `runs` (with `run`, `resume`, `pause`, `cancel`, `reset`) | design l. 173-175 |
| `runstore` takes `store/*` except `legacy`, `control`, the store's part of `paths`, the read sides of `cli` | design l. 144 |
| `export`, `migrate` and the legacy import behind it are not brought over | design l. 100-101 |
| The engine speaks as `unlit`; `am` stays the name of the source | design l. 112-116 |
| Read the code and the map files of cards 03.2.1.1 to 03.2.6.1, never their specs' promises | card |
| Every `left` row names its reason; none names a card of this milestone | card |
| Nothing under `tests/scenario/` is edited | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green | card |
| Never loosen the profile, a guard, a gate or an existing test | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `docs/project/engine-test-map/README.md`, its milestone-2 parts: `## Milestone 2: the files mapped` (section 4),
   `## Milestone 2: findings` (section 5), and the milestone-2 lines of `## Not yet brought over` (section 7).
2. The per-file maps of milestone 2, only for the corrections of section 6.

Out of scope:

- Any code or test change. A row is made true by editing the map; if only a code change could make it true, it stays
  `left` with its reason and becomes a finding.
- The milestone-1 parts of the README (`## Milestone 1: the files mapped`, `## Findings`, its
  `### Milestone-wide findings`) and the milestone-1 maps. They are milestone 1's record. The one exception is a line
  of `## Not yet brought over` that is shared by both milestones (section 7).
- Card 03.1.2.1 (`41de951f`) and its map `test_fake_board.md`: still not in the tree; the README's existing text
  about it stays as it is.
- `tests/scenario/` and `tests/scenario/TEST_MAP.md` (frozen).
- Map files for `tests/store/test_legacy.py`, `tests/test_export.py`, `tests/test_cli_export.py`,
  `tests/test_cli_migrate.py`, `tests/test_migrate.py`: no card of 03.2.1.1-03.2.6.1 names them, and the code they
  test is not brought over (design l. 100-101). They stay in the README's "not brought over" row, with no map file.
- Re-deriving each row of each map against the pin (the per-file cards did that). This card checks the counts, the
  names (section 8) and the `left` reasons, not whether each `reshaped` row proves its `am` test.
- Any edit of the design. A place where what was built differs from the design is a finding (section 5.4).
- The test rows of milestone 5 (`run`, `resume`, `pause`, `cancel`, `reset` in `test_cli.md`): they stay `left` for
  milestone 5, which is the next milestone's card, not this milestone's.

## 3. The maps of milestone 2

As of the base, nineteen pages in `docs/project/engine-test-map/`:

| Map | Pin test file | Cards that wrote rows |
|---|---|---|
| `test_paths.md` | `tests/test_paths.py` | `182836c9` |
| `test_projects.md` | `tests/store/test_projects.py` | `182836c9` |
| `test_db.md` | `tests/store/test_db.py` | `37cf6efa`, `36516290` |
| `test_contention.md` | `tests/store/test_contention.py` | `36516290` |
| `test_journal.md` | `tests/store/test_journal.py` | `0a1acfbb` |
| `test_events.md` | `tests/store/test_events.py` | `3a2200ef`, `957604eb` |
| `test_leases.md` | `tests/store/test_leases.py` | `67ce9cf4`, `0eefeca7`, `8842d47a`, `ec1565e2` |
| `test_checkpoints.md` | `tests/store/test_checkpoints.py` | `2e6e336b`, `8842d47a` |
| `test_outbox.md` | `tests/store/test_outbox.py` | `2e6e336b`, `8842d47a` |
| `test_writer.md` | `tests/store/test_writer.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420` |
| `test_store.md` | `tests/test_store.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420` |
| `test_control.md` | `tests/test_control.py` | `ec1565e2` |
| `test_replay.md` | `tests/store/test_replay.py` | `9273e8a7` |
| `test_queries.md` | `tests/store/test_queries.py` | `4f9f6e54`, `301fb10c`, `957604eb` |
| `test_cli.md` | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` |
| `test_cli_read_only.md` | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` |
| `test_backup.md` | `tests/store/test_backup.py` | `c9e05028` |
| `test_cli_backup.md` | `tests/test_cli_backup.py` | `c9e05028` |
| `outside_proof.md` | none: the recordings of milestone 0 | `f2717cab` |

The card list of a map is what its `Source:` line and `git log -- <map>` agree on (section 6.3 fixes a `Source:` line
that lists fewer cards than wrote rows).

## 4. `## Milestone 2: the files mapped`

The section exists at README l. 218. After this card it holds, in this order:

1. One paragraph that replaces the stale "Later milestone-2 cards add their rows to this table." (README l. 220). It
   says the columns are counted as in milestone 1, and states the one difference: in milestone 2 the new `unlit` tests
   are listed in each map's `## Added` section, one bullet each, so `Added` counts the rows with the verdict `added`
   in `## Tests` plus the bullets of `## Added`.
2. The table, one row per map of section 3 in that order, columns `Map | am test file | Card | Tests | Mapped |
   Left | Added` as milestone 1's.
3. A `**Total**` row after the eighteenth row (`test_cli_backup.md`), summing `Tests`, `Mapped`, `Left` and `Added`
   over the eighteen `am` test files. `outside_proof.md`'s row comes after the total and is not in it: it counts
   reads, not tests.
4. The existing paragraph explaining `outside_proof.md`'s row (README l. 244-245), kept, with "not summed in the
   total" added.
5. Notes in the manner of milestone 1's (README l. 60-67), one sentence each, for what the table alone does not say:
   - `test_cli.md`'s 417 `left` rows are the write commands (`run`, `resume`, `pause`, `cancel`, `reset`) and their
     error envelope, left for milestone 5; its other `left` rows give their own reasons.
   - The `left` rows of `test_store.md`, `test_db.md`, `test_journal.md` and `test_cli_read_only.md` that test
     migration, the migration marker, the verbatim reader or `export` are left because that code is not brought over
     (design l. 100-101).
   - The source-scan rows `left` across the store maps are held by `xarch check --strict`.
   - `test_contention.md`'s rows run in the soak tier (`uv run pytest tests/soak -q`), outside the gate.

Counting rules (milestone 1's, README l. 26-30, plus the `## Added` rule above):

- `Tests` is the number of `def test_` / `async def test_` functions in the pin file, at module or class level, not
  text inside a string.
- `Mapped` is the rows of `## Tests` whose verdict is not `left` (and not `added`); `Left` is the rows whose verdict is
  `left`, including a `left` row that names an `unlit` test. `Mapped + Left = Tests` for every row.
- Each `am` test counts once, even when its row names several `unlit` tests.

Every number is recounted from the maps and the pin, never copied. Expected at the base, for cross-checking only:

| Map | Tests | Mapped | Left | Added |
|---|---|---|---|---|
| `test_paths.md` | 57 | 33 | 24 | 4 |
| `test_projects.md` | 11 | 8 | 3 | 1 |
| `test_db.md` | 79 | 60 | 19 | 21 |
| `test_contention.md` | 6 | 6 | 0 | 0 |
| `test_journal.md` | 39 | 21 | 18 | 10 |
| `test_events.md` | 67 | 64 | 3 | 7 |
| `test_leases.md` | 28 | 22 | 6 | 21 |
| `test_checkpoints.md` | 9 | 4 | 5 | 16 |
| `test_outbox.md` | 14 | 9 | 5 | 10 |
| `test_writer.md` | 85 | 77 | 8 | 32 |
| `test_store.md` | 234 | 222 | 12 | 0 |
| `test_control.md` | 40 | 38 | 2 | 2 |
| `test_replay.md` | 5 | 1 | 4 | 21 |
| `test_queries.md` | 27 | 22 | 5 | 19 |
| `test_cli.md` | 648 | 231 | 417 | 0 |
| `test_cli_read_only.md` | 32 | 26 | 6 | 0 |
| `test_backup.md` | 17 | 17 | 0 | 4 |
| `test_cli_backup.md` | 5 | 5 | 0 | 0 |
| **Total** | 1403 | 866 | 537 | 168 |

Section 6's corrections change verdicts' reasons, not verdicts, so these numbers should hold after them; a different
recount is written as found, and the difference is explained in the commit message.

## 5. `## Milestone 2: findings`

Replaces `### Milestone 2 findings` (README l. 247-665). It is a `##` section, placed right after the milestone-2
table's notes and before `## Not yet brought over`. Its name is not `## Findings`, which milestone 1 already uses: two
headings of one name give the second a `#findings-1` anchor.

### 5.1 Opening

One paragraph: each entry gives the finding in short, then what closes it (section 5.3), then a link to the full text;
the list gathers every finding of every milestone-2 map, one entry each, including those already closed.

### 5.2 The list

- One numbered list, numbered from 1, grouped by map under a bold map name, the maps in section 3's order, each map
  once. The entries of a map are in the order of its own `## Findings` numbers. Where several cards wrote a map's
  findings (as `test_writer.md`, `test_store.md`, `test_cli.md`, `test_cli_read_only.md`), the entry may name its card
  in its text; the grouping is by map, not by card.
- Exactly one entry per numbered finding under each map's `## Findings`, and no other entry. At the base that is 166
  entries: `test_paths.md` 6, `test_projects.md` 3, `test_db.md` 11, `test_contention.md` 4, `test_journal.md` 7,
  `test_events.md` 6, `test_leases.md` 7, `test_checkpoints.md` 6, `test_outbox.md` 7, `test_writer.md` 26,
  `test_store.md` 10, `test_control.md` 10, `test_replay.md` 7, `test_queries.md` 6, `test_cli.md` 29,
  `test_cli_read_only.md` 6, `test_backup.md` 5, `test_cli_backup.md` 2, `outside_proof.md` 8. The base README merges
  `outside_proof.md` Findings 4 and 5 into one entry and has none for its Findings 6 and 8: those become three
  entries.
- Each entry: one or two sentences in its own words that a reader understands without another entry (so no "As item
  N" and no "item 13 below": the entry restates the point, or names the other finding by its map and number), then
  the closer of section 5.3, then the link `[<map>, Finding <n>](<map>#findings)`.

### 5.3 What closes each finding

Every entry ends with exactly one of these closers, chosen by reading the tree, not the map's prose:

| Closer | When |
|---|---|
| `Closed by card \`<id>\`.` | a card of this milestone already proves or removes it; the entry says where (test or file) |
| `Milestone 3.`, `Milestone 4.`, `Milestone 5.` (or two of them, as `Milestones 3 and 5.`) | the code that would prove or remove it belongs to that later milestone; the entry names that code |
| `Milestone 2, the maintainer's call.` | it records a choice made by a card of this milestone that the card flagged for the maintainer; landing the milestone settles it, and nothing is left to close if the maintainer accepts it |
| `None, by design.` | it records a choice or a fact that leaves nothing to close and was not flagged |

No other closer remains. At the base these must be replaced: "Flagged for the maintainer" (with or without "none if
accepted") becomes `Milestone 2, the maintainer's call.`, unless the tree shows a later milestone's code is what
settles it; "Story S6"; "the first card whose application code opens the store"; "Carried to test_db.md Finding 5";
"None." alone; and an entry that gives both "Flagged" and "Closed by".

Known re-decisions, each to be confirmed by reading the tree before it is written:

1. `test_paths.md` Finding 2 and `test_db.md` Finding 5 (README items 2, 14), "no `bootstrap/` code opens `runs.db`
   beside `unlit.db`": `unlit/bootstrap/app.py:251-257` builds `StoreLayout(settings.data_dir)` and
   `RunsDatabase(layout.db_path, ...)`, and `tests/acceptance/test_backup.py:9` seeds `data/unlit/runs.db` through the
   real wiring. If an acceptance test proves the path the wiring opens, the closer is `Closed by card \`<id>\`` (the
   card whose commit added that wiring and test: `67137ec6` for the wiring, `c9e05028` for the backup acceptance test;
   `git log -S` decides); otherwise the entry names what is still unproved.
2. `test_db.md` Finding 11 (README item 20): `read_snapshot` is now used by `unlit/modules/runstore/adapters/db_*_reader.py`;
   no `bootstrap/` code builds `BusyRetry` or `DbRunStore`, whose first application user is the write side
   (`run`, `resume`), milestone 5. The entry says both halves; its closer is `Milestone 5.`.
3. The "no port yet" findings (`test_journal.md` 1, `test_events.md` 1, `test_leases.md` 1, `test_checkpoints.md` 1,
   `test_outbox.md` 1, `test_writer.md` 1, `test_replay.md` 3, `test_queries.md` 3): check
   `unlit/modules/runstore/application/ports/` (at the base: `attempt_files`, `backups`, `events_reader`, `logs_reader`,
   `polls`, `processes`, `repo_folders`, `runs_reader`, `status_reader`, `watch_reader`). If a port now names the
   adapter's work, the closer is `Closed by card \`<id>\``. If no application code uses the adapter and its first
   user will be the write side (`DbRunStore` and what only it calls), the closer is `Milestone 5.`. If its only users
   are other adapters by design (as `RunReplay`, `RunQueries`), it is `None, by design.`. The entry says which.
4. The "no acceptance test shows a recorded run through the real wiring, Story S6" findings (`test_cli.md` 7, 14, 18,
   23, 28; `test_cli_read_only.md` 2, 3, 4, 5, 6): card `f2717cab` proves the recordings' reads in two chained tests,
   not one through the wiring (`outside_proof.md` Finding 2). Each entry says what `f2717cab` proves for its command
   (from `outside_proof.md`'s `## Proved` rows for that command) and closes with
   `Milestone 2, the maintainer's call.`, naming `outside_proof.md` Finding 2 as the open part. A command with no
   driven read in the recordings says so.
5. `test_paths.md` Finding 1, `project_digest`'s callers: `grep` the tree; at the base there is no production caller,
   so `Milestones 3 and 5.` stays.
6. Every "Closed by card" at the base is kept only if the tree still shows it.

### 5.4 Milestone-wide findings of milestone 2

`### Milestone-wide findings` under `## Milestone 2: findings`, after the list, for facts that belong to no single
map, each with its evidence (file and line, or design line). At least:

1. What the wiring builds and what it does not: `unlit/bootstrap/app.py`'s `_runstore` builds the read side only
   (readers, `RunsDatabase`, no `DbRunStore`, `BusyRetry`, `LiveControl` or `JournalFile`); the store's write side,
   its writer thread and its leases are proved by adapter tests only, and reach the running app in milestone 5.
2. Any place where what was built differs from design l. 144 or l. 172 (for example a command of l. 172 with no
   acceptance test). If there is none, one sentence says the check found none.

A finding states a fact and proposes no fix.

## 6. Corrections to the per-file maps

Only these; every other line of the maps stays.

1. **`left` rows naming a card of this milestone.** Every `| left |` row of the eighteen maps whose note names a
   03.2.x card (by id or by number) or "a later card" for work this milestone has done is reworded to its real reason,
   one of the design's (l. 188-190): a private helper whose behaviour a named public test proves; code not brought
   over (design l. 100-101); code of a named later milestone; a source scan `xarch check --strict` holds. At the base
   exploration found two:
   - `test_store.md:253`, `test_checkpoint_from_row_without_floor_columns_has_no_floor:5243`, "private, dropped by
     card `2e6e336b`": becomes "`_checkpoint_from_row` is private; its behaviour is proved by" the `unlit` test(s) of
     `test_checkpoints.md` that read a checkpoint row without a floor (the implementer finds and names them; if none
     does, the row says so and the map gains a finding).
   - `test_replay.md:58`, `test_status_integrity_calls_diverging_through_the_replay_module:143`, "the `status` read
     side is a later card": becomes "guards `am`'s `cli.py` patch seam; `unlit` tests do not patch module names
     (Finding 7)"; `status` is built (card `67137ec6`).
   The check (section 8, M3) is run over every map, not only these two lines.
2. **A per-file finding that is no longer true** (section 5.3, items 1-2 and 6) is rewritten in the same numbered slot
   to say what is true, so the README's link still lands on it.
3. **`Source:` lines.** A map whose `Source:` line lists fewer cards than wrote its rows (at the base `test_cli.md`
   names `67137ec6` only) lists them all, as `test_cli_read_only.md` does.

The commit that makes these changes says, for each map touched, which lines changed and why.

## 7. `## Not yet brought over`, the milestone-2 lines

- Source table: the row `2, \`runstore\` | the read side of \`cli.py\` (\`watch\`, \`logs\`)` is removed: `watch`
  (`81e48b56`) and `logs` (`d47a4cd8`) are built. If the tree shows any other milestone-2 source part not built, it
  takes that row instead.
- The paragraph after the source table that lists what milestone 2 brought over is checked against the tree and made
  whole: it names `cli.py`'s read sides `status`, `runs`, `events`, `logs`, `watch` and `backup` (each with the `am`
  names that came with it, as `status`'s list does), and is one readable sentence or a short list.
- Test-files table: the row `2 | tests/store/test_writer.py, ...` keeps only the pin files that have no map: the
  helpers `tests/store/conftest.py`, `tests/storehelpers.py` (in part, reshaped in `test_contention.md`) and
  `tests/eventlines.py`, each with what became of it (reshaped into a named `unlit` test helper, or not needed), read
  from the tree. If every one of them is accounted for, the row's owner says "2, helpers only".
- The row `2 and 5, split by command | tests/test_cli.py` says its milestone-2 rows (the read commands and `backup`)
  are mapped in `test_cli.md`, and the write commands are milestone 5.
- Every other line of the section stays.

## 8. Observable behaviour and checks

What a reader can rely on after this card:

- **R1.** The README's order: the opening, `## Milestone 1: the files mapped`, `## Findings` (milestone 1),
  `## Milestone 2: the files mapped`, `## Milestone 2: findings`, `## Not yet brought over`. Every `##` heading is
  unique.
- **R2.** Every map of section 3 has exactly one row in the milestone-2 table, and its link opens it; no map in the
  folder lacks a row in one of the two milestone tables.
- **R3.** For each of the eighteen rows, `Tests` equals the pin's count of test functions and `Mapped + Left = Tests`;
  `Added` equals the `added` rows plus the `## Added` bullets; the total row is the column sums.
- **R4.** Every numbered finding of every milestone-2 map has exactly one entry in `## Milestone 2: findings`, with a
  link whose file exists and whose finding number exists in that file's `## Findings`.
- **R5.** Every entry of `## Milestone 2: findings` ends with one closer of section 5.3; the words "Flagged for the
  maintainer", "Story S6" and "first card whose application code" no longer occur in the README's milestone-2 parts.
- **R6.** No `| left |` row of a milestone-2 map names a card of this milestone (by 03.2.x number or by id) or "a later card"; every
  `left` row has a non-empty reason.
- **R7.** The three gates are green, and `git diff --stat` against the base shows only
  `docs/project/engine-test-map/*.md` (plus this spec and its plan).
- **R8.** The README names `am` only as the source; any command or variable of the engine is written `unlit`
  (design l. 112-116).

Error paths:

- A row or finding that only a code change could make true: written as it is, with a finding; the card does not stop.
- A recount that differs from section 4's table: the README holds the recount, and the commit says why.
- A gate that fails on a markdown-only change: stop and say so in the result note; do not work around it.

## 9. Tests

No automated test is added, by design:

| Proof | Tier | Why |
|---|---|---|
| M1: recount Tests / Mapped / Left / Added per map against the pin and the maps (R3) | none (throwaway script under `/tmp`, not committed) | the pin is absent when CI runs tests (design §8), and the card changes no code; a committed test of a document is a new test file no card names |
| M2: the findings check, per map: numbered findings in the map vs entries and links in the README; every entry ends with a closer of section 5.3 (R4, R5) | none (same script) | same |
| M3: every `\| left \|` row of the eighteen maps: non-empty reason, no 03.2.x card id or "later card" (R6) | none (same script) | same |
| M4: README headings unique and in R1's order; every relative link resolves to a file in the folder (R1, R2) | none (same script) | same |
| `uv run pytest -q` | all `pytest` tiers | the gate; proves nothing under `tests/` changed |
| `uv run ruff check` | lint | the gate |
| `uv run xarch check --strict` | architecture | the gate; markdown under `docs/` is no part's code |

The script's output (each check's name with `ok` or the failing names) is pasted into the commit message body or the
result note, so the reviewer sees it ran and can re-run it.

## 10. For the planner: review focus candidates

1. A count copied from this spec or the base README instead of recounted (R3), above all `Added` for maps whose new
   tests are `## Added` bullets, and the total row.
2. A finding lost in the regrouping: `test_writer.md`, `test_store.md`, `test_cli.md` and `test_cli_read_only.md` are
   split across several card groups at the base, and `outside_proof.md`'s Findings 6 and 8 have no entry (R4).
3. A closer copied from the map's prose ("Flagged", "Story S6", "the first card ...") instead of decided from the
   tree (R5, section 5.3's known re-decisions).
4. An "As item N" or "item 13 below" cross-reference left pointing at a number the renumbering changed.
5. A `left` row reworded to a reason that is not true of the tree (for example naming an `unlit` test that does not
   prove a checkpoint row without floor columns); each reworded row's named test is checked to exist.

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `/tmp/bd952ca5/check_test_map.py` | create, never committed | M1 recount, M3 `left` rows, SRC `Source:` lines; with the README: M4 headings and links, R3 table, M2 findings entries, R5 stale closers |
| `/tmp/bd952ca5/apply_map_corrections.py` | create, never committed | spec 6.1-6.3: the exact-text edits of eight maps |
| `/tmp/bd952ca5/m2_block.md` | create, never committed | the new text from `## Milestone 2: the files mapped` up to `## Not yet brought over` |
| `/tmp/bd952ca5/build_readme.py` | create, never committed | puts the block in place and edits the four milestone-2 lines of `## Not yet brought over` |
| `docs/project/engine-test-map/test_events.md`, `test_leases.md`, `test_queries.md`, `test_cli.md` | modify | `Source:` line lists every card that wrote rows (spec 6.3) |
| `docs/project/engine-test-map/test_store.md` | modify | the `_checkpoint_from_row` `left` row's reason (spec 6.1) |
| `docs/project/engine-test-map/test_replay.md` | modify | the `cli.py` patch-seam `left` row's reason (spec 6.1) |
| `docs/project/engine-test-map/test_paths.md` | modify | Finding 2 rewritten: the wiring and its acceptance test exist (spec 6.2, 5.3 item 1) |
| `docs/project/engine-test-map/test_db.md` | modify | Finding 5 (same as `test_paths.md` 2) and Finding 11 (`read_snapshot` used; `BusyRetry`/`DbRunStore` milestone 5) (spec 6.2, 5.3 items 1-2) |
| `docs/project/engine-test-map/README.md` | modify | milestone-2 table and notes, `## Milestone 2: findings`, milestone-2 lines of `## Not yet brought over` |

What the planner found in the tree, which decides the edits above:

- Base recount (the checker): every row equals spec section 4's table, and the total is 1403 / 866 / 537 / 168.
- `left` rows naming a card of this milestone or "a later card": exactly the two of spec 6.1 (M3 at the base).
- `Source:` lines short of spec section 3's card list: `test_events.md` (lacks `957604eb`), `test_leases.md` (lacks `0eefeca7`), `test_queries.md` (lacks `301fb10c`, `957604eb`), `test_cli.md` (lacks four).
- `unlit/bootstrap/app.py:251-343` (`_runstore`) builds `StoreLayout(settings.data_dir)` and `RunsDatabase(layout.db_path, ids)`; `unlit.db` is opened at `app.py:103` in the same `settings.data_dir`. `tests/acceptance/test_status.py:95-101`, row `newer-runs-db`, seeds `data/unlit/runs.db` (`settings.data_dir` is `XDG_DATA_HOME/unlit`, `tests/acceptance/conftest.py:12`) and the built app refuses that very path. `git log -S'StoreLayout(settings.data_dir)' -- unlit/bootstrap/app.py` and `git log -S'newer-runs-db' -- tests/acceptance/test_status.py` both give `9418282` (card `67137ec6`).
- `_runstore` builds no `DbRunStore`, `BusyRetry`, `DbRunRows`, `DbCheckpoints`, `DbOutbox`, `LiveControl` or `JournalFile`. `read_snapshot` is used by `unlit/modules/runstore/adapters/db_*_reader.py`.
- Users in `unlit/`: `JournalFile` none; `DbCheckpoints`, `DbOutbox`, `BusyRetry`, `DbRunRows` only `DbRunStore`; `DbEvents` `DbRunStore` and the readers; `DbLeases` `DbRunStore`, `DbStatusReader`, `DbRunsReader`; `RunReplay` `DbRunStore`, `DbStatusReader`; `RunQueries` `DbRunStore` and the readers; `DbRunStore` only `LiveControl`. In the pin, only `migrate.py` reads a journal file.
- `unlit/modules/runstore/application/ports/processes.py` (`Processes`, `host`, `alive`) came with `238e201` (card `67137ec6`); the wiring hands it `LocalProcesses` (`app.py:296`).
- `project_digest` has no caller in `unlit/` outside its own module.
- `outside_proof.md`'s `## Proved` rows by command: `status` 82, `runs` 50, `events` 97, `logs` 80 (sum 309); `watch` has none (its closing list sets `watch` and `watch --follow` aside).
- `test_cli.md`: 417 `left` rows, 415 of them naming milestone 5; the other two are Finding 20's `LogsSelection` row and the `export` half of `:12434`.
- Pin helpers: `tests/storehelpers.py`'s only users outside `tests/e2e/` are `tests/store/test_contention.py`, reshaped whole into `tests/soak/runstore/test_contention.py` (`_HOLDER`, `_hold`, `_release`, `_reap`); `tests/store/conftest.py`'s fixtures are `_client`, `_pair`, `_projects` in each adapter test; `tests/eventlines.py`'s `run_lines`/`journal_file` are `DbEvents.run_lines`/`StoreLayout.journal_path` (`test_writer.md:129-130`).
- Every test that a kept "Closed by card" names exists in `tests/` (the planner grepped each `def`).

---

### Task 1: The checker, and the corrections to the per-file maps

**Files:**
- Create (outside the worktree, never committed): `/tmp/bd952ca5/check_test_map.py`, `/tmp/bd952ca5/apply_map_corrections.py`
- Modify: `docs/project/engine-test-map/test_events.md:3`, `test_leases.md:3`, `test_queries.md:3`, `test_cli.md:3` (`Source:` lines)
- Modify: `docs/project/engine-test-map/test_store.md:253`, `docs/project/engine-test-map/test_replay.md:58` (`left` rows)
- Modify: `docs/project/engine-test-map/test_paths.md:10-12` (Finding 2), `docs/project/engine-test-map/test_db.md:18-20` (Finding 5), `test_db.md:33-35` (Finding 11)

**Interfaces:**
- Consumes: nothing.
- Produces: `python3 -I /tmp/bd952ca5/check_test_map.py <worktree> <pin> [--maps-only]`. It prints `M1 recount: ok|FAIL`, then the recount table (`| Map | Tests | Mapped | Left | Added |`, one row per map in spec section 3 order, then `| total | … |`), then `M3 left rows:`, `SRC source lines:`. Without `--maps-only` it also prints `M4 headings and links:`, `R3 milestone-2 table:`, `entries: <n>`, `M2 findings entries:`, `R5 stale closers:`. Each failing check lists its failures, indented. The last line is `ALL OK 0` or `FAIL <n>`, and the exit code is 0 only on `ALL OK`. Task 2 uses it unchanged.

- [ ] **Step 1: Write the checker**

`mkdir -p /tmp/bd952ca5`, then create `/tmp/bd952ca5/check_test_map.py` with exactly this content:

```python
"""Throwaway check of docs/project/engine-test-map, milestone 2 (card bd952ca5). Never committed.

Usage: python3 -I /tmp/bd952ca5/check_test_map.py <worktree> <pin> [--maps-only]
Prints one line per check (`ok` or the failing names), the recounted table, then `ALL OK 0` or `FAIL <n>`.
--maps-only runs M1's recount, M3 and SRC (the per-file checks) and skips the README checks.
"""

import ast
import re
import sys
from pathlib import Path

WORKTREE = Path(sys.argv[1])
PIN = Path(sys.argv[2])
MAPS_ONLY = "--maps-only" in sys.argv[3:]
FOLDER = WORKTREE / "docs/project/engine-test-map"
README = FOLDER / "README.md"

# Spec section 3, in order: map, pin test file, cards that wrote rows.
MAPS = [
    ("test_paths", "tests/test_paths.py", ["182836c9"]),
    ("test_projects", "tests/store/test_projects.py", ["182836c9"]),
    ("test_db", "tests/store/test_db.py", ["37cf6efa", "36516290"]),
    ("test_contention", "tests/store/test_contention.py", ["36516290"]),
    ("test_journal", "tests/store/test_journal.py", ["0a1acfbb"]),
    ("test_events", "tests/store/test_events.py", ["3a2200ef", "957604eb"]),
    ("test_leases", "tests/store/test_leases.py", ["67ce9cf4", "0eefeca7", "8842d47a", "ec1565e2"]),
    ("test_checkpoints", "tests/store/test_checkpoints.py", ["2e6e336b", "8842d47a"]),
    ("test_outbox", "tests/store/test_outbox.py", ["2e6e336b", "8842d47a"]),
    ("test_writer", "tests/store/test_writer.py", ["0eefeca7", "fcd8d458", "8842d47a", "ec1565e2", "599ac420"]),
    ("test_store", "tests/test_store.py", ["0eefeca7", "fcd8d458", "8842d47a", "ec1565e2", "599ac420"]),
    ("test_control", "tests/test_control.py", ["ec1565e2"]),
    ("test_replay", "tests/store/test_replay.py", ["9273e8a7"]),
    ("test_queries", "tests/store/test_queries.py", ["4f9f6e54", "301fb10c", "957604eb"]),
    ("test_cli", "tests/test_cli.py", ["67137ec6", "301fb10c", "957604eb", "d47a4cd8", "81e48b56"]),
    ("test_cli_read_only", "tests/test_cli_read_only.py", ["67137ec6", "301fb10c", "957604eb", "d47a4cd8", "81e48b56"]),
    ("test_backup", "tests/store/test_backup.py", ["c9e05028"]),
    ("test_cli_backup", "tests/test_cli_backup.py", ["c9e05028"]),
]
FINDING_MAPS = [m for m, _, _ in MAPS] + ["outside_proof"]
M2_CARDS = sorted({c for _, _, cs in MAPS for c in cs} | {"f2717cab", "bd952ca5"})
CLOSER = re.compile(
    r"(Closed by card `[0-9a-f]{8}`\.|Milestone [345]\.|Milestones [345] and [345]\."
    r"|Milestone 2, the maintainer's call\.|None, by design\.)$"
)
STALE = ("Flagged for the maintainer", "Story S6", "first card whose application code")
CROSSREF = re.compile(r"\b(As item \d+|items? \d+ (?:above|below)|as item \d+)", re.IGNORECASE)
HEADINGS = [
    "# The engine test map",
    "## Milestone 1: the files mapped",
    "## Findings",
    "## Milestone 2: the files mapped",
    "## Milestone 2: findings",
    "## Not yet brought over",
]

failures = 0


def report(name: str, bad: list[str]) -> None:
    global failures
    if bad:
        failures += 1
        print(f"{name}: FAIL")
        for item in bad:
            print(f"    {item}")
    else:
        print(f"{name}: ok")


def pin_tests(path: Path) -> int:
    """Module-level and class-level `test_` functions, by the AST, so text inside a string is not counted."""
    tree = ast.parse(path.read_text())
    count = 0
    for node in tree.body:
        items = node.body if isinstance(node, ast.ClassDef) else [node]
        for item in items:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                count += 1
    return count


def section(text: str, heading: str) -> list[str]:
    """The lines under `heading` (a `## ` line) up to the next `## ` line."""
    out: list[str] = []
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip() == heading
            continue
        if inside:
            out.append(line)
    return out


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def table_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if line.startswith("|") and not line.startswith("|---"):
            row = cells(line)
            if row and row[0] not in ("`am` test", "am test"):
                rows.append(row)
    return rows


def numbered(lines: list[str]) -> list[int]:
    return [int(m.group(1)) for line in lines if (m := re.match(r"^(\d+)\. ", line))]


# M1: recount.
recount: dict[str, tuple[int, int, int, int]] = {}
m1_bad: list[str] = []
for name, pin_file, _ in MAPS:
    text = (FOLDER / f"{name}.md").read_text()
    rows = table_rows(section(text, "## Tests"))
    verdicts = [r[1] for r in rows]
    unknown = [v for v in verdicts if v not in {"moved", "reshaped", "carried", "left", "added"}]
    if unknown:
        m1_bad.append(f"{name}: unknown verdicts {sorted(set(unknown))}")
    added_rows = verdicts.count("added")
    left = verdicts.count("left")
    mapped = len(verdicts) - left - added_rows
    bullets = sum(1 for line in section(text, "## Added") if line.startswith("- "))
    tests = pin_tests(PIN / pin_file)
    if mapped + left != tests:
        m1_bad.append(f"{name}: mapped {mapped} + left {left} != pin tests {tests}")
    recount[name] = (tests, mapped, left, added_rows + bullets)
report("M1 recount", m1_bad)

print("| Map | Tests | Mapped | Left | Added |")
totals = [0, 0, 0, 0]
for name, _, _ in MAPS:
    values = recount[name]
    totals = [a + b for a, b in zip(totals, values)]
    print(f"| {name}.md | " + " | ".join(str(v) for v in values) + " |")
print("| total | " + " | ".join(str(v) for v in totals) + " |")

# M3: every `left` row has a reason and names no card of this milestone and no "later card".
m3_bad: list[str] = []
for name, _, _ in MAPS:
    text = (FOLDER / f"{name}.md").read_text()
    for row in table_rows(section(text, "## Tests")):
        if len(row) < 4 or row[1] != "left":
            continue
        note = row[3]
        if not note:
            m3_bad.append(f"{name}: {row[0]}: empty reason")
        if re.search(r"03\.2\.\d", note) or any(c in note for c in M2_CARDS) or re.search(r"later card", note, re.I):
            m3_bad.append(f"{name}: {row[0]}: {note[:110]}")
report("M3 left rows", m3_bad)

# SRC: each map's `Source:` line names every card of spec section 3.
src_bad: list[str] = []
for name, _, cards in MAPS:
    source = next(line for line in (FOLDER / f"{name}.md").read_text().splitlines() if line.startswith("Source:"))
    missing = [c for c in cards if c not in source]
    if missing:
        src_bad.append(f"{name}: Source: lacks {missing}")
report("SRC source lines", src_bad)

if not MAPS_ONLY:
    readme = README.read_text()
    lines = readme.splitlines()

    # M4a: headings unique and in R1's order.
    tops = [line.strip() for line in lines if re.match(r"^#{1,2} ", line)]
    m4_bad = []
    if tops != HEADINGS:
        m4_bad.append(f"top headings are {tops}")
    if len(set(tops)) != len(tops):
        m4_bad.append("a `#`/`##` heading repeats")
    # M4b: every relative link resolves to a file of the folder.
    for target in re.findall(r"\]\(([^)#:]+\.md)(?:#[^)]*)?\)", readme):
        if not (FOLDER / target).is_file():
            m4_bad.append(f"link to missing {target}")
    # R2: every map of the folder has a row in one of the two milestone tables; each section-3 map in the M2 table.
    table_links = set(re.findall(r"^\| \[([a-z_]+\.md)\]\(", readme, re.M))
    for path in FOLDER.glob("*.md"):
        if path.name != "README.md" and path.name not in table_links:
            m4_bad.append(f"{path.name} has no table row")
    report("M4 headings and links", m4_bad)

    # R3: the milestone-2 table equals the recount, in section-3 order, with the total after test_cli_backup.
    r3_bad = []
    m2_table = [cells(line) for line in section(readme, "## Milestone 2: the files mapped") if line.startswith("| ")]
    m2_table = [r for r in m2_table if r[0] != "Map"]
    expected_order = [f"{n}.md" for n, _, _ in MAPS] + ["**Total**", "outside_proof.md"]
    got_order = [re.sub(r"^\[([^]]+)\].*", r"\1", r[0]) for r in m2_table]
    if got_order != expected_order:
        r3_bad.append(f"rows are {got_order}")
    for row in m2_table:
        key = re.sub(r"^\[([^]]+)\].*", r"\1", row[0]).removesuffix(".md")
        want = tuple(totals) if key == "**Total**" else recount.get(key)
        if want is None:
            continue
        got = tuple(int(x) if x.isdigit() else x for x in row[3:7])
        if got != want:
            r3_bad.append(f"{key}: README {got} != recount {want}")
    report("R3 milestone-2 table", r3_bad)

    # M2 / R4 / R5: one entry per numbered finding, numbered from 1, each ending in a closer, then its link.
    body = section(readme, "## Milestone 2: findings")
    list_lines: list[str] = []
    for line in body:
        if line.startswith("### "):
            break
        list_lines.append(line)
    entries: list[tuple[int, str]] = []
    for line in list_lines:
        m = re.match(r"^(\d+)\. (.*)", line)
        if m:
            entries.append((int(m.group(1)), m.group(2)))
        elif entries and line.startswith("   ") and line.strip():
            entries[-1] = (entries[-1][0], entries[-1][1] + " " + line.strip())
    r4_bad = []
    if [n for n, _ in entries] != list(range(1, len(entries) + 1)):
        r4_bad.append("entries are not numbered 1..N in order")
    seen: dict[str, list[int]] = {m: [] for m in FINDING_MAPS}
    for number, text in entries:
        link = re.search(r"\[([a-z_]+)\.md, Finding (\d+)\]\(([a-z_]+)\.md#findings\)$", text)
        if not link or link.group(1) != link.group(3) or link.group(1) not in seen:
            r4_bad.append(f"entry {number}: no single link `[<map>.md, Finding <n>](<map>.md#findings)` at its end")
            continue
        seen[link.group(1)].append(int(link.group(2)))
        before = text[: link.start()].rstrip()
        if not CLOSER.search(before):
            r4_bad.append(f"entry {number}: no closer of spec 5.3 before the link: ...{before[-70:]}")
        if CROSSREF.search(before):
            r4_bad.append(f"entry {number}: cross-reference by item number")
    order = []
    for line in list_lines:
        m = re.match(r"^\*\*([a-z_]+)\.md\*\*$", line.strip())
        if m:
            order.append(m.group(1))
    if order != FINDING_MAPS:
        r4_bad.append(f"map groups are {order}")
    for name in FINDING_MAPS:
        want = numbered(section((FOLDER / f"{name}.md").read_text(), "## Findings"))
        if seen[name] != want:
            r4_bad.append(f"{name}: README links Findings {seen[name]}, map has {want}")
    print(f"entries: {len(entries)}")
    report("M2 findings entries", r4_bad)

    # R5: the stale closers no longer occur in the milestone-2 parts.
    m2_text = "\n".join(
        section(readme, "## Milestone 2: the files mapped") + section(readme, "## Milestone 2: findings")
    )
    report("R5 stale closers", [s for s in STALE if s in m2_text])

print("ALL OK 0" if failures == 0 else f"FAIL {failures}")
sys.exit(0 if failures == 0 else 1)
```

- [ ] **Step 2: Run it on the maps to see M3 and SRC fail at the base**

Run: `python3 -I /tmp/bd952ca5/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin --maps-only`
Expected: `M1 recount: ok`; the table equals spec section 4's (total `| total | 1403 | 866 | 537 | 168 |`); then

```
M3 left rows: FAIL
    test_store: `test_checkpoint_from_row_without_floor_columns_has_no_floor:5243`: `_checkpoint_from_row` without floor columns: private, dropped by card `2e6e336b`
    test_replay: `test_status_integrity_calls_diverging_through_the_replay_module:143`: guards `am`'s `cli.py` patch seam; the `status` read side is a later card, and `unlit` tests do not patch modu
SRC source lines: FAIL
    test_events: Source: lacks ['957604eb']
    test_leases: Source: lacks ['0eefeca7']
    test_queries: Source: lacks ['301fb10c', '957604eb']
    test_cli: Source: lacks ['301fb10c', '957604eb', 'd47a4cd8', '81e48b56']
FAIL 2
```

If the table differs from spec section 4, do not edit the checker to match: the recount is what the README will hold. Write the difference and its reason into Task 2's commit message (spec section 8, error paths).

- [ ] **Step 3: Write and run the corrections script**

Create `/tmp/bd952ca5/apply_map_corrections.py` with exactly this content:

```python
"""Throwaway: the per-file map corrections of card bd952ca5 (spec section 6). Never committed.

Usage: python3 -I /tmp/bd952ca5/apply_map_corrections.py <worktree>
Each edit must match its old text exactly once, or the script stops before writing anything.
"""

import sys
from pathlib import Path

FOLDER = Path(sys.argv[1]) / "docs/project/engine-test-map"

EDITS: list[tuple[str, str, str]] = [
    # 6.3: Source lines list every card that wrote rows (spec section 3).
    (
        "test_events.md",
        "Source: `am` at `74cc2a0`, `tests/store/test_events.py`. Card `3a2200ef`.",
        "Source: `am` at `74cc2a0`, `tests/store/test_events.py`. Cards `3a2200ef`, `957604eb`.",
    ),
    (
        "test_leases.md",
        "Source: `am` at `74cc2a0`, `tests/store/test_leases.py`. Cards `67ce9cf4`, `8842d47a`, `ec1565e2`.",
        "Source: `am` at `74cc2a0`, `tests/store/test_leases.py`. Cards `67ce9cf4`, `0eefeca7`, `8842d47a`, `ec1565e2`.",
    ),
    (
        "test_queries.md",
        "Source: `am` at `74cc2a0`, `tests/store/test_queries.py`. Card `4f9f6e54`.",
        "Source: `am` at `74cc2a0`, `tests/store/test_queries.py`. Cards `4f9f6e54`, `301fb10c`, `957604eb`.",
    ),
    (
        "test_cli.md",
        "Source: `am` at `74cc2a0`, `tests/test_cli.py`. Card `67137ec6`.",
        "Source: `am` at `74cc2a0`, `tests/test_cli.py`. Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`.",
    ),
    # 6.1: `left` rows that named a card of this milestone or "a later card".
    (
        "test_store.md",
        "| `test_checkpoint_from_row_without_floor_columns_has_no_floor:5243` | left |  | `_checkpoint_from_row` without"
        " floor columns: private, dropped by card `2e6e336b` |",
        "| `test_checkpoint_from_row_without_floor_columns_has_no_floor:5243` | left |  | `_checkpoint_from_row` is"
        " private; its behaviour, a row with no floor reads as `floor=None`, is proved by"
        " `tests/modules/runstore/adapters/test_db_checkpoints.py::test_latest_checkpoint_carries_its_floor` and"
        " `S::test_floored_and_floorless_rows_of_one_card_read_back_per_seq`; every `unlit` checkpoint reader selects the"
        " floor columns, so no row lacks them |",
    ),
    (
        "test_replay.md",
        "| `test_status_integrity_calls_diverging_through_the_replay_module:143` | left | | guards `am`'s `cli.py` patch"
        " seam; the `status` read side is a later card, and `unlit` tests do not patch module names (Finding 7) |",
        "| `test_status_integrity_calls_diverging_through_the_replay_module:143` | left | | guards `am`'s `cli.py` patch"
        " seam; `unlit` tests do not patch module names (Finding 7) |",
    ),
    # 6.2: per-file findings that are no longer true, rewritten in their own numbered slot.
    (
        "test_paths.md",
        "2. No `unlit` code yet builds `StoreLayout(settings.data_dir)`, so no test proves that `runs.db` lands beside\n"
        "   `unlit.db` in the built app. Closed by the milestone-2 card that first opens `runs.db` (the `store/db.py` card);\n"
        "   carried to [test_db.md](test_db.md) Finding 5.\n",
        "2. `_runstore` in `unlit/bootstrap/app.py:251-343` builds `StoreLayout(settings.data_dir)` and opens `runs.db`\n"
        "   there, the folder where `unlit.db` is opened (`app.py:103`). `tests/acceptance/test_status.py::test_status` row\n"
        "   `newer-runs-db` seeds `data/unlit/runs.db` and the built app refuses that very file, so `runs.db` beside\n"
        "   `unlit.db` is proved through the real wiring. Closed by card `67137ec6`; the same as\n"
        "   [test_db.md](test_db.md) Finding 5.\n",
    ),
    (
        "test_db.md",
        "5. No `bootstrap/` code builds `RunsDatabase(StoreLayout(settings.data_dir).db_path, ...)`: no test proves `runs.db`\n"
        "   is opened beside `unlit.db` in the built app. Carries `test_paths.md` Finding 2 forward; closed by the first card\n"
        "   whose application code opens the store.\n",
        "5. `_runstore` in `unlit/bootstrap/app.py:251-343` builds `RunsDatabase(StoreLayout(settings.data_dir).db_path,\n"
        "   ids)`, in the folder where `unlit.db` is opened (`app.py:103`). `tests/acceptance/test_status.py::test_status` row\n"
        "   `newer-runs-db` seeds `data/unlit/runs.db` and the built app refuses that file by name, so `runs.db` is proved to\n"
        "   be opened beside `unlit.db`. Carries `test_paths.md` Finding 2 forward. Closed by card `67137ec6`.\n",
    ),
    (
        "test_db.md",
        "11. `BusyRetry` and `immediate` are used by `DbRunStore` (card `0eefeca7`), which takes the `BusyRetry` it is given;\n"
        "    `read_snapshot` still has no user, and no `bootstrap/` code builds `BusyRetry` yet: the first card whose\n"
        "    application code opens the store. None, by design.\n",
        "11. `BusyRetry` and `immediate` are used by `DbRunStore` (card `0eefeca7`), which takes the `BusyRetry` it is given.\n"
        "    `read_snapshot` is used by the read side's adapters (`unlit/modules/runstore/adapters/db_*_reader.py`). No\n"
        "    `bootstrap/` code builds `BusyRetry` or `DbRunStore`: `_runstore` (`unlit/bootstrap/app.py:251-343`) builds the\n"
        "    read side only, and their first application user is the write side (`run`, `resume`). Milestone 5.\n",
    ),
]

texts: dict[str, str] = {}
for name, old, new in EDITS:
    text = texts.setdefault(name, (FOLDER / name).read_text())
    count = text.count(old)
    if count != 1:
        sys.exit(f"{name}: expected the old text once, found it {count} times:\n{old}")
    texts[name] = text.replace(old, new)
for name, text in texts.items():
    (FOLDER / name).write_text(text)
    print(f"wrote {name}")
```

Run: `python3 -I /tmp/bd952ca5/apply_map_corrections.py "$PWD"`
Expected: eight `wrote …` lines (`test_events.md`, `test_leases.md`, `test_queries.md`, `test_cli.md`, `test_store.md`, `test_replay.md`, `test_paths.md`, `test_db.md`). If it exits with "expected the old text once", the map changed since planning: read the named lines, fix only that edit's old text in the script, and re-run (`git checkout -- docs/project/engine-test-map` first if some file was already written; the script writes only after every edit matched, so normally nothing was).

- [ ] **Step 4: Check that the tests the reworded row names exist, and that nothing else changed**

Run:

```bash
grep -n "def test_latest_checkpoint_carries_its_floor\b" tests/modules/runstore/adapters/test_db_checkpoints.py
grep -n "def test_floored_and_floorless_rows_of_one_card_read_back_per_seq\b" tests/modules/runstore/adapters/test_db_run_store.py
grep -n '`S` is' docs/project/engine-test-map/test_store.md
git diff --stat
```

Expected: one `def` line from each of the first two greps. The third shows that `test_store.md` defines `S` as `tests/modules/runstore/adapters/test_db_run_store.py`. `git diff --stat` lists exactly the eight maps, and the four `Source:` changes are one line each.

- [ ] **Step 5: Run the checker on the maps to see them pass**

Run: `python3 -I /tmp/bd952ca5/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin --maps-only`
Expected: `M1 recount: ok`, the same table as Step 2, `M3 left rows: ok`, `SRC source lines: ok`, `ALL OK 0`.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_events.md docs/project/engine-test-map/test_leases.md \
  docs/project/engine-test-map/test_queries.md docs/project/engine-test-map/test_cli.md \
  docs/project/engine-test-map/test_store.md docs/project/engine-test-map/test_replay.md \
  docs/project/engine-test-map/test_paths.md docs/project/engine-test-map/test_db.md
git commit -F - <<'EOF'
Engine test map: milestone-2 maps corrected against the tree (bd952ca5)

- test_events.md, test_leases.md, test_queries.md, test_cli.md: the Source: line lists every
  card that wrote rows (spec 6.3): + 957604eb; + 0eefeca7; + 301fb10c, 957604eb; + 301fb10c,
  957604eb, d47a4cd8, 81e48b56.
- test_store.md: the _checkpoint_from_row left row named card 2e6e336b; its reason is now the
  private helper whose behaviour test_db_checkpoints.py::test_latest_checkpoint_carries_its_floor
  and S::test_floored_and_floorless_rows_of_one_card_read_back_per_seq prove (spec 6.1).
- test_replay.md: the cli.py patch-seam left row said "the status read side is a later card";
  status is built, so the reason is the patch seam alone (spec 6.1).
- test_paths.md Finding 2, test_db.md Finding 5: bootstrap/app.py's _runstore opens runs.db in
  settings.data_dir, proved by tests/acceptance/test_status.py row newer-runs-db; closed by
  card 67137ec6 (spec 6.2).
- test_db.md Finding 11: read_snapshot is used by the readers; BusyRetry and DbRunStore are
  built by no bootstrap code until the write side, milestone 5 (spec 6.2).

Checker (/tmp/bd952ca5/check_test_map.py --maps-only): M1 recount ok, M3 left rows ok,
SRC source lines ok, ALL OK 0.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

### Task 2: The README's milestone-2 parts

**Files:**
- Create (outside the worktree, never committed): `/tmp/bd952ca5/m2_block.md`, `/tmp/bd952ca5/build_readme.py`
- Modify: `docs/project/engine-test-map/README.md:218-665` (replaced by the block), and in `## Not yet brought over` lines 677 (removed), 688-692 (the milestone-2 paragraph), 699 and 703 (two test-file rows)

**Interfaces:**
- Consumes: `/tmp/bd952ca5/check_test_map.py` from Task 1 (unchanged), and Task 1's corrected maps (the block's entries 2, 14 and 20 restate their rewritten Findings).
- Produces: the finished README; nothing later depends on it.

- [ ] **Step 1: Run the full checker to see the README checks fail**

Run: `python3 -I /tmp/bd952ca5/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin | grep -v '^| '`
Expected: `M1 recount: ok`, `M3 left rows: ok`, `SRC source lines: ok`, then `M4 headings and links: FAIL` (the top headings lack `## Milestone 2: findings`), `R3 milestone-2 table: FAIL` (no `**Total**` row), `entries: 0`, `M2 findings entries: FAIL` (every map: `README links Findings []`), `R5 stale closers: FAIL` (`Flagged for the maintainer`, `Story S6`, `first card whose application code`), `FAIL 4`.

- [ ] **Step 2: Write the milestone-2 block**

Create `/tmp/bd952ca5/m2_block.md` with exactly the content below (it ends with one blank line, so `## Not yet brought over` follows a blank line). Its table numbers are the planner's recount. If Task 1, Step 2's recount differed, change the table and the `**Total**` row to the recount before going on.

````markdown
## Milestone 2: the files mapped

Counted as in milestone 1 (the rules above milestone 1's table), with one difference: milestone 2's maps list their
new `unlit` tests in each map's `## Added` section, one bullet each, so `Added` counts the rows with the verdict
`added` in `## Tests` plus the bullets of `## Added`.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_paths.md](test_paths.md) | `tests/test_paths.py` | `182836c9` | 57 | 33 | 24 | 4 |
| [test_projects.md](test_projects.md) | `tests/store/test_projects.py` | `182836c9` | 11 | 8 | 3 | 1 |
| [test_db.md](test_db.md) | `tests/store/test_db.py` | `37cf6efa`, `36516290` | 79 | 60 | 19 | 21 |
| [test_contention.md](test_contention.md) | `tests/store/test_contention.py` | `36516290` | 6 | 6 | 0 | 0 |
| [test_journal.md](test_journal.md) | `tests/store/test_journal.py` | `0a1acfbb` | 39 | 21 | 18 | 10 |
| [test_events.md](test_events.md) | `tests/store/test_events.py` | `3a2200ef`, `957604eb` | 67 | 64 | 3 | 7 |
| [test_leases.md](test_leases.md) | `tests/store/test_leases.py` | `67ce9cf4`, `0eefeca7`, `8842d47a`, `ec1565e2` | 28 | 22 | 6 | 21 |
| [test_checkpoints.md](test_checkpoints.md) | `tests/store/test_checkpoints.py` | `2e6e336b`, `8842d47a` | 9 | 4 | 5 | 16 |
| [test_outbox.md](test_outbox.md) | `tests/store/test_outbox.py` | `2e6e336b`, `8842d47a` | 14 | 9 | 5 | 10 |
| [test_writer.md](test_writer.md) | `tests/store/test_writer.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420` | 85 | 77 | 8 | 32 |
| [test_store.md](test_store.md) | `tests/test_store.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420` | 234 | 222 | 12 | 0 |
| [test_control.md](test_control.md) | `tests/test_control.py` | `ec1565e2` | 40 | 38 | 2 | 2 |
| [test_replay.md](test_replay.md) | `tests/store/test_replay.py` | `9273e8a7` | 5 | 1 | 4 | 21 |
| [test_queries.md](test_queries.md) | `tests/store/test_queries.py` | `4f9f6e54`, `301fb10c`, `957604eb` | 27 | 22 | 5 | 19 |
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 648 | 231 | 417 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 32 | 26 | 6 | 0 |
| [test_backup.md](test_backup.md) | `tests/store/test_backup.py` | `c9e05028` | 17 | 17 | 0 | 4 |
| [test_cli_backup.md](test_cli_backup.md) | `tests/test_cli_backup.py` | `c9e05028` | 5 | 5 | 0 | 0 |
| **Total** | | | 1403 | 866 | 537 | 168 |
| [outside_proof.md](outside_proof.md) | — (the recordings of milestone 0) | `f2717cab` | — | 309 | 81 | 0 |

The `outside_proof.md` row counts reads, not tests, and is not summed in the total: it maps no `am` test file, so
`Tests` is `—`; `Mapped` is its 309 driven reads and `Left` its 81 reads not proved (69 `NOT_PROVED` entries).

Of `test_cli.md`'s 417 `left` rows, 415 are the write commands (`run`, `resume`, `pause`, `cancel`, `reset`) and their
error envelope, left for milestone 5; the other two give their own reasons.

The `left` rows of `test_store.md`, `test_db.md`, `test_journal.md` and `test_cli_read_only.md` that test migration,
the migration marker, the verbatim reader or `export` are left because that code is not brought over (design
l. 100-101).

The source-scan rows `left` across the store maps are held by `xarch check --strict`.

`test_contention.md`'s rows run in the soak tier (`uv run pytest tests/soak -q`), outside the gate.

## Milestone 2: findings

Each entry gives the finding in short, then what closes it, then a link to the full text. The list gathers every
finding of every milestone-2 map, one entry each, including those already closed. "Closed by card" names the card of
this milestone that proves or removes it; "Milestone 3", "Milestone 4" or "Milestone 5" names the later milestone whose
code proves or removes it; "Milestone 2, the maintainer's call" marks a choice a card of this milestone flagged for the
maintainer, which landing the milestone settles; "None, by design" marks a choice or a fact that leaves nothing to
close.

**test_paths.md**

1. `project_digest` no longer resolves its argument, and no production code calls it yet, so no test proves that a
   caller resolves first; its callers are `harness`'s lock paths and the board-run logs. Milestones 3 and 5.
   [test_paths.md, Finding 1](test_paths.md#findings)
2. `_runstore` in `unlit/bootstrap/app.py` builds `StoreLayout(settings.data_dir)`, and
   `tests/acceptance/test_status.py`'s `newer-runs-db` row proves through the built app that `runs.db` is opened
   beside `unlit.db`. Closed by card `67137ec6`. [test_paths.md, Finding 2](test_paths.md#findings)
3. The data folder is `unlit` and the default backup `backups/unlit-<stamp>.db`; milestone 0's recordings show the `am`
   names, which the outside proof keeps as the events hold them. None, by design.
   [test_paths.md, Finding 3](test_paths.md#findings)
4. `highest_attempt` creates the run's folder and counts a plain file; `recorded_attempts` does neither. Carried and
   pinned. None, by design. [test_paths.md, Finding 4](test_paths.md#findings)
5. A naive `now` is read as local time; not pinned. None, by design. [test_paths.md, Finding 5](test_paths.md#findings)
6. `data_dir()` is split between `Settings` and `LocalRunTree`. None, by design.
   [test_paths.md, Finding 6](test_paths.md#findings)

**test_projects.md**

7. `resolve` is renamed `register`. None, by design. [test_projects.md, Finding 1](test_projects.md#findings)
8. `DbProjects` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back. None, by
   design. [test_projects.md, Finding 2](test_projects.md#findings)
9. The `DbProjects` tests open `runs.db` with `RUN_PROJECTS` only; `DbProjects` on the file `RunsDatabase` creates is
   proved through `DbRunStore.open` (`test_db_run_store.py::test_open_registers_the_project_once_per_repo`). Closed by
   card `0eefeca7`. [test_projects.md, Finding 3](test_projects.md#findings)

**test_db.md**

10. `_ADDED_COLUMNS` is not brought over: a `runs.db` lacking `phases.detail` or `runs.milestone_id` would not gain
    them. Milestone 2, the maintainer's call. [test_db.md, Finding 1](test_db.md#findings)
11. `RunsDatabase` is given the file; `open_db` has no `root`. None, by design.
    [test_db.md, Finding 2](test_db.md#findings)
12. The WAL retry's clock and sleep are injected; the tests count pauses. None, by design.
    [test_db.md, Finding 3](test_db.md#findings)
13. `DbProjects` on a `RunsDatabase` file is proved through `DbRunStore.open`
    (`test_db_run_store.py::test_open_registers_the_project_once_per_repo`). Closed by card `0eefeca7`.
    [test_db.md, Finding 4](test_db.md#findings)
14. `_runstore` in `unlit/bootstrap/app.py` opens `RunsDatabase` on `StoreLayout(settings.data_dir).db_path`, the folder
    of `unlit.db`, and `tests/acceptance/test_status.py`'s `newer-runs-db` row proves that file is the one the built
    app opens. Closed by card `67137ec6`. [test_db.md, Finding 5](test_db.md#findings)
15. `StoreBusyError` is raised by `BusyRetry.run` (`test_busy_retry.py::test_run_gives_up_after_the_attempt_budget`, and
    the soak `test_a_foreign_hold_ends_in_exactly_one_write`). Closed by card `36516290`.
    [test_db.md, Finding 6](test_db.md#findings)
16. `StoreSchemaError` takes the known version as an argument. None, by design.
    [test_db.md, Finding 7](test_db.md#findings)
17. The retry budget, clock, sleep and draw are given to `BusyRetry`; `StoreBusyError` names the budget it is given.
    None, by design. [test_db.md, Finding 8](test_db.md#findings)
18. `BusyRetry.run` lets `LeaseLostError` and other base exceptions through
    (`test_busy_retry.py::test_run_lets_base_exceptions_through`, row `LeaseLostError`). Closed by card `67ce9cf4`.
    [test_db.md, Finding 9](test_db.md#findings)
19. `iso` lives in `kernel/logic/`; `DbLeases`, `DbCheckpoints` and `DbOutbox` are among its production callers. None,
    by design. [test_db.md, Finding 10](test_db.md#findings)
20. `read_snapshot` is used by the read side's adapters, but no `bootstrap/` code builds `BusyRetry` or `DbRunStore`:
    the wiring builds the read side only, and their first application user is the write side (`run`, `resume`).
    Milestone 5. [test_db.md, Finding 11](test_db.md#findings)

**test_contention.md**

21. The contention tests run on raw SQL, not the store; through the store, `run_seq` and the event line after a busy
    re-run, a failed row write or concurrent callers, and `load_run` and `replay_events` after a retry or an abandoned
    store, are proved in `test_db_run_store.py`. Closed by card `599ac420`.
    [test_contention.md, Finding 1](test_contention.md#findings)
22. The soak tests are outside `uv run pytest -q`; they are run with `uv run pytest tests/soak -q`. None, by design.
    [test_contention.md, Finding 2](test_contention.md#findings)
23. The test sets the write connection's `PRAGMA busy_timeout`; `RunsDatabase`'s 30 s busy wait against the retry's
    10 s deadline is kept as `am` had it. Milestone 2, the maintainer's call.
    [test_contention.md, Finding 3](test_contention.md#findings)
24. A soak test may import only `adapters/` and `bootstrap/`, so the soak file writes its own `BEGIN IMMEDIATE` job and
    busy check; `immediate` and `is_busy` are proved by the unit tests. Milestone 2, the maintainer's call.
    [test_contention.md, Finding 4](test_contention.md#findings)

**test_journal.md**

25. Nothing in the tree reads a journal file, so `JournalFile` has no user and no port; in `am` only `migrate`, not
    brought over, read one, so no later milestone brings a user. Whether it stays is the maintainer's. Milestone 2,
    the maintainer's call. [test_journal.md, Finding 1](test_journal.md#findings)
26. The frozen journal line, once proved by the unit tests only, is now used by `DbEvents`, `RunReplay` and the read
    side, and the outside proof checks the recorded `events` reads against what `am` printed (`outside_proof.md`).
    Closed by card `f2717cab`. [test_journal.md, Finding 2](test_journal.md#findings)
27. The decision whether a decoded line is kept, skipped or an error moved onto `JournalLine.from_record`, because an
    adapter may not import `pydantic`. None, by design. [test_journal.md, Finding 3](test_journal.md#findings)
28. The reader reads the file whole through `LocalFiles.read_text` and cuts it at `\n` only, as `readlines()` did.
    None, by design. [test_journal.md, Finding 4](test_journal.md#findings)
29. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_journal.md, Finding 5](test_journal.md#findings)
30. The fourteen `read_verbatim` tests are left: `migrate` is not brought over. None, by design.
    [test_journal.md, Finding 6](test_journal.md#findings)
31. `ts_text` is `JournalLine.ts_text`, a static method, because `domain/` holds no top-level function. None, by
    design. [test_journal.md, Finding 7](test_journal.md#findings)

**test_events.md**

32. `DbEvents` has no port of its own: its users are `DbRunStore` and the read side's adapters, which the application
    reaches through the readers' ports. None, by design. [test_events.md, Finding 1](test_events.md#findings)
33. `DbEvents` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back.
    Milestone 2, the maintainer's call. [test_events.md, Finding 2](test_events.md#findings)
34. `SqliteClient` enforces `events.project_id`'s foreign key, which `am` never did: an event naming no `projects` row
    is refused. Milestone 2, the maintainer's call. [test_events.md, Finding 3](test_events.md#findings)
35. `DbEvents` on the writer's connection is proved through `record_*`, and `load_run` and `replay_events` on the read
    connection, also after a retry or an abandoned store, in `test_db_run_store.py`. Closed by card `599ac420`.
    [test_events.md, Finding 4](test_events.md#findings)
36. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function. None, by
    design. [test_events.md, Finding 5](test_events.md#findings)
37. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_events.md, Finding 6](test_events.md#findings)

**test_leases.md**

38. `DbLeases` has no port of its own: its users are `DbRunStore` and the `status` and `runs` readers, which the
    application reaches through the readers' ports. None, by design. [test_leases.md, Finding 1](test_leases.md#findings)
39. `DbLeases` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back.
    Milestone 2, the maintainer's call. [test_leases.md, Finding 2](test_leases.md#findings)
40. `SqliteClient` enforces the `project_id` foreign key of `run_leases`, `run_claims` and `run_controls`, which `am`
    never did: a lease or a control request naming no `projects` row is refused. Milestone 2, the maintainer's call.
    [test_leases.md, Finding 3](test_leases.md#findings)
41. `Store.pending_controls`' comparison and the lease ids among `am`'s eighteen delegations are proved by behaviour
    through `DbRunStore`, as the checkpoint and outbox ids were. Closed by card `ec1565e2`.
    [test_leases.md, Finding 4](test_leases.md#findings)
42. `LeaseLostError` is raised by `DbRunStore`'s fence. Closed by card `0eefeca7`.
    [test_leases.md, Finding 5](test_leases.md#findings)
43. `is_live` stays injected in `DbLeases`; `control.lease_is_live` is `LeaseRow.is_live`, wired by `Lease`. Closed by
    card `ec1565e2`. [test_leases.md, Finding 6](test_leases.md#findings)
44. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_leases.md, Finding 7](test_leases.md#findings)

**test_checkpoints.md**

45. `DbCheckpoints` has no port: its only user is `DbRunStore`, which no application code uses before the write side.
    Milestone 5. [test_checkpoints.md, Finding 1](test_checkpoints.md#findings)
46. `DbCheckpoints` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back.
    Milestone 2, the maintainer's call. [test_checkpoints.md, Finding 2](test_checkpoints.md#findings)
47. `SqliteClient` enforces the `project_id` foreign key of `checkpoints` and `checkpoint_floors`, which `am` never
    did: a checkpoint naming no `projects` row is refused. Milestone 2, the maintainer's call.
    [test_checkpoints.md, Finding 3](test_checkpoints.md#findings)
48. `Store`'s checkpoint readers answer as `DbCheckpoints`'s (`S::test_the_store_readers_answer_as_the_adapters`).
    Closed by card `8842d47a`. [test_checkpoints.md, Finding 4](test_checkpoints.md#findings)
49. `latest_open_checkpoint`'s canceled-run checks, in both spellings, had no `am` test; they are added. None, by
    design. [test_checkpoints.md, Finding 5](test_checkpoints.md#findings)
50. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_checkpoints.md, Finding 6](test_checkpoints.md#findings)

**test_outbox.md**

51. `DbOutbox` has no port: its only user is `DbRunStore`, which no application code uses before the write side and
    `comments.py`. Milestone 5. [test_outbox.md, Finding 1](test_outbox.md#findings)
52. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back. Milestone
    2, the maintainer's call. [test_outbox.md, Finding 2](test_outbox.md#findings)
53. `SqliteClient` enforces `board_comments.project_id`'s foreign key, which `am` never did: a comment naming no
    `projects` row is refused. Milestone 2, the maintainer's call. [test_outbox.md, Finding 3](test_outbox.md#findings)
54. `Store.pending_comments` answers as `DbOutbox`'s (`S::test_the_store_readers_answer_as_the_adapters`). Closed by
    card `8842d47a`. [test_outbox.md, Finding 4](test_outbox.md#findings)
55. "Never queries" with an empty `card_ids` is proved as written, on a closed given connection, and without one as
    "never opens the database". None, by design. [test_outbox.md, Finding 5](test_outbox.md#findings)
56. An `abandoned` row can still be posted, and failures keep counting on `posted` and `abandoned` rows, as in `am`;
    whether a late post should win is the question of `comments.py`. Milestone 5.
    [test_outbox.md, Finding 6](test_outbox.md#findings)
57. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_outbox.md, Finding 7](test_outbox.md#findings)

**test_writer.md**

58. No application code uses `DbRunStore`, so it has no port; its first application user, which adds `RunStore`, is
    the write side (`run`, `resume`). Milestone 5. [test_writer.md, Finding 1](test_writer.md#findings)
59. `submit`, `read`, `waiting` and `inherit_across_fork` are public, so tests reach no private name. Milestone 2, the
    maintainer's call. [test_writer.md, Finding 2](test_writer.md#findings)
60. `bind_lease` came with card `0eefeca7`, because the fence cannot be proved without a bound token; the other lease
    methods came with card `ec1565e2`. Closed by card `ec1565e2`. [test_writer.md, Finding 3](test_writer.md#findings)
61. The writing connection is the store's `SqliteClient` connection on the writer thread, with `RunsDatabase`'s 30 s
    busy wait and foreign keys on; `am`'s `connection` property is not brought over. Milestone 2, the maintainer's
    call. [test_writer.md, Finding 4](test_writer.md#findings)
62. No in-memory store can be built, so `am:851` and `_main_file` are left. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 5](test_writer.md#findings)
63. A failed `COMMIT` leaves its transaction open, as in `am`; reported, not fixed. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 6](test_writer.md#findings)
64. The at-fork hook is proved by a forked-child test in the default gate, not an opt-in soak test;
    `inherit_across_fork` and weak tracking are proved without a fork. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 7](test_writer.md#findings)
65. `_log` came with card `ec1565e2`; `_node_lines` is `DbRunStore._node_lines`. Closed by card `599ac420`.
    [test_writer.md, Finding 8](test_writer.md#findings)
66. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
    [test_writer.md, Finding 9](test_writer.md#findings)
67. `open` takes `now` and `projects` instead of reading the clock and resolving the path itself. None, by design.
    [test_writer.md, Finding 10](test_writer.md#findings)
68. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_writer.md, Finding 11](test_writer.md#findings)
69. Three rows were left for a later card of this milestone; card `599ac420` mapped them. Closed by card `599ac420`.
    [test_writer.md, Finding 12](test_writer.md#findings)
70. `DbRunStore` takes `leases`, `retry` and, in `open`, `projects` as parameters, because only `bootstrap/` may build
    an adapter; no `bootstrap/` code builds them before the write side. Milestone 5.
    [test_writer.md, Finding 13](test_writer.md#findings)
71. A child forked while the parent's writer is inside a transaction can never write the parent's `runs.db`, as in
    `am`; the forked-child test writes the child's own store to a second file. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 14](test_writer.md#findings)
72. `_insert_event` stamps the event with an injected `Clock`, read inside the job, so a busy re-run reads it again.
    Milestone 2, the maintainer's call. [test_writer.md, Finding 15](test_writer.md#findings)
73. The five row writers are a sibling adapter, `DbRunRows`, with public `write_*`; `_text` is its private helper; the
    SQL is `am`'s. Milestone 2, the maintainer's call. [test_writer.md, Finding 16](test_writer.md#findings)
74. `DbRunStore` and `open` take `events`, `rows` and `clock` after `leases`; `open` keeps `now` for the `projects`
    row. Milestone 2, the maintainer's call. [test_writer.md, Finding 17](test_writer.md#findings)
75. A failing row write and a busy re-run are forced through public input (a `RAISE(ABORT)` trigger, a `DbEvents`
    subclass), not by monkeypatching private writers. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 18](test_writer.md#findings)
76. `_record` is inlined into each `record_*`'s job, because `guards.no-callbacks` refuses a call of a callable
    parameter; behaviour unchanged. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 19](test_writer.md#findings)
77. The five readers of `DbCheckpoints` and `DbOutbox` take a keyword-only `connection`, so the store reads on its read
    connection; without it they read as before. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 20](test_writer.md#findings)
78. `DbRunStore` and `open` take `checkpoints` and `outbox` after `rows`, both over the store's `client`. Milestone 2,
    the maintainer's call. [test_writer.md, Finding 21](test_writer.md#findings)
79. `am:670`'s read delegations are proved by behaviour (a read during a held write, a read inside a job, reads beside
    a busy writer), not a spy. Milestone 2, the maintainer's call. [test_writer.md, Finding 22](test_writer.md#findings)
80. The lease methods are unfenced, as in `am`: a stale token writes nothing, silently. None, by design.
    [test_writer.md, Finding 23](test_writer.md#findings)
81. `_record_claim_conflict` warns on `unlit.modules.runstore.adapters.db_run_store`. None, by design.
    [test_writer.md, Finding 24](test_writer.md#findings)
82. `DbEvents.run_lines` and `RunQueries.load_run` take a keyword-only `connection`, so the store's reads run on its
    read connection. Milestone 2, the maintainer's call. [test_writer.md, Finding 25](test_writer.md#findings)
83. `DbRunStore` and `open` take `queries` and `replay` after `outbox`; only `bootstrap/` builds them. Milestone 2, the
    maintainer's call. [test_writer.md, Finding 26](test_writer.md#findings)

**test_store.md**

84. The fence, the closed store and the writer thread are proved through `submit`, `record_*`, the checkpoint and
    comment writers and `rebuild_from_events`. Closed by card `599ac420`. [test_store.md, Finding 1](test_store.md#findings)
85. `:2105`'s spy on `Store._conn.close` is replaced by a closed-connection check after the writer thread ends. None,
    by design. [test_store.md, Finding 2](test_store.md#findings)
86. No row of `test_store.md` is `left` for a card of milestone 2. Closed by card `599ac420`.
    [test_store.md, Finding 3](test_store.md#findings)
87. No `store/db.py`, `leases.py` or `checkpoints.py` test is wholly unproved; the `store/queries.py` reads of the four
    proved in part are proved through the store and `RunQueries`. Closed by card `599ac420`.
    [test_store.md, Finding 4](test_store.md#findings)
88. `_delete_run` is `DbRunRows.delete_run`, so `DbRunStore` holds no projection SQL. Milestone 2, the maintainer's
    call. [test_store.md, Finding 5](test_store.md#findings)
89. `DbRunStore` and `open` take `queries` and `replay` after `outbox`, the parameters of `test_writer.md` Finding 26.
    Milestone 2, the maintainer's call. [test_store.md, Finding 6](test_store.md#findings)
90. `am`'s spies and saboteur are collaborator subclasses handed to the store. None, by design.
    [test_store.md, Finding 7](test_store.md#findings)
91. `:519`'s journal file is the `StoreLayout` path. None, by design. [test_store.md, Finding 8](test_store.md#findings)
92. "Creates no run directory" is `_files` unchanged under `tmp_path`. None, by design.
    [test_store.md, Finding 9](test_store.md#findings)
93. A rebuild returns attempts in journal order, `load_run` by `n`, in `am` and here. Milestone 2, the maintainer's
    call. [test_store.md, Finding 10](test_store.md#findings)

**test_control.md**

94. The live control is an adapter, not a service; the `runs` module will reach it through a port that its first use
    adds. Milestone 5. [test_control.md, Finding 1](test_control.md#findings)
95. The process probe is `LocalProcesses` in `infra/`; the application now reaches it through the `Processes` port
    (`unlit/modules/runstore/application/ports/processes.py`), which the wiring fills with `LocalProcesses`. Closed by
    card `67137ec6`. [test_control.md, Finding 2](test_control.md#findings)
96. `lease_is_live` is `LeaseRow.is_live`; `Lease` asks the probe first, also for another host's row. Milestone 2, the
    maintainer's call. [test_control.md, Finding 3](test_control.md#findings)
97. `clock`, `ids` and `processes` are required, never defaulted to the real ones. Milestone 2, the maintainer's call.
    [test_control.md, Finding 4](test_control.md#findings)
98. `DbLeases.pending_controls` takes a keyword-only `connection`. Milestone 2, the maintainer's call.
    [test_control.md, Finding 5](test_control.md#findings)
99. `apply_pending`, `watch`, `controlled` are methods of `LiveControl` (`parts.adapters.holds`). Milestone 2, the
    maintainer's call. [test_control.md, Finding 6](test_control.md#findings)
100. `card_claim`, `branch_claim` are static methods of `ClaimRow` (`parts.domain.holds`). Milestone 2, the
     maintainer's call. [test_control.md, Finding 7](test_control.md#findings)
101. `am`'s proxies are reshaped into `DbLeases` and `DbRunStore` subclasses through the real retry;
     `threading.excepthook` is the one hook replaced. Milestone 2, the maintainer's call.
     [test_control.md, Finding 8](test_control.md#findings)
102. `:356`'s no-`sqlite3` scan is left; no rule pins it. Milestone 2, the maintainer's call.
     [test_control.md, Finding 9](test_control.md#findings)
103. The heartbeat thread and the logger are named for `unlit`. None, by design.
     [test_control.md, Finding 10](test_control.md#findings)

**test_replay.md**

104. `am`'s `test_replay.py` proves no replay behaviour, which `am` proves through `Store` in `tests/test_store.py`;
     `unlit` proves `replay` and `diverging` directly, and the `test_store.py` rows are mapped. Closed by card
     `599ac420`. [test_replay.md, Finding 1](test_replay.md#findings)
105. `replay` and `diverging` are pure, yet sit in `adapters/`, the only runstore part that may import `runs`' contract;
     moving `runs`' records to `kernel/` is the maintainer's. Milestone 2, the maintainer's call.
     [test_replay.md, Finding 2](test_replay.md#findings)
106. `RunReplay` has no port: its users are `DbRunStore` and `DbStatusReader`, both adapters. None, by design.
     [test_replay.md, Finding 3](test_replay.md#findings)
107. `_NODE_MODELS` lost its `pydantic.BaseModel` annotation; a `ValidationError` still propagates, caught as
     `ValueError`. None, by design. [test_replay.md, Finding 4](test_replay.md#findings)
108. A non-node line handed to `replay` is read as an attempt line; `DbRunStore` filters by `NODE_KINDS` first. Closed
     by card `599ac420`. [test_replay.md, Finding 5](test_replay.md#findings)
109. `ProjectionDivergedError`'s message names `rebuild_from_events(..., force=True)`, which `DbRunStore` has. Closed
     by card `599ac420`. [test_replay.md, Finding 6](test_replay.md#findings)
110. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
     [test_replay.md, Finding 7](test_replay.md#findings)

**test_queries.md**

111. `am`'s `test_queries.py` proves `list_runs`' paging and scoping but not `progress`, `card_id`, `story_id`,
     `load_run`, `run_status`, `run_config` or most of `latest_run_id`; `unlit` proves them directly, and the
     `test_store.py` rows that prove them in `am` are mapped. Closed by card `599ac420`.
     [test_queries.md, Finding 1](test_queries.md#findings)
112. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, pinned equal by a
     test; moving `Status` to `kernel/` goes with `test_replay.md` Finding 2. Milestone 2, the maintainer's call.
     [test_queries.md, Finding 2](test_queries.md#findings)
113. `RunQueries` has no port: its users are `DbRunStore` and the read side's adapters; `RunLease` is filled by the
     `runs` read side (`application/logic/runs.py`). None, by design. [test_queries.md, Finding 3](test_queries.md#findings)
114. `SqliteClient` enforces `runs.project_id`'s foreign key, so a run naming no `projects` row is pinned with foreign
     keys off. None, by design. [test_queries.md, Finding 4](test_queries.md#findings)
115. `RunQueries` joins the caller's `connect()` block where `am` took a connection; `load_run` runs on a
     `RunsDatabase` read connection through `DbRunStore` and on any given connection. Closed by card `599ac420`.
     [test_queries.md, Finding 5](test_queries.md#findings)
116. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams of `Store`,
     `cli.py` and `orchestrate.py`, which `unlit` tests do not patch. None, by design.
     [test_queries.md, Finding 6](test_queries.md#findings)

**test_cli.md**

117. The two refusal texts that named `agent-manager runs` name `unlit runs`. None, by design.
     [test_cli.md, Finding 1](test_cli.md#findings)
118. `DbStatusReader` hands the application `run.model_dump()`; the logic works over plain dicts. None, by design.
     [test_cli.md, Finding 2](test_cli.md#findings)
119. `status` reads `now` once, before the snapshot. None, by design. [test_cli.md, Finding 3](test_cli.md#findings)
120. Liveness reaches the status reader as a predicate. None, by design. [test_cli.md, Finding 4](test_cli.md#findings)
121. The status reader catches `ValueError` for pydantic's `ValidationError`. None, by design.
     [test_cli.md, Finding 5](test_cli.md#findings)
122. `MigrationRequiredError` rows are left: no legacy database exists in `unlit`. None, by design.
     [test_cli.md, Finding 6](test_cli.md#findings)
123. No acceptance test shows a recorded run through the real wiring, since nothing writes `runs.db` before milestone
     5. Card `f2717cab` proves 82 recorded `status` reads in two tests chained through the recorded view, the load and
     the print; that they are not one test through the wiring is `outside_proof.md` Finding 2, the open part.
     Milestone 2, the maintainer's call. [test_cli.md, Finding 7](test_cli.md#findings)
124. "Never opens a journal" is "no file under the data folder is read or created". None, by design.
     [test_cli.md, Finding 8](test_cli.md#findings)
125. `render`, `ok_envelope`, `error_envelope` and `resolve_repo_dir`'s tests are mapped with `status`. None, by
     design. [test_cli.md, Finding 9](test_cli.md#findings)
126. The folder port's method is `locate`, not `resolve`, because the profile bans a `.resolve()` call by name in a
     test of `adapters/`. Milestone 2, the maintainer's call. [test_cli.md, Finding 10](test_cli.md#findings)
127. `--before`'s scoped refusal names `unlit runs`. None, by design. [test_cli.md, Finding 11](test_cli.md#findings)
128. `runs` reads `now` once in the service, before the snapshot. None, by design.
     [test_cli.md, Finding 12](test_cli.md#findings)
129. `CliError` is defined in `runstore` with `am`'s class name, because the envelope's `type` is the class name.
     Milestone 2, the maintainer's call. [test_cli.md, Finding 13](test_cli.md#findings)
130. No acceptance test lists a recorded run through the real wiring. Card `f2717cab` proves 50 recorded `runs`
     listings in two tests chained through the recorded view; that they are not one test through the wiring is
     `outside_proof.md` Finding 2, the open part. Milestone 2, the maintainer's call.
     [test_cli.md, Finding 14](test_cli.md#findings)
131. `events`' unknown-run text names `unlit runs --all-projects`. None, by design.
     [test_cli.md, Finding 15](test_cli.md#findings)
132. `--project` is located by `RepoFolders.locate` in the service; a missing path or a file is never refused. None,
     by design. [test_cli.md, Finding 16](test_cli.md#findings)
133. `events`' checks all run in the service, in `am`'s order, before any port. None, by design.
     [test_cli.md, Finding 17](test_cli.md#findings)
134. No acceptance test lists a recorded event through the real wiring. Card `f2717cab` proves 97 recorded `events`
     reads in two tests chained through the recorded view; that they are not one test through the wiring is
     `outside_proof.md` Finding 2, the open part. Milestone 2, the maintainer's call.
     [test_cli.md, Finding 18](test_cli.md#findings)
135. `logs`' texts name `unlit status`/`unlit runs`; the stderr prefix is `unlit logs:`. None, by design.
     [test_cli.md, Finding 19](test_cli.md#findings)
136. A `LogsSelection` with neither an attempt row nor a step folder cannot be built; `am`'s two errors for it are
     gone. Milestone 2, the maintainer's call. [test_cli.md, Finding 20](test_cli.md#findings)
137. The poll bound is the `Polls` port; `POLL_SECONDS` stays 0.25. None, by design.
     [test_cli.md, Finding 21](test_cli.md#findings)
138. A closed pipe is proved by the lines iterator raising `BrokenPipeError`. None, by design.
     [test_cli.md, Finding 22](test_cli.md#findings)
139. No acceptance test shows a recorded attempt or a stream through the real wiring. Card `f2717cab` proves 80
     recorded `logs` reads in two tests chained through the recorded view, and no `logs --follow` stream; that the
     reads are not one test through the wiring is `outside_proof.md` Finding 2, the open part. Milestone 2, the
     maintainer's call. [test_cli.md, Finding 23](test_cli.md#findings)
140. `step_end_status`'s two tests, once marked for milestone 5, are mapped. None, by design.
     [test_cli.md, Finding 24](test_cli.md#findings)
141. `watch`'s "exactly one" text names `unlit watch`; its stderr prefix is `unlit watch:`. None, by design.
     [test_cli.md, Finding 25](test_cli.md#findings)
142. The hello keeps the key `am`, its value `unlit`'s installed version; milestone 5's replay compares that value
     with the `0.2.0` the recordings hold. Milestone 5. [test_cli.md, Finding 26](test_cli.md#findings)
143. The polls are counted through `Polls`; the reads `am` spied on are `FakeWatchReader`'s recorded calls. None, by
     design. [test_cli.md, Finding 27](test_cli.md#findings)
144. No acceptance test shows a recorded event or a stream through the real wiring, and the recordings hold no
     driven `watch` read: card `f2717cab` sets `watch` and its streams aside, so `watch` is proved against `am`'s
     output nowhere; the open part is `outside_proof.md` Finding 2. Milestone 2, the maintainer's call.
     [test_cli.md, Finding 28](test_cli.md#findings)
145. `--project` is located once, before the stream. None, by design.
     [test_cli.md, Finding 29](test_cli.md#findings)

**test_cli_read_only.md**

146. `migrate`, the migration marker and `export` rows are left: that code is not brought over. None, by design.
     [test_cli_read_only.md, Finding 1](test_cli_read_only.md#findings)
147. No acceptance test shows a recorded run through the real wiring; card `f2717cab` proves 82 recorded `status`
     reads in two chained tests, not one through the wiring (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 2](test_cli_read_only.md#findings)
148. No acceptance test lists a recorded run through the real wiring; card `f2717cab` proves 50 recorded `runs`
     listings in two chained tests, not one through the wiring (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 3](test_cli_read_only.md#findings)
149. No acceptance test lists a recorded event through the real wiring; card `f2717cab` proves 97 recorded `events`
     reads in two chained tests, not one through the wiring (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 4](test_cli_read_only.md#findings)
150. No acceptance test shows a recorded attempt or a stream through the real wiring; card `f2717cab` proves 80
     recorded `logs` reads in two chained tests and no stream (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 5](test_cli_read_only.md#findings)
151. No acceptance test shows a watch stream through the real wiring, and the recordings hold no driven `watch` read
     (`outside_proof.md` Finding 2). Milestone 2, the maintainer's call.
     [test_cli_read_only.md, Finding 6](test_cli_read_only.md#findings)

**test_backup.md**

152. The text names `runs.db` and starts `unlit backup refused`, not a word-for-word `unlit.db`. Milestone 2, the
     maintainer's call. [test_backup.md, Finding 1](test_backup.md#findings)
153. The default file is `backups/unlit-<stamp>.db`. None, by design. [test_backup.md, Finding 2](test_backup.md#findings)
154. The unmigrated machine has no counterpart; a foreign table and a newer `user_version` prove no schema is
     refused. None, by design. [test_backup.md, Finding 3](test_backup.md#findings)
155. The restore property is proved on `runs.db`, but `unlit` has no written restore procedure. Milestone 2, the
     maintainer's call. [test_backup.md, Finding 4](test_backup.md#findings)
156. A test-local `RunsDatabase` subclass replaces the patched `store_db.open_reader`. None, by design.
     [test_backup.md, Finding 5](test_backup.md#findings)

**test_cli_backup.md**

157. The patched `cli._utcnow` is the `Clock` port; three tests share the stamp's proof. None, by design.
     [test_cli_backup.md, Finding 1](test_cli_backup.md#findings)
158. The help text differs from `am`'s: it names `runs.db` and `unlit-<UTC stamp>.db`, as `test_backup.md` Finding 1
     says. Milestone 2, the maintainer's call. [test_cli_backup.md, Finding 2](test_cli_backup.md#findings)

**outside_proof.md**

159. `resume_killed_milestone`'s story order across a resume came from rows `am`'s live run wrote, not from events, so
     the read is not proved; milestone 5's replay of the run is where `unlit`'s live order can be held to `am`'s.
     Milestone 5. [outside_proof.md, Finding 1](outside_proof.md#findings)
160. The outside proof is two tests chained through the recorded view, the load and the print, not one test through
     the wiring. Milestone 2, the maintainer's call. [outside_proof.md, Finding 2](outside_proof.md#findings)
161. A read that shows a lease or a control request is not proved: neither row is an event. Milestone 2, the
     maintainer's call. [outside_proof.md, Finding 3](outside_proof.md#findings)
162. Reads made before a scenario's last event (34 reads) are not proved: a store holding every event answers with a
     later head. None, by design. [outside_proof.md, Finding 4](outside_proof.md#findings)
163. A lane-form recording leaves every time unranked, so the order of a listing of two runs is not proved (10
     listings). None, by design. [outside_proof.md, Finding 5](outside_proof.md#findings)
164. `contract_reset` is driven: its runs' events together hold one sequence, so every read but one is proved. None, by
     design. [outside_proof.md, Finding 6](outside_proof.md#findings)
165. The attempt paths keep `am`'s data folder, as the events hold it. None, by design.
     [outside_proof.md, Finding 7](outside_proof.md#findings)
166. No driven read holds `am`, `AM_X` or `am-key:`, so no rename beyond `as_unlit` was needed. None, by design.
     [outside_proof.md, Finding 8](outside_proof.md#findings)

### Milestone-wide findings

1. The wiring builds the read side only. `_runstore` in `unlit/bootstrap/app.py:251-343` builds `RunsDatabase`,
   `RunQueries`, `DbEvents`, `DbLeases`, `DbProjects`, `RunReplay`, the five readers, `LocalAttemptFiles`,
   `SqliteBackups` and the six services; it builds no `DbRunStore`, `BusyRetry`, `DbRunRows`, `DbCheckpoints`,
   `DbOutbox`, `LiveControl` or `JournalFile`. The store's write side, its writer thread, its leases, checkpoints,
   outbox and control requests are proved by adapter tests only (`tests/modules/runstore/adapters/`), and reach the
   running app with the write commands, in milestone 5.
2. Design l. 144 gives `runstore` `store/*` except `legacy`. `store/db.py`'s migration marker code and
   `store/journal.py`'s verbatim reader are not brought over either, because they serve `migrate` (design l. 100-101),
   nor are `store/writer.py`'s `connection` and `_main_file` ([test_writer.md](test_writer.md#findings) Findings 4
   and 5).
3. Design l. 172 asks for a first outside proof in which a recording's events are loaded into the new store and the
   read commands' output is compared with what `am` printed. Card `f2717cab` does it in two tests chained through the
   recorded view, not one ([outside_proof.md](outside_proof.md#findings) Finding 2), and its driven reads cover
   `status`, `runs`, `events` and `logs`, none of `watch`. Every command of l. 172 has an acceptance test through the
   wiring: `tests/acceptance/test_{status,runs,events,logs,watch,backup}.py`.

Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

````

The closers that the tree decided, not the maps' prose, with their evidence. These are for the reviewer, and nothing needs changing for them:

| Entry | Finding | Closer | Evidence |
|---|---|---|---|
| 2, 14 | `test_paths.md` 2, `test_db.md` 5 | `Closed by card \`67137ec6\`` | `_runstore`, `app.py:251-343`; `tests/acceptance/test_status.py` row `newer-runs-db`; both from commit `9418282` |
| 20 | `test_db.md` 11 | `Milestone 5.` | `read_snapshot` in `db_*_reader.py`; no `BusyRetry`/`DbRunStore` in `app.py` |
| 25 | `test_journal.md` 1 | maintainer's call | `JournalFile` has no user in `unlit/`; in the pin only `migrate.py` reads a journal |
| 26 | `test_journal.md` 2 | `Closed by card \`f2717cab\`` | `outside_proof.md` `L1` inserts the recordings' events through `DbEvents.insert`; 97 `events` reads proved |
| 32, 38, 106, 113 | "no port" of `DbEvents`, `DbLeases`, `RunReplay`, `RunQueries` | `None, by design.` | their users are adapters (`DbRunStore`, the readers) |
| 45, 51, 58 | "no port" of `DbCheckpoints`, `DbOutbox`, `DbRunStore` | `Milestone 5.` | only `DbRunStore` uses the first two; `DbRunStore` is used by `LiveControl` only and built by no `bootstrap/` code |
| 56 | `test_outbox.md` 6 | `Milestone 5.` | the question is `comments.py`'s (design l. 175) |
| 70 | `test_writer.md` 13 | `Milestone 5.` | the parameters are built in `bootstrap/` only with the write side |
| 94 | `test_control.md` 1 | `Milestone 5.` | the `runs` module is milestone 5 |
| 95 | `test_control.md` 2 | `Closed by card \`67137ec6\`` | `application/ports/processes.py`, commit `238e201`; `app.py:296` |
| 123, 130, 134, 139, 144, 147-151 | the "Story S6" findings | maintainer's call | `outside_proof.md` `## Proved`: `status` 82, `runs` 50, `events` 97, `logs` 80, `watch` 0; the open part is its Finding 2 |
| 142 | `test_cli.md` 26 | `Milestone 5.` | the map: "milestone 5's replay compares this value" |
| 159 | `outside_proof.md` 1 | `Milestone 5.` | the map: "milestone 5's replay of the run itself" |
| 49, 55, 164, 166 | bare "None." in the maps | `None, by design.` | a fact with nothing to close |
| 15, 18 | "Closed by card 03.2.1.3", "Closed by card 03.2.2.3" | `Closed by card \`36516290\``, `\`67ce9cf4\`` | the ids the maps give for those numbers; the tests exist |

Every other "Flagged for the maintainer" becomes `Milestone 2, the maintainer's call.` Every "Closed by card" the base had is kept, because its named tests exist.

- [ ] **Step 3: Write and run the README builder**

Create `/tmp/bd952ca5/build_readme.py` with exactly this content:

```python
"""Throwaway: rebuild the milestone-2 parts of docs/project/engine-test-map/README.md (card bd952ca5). Never committed.

Usage: python3 -I /tmp/bd952ca5/build_readme.py <worktree> /tmp/bd952ca5/m2_block.md
Keeps everything before `## Milestone 2: the files mapped` as it is, puts the block in its place (it replaces the old
milestone-2 table and `### Milestone 2 findings`), then edits the milestone-2 lines of `## Not yet brought over`.
Each edit must match its old text exactly once, or the script stops before writing.
"""

import sys
from pathlib import Path

README = Path(sys.argv[1]) / "docs/project/engine-test-map/README.md"
BLOCK = Path(sys.argv[2]).read_text()

text = README.read_text()
start = text.index("## Milestone 2: the files mapped\n")
end = text.index("## Not yet brought over\n")
head, tail = text[:start], text[end:]

MILESTONE_2_BROUGHT_OVER_OLD = (
    "Milestone 2 brought over `store/projects.py` in full, `store/db.py` (all but the migration marker code, which is"
    " not\nbrought over), `store/journal.py` (all but its verbatim reader, which is not brought over), `store/events.py`"
    " in full, `store/leases.py` in full, `store/checkpoints.py` in full, `store/outbox.py` in full, `store/replay.py`"
    " in full, `store/queries.py` in full, `store/backup.py` in full (the page copy as `infra/`'s `copy_database`),"
    " `store/writer.py` in full but `connection` and `_main_file` (the row writers and `_text` in `DbRunRows`,"
    " `_delete_run` as `DbRunRows.delete_run`, `_record` inlined into each record's job), `control.py` in full (with"
    " `pid_alive` in `infra/`), `cli.py`'s `status` (with `status_rows`, `status_payload`, `RUN_IDENTITY`,"
    " `control_view`,\n`_lease_fields`, `integrity_view`, `status_for`, `_project_run`, `render`, `ok_envelope`,"
    " `error_envelope`,\n`EXIT_ERROR`), `cli.py`'s `backup`, `runs.py`'s `resolve_repo_dir`, `RepoDirError` and"
    " `UnknownRunError`, and `paths.py`\nin part.\n"
)
MILESTONE_2_BROUGHT_OVER_NEW = """Milestone 2 brought over:

- `store/projects.py`, `store/events.py`, `store/leases.py`, `store/checkpoints.py`, `store/outbox.py`,
  `store/replay.py` and `store/queries.py` in full;
- `store/db.py`, all but the migration marker code, and `store/journal.py`, all but its verbatim reader (neither is
  brought over);
- `store/backup.py` in full, the page copy as `infra/`'s `copy_database`;
- `store/writer.py` in full but `connection` and `_main_file` (the row writers and `_text` in `DbRunRows`, `_delete_run`
  as `DbRunRows.delete_run`, `_record` inlined into each record's job);
- `control.py` in full, with `pid_alive` in `infra/`;
- the read sides of `cli.py`, each with its part of `HANDLED`: `status` (with `status_rows`, `status_payload`,
  `RUN_IDENTITY`, `control_view`, `_lease_fields`, `integrity_view`, `status_for`, `_project_run`, `render`,
  `ok_envelope`, `error_envelope`, `EXIT_ERROR`), `runs` (with `runs_for`, `_runs_before`, `CliError`), `events` (with
  `events_for`, `escalations_for`, `_event_line`, `_check_event_values`, `_check_events_form`, `_refuse_unknown_run`,
  `unknown_run`), `logs` (with `select_logs`, `logs_for`, `logs_follow_for`, `logs_end_status`, `_follow_logs`,
  `_stream_logs`, `find_subtask`, `select_attempt`, `select_step_attempt`, `step_end_status`, `logs_payload`,
  `step_logs_payload`, `read_artifact`, `_read_log_bytes`, `_utf8_complete_length`, `_logs_hello`, `_emit_stream_line`,
  `_silence_stdout`, `LogsSelection`, `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError`), `watch` (with
  `watch_for`, `_watch_hello`, `_watch_start`, `_poll_watch`, `_WatchCursor`, `_follow_watch`, `_stream_watch`,
  `_check_watch_form`, `WATCH_POLL_SECONDS`, `WATCH_MAX_POLLS`, `_watch_sleep`) and `backup` (`backup_command`);
- `runs.py`'s `resolve_repo_dir`, `RepoDirError` and `UnknownRunError`, and `paths.py` in part.
"""

EDITS = [
    # Section 7: `watch` (81e48b56) and `logs` (d47a4cd8) are built; no other milestone-2 source part is left.
    ("| 2, `runstore` | the read side of `cli.py` (`watch`, `logs`) |\n", ""),
    # Section 7: the paragraph of what milestone 2 brought over, made whole.
    ("and `harness/limits.py` in part. " + MILESTONE_2_BROUGHT_OVER_OLD,
     "and `harness/limits.py` in part.\n\n" + MILESTONE_2_BROUGHT_OVER_NEW),
    # Section 7: the test-files row keeps only the pin files with no map: the three helpers.
    (
        "| 2 | `tests/store/test_writer.py`, `tests/store/conftest.py` (helper), `tests/storehelpers.py` (helper; in part:"
        " its holder is reshaped in [test_contention.md](test_contention.md)), `tests/test_store.py`,"
        " `tests/test_cli_read_only.py`, `tests/eventlines.py` (helper) |\n",
        "| 2, helpers only | `tests/store/conftest.py` (helper; its `repo`, `conns`, `project_id` and `other_project_id`"
        " fixtures are reshaped into builders local to each adapter test, `_client`, `_pair` and `_projects`: see"
        " `## Where each name went` in [test_events.md](test_events.md), [test_leases.md](test_leases.md),"
        " [test_outbox.md](test_outbox.md), [test_queries.md](test_queries.md) and [test_writer.md](test_writer.md)),"
        " `tests/storehelpers.py` (helper; reshaped whole into `_HOLDER`, `_hold`, `_release` and `_reap` of"
        " `tests/soak/runstore/test_contention.py`, see [test_contention.md](test_contention.md); its other users are"
        " in `tests/e2e/`), `tests/eventlines.py` (helper; `run_lines` is read through `DbEvents.run_lines` and"
        " `journal_file` is `StoreLayout(data_dir).journal_path`, see [test_writer.md](test_writer.md); the test files"
        " of milestones 4 and 5 that use it bring their own reshaping) |\n",
    ),
    # Section 7: the split `test_cli.py` row says where its milestone-2 rows are mapped.
    (
        "| 2 and 5, split by command | `tests/test_cli.py` (milestone 0 already maps its command-contract subset, in"
        " `tests/scenario/TEST_MAP.md`) |\n",
        "| 2 and 5, split by command | `tests/test_cli.py`: its milestone-2 rows, the read commands and `backup`, are"
        " mapped in [test_cli.md](test_cli.md); the write commands are milestone 5 (milestone 0 already maps its"
        " command-contract subset, in `tests/scenario/TEST_MAP.md`) |\n",
    ),
]

for old, new in EDITS:
    count = tail.count(old)
    if count != 1:
        sys.exit(f"expected the old text once in `## Not yet brought over`, found it {count} times:\n{old}")
    tail = tail.replace(old, new)

README.write_text(head + BLOCK + tail)
print(f"wrote {README}")
```

Run: `python3 -I /tmp/bd952ca5/build_readme.py "$PWD" /tmp/bd952ca5/m2_block.md`
Expected: `wrote …/docs/project/engine-test-map/README.md`. If it exits with "expected the old text once", read that line of `## Not yet brought over`, fix only that edit's old text in the script, `git checkout -- docs/project/engine-test-map/README.md`, and re-run.

- [ ] **Step 4: Run the checker to see everything pass**

Run: `python3 -I /tmp/bd952ca5/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin | grep -v '^| '`
Expected:

```
M1 recount: ok
M3 left rows: ok
SRC source lines: ok
M4 headings and links: ok
R3 milestone-2 table: ok
entries: 166
M2 findings entries: ok
R5 stale closers: ok
ALL OK 0
```

Then check that the milestone-1 parts are untouched:

Run: `diff <(git show HEAD:docs/project/engine-test-map/README.md | sed -n '1,/^## Milestone 2: the files mapped/p') <(sed -n '1,/^## Milestone 2: the files mapped/p' docs/project/engine-test-map/README.md) && echo unchanged`
Expected: `unchanged`.

- [ ] **Step 5: Prove the checker catches a dropped finding, a wrong count and a stale closer**

Run:

```bash
rm -rf /tmp/bd952ca5/neg && mkdir -p /tmp/bd952ca5/neg/docs/project
cp -r docs/project/engine-test-map /tmp/bd952ca5/neg/docs/project/
python3 -I - <<'EOF'
from pathlib import Path
p = Path("/tmp/bd952ca5/neg/docs/project/engine-test-map/README.md")
t = p.read_text()
for old, new in [
    ("166. No driven read holds `am`, `AM_X` or `am-key:`, so no rename beyond `as_unlit` was needed. None, by design.\n"
     "     [outside_proof.md, Finding 8](outside_proof.md#findings)\n", ""),
    ("| 5 | 5 | 0 | 0 |\n| **Total**", "| 5 | 5 | 0 | 1 |\n| **Total**"),
    ("Milestone 5. [test_writer.md, Finding 1]", "Flagged for the maintainer. [test_writer.md, Finding 1]"),
]:
    assert t.count(old) == 1, old
    t = t.replace(old, new)
p.write_text(t)
EOF
python3 -I /tmp/bd952ca5/check_test_map.py /tmp/bd952ca5/neg /home/mtts/Code/agent-manager-pin | grep -v '^| '
```

Expected: `R3 milestone-2 table: FAIL` (`test_cli_backup: README (5, 5, 0, 1) != recount (5, 5, 0, 0)`), `entries: 165`, `M2 findings entries: FAIL` (entry 58 has no closer; `outside_proof: README links Findings [1, 2, 3, 4, 5, 6, 7], map has [1, 2, 3, 4, 5, 6, 7, 8]`), `R5 stale closers: FAIL` (`Flagged for the maintainer`), `FAIL 3`. Then `rm -rf /tmp/bd952ca5/neg`.

- [ ] **Step 6: Read the README's milestone-2 parts by eye for R8 and for sense**

Run: `sed -n '/^## Milestone 2: the files mapped/,$p' docs/project/engine-test-map/README.md`
Check that `am` is named only as the source: `am`'s tests, behaviour, names, the hello key `am`, the `am-key:` mask. Check that no `unlit` command or variable is written as `am`. Check that each entry reads alone, with no "As item", "above" or "below" pointing at a number. Fix nothing else.

- [ ] **Step 7: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 1200 uv run pytest -q`
Expected: ruff `All checks passed!`; `xarch check --strict` reports no violation and exits 0; pytest ends with `passed` and no `failed` or `error`. If a gate fails, stop and report it with its output: this change touches markdown only.

Then run: `git diff --stat HEAD~1`
Expected: only `docs/project/engine-test-map/README.md` (Task 1's maps are in the previous commit).

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -F - <<'EOF'
Engine test map: milestone 2's table, findings and not-yet-brought-over checked against the tree (bd952ca5)

- ## Milestone 2: the files mapped: the stale "later cards add rows" line becomes the counting
  rule (Added = added rows + ## Added bullets); a **Total** row over the eighteen am test files
  (1403 / 866 / 537 / 168, recounted); outside_proof.md's row after it, not summed; four notes.
- ## Milestone 2: findings replaces ### Milestone 2 findings: 166 entries, one per numbered
  finding of the nineteen maps, grouped by map in the order of the table (outside_proof.md's
  Findings 4 and 5 split, 6 and 8 added); each ends with one closer of spec 5.3, decided from
  the tree; no cross-reference by item number; three milestone-wide findings.
- ## Not yet brought over: the `watch`/`logs` source row removed (both built); the milestone-2
  paragraph made whole as a list naming every read side of cli.py; the test-files row keeps
  only the three helpers ("2, helpers only"), each with what became of it; the test_cli.py row
  says where its milestone-2 rows are mapped.

Checker (/tmp/bd952ca5/check_test_map.py): M1 recount ok, M3 left rows ok, SRC source lines ok,
M4 headings and links ok, R3 milestone-2 table ok, entries 166, M2 findings entries ok,
R5 stale closers ok, ALL OK 0. Gates: ruff, xarch check --strict, pytest -q green.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

## Self-review against the spec

- **Section 3 (the maps):** all nineteen are in `MAPS`/`FINDING_MAPS` of the checker and in the block's table, in the spec's order. R2 is M4's "has no table row" check, and the planner's sandbox run passed it.
- **Section 4 (the table):** the paragraph, the table, the `**Total**` after `test_cli_backup.md`, `outside_proof.md` after it with "not summed in the total", and the four notes. The `test_cli.md` note says 415 of 417, because the tree has two other `left` rows: the spec's own wording allows "its other left rows give their own reasons". The counting rules are in the checker (M1) and enforced against the README (R3).
- **Section 5 (findings):** 5.1 is the opening paragraph. 5.2 is 166 entries, map groups in order, per-map finding order, no cross-reference by number; M2 enforces it. 5.3: closers (M2 regex, R5), and each known re-decision 1-6 is in the Step 2 evidence table. 5.4: three milestone-wide findings (the wiring; design l. 144; design l. 172).
- **Section 6 (map corrections):** 6.1 covers the two rows, and M3 runs over every map. 6.2 covers `test_paths.md` 2 and `test_db.md` 5 and 11, rewritten in their slots. Item 6 needed no rewrite, because every kept "Closed by" test exists. 6.3 covers the four `Source:` lines (SRC).
- **Section 7 (not yet brought over):** the four edits of `build_readme.py`. Every other line stays, since the script replaces exact text only.
- **Section 8:** R1, R2 and R4 are covered by M4/M2; R3 by R3; R5 by M2 + R5; R6 by M3; R7 by Task 2, Step 7; R8 by Task 2, Step 6 (by eye).
- **Section 9:** the throwaway script under `/tmp`, never committed; its output goes in each commit message.
- **Placeholders:** none. Every script and the whole block are given in full.
- **Consistency:** the checker's map list, the card lists in `apply_map_corrections.py` and the block's `Card` column all copy spec section 3.
<!-- task-pipeline: validated -->
