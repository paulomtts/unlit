# 03.0.2.7 scenario: the contract of each kept command (spec)

Card `16c9bad6`, story S2 of milestone 0 (Pin `am`) of phase 03. Built on `5d6e333`, after card 03.0.2.6 (the
`multi_*` and `store_*` families).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous specs: `03-0-2-6-scenario-b528387e.md` (*multi spec*, whose layout this spec follows) and the specs it cites.
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The `am` test files
this card re-expresses are the pin's `tests/test_cli.py` (*cli*, 648 tests), `tests/test_cli_read_only.py` (*ro*, 32
tests) and `tests/test_cli_backup.py` (*bk*, 5 tests).

## Intent

For each of the eleven kept commands (`run status runs events logs watch resume pause cancel reset backup`; design
l. 95-120, l. 207-210), record what a person at the command line sees when they ask for help, get the usage wrong, or
ask for something `am` refuses: the `--help` text, each usage error (exit 2, text on stderr), and each refusal (an
`{"ok": false, "error": {"type", "message"}}` envelope at exit 3), with the setup a command can make (an unknown run,
a run in the wrong state, a second repository). `am`'s top-level `--help` and its unknown-command error are recorded
too, because two *cli* tests assert them.

This is the command-level contract of design l. 207-208 ("the command-level contract of each kept command"). It is
recorded as twelve scenarios, one per command plus `contract_am`, so milestone 2 (`status runs events watch logs
backup`, design l. 171) and milestone 5 (`run resume pause cancel reset`, design l. 173) can each replay their own.

### Two corrections to the card, settled here

1. **Usage errors exit 2, not 0, 1 or 3.** `am`'s usage errors are Typer/Click errors at exit 2 with text on stderr
   and no envelope (pin `cli.py` module docstring; `_check_run_targets` l. 1920-2040; `verify_commands` l. 1766-1800;
   `parse_harness_timeouts` l. 1830-1890). The design's frozen contract (design l. 66-68, "exit codes 0, 1 and 3")
   names the envelope's codes; exit 2 is outside the envelope. The recordings hold what `am` does: exit 2.
   `recording._envelope_problems` already allows a non-envelope exit 2.
2. **A missing `--verify` is not itself a refusal.** `am run` without `--verify` (and without
   `--allow-no-verification`) records an empty suite and ESCALATES at the explore phase's verification gate (pin
   `steps/reducers.py` ~l. 35-65, `workflow/task.py` l. 50): exit 1, `ok: true`. `am resume` without `--verify` is
   never refused for the missing flag: it uses the recorded suite (pin `resume_run`; *cli* l. 9644). Resuming that
   escalated task run is refused anyway, because nothing is in flight: exit 3, `NotResumableError` ("no work in flight
   to pick up", `...=escalated`; checked by command against the pin). `contract_run` records both as they are (B4,
   `no-verify` and `no-verify-resume`).

### What the map covers in *cli*

*cli* has 648 test functions; most drive `am`'s internals in-process (monkeypatched factories, planted store rows,
injected clocks) and belong to the test maps of milestones 1 to 5, which carry the code they test (design l. 186-191,
table l. 168-173). This card maps the **command-contract subset** of *cli*: the 108 tests that assert a `--help` text,
an exit 2, or a refusal envelope by its error type (found by: an assertion of `exit_code == 2`, `--help` in the
invocation, or an `"...Error"` type compared against the envelope; the list is B12's table, fixed here, not
re-derived by the builder). Each gets a row: the scenario that records it, or `not recorded` citing its
`NOT_RECORDED.md` entry. The other 540 *cli* tests get no row in this card; the map's introduction says so and why
(B12). *ro* and *bk* are mapped in full, every function.

## Inherited constraints

Everything in the earlier specs' "Inherited constraints" tables holds unchanged (multi spec, l. 15-36). The rows that
shape this card:

| Constraint | Source |
|---|---|
| No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...` | design l. 170; card |
| The command-level contract of each kept command is carried; `export`, `migrate` and the paid harness are not | design l. 207-210, l. 44-46; card |
| A recording holds the commands with envelope and exit code, the run's events, final statuses, board and git changes, and the read commands' output | design l. 212-219 |
| Ids, timestamps, paths, pids and host names are masked; the same scenario recorded twice gives identical recordings | design l. 221-224 |
| Masks are named and narrow; a recording never hides a difference behind a placeholder | design l. 267; `tests/scenario/README.md` "Masking" |
| A scenario is recorded only if it passes against `am`; one that cannot, or whose check only `am`'s private tables answer, is listed with the reason | design l. 228-229; card |
| Recordings are committed and change only by a pull request that says why | design l. 230-231 |
| Every `am` and `brd` call runs in the sandbox's data folders; never the real runs, board or this repository's git | design l. 232-233; card |
| The test map: each `am` test against the scenario that proves it, or left behind with the reason; a behaviour nothing proves is a finding | design l. 186-191, l. 43-45 (anti-goal) |
| Everything under `tests/scenario/`; `uv run pytest tests/scenario -q` passes without `am` and without skips; `UNLIT_PIN_AM` missing fails recording with a clear message | card |
| `uv run xarch where tests/scenario/<file>` before creating a file; no `#` comments; contract-only docstrings; never loosen the profile, a guard or a gate | card; `AGENTS.md` |
| Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started, and recorded | run brief, "Process safety" |

## Files

`uv run xarch where tests/scenario/multi_process.py` gives kind `support`, scenario tier; a `test_*.py` beside it is
kind `test`, same tier. Run it for each new file before creating it.

| File | New? | Holds |
|---|---|---|
| `tests/scenario/drive.py` | modified | B1: the pinned terminal variables, the `VERIFY_VARIABLE` switch, `run_am`'s `cwd`, `run_am_with_stdout` |
| `tests/scenario/masking.py` | modified | B2: the `dead-lease` and `backup-stamp` masks (and `backup-size` only if B11 needs it) |
| `tests/scenario/contract_setup.py` | new | B3: what the `contract_*` families share |
| `tests/scenario/contract_run.py` | new | B4: `contract_am`, `contract_run` |
| `tests/scenario/contract_reads.py` | new | B5-B9, B11: `contract_status`, `contract_runs`, `contract_events`, `contract_logs`, `contract_watch`, `contract_backup` |
| `tests/scenario/contract_control.py` | new | B10: `contract_resume`, `contract_pause`, `contract_cancel`, `contract_reset` |
| `tests/scenario/recorder.py` | modified | `SCENARIOS`, `CHECKS` spread the three families after `store_contention` (B13) |
| `tests/scenario/test_drive.py`, `test_masking.py` | modified | rows for B1, B2 |
| `tests/scenario/test_contract_setup.py`, `test_contract_run.py`, `test_contract_reads.py`, `test_contract_control.py` | new | the families without `am` (Tests) |
| `tests/scenario/test_recorder.py` | modified | the registry order test lists the three families last |
| `tests/scenario/test_recordings.py` | modified | `AM_TESTS`, the new `CONTRACT_TESTS`, `UNRECORDED`, the entry-set comparison (B12) |
| `tests/scenario/recordings/contract_*.json` | new | twelve recordings, written only by the record command |
| `tests/scenario/TEST_MAP.md`, `NOT_RECORDED.md`, `README.md` | modified | B12, README |

If a family module passes ~800 lines, split it by command (for example `contract_watch.py`); a split moves code and
its tests together and changes no name in `SCENARIOS`.

`fake_claude.py`, `sandbox.py`, `recording.py`, `lanes.py` and every existing family do not change; their helpers are
reused. No existing recording is re-recorded.

## Behaviour

### B1. Driving changes (`drive.py`)

**Terminal variables pinned.** Help and usage text is rendered by Typer through Rich, whose width, colour and boxes
depend on the environment (typer 0.27.2 `rich_utils.py` l. 72-84; rich 15.0.0). `am_environment` today inherits all
of them, so two passes on one machine agree but another machine differs. `am_environment` now:

- removes `FORCE_COLOR`, `PY_COLORS`, `CLICOLOR_FORCE`, `GITHUB_ACTIONS`, `TERMINAL_WIDTH`, `LINES`, `COLUMNS`,
  `_TYPER_FORCE_DISABLE_TERMINAL` and `TERM` if present, then
- sets `TERMINAL_PINS = (("COLUMNS", "100"), ("NO_COLOR", "1"), ("TERM", "dumb"), ("PYTHONIOENCODING", "utf-8"))`.

The removed names are a constant, `TERMINAL_VARIABLES`. Existing callers are otherwise unchanged; no JSON envelope
depends on these variables, so no existing recording changes (none is re-recorded). If a recording shows ANSI escape
codes or a width other than 100, the pins are wrong: fix the pins, never mask escapes.

**One more variable a scenario may set.** `--verify-from-env` is a hidden FLAG with no value: it reads the
verification commands, a JSON list of strings, from `AM_VERIFY_JSON` (pin `argv_guard.py` `VERIFY_ENV`, `cli.py`
l. 1766-1800); *cli* l. 16731-16774 need that variable unset or bad. `am_environment` still drops every inherited
`AM_` variable, and accepts in `switches`, besides `FAKE_CLAUDE_*`, exactly the name
`VERIFY_VARIABLE = "AM_VERIFY_JSON"`. Any other name still raises `RecordingError` with today's message.

**`cwd`.** `run_am(..., cwd: Path | None = None)` and `run_am_with_stdout`: keyword-only; `None` is
`sandbox.root`, as today. Used for "the working directory does not matter" (*cli* l. 6181) and "from a cwd with no
project" (*ro* l. 563, l. 653) and for runs in the second repository (B3).

**`run_am_with_stdout(sandbox, pin, *args, switches=None, cwd=None, timeout=AM_TIMEOUT) -> tuple[dict, str]`**: the
command entry `run_am` returns, and the raw stdout. `command_entry` keeps only the parsed envelope, so `--pretty`'s
indentation is lost; a scenario that checks `--pretty` records `observed.pretty[<label>]` = the raw stdout equals
`json.dumps(<envelope>, indent=2, sort_keys=True) + "\n"` (what pin `cli.render` prints with `--pretty`, l. 208-217). `run_am` becomes `run_am_with_stdout(...)[0]`.

### B2. Masks (`masking.py`)

**`dead-lease`.** `DeadRunError` for a dead lease reads `its lease is held by pid <N> on <host>, last heartbeat <S>s
ago;` (pin `cli.py` l. 4237-4241). Neither `claim-holder` nor `run-is-live` matches it; neither is widened. New:
`DEAD_LEASE = re.compile(r"held by pid \d+ on [^\s,]+, last heartbeat \d+s ago")` → `held by pid <pid> on <host>,
last heartbeat <age>s ago`, inside any string value; a `Mask("dead-lease", ...)` row next to `run-is-live`, applied
at the same stage. `test_recordings.RAW_VALUES` gains `("a dead lease's raw pid", re.compile(r"held by pid \d+ on "))`.

**`backup-stamp`.** The default backup path is `<data>/agent-manager/backups/am-<YYYYMMDDTHHMMSSZ>.db` (pin
`paths.default_backup_path`); the stamp is not a run id (no `-8hex`) and not an ISO time. New:
`_token(r"am-\d{8}T\d{6}Z\.db")` → `am-<stamp>.db`, as a whole token, with its `MASKS` row. The scenario also records
`observed.default_stamp_near`: the stamp, parsed as UTC, lies between the times the recorder read just before and
just after the command (so the mask hides no wrong stamp).

**`backup-size`**, only if B11 finds `size_bytes` differs between passes: see B11.

### B3. Shared setup (`contract_setup.py`)

**Board.** `contract_board(sandbox) -> dict[str, str]`: a milestone `M`, its story `S`, subtasks `s1`, `s2`, `s3`,
`s4` (independent), and a top-level card `loose` (no parent). Each scenario names the cards it uses in `cards`.

**Runs, each a helper returning what the scenario needs, all with `drive.VERIFY` and prefix `c1` unless said.**
Several scenarios hold a run while earlier runs are listed, and some hold one `(card, phase)` twice, so:
`milestone_run.listed_run` (it answers only when exactly one run is listed) is not used; a helper reads the ids
`am runs --repo-dir <root>` lists before starting its child and waits (`wait_until`) for exactly one new id. Before
starting a held child it deletes that pair's `.held` and `.release` markers in `Holds.folder` (a marker left by an
earlier hold or release would make `wait_held` return at once and the stand-in pass straight through).

- `done_card_run(sandbox, pin, card) -> (entry, run_id)`: `am run --card <card> --repo-dir <root> --base-branch main
  --branch-prefix c1 --verify <VERIFY> --isolation none` (the argv of `multi_process.card_args`, reused), run to the
  end; `RecordingError` unless exit 0, `done` true.
- `held_card_run(sandbox, pin, card) -> (process, holds, run_id)`: the same argv started with `start_am` under
  `Holds(sandbox, [(card, "implement")])`; returns once held and its new id is listed.
- `killed_card_run(sandbox, pin, card) -> (entry, run_id)`: `held_card_run`, then `kill_am` and `stop_group` of the
  stand-in (as `multi_resume_takes_over`), then `release`; the run is `started` with a dead lease.
- `canceled_card_run(sandbox, pin, card) -> (entries, run_id)`: `held_card_run`, `am cancel <run_id> --repo-dir
  <root>`, release, `finish_am`; the run is `canceled`.
- `done_milestone_run(sandbox, pin, milestone) -> (entry, run_id)`: `milestone_args(sandbox, M, "--max-concurrent",
  "1", "--isolation", "none", prefix="c2")` run to the end, on a board whose milestone has one story and one subtask
  (`contract_milestone_board`, a second board built for `contract_resume` only).

Every helper that starts a child stops it with `stop_group` in a `finally` on failure, and `release_all` ends holds.

**Second repository.** `second_repo(sandbox, base) -> Sandbox`: `dataclasses.replace(sandbox, root=base /
"second")` after making that folder a git repository on `main` with one commit and running `brd init` in it, all with
the FIRST sandbox's environment (`sandbox.git`, `sandbox.brd`, `add_card` take the replaced value). It is not built by
`sandbox.build_sandbox`, whose own `XDG_DATA_HOME` would register the board where `am`'s `brd` calls cannot see it.
Every `am` call that names it runs with that same environment, `--repo-dir <second root>` and, for `am run`,
`cwd=<second root>` (B1), so both repositories' runs land in one `am` store. `plain_dir(base) -> Path`: an existing
empty directory, no git, no board (a repository `am` never ran in; "cwd with no project").
`git_only_dir(sandbox, base) -> Path`: a git repository on `main` with one commit that is not a `brd` board (without
a `main` branch `am run` answers `BaseBranchError` before it reads any board). "`<tmp>/missing`" in the tables is a
path that does not exist; it is refused as `RepoDirError` and is never the "unknown repository" of the *ro* tests,
which is `plain_dir`.

**`data_tree(sandbox) -> list[str]`**: every path under `<XDG_DATA_HOME>/agent-manager`, relative, sorted, files and
folders; `[]` when it does not exist. A "creates nothing" probe records `observed.created[<label>]` = paths in
`data_tree` after the command and not before; the check wants `[]`.

**Labels.** Every scenario keeps `observed.labels`: one label per entry of `commands`, same order, unique within the
scenario. Checks find a command by its label (`by_label(value, label) -> dict`, `RecordingError`-free: a missing label
is a failure `label: <name> missing`), never by position, and the map cites labels. Setup commands get labels too
(`setup-<what>`).

**Clauses.** A refusal clause passes when the command's exit code, `ok`, `error.type`, and each message fragment the
`am` test asserts (copied from the `am` test, the shortest fragment that test checks) match. A usage clause passes on
exit 2, `envelope` null, and the stderr fragment(s) the `am` test asserts. A help clause passes on exit 0, `envelope`
null, stdout (Rich pads it: a blank line and a leading space) starting `Usage: am` after `strip()` and the fragments
the `am` test asserts present (or absent). Help and usage fragments are matched on flattened text: every `│` replaced
by a space, then runs of whitespace collapsed to one (*cli* l. 9644), since the panels wrap at 100 columns. Every
failure message starts with the label: `<label>: ...`, so tests match on it.

**Parametrized `am` tests.** A parameter that is an argv or a value (a flag, a bad value, a selector) is recorded
once per parameter a command can produce: a label `L` named in B4-B11 for such a test stands for `L-1`, `L-2`, ... in
the test's parameter order (a single command keeps `L`), each with its own clause, and the map's proof cites the
family. Parameters that only change in-process setup (a planted status, workflow, lease or spelling) are recorded only
in the states the tables name; the proof says which. Parameters that only add `--pretty` to the same refusal need no
extra command unless a table names one. A table's argv, with the arguments the `am` test appends to every parameter
(`--repo-dir`, `--branch-prefix`, ...), is copied with paths replaced by sandbox paths.

**Body.** Format 2 (`recording.py`), as the multi spec's B3: `cards` non-empty, `commands`, `streams` `[]` unless a
follow is kept, `runs` (the setup runs' `recorded_runs(..., logs=False)`; `[]` when none), `listing` = `am runs
--repo-dir <root>` at the end, `board` and `git` from `milestone_run.sides`, `observed`. Each scenario ends with
`milestone_run.checked(body, <case>_failures)`. Plain form: every run here is alone or held, so its order is fixed.

### B4. `contract_am` and `contract_run` (`contract_run.py`)

**`contract_am`.** Board `contract_board` (the format needs a card). Commands: `help` = `am --help`; the
`journal-check-*` commands = `am journal-check <argv>` for each argv of *cli* l. 18442's table. Clauses: `help` lists
the eleven kept commands and no `journal-check`; each `journal-check-*` exits 2 with `No such command
'journal-check'`. `am --help` also lists `export` and `migrate` (the pin has them); recorded as printed, not checked
either way.

**`contract_run`.** Board `contract_board`; plus `plain_dir`, `git_only_dir`, and the held setup for `claimed`. Every
exit 1 or exit 3 row's argv is `--repo-dir <root> --base-branch main --branch-prefix c1 --verify <VERIFY> --isolation
none` plus the row's target and flags unless the row replaces or drops one (`--isolation` is `auto` by default, which
depends on the host: it is never left out of a row that could start a run). Usage rows copy the `am` test's argv.
Commands and their clauses, labels in this order:

| Label | Argv (after `am run`) | Expect | *cli*/*ro* |
|---|---|---|---|
| `help` | `--help` | exit 0; mentions `--board`, `--detach`, `--story`, `--verify`; no `--engine`; no `--verify-from-env` | l. 4397, 9637, 15833, 16620, 16811 |
| `no-prefix` | `--card <s1>` without `--branch-prefix` | exit 2 | l. 2503 |
| `run-target-*` | each argv of the test's table | exit 2, its fragment | l. 3093 |
| `board-target-*` | each argv of the test's table | exit 2, its fragment | l. 3482 |
| `story-usage-*` | each argv of the test's table | exit 2, its fragment | l. 16412 |
| `engine-flag-*` | the removed `--engine` flag, both values, on `run` and (`am resume any-run`) on `resume` | exit 2, `--engine` | l. 9615 |
| `detach-dry-run-*` | `--milestone <M> --branch-prefix c1 --detach --dry-run`; `--board --detach --dry-run` | exit 2, `detached` | l. 14334 |
| `verify-env-unset` | `--verify-from-env --card <s1>` with `AM_VERIFY_JSON` unset | exit 2, `unset` | l. 16731 |
| `verify-env-bad-*` | the same with `AM_VERIFY_JSON` set to each of the test's bad values | exit 2; `SECRET` appears in neither stdout nor stderr | l. 16746 |
| `verify-env-and-verify` | `--verify-from-env --verify x` with `AM_VERIFY_JSON` = `["a"]` | exit 2, `exclusive` | l. 16774 |
| `isolation-unknown` | `--milestone <M> --isolation bogus` | exit 2 | l. 17073 |
| `timeout-bad-*`, `timeout-unknown-phase-*`, `timeout-milestone-resolve`, `timeout-dry-run-*`, `timeout-after-target` | the tests' `--harness-timeout` argvs | exit 2, fragments (the agent phases listed; `resolve` among them for a milestone; refused on `--dry-run`; the bad target reported before the timeout) | l. 17820, 17841, 17872, 17916, 17928 |
| `non-uuid-card` | `--card nope` | exit 3, `BoardError`, `nope` (`brd` refuses it before `am` reads an id) | card |
| `unknown-card` | `--card <a uuid not on the board>` | exit 3, `BoardError`, the id in the message | l. 98, 2198 |
| `parentless`, `parentless-detach` | `--card <loose>`, then with `--detach` | exit 3, `ParentlessCardError`, both alike | l. 2211, 15691 |
| `repo-dir-missing` | `--card <s1> --repo-dir <tmp>/missing` | exit 3, `RepoDirError`, `missing` | l. 2245 |
| `unknown-milestone` | `--milestone "Milestone 404" --dry-run` | exit 3, `MilestoneNotFoundError`, `Milestone 404` | l. 3041 |
| `dry-run-missing-repo` | `--milestone <M> --dry-run --repo-dir <tmp>/missing` | exit 3, `RepoDirError`, `missing`; `observed.created` `[]` | l. 3050 |
| `dry-run-no-board` | `--milestone <M> --dry-run --repo-dir <git_only_dir>` | exit 3, `BoardError` | l. 3061 |
| `dry-run-creates-nothing` | `--milestone <M> --dry-run`, before any run exists | exit 0, ok; `observed.created` `[]` | *ro* l. 200 |
| `claimed`, `claimed-detach` | `--card <s2>` while `held_card_run(s2)` holds it, then with `--detach` | exit 3, `ClaimedError`, both alike | l. 15709 |
| `no-verify` | `--card <s3>` with no `--verify` and no `--allow-no-verification` (keeps `--isolation none`) | exit 1, `ok` true, `data.status` `escalated`, `data.failed_phase` `explore`, detail naming the verification gate | card ("missing `--verify`") |
| `no-verify-resume` | `am resume <that run> --repo-dir <root>` with no `--verify` | exit 3, `NotResumableError`, `no work in flight`, `escalated` | card; l. 8431 |

The `*-detach` rows assert the same `error.type` and message as their plain row. A story cycle cannot be made by
command (`brd block` refuses it with `CycleError`, checked), so no command records *cli* l. 2934 or 2980 (B12,
`contract_story_cycle`).

### B5. `contract_status` (`contract_reads.py`)

Setup: `contract_board`; `done_card_run(s1)` in the sandbox (run `R`); `second_repo` with its own board and a
`done_card_run` of its card in it (run `B`); `plain_dir`; `<tmp>/repo-file`. Commands:

| Label | Argv | Expect | Source |
|---|---|---|---|
| `help` | `am status --help` | exit 0 | card |
| `unknown-run` | `status no-such-run --repo-dir <root>` | exit 3, `UnknownRunError` | *cli* l. 4582 |
| `no-runs-latest` | `status --repo-dir <second root>`, run before `B` exists | exit 3, `UnknownRunError` | *cli* l. 4599 |
| `missing-repo-status`, `missing-repo-runs` | `status --repo-dir <tmp>/missing`, `runs --repo-dir <tmp>/missing` | exit 3, `RepoDirError` both, `missing`; each with `observed.created` `[]` | *cli* l. 5826 |
| `missing-repo-run` | `status R --repo-dir <tmp>/missing` | exit 3, `RepoDirError`; `observed.created` `[]` | *ro* l. 689 |
| `file-repo-status`, `file-repo-runs` | the first two with `<repo-file>` | exit 3, `RepoDirError` both | *cli* l. 5839 |
| `unknown-repo-run`, `unknown-repo-latest` | `status nope --repo-dir <plain_dir>`, `status --repo-dir <plain_dir>` | exit 3, `UnknownRunError` (`is not in the projection for`; `no run has been recorded for`); `observed.created` `[]` | *ro* l. 105, 120 |
| `other-repo-*` | `status B`, `logs B <card>`, `resume B`, `reset B`, `cancel B`, `pause B`, each `--repo-dir <root>` | exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` | *ro* l. 351, 262 |
| `scoped-runs`, `scoped-status`, `dotted-runs` | `runs --repo-dir <root>`, `status --repo-dir <root>`, `runs --repo-dir <root>/../<root name>` | ok; only `R` | *ro* l. 324 |
| `machine-wide` | `status B` with no `--repo-dir`, `cwd=<root>` | ok, run `B` | *ro* l. 540 |
| `machine-wide-plain` | `status R` with no `--repo-dir`, `cwd=<plain_dir>` | ok, run `R` | *ro* l. 563 |
| `machine-wide-unknown` | `status no-such-run`, `cwd=<plain_dir>` | exit 3, `UnknownRunError` (the machine-wide message) | *ro* l. 578 |
| `machine-wide-pretty` | the same with `--pretty` | the same envelope; `observed.pretty` true | *ro* l. 729 |
| `cwd-latest` | `status` with neither, `cwd=<root>` | ok, run `R` | *ro* l. 653 |
| `relative-repo`, `relative-repo-other` | `status R --repo-dir .`, `status B --repo-dir .` (`cwd=<root>`) | ok, run `R`; exit 3, `UnknownRunError` | *ro* l. 666 |
| `under-lock`, `under-lock-runs` | `status R --repo-dir <root>`, `runs --repo-dir <root>` while `store_contention.DbLock` holds `am.db`'s write lock | ok, `R` (readers are not blocked) | *ro* l. 227 |

`observed.store_created` = `agent-manager/am.db` is in `data_tree` after the first run and not before any (*ro*
l. 251, "a writer still creates the projection"). `DbLock` is reused, not copied; it reads no table (multi spec B8).

### B6. `contract_runs`

Setup: as B5's `R` and `B`, plus `plain_dir`. Commands: `help`; `empty-unknown` = `runs --repo-dir <plain_dir>`
(ok, `[]`, created `[]`; *ro* l. 83); `limit-zero` = `--limit 0` (exit 3, `CliError`; *cli* l. 5328);
`before-without-limit` = `--before R` (exit 3, `CliError`; l. 5305); `before-neither` = `--limit 1 --before
not-a-run` (exit 3, `UnknownRunError`; l. 5346); `before-no-project` = `--limit 1 --before R --repo-dir <plain_dir>` (exit 3, `UnknownRunError`; l. 5415); `all-projects` = `--all-projects --repo-dir <root>` (ok, both
runs with their `project.repo_dir`, newest first; created `[]`; *ro* l. 372); `all-projects-missing` =
`--all-projects --repo-dir <tmp>/missing` (ok, both runs; *ro* l. 389); `before-other` = `--limit 1 --before B
--repo-dir <root>` (exit 3, `UnknownRunError`) and `before-other-all` = the same with `--all-projects` (ok; *ro*
l. 401). `all-projects-no-db` is run first, before any run exists: `runs --all-projects` (ok, `[]`, created `[]`; *ro*
l. 423).

### B7. `contract_events`

Setup: `done_card_run(s1)` (`R`). Commands: `help`; `here` = `events R` (`cwd=<root>`), `there` = `events R`
(`cwd=<plain_dir>`; same stdout as `here`), `repo-dir` = `events R --repo-dir <root>` (exit 2: `events` takes no
`--repo-dir`; *cli* l. 6181); `unknown-run` (l. 6062; *ro* l. 592 with created `[]`); `limit-zero` (l. 6079);
`after-seq-negative` (l. 6091); `tail-unknown`, `before-seq-unknown` (l. 6335); `tail-zero`, `before-seq-zero`
(l. 6429); `paging-*`, one per conflicting pair of l. 6462's table; `value-before-combination` (l. 6484); `form-*`,
one per bad form of l. 6825's table; the two `escalations-empty-*` = `events --escalations` and `events --escalations --project <plain_dir>`
(`cwd=<plain_dir>`), run before `R` exists (*ro* l. 608; ok, `data.events` `[]`, created `[]`). Every `CliError` is exit 3 with an envelope, not exit 2 (pin `_check_event_values`
l. 2680, `_check_events_form` l. 2830).

### B8. `contract_logs`

Setup: `done_card_run(s1)` (`R`). Commands: `help`; `unknown-run` (l. 7029); the three `unknown-repo-*` = `logs nope card
--repo-dir <plain_dir>`, plain, with `--phase verify` and with `--follow` (exit 3, `UnknownRunError`, created `[]`;
*ro* l. 174); `unknown-card` = `logs R <s2>` (`UnknownCardError`; l. 7043);
`unknown-phase`, `unknown-attempt` (l. 7058); `repo-dir-missing` = `--repo-dir <tmp>/missing` (l. 7076);
`step-no-attempt` = `--phase docs_commit`, a deterministic phase of a done run with no attempt (`UnknownAttemptError`,
`has no recorded attempt yet`; l. 7219); the `step-names-attempts-*` = `--phase verify --attempt 7` and `--attempt 0`
(`UnknownAttemptError`, `recorded attempts: 1`; l. 7241); `since-offset-no-follow` = `--since-offset 0` and
`since-offset-negative` = `--follow --since-offset -1` (without `--follow` a negative offset gets the needs-`--follow`
refusal), both exit 3 `CliError` (pin `cli.py` l. 3090, 3206; `logs` refusals no *cli* row names).

### B9. `contract_watch`

Setup: `done_card_run(s1)` (`R`), after `all-before` below. Every refusal is exit 3 with an envelope unless said.
Commands: `all-before` = `watch --all` before any store exists (ok, created `[]`; *ro* l. 193); `help`; `unknown-run`
(`UnknownRunError`, created `[]`; *cli* l. 12395, *ro* l. 186); `path-like-*` = `watch <id>` for each id of l. 12459
(`../escape`, `a/b`, `.`, `..`, the empty string); `since-negative` = `watch R --since -1` (l. 12386); `selector-*`,
one per argv of l. 12590's table; `follow-unknown` = `watch no-such-run --follow` and the `follow-refused-*` = each
further argv of l. 12755 with `--follow`, run with `run_am` under its normal timeout (envelope, stdout one JSON
object); `from-now-since-*` (l. 13235), `from-now-since-seq-*` (l. 13481) and `from-now-kept-*` (the refused argvs of
l. 13274), each WITH `--follow` (without it `--from-now` is refused as needing `--follow`); `since-zero` = `watch R
--since 0` (ok; l. 13274); `since-seq-negative-*` = `--since-seq -1` on each selector of l. 13507, one-shot (exit 3,
`CliError`, not a usage error); `since-seq-not-int` = `watch --all --since-seq abc` (exit 2; l. 13507). `--project`
values are `.` (`cwd=<root>`) or `<root>`.

### B10. `contract_resume`, `contract_pause`, `contract_cancel`, `contract_reset` (`contract_control.py`)

**`contract_resume`.** Setup: `contract_board`; `done_card_run(s1)` (`D`); `canceled_card_run(s2)` (`C`);
`killed_card_run(s3)` (`K`) then `held_card_run(s3)` (a second run `L` that claims s3 while `K` is dead; a dead
lease's claim does not refuse a new run, pin `refuse_claimed`);
`contract_milestone_board` with `done_milestone_run` (`MD`). Commands:

| Label | Argv | Expect | *cli* |
|---|---|---|---|
| `help` | `resume --help` | exit 0; says the recorded suite is used; mentions `--verify`; no `--engine`; no `--verify-from-env` | l. 9637, 9644, 16811 |
| `unknown-run` | `resume no-such-run --repo-dir <root>` | exit 3, `UnknownRunError` | l. 8418 |
| `done-card-run` | `resume D` | exit 3, `NotResumableError` (the escalated case of the same test is `contract_run`'s `no-verify-resume`) | l. 8431 |
| `repo-dir-missing` | `resume D --repo-dir <tmp>/missing` | exit 3, `RepoDirError`, `missing` | l. 8447 |
| `done-milestone-run` | `resume MD` | exit 3, `NotResumableError`; `observed.created` `[]` | l. 9888 |
| `canceled-run` | `resume C` | exit 3, `NotResumableError` naming `canceled` | l. 10898 |
| `claimed-by-live` | `resume K --verify <VERIFY>` while `L` holds s3 | exit 3, `ClaimedError`; then `L` released and finished | l. 11946 |
| `verify-env-bad` | `resume --verify-from-env D` with `AM_VERIFY_JSON` = `["SECRET", 1]` | exit 2, `SECRET` not echoed | l. 16760 |
| `isolation-*` | `resume D --isolation <v>` for `bwrap`, `unshare`, `auto`, `bogus` | exit 2 | l. 17485 |
| `timeout-bad-*` | `resume D --harness-timeout ...`, each of the test's values | exit 2, `--harness-timeout` | l. 17976 |
| `timeout-resolve-task-run` | `resume D --harness-timeout resolve=600` | exit 2, `--harness-timeout`, the task agent phases (refused before `D`'s status is judged) | l. 18394 |

`K` is left as it is at the end (started, dead lease); it is in the listing. A run left started is a fact of the
recording, not a failure.

**`contract_pause` and `contract_cancel`** (one shape, two scenarios, so each command's replay is its own). Setup:
`done_card_run(s1)` (`D`); `killed_card_run(s2)` (`K`); for `contract_cancel` also `canceled_card_run(s3)` (`C`) and
the resumed-then-canceled run described below. Commands for `<cmd>` in `pause`/`cancel`: `help`; `unknown-run`
(`UnknownRunError`; *cli* l. 10362); `done-run` = `<cmd> D` (`NotRunningError`, message `run <D> is done, not
started`; l. 10378); `dead-run` = `<cmd> K` (`DeadRunError`, message holds `held by pid <pid> on <host>, last
heartbeat <age>s ago` after masking, `am resume` and `am reset`; l. 10409 for pause, l. 15189 for cancel). `contract_cancel` adds
`canceled-pause` = `pause C` (`NotRunningError` naming `canceled`) and `canceled-resume` = `resume C`
(`NotResumableError`) (l. 11172), and `resumed-canceled-resume`: a held card run on `s4`, killed, resumed under a new
hold on s4's `implement`, `cancel` while held, release, the resume finished (exit 1 or what `am` prints, recorded),
then `resume` (exit 3, `NotResumableError`) (l. 11402). The `DeadRunError` "no lease" message (l. 10409's first parameter) and
`NotAcceptingError` (l. 10430, 10448) are not recorded (B12).

**`contract_reset`.** Setup: `done_card_run(s1)` (`D`); `held_card_run(s2)` (`L`); `killed_card_run(s3)` (`K`).
Commands: `help`; `unknown-run` (exit 3, `UnknownRunError`, created `[]`; l. 14781); `live-run` = `reset L` (exit 3,
`RunIsLiveError`, message names `am cancel`; masked by `run-is-live`; l. 14811), then `L` canceled, released and
finished (setup labels); `done-run` = `reset D` (exit 3, `NotResettableError`; l. 14840); `reset-dead` = `reset K` (ok,
`already_canceled` false); `reset-again` = `reset K` (ok, `already_canceled` true; pin `cli.py` l. 4426); 
`reset-then-resume` = `resume K` (exit 3, `NotResumableError` naming `canceled`; l. 15219).

### B11. `contract_backup`

Setup: none, then `done_card_run(s1)`. Commands: `help`; `no-database` = `backup --out <tmp>/b0.db` before any store
(exit 3, `BackupRefusedError`, `no_database`; created `[]`, and the data folder is not created; *bk* l. 79); then the
card run; `explicit` = `backup --out <tmp>/b1.db` (ok, `data.path` `<tmp>/b1.db`, `data.size_bytes` equal to the
file's size, recorded as `observed.size_matches`; *bk* l. 35); `exists` = the same again (exit 3, `target_exists`;
*bk* l. 63); `no-target-dir` = `--out <tmp>/missing/b.db` (exit 3, `no_target_dir`); `default` = `backup` (ok, path
`<data>/agent-manager/backups/am-<stamp>.db`, masked by `backup-stamp`; `observed.default_stamp_near` true; *bk*
l. 49); `pretty` = `backup --out <tmp>/b2.db --pretty` (ok; `observed.pretty.pretty` true; *bk* l. 90).

`size_bytes` is recorded raw. If the two passes differ only in `size_bytes`, add the field mask `backup-size` (the
integer value of a field named `size_bytes` → `<bytes>`, with its `MASKS` row, README row and `test_masking.py` rows);
`observed.size_matches` keeps the fact the mask hides. If they differ in anything else, find it; never widen.

### B12. `TEST_MAP.md`, `NOT_RECORDED.md`, `test_recordings.py`

**Map sections.** Three new sections after `## tests/e2e/test_store_contention.py`: `## tests/test_cli.py`,
`## tests/test_cli_read_only.py`, `## tests/test_cli_backup.py`, rows in file order, each matching `MAP_ROW`, the
"Proof" column a full sentence citing the labels below. The map's introduction gains one paragraph: the
`tests/test_cli.py` section lists only the command-contract subset (the rule of "What the map covers in *cli*"); its
other tests drive `am` in-process and are mapped by the milestone that carries the code they test (design l. 186-191).

**`tests/test_cli.py` rows** (108, file order; the line is the pin's, for the builder, not written in the map):

| Line | `am` test | Scenario | Labels / entry |
|---|---|---|---|
| 98 | `test_error_envelope_carries_the_exception_class_name_and_message` | `contract_run` | `unknown-card`: a refusal's envelope carries the exception's class name and its message |
| 2198 | `test_an_unknown_card_is_an_envelope_with_brds_own_message` | `contract_run` | `unknown-card` |
| 2211 | `test_a_parentless_card_is_refused_before_a_run_exists` | `contract_run` | `parentless` |
| 2223 | `test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory` | not recorded | `contract_in_process_fault` |
| 2245 | `test_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_run` | `repo-dir-missing` |
| 2267 | `test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback` | not recorded | `contract_non_uuid_card` |
| 2292 | `test_an_engine_error_escaping_the_walk_reaches_the_operator` | not recorded | `contract_in_process_fault` |
| 2503 | `test_run_without_branch_prefix_is_a_usage_error_not_an_envelope` | `contract_run` | `no-prefix` |
| 2934 | `test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories` | not recorded | `contract_story_cycle` |
| 2980 | `test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check` | not recorded | `contract_story_cycle` |
| 3041 | `test_an_unknown_milestone_is_an_envelope` | `contract_run` | `unknown-milestone` |
| 3050 | `test_a_milestone_dry_run_with_a_missing_repo_dir_is_an_envelope` | `contract_run` | `dry-run-missing-repo` |
| 3061 | `test_a_milestone_dry_run_outside_a_brd_project_is_a_board_error` | `contract_run` | `dry-run-no-board` |
| 3093 | `test_bad_run_targets_are_usage_errors_that_start_nothing` | `contract_run` | the `run-target-*` commands, one per argv of the test's table |
| 3482 | `test_bad_board_targets_are_usage_errors_that_start_nothing` | `contract_run` | the `board-target-*` commands, one per argv of the test's table |
| 4397 | `test_the_run_examples_and_help_show_the_board_mode` | `contract_run` | `help`: the board mode in the options and examples |
| 4582 | `test_status_for_an_unknown_run_id_is_an_envelope` | `contract_status` | `unknown-run` |
| 4599 | `test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope` | `contract_status` | `no-runs-latest` |
| 4840 | `test_status_error_paths_are_unchanged_and_close_the_snapshot` | not recorded | `contract_in_process_fault` |
| 5305 | `test_runs_before_without_limit_is_refused_before_the_database_is_opened` | `contract_runs` | `before-without-limit` |
| 5328 | `test_runs_limit_below_one_is_refused` | `contract_runs` | `limit-zero` |
| 5346 | `test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run` | `contract_runs` | `before-neither` |
| 5415 | `test_runs_before_a_run_on_a_repo_with_no_project_is_unknown` | `contract_runs` | `before-no-project` |
| 5826 | `test_a_missing_repo_dir_is_an_envelope_for_both_read_commands` | `contract_status` | `missing-repo-status` and `missing-repo-runs` |
| 5839 | `test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands` | `contract_status` | `file-repo-status` and `file-repo-runs` |
| 6062 | `test_events_unknown_run_refuses` | `contract_events` | `unknown-run` |
| 6079 | `test_events_rejects_limit_below_one_before_opening_the_db` | `contract_events` | `limit-zero` |
| 6091 | `test_events_rejects_negative_after_seq_before_opening_the_db` | `contract_events` | `after-seq-negative` |
| 6181 | `test_events_ignores_the_working_directory` | `contract_events` | `here`, `there` (another working directory, same stdout) and `repo-dir` (exit 2) |
| 6335 | `test_events_tail_and_before_seq_of_an_unknown_run_refuse` | `contract_events` | `tail-unknown` and `before-seq-unknown` |
| 6429 | `test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db` | `contract_events` | `tail-zero` and `before-seq-zero` |
| 6462 | `test_events_rejects_conflicting_paging_flags_before_opening_the_db` | `contract_events` | the `paging-*` commands, one per pair of the test's table |
| 6484 | `test_events_value_checks_come_before_combination_checks` | `contract_events` | `value-before-combination` |
| 6825 | `test_events_refuses_a_bad_form_before_opening_the_db` | `contract_events` | the `form-*` commands, one per form of the test's table |
| 7029 | `test_logs_for_an_unknown_run_is_an_envelope` | `contract_logs` | `unknown-run` |
| 7043 | `test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope` | `contract_logs` | `unknown-card` |
| 7058 | `test_logs_for_an_unknown_phase_or_attempt_is_an_envelope` | `contract_logs` | `unknown-phase` and `unknown-attempt` |
| 7076 | `test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_logs` | `repo-dir-missing` |
| 7219 | `test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope` | `contract_logs` | `step-no-attempt` |
| 7241 | `test_logs_for_a_deterministic_phase_names_the_attempts_it_has` | `contract_logs` | `step-names-attempts` |
| 8418 | `test_resume_of_an_unknown_run_is_an_envelope` | `contract_resume` | `unknown-run` |
| 8431 | `test_resume_of_a_run_with_nothing_in_flight_is_an_envelope` | `contract_resume` | `done-card-run` |
| 8447 | `test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_resume` | `repo-dir-missing` |
| 9298 | `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite` | not recorded | `contract_checkpoint_mismatch` |
| 9370 | `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged` | not recorded | `contract_checkpoint_mismatch` |
| 9537 | `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three` | not recorded | `contract_checkpoint_mismatch` |
| 9615 | `test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing` | `contract_run` | the `engine-flag-*` commands, on `run` and on `resume` |
| 9637 | `test_the_help_offers_no_engine_flag` | `contract_run` | `help`: no `--engine`; also `contract_resume`'s `help` |
| 9644 | `test_resume_help_says_the_recorded_suite_is_used` | `contract_resume` | `help`: the recorded suite is used |
| 9859 | `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing` | not recorded | `contract_checkpoint_mismatch` |
| 9888 | `test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing` | `contract_resume` | `done-milestone-run` |
| 10362 | `test_a_request_to_an_unknown_run_is_refused` | `contract_pause` | `unknown-run` |
| 10378 | `test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status` | `contract_pause` | `done-run`: `NotRunningError` naming `done` |
| 10409 | `test_a_request_to_a_started_run_with_no_live_lease_is_refused` | `contract_pause` | `dead-run`: a dead holder refused as `DeadRunError` naming its pid, host and heartbeat age; the planted no-lease row is not made by any command |
| 10430 | `test_a_request_to_a_run_whose_window_has_closed_is_refused` | not recorded | `contract_finishing_window` |
| 10448 | `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed` | not recorded | `contract_finishing_window` |
| 10898 | `test_resume_refuses_run_canceled_in_either_spelling` | `contract_resume` | `canceled-run`, the `canceled` spelling; the legacy `cancelled` spelling exists only as a row the `am` test plants, which no command writes |
| 10926 | `test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing` | `multi_claimed_card_refused` | `commands[2]`, `RunIsLiveError`, as card 03.0.2.6 recorded it |
| 11172 | `test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it` | `contract_cancel` | `canceled-pause` (`NotRunningError`) and `canceled-resume` (`NotResumableError`) |
| 11402 | `test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good` | `contract_cancel` | `resumed-canceled-resume`: a run resumed after a kill, canceled mid-phase, then refused |
| 11620 | `test_a_card_run_is_refused_while_another_live_run_claims_the_card` | `multi_claimed_card_refused` | `commands[1]`, `ClaimedError`, as card 03.0.2.6 recorded it |
| 11662 | `test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir` | not recorded | `contract_in_process_fault` |
| 11797 | `test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3` | not recorded | `contract_in_process_fault` |
| 11858 | `test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3` | `store_busy_exit_3` | `commands[0]`, `StoreBusyError` at exit 3, as card 03.0.2.6 recorded it, from a foreign lock rather than an injected one |
| 11946 | `test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing` | `contract_resume` | `claimed-by-live` |
| 12386 | `test_watch_refuses_a_negative_since` | `contract_watch` | `since-negative` |
| 12395 | `test_watch_unknown_run_refuses_and_creates_nothing` | `contract_watch` | `unknown-run`, and `observed.created` is `[]` |
| 12459 | `test_watch_path_like_run_ids_are_unknown_runs` | `contract_watch` | the `path-like-*` commands |
| 12590 | `test_watch_selector_refusals` | `contract_watch` | the `selector-*` commands, one per argv of the test's table |
| 12755 | `test_watch_follow_refusal_prints_envelope_and_no_stream` | `contract_watch` | `follow-unknown` and `follow-refused-*`: an envelope at exit 3 and no stream line |
| 13130 | `test_watch_follow_start_read_failure_is_an_envelope` | not recorded | `contract_in_process_fault` |
| 13235 | `test_watch_from_now_refused_with_since` | `contract_watch` | `from-now-since` |
| 13274 | `test_watch_from_now_keeps_existing_refusals_and_since_zero` | `contract_watch` | the `from-now-kept-*` commands, `since-zero` and `since-negative` |
| 13435 | `test_watch_since_seq_one_shot_resumes_after_gseq` | `feed_since_seq_resume` | as card 03.0.2.2 recorded it |
| 13481 | `test_watch_from_now_refused_with_since_seq` | `contract_watch` | `from-now-since-seq` |
| 13507 | `test_watch_since_seq_negative_refused` | `contract_watch` | the `since-seq-negative-*` commands (exit 3) and `since-seq-not-int` (exit 2) |
| 14334 | `test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing` | `contract_run` | `detach-dry-run` |
| 14537 | `test_the_detached_child_reports_a_handled_error_and_releases` | not recorded | `contract_in_process_fault` |
| 14781 | `test_reset_refuses_an_unknown_run_and_creates_no_run_directory` | `contract_reset` | `unknown-run`, and `observed.created` is `[]` |
| 14811 | `test_reset_refuses_a_run_whose_lease_is_live_and_points_at_am_cancel` | `contract_reset` | `live-run`: `RunIsLiveError` naming `am cancel` |
| 14840 | `test_reset_refuses_a_finished_run_and_writes_nothing` | `contract_reset` | `done-run` |
| 15074 | `test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check` | not recorded | `contract_in_process_fault` |
| 15114 | `test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done` | not recorded | `contract_in_process_fault` |
| 15189 | `test_a_cancel_of_a_dead_run_points_at_am_resume_and_am_reset` | `contract_cancel` | `dead-run`: `DeadRunError` naming `am resume` and `am reset` |
| 15219 | `test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing` | `contract_reset` | `reset-then-resume` |
| 15691 | `test_a_parentless_card_is_refused_the_same_with_or_without_detach` | `contract_run` | `parentless` and `parentless-detach` |
| 15709 | `test_a_claimed_card_is_refused_the_same_with_or_without_detach` | `contract_run` | `claimed` and `claimed-detach` |
| 15833 | `test_run_help_and_examples_document_detach` | `contract_run` | `help`: `--detach` documented |
| 16412 | `test_story_usage_errors_exit_2_and_dispatch_nothing` | `contract_run` | the `story-usage-*` commands, one per argv of the test's table |
| 16620 | `test_run_help_and_examples_document_the_story_option` | `contract_run` | `help`: `--story` documented |
| 16731 | `test_verify_from_env_with_the_variable_unset_is_a_usage_error` | `contract_run` | `verify-env-unset` |
| 16746 | `test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it` | `contract_run` | `verify-env-bad`: exit 2 and the value never in stdout or stderr |
| 16760 | `test_resume_verify_from_env_with_a_bad_value_is_a_usage_error` | `contract_resume` | `verify-env-bad` |
| 16774 | `test_verify_from_env_and_verify_together_are_a_usage_error` | `contract_run` | `verify-env-and-verify` |
| 16811 | `test_verify_from_env_is_hidden_from_help` | `contract_run` | `help`: no `--verify-from-env`; also `contract_resume`'s `help` |
| 17073 | `test_run_refuses_an_unknown_isolation_mode_as_a_usage_error` | `contract_run` | `isolation-unknown` |
| 17125 | `test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written` | not recorded | `contract_isolation_host` |
| 17361 | `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing` | not recorded | `contract_isolation_host` |
| 17485 | `test_resume_isolation_accepts_only_none` | `contract_resume` | the `isolation-*` commands |
| 17820 | `test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing` | `contract_run` | the `timeout-bad-*` commands |
| 17841 | `test_run_refuses_an_unknown_phase_and_lists_the_agent_phases` | `contract_run` | `timeout-unknown-phase` |
| 17872 | `test_a_milestone_run_lists_resolve_among_the_agent_phases` | `contract_run` | `timeout-milestone-resolve` |
| 17916 | `test_run_dry_run_still_refuses_a_malformed_harness_timeout` | `contract_run` | `timeout-dry-run` |
| 17928 | `test_a_bad_run_target_is_refused_before_the_harness_timeout` | `contract_run` | `timeout-after-target` |
| 17976 | `test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing` | `contract_resume` | the `timeout-bad-*` commands |
| 18394 | `test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing` | `contract_resume` | `timeout-resolve-task-run` |
| 18442 | `test_journal_check_with_any_arguments_is_no_such_command` | `contract_am` | the `journal-check-*` commands |
| 18459 | `test_help_lists_no_journal_check` | `contract_am` | `help`: no `journal-check` |

`multi_claimed_card_refused`, `store_busy_exit_3` and `feed_since_seq_resume` are earlier cards' recordings; a row
may cite them (the map test checks only that every named scenario is recorded).

**`tests/test_cli_read_only.py` rows** (all 32, file order):

| Line | `am` test | Scenario | Labels / entry |
|---|---|---|---|
| 83 | `test_runs_on_an_unknown_repo_is_empty_and_creates_nothing` | `contract_runs` | `empty-unknown` |
| 105 | `test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_status` | `unknown-repo-run` |
| 120 | `test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_status` | `unknown-repo-latest` |
| 148 | `test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing` | not recorded | `contract_private_schema` |
| 174 | `test_logs_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_logs` | the three `unknown-repo-*` |
| 186 | `test_watch_of_an_unknown_run_refuses_and_creates_nothing` | `contract_watch` | `unknown-run` |
| 193 | `test_watch_all_creates_nothing` | `contract_watch` | `all-before` |
| 200 | `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing` | `contract_run` | `dry-run-creates-nothing` |
| 227 | `test_readers_see_a_run_while_a_writer_holds_a_write_transaction` | `contract_status` | `under-lock` and `under-lock-runs` |
| 251 | `test_a_writer_still_creates_the_projection` | `contract_status` | `observed.store_created` |
| 262 | `test_project_run_hides_a_run_another_project_recorded_in_the_same_file` | `contract_status` | `other-repo-status` (the in-process `project_run` is private; its effect is this refusal) |
| 324 | `test_runs_and_status_of_one_repo_never_show_another_repos_run` | `contract_status` | `scoped-runs`, `scoped-status`, `dotted-runs` |
| 351 | `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written` | `contract_status` | the six `other-repo-*` (one map row per parameter, `[status]` ... `[pause]`) |
| 372 | `test_runs_all_projects_lists_every_repos_runs_and_writes_nothing` | `contract_runs` | `all-projects` |
| 389 | `test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist` | `contract_runs` | `all-projects-missing` |
| 401 | `test_runs_before_another_repos_run_is_unknown_unless_all_projects` | `contract_runs` | `before-other`, `before-other-all` |
| 423 | `test_runs_all_projects_with_no_database_is_empty_and_creates_nothing` | `contract_runs` | `all-projects-no-db` |
| 437 | `test_runs_on_a_newer_machine_database_is_a_store_schema_error` | not recorded | `contract_private_schema` |
| 477 | `test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing` | not recorded | `contract_legacy_store` |
| 496 | `test_export_refuses_an_unmigrated_machine_and_writes_nothing` | not recorded | `contract_not_carried` |
| 513 | `test_export_of_an_unknown_run_creates_nothing` | not recorded | `contract_not_carried` |
| 540 | `test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing` | `contract_status` | `machine-wide` |
| 563 | `test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it` | `contract_status` | `machine-wide-plain` |
| 578 | `test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing` | `contract_status` | `machine-wide-unknown` |
| 592 | `test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_events` | `unknown-run` |
| 608 | `test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing` | `contract_events` | the two `escalations-empty-*` |
| 634 | `test_status_run_without_repo_dir_refuses_an_unmigrated_machine` | not recorded | `contract_legacy_store` |
| 653 | `test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest` | `contract_status` | `cwd-latest` |
| 666 | `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped[a]` | `contract_status` | `relative-repo` and `relative-repo-other` |
| 666 | `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped[~/a]` | not recorded | `contract_home_repo_dir` |
| 689 | `test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error` | `contract_status` | `missing-repo-run` |
| 703 | `test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing` | not recorded | `contract_private_schema` |
| 729 | `test_status_of_an_unknown_run_without_repo_dir_honours_pretty` | `contract_status` | `machine-wide-pretty` |

Where a *ro* test is parametrized over argvs (l. 351), the map holds one row per parameter, written
`` `test_name[case]` `` as `MAP_ROW` accepts. The `unknown_repo` fixture's `fresh`/`populated` pair is not a command
parameter and gets one row. Elsewhere a parametrized test has one row whose proof cites its commands (B3).

**`tests/test_cli_backup.py` rows** (all 5): l. 35 `test_backup_prints_path_and_size_envelope` → `explicit`; l. 49
`test_backup_without_out_writes_the_stamped_default` → `default`; l. 63
`test_backup_over_an_existing_file_is_a_refusal_envelope_at_exit_3` → `exists`; l. 79
`test_backup_without_a_database_is_a_refusal_envelope_at_exit_3` → `no-database`; l. 90
`test_backup_pretty_indents_the_envelope` → `pretty`; all `contract_backup`.

**`NOT_RECORDED.md` entries** (each `## <name>` with its reason; each cited by every row that names it):

- `contract_in_process_fault`: the test injects a fault into `am`'s process (a `brd` that fails on its second call, an
  `EngineError` from inside the walk, a lease lost or a claim taken between two statements, a reset racing a holder, a
  failing read at a follow's start, a detached child's error) by replacing an `am` function; no command reaches that
  state but by a race. StoreBusy is the exception, recorded by `store_busy_exit_3`.
- `contract_checkpoint_mismatch`: the test plants a changed workflow digest in `am`'s private checkpoint rows; no
  command changes `am`'s workflow at the pinned commit (see also `resume_stale_checkpoint`).
- `contract_non_uuid_card`: the test makes the board answer with a card id that is not a UUID; `brd` only mints
  UUIDs, and `--card nope` is refused by `brd` first (`non-uuid-card`, `BoardError`).
- `contract_story_cycle`: the tests serve a cyclic tree or census in-process; `brd block` refuses to store a cycle
  (`CycleError`).
- `contract_home_repo_dir`: a `~/...` `--repo-dir` needs `am`'s `HOME` to hold the repository; the recorder never
  changes `HOME` (`uv`'s cache lives under it), and the sandbox is outside it.
- `contract_finishing_window`: `NotAcceptingError` needs a request in the few statements between a run closing its
  window and recording its end; by command that is a timing race (pin `cli.py` l. 4243-4247).
- `contract_private_schema`: the state is a hand-written `am.db` (a newer `user_version`, no `store_id`, a missing
  project row): writing it is writing `am`'s private schema.
- `contract_legacy_store`: an unmigrated machine is a planted legacy layout; legacy import and `am migrate` are not
  carried (design l. 44-46).
- `contract_not_carried`: `am export` is not carried (design l. 44-45).
- `contract_isolation_host`: whether `bwrap` or `unshare` can start depends on the host; the same scenario would
  record differently on another machine, so it is not a contract of `am`.

Each new entry also follows the fallback rule: any B4-B11 command that `am` does not answer as its `am` test asserts
is not bent; its rows become `not recorded`, citing a new entry `contract_<label>` that says what `am` printed.

**`test_recordings.py`.**

- `AM_TESTS` gains `tests/test_cli_read_only.py` (32 names) and `tests/test_cli_backup.py` (5), in file order; its
  docstring says cards 03.0.2.1 to 03.0.2.7.
- New `CONTRACT_TESTS = {"tests/test_cli.py": [<the 108 names of B12's table, in file order>]}`, docstring: the
  command-contract subset of a file whose other tests the engine milestones map. `test_the_map_has_a_row_for_every_am_test_in_its_order`
  checks `AM_TESTS | CONTRACT_TESTS` (the same exact-list assertion per file; nothing about `AM_TESTS` is loosened).
- `UNRECORDED` gains every `not recorded` row of the three sections, in map order, each with its entry name (none is
  `None`: no hygiene test is among them).
- In `test_every_test_left_unrecorded_has_a_reason_and_an_entry`, the last-but-one assertion compares
  `sorted(listed)` with `sorted(set(<non-None values>))`: an entry is now cited by several rows, which the old
  comparison (one entry per row) cannot express. Every other assertion is unchanged: each row still cites exactly its
  entry, every entry is still cited, and no entry names a scenario. Add a test that `NOT_RECORDED.md` has no
  duplicate `## ` heading, so the set comparison hides nothing.
- `RAW_VALUES` gains the dead-lease row (B2).

### B13. Registry and recording

`recorder.SCENARIOS` / `CHECKS` spread `contract_run`'s, then `contract_reads`'s, then `contract_control`'s, after
`store_contention`'s. The record command for this card:

```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder contract_am contract_run contract_status contract_runs contract_events contract_logs contract_watch contract_resume contract_pause contract_cancel contract_reset contract_backup
```

Each case is recorded twice and written only when the two masked passes are identical.

### B14. Errors

A scenario that departs from its check, a setup helper whose run does not end as it must, or a wait past its bound
raises `drive.RecordingError`; `sandbox.SandboxError` and `masking.MaskError` keep their meaning. Every child the
recorder starts (`am` through `uv`, the stand-in, `DbLock`) is stopped and reaped on failure; every hold is released.
`UNLIT_PIN_AM` missing fails recording with the recorder's existing message, never a skip.

## Tests

All new and changed tests are in the **scenario tier** (`tests/scenario/`): `xarch where` places them there; they
check the harness and the committed recordings without running `am`, so `uv run pytest tests/scenario -q` passes
without `am` and without skips. None belongs in a faster tier: every one of them reads scenario-tier support code.

`test_drive.py`:
- `am_environment` drops each name of `TERMINAL_VARIABLES` present in the sandbox env and sets each `TERMINAL_PINS`
  value; a `FAKE_CLAUDE_` switch and `AM_VERIFY_JSON` are accepted; any other switch name still raises.
- `run_am_with_stdout` and `run_am`'s `cwd`: a stand-in `uv` on a temp `PATH` (as the existing `run_am` tests do, if
  they do; else through `command_entry` and the argv builder only) shows the child ran in the given directory and the
  raw stdout is returned unchanged.

`test_masking.py`:
- a dead-lease `DeadRunError` message masks to `held by pid <pid> on <host>, last heartbeat <age>s ago` with its run
  id numbered; a `RunIsLiveError` and a `ClaimedError` message still mask by their own masks only; `held by pid x`
  is untouched.
- `.../backups/am-20261130T111236Z.db` becomes `.../backups/am-<stamp>.db`; `am-20261130T111236Z-72b33884` (a run id)
  is masked by `run-id`, not by `backup-stamp`; `xam-20261130T111236Z.db` is untouched.
- `MASKS` lists the new rows next to their neighbours; the README mask table names them (the existing test).

`test_contract_setup.py`: `data_tree` on a temp folder (absent, empty, nested); `by_label` finds a label and reports a
missing one as `label: <name> missing`; a scenario body whose `observed.labels` length differs from `commands`, or
repeats a label, fails the shared label check with a named message.

`test_contract_run.py`, `test_contract_reads.py`, `test_contract_control.py` (the families' checks on hand-built
values, as `test_multi_process.py` does):
- for each case, a hand-built passing value passes its check raw and after `masking.mask`;
- one parametrized row per label of B4-B11, each with an `id`, breaking exactly that label's clause (wrong exit code,
  wrong `error.type`, missing fragment, a non-empty `observed.created`, `observed.pretty` false, a help text holding a
  forbidden flag) and asserting the failure starts with `<label>:`;
- `CASES` names in order, `SCENARIOS` and `CHECKS` with the same keys.

`test_recorder.py`: the registry order test lists the three families last, in B13's order.

`test_recordings.py`: the existing parametrized tests pick up every new recording (well formed, canonical, no raw
varying value, registered, passing its check, mapped); the map tests check the three new sections and their
unrecorded rows; the new no-duplicate-heading test.

## README

`tests/scenario/README.md`:
- the module list names `contract_setup.py`, `contract_run.py`, `contract_reads.py`, `contract_control.py`;
- `drive.py`'s line names `run_am_with_stdout`, the pinned terminal variables and `AM_VERIFY_JSON`;
- Masking: rows for `dead-lease`, `backup-stamp` (and `backup-size` if B11 added it), each with its reason;
- the Families table gains three rows (boards, cases, `observed` keys: `labels`, `created`, `pretty`,
  `store_created`, `size_matches`, `default_stamp_near`);
- a "Help and usage text" paragraph: help and usage errors are recorded as printed, Rich-rendered at 100 columns
  with no colour; `as_unlit` renames `am` to `unlit` but cannot re-wrap a boxed panel, so the replay (milestones 2 and
  5) compares help text after normalising the box and the padding, not before — that normalisation is the replay's,
  not this card's;
- the two corrections of the Intent (exit 2; a missing `--verify` escalates), stated as facts of `am`;
- "The test map": card 03.0.2.7 added `tests/test_cli.py` (its contract subset, and why), `test_cli_read_only.py`
  and `test_cli_backup.py`.

## Out of scope

- The 540 *cli* tests outside the contract subset: milestones 1 to 5 map them (design l. 186-191).
- `export`, `migrate`, legacy import (design l. 44-46; card); the paid harness (design l. 210).
- Seam recordings (design l. 193-199); the replay against `unlit` and its help-text normalisation; engine code under
  `unlit/`.
- Changes to the stand-in, the recording format, any existing mask or recording, or any earlier family.
- Exercising `am`'s refusals through private tables or by replacing `am` functions (B12's entries).

## Verification before finishing

- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`: all clean.
- `uv run pytest tests/scenario -q`: passes without `am`, no skips.
- The record command of B13, then `uv run pytest tests/scenario -q` again.
- The commit message names what was recorded, against `am` at `74cc2a0`, and every `NOT_RECORDED.md` entry added.

## Notes for the planner

- Tasks: (1) B1 and B2 with their tests (no `am`); (2) `contract_setup.py` and its tests; (3) `contract_run.py`
  (`contract_am`, `contract_run`) with checks and tests; (4) `contract_reads.py` with checks and tests; (5)
  `contract_control.py` with checks and tests; (6) registry, map, `NOT_RECORDED.md`, `test_recordings.py`, README,
  then recording all twelve. (1)-(5) need no `am` for their tests; each scenario function is written in its task and
  exercised in (6).
- The fragments and table argvs come from the pin's tests, read at the lines given; copy the argv tables into the
  case modules as constants with a docstring naming the `am` test.
- Reuse, do not copy: `card_args`, `error_message` (`multi_process`); `DbLock`, `store_path` (`store_contention`);
  `Holds`, `start_am`, `finish_am`, `kill_am`, `stop_group`, `run_am`, `refused_as`, `answered_ok`, `data_of`,
  `milestone_args`, `wait_until` (`drive`); `sides`, `recorded_runs`, `checked` (`milestone_run`; not `listed_run`, B3).
- Record the cheap scenarios first (`contract_am`, `contract_run`'s usage part); `contract_cancel` and
  `contract_resume` are the slowest (several held and killed runs).
- If a recording differs between passes, find the one value that varies and read it more narrowly; never widen a
  mask. If `am` answers differently from the `am` test, list the case (B12's fallback) rather than bend the check.
