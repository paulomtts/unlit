# 03.5.9.2 replay: the contract and feed families

Card `39a191fc`, story S9 ("The replay") of milestone 5, the second of its seven cards; blocked by `77cfa7d5`
(03.5.9.1, the harness and the subject), which is done on this branch. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M5**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P3**). The sibling spec this card builds on is
`docs/superpowers/specs/03-5-9-1-replay-the-77cfa7d5.md` (cited **R1**). `<name>.json:N` is line `N` of
`tests/scenario/recordings/<name>.json`.

## 1. Goal

Replay the 20 scenarios of the contract and feed families against `unlit` and make each one equal its recording's
expected form, or record why it cannot:

- `feed_*` (8): `feed_snapshot_race`, `feed_cursor_above_head`, `feed_cursor_at_head`, `feed_replaced_larger`,
  `feed_replaced_smaller`, `feed_from_now`, `feed_refusals`, `feed_since_seq_resume`;
- `contract_*` (12): `contract_am`, `contract_run`, `contract_status`, `contract_runs`, `contract_events`,
  `contract_logs`, `contract_watch`, `contract_backup`, `contract_resume`, `contract_pause`, `contract_cancel`,
  `contract_reset`.

Each of the 20 rows of `docs/project/engine-test-map/replay.md` that now says `left | card 03.5.9.2, contract and feed`
becomes `replayed`, `deviation` (with links) or, only where section 8 allows it, stays `left` with its reason.

Observable result: `uv run pytest tests/scenario -k feed -q` and `uv run pytest tests/scenario -k contract -q` pass,
and each runs the 8 or 12 parametrised replays named above (plus the recordings' own frozen tests whose names match).

## 2. Inherited constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, masks
  (`masking.py`), checks, scenario functions and the stand-in are never edited (M5 §7 l. 142-153, §7a l. 169-174, §10
  Call 5 l. 215; card). Section 3 says which files this card changes.
- The scenario functions and their checks are reused, not copied (M5 §7 l. 142-149).
- A difference is (a) an `unlit` defect: fixed in the owning module, failing test first; (b) an `am` defect or a decided
  difference the recording carries: a section of `docs/project/engine-deviations.md` with the scenario and the
  recording's line, and an `Expectation` naming it; (c) a mask that hid something: a `## Findings` entry, never a widened
  mask (M5 §7 l. 154-157; R1 §6).
- The replay map: one row per scenario, `replayed`, `deviation` with links, or `left` with the reason (M5 §7
  l. 158-159).
- The engine speaks as `unlit`: tool names `am`, `brd` become `unlit`, `AM_` becomes `UNLIT_`; no other word changes
  (P3 §5 l. 112-119). The store's database is `runs.db`, beside `unlit.db` (P3 §6 l. 144).
- Frozen contracts: the event line (including the follower's hello keys, `feed_contract.HELLO_KEYS`), the envelope
  `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`, exit codes 0, 1, 3 (and Typer's 2 for a usage
  error). A scenario that can only pass by changing one stops the card (M5 §7a l. 172-174).
- Waits on events, files and pids; never a time budget (M5 §7 l. 160-161; `test_no_wall_clock.py`).
- The replay runs in CI's `scenario` job, never under `uv run pytest -q` (M5 §10 Call 6; `pyproject.toml`
  `norecursedirs`).
- No `#` comments, contract-only docstrings, no skip or xfail, no private names reached from a test; never loosen a
  guard, a gate, the profile or an existing test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 3. Files

Each placement was checked with `uv run xarch where` (scenario tier for `tests/scenario/*`, rendering tier for
`tests/cli/commands/test_run.py`).

| File | Change |
|---|---|
| `tests/scenario/replay_subject.py` (03.5.9.1's) | `REPLAYED` grows by the 20 names (section 4.1); `replay` applies the renamed backup mask (section 4.5). Nothing else. |
| `tests/scenario/replay_expected.py` (03.5.9.1's) | New `Expectation`s appended to `EXPECTATIONS` (section 5). |
| `tests/scenario/test_replay_runs.py` (03.5.9.1's) | The first test applies `SEAMS` beside `CHECK_SEAMS` and calls the check through `check_form(name)` (section 4.4). |
| `tests/scenario/replay_seams.py` (new) | `Seam`, `SEAMS`, `as_am_read`, `check_form` (section 4). |
| `tests/scenario/replay_help.py` (new) | `HELP_TEXTS`, the pinned help of `unlit` (section 5.6). |
| `tests/scenario/test_replay_contract_feed.py` (new) | The fast tests of section 7.2. |
| `unlit/cli/commands/run.py`, maybe `resume.py` | The `--isolation` usage error, section 6.1. |
| `tests/cli/commands/test_run.py` (and `test_resume.py` if needed) | Its failing test first. |
| `docs/project/engine-deviations.md` | New sections, section 5. |
| `docs/project/engine-test-map/replay.md` | The 20 rows (section 8). |

**Why 03.5.9.1's three files change** (Call 1). `test_the_replay_map_has_one_row_per_scenario` asserts that the
non-`left` rows of the map, in order, equal `REPLAYED`; no row can leave `left` without `REPLAYED` growing, and R1 §4.7
says "Later cards of S9 add theirs". The frozen set is every file under `tests/scenario/` that is not a `replay_*.py` or
`test_replay_*.py` file: `git diff main -- tests/scenario` must touch nothing else. The change to
`test_replay_runs.py` widens what the replay drives; it removes no assertion.

## 4. The seams and the check form (`replay_seams.py`)

The contract scenarios run their checks inline, over the raw body, while they run (`milestone_run.checked`), and those
checks hold `am`'s literal texts (`contract_setup.USAGE_HEAD = "Usage: am"`, `contract_reads.MACHINE_WIDE`, fragments
such as `'am status'`). Several scenario functions also name `am`'s files. A seam replaces one attribute of a frozen
module for the duration of one replay (pytest `monkeypatch`, undone after the test), exactly as 03.5.9.1's
`CHECK_SEAMS` does for `one_card_run`.

### 4.1 `REPLAYED`

In the order of `recorder.SCENARIOS` (the map test compares the order): `one_card_run`, `wiring_card_run`, then the 8
`feed_*` names in the order of section 1, then the 12 `contract_*` names in the order of section 1. Written one name per
line, so sibling cards' additions merge line by line. A row this card leaves `left` (section 8) is not in `REPLAYED`.

### 4.2 `as_am_read(value: object) -> object` and `check_form(name: str) -> Callable[[object], object]`

`as_am_read` is the form a check written for `am` reads: first, in every string and key, each rename of `READ_RENAMES`
(below) is applied, then `replay_subject.as_am`. Rebuilds lists and dicts; leaves its input unchanged.
`READ_RENAMES` is a tuple of `(unlit text, am text)` pairs, each the exact inverse of one rewrite of section 5 on the
texts a check reads, and nothing else. Known now:

| `unlit` text | `am` text | Inverse of |
|---|---|---|
| `` (`unlit runs`` | `` (`agent-manager runs`` | 5.1 |
| `` (`unlit status `` | `` (`agent-manager status `` | 5.1 |
| `` `unlit status <run>` shows the run as it stands`` (any run text) | the same with `agent-manager status` | 5.1 |
| `/data/unlit/backups/unlit-` | `/data/agent-manager/backups/am-` | 5.4 with `run-tree` |

The prefixes are load-bearing: `` ; `unlit status X` shows it `` in a cancel or pause refusal is `am status` in `am`'s
text (`contract_cancel`, check fragment `'am status'`), which plain `as_am` already gives; only the `(` form and the
resume refusal's `shows the run as it stands` form say `agent-manager`. The implementer adds a pair only when a replay's
check fails on a text whose `am` form a section 5 rewrite decides, and adds its table test row (section 7.2).

`check_form(name)` is `as_am_read` for the 12 `contract_*` names and `as_am` for every other name.

### 4.3 `Seam` and `SEAMS`

`Seam`: a frozen dataclass `(owner: object, name: str, wrap: Callable[[object], object])`. `owner` is a module, a class
or a dict; applying the seam sets `owner.<name>` (or `owner[name]` for a dict) to `wrap(<the current value>)`.

`SEAMS: dict[str, tuple[Seam, ...]]`, one entry per scenario that needs one:

- **The inline check of every `contract_*` scenario**, wrapped so it reads `as_am_read(body)`. The attribute is the one
  the scenario function looks up at call time: `contract_run.CHECKS["contract_am"]`, `contract_run.contract_run_failures`,
  `contract_reads.contract_status_failures`, `contract_reads.contract_runs_failures`,
  `contract_reads.contract_events_failures`, `contract_reads.CHECKS["contract_logs"]`,
  `contract_reads.CHECKS["contract_watch"]`, `contract_reads.contract_backup_failures`,
  `contract_control.CHECKS["contract_resume"]`, `contract_control.contract_pause_failures`,
  `contract_control.contract_cancel_failures`, `contract_control.contract_reset_failures` (read from the source at
  `contract_run.py:393,433`, `contract_reads.py:221,289,413,485,587,664`, `contract_control.py:227,246,272,299`).
  `recorder.CHECKS` is a merged copy and is not patched; the test calls it through `check_form` (4.4).
- **`contract_status`:** `contract_reads.STORE_ENTRY` set to `f"{contract_setup.DATA_FOLDER}/runs.db"` (the scenario
  reads `data_tree` before and after the first run, `contract_reads.py:204-206`; the sandbox's `agent-manager` link
  lists `unlit`'s data folder). Deviation 5.3.
- **`contract_backup`:** `contract_reads.stamp_near` wrapped so it reads the path with `/backups/unlit-` renamed to
  `/backups/am-` (it parses `am-%Y%m%dT%H%M%SZ.db`, `contract_reads.py:611-617`). Deviation 5.4.
- **`feed_replaced_larger`, `feed_replaced_smaller`:** `feed_contract.Feed.replace_database` replaced by a method that
  removes `runs.db`, `runs.db-wal` and `runs.db-shm` (with `missing_ok`) from `sandbox.data_home / "agent-manager"`.
  Without it the frozen method unlinks `am.db*`, which do not exist, the store keeps its id and the scenario raises
  `expected a new store id` / `expected cursor_reset true` (`feed_contract.py:149-156`). Deviation 5.3.

Further seams are added only on the same terms: a frozen module attribute that names `am`'s text or files, replaced for
the run by its `unlit` counterpart, tied to a section of section 5.

### 4.4 The replay test

`test_the_replay_matches_its_recording[name]` applies `CHECK_SEAMS` (unchanged) and then each `Seam` of
`SEAMS.get(name, ())` with `monkeypatch`; replays; asserts `recorder.CHECKS[name](check_form(name)(value)) == []`; and
asserts the dump equals `expected_form(name)`'s, with the diff as the message, as now. For `one_card_run` and
`wiring_card_run` nothing changes (`check_form` gives `as_am`, no `SEAMS` entry).

### 4.5 The renamed backup mask

`masking.BACKUP_STAMP` masks `am-<UTC stamp>.db` to `am-<stamp>.db`; `unlit`'s default backup is
`backups/unlit-<UTC stamp>.db` (`StoreLayout.backup_path`, `unlit/modules/runstore/domain/store_layout.py:49-53`), which
no frozen mask covers. `replay()` applies, after `masking.mask`, one mask of its own: the same token with `unlit-` for
`am-` (`unlit-\d{8}T\d{6}Z\.db`, the same boundaries as `BACKUP_STAMP`) replaced by `unlit-<stamp>.db`. It is the
`as_unlit` image of the frozen mask: it matches nothing in `am`'s form the frozen mask would not. Call 3.

## 5. The expected form: new expectations and their deviations

Each is appended to `EXPECTATIONS`, after R1's four, in this order; each names a `## ` section of
`engine-deviations.md` in the file's format (`am`, `unlit`, Differs from with scenarios and recording lines, Commit,
Milestone 5); each walks strings, keys, lists and dicts, returns a new value and leaves its input; each changes nothing
in `one_card_run` and `wiring_card_run` (their replays still pass).

### 5.1 `refusals-name-unlit`

In every string, `` `agent-manager `` (backtick, the name, a space) becomes `` `unlit ``. Covers the unknown-run,
unknown-card and nothing-in-flight refusals of the read and control commands: `contract_status.json:283` (11
occurrences), `contract_logs.json:228,307`, `contract_watch.json:240` (10), `contract_events` (4), `contract_runs` (2),
`contract_resume.json:515`, `contract_run.json:1819`, `contract_pause`, `contract_cancel`, `contract_reset` (1 each).
Deviation: **new** section "Every refusal names the `unlit` command" (am names the distribution `agent-manager` where
its other refusals name `am`; `unlit` names itself, P3 §5), citing the two existing sections it generalises
("`resume`'s refusals name `unlit status`", "The resumed run's unknown-run refusal names `unlit runs`").

### 5.2 Board refusals

- `board-error-argv`: in every string, a `` (argv=[...], exit_code=N)`` suffix of a message is removed
  (`contract_run.json:1402`, three in all, `brd show`, `brd tree`). Deviation: the existing section "`BoardError`
  carries no `argv` and no `exit_code`" (its Milestone 5 line already says so).
- `board-init-names-unlit`: ``run `brd init` there`` becomes ``run `unlit init` there`` (`contract_run.json:1595`). The
  rewrite matches the message phrase only; the recordings' commit subjects `brd init` are not touched. Deviation:
  **new** section "The board's no-project refusal names `unlit init`".

### 5.3 `store-file`

`<tmp>/sandbox/data/unlit/am.db` becomes `<tmp>/sandbox/data/unlit/runs.db` (after `run-tree`; `contract_backup.json:190`,
the `no_database` refusal). Deviation: **new** section "The run database is `runs.db`" (P3 §6 l. 144), which also
records the two seams of section 4.3 that name the file.

### 5.4 `backup-name`

`<tmp>/sandbox/data/unlit/backups/am-<stamp>.db` becomes `<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db`
(`contract_backup.json:292`). Deviation: **new** section "The default backup is named for `unlit`", which records the
renamed mask of 4.5 and the `stamp_near` seam.

**The backup's size.** `size_bytes` is unmasked in the recording (`contract_backup.json:244,293,311`: `258048`, `am.db`'s
size); `unlit` prints `runs.db`'s (`253952` in the probe). The implementer runs `contract_backup` three times. If the
size is the same each time, an expectation `backup-size` rewrites `"size_bytes": 258048` to `unlit`'s value, under a
**new** section "A backup's size is `runs.db`'s". If it varies, `contract_backup` stays `left` (section 8) with a
Findings entry: "the recording holds the backup's size unmasked; a value that differs by run cannot be compared. The
maintainer's call."

### 5.5 `hello-version`

In each dict whose `event` is `"watch"` and which holds the key `unlit` (the hello `as_unlit` renamed): the key becomes
`am` again and its value becomes `importlib.metadata.version("unlit")` (the replay runs the `unlit` of this
interpreter's environment, `replay_subject.UNLIT`). Recordings: `feed_cursor_above_head.json:3578`,
`feed_replaced_larger.json:3230`, `feed_snapshot_race.json:2379`, and `feed_cursor_at_head`, `feed_from_now`,
`feed_replaced_smaller`, `feed_since_seq_resume` (two). The key `am` is part of the frozen stream shape
(`feed_contract.HELLO_KEYS`); `as_unlit` renamed it because it renames every key. Deviation: **new** section "The
follower's hello carries `unlit`'s version under the key `am`", closing `test_cli.md` Finding 26 and README finding 142
(edit their closing lines to name this section, the map's Findings rule).

### 5.6 `help-text` and `usage-width`

**Help.** Each of the 12 `--help` commands (`["--help"]`, and `[<command>, "--help"]` for `run`, `status`, `runs`,
`events`, `logs`, `watch`, `backup`, `resume`, `pause`, `cancel`, `reset`) prints `unlit`'s help, which differs from
`am`'s in ways no rename produces: the root help is the whole program (board and engine, "A dark software factory."),
Typer 0.29 shows a type column (`<bool>` on a flag; `am` pinned Typer 0.27.2), options backed by the profile say
"Omitted: the profile's ..." and drop `[default: ...]`, `brd board` reads `unlit board`, and Rich re-wraps lines the
longer name lengthens. Before pinning, the implementer reads each help diff line by line; a difference outside these
classes is an `unlit` defect (section 6). Then:

- `HELP_TEXTS: dict[tuple[str, ...], str]` in `replay_help.py`: for each of the 12 argvs, the exact stdout `unlit`
  prints with the drive's terminal pins (`drive.TERMINAL_PINS`: `COLUMNS=100`, `NO_COLOR=1`, `TERM=dumb`), written as a
  tuple of lines joined with `"\n"` (each line fits ruff's 140).
- `help-text`: in each command entry whose `argv` is a key of `HELP_TEXTS`, `stdout` becomes the pinned text.
- Deviation: **new** section "Help and usage text is `unlit`'s own", listing the classes above with one recording line
  each (`contract_am.json:141`, `contract_run`'s `run --help`, `contract_logs`'s `logs --help`).

The pin is deliberate, as R1's `SCHEMA_DESCRIPTIONS` is: a change to any help text fails the replay until the pin and
the deviation are updated. The parity proof of the help's content is the scenario's own inline check, which still runs
over every help entry (exit 0, no envelope, `Usage: am` after `as_am_read`, every fragment `am`'s check requires).
Call 2.

**Usage errors.** `usage-width`: in each command entry with `exit_code` 2, each line of `stderr` longer than 100
characters that ends in `│` loses the excess spaces just before that `│`. Rich pads a box to the terminal's width; the
rename (`AM_VERIFY_JSON` to `UNLIT_VERIFY_JSON`, `am` to `unlit`) lengthened the recorded line, and `unlit` printed it
padded to 100 (`contract_run` entries 42-46, the `--verify-from-env` refusals). A line whose excess is not all spaces is
left as it is, and its difference is classified by section 6. Deviation: the section of 5.6.

## 6. `unlit` defects

### 6.1 Known: the `--isolation` usage error carries `Value error, `

`unlit run ... --isolation bogus` exits 2 with
`Invalid value for '--isolation': Value error, 'bogus' is not one of 'auto', 'bwrap', 'unshare', 'none'.`, wrapped
over two box lines; `am` printed `Invalid value for '--isolation': 'bogus' is not one of 'auto', 'bwrap', 'unshare',
'none'.` (`contract_run`, entry 48). The `Value error, ` is Typer 0.29's validation wording for the `Literal` type
(`IsolationRequest`, `unlit/modules/harness/domain/published.py:12`) leaking into text a person reads: an obvious,
fixable defect. Behaviour after the fix: exit 2, a usage error naming `'--isolation'`, the message
`'bogus' is not one of 'auto', 'bwrap', 'unshare', 'none'.`, no `Value error` anywhere, no envelope. The same holds for
`unlit resume --isolation <not none>` if `contract_resume`'s usage errors show the prefix. Owner: `unlit/cli/commands/
run.py` (and `resume.py`); failing test first in `tests/cli/commands/test_run.py` (rendering tier). No deviation
section: the fix restores `am`'s text. The map row notes the fix.

### 6.2 The rule for the rest

Ten of the twelve `contract_*` probes stopped at their first inline failure; the implementer will meet differences no
one has seen. Each is classified by R1 §6 (defect: failing test in the owning module and fix; decided difference:
deviation and expectation; hiding mask: Findings entry, `Milestone 5, the maintainer's call.`; frozen contract: stop).
Two things to look for: whether any read command creates `runs.db` before the first run (`contract_status`'s
`store_created` clause says it must not), and whether `contract_runs`' or `contract_events`' listings differ in any
field beyond the refusal texts.

## 7. Tests

### 7.1 The replays (scenario tier, CI `scenario` job)

| Test | Proves |
|---|---|
| `test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`, the 20 names of `REPLAYED` | The scenario run against `unlit` passes its own inline check and its check over `check_form(name)`, and its masked result equals `expected_form(name)`. Scenario tier: real processes, real git, the stand-in. |
| `test_replay_runs.py::test_as_am_undoes_as_unlit[<name>]`, the 20 | `as_am` inverts `as_unlit` on each new recording (probed: true for all 20). |
| `test_replay_runs.py::test_each_expectation_names_a_section_of_the_deviations` | Every new expectation's anchor exists. Unchanged test. |
| `test_replay_runs.py::test_the_replay_map_has_one_row_per_scenario` | The map's non-`left` rows equal `REPLAYED`; links resolve. Unchanged test. |
| `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]`, `[wiring_card_run]` | The new expectations, the renamed mask and the test's change leave 03.5.9.1's replays passing. |

### 7.2 Fast support tests (`test_replay_contract_feed.py`, scenario tier because the folder is; no `unlit` run)

1. `test_each_new_expectation_rewrites_only_its_form`: a table, two rows per expectation of section 5 (one it rewrites,
   one look-alike it leaves): e.g. `` (`agent-manager runs` lists `` to `` (`unlit runs` lists ``, and
   `"subject": "brd init"` left by `board-init-names-unlit`; a `watch` hello `{"event": "watch", "unlit": "0.2.0", ...}`
   to `{"event": "watch", "am": <installed>, ...}` and a non-`watch` dict with key `unlit` left; a 103-character box line
   with 3 spaces before `│` trimmed to 100 and a 103-character line ending in text left; an entry whose `argv` is a pinned
   key gets the pin and one whose `argv` is not keeps its `stdout`. Each row also asserts the input is unchanged.
2. `test_as_am_read_renames_each_form_back`: one row per `READ_RENAMES` pair, plus `` ; `unlit status X` shows it `` to
   `` ; `am status X` shows it `` (left to `as_am`).
3. `test_every_help_pin_is_a_help_command_of_a_replayed_recording` and
   `test_every_help_command_of_a_replayed_recording_is_pinned`: the keys of `HELP_TEXTS` equal the set of `argv`s
   ending in `--help` across the `REPLAYED` recordings.
4. `test_each_seam_names_an_attribute_its_owner_has`: for every `Seam` of `SEAMS`, the owner has `name` (attribute or
   key), so a renamed frozen attribute fails here and not as a confusing replay diff.
5. `test_the_replaced_database_seam_removes_runs_db_and_its_siblings_only`: in a `tmp_path` sandbox stand-in holding
   `runs.db`, `runs.db-wal`, `runs.db-shm` and `unlit.db`, the replacement method leaves only `unlit.db`; with none
   present it raises nothing.
6. `test_the_renamed_backup_mask`: `.../backups/unlit-20261204T184137Z.db` becomes `.../backups/unlit-<stamp>.db`;
   `unlit-2026.db` and `xunlit-20261204T184137Z.db` are left.

### 7.3 Rendering tier

`tests/cli/commands/test_run.py`: `--isolation bogus` answers exit 2 with the message of 6.1 and no `Value error`
(and the `resume` counterpart if 6.1 applies). Written first, seen failing, then fixed.

## 8. The replay map

The 20 rows of `replay.md`, `unlit test` column
`tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`:

- `feed_refusals`: `replayed` (the probe found no difference).
- the other seven `feed_*`: `deviation`, linking 5.5 and, for the two `feed_replaced_*`, 5.3.
- each `contract_*`: `deviation`, linking every section whose expectation changes its expected form (5.1 to 5.6 as they
  apply) and naming any `unlit` fix (6.1).
- `left` only for: `contract_backup` if its size varies by run (5.4), or a scenario that cannot be driven without
  editing a frozen file (M5 §7 l. 148-149, Call 5). A `left` note starts `card 03.5.9.2, ` (the map test's form) and
  gives the reason; the name is then not in `REPLAYED`.

The `## Findings` heading gets an entry for each hiding mask found and for the backup size if it applies, each ending
with what closes it; otherwise it states that this card's replays showed none.

## 9. Verification

- `uv run pytest tests/scenario -k feed -q` and `uv run pytest tests/scenario -k contract -q`: report each command's
  counts (passed, and which tests besides the replays the `-k` matched).
- `uv run pytest tests/scenario -k replay -q`: every replay test, including 03.5.9.1's two scenarios.
- The three gates.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.

## 10. Calls for the maintainer

1. **03.5.9.1's replay files are extended, not frozen.** The map test binds `REPLAYED` to the map's rows, so the card
   cannot be done without growing it; the frozen set is every non-replay file of `tests/scenario/`.
2. **The help texts are pinned verbatim** (`replay_help.py`), not derived from `am`'s: the root help is a different
   program and `run`'s options read the profile. The content parity is the inline checks' fragments. Overrule by
   deriving: a rewrite of `am`'s help (type column, padding) for the ten read and control commands, a pin only for
   `--help` and `run --help`.
3. **The replay masks `unlit-<stamp>.db`**, the `as_unlit` image of the frozen `backup-stamp` mask, in its own file;
   `masking.py` is not touched and no mask is widened.
4. **Typer's type column is a deviation, not a fix**: it is the library's rendering across all of `unlit`'s commands
   (the board's too); the `Value error, ` prefix is fixed, since it is a leak of validation wording into one message.
5. **The hello's version is `unlit`'s installed version**, read with `importlib.metadata`, not a literal.

## 11. Out of scope

- The other 48 scenarios: cards 03.5.9.3 to 03.5.9.7. Their rows stay `left`.
- Changing Typer's type column or the CLI's help layout.
- `CLAUDE.md`'s line that the run commands "do not exist yet" is stale; it is not this card's to edit.
- The map README's milestone 5 section and the phase's done-when list: card 03.5.10.1.
- CI: the `scenario` job already runs `uv run pytest tests/scenario -q`.

## 12. Risks

- Sibling cards extend `REPLAYED`, `EXPECTATIONS` and the deviations file in parallel; one name or expectation per line
  keeps the merges mechanical.
- The 20 replays add roughly 20 to 30 minutes to the `scenario` job when run serially (each under about 100 s).
- A new expectation that matches text in another family's recording changes that family's expected form; the
  look-alike rows of 7.2 and the narrow prefixes of section 5 guard against it.
