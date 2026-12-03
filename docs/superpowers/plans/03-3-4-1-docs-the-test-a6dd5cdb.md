# 03.3.4.1 docs: the test map of milestone 3, checked against what was built

Card `a6dd5cdb`, story parent `0768558b`. Docs only: no file under `unlit/` or `tests/` changes.

Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below, "design"), sections 5 (l. 95-119),
6 (l. 121-162) and 7 (l. 164-204).

## 1. Goal

A maintainer landing milestone 3 opens `docs/project/engine-test-map/README.md` and finds, in the same shape as
milestone 2's sections:

1. `## Milestone 3: the files mapped`: one table of every `am` test file milestone 3 mapped, columns `Map`, `am` test
   file, `Card`, `Tests`, `Mapped`, `Left`, `Added`, one `**Total**` row, and one unsummed row for `launcher_seam.md`
   counted as `outside_proof.md` is in milestone 2's table; every number equal to what the map file holds today.
2. `## Milestone 3: findings`: every finding of every milestone-3 map, one numbered entry each (numbered on through
   the section, as milestones 1 and 2 are), each entry the finding in short, then what closes it, then a link to the
   full text.

The card reads the map files and the code they name, never a card spec's promise of them. Where a map disagrees with
the code or with this card's rules, the map is corrected.

## 2. Inherited constraints

- Each milestone keeps a test map: every `am` test of the code it brings over against the `unlit` test that proves the
  same thing, or `left` with the reason; a behaviour no `unlit` test proves is a finding, not a footnote (design
  l. 186-191).
- Milestone 3 is `harness`: launcher, isolation, timeouts, usage limits, locks, detach, the argv guard; proof is
  reshaped tests with the test map and the launcher's seam recordings replayed (design l. 173, l. 145).
- A seam that cannot be driven without `am`'s private parts is listed and skipped, not forced (design l. 193-199).
- The engine speaks as `unlit` (design l. 112-116): a rename `am` → `unlit` the design orders is not a deviation.
- Not brought over: `export`, `migrate`, the legacy import, the paid `e2e` tests (design l. 100-101).
- `CLAUDE.md`: `tests/scenario/` and the `am` pin are never edited; an obvious fixed defect gets a section in
  `docs/project/engine-deviations.md`; never loosen a profile, guard, gate or test.
- The gate's meta-tests read these documents (`CLAUDE.md`, "The audit", point 1):
  `tests/architecture/test_map_rows_name_real_tests.py` and `tests/architecture/test_findings_name_their_closing.py`.
  A Findings entry's last sentence (links after it stripped) must match one of: ``Closed by card `<8 hex>` ``,
  `Closed by ... (engine-deviations.md...)`, `Milestone 4` / `Milestone 5` / `Milestones 4 and 5`,
  `Milestone <n>, the maintainer's call`, `None, by design`, each optionally followed by `.`, `,`, `:`, `;` or ` (`
  and more text.

## 3. What exists today (verified by the spec author)

- README l. 770-797 holds `## Milestone 3: the files mapped` as **two** tables: one for `test_argv_guard.md`,
  `test_detach.md`, `test_locks.md` "counted as in milestone 1", one for the five `tests/harness/` maps "counted as in
  milestone 2", with a total (100 / 92 / 8 / 18) covering only the second table.
- README l. 798-821 holds `## Milestone 3: findings` with entries for `test_claude_limits.md` (1), `test_launcher.md`
  (1, 2) and `launcher_seam.md` (1) only, numbered from 1 under each file.
- Counts, recounted from the maps' `## Tests` and `## Added` sections and from the `am` pin's `def test_` lines:

  | Map | `am` test file | Card | Tests | Mapped | Left | Added |
  |---|---|---|---|---|---|---|
  | `test_argv_guard.md` | `tests/test_argv_guard.py` | `1270a6ee` | 20 | 19 | 1 | 4 |
  | `test_detach.md` | `tests/test_detach.py` | `780ba591` | 15 | 14 | 1 | 26 |
  | `test_locks.md` | `tests/test_locks.py` | `1d7a9b7a` | 21 | 21 | 0 | 4 |
  | `test_claude_limits.md` | `tests/harness/test_claude_limits.py` | `54029bf4`, `07d3f60d` | 10 | 10 | 0 | 5 |
  | `test_base.md` | `tests/harness/test_base.py` | `07d3f60d` | 9 | 8 | 1 | 1 |
  | `test_claude.md` | `tests/harness/test_claude.py` | `07d3f60d` | 17 | 13 | 4 | 2 |
  | `test_registry.md` | `tests/harness/test_registry.py` | `07d3f60d` | 3 | 3 | 0 | 0 |
  | `test_launcher.md` | `tests/harness/test_launcher.py` | `6d5a7649`, `1d1405df` | 61 | 58 | 3 | 10 |
  | **Total** | | | 156 | 146 | 10 | 52 |
  | `launcher_seam.md` | — (the launcher's seam recording) | `5b8bca8a` | — | 68 | 4 | 0 |

  `test_argv_guard.md`, `test_detach.md` and `test_locks.md` have no `## Added` section, so milestone 2's counting rule
  (added rows plus `## Added` bullets) gives the same numbers as milestone 1's; one rule serves the whole table.
  `launcher_seam.md` has 72 case rows: 68 replayed, 4 under `## Not replayed`.
- Findings not yet gathered: `test_argv_guard.md` 1 (Milestone 5) and 2 (None, by design); `test_detach.md` 1, 2, 3
  (Milestone 5 each); `test_locks.md` 1 (Milestones 4 and 5), 2 and 3 (None, by design). `test_base.md`,
  `test_claude.md` and `test_registry.md` say "None." under `## Findings`.
- Milestone 3's cards also changed two earlier maps, which stay counted in their own milestone's table:
  `test_limits.md` (milestone 1 table, row cards `2ce44800`, `54029bf4`) and `test_paths.md` (milestone 2 table, row
  cards `182836c9`, `1d7a9b7a`). `test_paths.md`'s Finding 1 is already in milestone 2's findings list.
- **Stale `left` row.** `test_limits.md:21`
  (`test_generic_modules_neither_import_nor_quote_the_claude_limit_parser:12`) says the Claude adapter seam "does not
  exist until milestone 3". It exists now (`unlit/modules/harness/application/logic/claude.py`,
  `claude_limits.py`). No `unlit` test or guard checks what the `am` test checks (no file outside the adapter names
  `claude_limits` or the text `hit your`). Today, in `unlit/`, only `application/logic/claude.py` imports
  `claude_limits`, and the profile's import rules (`architecture/unlit/unlit.yaml`: another module reaches `harness`
  only through its `contract/`) keep the other three modules from importing it; nothing keeps another `harness` file
  or the `README.md` from quoting the wording.
- `engine-deviations.md` has sections for every behaviour change of milestone 3 the author found: `Detach` opens the
  log before it forks (`90f014c`), a failed fork closes the go pipe (`161cb5d`), a detached child's output comes before
  its traceback (`161cb5d`), a hung probe raises `ProbeTimedOutError` (`b0e2f49`). The other differences the maps name
  are not deviations: `UNLIT_VERIFY_JSON` is the design's rename (design l. 112-116); the lock folder
  `<data dir>/locks/` follows the data folder's rename (`test_locks.md` Finding 2, `test_paths.md` Finding 3);
  `test_argv_guard.md` Finding 2 is `am`'s own behaviour; `wrap_argv` dropping its unread `cwd`, the per-instance probe
  cache and `limit_hit` taking text are layout changes their maps record.

## 4. Required changes (observable in the documents)

### 4.1 `## Milestone 3: the files mapped` (README)

- Replaces README l. 770-797 whole. One lead paragraph: the maps are counted as in milestone 2 (the rules above
  milestone 2's table), which for the three maps without `## Added` equals milestone 1's rule.
- One table, rows in the order of §3's table, links `[name.md](name.md)`, the `Card` column as in §3, the `**Total**`
  row 156 / 146 / 10 / 52, then the `launcher_seam.md` row `— (the launcher's seam recording)` / `5b8bca8a` / `—` /
  68 / 4 / 0.
- A paragraph after the table, as milestone 2's for `outside_proof.md`: the `launcher_seam.md` row counts recorded
  cases, not tests, and is not summed; `Mapped` is its 68 replayed cases, `Left` its 4 cases under the real `bwrap` and
  `unshare` (its `## Not replayed`).
- A paragraph naming the earlier maps milestone 3 changed and where they are counted: `test_limits.md` in milestone 1's
  table, `test_paths.md` in milestone 2's.
- A paragraph on the `left` rows: the 10 `left` rows and the 4 not-replayed cases each give a reason in their map; the
  import-guard rows (`test_argv_guard.md`, `test_detach.md`, the four of `test_claude.md`) are held by
  `xarch check --strict`; none waits for a later milestone.
- Before writing, the engineer recounts every number from the map files (the commands in §6) and writes what the
  count gives, not §3's table, if they differ.

### 4.2 `## Milestone 3: findings` (README)

- Replaces README l. 798-821 whole. Lead paragraph as milestone 2's (l. 264-269), with "Milestone 3" in place of
  "Milestone 2" where it names this milestone's own calls.
- One bold file heading per map that has a finding, in this order: `test_argv_guard.md`, `test_detach.md`,
  `test_locks.md`, `test_claude_limits.md`, `test_launcher.md`, `launcher_seam.md`, `test_limits.md`; entries
  numbered 1 to 13 through the whole section.
- Each entry: the map's finding in short (one or two sentences, true to the map's full text), then the same closing as
  the map's entry, then `[<map>, Finding N](<map>#findings)`. The closings, from the maps:

  | # | Map, finding | Closing |
  |---|---|---|
  | 1 | `test_argv_guard.md` 1 | Milestone 5. |
  | 2 | `test_argv_guard.md` 2 | None, by design. |
  | 3 | `test_detach.md` 1 | Milestone 5. |
  | 4 | `test_detach.md` 2 | Milestone 5. |
  | 5 | `test_detach.md` 3 | Milestone 5. |
  | 6 | `test_locks.md` 1 | Milestones 4 and 5. |
  | 7 | `test_locks.md` 2 | None, by design. |
  | 8 | `test_locks.md` 3 | None, by design. |
  | 9 | `test_claude_limits.md` 1 | Closed by card `07d3f60d`. |
  | 10 | `test_launcher.md` 1 | None, by design. |
  | 11 | `test_launcher.md` 2 | Closed by card `5b8bca8a`. |
  | 12 | `launcher_seam.md` 1 | Milestone 3, the maintainer's call. |
  | 13 | `test_limits.md` 2 (new, §4.3) | Milestone 3, the maintainer's call. |

- A line after the entries: `test_base.md`, `test_claude.md` and `test_registry.md` have no findings.
- `### Milestone-wide findings` is added only if the engineer finds one while checking; the author found none.
- The closing line `Here "design" means ...` as milestone 2's, if any entry cites the design by line.

### 4.3 `test_limits.md`

- Row l. 21 keeps the verdict `left` and its counts (so milestone 1's row 3 / 2 / 1 / 1 stays true); its note no
  longer says the seam does not exist. New note: it scans the source tree and `README.md` for the parser's name and
  wording, which is not a unit test; the import half is held for the other modules by the profile's module rules
  (`xarch check --strict`); see Finding 2. The note names no card of milestone 3.
- `## Findings` gains entry 2 (the file's existing entry is a `- ` bullet; the new one follows the same form): no gate
  test or guard checks that only the `claude` adapter's files (`application/logic/claude.py`, `claude_limits.py`) name
  `claude_limits` or quote `hit your`; today only `claude.py` imports it and no other module may (profile); a `harness`
  file or `README.md` quoting the wording would pass every gate. Milestone 3, the maintainer's call.

### 4.4 Every `left` row of milestone 3 names its reason and no card of milestone 3

The engineer greps the `| left |` rows of the eight milestone-3 maps and of `test_limits.md`, and the `## Not
replayed` bullets of `launcher_seam.md`, for `card ` and `03.3.`. After §4.3, none matches (the author checked:
`test_argv_guard.md:44`, `test_base.md:31`, `test_launcher.md:79,101,102`, `test_claude.md:45-48`,
`test_detach.md:49` each give a reason and name no card).

### 4.5 `## Not yet brought over` (README l. 823 on)

The "Milestone 3 brought over" list stays; the engineer checks each name it gives against `unlit/` (`rg` for each
class or function named) and fixes any that does not exist. The `**Source files**` and `**Test files**` tables keep no
row owned by milestone 3 (none exists today).

### 4.6 `engine-deviations.md`

No section is added unless the engineer, checking the commits of milestone 3 (`git log --oneline main..HEAD`) and the
maps' notes for a behaviour `unlit` changed against `am` to fix a defect, finds one without a section. Such a section
follows the file's template (`am` / `unlit` / Differs from / Commit / Milestone 5). The author found none (§3).

## 5. Out of scope

- Any change under `unlit/`, `tests/` (including a new guard test for `test_limits.md` Finding 2, or a test that the
  README's counts match the maps: no earlier milestone has one), `tests/scenario/`, the `am` pin, `architecture/`.
- Editing a map's `## Tests` rows other than `test_limits.md:21`'s note; re-deciding any verdict.
- Milestones 1 and 2's sections of the README, `test_paths.md`'s findings (gathered in milestone 2's list).
- The isolation tests under real `bwrap` / `unshare` (`launcher_seam.md` Finding 1): the maintainer's call.
- Sibling cards 03.3.1.1 to 03.3.3.3: their code and maps are done; this card reads them.

## 6. How the numbers are checked

From the worktree root, for each map `M` in `docs/project/engine-test-map/`:

```bash
awk '/^## Tests/{p=1;next} /^## /{p=0} p' M | grep -c '^| `test_'     # Tests
awk '/^## Tests/{p=1;next} /^## /{p=0} p' M | grep -c '| left |'      # Left
awk '/^## Tests/{p=1;next} /^## /{p=0} p' M | grep -c '| added |'     # added rows
awk '/^## Added/{p=1;next} /^## /{p=0} p' M | grep -c '^- '           # Added bullets
grep -c '^    def test_\|^def test_' /home/mtts/Code/agent-manager-pin/<am test file>   # am's own count
```

`Mapped = Tests - Left`; `Added = added rows + Added bullets`. For `launcher_seam.md`: rows of `## Tests` beginning
`` | ` `` (72), bullets of `## Not replayed` (4).

## 7. Tests (proof)

No new test: the card changes Markdown only. The proof is the existing gate:

| Test | Tier | Why it proves this card |
|---|---|---|
| `tests/architecture/test_findings_name_their_closing.py::test_every_finding_names_what_closes_it` | architecture (meta, runs under `uv run pytest -q`) | reads every `## Findings` and `## Milestone N: findings` section, including the new milestone-3 list and `test_limits.md`'s new entry, and fails on an entry whose last sentence is not a closing |
| `tests/architecture/test_map_rows_name_real_tests.py` (all its tests) | architecture (meta) | every non-`left` row of every map, and any test the README's table or entries name in a table, still resolves to a defined test |
| `uv run ruff check`, `uv run xarch check --strict` | gate | unchanged code stays green |

The counts of §4.1 are checked by hand with §6's commands; the engineer records the command output in the task's
report.

## 8. Review focus

1. A total that silently drops the three milestone-1-style maps again: the total must be 156 / 146 / 10 / 52 (or the
   recount), not 100 / 92 / 8 / 18.
2. A gathered entry whose closing differs from its map's (e.g. `test_locks.md` 1 written "Milestone 4" instead of
   "Milestones 4 and 5").
3. Numbering restarting under each file heading, unlike milestones 1 and 2.
4. A `**Total**`-line or seam-row change that makes `test_map_rows_name_real_tests.py` read a table cell as a test
   reference (the README's tables name no `tests/...::` reference; keep it so).
5. `test_limits.md:21` reworded in a way that names a milestone-3 card, or changes its verdict and so milestone 1's
   row.

## 9. Done when

- README has one `## Milestone 3: the files mapped` (one table, total, seam row, notes) and one `## Milestone 3:
  findings` (13 entries, numbered 1-13, each with closing and link).
- `test_limits.md:21`'s note is current and the file has Finding 2.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.

---

# 03.3.4.1 Milestone 3 test map gathered Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gather milestone 3's test map into the README: one counted table and one numbered findings list, both true
to the map files, and bring `test_limits.md`'s stale `left` row up to date with a new Finding 2.

**Architecture:** Markdown only. Task 1 corrects `docs/project/engine-test-map/test_limits.md`, so that the finding
Task 2 gathers exists. Task 2 replaces README l. 770-821 (`## Milestone 3: the files mapped` and
`## Milestone 3: findings`) whole, then runs the spec's checks (§4.4, §4.5, §4.6) and the gates. Each step that
changes a file is preceded by a shell assertion that fails on today's text (RED) and followed by the same assertion
passing (GREEN).

**Tech Stack:** Markdown; `awk`, `grep`, `rg`, `python3` for the splice; `uv run pytest -q`, `uv run ruff check`,
`uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/03-3-4-1-docs-the-test-a6dd5cdb.md` (above, verbatim).

## Global Constraints

- Docs only: no file under `unlit/`, `tests/`, `tests/scenario/`, `architecture/` changes; the `am` pin
  (`/home/mtts/Code/agent-manager-pin`) is read, never edited.
- A Findings entry's last sentence (links after it stripped) must be one of: ``Closed by card `<8 hex>` ``,
  `Closed by ... (engine-deviations.md...)`, `Milestone 4` / `Milestone 5` / `Milestones 4 and 5`,
  `Milestone <n>, the maintainer's call`, `None, by design`, each optionally followed by `.`, `,`, `:`, `;` or ` (`.
- The README's milestone-3 entries are numbered 1 to 13 through the whole section, not restarted per file.
- `test_limits.md:21` keeps the verdict `left` and names no card of milestone 3.
- The total is 156 / 146 / 10 / 52; the seam row (68 / 4 / 0) is not summed.
- Never loosen a profile, guard, gate or test. All three gates green at the end.
- Write what the code says, not what a spec promised: where the map or this plan disagrees with the code, the code
  wins and the text is corrected.

**Correction to spec §3 / §4.3 found while planning.** The spec says "today, in `unlit/`, only
`application/logic/claude.py` imports `claude_limits`". That is false:
`unlit/modules/harness/application/services/limit_service.py:5` also has
`from unlit.modules.harness.application.logic.claude_limits import parse_limit` (`LimitService.read_limit`, which is
`am`'s `claude_limits.read_limit` moved into a generic service). `am`'s
`test_generic_modules_neither_import_nor_quote_the_claude_limit_parser` would name that file. The text below
(`test_limits.md` Finding 2 and README entry 13) says so. Fixing the code is out of this card's scope (§5: no change
under `unlit/`); the closing stays `Milestone 3, the maintainer's call.`, which is the maintainer's to settle.
Verify it yourself before writing (Task 1, Step 1).

## Review Focus

1. A total that drops the three milestone-1-style maps again (100 / 92 / 8 / 18): Task 2 Step 1 asserts the line
   `| **Total** | | | 156 | 146 | 10 | 52 |`.
2. A gathered closing that differs from its map's (`test_locks.md` 1 must read `Milestones 4 and 5`): Task 2 Step 5
   greps each of the 13 closings.
3. Numbering that restarts under each bold file heading: Task 2 Step 5 asserts the entries are `1.` … `13.` in order.
4. The line after the entries ("`test_base.md` … have no findings.") glued to entry 13 without a blank line, so the
   findings meta-test reads it as entry 13's last sentence and fails: the replacement block keeps a blank line, and
   `test_findings_name_their_closing.py` runs in Task 2 Step 6.
5. `test_limits.md:21` reworded to name a milestone-3 card or to change its verdict (which would break milestone 1's
   row 3 / 2 / 1 / 1): Task 1 Step 4 asserts the row is still `left` and contains neither `card ` nor `03.3.`.

---

### Task 1: `test_limits.md`: current `left` note and Finding 2

**Files:**
- Modify: `docs/project/engine-test-map/test_limits.md:7-8` (Findings), `:21` (row note)
- Test: `tests/architecture/test_findings_name_their_closing.py`, `tests/architecture/test_map_rows_name_real_tests.py`
  (existing; no change)

**Interfaces:**
- Consumes: nothing.
- Produces: `test_limits.md` `## Findings` entry 2 (a `- ` bullet), which Task 2's README entry 13 links as
  `[test_limits.md, Finding 2](test_limits.md#findings)`.

- [ ] **Step 1: Check the facts the new text states**

Run, from the worktree root:

```bash
rg -n 'claude_limits|hit your' unlit README.md
```

Expected (order may differ):

```
unlit/modules/harness/application/services/limit_service.py:5:from unlit.modules.harness.application.logic.claude_limits import parse_limit
unlit/modules/harness/application/logic/claude.py:10:from unlit.modules.harness.application.logic.claude_limits import parse_limit
unlit/modules/harness/application/logic/claude_limits.py:...   (one or two lines inside the parser itself)
```

No hit in `README.md`, no hit outside `unlit/modules/harness/`. If the output differs, write what it shows in Step 3's
text instead (e.g. drop the `limit_service.py` clause if it no longer imports the parser).

- [ ] **Step 2: Write the failing check (RED)**

```bash
cd docs/project/engine-test-map
grep -c 'does not exist until milestone 3' test_limits.md          # expect 1 (stale note present)
awk '/^## Findings/{p=1;next} /^## /{p=0} p' test_limits.md | grep -c '^- '   # expect 1 (one entry today)
cd -
```

Both are the "before" state; Step 4 asserts the opposite.

- [ ] **Step 3: Edit `test_limits.md`**

Replace line 21 whole with (one line, no `|` inside the note):

```markdown
| `test_generic_modules_neither_import_nor_quote_the_claude_limit_parser:12` | left | — | it scans the source tree and `README.md` for the parser's name and wording, which is not a unit test; the profile's module rules (`xarch check --strict`) keep the other modules from importing the parser, and nothing checks the files of `harness` or the wording: Finding 2 |
```

Replace lines 7-8 (the `## Findings` bullet) with the same bullet followed by the new one:

```markdown
- `read_tail` (the last 16384 bytes of a log, `None` when unreadable) is now `LocalLogTail.tail`, proved by
  `tests/modules/harness/adapters/test_local_log_tail.py`. Closed by card `54029bf4`.
- No gate test or guard checks what this file's `left` test checks: that only the `claude` adapter's files
  (`application/logic/claude.py`, `claude_limits.py`) name `claude_limits` or quote `hit your`. Today
  `application/logic/claude.py` and `application/services/limit_service.py` (`LimitService.read_limit`, `am`'s
  `claude_limits.read_limit`) both import `parse_limit` from `claude_limits`, so `am`'s test run on `unlit`'s tree
  would name `limit_service.py`. The profile keeps the other modules from importing it (another module reaches
  `harness` only through its `contract/`); nothing keeps another `harness` file or `README.md` from naming the parser
  or quoting the wording, and either would pass every gate. Milestone 3, the maintainer's call.
```

- [ ] **Step 4: Run the check again (GREEN)**

```bash
cd docs/project/engine-test-map
grep -c 'does not exist until milestone 3' test_limits.md          # expect 0
awk '/^## Findings/{p=1;next} /^## /{p=0} p' test_limits.md | grep -c '^- '   # expect 2
grep 'test_generic_modules_neither' test_limits.md | grep -c '| left |'          # expect 1
grep 'test_generic_modules_neither' test_limits.md | grep -cE 'card |03\.3\.'    # expect 0
awk '/^## Tests/{p=1;next} /^## /{p=0} p' test_limits.md | grep -c '^| `test_'   # expect 3
awk '/^## Tests/{p=1;next} /^## /{p=0} p' test_limits.md | grep -c '| left |'    # expect 1
cd -
```

The row moved from line 21 to line 28 (the Findings block above it grew by 7 lines); the checks find it by name.

Then:

```bash
timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_limits.md
git commit -m "docs: test_limits.md's left row names its reason, Finding 2 records the unguarded Claude wording (card a6dd5cdb)"
```

---

### Task 2: README: milestone 3's table and findings, checked against the maps and the code

**Files:**
- Modify: `docs/project/engine-test-map/README.md:770-821` (from the line `## Milestone 3: the files mapped` up to,
  not including, `## Not yet brought over`)
- Possibly modify: `docs/project/engine-test-map/README.md` `Milestone 3 brought over:` list (Step 7, only on a
  mismatch); `docs/project/engine-deviations.md` (Step 8, only on a missing deviation)
- Test: `tests/architecture/test_findings_name_their_closing.py`, `tests/architecture/test_map_rows_name_real_tests.py`
  (existing; no change)

**Interfaces:**
- Consumes: Task 1's `test_limits.md` Finding 2.
- Produces: nothing a later task uses.

- [ ] **Step 1: Write the failing check (RED)**

```bash
cd docs/project/engine-test-map
grep -c '^## Milestone 3: the files mapped$' README.md                     # expect 1
grep -c '^| \*\*Total\*\* | | | 156 | 146 | 10 | 52 |$' README.md          # expect 0 (today: 100 / 92 / 8 / 18)
awk '/^## Milestone 3: findings/{p=1;next} /^## /{p=0} p' README.md | grep -cE '^[0-9]+\. '   # expect 4 (today)
cd -
```

- [ ] **Step 2: Recount every number from the maps**

```bash
cd docs/project/engine-test-map
for M in test_argv_guard test_detach test_locks test_claude_limits test_base test_claude test_registry test_launcher; do
  f=$M.md
  t=$(awk '/^## Tests/{p=1;next} /^## /{p=0} p' $f | grep -c '^| `test_')
  l=$(awk '/^## Tests/{p=1;next} /^## /{p=0} p' $f | grep -c '| left |')
  a=$(awk '/^## Tests/{p=1;next} /^## /{p=0} p' $f | grep -c '| added |')
  b=$(awk '/^## Added/{p=1;next} /^## /{p=0} p' $f | grep -c '^- ')
  echo "$M Tests=$t Mapped=$((t-l)) Left=$l Added=$((a+b))"
done
awk '/^## Tests/{p=1;next} /^## /{p=0} p' launcher_seam.md | grep -c '^| `'          # cases
awk '/^## Not replayed/{p=1;next} /^## /{p=0} p' launcher_seam.md | grep -c '^- '   # not replayed
for f in tests/test_argv_guard.py tests/test_detach.py tests/test_locks.py tests/harness/test_claude_limits.py \
         tests/harness/test_base.py tests/harness/test_claude.py tests/harness/test_registry.py tests/harness/test_launcher.py; do
  echo "$f $(grep -c '^    def test_\|^def test_' /home/mtts/Code/agent-manager-pin/$f)"
done
cd -
```

Expected (what the planner got on 2026-12-02):

```
test_argv_guard Tests=20 Mapped=19 Left=1 Added=4
test_detach Tests=15 Mapped=14 Left=1 Added=26
test_locks Tests=21 Mapped=21 Left=0 Added=4
test_claude_limits Tests=10 Mapped=10 Left=0 Added=5
test_base Tests=9 Mapped=8 Left=1 Added=1
test_claude Tests=17 Mapped=13 Left=4 Added=2
test_registry Tests=3 Mapped=3 Left=0 Added=0
test_launcher Tests=61 Mapped=58 Left=3 Added=10
72
4
```

and each `am` file's count equal to its map's `Tests`. Paste the output into your task report. If any number differs,
use the recount in Step 3's table and total, not the numbers printed there.

- [ ] **Step 3: Write the replacement block**

Write this exact text to `/tmp/m3-section.md` (it ends with one blank line):

````markdown
## Milestone 3: the files mapped

Counted as in milestone 2 (the rules above milestone 2's table): `Added` counts the rows with the verdict `added` in
`## Tests` plus the bullets of `## Added`. `test_argv_guard.md`, `test_detach.md` and `test_locks.md` have no
`## Added` section, so for them this rule gives the same numbers as milestone 1's.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_argv_guard.md](test_argv_guard.md) | `tests/test_argv_guard.py` | `1270a6ee` | 20 | 19 | 1 | 4 |
| [test_detach.md](test_detach.md) | `tests/test_detach.py` | `780ba591` | 15 | 14 | 1 | 26 |
| [test_locks.md](test_locks.md) | `tests/test_locks.py` | `1d7a9b7a` | 21 | 21 | 0 | 4 |
| [test_claude_limits.md](test_claude_limits.md) | `tests/harness/test_claude_limits.py` | `54029bf4`, `07d3f60d` | 10 | 10 | 0 | 5 |
| [test_base.md](test_base.md) | `tests/harness/test_base.py` | `07d3f60d` | 9 | 8 | 1 | 1 |
| [test_claude.md](test_claude.md) | `tests/harness/test_claude.py` | `07d3f60d` | 17 | 13 | 4 | 2 |
| [test_registry.md](test_registry.md) | `tests/harness/test_registry.py` | `07d3f60d` | 3 | 3 | 0 | 0 |
| [test_launcher.md](test_launcher.md) | `tests/harness/test_launcher.py` | `6d5a7649`, `1d1405df` | 61 | 58 | 3 | 10 |
| **Total** | | | 156 | 146 | 10 | 52 |
| [launcher_seam.md](launcher_seam.md) | — (the launcher's seam recording) | `5b8bca8a` | — | 68 | 4 | 0 |

The `launcher_seam.md` row counts recorded cases, not tests, and is not summed in the total: it maps no `am` test file,
so `Tests` is `—`; `Mapped` is its 68 replayed cases and `Left` its 4 cases under the real `bwrap` and `unshare` (its
`## Not replayed`).

Milestone 3's cards also changed two earlier maps, which stay counted in their own milestone's table:
[test_limits.md](test_limits.md) in milestone 1's and [test_paths.md](test_paths.md) in milestone 2's.

Each of the 10 `left` rows and each of the 4 cases not replayed gives its reason in its map, and none waits for a later
milestone. The import-guard rows `left` in `test_argv_guard.md`, `test_detach.md` and `test_claude.md` (four) are held
by `xarch check --strict`; the 4 cases not replayed are `launcher_seam.md`'s Finding 1.

## Milestone 3: findings

Each entry gives the finding in short, then what closes it, then a link to the full text. The list gathers every
finding of every milestone-3 map, one entry each, including those already closed. "Closed by card" names the card of
this milestone that proves or removes it; "Milestone 4", "Milestone 5" or "Milestones 4 and 5" names the later
milestone whose code proves or removes it; "Milestone 3, the maintainer's call" marks a choice a card of this
milestone flagged for the maintainer, which landing the milestone settles; "None, by design" marks a choice or a fact
that leaves nothing to close.

**test_argv_guard.md**

1. Nothing reads `UNLIT_VERIFY_JSON` back under `--verify-from-env` yet, and no command calls the guard first:
   `bootstrap/` builds `HarnessController.reexec_neutral` and nothing calls it. Milestone 5.
   [test_argv_guard.md, Finding 1](test_argv_guard.md#findings)
2. A `--` taken as another option's value (`unlit run --card -- --verify x`) is read as the terminator, so the guard
   leaves that `--verify` in argv; this fails safe and is `am`'s behaviour. None, by design.
   [test_argv_guard.md, Finding 2](test_argv_guard.md#findings)

**test_detach.md**

3. Nothing calls the detach use cases yet: the `--detach` hand-off, the lease hand-off, the board stem and the
   `BoardLogExistsError` message live in `am`'s `cli.py` and `orchestrate.py`. Milestone 5.
   [test_detach.md, Finding 1](test_detach.md#findings)
4. `am`'s caller rule that no sqlite connection and no heartbeat thread is alive at the fork is a docstring obligation
   on the port `Detacher`, unchecked. Milestone 5. [test_detach.md, Finding 2](test_detach.md#findings)
5. The bootstrap wiring of `HarnessController`'s detach use cases to `runstore` has no test, since no command calls
   them yet. Milestone 5. [test_detach.md, Finding 3](test_detach.md#findings)

**test_locks.md**

6. Nothing calls the lock yet, so it has no port, no fake, no bootstrap wiring and no mapping of `LockTimeoutError` to
   a result; they land with the first user. Milestones 4 and 5: milestone 4 brings the git lock, milestone 5 the
   board's write lock. [test_locks.md, Finding 1](test_locks.md#findings)
7. The lock files live in `<data dir>/locks/`, not in `am`'s `~/.local/share/agent-manager/projects/`, so `am` and
   `unlit` driving one repository at once do not exclude each other. None, by design.
   [test_locks.md, Finding 2](test_locks.md#findings)
8. A positive in-process wait is a real `threading.RLock` wait, not injectable; it is proved without a clock by
   `test_two_threads_serialise_on_the_in_process_layer` and `test_the_flock_gets_only_what_the_in_process_wait_left`.
   None, by design. [test_locks.md, Finding 3](test_locks.md#findings)

**test_claude_limits.md**

9. `ClaudeAdapter.limit_hit` is the `claude` adapter's `limit_hit(text, now)`, proved by
   `tests/modules/harness/application/logic/test_claude.py`, and a missing log by `test_read_limit`'s `unreadable-log`
   row. Closed by card `07d3f60d`. [test_claude_limits.md, Finding 1](test_claude_limits.md#findings)

**test_launcher.md**

10. `kill_tree`'s `PermissionError` branch has no test: Linux's `getpgid` does not refuse a pid of the same user; the
    `ProcessLookupError` branch, which takes the same path, is proved. None, by design.
    [test_launcher.md, Finding 1](test_launcher.md#findings)
11. `IsolationService.probe`'s refusal of a mode other than `bwrap` or `unshare` cannot be reached through the
    controller; the service's replay of `probe_refuses_direct`, `probe_refuses_container` and `probe_refuses_docker`
    proves it. Closed by card `5b8bca8a`. [test_launcher.md, Finding 2](test_launcher.md#findings)

**launcher_seam.md**

12. The isolated runs under the real `bwrap` and `unshare` (the log, the ready file and the tree kill of four cases)
    are proved by no gate test; the wrapped argv is. Milestone 3, the maintainer's call.
    [launcher_seam.md, Finding 1](launcher_seam.md#findings)

**test_limits.md**

13. No gate test or guard checks that only the `claude` adapter's files name `claude_limits` or quote `hit your`:
    `application/services/limit_service.py` imports `parse_limit` too, and a `harness` file or `README.md` quoting the
    wording would pass every gate. Milestone 3, the maintainer's call.
    [test_limits.md, Finding 2](test_limits.md#findings)

`test_base.md`, `test_claude.md` and `test_registry.md` have no findings.

````

If Step 2's recount differed from the numbers in the table, edit the table and the `**Total**` row in
`/tmp/m3-section.md` to the recount now. If Task 1 Step 1 showed `limit_service.py` no longer imports the parser,
drop the clause "`application/services/limit_service.py` imports `parse_limit` too, and" from entry 13 (and keep it
consistent with Task 1's Finding 2). No entry cites the design by line, so no `Here "design" means ...` line follows.

- [ ] **Step 4: Splice the block into the README**

```bash
python3 - <<'EOF'
from pathlib import Path
readme = Path("docs/project/engine-test-map/README.md")
text = readme.read_text()
start = text.index("## Milestone 3: the files mapped\n")
end = text.index("## Not yet brought over\n")
readme.write_text(text[:start] + Path("/tmp/m3-section.md").read_text() + text[end:])
EOF
git diff --stat
```

Expected: only `docs/project/engine-test-map/README.md` changed; `git diff` shows nothing before the old
`## Milestone 3: the files mapped` line and nothing from `## Not yet brought over` on.

- [ ] **Step 5: Run the checks again (GREEN)**

```bash
cd docs/project/engine-test-map
grep -c '^## Milestone 3: the files mapped$' README.md                   # expect 1
grep -c '^## Milestone 3: findings$' README.md                           # expect 1
grep -c '^| \*\*Total\*\* | | | 156 | 146 | 10 | 52 |$' README.md        # expect 1
grep -c '^| \*\*Total\*\* | | | 100 | 92 | 8 | 18 |$' README.md          # expect 0
grep -c '^| \[launcher_seam.md\](launcher_seam.md) | — (the launcher.s seam recording) | `5b8bca8a` | — | 68 | 4 | 0 |$' README.md   # expect 1
awk '/^## Milestone 3: findings/{p=1;next} /^## /{p=0} p' README.md | grep -oE '^[0-9]+\. ' | tr -d '. ' | paste -sd' '
# expect: 1 2 3 4 5 6 7 8 9 10 11 12 13
awk '/^## Milestone 3: findings/{p=1;next} /^## /{p=0} p' README.md | tr '\n' ' ' | grep -oE '(Milestones 4 and 5|Milestone [345](, the maintainer.s call)?|None, by design|Closed by card `[0-9a-f]{8}`)[.:]' | paste -sd'|'
# expect, in order:
# Milestone 5.|None, by design.|Milestone 5.|Milestone 5.|Milestone 5.|Milestones 4 and 5:|None, by design.|None, by design.|Closed by card `07d3f60d`.|None, by design.|Closed by card `5b8bca8a`.|Milestone 3, the maintainer's call.|Milestone 3, the maintainer's call.
cd -
```

Then compare each closing against its map's own entry (spec §4.2 table): `test_argv_guard.md` 1 `Milestone 5.`, 2
`None, by design.`; `test_detach.md` 1-3 `Milestone 5.`; `test_locks.md` 1 `Milestones 4 and 5`, 2-3
`None, by design.`; `test_claude_limits.md` 1 ``Closed by card `07d3f60d`.``; `test_launcher.md` 1 `None, by design.`,
2 ``Closed by card `5b8bca8a`.``; `launcher_seam.md` 1 and `test_limits.md` 2 `Milestone 3, the maintainer's call.`

- [ ] **Step 6: Run the meta-tests**

```bash
timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py
```

Expected: all pass. A failure `README.md:<n>: finding names no closing` means entry `<n>`'s last sentence is not a
closing (most often: the closing line is not followed by a blank line before the next text); fix the text, not the
test.

- [ ] **Step 7: Check `left` rows (spec §4.4) and the "Milestone 3 brought over" list (spec §4.5)**

```bash
cd docs/project/engine-test-map
for M in test_argv_guard test_detach test_locks test_claude_limits test_base test_claude test_registry test_launcher test_limits; do
  awk -v m=$M '/^## Tests/{p=1;next} /^## /{p=0} p && /\| left \|/ {print m": "$0}' $M.md
done | grep -E 'card |03\.3\.'
awk '/^## Not replayed/{p=1;next} /^## /{p=0} p' launcher_seam.md | grep -E 'card |03\.3\.'
cd -
```

Expected: no output from either grep (exit 1).

```bash
for n in ReexecNeutralService reexec_neutral 'class Reexec\b' InterpreterReexec replace_process DetachFiles \
         LocalDetachFiles 'class Detacher\b' ForkDetacher 'class Spawned\b' 'class OpenRunLog\b' 'class OpenBoardLog\b' \
         'class WriteReport\b' 'class Detach\b' boards_path 'class OpenRunFolder\b' 'class OpenBoardsFolder\b' \
         StoreFoldersService 'class StoreFolders\b' 'class RunFolders\b' RunstoreRunFolders 'class ProcessLock\b' \
         'class ProcessLocks\b' FlockFiles LocalLogTail; do
  printf '%s: %s\n' "$n" "$(rg -l "$n" unlit | head -1)"
done
ls unlit/modules/harness/application/logic/argv_guard.py unlit/modules/harness/application/logic/detach_files.py \
   unlit/infra/private_files.py unlit/infra/process_fork.py unlit/infra/process_exec.py \
   unlit/modules/harness/domain/published.py unlit/modules/harness/domain/errors.py
```

Expected: every name prints a file under `unlit/`, every `ls` path exists (the planner saw all of them). For a name
with no hit, find where the thing lives today (`rg` a shorter part of the name) and correct that name in the README's
`Milestone 3 brought over:` list. Then confirm the `**Source files**` and `**Test files**` tables have no row owned by
milestone 3:

```bash
awk '/^\*\*Source files\*\*/{p=1} /^Every `__init__.py`/{p=0} p' docs/project/engine-test-map/README.md | grep -c '^| 3'
awk '/^\*\*Test files\*\*/{p=1} /^The "none" row/{p=0} p' docs/project/engine-test-map/README.md | grep -c '^| 3'
```

Expected: `0` and `0`.

- [ ] **Step 8: Check for a missing deviation (spec §4.6)**

```bash
git log --oneline main..HEAD
grep -n '^## ' docs/project/engine-deviations.md
```

Read the subjects of milestone 3's commits (cards `1270a6ee`, `780ba591`, `1d7a9b7a`, `54029bf4`, `07d3f60d`,
`6d5a7649`, `1d1405df`, `5b8bca8a`). Each behaviour `unlit` changed against `am` to fix a defect must have a section;
the planner found these four, all present: `` `Detach` opens the log before it forks `` (`90f014c`),
`A failed fork closes the go pipe` (`161cb5d`), `A detached child's output comes before its traceback` (`161cb5d`),
`` A hung probe raises `ProbeTimedOutError` `` (`b0e2f49`). Not deviations: `UNLIT_VERIFY_JSON` (the design's
rename), the `<data dir>/locks/` folder, `test_argv_guard.md` Finding 2 (`am`'s behaviour), `wrap_argv` dropping
`cwd`, the per-instance probe cache, `limit_hit` taking text, and `LimitService` holding `read_limit` (layout changes).
If you find a defect fix with no section, add one following the file's template (`- **`am`.**`, `- **`unlit`.**`,
`- **Differs from.**`, `- **Commit.**`, `- **Milestone 5.**`); otherwise change nothing. Record which you did in the
task report.

- [ ] **Step 9: Run the full gates**

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
git status --short
```

Expected: pytest all pass, ruff `All checks passed!`, xarch clean; `git status` lists only
`docs/project/engine-test-map/README.md` (and `docs/project/engine-deviations.md` only if Step 8 added a section).

- [ ] **Step 10: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -m "docs: milestone 3's test map in one table with its total, and its 13 findings numbered through (card a6dd5cdb)"
```

(Add `docs/project/engine-deviations.md` to the `git add` only if Step 8 changed it.)

---

## Self-review against the spec

- §1 goal 1 (one table, total, seam row) → Task 2 Steps 2-5. Goal 2 (13 entries numbered through, closing, link) →
  Task 2 Steps 3, 5, 6.
- §4.1 lead paragraph, table, seam paragraph, earlier-maps paragraph, `left`-rows paragraph, recount first → Task 2
  Steps 2-3.
- §4.2 lead paragraph, headings in order, 13 entries with the table's closings, the no-findings line, no
  milestone-wide subsection, no design-line closer (no entry cites the design by line) → Task 2 Step 3, checked Step 5.
- §4.3 `test_limits.md` row note and Finding 2 → Task 1 (with the planner's correction on `limit_service.py`).
- §4.4 → Task 2 Step 7. §4.5 → Task 2 Step 7. §4.6 → Task 2 Step 8. §7 and §9 gates → Task 1 Step 4, Task 2 Steps 6
  and 9.
- §5 out of scope respected: no step touches `unlit/`, `tests/`, the pin, `architecture/`, milestones 1-2's sections, or
  any verdict.
- §8 review focus → the Review Focus list above, each with its check step.
<!-- task-pipeline: validated -->
