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
