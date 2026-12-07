<!-- The spec, prepended verbatim; the plan follows the rule below. -->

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

---

# 03.5.9.2 Replay: the contract and feed families — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay the 8 `feed_*` and 12 `contract_*` scenarios against `unlit`, make each equal its recording's expected
form (or record why it cannot), fix the `unlit` defects the replays show, and turn the 20 rows of the replay map.

**Architecture:** Three `unlit` fixes in `unlit/cli/` (Typer 0.29's validation wording leaking into usage errors, and a
doubled `[[RUN_ID]]` in two usage lines), each failing test first in the rendering tier. Then, in the scenario tier:
`replay_seams.py` (new: `Seam`, `SEAMS`, `READ_RENAMES`, `as_am_read`, `check_form`, the replaced-database method),
`replay_help.py` (new: the pinned help texts), new `Expectation`s in `replay_expected.py`, the renamed backup mask in
`replay_subject.replay`, `REPLAYED` growing by family, and `test_replay_runs.py` applying the seams and the check form.
Docs: new sections in `docs/project/engine-deviations.md`, the 20 rows and the Findings of the replay map, and two
findings' closing lines.

**Tech Stack:** Python 3.13, Typer 0.29.3 (`typer.Option(parser=...)`, `typer.BadParameter`), pytest (`monkeypatch`,
`tmp_path`), `uv`, real `git`, the stand-in `claude`, the `unlit` CLI as a process.

**Spec:** `docs/superpowers/specs/03-5-9-2-replay-the-39a191fc.md` (prepended in full above this plan). Read it before
Task 1. The parent specs it cites (M5, P3, R1) are under `docs/superpowers/specs/`.

## Global Constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, `masking.py`, checks, scenario functions and the stand-in are never edited. `git diff main -- tests/scenario` touches only `replay_*.py` and `test_replay_*.py` files.
- The scenario functions and their checks are reused, not copied; a seam replaces one attribute of a frozen module for one replay through `monkeypatch`, never by editing the file.
- A difference is (a) an `unlit` defect: failing test first in the owning module, then the fix; (b) a decided difference: a section of `docs/project/engine-deviations.md` and an `Expectation` naming it; (c) a mask that hid something: a `## Findings` entry, never a widened mask.
- The engine speaks as `unlit`: `am`, `brd` become `unlit`, `AM_` becomes `UNLIT_`; no other word changes. The store is `runs.db`, beside `unlit.db`.
- Frozen: the event line (including the follower hello's keys, `feed_contract.HELLO_KEYS`), the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`, exit codes 0, 1, 3 and Typer's 2 for a usage error. A scenario that can only pass by changing one stops the card.
- Waits on events, files and pids; never a time budget; no test asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`).
- The replays run in CI's `scenario` job (`uv run pytest tests/scenario -q`), never under `uv run pytest -q`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only; no skip, no xfail; no test reaches a private name; never loosen the profile, a guard, a gate or an existing test.
- ruff: line length 140; `pytest.mark.parametrize` names as one comma-separated string, rows as a list of `pytest.param`; every public function annotates its return (`ANN201`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.
- Never edit the pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`) or `tests/scenario/recordings/`.

## Review Focus

1. A new expectation whose text also occurs in another family's recording silently changes that family's expected form (the spec's risk 3; e.g. `board-error-argv` also matches `board_down_comments`, `hello-version` also matches the two `detached_*_pause_resume` recordings, and `store-file` rewrites `unlit.db`, which is also the board's file name). Expected: each new expectation changes exactly the recordings this plan names, across all 68 recordings. Pinned in Task 6 (and grown in Task 8) by `test_each_new_expectation_changes_only_the_recordings_it_names`.
2. An integer option given a non-integer (`--since-seq abc`, `--limit x`, `--max-concurrent two`) must answer exit 2 with `am`'s words, `'abc' is not a valid int.`, not pydantic's `Input should be a valid integer...`, on every engine command, not only on the one a recording exercises. Pinned in Task 2 by one test per command file.
3. A read command run before the first run must not create `runs.db` (`contract_status`'s `store_created` clause), and the readers must answer while another process holds `runs.db`'s write lock. Without a seam the lock child opens `agent-manager/am.db` (a new, unrelated file) and the "under the lock" rows pass without any lock on `unlit`'s store. Pinned in Task 4 by the `store_contention.STORE_NAME` seam and `test_each_seam_names_an_attribute_its_owner_has`, and proved by the `contract_status` replay in Task 9.
4. A help text that changes after the pins were taken (a reworded option, a new option) must fail the replay, and a help command that a replayed recording runs but no pin covers must fail fast, not as a 1,000-line diff. Pinned in Task 9 by `test_every_help_pin_is_a_help_command_of_a_replayed_recording` and `test_every_help_command_of_a_replayed_recording_is_pinned`.
5. A scenario whose form cannot be compared (here `contract_resume`, see "Where this plan departs from the spec") must still run its own checks against `unlit`, so its refusals, its `--isolation` usage errors and its resume rows keep being proved. Pinned in Task 9 by `test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_resume]`.

---

## Where this plan departs from the spec, and why

The planner ran every one of the 20 scenarios against `unlit` before writing this plan (a scratch script outside the
worktree, applying the seams and rewrites below by hand). All 20 pass their own inline and final checks. Each
departure below is what those runs showed.

1. **`store-file` starts from `unlit.db`, not `am.db`.** `as_unlit` renames the word `am` in `am.db` (the `.` is not a
   word character), so the expected form holds `<tmp>/sandbox/data/unlit/unlit.db` (after `run-tree`), not
   `.../unlit/am.db` as spec §5.3 says. The rewrite is `<tmp>/sandbox/data/unlit/unlit.db` →
   `<tmp>/sandbox/data/unlit/runs.db`; Review Focus 1's test proves it touches `contract_backup` only.
2. **Two more seams.** `contract_status` locks `store_contention.store_path(sandbox)`, which reads the module global
   `STORE_NAME = "am.db"`; a seam sets it to `runs.db` (deviation 5.3). `contract_backup` records the name `backups` as
   `sandbox.data_home / DATA_FOLDER / "backups"` with `contract_reads.DATA_FOLDER = "agent-manager"`, while `run-tree`
   rewrites the expected name to `.../data/unlit/backups`; a seam sets `contract_reads.DATA_FOLDER` to `unlit` (the
   run-tree deviation). Both are frozen attributes naming `am`'s files, replaced by `unlit`'s, on spec §4.3's terms.
3. **`READ_RENAMES`' backup pair is `/backups/unlit-` → `/backups/am-`.** With the `DATA_FOLDER` seam, the check
   compares `known["backups"]` (`.../data/unlit/backups`, read as `.../data/am/backups`) with the printed path, so the
   pair must leave the folder alone and rename only the file's prefix. It is the exact inverse of `backup-name`.
4. **Two more `unlit` defects, same kind as §6.1.** (a) Every integer option of the engine commands (`run
   --max-concurrent`, `events --after-seq/--limit/--tail/--before-seq`, `runs --limit`, `logs --attempt/--since-offset`,
   `watch --since/--since-seq`) answers a non-integer with pydantic's `Input should be a valid integer, unable to parse
   string as an integer`; `am` printed `'abc' is not a valid int.` (`contract_watch`, `--since-seq abc`). (b) `status`
   and `watch` print `Usage: unlit status [OPTIONS] [[RUN_ID]]`: their `metavar="[RUN_ID]"` is bracketed again by Typer
   0.29, which brackets an optional argument itself (`am`: `[RUN_ID]`). Both are fixed (Tasks 2, 3); the fix of (b)
   shows the optional argument's row in the Arguments panel as `RUN_ID` (as `am`'s own `events` shows `RUN`), a help
   class recorded in the help deviation. The fix of §6.1 uses `typer.Option(parser=...)`, which keeps the `Literal`
   annotations and the help exactly as they are.
5. **`contract_resume` stays `left`, and its checks still run.** Its run L of s3 reuses K's worktree, finds K's
   validated plan there and skips `spec` to `mark_validated`: the existing deviation "The plan check looks in the
   worktree the plan phase writes to" (whose Milestone 5 line says no recording holds such a case; this one does). The
   events, heads, `as_of_seq` and the done comment (`plan:` the found plan's absolute path, no `spec:` line, which is
   what `am`'s own `comments.py` prints for a plan `plan_check` found) differ from the recording over 1,700 diff lines
   that no narrow rewrite expresses. Spec §8 allows `left` only in two cases; this is a third, flagged for the
   maintainer as a Findings entry. So that the scenario's refusals, its `--isolation` usage errors and its resume rows
   stay proved, `replay_subject.CHECKED_ONLY = ("contract_resume",)` and a test run it and its checks without the form
   comparison. Its `resume --help` is then in no replayed recording, so `HELP_TEXTS` holds 11 pins, not 12.
6. **Expectation order.** `backup-size` (if the size is stable) goes after `hello-version`, before `help-text` and
   `usage-width`; no two of them touch the same text, so only the spec's grouping changes.

The backup's size was `253952` in both of the planner's `contract_backup` runs; Task 8 still runs it three times, as
§5.4 asks.

## Background the engineer needs

- `tests/scenario/replay_subject.py` (card 03.5.9.1): `replay(name, folder)` runs `recorder.SCENARIOS[name]` in a replay
  sandbox and returns the masked body; `as_am(value)` renames `unlit` back to `am`; `REPLAYED`; `CHECK_SEAMS`;
  `RUN_TREE_LINK = "agent-manager"` (the sandbox's `data/agent-manager` is a link to `data/unlit`); `UNLIT` (this
  environment's `unlit` executable).
- `tests/scenario/replay_expected.py`: `Expectation(name, deviation, rewrite)`, `EXPECTATIONS` (four so far),
  `expected_form(name)`, the private walker `_in_strings(change)` (use it inside that module only).
- `tests/scenario/test_replay_runs.py`: the replay test, the map test (`test_the_replay_map_has_one_row_per_scenario`
  asserts the non-`left` rows, in order, equal `REPLAYED`), the anchor test, `_anchors(text)` (a `## ` heading,
  lowercased, every character not in `[\w\- ]` dropped, spaces to `-`).
- Frozen modules read by this card: `contract_setup.py` (`DATA_FOLDER = "agent-manager"`, `USAGE_HEAD = "Usage: am"`),
  `contract_run.py`, `contract_reads.py` (`STORE_ENTRY`, `MACHINE_WIDE`, `stamp_near`, the `*_failures` checks, `CHECKS`),
  `contract_control.py`, `feed_contract.py` (`Feed.replace_database`, `HELLO_KEYS`), `store_contention.py`
  (`STORE_NAME`, `store_path`), `milestone_run.checked(body, check)` (raises `RecordingError` on the first failure),
  `drive.TERMINAL_PINS` (`COLUMNS=100`, `NO_COLOR=1`, `TERM=dumb`, `PYTHONIOENCODING=utf-8`).
- A scenario function looks its check up at call time: `contract_run.contract_run_failures`,
  `contract_reads.CHECKS["contract_logs"]` and so on (spec §4.3 lists them with their lines). `recorder.CHECKS` is a
  separate merged dict holding the original objects, so patching a module attribute never changes what the replay
  test's final `recorder.CHECKS[name](...)` calls.
- `tests/cli/conftest.py`'s `client` fixture builds the whole CLI with mocked controllers: `client(runs=..., runstore=...)`
  returns a `CliRunner.invoke` partial; `result.stdout` is stdout only, `result.output` is both streams.
- A replay takes about 100 s. Run one with
  `timeout 900 uv run pytest "tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]" -q`.

## File Structure

| File | Responsibility |
|---|---|
| `unlit/cli/terminal.py` (modify) | `one_of(*choices)` and `whole_number(value)`: Typer option parsers whose usage errors read as `am`'s |
| `unlit/cli/commands/run.py`, `resume.py`, `events.py`, `runs.py`, `logs.py`, `watch.py`, `status.py` (modify) | use the parsers; `RUN_ID` metavar |
| `tests/cli/test_terminal.py`, `tests/cli/commands/test_{run,resume,events,runs,logs,watch,status}.py` (modify) | the failing tests first |
| `tests/scenario/replay_seams.py` (new) | `Seam`, `SEAMS`, `READ_RENAMES`, `as_am_read`, `check_form`, `reads_as_am`, `stamp_read_as_am`, `replace_unlit_database` |
| `tests/scenario/replay_subject.py` (modify) | `REPLAYED` grows; `CHECKED_ONLY`; `UNLIT_BACKUP_STAMP`, `mask_unlit_backups`; `replay` applies it |
| `tests/scenario/replay_expected.py` (modify) | the new expectations |
| `tests/scenario/replay_help.py` (new) | `HELP_TEXTS` |
| `tests/scenario/test_replay_runs.py` (modify) | the replay test applies `SEAMS` and `check_form`; the checked-only test |
| `tests/scenario/test_replay_contract_feed.py` (new) | the fast tests of spec §7.2 and Review Focus 1 and 4 |
| `docs/project/engine-deviations.md` (modify) | new sections; the plan-check section's Milestone 5 line |
| `docs/project/engine-test-map/replay.md` (modify) | the 20 rows; Findings |
| `docs/project/engine-test-map/test_cli.md`, `README.md` (modify) | Finding 26's and finding 142's closing lines |

---

### Task 1: `--isolation`'s usage error without `Value error, `

**Files:**
- Modify: `unlit/cli/terminal.py` (imports at lines 1-8; add `one_of` after `stream_fail`)
- Modify: `unlit/cli/commands/run.py:1-7,153-161,188`
- Modify: `unlit/cli/commands/resume.py:34-41`
- Test: `tests/cli/test_terminal.py`, `tests/cli/commands/test_run.py`, `tests/cli/commands/test_resume.py`

**Interfaces:**
- Produces: `unlit.cli.terminal.one_of(*choices: str) -> Callable[[str], str]`: a Typer `parser=` that returns its
  value when it is one of `choices` and otherwise raises `typer.BadParameter("'<value>' is not one of '<a>', '<b>'.")`.

- [ ] **Step 1: Capture the help before the change**

Run:
```bash
mkdir -p /tmp/unlit-isolation-help && for c in run resume; do COLUMNS=100 NO_COLOR=1 TERM=dumb uv run unlit $c --help > /tmp/unlit-isolation-help/$c.before; done
```

- [ ] **Step 2: Write the failing tests**

Append to `tests/cli/test_terminal.py` (add `one_of` to the `from unlit.cli.terminal import (...)` list, alphabetical):

```python
@pytest.mark.parametrize("value", ["auto", "none"])
def test_one_of_hands_back_a_choice_unchanged(value):
    assert one_of("auto", "bwrap", "unshare", "none")(value) == value


@pytest.mark.parametrize("value, message", [
    pytest.param("bogus", "'bogus' is not one of 'auto', 'bwrap', 'unshare', 'none'.", id="unknown"),
    pytest.param("AUTO", "'AUTO' is not one of 'auto', 'bwrap', 'unshare', 'none'.", id="case-matters"),
    pytest.param("", "'' is not one of 'auto', 'bwrap', 'unshare', 'none'.", id="empty"),
])
def test_one_of_refuses_another_value_naming_the_choices_in_order(value, message):
    with pytest.raises(typer.BadParameter) as caught:
        one_of("auto", "bwrap", "unshare", "none")(value)

    assert str(caught.value) == message
```

Append to `tests/cli/commands/test_run.py`:

```python
@pytest.mark.parametrize("value", ["bogus", "AUTO", ""])
def test_an_unknown_isolation_is_a_usage_error_in_ams_words(client, value):
    runs = Mock()

    result = client(runs=runs)([*MILESTONE_ARGS, "--isolation", value])

    assert (
        result.exit_code, result.stdout, runs.settle.called, "Value error" in result.output,
        f"Invalid value for '--isolation': {value!r} is not one of 'auto', 'bwrap', 'unshare', 'none'." in _plain(result.output),
    ) == (2, "", False, False, True)


@pytest.mark.parametrize("value", ["auto", "bwrap", "unshare", "none"])
def test_each_isolation_choice_reaches_settle_as_typed(client, value):
    runs = a_controller()

    client(runs=runs)([*MILESTONE_ARGS, "--isolation", value])

    assert runs.settle.call_args.args[0].isolation == value


def test_the_isolation_option_shows_its_choices_in_the_help(client):
    assert "--isolation <auto|bwrap|unshare|none> Run every agent" in _plain(client()(["run", "--help"]).output)
```

Append to `tests/cli/commands/test_resume.py`:

```python
@pytest.mark.parametrize("value", ["bwrap", "unshare", "auto", "bogus"])
def test_an_isolation_other_than_none_is_a_usage_error_in_ams_words(client, value):
    runs = Mock()

    result = client(runs=runs)(["resume", "r1", "--isolation", value])

    assert (
        result.exit_code, runs.resume.called, "Value error" in result.output,
        f"Invalid value for '--isolation': {value!r} is not one of 'none'." in _plain(result.output),
    ) == (2, False, False, True)


def test_the_resume_isolation_option_shows_none_in_the_help(client):
    assert "--isolation <none> Omitted, the run's recorded launcher" in _plain(client()(["resume", "--help"]).output)
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/cli/test_terminal.py -q`
Expected: collection error, `ImportError: cannot import name 'one_of' from 'unlit.cli.terminal'`.

Run: `uv run pytest tests/cli/commands/test_run.py tests/cli/commands/test_resume.py -q -k "usage_error_in_ams_words"`
Expected: every row fails with `(2, '', False, True, False) == (2, '', False, False, True)` for `run` (and the
matching tuple for `resume`): Typer prints `Value error, ` and the message differs. The help and the
reaches-settle tests already pass; they guard the help and the accepted values across the change.

- [ ] **Step 4: Implement `one_of` and use it**

In `unlit/cli/terminal.py`, change `from collections.abc import Mapping, Sequence` to
`from collections.abc import Callable, Mapping, Sequence`, and append:

```python
def one_of(*choices: str) -> Callable[[str], str]:
    """A Typer option parser: the value when it is one of `choices`; any other value is a usage error whose message is
    `'<value>' is not one of '<a>', '<b>'.`, every choice quoted, in the order given. The match is exact."""

    def parse(value: str) -> str:
        if value in choices:
            return value
        raise typer.BadParameter(f"{value!r} is not one of {', '.join(repr(choice) for choice in choices)}.")

    return parse
```

In `unlit/cli/commands/run.py`: add `from typing import get_args` after `from pathlib import Path`; change
`from unlit.cli.terminal import EXIT_ESCALATED, engine_fail, engine_show, with_warnings` to
`from unlit.cli.terminal import EXIT_ESCALATED, engine_fail, engine_show, one_of, with_warnings`; and give the
`isolation` option a parser and the metavar Typer showed for the `Literal`:

```python
    isolation: IsolationRequest | None = typer.Option(
        None,
        "--isolation",
        metavar="<auto|bwrap|unshare|none>",
        parser=one_of(*get_args(IsolationRequest)),
        help=(
            "Run every agent in a PID namespace of its own, so it cannot signal the engine: `bwrap`, `unshare`, `auto`"
            " (bwrap, then unshare, else none with a warning) or `none`. Omitted: the profile's run.isolation, else"
            " auto. A named mode this host cannot start is refused before anything is written. Ignored with --dry-run."
        ),
    ),
```

In `unlit/cli/commands/resume.py`: change `from unlit.cli.terminal import engine_fail, engine_report, with_warnings` to
`from unlit.cli.terminal import engine_fail, engine_report, one_of, with_warnings`, and:

```python
    isolation: Literal["none"] | None = typer.Option(
        None,
        "--isolation",
        metavar="<none>",
        parser=one_of("none"),
        help=(
            "Omitted, the run's recorded launcher is restored and re-probed, and a run recorded isolated is refused if"
            " this host can no longer start it. `none` runs the rest of it without isolation, on purpose, and records"
            " that."
        ),
    ),
```

- [ ] **Step 5: Run the tests to see them pass, and check the help did not move**

Run: `uv run pytest tests/cli/test_terminal.py tests/cli/commands/test_run.py tests/cli/commands/test_resume.py -q`
Expected: all pass.

Run: `COLUMNS=100 NO_COLOR=1 TERM=dumb uv run unlit run --milestone M --branch-prefix p --isolation bogus; echo "exit $?"`
Expected: exit 2, one box line `│ Invalid value for '--isolation': 'bogus' is not one of 'auto', 'bwrap', 'unshare', 'none'.       │`.

Run:
```bash
for c in run resume; do COLUMNS=100 NO_COLOR=1 TERM=dumb uv run unlit $c --help > /tmp/unlit-isolation-help/$c.after; diff /tmp/unlit-isolation-help/$c.before /tmp/unlit-isolation-help/$c.after && echo "$c same"; done
```
Expected: `run same` and `resume same`. A difference means the metavar does not match what Typer showed for the
`Literal`; make it match.

- [ ] **Step 6: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add unlit/cli/terminal.py unlit/cli/commands/run.py unlit/cli/commands/resume.py tests/cli/test_terminal.py tests/cli/commands/test_run.py tests/cli/commands/test_resume.py
git commit -m "fix(cli): --isolation's usage error names the choices as am did, without Typer's Value error prefix

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: An integer option's usage error in `am`'s words

**Files:**
- Modify: `unlit/cli/terminal.py` (add `whole_number` after `one_of`)
- Modify: `unlit/cli/commands/run.py:114-122` (`--max-concurrent`), `unlit/cli/commands/events.py:25-45`
  (`--after-seq`, `--limit`, `--tail`, `--before-seq`), `unlit/cli/commands/runs.py:14` (`--limit`),
  `unlit/cli/commands/logs.py:16,26-31` (`--attempt`, `--since-offset`), `unlit/cli/commands/watch.py:32-50`
  (`--since`, `--since-seq`)
- Test: `tests/cli/test_terminal.py`, `tests/cli/commands/test_run.py`, `test_events.py`, `test_runs.py`, `test_logs.py`,
  `test_watch.py`

**Interfaces:**
- Consumes: `one_of` (Task 1) sits beside it; nothing else.
- Produces: `unlit.cli.terminal.whole_number(value: str) -> int`: a Typer `parser=` that returns `int(value)` and turns a
  `ValueError` into `typer.BadParameter("'<value>' is not a valid int.")`.

- [ ] **Step 1: Capture the help before the change**

Run:
```bash
mkdir -p /tmp/unlit-int-help && for c in run events runs logs watch; do COLUMNS=100 NO_COLOR=1 TERM=dumb uv run unlit $c --help > /tmp/unlit-int-help/$c.before; done
```

- [ ] **Step 2: Write the failing tests**

Append to `tests/cli/test_terminal.py` (add `whole_number` to the import list):

```python
@pytest.mark.parametrize("value, number", [
    pytest.param("12", 12, id="positive"),
    pytest.param("0", 0, id="zero"),
    pytest.param("-1", -1, id="negative"),
])
def test_whole_number_reads_an_integer(value, number):
    assert whole_number(value) == number


@pytest.mark.parametrize("value", ["abc", "1.5", "", "two"])
def test_whole_number_refuses_anything_else_in_ams_words(value):
    with pytest.raises(typer.BadParameter) as caught:
        whole_number(value)

    assert str(caught.value) == f"{value!r} is not a valid int."
```

Each command test file gets one test. They share this shape; each file has no `_plain` of its own except
`test_run.py`, so the flattening is written inline.

`tests/cli/commands/test_watch.py`:

```python
@pytest.mark.parametrize("option", ["--since", "--since-seq"])
def test_a_non_integer_is_a_usage_error_in_ams_words(client, option):
    runstore = Mock()

    result = client(runstore=runstore)(["watch", "--all", option, "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.watch.called, "Input should be" in shown,
        f"Invalid value for '{option}': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
```

`tests/cli/commands/test_events.py`:

```python
@pytest.mark.parametrize("option", ["--after-seq", "--limit", "--tail", "--before-seq"])
def test_a_non_integer_is_a_usage_error_in_ams_words(client, option):
    runstore = Mock()

    result = client(runstore=runstore)(["events", "r1", option, "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.events.called, "Input should be" in shown,
        f"Invalid value for '{option}': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
```

`tests/cli/commands/test_runs.py`:

```python
def test_a_non_integer_limit_is_a_usage_error_in_ams_words(client):
    runstore = Mock()

    result = client(runstore=runstore)(["runs", "--limit", "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.runs.called, "Input should be" in shown,
        "Invalid value for '--limit': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
```

`tests/cli/commands/test_logs.py`:

```python
@pytest.mark.parametrize("option", ["--attempt", "--since-offset"])
def test_a_non_integer_is_a_usage_error_in_ams_words(client, option):
    runstore = Mock()

    result = client(runstore=runstore)(["logs", "r1", "c1", option, "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.logs.called, "Input should be" in shown,
        f"Invalid value for '{option}': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
```

`tests/cli/commands/test_run.py`:

```python
def test_a_non_integer_max_concurrent_is_a_usage_error_in_ams_words(client):
    runs = Mock()

    result = client(runs=runs)([*MILESTONE_ARGS, "--max-concurrent", "two"])

    assert (
        result.exit_code, runs.settle.called, "Input should be" in _plain(result.output),
        "Invalid value for '--max-concurrent': 'two' is not a valid int." in _plain(result.output),
    ) == (2, False, False, True)
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/cli/commands -q -k "non_integer"`
Expected: every new command test fails with `(2, False, True, False) == (2, False, False, True)`: Typer prints
`Input should be a valid integer, unable to parse string as an integer`. The terminal tests fail with
`ImportError: cannot import name 'whole_number'`.

- [ ] **Step 4: Implement `whole_number` and use it on every integer option**

Append to `unlit/cli/terminal.py`:

```python
def whole_number(value: str) -> int:
    """A Typer option parser: the integer `value` spells; anything else is a usage error whose message is
    `'<value>' is not a valid int.`"""
    try:
        return int(value)
    except ValueError:
        raise typer.BadParameter(f"{value!r} is not a valid int.") from None
```

In each command file, import it (`from unlit.cli.terminal import ..., whole_number` in the existing import line, names
kept alphabetical) and add `parser=whole_number` to each integer option. Where the option has no `metavar`, also add
`metavar="<int>"`, which is what Typer shows for an `int` today, so the help does not change. The options:

- `run.py` `max_concurrent`: add `metavar="<int>", parser=whole_number,` after `"--max-concurrent",`.
- `events.py` `after_seq`, `tail`, `before_seq`: add `metavar="<int>", parser=whole_number,` after the option's name;
  `limit` (one line) becomes
  `limit: int | None = typer.Option(None, "--limit", metavar="<int>", parser=whole_number, help="List at most this many events (at least 1)."),`
  (if that passes 140 characters, split it over lines as `after_seq` is).
- `runs.py` `limit`: the same, with its own help text.
- `logs.py` `attempt`: `metavar="<int>", parser=whole_number`; `since_offset` (has `metavar="BYTES"`): add
  `parser=whole_number,` only.
- `watch.py` `since` (`metavar="SEQ"`) and `since_seq` (`metavar="GSEQ"`): add `parser=whole_number,` only.

- [ ] **Step 5: Run the tests and compare the help**

Run: `uv run pytest tests/cli -q`
Expected: all pass.

Run:
```bash
for c in run events runs logs watch; do COLUMNS=100 NO_COLOR=1 TERM=dumb uv run unlit $c --help > /tmp/unlit-int-help/$c.after; diff /tmp/unlit-int-help/$c.before /tmp/unlit-int-help/$c.after && echo "$c same"; done
```
Expected: `run same`, `events same`, `runs same`, `logs same`, `watch same`. A difference means a metavar does not
match what Typer showed; make it match.

- [ ] **Step 6: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add unlit/cli/terminal.py unlit/cli/commands/run.py unlit/cli/commands/events.py unlit/cli/commands/runs.py unlit/cli/commands/logs.py unlit/cli/commands/watch.py tests/cli/test_terminal.py tests/cli/commands/test_run.py tests/cli/commands/test_events.py tests/cli/commands/test_runs.py tests/cli/commands/test_logs.py tests/cli/commands/test_watch.py
git commit -m "fix(cli): a non-integer option value is refused as 'x' is not a valid int., not with pydantic's wording

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: `status` and `watch` bracket their optional `RUN_ID` once

**Files:**
- Modify: `unlit/cli/commands/status.py:12`, `unlit/cli/commands/watch.py:15`
- Test: `tests/cli/commands/test_status.py`, `tests/cli/commands/test_watch.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/cli/commands/test_status.py`:

```python
def test_the_optional_run_id_is_bracketed_once_in_the_usage(client):
    shown = " ".join(client()(["status", "--help"]).stdout.split())

    assert ("status [OPTIONS] [RUN_ID]" in shown, "[[RUN_ID]]" in shown) == (True, False)
```

Append to `tests/cli/commands/test_watch.py`:

```python
def test_the_optional_run_id_is_bracketed_once_in_the_usage(client):
    shown = " ".join(client()(["watch", "--help"]).stdout.split())

    assert ("watch [OPTIONS] [RUN_ID]" in shown, "[[RUN_ID]]" in shown) == (True, False)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/cli/commands/test_status.py tests/cli/commands/test_watch.py -q -k bracketed_once`
Expected: both fail with `(False, True) == (True, False)`.

- [ ] **Step 3: Fix the metavars**

`unlit/cli/commands/status.py:12`: `metavar="[RUN_ID]"` becomes `metavar="RUN_ID"`.
`unlit/cli/commands/watch.py:15`: `metavar="[RUN_ID]",` becomes `metavar="RUN_ID",`.

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/cli tests/acceptance/test_status.py tests/acceptance/test_watch.py -q`
Expected: all pass (the acceptance tests' `"[RUN_ID]"` phrase is now the usage line's).

Run: `COLUMNS=100 NO_COLOR=1 TERM=dumb uv run unlit status --help | sed -n 2p`
Expected: ` Usage: unlit status [OPTIONS] [RUN_ID]` followed by padding.

- [ ] **Step 5: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add unlit/cli/commands/status.py unlit/cli/commands/watch.py tests/cli/commands/test_status.py tests/cli/commands/test_watch.py
git commit -m "fix(cli): status and watch show their optional RUN_ID as [RUN_ID], not [[RUN_ID]]

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The seams and the form a check reads

**Files:**
- Create: `tests/scenario/replay_seams.py`
- Create: `tests/scenario/test_replay_contract_feed.py`
- Modify: `tests/scenario/test_replay_runs.py:17-29` (imports), `:83-92` (the replay test)

**Interfaces:**
- Consumes: `replay_subject.as_am`, `replay_subject.RUN_TREE_LINK`.
- Produces (used by Tasks 7 and 9):
  - `Seam(owner: object, name: str, wrap: Callable[[object], object])`, frozen dataclass.
  - `SEAMS: dict[str, tuple[Seam, ...]]`.
  - `READ_RENAMES: tuple[tuple[re.Pattern[str], str], ...]`.
  - `as_am_read(value: object) -> object`; `check_form(name: str) -> Callable[[object], object]`.
  - `reads_as_am(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]`.
  - `stamp_read_as_am(stamp_near: Callable[[object, datetime, datetime], bool]) -> Callable[[object, datetime, datetime], bool]`.
  - `replace_unlit_database(feed: Feed) -> None`.
  - `CONTRACT_NAMES: frozenset[str]` (the 12 `contract_*` names).

- [ ] **Step 1: Write the failing tests**

Create `tests/scenario/test_replay_contract_feed.py`:

```python
"""The replay's support for the contract and feed families (the seams, the form a check reads, the new expectations, the
help pins and the renamed backup mask) does what it says, without running `unlit`."""

import copy
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from tests.scenario import contract_reads, feed_contract
from tests.scenario.replay_seams import (
    CONTRACT_NAMES,
    SEAMS,
    as_am_read,
    check_form,
    reads_as_am,
    replace_unlit_database,
    stamp_read_as_am,
)
from tests.scenario.replay_subject import as_am


@pytest.mark.parametrize("text, expected", [
    pytest.param("run 'x' is not in the projection (`unlit runs --all-projects` lists the ones that are)",
                 "run 'x' is not in the projection (`agent-manager runs --all-projects` lists the ones that are)",
                 id="the-runs-refusal"),
    pytest.param("no card 'c' in run 'r1' (`unlit status r1` lists the cards that are)",
                 "no card 'c' in run 'r1' (`agent-manager status r1` lists the cards that are)", id="the-bracketed-status"),
    pytest.param("nothing to pick up (found: s1=done); `unlit status r1` shows the run as it stands",
                 "nothing to pick up (found: s1=done); `agent-manager status r1` shows the run as it stands",
                 id="the-resume-refusal"),
    pytest.param("/tmp/x/sandbox/data/unlit/backups/unlit-20261204T184137Z.db",
                 "/tmp/x/sandbox/data/am/backups/am-20261204T184137Z.db", id="the-default-backup"),
    pytest.param("r1 is running; `unlit status r1` shows it", "r1 is running; `am status r1` shows it",
                 id="a-plain-status-is-as-am"),
    pytest.param("data/unlit/runs/r1", "data/am/runs/r1", id="any-other-text-is-as-am"),
])
def test_as_am_read_renames_each_form_back(text, expected):
    assert as_am_read(text) == expected


def test_as_am_read_rebuilds_lists_and_dicts_and_leaves_its_input():
    value = {"(`unlit runs": ["(`unlit runs", 3, None, {"unlit": True}]}
    kept = copy.deepcopy(value)

    renamed = as_am_read(value)

    assert (renamed, value) == ({"(`agent-manager runs": ["(`agent-manager runs", 3, None, {"am": True}]}, kept)


@pytest.mark.parametrize("name, form", [
    pytest.param("contract_status", as_am_read, id="a-contract-scenario"),
    pytest.param("contract_am", as_am_read, id="the-first-contract-scenario"),
    pytest.param("feed_refusals", as_am, id="a-feed-scenario"),
    pytest.param("one_card_run", as_am, id="a-replayed-scenario-of-card-03-5-9-1"),
])
def test_check_form_reads_the_contract_scenarios_with_the_read_renames(name, form):
    assert check_form(name) is form


def test_the_contract_names_are_the_twelve_contract_scenarios():
    assert sorted(CONTRACT_NAMES) == sorted(
        f"contract_{part}"
        for part in ("am", "run", "status", "runs", "events", "logs", "watch", "backup", "resume", "pause", "cancel", "reset")
    )


@pytest.mark.parametrize("seam", [
    pytest.param(seam, id=f"{name}-{seam.name}") for name, seams in SEAMS.items() for seam in seams
])
def test_each_seam_names_an_attribute_its_owner_has(seam):
    assert (seam.name in seam.owner) if isinstance(seam.owner, dict) else hasattr(seam.owner, seam.name)


def test_every_contract_scenario_has_its_inline_check_read_as_am():
    reading = {name for name, seams in SEAMS.items() for seam in seams if seam.wrap is reads_as_am}

    assert reading == CONTRACT_NAMES


def test_a_check_read_as_am_is_given_the_body_in_ams_form():
    seen: list[object] = []

    reads_as_am(lambda body: seen.append(body) or [])({"message": "(`unlit runs` lists the ones that are)"})

    assert seen == [{"message": "(`agent-manager runs` lists the ones that are)"}]


def test_the_stamp_seam_reads_unlits_default_backup_as_ams():
    near = stamp_read_as_am(contract_reads.stamp_near)
    at = datetime(2026, 12, 4, 18, 41, 37, tzinfo=UTC)

    assert (
        near("/d/backups/unlit-20261204T184137Z.db", at, at),
        near("/d/backups/other-20261204T184137Z.db", at, at),
        near(None, at, at),
    ) == (True, False, False)


def test_the_replaced_database_seam_removes_runs_db_and_its_siblings_only(tmp_path):
    folder = tmp_path / "agent-manager"
    folder.mkdir()
    for name in ("runs.db", "runs.db-wal", "runs.db-shm", "unlit.db"):
        (folder / name).write_text("", encoding="utf-8")
    feed = SimpleNamespace(sandbox=SimpleNamespace(data_home=tmp_path))

    replace_unlit_database(feed)
    replace_unlit_database(feed)

    assert sorted(path.name for path in folder.iterdir()) == ["unlit.db"]


@pytest.mark.parametrize("name", ["feed_replaced_larger", "feed_replaced_smaller"])
def test_the_replaced_feeds_remove_unlits_store(name):
    assert [seam.wrap(feed_contract.Feed.replace_database) for seam in SEAMS[name]] == [replace_unlit_database]
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q`
Expected: collection error `ModuleNotFoundError: No module named 'tests.scenario.replay_seams'`.

- [ ] **Step 3: Write `replay_seams.py`**

Create `tests/scenario/replay_seams.py`:

```python
"""What the replay changes in the frozen scenario modules while one scenario runs, and the form a check written for `am`
reads.

A `Seam` names one attribute of a frozen module, class or dict and how to wrap its current value; the replay test sets
it for one replay and the test framework restores it. `as_am_read` renames a value back to `am`'s texts for a check;
`check_form` says which renaming a scenario's check is given.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from tests.scenario import contract_control, contract_reads, contract_run, store_contention
from tests.scenario.contract_setup import DATA_FOLDER
from tests.scenario.feed_contract import Feed
from tests.scenario.replay_subject import RUN_TREE_LINK, UNLIT_DATA, as_am


@dataclass(frozen=True)
class Seam:
    """One attribute `name` of `owner` (a module, a class, or a dict and its key), replaced while a replay runs by `wrap`
    of its current value."""

    owner: object
    name: str
    wrap: Callable[[object], object]


READ_RENAMES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\(`unlit runs"), "(`agent-manager runs"),
    (re.compile(r"\(`unlit status "), "(`agent-manager status "),
    (re.compile(r"`unlit status ([^`]*)` shows the run as it stands"), r"`agent-manager status \1` shows the run as it stands"),
    (re.compile(r"/backups/unlit-"), "/backups/am-"),
)
"""Each `(unlit text, am text)` a check written for `am` reads in `am`'s form, applied in order before `as_am`: each is
the inverse of one decided difference (`refusals-name-unlit`, `backup-name`) and nothing else."""

CONTRACT_NAMES = frozenset({
    "contract_am", "contract_run", "contract_status", "contract_runs", "contract_events", "contract_logs",
    "contract_watch", "contract_backup", "contract_resume", "contract_pause", "contract_cancel", "contract_reset",
})
"""The scenarios whose checks hold `am`'s literal texts and so read `as_am_read`."""

UNLIT_STORE = "runs.db"
"""`unlit`'s run store, in its data folder."""

UNLIT_STORE_FILES = (UNLIT_STORE, f"{UNLIT_STORE}-wal", f"{UNLIT_STORE}-shm")
"""The store and the two files SQLite keeps beside it."""

UNLIT_BACKUP_PREFIX = "/backups/unlit-"
"""How `unlit`'s default backup's path starts its file name."""

AM_BACKUP_PREFIX = "/backups/am-"
"""How `am`'s default backup's path starts its file name."""


def _read_text(text: str) -> str:
    for pattern, am_text in READ_RENAMES:
        text = pattern.sub(am_text, text)
    return text


def _renamed(value: object) -> object:
    if isinstance(value, str):
        return _read_text(value)
    if isinstance(value, list):
        return [_renamed(item) for item in value]
    if isinstance(value, dict):
        return {_read_text(key): _renamed(item) for key, item in value.items()}
    return value


def as_am_read(value: object) -> object:
    """`value` with each of `READ_RENAMES` applied to every string and key, then `as_am`: lists and dicts are rebuilt,
    other values returned as they are, `value` unchanged."""
    return as_am(_renamed(value))


def check_form(name: str) -> Callable[[object], object]:
    """The renaming the scenario `name`'s check is given: `as_am_read` for `CONTRACT_NAMES`, `as_am` for any other."""
    return as_am_read if name in CONTRACT_NAMES else as_am


def reads_as_am(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]:
    """`check` run over its body renamed with `as_am_read`."""
    return lambda body: check(as_am_read(body))


def stamp_read_as_am(stamp_near: Callable[[object, datetime, datetime], bool]) -> Callable[[object, datetime, datetime], bool]:
    """`stamp_near` asked about a path whose `/backups/unlit-` is read as `/backups/am-`; a non-string path is passed on
    as it is."""

    def near(path: object, started: datetime, ended: datetime) -> bool:
        read = path.replace(UNLIT_BACKUP_PREFIX, AM_BACKUP_PREFIX) if isinstance(path, str) else path
        return stamp_near(read, started, ended)

    return near


def replace_unlit_database(feed: Feed) -> None:
    """Remove `runs.db` and its `-wal` and `-shm` siblings from the sandbox's run-tree link, so the next write opens a new
    store; a missing file is skipped and every other file is left."""
    folder = feed.sandbox.data_home / RUN_TREE_LINK
    for name in UNLIT_STORE_FILES:
        (folder / name).unlink(missing_ok=True)


REPLACED_DATABASE = Seam(Feed, "replace_database", lambda _: replace_unlit_database)
"""`feed_contract.Feed.replace_database`, which removes `am.db`, made to remove `unlit`'s store."""

SEAMS: dict[str, tuple[Seam, ...]] = {
    "feed_replaced_larger": (REPLACED_DATABASE,),
    "feed_replaced_smaller": (REPLACED_DATABASE,),
    "contract_am": (Seam(contract_run.CHECKS, "contract_am", reads_as_am),),
    "contract_run": (Seam(contract_run, "contract_run_failures", reads_as_am),),
    "contract_status": (
        Seam(contract_reads, "contract_status_failures", reads_as_am),
        Seam(contract_reads, "STORE_ENTRY", lambda _: f"{DATA_FOLDER}/{UNLIT_STORE}"),
        Seam(store_contention, "STORE_NAME", lambda _: UNLIT_STORE),
    ),
    "contract_runs": (Seam(contract_reads, "contract_runs_failures", reads_as_am),),
    "contract_events": (Seam(contract_reads, "contract_events_failures", reads_as_am),),
    "contract_logs": (Seam(contract_reads.CHECKS, "contract_logs", reads_as_am),),
    "contract_watch": (Seam(contract_reads.CHECKS, "contract_watch", reads_as_am),),
    "contract_backup": (
        Seam(contract_reads, "contract_backup_failures", reads_as_am),
        Seam(contract_reads, "stamp_near", stamp_read_as_am),
        Seam(contract_reads, "DATA_FOLDER", lambda _: UNLIT_DATA),
    ),
    "contract_resume": (Seam(contract_control.CHECKS, "contract_resume", reads_as_am),),
    "contract_pause": (Seam(contract_control, "contract_pause_failures", reads_as_am),),
    "contract_cancel": (Seam(contract_control, "contract_cancel_failures", reads_as_am),),
    "contract_reset": (Seam(contract_control, "contract_reset_failures", reads_as_am),),
}
"""Each scenario that needs one, to the seams the replay sets while it runs: every contract scenario's inline check reads
`as_am_read`; `contract_status`'s store entry and locked file are `runs.db` (deviation "The run database is
`runs.db`"); `contract_backup`'s stamp reads `unlit`'s default backup name and its backups folder is `unlit`'s (deviations
"The default backup is named for `unlit`" and "The run tree lies in `unlit`'s data folder"); the two replaced-database
feeds remove `runs.db`."""
```

- [ ] **Step 4: Run the fast tests**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q`
Expected: all pass.

- [ ] **Step 5: The replay test applies the seams and the check form**

In `tests/scenario/test_replay_runs.py`, add to the imports:

```python
from tests.scenario.replay_seams import SEAMS, check_form
```

and replace `test_the_replay_matches_its_recording` (lines 83-92) with:

```python
def _apply_seams(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    for module, attribute in [CHECK_SEAMS[name]] if name in CHECK_SEAMS else []:
        monkeypatch.setattr(module, attribute, in_am_form(getattr(module, attribute)))
    for seam in SEAMS.get(name, ()):
        if isinstance(seam.owner, dict):
            monkeypatch.setitem(seam.owner, seam.name, seam.wrap(seam.owner[seam.name]))
        else:
            monkeypatch.setattr(seam.owner, seam.name, seam.wrap(getattr(seam.owner, seam.name)))


@pytest.mark.parametrize("name", list(REPLAYED))
def test_the_replay_matches_its_recording(name, tmp_path, monkeypatch):
    _apply_seams(name, monkeypatch)

    value = replay(name, tmp_path)

    assert recorder.CHECKS[name](check_form(name)(value)) == []
    expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
    diff = difflib.unified_diff(expected.splitlines(), replayed.splitlines(), "expected", "replay", lineterm="")
    assert replayed == expected, "\n".join(list(diff)[:DIFF_LINES])
```

- [ ] **Step 6: The two replays of card 03.5.9.1 still pass**

Run: `timeout 1800 uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q`
Expected: all pass (the two replays take about 100 s each).

- [ ] **Step 7: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add tests/scenario/replay_seams.py tests/scenario/test_replay_contract_feed.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): the replay's seams and the form a contract check reads

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The renamed backup mask

**Files:**
- Modify: `tests/scenario/replay_subject.py` (constants after `UNLIT_VERIFY_VARIABLE`; the function before `replay`;
  `replay`'s body)
- Test: `tests/scenario/test_replay_contract_feed.py`

**Interfaces:**
- Produces: `replay_subject.UNLIT_BACKUP_STAMP: re.Pattern[str]`, `UNLIT_BACKUP_PLACEHOLDER = "unlit-<stamp>.db"`,
  `mask_unlit_backups(value: object) -> object`.

- [ ] **Step 1: Write the failing test**

Append to `tests/scenario/test_replay_contract_feed.py` (add `mask_unlit_backups` to a new import line
`from tests.scenario.replay_subject import as_am, mask_unlit_backups`, replacing the existing one):

```python
@pytest.mark.parametrize("value, expected", [
    pytest.param("<tmp>/sandbox/data/unlit/backups/unlit-20261204T184137Z.db",
                 "<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db", id="the-default-backup"),
    pytest.param({"unlit-20261204T184137Z.db": ["unlit-20261204T184137Z.db", 7]}, {"unlit-<stamp>.db": ["unlit-<stamp>.db", 7]},
                 id="in-keys-and-lists"),
    pytest.param("unlit-2026.db", "unlit-2026.db", id="not-a-stamp"),
    pytest.param("xunlit-20261204T184137Z.db", "xunlit-20261204T184137Z.db", id="not-after-a-letter"),
    pytest.param("unlit-20261204T184137Z.dbx", "unlit-20261204T184137Z.dbx", id="not-before-a-letter"),
    pytest.param("am-20261204T184137Z.db", "am-20261204T184137Z.db", id="not-ams-name"),
])
def test_the_renamed_backup_mask(value, expected):
    kept = copy.deepcopy(value)

    assert (mask_unlit_backups(value), value) == (expected, kept)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q -k renamed_backup_mask`
Expected: `ImportError: cannot import name 'mask_unlit_backups'`.

- [ ] **Step 3: Implement the mask and apply it in `replay`**

In `tests/scenario/replay_subject.py`, after `UNLIT_VERIFY_VARIABLE`'s docstring, add:

```python
UNLIT_BACKUP_STAMP = re.compile(r"(?<![A-Za-z0-9])(?:unlit-\d{8}T\d{6}Z\.db)(?![A-Za-z0-9])")
"""`unlit backup`'s default file name, `unlit-` and a UTC stamp, with the boundaries of `masking.BACKUP_STAMP`."""

UNLIT_BACKUP_PLACEHOLDER = "unlit-<stamp>.db"
"""What `UNLIT_BACKUP_STAMP` is replaced by."""
```

before `def replay`, add:

```python
def _masked_backup_text(text: str) -> str:
    return UNLIT_BACKUP_STAMP.sub(UNLIT_BACKUP_PLACEHOLDER, text)


def mask_unlit_backups(value: object) -> object:
    """`value` with every `UNLIT_BACKUP_STAMP` in its strings and keys replaced by `UNLIT_BACKUP_PLACEHOLDER`: lists and
    dicts are rebuilt, other values returned as they are, `value` unchanged."""
    if isinstance(value, str):
        return _masked_backup_text(value)
    if isinstance(value, list):
        return [mask_unlit_backups(item) for item in value]
    if isinstance(value, dict):
        return {_masked_backup_text(key): mask_unlit_backups(item) for key, item in value.items()}
    return value
```

and in `replay`, replace `masked = masking.mask(body, folder)` with:

```python
    masked = mask_unlit_backups(masking.mask(body, folder))
```

Update `replay`'s docstring's first sentence to: "Run the scenario `name` in a replay sandbox under `folder` and return
its body masked as a recording is, and with `unlit`'s default backup name masked by `mask_unlit_backups`, stamped with
`format` and `scenario`, without `am`." (the rest unchanged). `mask_unlit_backups` returns a `dict` for a dict, so
`format_of(masked)` still receives one.

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q`
Expected: all pass.

- [ ] **Step 5: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add tests/scenario/replay_subject.py tests/scenario/test_replay_contract_feed.py
git commit -m "test(scenario): the replay masks unlit's default backup stamp, the as_unlit image of backup-stamp

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: The decided differences of the refusals, the board, the store, the backup and the hello

**Files:**
- Modify: `tests/scenario/replay_expected.py` (imports; constants; rewrites; `EXPECTATIONS`)
- Modify: `docs/project/engine-deviations.md` (append five sections; amend none yet)
- Modify: `docs/project/engine-test-map/test_cli.md:72-74` (Finding 26), `docs/project/engine-test-map/README.md:679-680`
  (finding 142)
- Test: `tests/scenario/test_replay_contract_feed.py`

**Interfaces:**
- Produces: expectations named `refusals-name-unlit`, `board-error-argv`, `board-init-names-unlit`, `store-file`,
  `backup-name`, `hello-version`, appended to `EXPECTATIONS` in that order; `replay_expected.UNLIT_VERSION: str`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/scenario/test_replay_contract_feed.py` (new imports: `import importlib.metadata`,
`from tests.scenario import recording`, `from tests.scenario.masking import as_unlit`,
`from tests.scenario.replay_expected import EXPECTATIONS`; keep the import block sorted, ruff `I` will say if not):

```python
INSTALLED = importlib.metadata.version("unlit")
"""The version of the `unlit` this interpreter runs."""

CONTRACT_REFUSALS = frozenset({
    "contract_cancel", "contract_events", "contract_logs", "contract_pause", "contract_reset", "contract_resume",
    "contract_run", "contract_runs", "contract_status", "contract_watch",
})
"""The recordings holding a refusal that names `agent-manager`."""

FOLLOWED = frozenset({
    "feed_snapshot_race", "feed_cursor_above_head", "feed_cursor_at_head", "feed_replaced_larger", "feed_replaced_smaller",
    "feed_from_now", "feed_since_seq_resume", "detached_board_pause_resume", "detached_milestone_pause_resume",
})
"""The recordings holding a follower's hello."""

NEW_SCOPES: dict[str, frozenset[str]] = {
    "refusals-name-unlit": CONTRACT_REFUSALS,
    "board-error-argv": frozenset({"board_down_comments", "contract_run"}),
    "board-init-names-unlit": frozenset({"contract_run"}),
    "store-file": frozenset({"contract_backup"}),
    "backup-name": frozenset({"contract_backup"}),
    "hello-version": FOLLOWED,
}
"""Each expectation of this card, to every recording whose expected form it changes."""


@pytest.mark.parametrize("name, before, after", [
    pytest.param("refusals-name-unlit", "run 'r' is not in the projection (`agent-manager runs` lists the ones that are)",
                 "run 'r' is not in the projection (`unlit runs` lists the ones that are)", id="refusals-rewrites-a-refusal"),
    pytest.param("refusals-name-unlit", "<tmp>/sandbox/data/agent-manager/runs", "<tmp>/sandbox/data/agent-manager/runs",
                 id="refusals-leaves-a-path"),
    pytest.param("board-error-argv", "no card, issue, or document with id nope (argv=['brd', 'show', 'nope'], exit_code=1)",
                 "no card, issue, or document with id nope", id="board-error-argv-drops-the-command-line"),
    pytest.param("board-error-argv", "a message (argv is a word here)", "a message (argv is a word here)",
                 id="board-error-argv-leaves-a-look-alike"),
    pytest.param("board-init-names-unlit", "no registered project at or above <tmp>/x; run `brd init` there",
                 "no registered project at or above <tmp>/x; run `unlit init` there", id="board-init-rewrites-the-refusal"),
    pytest.param("board-init-names-unlit", {"subject": "brd init"}, {"subject": "brd init"},
                 id="board-init-leaves-a-commit-subject"),
    pytest.param("store-file", "refused (no_database): <tmp>/sandbox/data/unlit/unlit.db; nothing has been written",
                 "refused (no_database): <tmp>/sandbox/data/unlit/runs.db; nothing has been written", id="store-file-rewrites-the-store"),
    pytest.param("store-file", "<tmp>/sandbox/project/unlit.db", "<tmp>/sandbox/project/unlit.db",
                 id="store-file-leaves-another-unlit-db"),
    pytest.param("backup-name", {"path": "<tmp>/sandbox/data/unlit/backups/am-<stamp>.db"},
                 {"path": "<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db"}, id="backup-name-rewrites-the-default"),
    pytest.param("backup-name", {"path": "<tmp>/sandbox/b1.db"}, {"path": "<tmp>/sandbox/b1.db"},
                 id="backup-name-leaves-a-given-target"),
    pytest.param("hello-version", [{"event": "watch", "unlit": "0.2.0", "head": 3}], [{"event": "watch", "am": INSTALLED, "head": 3}],
                 id="hello-version-gives-the-key-am-and-the-installed-version"),
    pytest.param("hello-version", [{"event": "lease_acquired", "unlit": "0.2.0"}], [{"event": "lease_acquired", "unlit": "0.2.0"}],
                 id="hello-version-leaves-another-event"),
])
def test_each_new_expectation_rewrites_only_its_form(name, before, after):
    expectation = {each.name: each for each in EXPECTATIONS}[name]
    kept = copy.deepcopy(before)

    rewritten = expectation.rewrite(before)

    assert (rewritten, before) == (after, kept)


def test_each_new_expectation_changes_only_the_recordings_it_names():
    changed: dict[str, set[str]] = {name: set() for name in NEW_SCOPES}
    for path in sorted(recording.RECORDINGS_DIR.glob("*.json")):
        renamed = as_unlit(recording.load(path))
        value: object = {key: item for key, item in renamed.items() if key != "am"}
        for expectation in EXPECTATIONS:
            rewritten = expectation.rewrite(value)
            if expectation.name in changed and rewritten != value:
                changed[expectation.name].add(path.stem)
            value = rewritten

    assert changed == {name: set(scope) for name, scope in NEW_SCOPES.items()}
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q -k "new_expectation"`
Expected: `KeyError: 'refusals-name-unlit'` in the rewrite rows, and the scope test fails with every set empty.

- [ ] **Step 3: Add the rewrites and the expectations**

In `tests/scenario/replay_expected.py`, add `import importlib.metadata` above `import re`, then after
`SCHEMA_DESCRIPTIONS`' docstring add:

```python
AM_REFUSAL_NAME = "`agent-manager "
"""How `am`'s read and control refusals name the program: a backtick, the distribution's name, a space."""

UNLIT_REFUSAL_NAME = "`unlit "
"""How `unlit`'s refusals name it."""

BOARD_ERROR_ARGV = re.compile(r" \(argv=\[[^\]]*\], exit_code=[^)]*\)")
"""The ` (argv=[...], exit_code=N)` that ends `am`'s `BoardError` message."""

AM_BOARD_INIT = "run `brd init` there"
"""The end of `brd`'s refusal outside a registered project."""

UNLIT_BOARD_INIT = "run `unlit init` there"
"""The end of `unlit`'s."""

AM_STORE = "<tmp>/sandbox/data/unlit/unlit.db"
"""`am`'s store as a recording names it after `as_unlit` (which renames `am.db`) and `run-tree`."""

UNLIT_STORE = "<tmp>/sandbox/data/unlit/runs.db"
"""`unlit`'s run store, as the replay masks it."""

AM_DEFAULT_BACKUP = "<tmp>/sandbox/data/unlit/backups/am-<stamp>.db"
"""`am backup`'s default target after `run-tree`."""

UNLIT_DEFAULT_BACKUP = "<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db"
"""`unlit backup`'s default target, as the replay masks it."""

HELLO_EVENT = "watch"
"""The `event` of a follower's hello."""

HELLO_KEY = "am"
"""The hello's version key, part of the frozen stream shape (`feed_contract.HELLO_KEYS`)."""

HELLO_RENAMED_KEY = "unlit"
"""The hello's version key after `as_unlit`, which renames every key."""

UNLIT_VERSION = importlib.metadata.version("unlit")
"""The version of the `unlit` the replay runs: this interpreter's."""
```

After `_result_schemas`, add:

```python
def _refusal_name(text: str) -> str:
    return text.replace(AM_REFUSAL_NAME, UNLIT_REFUSAL_NAME)


def _board_error_argv(text: str) -> str:
    return BOARD_ERROR_ARGV.sub("", text)


def _board_init(text: str) -> str:
    return text.replace(AM_BOARD_INIT, UNLIT_BOARD_INIT)


def _store_file(text: str) -> str:
    return text.replace(AM_STORE, UNLIT_STORE)


def _backup_name(text: str) -> str:
    return text.replace(AM_DEFAULT_BACKUP, UNLIT_DEFAULT_BACKUP)


def _hello_version(value: object) -> object:
    if isinstance(value, list):
        return [_hello_version(item) for item in value]
    if not isinstance(value, dict):
        return value
    if value.get("event") != HELLO_EVENT or HELLO_RENAMED_KEY not in value:
        return {key: _hello_version(item) for key, item in value.items()}
    return {
        (HELLO_KEY if key == HELLO_RENAMED_KEY else key): (UNLIT_VERSION if key == HELLO_RENAMED_KEY else item)
        for key, item in value.items()
    }
```

Append to `EXPECTATIONS`, after `result-schemas`, one per line:

```python
    Expectation("refusals-name-unlit", "every-refusal-names-the-unlit-command", _in_strings(_refusal_name)),
    Expectation("board-error-argv", "boarderror-carries-no-argv-and-no-exit_code", _in_strings(_board_error_argv)),
    Expectation("board-init-names-unlit", "the-boards-no-project-refusal-names-unlit-init", _in_strings(_board_init)),
    Expectation("store-file", "the-run-database-is-runsdb", _in_strings(_store_file)),
    Expectation("backup-name", "the-default-backup-is-named-for-unlit", _in_strings(_backup_name)),
    Expectation("hello-version", "the-followers-hello-carries-unlits-version-under-the-key-am", _hello_version),
```

- [ ] **Step 4: Run the fast tests**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q`
Expected: all pass. If the scope test reports a recording this plan did not name, open that recording's expected form
and look at what the expectation changed: if it is the same decided difference, add the recording to `NEW_SCOPES` and
to the deviation's "Differs from"; if it is not, narrow the rewrite. Never widen a rewrite to make the test pass.

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "anchor or names_a_section"`
Expected: FAIL: `test_each_expectation_names_a_section_of_the_deviations` lists the six new anchors (the sections do
not exist yet).

- [ ] **Step 5: Write the five new deviation sections**

Append to `docs/project/engine-deviations.md`, each preceded by one blank line, in this order:

```markdown
## Every refusal names the `unlit` command

- **`am`.** The read and control commands' refusals name the distribution, where every other refusal names `am`:
  ``(`agent-manager runs` lists the ones that are)``, ``(`agent-manager runs --all-projects` lists the ones that
  are)``, ``(`agent-manager status <run>` lists the cards that are)`` and ``; `agent-manager status <run>` shows the run
  as it stands``.
- **`unlit`.** Each names `` `unlit `` (`` `unlit runs` ``, `` `unlit status <run>` ``): the engine speaks as `unlit`
  (P3 §5), and `as_unlit` renames only the word `am`. This generalises
  [`resume`'s refusals name `unlit status`](#resumes-refusals-name-unlit-status) and
  [The resumed run's unknown-run refusal names `unlit runs`](#the-resumed-runs-unknown-run-refusal-names-unlit-runs).
- **Differs from.** `contract_status.json:283` (11 refusals), `contract_logs.json:228,307`, `contract_watch.json:240`
  (10), `contract_events` (4), `contract_runs` (2), `contract_resume.json:515`, `contract_run.json:1819`,
  `contract_pause`, `contract_cancel` and `contract_reset` (1 each). The `unlit` pin is
  `tests/modules/runs/domain/test_errors.py::test_an_unknown_run_names_the_run_the_repository_and_unlit_runs`.
- **Commit.** `300f085` (milestone 2, the read commands), `adace35` and `ed109fb` (milestone 5, `resume`).
- **Milestone 5.** The replay expects `` `unlit `` where a recording says `` `agent-manager `` (`replay_expected.py`,
  `refusals-name-unlit`); a check written for `am` reads the `unlit` text back through `replay_seams.READ_RENAMES`.

## The board's no-project refusal names `unlit init`

- **`am`.** A board command run outside a registered project fails with `brd`'s text, ``no registered project at or
  above <dir>; run `brd init` there``, carried in a `BoardError`.
- **`unlit`.** The board is `unlit`'s own: the refusal ends ``run `unlit init` there``
  (`unlit/modules/workflow/adapters/board_module_board.py`, as `unlit/cli/commands/board.py` and `projects.py` say it).
- **Differs from.** `contract_run.json:1595` (the `git-only` row). The `unlit` pin is
  `tests/modules/workflow/adapters/test_board_module_board.py::test_a_board_failure_becomes_a_board_error`, row `tree
  outside a project`.
- **Commit.** `480520c`.
- **Milestone 5.** The replay expects ``run `unlit init` there`` where the recording says ``run `brd init` there``
  (`replay_expected.py`, `board-init-names-unlit`); the recordings' commit subjects `brd init` are left.

## The run database is `runs.db`

- **`am`.** Keeps its store at `$XDG_DATA_HOME/agent-manager/am.db`.
- **`unlit`.** Keeps it at `$XDG_DATA_HOME/unlit/runs.db` (`StoreLayout.database_path`,
  `unlit/modules/runstore/domain/store_layout.py`), beside the board's `unlit.db` (P3 §6 l. 144).
- **Differs from.** `contract_backup.json:190` (the `no_database` refusal names the store; after `as_unlit`, which
  renames the word `am` in `am.db`, and `run-tree`, the expected form reads `<tmp>/sandbox/data/unlit/unlit.db`).
- **Commit.** `300f085` (milestone 2, which made `StoreLayout`).
- **Milestone 5.** The replay expects `<tmp>/sandbox/data/unlit/runs.db` (`replay_expected.py`, `store-file`). Three
  frozen attributes name `am.db` and are replaced while a replay runs (`replay_seams.SEAMS`):
  `contract_reads.STORE_ENTRY` and `store_contention.STORE_NAME` for `contract_status` (the store's creation and the
  write lock another process holds), and `feed_contract.Feed.replace_database` for `feed_replaced_larger` and
  `feed_replaced_smaller` (which remove the store and its `-wal` and `-shm` files).

## The default backup is named for `unlit`

- **`am`.** `am backup` with no `--out` writes `$XDG_DATA_HOME/agent-manager/backups/am-<UTC stamp>.db`.
- **`unlit`.** `unlit backup` writes `$XDG_DATA_HOME/unlit/backups/unlit-<UTC stamp>.db` (`StoreLayout.backup_path`).
- **Differs from.** `contract_backup.json:292`.
- **Commit.** `300f085`.
- **Milestone 5.** The replay masks `unlit-<UTC stamp>.db` to `unlit-<stamp>.db` (`replay_subject.mask_unlit_backups`,
  the `as_unlit` image of `masking.BACKUP_STAMP`) and expects `<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db`
  (`replay_expected.py`, `backup-name`). `contract_reads.stamp_near` reads the path with `/backups/unlit-` as
  `/backups/am-`, and `contract_reads.DATA_FOLDER` is `unlit` while `contract_backup` runs, so the recorded backups
  folder is `unlit`'s (`replay_seams.SEAMS`).

## The follower's hello carries `unlit`'s version under the key `am`

- **`am`.** `watch --follow`'s first line is `{"event": "watch", "schema": 2, "am": "<am's version>", ...}`.
- **`unlit`.** The key stays `am`, part of the frozen stream shape (`tests/scenario/feed_contract.py:41`); its value is
  `unlit`'s installed version, which `bootstrap/` hands to `WatchService`.
- **Differs from.** `feed_cursor_above_head.json:3578`, `feed_replaced_larger.json:3230`, `feed_snapshot_race.json:2379`,
  and the hellos of `feed_cursor_at_head`, `feed_from_now`, `feed_replaced_smaller`, `feed_since_seq_resume` (two),
  `detached_board_pause_resume` and `detached_milestone_pause_resume`, which hold `am`'s `0.2.0` unmasked. The `unlit`
  pin is `tests/modules/runstore/application/logic/test_watch.py::test_watch_hello_is_schema_2`.
- **Commit.** `24d38c1` (milestone 2, `watch`).
- **Milestone 5.** `as_unlit` renames every key, so the expected hello holds `unlit`; the replay expects the key `am`
  again with `importlib.metadata.version("unlit")` (`replay_expected.py`, `hello-version`).
```

- [ ] **Step 6: Close Finding 26 and finding 142**

`docs/project/engine-test-map/test_cli.md`, Finding 26 (lines 72-74): replace its last sentence,
"Milestone 5: its replay compares this value with `am`'s `0.2.0`, which the recordings hold unmasked.", with:

```markdown
The replay expects `unlit`'s installed version where the recordings hold `am`'s `0.2.0`. Closed by
[the hello's version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am).
```

`docs/project/engine-test-map/README.md`, finding 142 (lines 679-680) becomes:

```markdown
142. The hello keeps the key `am`, its value `unlit`'s installed version, which the replay expects where the recordings
     hold `0.2.0`. Closed by [the hello's version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am).
     [test_cli.md, Finding 26](test_cli.md#findings)
```

Check the README's link style first: if its other closed findings link `engine-deviations.md` without `../`, copy
theirs (`grep -n "engine-deviations.md#" docs/project/engine-test-map/README.md | head -3`); the map files sit beside
`README.md` in `docs/project/engine-test-map/`, so `../engine-deviations.md` is the right relative path from either.

- [ ] **Step 7: Run the tests and the meta-tests**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py tests/scenario/test_replay_runs.py -q -k "not matches_its_recording"`
Expected: all pass, including `test_each_expectation_names_a_section_of_the_deviations`.

Run: `uv run pytest tests/architecture -q`
Expected: all pass (`test_findings_name_their_closing.py` accepts the two closing lines).

Run: `timeout 1800 uv run pytest tests/scenario/test_replay_runs.py -q -k matches_its_recording`
Expected: `one_card_run` and `wiring_card_run` still pass (the scope test already shows no new expectation changes
them; this proves it end to end).

- [ ] **Step 8: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add tests/scenario/replay_expected.py tests/scenario/test_replay_contract_feed.py docs/project/engine-deviations.md docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/README.md
git commit -m "test(scenario): the expected form of the refusals, the board, the store, the backup and the hello, and their deviations

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: The feed family enters the replay

**Files:**
- Modify: `tests/scenario/replay_subject.py` (`REPLAYED`)
- Modify: `docs/project/engine-test-map/replay.md` (the 8 `feed_*` rows)

**Interfaces:**
- Consumes: `SEAMS` (Task 4), the expectations (Task 6).
- Produces: `REPLAYED` written one name per line.

- [ ] **Step 1: Grow `REPLAYED`**

In `tests/scenario/replay_subject.py`, replace `REPLAYED: tuple[str, ...] = ("one_card_run", "wiring_card_run")` with:

```python
REPLAYED: tuple[str, ...] = (
    "one_card_run",
    "wiring_card_run",
    "feed_snapshot_race",
    "feed_cursor_above_head",
    "feed_cursor_at_head",
    "feed_replaced_larger",
    "feed_replaced_smaller",
    "feed_from_now",
    "feed_refusals",
    "feed_since_seq_resume",
)
```

- [ ] **Step 2: See the map test fail, then write the rows**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "map or undoes"`
Expected: `test_the_replay_map_has_one_row_per_scenario` fails (the 8 rows are still `left`); the 8 new
`test_as_am_undoes_as_unlit[feed_*]` pass.

Write the row generator outside the worktree, `/tmp/replay-rows/rows.py`:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from tests.scenario import recording
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS

LABELS = {
    "run-tree": "run tree", "iso-datetime": "ISO datetimes", "repo-docs-root": "repo docs root",
    "result-schemas": "result schemas", "refusals-name-unlit": "refusals name unlit", "board-error-argv": "board error argv",
    "board-init-names-unlit": "board init", "store-file": "runs.db", "backup-name": "backup name",
    "backup-size": "backup size", "hello-version": "hello version", "help-text": "help text", "usage-width": "usage width",
}
TEST = "tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[{name}]"
anchors = {each.name: each.deviation for each in EXPECTATIONS}
for name in sys.argv[1:]:
    renamed = as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json"))
    value = {key: item for key, item in renamed.items() if key != "am"}
    changed = []
    for each in EXPECTATIONS:
        rewritten = each.rewrite(value)
        if rewritten != value:
            changed.append(each.name)
        value = rewritten
    note = ", ".join(f"[{LABELS[label]}](../engine-deviations.md#{anchors[label]})" for label in changed)
    sys.stdout.write(f"| `{name}` | {'deviation' if changed else 'replayed'} | `{TEST.format(name=name)}` | {note} |\n")
```

Run: `mkdir -p /tmp/replay-rows` (then write the file there) and
`uv run python /tmp/replay-rows/rows.py feed_snapshot_race feed_cursor_above_head feed_cursor_at_head feed_replaced_larger feed_replaced_smaller feed_from_now feed_refusals feed_since_seq_resume`
Expected: eight rows; the seven hello-bearing feeds are `deviation` and link `hello version` (and whichever of R1's
four change them, e.g. `run tree` for the hello's `runs_dir`). For `feed_replaced_larger` and `feed_replaced_smaller`,
append `, [runs.db](../engine-deviations.md#the-run-database-is-runsdb)` to the note by hand (their seam, not an
expectation, is what that deviation decides). `feed_refusals` is `replayed` if no expectation changes it, else
`deviation` with what the script lists.

In `docs/project/engine-test-map/replay.md`, replace the 8 rows
`| \`feed_...\` | left | | card 03.5.9.2, contract and feed |` with the generated ones (same order).

- [ ] **Step 3: Run the 8 replays**

Run: `timeout 3000 uv run pytest tests/scenario/test_replay_runs.py -q -k "feed_"`
Expected: 8 replays, 8 `as_am` tests, all pass (the planner's runs of all 8 matched with these seams and expectations).
A failure is classified by spec §6.2: read the diff; an `unlit` defect gets a failing test in its owning module and a
fix (a commit of its own, before this task's); a decided difference gets a section, an `Expectation`, a
`test_each_new_expectation_rewrites_only_its_form` row pair and a `NEW_SCOPES` entry; a mask that hid something gets a
Findings entry. Never edit a frozen file, never widen a mask.

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "map"`
Expected: pass.

- [ ] **Step 4: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add tests/scenario/replay_subject.py docs/project/engine-test-map/replay.md
git commit -m "test(scenario): replay the eight feed scenarios against unlit and match their recordings

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The help pins, the usage width and the backup's size

**Files:**
- Create: `tests/scenario/replay_help.py`
- Modify: `tests/scenario/replay_expected.py` (imports, constants, rewrites, `EXPECTATIONS`)
- Modify: `docs/project/engine-deviations.md` (two sections; one more if the size is stable)
- Test: `tests/scenario/test_replay_contract_feed.py`

**Interfaces:**
- Consumes: Tasks 1-3's fixes (the help is pinned after them).
- Produces: `replay_help.HELP_TEXTS: dict[tuple[str, ...], str]` (11 keys); expectations `backup-size` (if stable),
  `help-text`, `usage-width`, appended after `hello-version` in that order.

- [ ] **Step 1: Is the backup's size the same each run?**

Write `/tmp/replay-rows/size.py`:

```python
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from tests.scenario.replay_seams import SEAMS
from tests.scenario.replay_subject import replay

for seam in SEAMS["contract_backup"]:
    if isinstance(seam.owner, dict):
        seam.owner[seam.name] = seam.wrap(seam.owner[seam.name])
    else:
        setattr(seam.owner, seam.name, seam.wrap(getattr(seam.owner, seam.name)))
for _ in range(3):
    with tempfile.TemporaryDirectory() as folder:
        value = replay("contract_backup", Path(folder))
        sizes = [entry["envelope"]["data"]["size_bytes"] for entry in value["commands"]
                 if isinstance(entry.get("envelope"), dict) and "size_bytes" in (entry["envelope"].get("data") or {})]
        sys.stdout.write(f"{sizes}\n")
```

Run: `timeout 900 uv run python /tmp/replay-rows/size.py`
Expected (the planner saw it twice): three lines `[253952, 253952, 253952]`. If all nine numbers are equal, follow
Steps 2-6 as written, with that number as `UNLIT_BACKUP_SIZE`. If they vary, skip every `backup-size` part below and,
in Task 9, leave `contract_backup` out of `REPLAYED`, give its row `left` with the note `card 03.5.9.2, the recording
holds the backup's size unmasked, and unlit's differs by run`, add the Findings entry "The recording holds the
backup's size unmasked (`contract_backup.json:244,293,311`, `258048`); a value that differs by run cannot be compared.
Milestone 5, the maintainer's call.", drop `("backup", "--help")` from `HELP_TEXTS`, and add `contract_backup` to
`CHECKED_ONLY` (Task 9).

- [ ] **Step 2: Pin the help texts**

Write `/tmp/replay-rows/pin_help.py`:

```python
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from tests.scenario.drive import TERMINAL_PINS
from tests.scenario.replay_subject import UNLIT

ARGVS = [("--help",), *((command, "--help") for command in (
    "run", "status", "runs", "events", "logs", "watch", "backup", "pause", "cancel", "reset",
))]
environment = {**os.environ, **dict(TERMINAL_PINS)}
out = sys.stdout
out.write('"""The help `unlit` prints, with the drive\'s terminal pins, for each `--help` command a replayed recording runs:\n')
out.write("the text the replay expects in place of `am`'s.\"\"\"\n\n")
out.write("HELP_TEXTS: dict[tuple[str, ...], str] = {\n")
with tempfile.TemporaryDirectory() as folder:
    for argv in ARGVS:
        shown = subprocess.run([str(UNLIT), *argv], env=environment, cwd=folder, capture_output=True, text=True, check=True).stdout
        out.write(f"    {argv!r}: \"\\n\".join((\n")
        for line in shown.split("\n"):
            out.write(f"        {json.dumps(line, ensure_ascii=False)},\n")
        out.write("    )),\n")
out.write("}\n")
out.write('"""Each help command\'s argv, to its whole stdout."""\n')
```

Run: `uv run python /tmp/replay-rows/pin_help.py > tests/scenario/replay_help.py && uv run ruff check tests/scenario/replay_help.py`
Expected: ruff clean (each line is at most about 115 characters). Open the file and check it starts with the
docstring and holds 11 entries.

- [ ] **Step 3: Read every help diff line by line**

For each of the 11 argvs, compare `am`'s recorded help (after `as_unlit`) with the pin:

```bash
uv run python - <<'EOF'
import difflib
from tests.scenario import recording
from tests.scenario.masking import as_unlit
from tests.scenario.replay_help import HELP_TEXTS
for path in sorted(recording.RECORDINGS_DIR.glob("contract_*.json")):
    for entry in as_unlit(recording.load(path))["commands"]:
        if tuple(entry["argv"]) in HELP_TEXTS:
            diff = difflib.unified_diff(entry["stdout"].splitlines(), HELP_TEXTS[tuple(entry["argv"])].splitlines(), "am", "unlit", lineterm="")
            print(f"===== {path.stem} {entry['argv']}"); print("\n".join(diff))
EOF
```

Every difference must belong to one of these classes (the deviation of Step 5 lists them):
the root help is the whole program (`A dark software factory.`, board and engine commands); Typer 0.29's type column
(`<bool>` on a flag, where Typer 0.27.2 showed nothing); options backed by the profile say "Omitted: the profile's ..."
and show no `[default: ...]`; `brd board` reads `unlit board`; `backup`'s help names `runs.db` and
`unlit-<UTC stamp>.db`; an optional argument's row in the Arguments panel shows its bare name (`RUN_ID`, as `am`'s
`events` shows `RUN`); and Rich re-wraps and re-pads lines the longer name or the type column moves. Anything else
(a lost option, a changed meaning, a missing sentence) is an `unlit` defect: failing test in the command's rendering
test file, fix, separate commit, then re-run Step 2.

- [ ] **Step 4: Write the failing tests**

Append to `tests/scenario/test_replay_contract_feed.py` (import `HELP_TEXTS` from `tests.scenario.replay_help`):

```python
BOX_LINE = "│ x" + " " * 99 + "│"
"""A 103-character box line padded with spaces before its edge."""

NARROWED = "│ x" + " " * 96 + "│"
"""`BOX_LINE` at the terminal's 100 characters."""

TEXT_LINE = "│" + "y" * 101 + "│"
"""A 103-character box line with text up to its edge."""


@pytest.mark.parametrize("name, before, after", [
    pytest.param("backup-size", {"data": {"path": "p", "size_bytes": 258048}}, {"data": {"path": "p", "size_bytes": 253952}},
                 id="backup-size-rewrites-ams-size"),
    pytest.param("backup-size", {"size_bytes": 4096}, {"size_bytes": 4096}, id="backup-size-leaves-another-size"),
    pytest.param("help-text", {"argv": ["status", "--help"], "stdout": "am's help"},
                 {"argv": ["status", "--help"], "stdout": HELP_TEXTS[("status", "--help")]}, id="help-text-pins-a-help-command"),
    pytest.param("help-text", {"argv": ["status"], "stdout": "x"}, {"argv": ["status"], "stdout": "x"},
                 id="help-text-leaves-another-command"),
    pytest.param("usage-width", {"argv": ["run"], "exit_code": 2, "stderr": f"Usage: unlit run\n{BOX_LINE}\n"},
                 {"argv": ["run"], "exit_code": 2, "stderr": f"Usage: unlit run\n{NARROWED}\n"}, id="usage-width-trims-the-padding"),
    pytest.param("usage-width", {"argv": ["run"], "exit_code": 2, "stderr": f"{TEXT_LINE}\n"},
                 {"argv": ["run"], "exit_code": 2, "stderr": f"{TEXT_LINE}\n"}, id="usage-width-leaves-a-line-of-text"),
    pytest.param("usage-width", {"argv": ["run"], "exit_code": 0, "stderr": f"{BOX_LINE}\n"},
                 {"argv": ["run"], "exit_code": 0, "stderr": f"{BOX_LINE}\n"}, id="usage-width-leaves-another-exit"),
])
def test_each_help_and_size_expectation_rewrites_only_its_form(name, before, after):
    expectation = {each.name: each for each in EXPECTATIONS}[name]
    kept = copy.deepcopy(before)

    rewritten = expectation.rewrite(before)

    assert (rewritten, before) == (after, kept)
```

and extend `NEW_SCOPES` with three entries (the help pins cover every contract recording but `contract_resume`;
`usage-width` changes the two recordings whose `--verify-from-env` refusals the rename lengthened):

```python
    "backup-size": frozenset({"contract_backup"}),
    "help-text": CONTRACT_HELPS,
    "usage-width": frozenset({"contract_resume", "contract_run"}),
```

with, above `NEW_SCOPES`:

```python
CONTRACT_HELPS = frozenset({
    "contract_am", "contract_run", "contract_status", "contract_runs", "contract_events", "contract_logs",
    "contract_watch", "contract_backup", "contract_pause", "contract_cancel", "contract_reset",
})
"""The recordings whose help commands `HELP_TEXTS` pins."""
```

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q`
Expected: the new rows fail with `KeyError: 'backup-size'` (and the other two names); the scope test fails on the three
new keys.

- [ ] **Step 5: Add the three expectations**

In `tests/scenario/replay_expected.py`, add the imports `from tests.scenario.drive import TERMINAL_PINS` and
`from tests.scenario.replay_help import HELP_TEXTS`, then the constants:

```python
AM_BACKUP_SIZE = 258048
"""The size of `am.db`'s backups, unmasked in `contract_backup`'s recording."""

UNLIT_BACKUP_SIZE = 253952
"""The size of `runs.db`'s backups after the same commands."""

BACKUP_SIZE_KEY = "size_bytes"
"""The key of a backup's size in `backup`'s envelope."""

TERMINAL_WIDTH = int(dict(TERMINAL_PINS)["COLUMNS"])
"""The width the drive renders help and usage text to."""

BOX_EDGE = "│"
"""The right edge of a Rich box line."""

USAGE_EXIT = 2
"""The exit code of a usage error."""
```

(use the number Step 1 printed for `UNLIT_BACKUP_SIZE`), and the rewrites:

```python
def _backup_size(value: object) -> object:
    if isinstance(value, list):
        return [_backup_size(item) for item in value]
    if not isinstance(value, dict):
        return value
    return {
        key: UNLIT_BACKUP_SIZE if key == BACKUP_SIZE_KEY and item == AM_BACKUP_SIZE else _backup_size(item)
        for key, item in value.items()
    }


def _help_text(value: object) -> object:
    if isinstance(value, list):
        return [_help_text(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt = {key: _help_text(item) for key, item in value.items()}
    argv = value.get("argv")
    if isinstance(argv, list) and "stdout" in value and tuple(argv) in HELP_TEXTS:
        rebuilt["stdout"] = HELP_TEXTS[tuple(argv)]
    return rebuilt


def _narrowed(line: str) -> str:
    excess = len(line) - TERMINAL_WIDTH
    if excess <= 0 or not line.endswith(BOX_EDGE) or line[-1 - excess:-1] != " " * excess:
        return line
    return line[:-1 - excess] + BOX_EDGE


def _usage_width(value: object) -> object:
    if isinstance(value, list):
        return [_usage_width(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt = {key: _usage_width(item) for key, item in value.items()}
    if "argv" in value and value.get("exit_code") == USAGE_EXIT and isinstance(value.get("stderr"), str):
        rebuilt["stderr"] = "\n".join(_narrowed(line) for line in value["stderr"].split("\n"))
    return rebuilt
```

Append to `EXPECTATIONS`, after `hello-version`:

```python
    Expectation("backup-size", "a-backups-size-is-runsdbs", _backup_size),
    Expectation("help-text", "help-and-usage-text-is-unlits-own", _help_text),
    Expectation("usage-width", "help-and-usage-text-is-unlits-own", _usage_width),
```

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q`
Expected: all pass. A scope mismatch is handled as in Task 6 Step 4.

- [ ] **Step 6: The deviation sections**

Append to `docs/project/engine-deviations.md`:

```markdown
## A backup's size is `runs.db`'s

- **`am`.** `am backup` reports `size_bytes` of a copy of `am.db`: `258048` after `contract_backup`'s commands.
- **`unlit`.** `unlit backup` copies `runs.db`, whose schema and pages are `unlit`'s: `253952` after the same commands,
  the same on every run.
- **Differs from.** `contract_backup.json:244,293,311`, where the size is unmasked.
- **Commit.** `300f085` (milestone 2, `runs.db` and `backup`).
- **Milestone 5.** The replay expects `253952` where the recording holds `258048` (`replay_expected.py`, `backup-size`).
  The scenario's own check still compares the reported size with the file's (`size_matches`).

## Help and usage text is `unlit`'s own

- **`am`.** Its help is `am`'s program, rendered by Typer 0.27.2.
- **`unlit`.** Its help is `unlit`'s, rendered by Typer 0.29: the root help is the whole program, board and engine
  (`A dark software factory.`; `contract_am.json:141`); a type column shows `<bool>` on a flag
  (`contract_backup.json:180`); options backed by the profile say "Omitted: the profile's ..." and show no
  `[default: ...]` (`contract_run.json:199`, `run --help`); `brd board` reads `unlit board`; `backup`'s help names
  `runs.db` and `unlit-<UTC stamp>.db`; an optional argument's row in the Arguments panel shows its bare name, `RUN_ID`,
  as `am`'s `events` already showed `RUN` (`contract_status.json:272`); and Rich re-wraps and re-pads lines the longer
  name lengthens (`contract_logs.json:216`, `logs --help`). In a usage error, Rich pads the box to the terminal's 100
  characters, where the rename (`AM_VERIFY_JSON` to `UNLIT_VERIFY_JSON`) lengthened the recorded line past it
  (`contract_run`'s `--verify-from-env` refusals).
- **Differs from.** Every `--help` command of `contract_am`, `contract_run`, `contract_status`, `contract_runs`,
  `contract_events`, `contract_logs`, `contract_watch`, `contract_backup`, `contract_pause`, `contract_cancel` and
  `contract_reset`, and the usage errors above.
- **Commit.** `8c48462` (phase 01, the root help); each command's help since.
- **Milestone 5.** The replay expects the pinned help of `tests/scenario/replay_help.py` for each help command
  (`help-text`; a change to any help fails the replay until the pin and this section are updated), and a usage error's
  box line trimmed of the spaces past 100 characters (`usage-width`). Each scenario's own check still runs over every
  help entry: exit 0, no envelope, `Usage: am` after the read renaming, and every fragment `am`'s check requires.
```

(Skip the first section if Step 1 found the size varies.)

- [ ] **Step 7: Run the tests**

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py tests/scenario/test_replay_runs.py -q -k "not matches_its_recording"`
Expected: all pass, including the anchor test.

- [ ] **Step 8: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add tests/scenario/replay_help.py tests/scenario/replay_expected.py tests/scenario/test_replay_contract_feed.py docs/project/engine-deviations.md
git commit -m "test(scenario): pin unlit's help, expect its usage width and its backup size, and record why they differ

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: The contract family enters the replay

**Files:**
- Modify: `tests/scenario/replay_subject.py` (`REPLAYED`, new `CHECKED_ONLY`)
- Modify: `tests/scenario/test_replay_runs.py` (imports; the checked-only test)
- Modify: `tests/scenario/test_replay_contract_feed.py` (the two help-pin tests)
- Modify: `docs/project/engine-test-map/replay.md` (12 rows, Findings)
- Modify: `docs/project/engine-deviations.md` (the plan-check section's Milestone 5 line)

**Interfaces:**
- Consumes: everything above.
- Produces: `replay_subject.CHECKED_ONLY: tuple[str, ...] = ("contract_resume",)`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/scenario/test_replay_contract_feed.py` (import `REPLAYED` from `tests.scenario.replay_subject`):

```python
def _help_argvs() -> set[tuple[str, ...]]:
    return {
        tuple(entry["argv"])
        for name in REPLAYED
        for entry in recording.load(recording.RECORDINGS_DIR / f"{name}.json").get("commands", [])
        if entry["argv"][-1:] == ["--help"]
    }


def test_every_help_pin_is_a_help_command_of_a_replayed_recording():
    assert set(HELP_TEXTS) - _help_argvs() == set()


def test_every_help_command_of_a_replayed_recording_is_pinned():
    assert _help_argvs() - set(HELP_TEXTS) == set()
```

In `tests/scenario/test_replay_runs.py`, import `CHECKED_ONLY` from `tests.scenario.replay_subject` and add after
`test_the_replay_matches_its_recording`:

```python
@pytest.mark.parametrize("name", list(CHECKED_ONLY))
def test_a_scenario_whose_form_is_left_still_passes_its_checks(name, tmp_path, monkeypatch):
    _apply_seams(name, monkeypatch)

    value = replay(name, tmp_path)

    assert recorder.CHECKS[name](check_form(name)(value)) == []


def test_a_checked_only_scenario_is_never_also_replayed():
    assert set(CHECKED_ONLY) & set(REPLAYED) == set()
```

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py -q -k help_pin`
Expected: `test_every_help_pin_is_a_help_command_of_a_replayed_recording` fails: the 11 pins name no replayed
recording yet. `test_replay_runs.py` fails to import `CHECKED_ONLY`.

- [ ] **Step 2: Grow `REPLAYED` and add `CHECKED_ONLY`**

In `tests/scenario/replay_subject.py`, append to `REPLAYED`, after `"feed_since_seq_resume",`, one per line:

```python
    "contract_am",
    "contract_run",
    "contract_status",
    "contract_runs",
    "contract_events",
    "contract_logs",
    "contract_watch",
    "contract_backup",
    "contract_pause",
    "contract_cancel",
    "contract_reset",
```

and after `REPLAYED`'s docstring:

```python
CHECKED_ONLY: tuple[str, ...] = ("contract_resume",)
"""The scenarios the replay runs against `unlit` and checks with their own checks, whose form a decided difference that
no rewrite expresses keeps from being compared with their recording."""
```

(If Task 8 Step 1 found the backup's size varies, leave `"contract_backup"` out of `REPLAYED` and write
`CHECKED_ONLY: tuple[str, ...] = ("contract_backup", "contract_resume")`.)

Run: `uv run pytest tests/scenario/test_replay_contract_feed.py tests/scenario/test_replay_runs.py -q -k "help_pin or help_command or checked_only or undoes"`
Expected: pass (the `as_am` round trip holds for all 11 new recordings).

- [ ] **Step 3: The plan-check deviation's Milestone 5 line**

In `docs/project/engine-deviations.md`, section "The plan check looks in the worktree the plan phase writes to", replace
its `- **Milestone 5.**` item with:

```markdown
- **Milestone 5.** `contract_resume` holds such a case: its run L of s3 reuses K's worktree, finds K's validated plan
  there and skips `spec`, `validate_spec`, `plan`, `validate_plan` and `mark_validated`; its done comment names the
  found plan's path, absolute, and no spec, as `am`'s own comment does for a plan `plan_check` found. `am` re-planned.
  The events, heads and comment differ over the whole of run L, which no rewrite of the recording expresses, so the
  replay runs `contract_resume` against `unlit` and its own checks
  (`test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_resume]`) and the replay map leaves its form.
```

Before writing it, confirm the claim about `am`'s comment: in `/home/mtts/Code/agent-manager-pin/src/agent_manager/`,
find where the done comment's `plan:` line is built (`grep -rn '"plan: ' /home/mtts/Code/agent-manager-pin/src/agent_manager`)
and check it falls back to `plan_check`'s `path` (which `steps/plan_check.py` builds as `os.path.join(directory, name)`).
If `am` would print a relative path or the spec line there, `unlit`'s comment is a defect instead: write a failing test
in `tests/modules/runs/application/logic/test_comments.py` for the done comment of a walk whose `plan_check` found the
plan, fix `unlit/modules/runs/application/logic/comments.py`, commit, re-run `contract_resume`, and reword this line.

- [ ] **Step 4: Run the 11 contract replays and the checked-only one**

Run: `timeout 3600 uv run pytest tests/scenario/test_replay_runs.py -q -k "contract_"`
Expected: 11 `test_the_replay_matches_its_recording[contract_*]`, 11 `test_as_am_undoes_as_unlit[contract_*]` and
`test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_resume]` pass. The planner's runs of all 12 with
these seams, the three CLI fixes not yet in, showed exactly: the refusal names, the board's two texts, `runs.db`, the
backup's name and size, the help, the usage width, `--isolation`'s `Value error, `, `--since-seq`'s pydantic wording,
`[[RUN_ID]]`, and `contract_resume`'s run L. A difference outside these is classified by spec §6.2, as in Task 7
Step 3; look in particular at whether a read command created `runs.db` before the first run (`contract_status`'s
`store_created` clause fails if so) and whether `contract_runs`' or `contract_events`' listings differ beyond the
refusal texts.

- [ ] **Step 5: The map rows and the Findings**

Run: `uv run python /tmp/replay-rows/rows.py contract_am contract_run contract_status contract_runs contract_events contract_logs contract_watch contract_backup contract_pause contract_cancel contract_reset`
Expected: 11 `deviation` rows. Add the `unlit` fixes to the notes, after the links, by hand:
- `contract_run`: `; \`unlit\` fix: \`--isolation\`'s usage error names its choices without \`Value error, \``.
- `contract_watch`: `; \`unlit\` fixes: \`--since-seq abc\` is \`'abc' is not a valid int.\`, and the usage line shows \`[RUN_ID]\` once`.
- `contract_status`: `; \`unlit\` fix: the usage line shows \`[RUN_ID]\` once`.

In `docs/project/engine-test-map/replay.md`, replace the 11 rows `| \`contract_...\` | left | | card 03.5.9.2, contract and feed |`
with them, in order, and replace `contract_resume`'s row with:

```markdown
| `contract_resume` | left | | card 03.5.9.2, run L reuses K's validated plan and skips spec to mark_validated, as the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation decides; no rewrite of the recording expresses that run, so `test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_resume]` runs its own checks against `unlit` (with the `--isolation` fix) |
```

Replace the `## Findings` paragraph with:

```markdown
None of the replays of cards `77cfa7d5` and `39a191fc` shows a difference that a mask hid.

1. `contract_resume`'s form is left: its run L of s3 finds K's validated plan in the reused worktree and skips `spec`
   to `mark_validated` (the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to)
   deviation), so its events, heads and done comment differ from the recording in ways no rewrite expresses; its own
   checks still run against `unlit`. Milestone 5, the maintainer's call.
```

(and, if Task 8 Step 1 found the size varies, the second entry given there, numbered 2).

- [ ] **Step 6: The map and the meta-tests**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "map or names_a_section" && uv run pytest tests/architecture -q`
Expected: pass (`test_map_rows_name_real_tests.py` finds every named test; the Findings entry ends with its closing).

- [ ] **Step 7: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`

```bash
git add tests/scenario/replay_subject.py tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py docs/project/engine-test-map/replay.md docs/project/engine-deviations.md
git commit -m "test(scenario): replay the contract scenarios against unlit; contract_resume's form is left and its checks run

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: Verify the card end to end (spec §9)

**Files:** none changed unless a step fails; a failure is fixed in the task that owns the file and committed there.

- [ ] **Step 1: The feed family**

Run: `timeout 3600 uv run pytest tests/scenario -k feed -q`
Expected: green. Record the pass count and which tests besides the 8 replays and 8 `as_am` tests the `-k` matched
(the frozen `test_feed_contract.py` tests, `test_the_replaced_feeds_remove_unlits_store`).

- [ ] **Step 2: The contract family**

Run: `timeout 3600 uv run pytest tests/scenario -k contract -q`
Expected: green. Record the count and the extra matches (the frozen `test_contract_*.py` tests, the fast tests whose
names hold `contract`, the checked-only `contract_resume`).

- [ ] **Step 3: Every replay test**

Run: `timeout 5400 uv run pytest tests/scenario -k replay -q`
Expected: every test of `test_replay_runs.py` and `test_replay_contract_feed.py` passes, including `one_card_run` and
`wiring_card_run`.

- [ ] **Step 4: The gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 5: Nothing frozen was touched**

Run: `git diff --stat main -- tests/scenario`
Expected: only `replay_expected.py`, `replay_help.py` (new), `replay_seams.py` (new), `replay_subject.py`,
`test_replay_contract_feed.py` (new), `test_replay_runs.py`; nothing under `tests/scenario/recordings/`.

Run: `git status --porcelain`
Expected: empty.

- [ ] **Step 6: Report**

Report the counts of Steps 1-3, the gates, the three `unlit` fixes, `contract_resume`'s `left` row and its Findings
entry (a call for the maintainer, beside the spec's five calls of §10), the backup size's outcome, and the departures
listed at the top of this plan.

---

## Self-review against the spec

- §1 goal, 20 scenarios: feeds → Task 7; contract → Task 9 (11 compared, `contract_resume` left with its checks run;
  departure 5).
- §2 constraints → Global Constraints; the frozen-file check → Task 10 Step 5.
- §3 files: `replay_subject.py` → Tasks 5, 7, 9; `replay_expected.py` → Tasks 6, 8; `test_replay_runs.py` → Tasks 4, 9;
  `replay_seams.py` → Task 4; `replay_help.py` → Task 8; `test_replay_contract_feed.py` → Tasks 4, 5, 6, 8, 9;
  `run.py`/`resume.py` and their tests → Task 1; deviations → Tasks 6, 8, 9; the map → Tasks 7, 9.
- §4.1 `REPLAYED` one per line, `recorder.SCENARIOS` order → Tasks 7, 9. §4.2 `as_am_read`, `READ_RENAMES`,
  `check_form` → Task 4 (backup pair changed, departure 3). §4.3 `Seam`, `SEAMS` (all listed, plus two, departure 2)
  → Task 4. §4.4 the replay test → Task 4 Step 5. §4.5 the renamed mask → Task 5.
- §5.1-5.5 → Task 6 (`store-file` corrected, departure 1). §5.4's size → Task 8 Step 1 and `backup-size`. §5.5's
  findings 26 and 142 → Task 6 Step 6. §5.6 help and usage width → Task 8.
- §6.1 → Task 1 (with `resume`, which the recording shows needs it). §6.2 → Tasks 2 and 3 (two defects the planner's
  runs found), and the classification steps of Tasks 7 and 9.
- §7.1 → Tasks 4, 7, 9. §7.2: 1 → Tasks 6 and 8 (rows); 2 → Task 4; 3 → Task 9; 4 → Task 4; 5 → Task 4; 6 → Task 5.
  §7.3 → Tasks 1-3.
- §8 the map → Tasks 7, 9; Findings → Task 9.
- §9 → Task 10. §10's calls are unchanged; this plan adds one (`contract_resume`). §11 out of scope: untouched.
<!-- task-pipeline: validated -->
