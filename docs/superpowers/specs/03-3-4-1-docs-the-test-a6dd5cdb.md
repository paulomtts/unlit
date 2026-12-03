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
