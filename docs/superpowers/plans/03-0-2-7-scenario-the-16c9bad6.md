<!-- The spec this plan implements, prepended verbatim. The plan starts at the next horizontal rule. -->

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

---

# 03.0.2.7 scenario: the contract of each kept command Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record, for each of `am`'s eleven kept commands plus `am` itself, what a person at the command line sees
when they ask for help, misuse the command, or ask for something `am` refuses, as twelve `contract_*` scenarios
checked without `am`, and map the 108 command-contract tests of the pin's `tests/test_cli.py` and every test of
`tests/test_cli_read_only.py` and `tests/test_cli_backup.py` to them.

**Architecture:** Everything lives in `tests/scenario/`. `drive.py` pins the terminal for `am` (so Rich renders help
the same everywhere), lets a scenario set `AM_VERIFY_JSON`, and gains `cwd=` and `run_am_with_stdout`. `masking.py`
gains two narrow masks (`dead-lease`, `backup-stamp`). A new `contract_setup.py` holds what the three family modules
share: the board, the setup runs (done, held, killed, canceled, a done milestone), a second repository and the other
folders a command names, `data_tree` (what a command created), a labelled command `Log`, and a data-driven `Expect`
(help / usage / refusal / answered) that each family's check holds each labelled command to. `contract_run.py`,
`contract_reads.py` and `contract_control.py` each hold their cases (`MilestoneCase` rows), argv tables copied from
the pin's tests, an `EXPECTS` mapping per case, and a scenario function per case. Task 6 registers them, writes the
map, `NOT_RECORDED.md`, `test_recordings.py` and README rows, and records all twelve.

**Tech Stack:** Python 3 stdlib (`subprocess`, `json`, `re`, `dataclasses`, `datetime`), pytest, `uv`, `git`, `brd`,
the pinned `am` at `74cc2a0` (only for recording), `xarch`, `ruff`.

**Spec:** `docs/superpowers/specs/03-0-2-7-scenario-the-16c9bad6.md` (prepended above, verbatim).

## Global Constraints

- No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as
  `uv run --project <UNLIT_PIN_AM> am ...`.
- Everything under `tests/scenario/`; `uv run pytest tests/scenario -q` passes without `am` and without skips.
- Run `uv run xarch where tests/scenario/<file>` before creating each new file (expected: `support, scenario tier` for
  a module, `test` for a `test_*.py`).
- No `#` comments in Python; docstrings state the contract only.
- Never loosen the profile, a guard (`tests/architecture/test_rules.py`) or a gate; never skip or xfail a test.
- Masks are named and narrow; an existing mask is never widened; never mask ANSI escapes (fix `TERMINAL_PINS` instead).
- No existing recording is re-recorded; `fake_claude.py`, `sandbox.py`, `recording.py`, `lanes.py` and every existing
  family module do not change.
- Usage errors are exit 2 with text on stderr and no envelope; refusals are exit 3 with `{"ok": false, "error": {"type",
  "message"}}`.
- Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started (or the stand-in pid a hold file
  names), and recorded.
- Stop a stuck command with `timeout`, e.g. `timeout 900 uv run pytest tests/scenario -q`.
- If a family module passes ~800 lines, split it by command (e.g. `contract_watch.py`), moving its tests with it; no
  name in `SCENARIOS` changes.
- Record with exactly: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder contract_am contract_run contract_status contract_runs contract_events contract_logs contract_watch contract_resume contract_pause contract_cancel contract_reset contract_backup`
- If `am` answers a command differently from what its `am` test asserts, do not bend the `Expect`: drop the command,
  mark its map rows `not recorded`, and add a `NOT_RECORDED.md` entry `contract_<label>` saying what `am` printed.
- Before finishing: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all clean; the commit
  message names what was recorded, against `am` at `74cc2a0`, and every `NOT_RECORDED.md` entry added.

## Deviations from the spec's wording, decided here

- **`by_label`** returns the entry or `None`; the "`label: <name> missing`" failure is written by `expect_failures`
  (and the other label-reading clauses) when `by_label` gives `None`. Nothing raises.
- **`data_tree`** lists paths relative to `XDG_DATA_HOME` (so `agent-manager` itself and `agent-manager/am.db`, as B5's
  `observed.store_created` names it). A command that creates the `agent-manager` folder therefore shows a non-empty
  `created`, which is what B11's "the data folder is not created" needs.
- **Fragments that name a run or a card** are written `{R}`, `{B}`, `{D}`, `{s2}`... in an `Expect` and filled at check
  time from `value["cards"]` and `observed.run_names` (a name-to-run-id map every scenario keeps). Masking replaces
  each id with the same placeholder everywhere, so a check passes raw and masked alike.
- **`contract_milestone_board`** adds a second milestone tree (`MM` > `MS` > `ms1`) to the sandbox's one board: a
  repository holds one `brd` board, and B10 needs only that the milestone has one story and one subtask.
- **`done_card_run`** requires `data.status == "done"` (what a card run's envelope says, as `one_card_run` checks), not a
  `done` key.
- **`help` of each read and control command** (B5-B11 tables say only "exit 0") is checked as a help clause with the
  fragment `--help` and nothing else; `contract_run`'s and `contract_resume`'s `help` carry the fragments their rows name.
- **Per-label failure tests** are generated from each case's `EXPECTS` (one `pytest.param` per label, `id` the label),
  each breaking that label's exit code; separate rows break the non-`Expect` clauses (`created`, `pretty`, a forbidden
  help flag, `store_created`, `size_matches`, `default_stamp_near`, the `no-verify` data, the `here`/`there` equality).
- **`contract_board(sandbox)` and `contract_milestone_board(sandbox)`** are written `add_cards(sandbox, CONTRACT_BOARD)`
  and `add_cards(sandbox, MILESTONE_BOARD)`: one builder and three row tables, since a function that only forwards is
  a `--strict` weak finding. The second repository's board is `SECOND_BOARD` (`M2` > `S2` > `t1`).
- **Run names.** `contract_run`'s held run is `L` and its escalated run `N`; `contract_resume`'s runs are `D`, `C`, `K`,
  `MD`, `L`; `contract_cancel` adds `C` and `Q` (the run resumed, then canceled mid-phase); `contract_reset` has `D`, `K`,
  `L`. Setup commands are kept as `setup-<name>` (`setup-C-cancel`, `setup-C-finish`, `setup-L-finish`, ...); only
  `setup-L-cancel` (reset) and `setup-Q-cancel` (cancel) carry an `Expect` (`answered()`), since the scenario relies on
  them; the others are facts of the recording.
- **`contract_reset`'s order.** Its probed `unknown-run` and `done-run` run before L is held, and `live-run` after: a
  probe while a run is live could see that run's own files appear. The labels and their clauses are B10's.
- **`contract_resume`'s `done-card-run`** checks the fragments `no work in flight` and `done` (what `am`'s test checks:
  the status in the message); `canceled-run` checks `was canceled`; `done-milestone-run` checks
  `finished; start new work with am run --milestone`, all copied from the pin.
- **`dead-run`** (pause and cancel) checks the fragments `its lease is held by pid` and `` `am resume {K}` picks it up,
  or `am reset {K}` closes it ``, plus one clause that the message holds the holder raw (`masking.DEAD_LEASE`) or masked
  (`DEAD_LEASE_PLACEHOLDER`).
- **A hand-built passing value** is made by `contract_setup.example_entry(argv, expect, names)`, which builds a command
  entry that meets `expect`; each family's test builds its value from its `EXPECTS` with it, so no test repeats the
  table.

## Review Focus

1. **Help text that wraps a flag across a panel line, or carries Rich's `│` box and padding**: a fragment such as
   `--verify-from-env` must be found (or found absent) on the flattened text, never split by a line break. Test of
   `flatten` and of a help clause on a boxed, wrapped text in Task 2.
2. **A held setup run whose hold or listing never comes** (a broken pin, a stale `.held` marker from an earlier hold of
   the same pair): the helper must clear both markers before starting, fail within its bound with `RecordingError`, and
   leave no child or held stand-in behind. Test of `clear_marks` in Task 2; the cleanup path is `held_card_run`'s
   `except` block, read in review.
3. **The same run id or card id inside a refusal message, raw and masked**: a check must pass on the raw body and on
   `mask(body)`, so fragments must be filled from the body's own names, not literal ids. Each family test runs its
   passing value raw and masked (Tasks 3-5).
4. **A dead-lease message whose host has dots or dashes, next to a `ClaimedError` or `RunIsLiveError` holder in the same
   body**: each masked by its own mask only; `held by pid x` untouched. Tests in Task 1.
5. **A backup stamp next to a run id that starts with the same digits**: `am-<stamp>.db` masks only the whole
   `am-…Z.db` token; `20261130T111236Z-72b33884` stays a `run-id`; `xam-….db` stays raw. Tests in Task 1.

---

### Task 1: Driving changes (B1) and the `dead-lease` and `backup-stamp` masks (B2)

**Files:**
- Modify: `tests/scenario/drive.py` (constants near the top; `am_environment`; `run_am`; new `run_am_with_stdout`)
- Modify: `tests/scenario/masking.py` (`MASKS`, pattern constants, `_stages`, `_without_holders`)
- Modify: `tests/scenario/README.md` (the Masking table)
- Test: `tests/scenario/test_drive.py`, `tests/scenario/test_masking.py`, `tests/scenario/test_recordings.py` (`RAW_VALUES`)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `drive.TERMINAL_VARIABLES: tuple[str, ...]`, `drive.TERMINAL_PINS: tuple[tuple[str, str], ...]`,
    `drive.VERIFY_VARIABLE = "AM_VERIFY_JSON"`.
  - `drive.run_am(sandbox, pin, *args, switches=None, cwd: Path | None = None, timeout=AM_TIMEOUT) -> dict`.
  - `drive.run_am_with_stdout(sandbox, pin, *args, switches=None, cwd: Path | None = None, timeout=AM_TIMEOUT) -> tuple[dict, str]`.
  - `masking.DEAD_LEASE`, `masking.DEAD_LEASE_PLACEHOLDER = "held by pid <pid> on <host>, last heartbeat <age>s ago"`,
    `masking.BACKUP_STAMP`, `masking.BACKUP_STAMP_PLACEHOLDER = "am-<stamp>.db"`.

- [ ] **Step 1: Write the failing drive tests**

In `tests/scenario/test_drive.py`, add `TERMINAL_PINS`, `TERMINAL_VARIABLES`, `VERIFY_VARIABLE` and
`run_am_with_stdout` to the `from tests.scenario.drive import (...)` list where ruff's isort puts them: the three
constants first, before `Follower`, and `run_am_with_stdout` right after `run_am` (`uv run ruff check --fix` sorts it
if in doubt). Then append:

```python
def test_am_environment_drops_what_changes_the_terminal_and_pins_it(tmp_path, monkeypatch):
    for name in TERMINAL_VARIABLES:
        monkeypatch.setenv(name, "inherited")
    sandbox = build_sandbox(tmp_path / "sandbox")

    env = am_environment(sandbox)

    pinned = dict(TERMINAL_PINS)
    assert {name: env[name] for name in pinned} == {"COLUMNS": "100", "NO_COLOR": "1", "TERM": "dumb", "PYTHONIOENCODING": "utf-8"}
    assert [name for name in TERMINAL_VARIABLES if name in env and name not in pinned] == []


def test_the_verify_variable_and_the_stand_in_s_switches_reach_am(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    env = am_environment(sandbox, {VERIFY_VARIABLE: '["a"]', "FAKE_CLAUDE_HOLD_DIR": "/x"})

    assert (VERIFY_VARIABLE, env["AM_VERIFY_JSON"], env["FAKE_CLAUDE_HOLD_DIR"]) == ("AM_VERIFY_JSON", '["a"]', "/x")


@pytest.mark.parametrize("name", ["AM_OTHER", "AM_VERIFY_JSONX", "COLUMNS"])
def test_any_other_variable_is_still_refused(tmp_path, name):
    sandbox = build_sandbox(tmp_path / "sandbox")

    with pytest.raises(RecordingError, match=f"{name} is not a switch of the stand-in; only FAKE_CLAUDE_\\* may be set for am"):
        am_environment(sandbox, {name: "1"})


def test_run_am_runs_in_the_given_folder_and_run_am_with_stdout_keeps_the_raw_stdout(tmp_path):
    script = 'print(json.dumps({"ok": True, "data": {"cwd": os.getcwd()}}, indent=2, sort_keys=True))'
    sandbox = _with_uv(tmp_path, script)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    pin = Pin(tmp_path / "pin", FAKE_PIN_COMMIT)

    default = run_am(sandbox, pin, "runs")
    moved = run_am(sandbox, pin, "runs", cwd=elsewhere)
    entry, stdout = run_am_with_stdout(sandbox, pin, "runs", "--pretty", cwd=elsewhere)

    assert ok_data(default) == {"cwd": str(sandbox.root.resolve())}
    assert ok_data(moved) == {"cwd": str(elsewhere.resolve())}
    assert entry["argv"] == ["runs", "--pretty"]
    assert stdout == json.dumps({"ok": True, "data": {"cwd": str(elsewhere.resolve())}}, indent=2, sort_keys=True) + "\n"


def test_run_am_with_stdout_past_its_timeout_is_refused(tmp_path):
    sandbox = _with_uv(tmp_path, "time.sleep(60)")

    with pytest.raises(RecordingError, match="am runs did not finish within 0.5 seconds"):
        run_am_with_stdout(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "runs", timeout=0.5)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_drive.py -q`
Expected: collection error, `ImportError: cannot import name 'TERMINAL_PINS' from 'tests.scenario.drive'`.

- [ ] **Step 3: Implement the driving changes**

In `tests/scenario/drive.py`, after the `AM_VARIABLE_PREFIX` constant and its docstring, add:

```python
VERIFY_VARIABLE = "AM_VERIFY_JSON"
"""The one `AM_` variable a scenario may set for `am`: the JSON list of verification commands `--verify-from-env`
reads."""

TERMINAL_VARIABLES = (
    "FORCE_COLOR",
    "PY_COLORS",
    "CLICOLOR_FORCE",
    "GITHUB_ACTIONS",
    "TERMINAL_WIDTH",
    "LINES",
    "COLUMNS",
    "_TYPER_FORCE_DISABLE_TERMINAL",
    "TERM",
)
"""Inherited variables that change how Typer and Rich render help and usage text; none reaches `am` as inherited."""

TERMINAL_PINS = (("COLUMNS", "100"), ("NO_COLOR", "1"), ("TERM", "dumb"), ("PYTHONIOENCODING", "utf-8"))
"""Set for `am`: help and usage text rendered 100 columns wide, with no colour, the same on every machine."""
```

Replace `am_environment` with:

```python
def am_environment(sandbox: Sandbox, switches: Mapping[str, str] | None = None) -> dict[str, str]:
    """The sandbox's environment without `VIRTUAL_ENV`, every `AM_` variable and every name of `TERMINAL_VARIABLES`,
    with `UV_SETTINGS`, `TERMINAL_PINS` and `switches` set.

    Every name in `switches` must start with `FAKE_CLAUDE_` or be `VERIFY_VARIABLE`; any other raises `RecordingError`
    naming it.
    """
    env = {
        name: value
        for name, value in sandbox.env.items()
        if name != "VIRTUAL_ENV" and not name.startswith(AM_VARIABLE_PREFIX) and name not in TERMINAL_VARIABLES
    }
    env.update(UV_SETTINGS)
    env.update(TERMINAL_PINS)
    for name, value in (switches or {}).items():
        if not name.startswith(STAND_IN_SWITCH_PREFIX) and name != VERIFY_VARIABLE:
            raise RecordingError(f"{name} is not a switch of the stand-in; only {STAND_IN_SWITCH_PREFIX}* may be set for am")
        env[name] = value
    return env
```

Replace `run_am` with a private runner and the two public functions:

```python
def _completed(
    sandbox: Sandbox, pin: Pin, args: Sequence[str], switches: Mapping[str, str] | None, cwd: Path | None, timeout: float
) -> subprocess.CompletedProcess[str]:
    env = am_environment(sandbox, switches)
    try:
        return subprocess.run(
            _am_argv(pin, env, args),
            cwd=sandbox.root if cwd is None else cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise RecordingError(f"am {' '.join(args)} did not finish within {timeout} seconds") from error


def run_am(
    sandbox: Sandbox,
    pin: Pin,
    *args: str,
    switches: Mapping[str, str] | None = None,
    cwd: Path | None = None,
    timeout: float = AM_TIMEOUT,
) -> dict:
    """Run `uv run --project <pin> am <args>` in `cwd` (the sandbox's repository when None) and return its command entry.

    `switches` are the variables a scenario adds for this one command (see `am_environment`). The exit code is
    recorded, not judged. A missing `uv` or a timeout raises `RecordingError`.
    """
    completed = _completed(sandbox, pin, args, switches, cwd, timeout)
    return command_entry(args, completed.returncode, completed.stdout, completed.stderr)


def run_am_with_stdout(
    sandbox: Sandbox,
    pin: Pin,
    *args: str,
    switches: Mapping[str, str] | None = None,
    cwd: Path | None = None,
    timeout: float = AM_TIMEOUT,
) -> tuple[dict, str]:
    """`run_am`'s command entry and the raw stdout it was made from, for a check of how `am` laid the text out."""
    completed = _completed(sandbox, pin, args, switches, cwd, timeout)
    return command_entry(args, completed.returncode, completed.stdout, completed.stderr), completed.stdout
```

Update the module docstring's last sentence from "the only variables a scenario may add are the stand-in's switches."
to "the only variables a scenario may add are the stand-in's switches and `AM_VERIFY_JSON`; the terminal is pinned
(`TERMINAL_PINS`) so help text renders alike everywhere."

- [ ] **Step 4: Run the drive tests**

Run: `uv run pytest tests/scenario/test_drive.py -q`
Expected: PASS (every test, old and new).

- [ ] **Step 5: Write the failing masking tests**

In `tests/scenario/test_masking.py`, replace the import line
`from tests.scenario.masking import CLAIM_HOLDER, MASKS, MaskError, as_unlit, mask` with
`from tests.scenario.masking import BACKUP_STAMP, CLAIM_HOLDER, DEAD_LEASE, MASKS, MaskError, as_unlit, mask`. In `test_the_readme_lists_every_mask`, change the expected list to:

```python
    assert [m.name for m in MASKS] == [
        "heartbeat",
        "claim-holder",
        "run-is-live",
        "dead-lease",
        "lane-time",
        "temp-root",
        "board-file",
        "backup-stamp",
        "run-id",
        "uuid",
        "uuid-short",
        "time",
        "sha",
        "hex32",
        "pid",
        "host",
        "duration",
        "limit-reset-day",
        "limit-reset-clock",
        "limit-away",
        "harness-killed",
        "store-busy-elapsed",
        "control-claims",
    ]
```

Append:

```python
def test_dead_lease_masks_the_holder_a_dead_run_error_names():
    run_id = "20261130T115805Z-bb1aa3cb"
    message = (
        f"run {run_id} is not running: its lease is held by pid 41234 on build-01.example-net, last heartbeat 12s ago;"
        f" `am resume {run_id}` picks it up, or `am reset {run_id}` closes it"
    )

    masked = mask({"message": message}, ROOT)

    assert masked == {
        "message": (
            "run <run:1> is not running: its lease is held by pid <pid> on <host>, last heartbeat <age>s ago;"
            " `am resume <run:1>` picks it up, or `am reset <run:1>` closes it"
        )
    }


def test_each_holder_is_masked_by_its_own_mask_only():
    claimed = "card x is being driven by run r (pid 41234 on h-1, heartbeat 3.5s ago); wait for it"
    live = "run r is still running in pid 41234 on h-1 (heartbeat 3s ago); wait for it"
    dead = "its lease is held by pid 41234 on h-1, last heartbeat 7s ago;"

    masked = mask({"claimed": claimed, "live": live, "dead": dead, "other": "held by pid x on h-1"}, ROOT)

    assert masked == {
        "claimed": "card x is being driven by run r (pid <pid> on <host>, heartbeat <age>s ago); wait for it",
        "live": "run r is still running in pid <pid> on <host> (heartbeat <age>s ago); wait for it",
        "dead": "its lease is held by pid <pid> on <host>, last heartbeat <age>s ago;",
        "other": "held by pid x on h-1",
    }
    assert DEAD_LEASE.search(claimed) is None
    assert DEAD_LEASE.search(live) is None


@pytest.mark.parametrize(
    "raw, expected",
    [
        pytest.param(
            f"{ROOT}/sandbox/data/agent-manager/backups/am-20261130T111236Z.db",
            "<tmp>/sandbox/data/agent-manager/backups/am-<stamp>.db",
            id="the default backup path",
        ),
        pytest.param("am-20261130T111236Z-72b33884", "am-<run:1>", id="a run id is the run-id mask's"),
        pytest.param("xam-20261130T111236Z.db", "xam-20261130T111236Z.db", id="not a whole token"),
    ],
)
def test_backup_stamp_masks_only_the_default_backup_file_s_stamp(raw, expected):
    assert mask({"path": raw}, ROOT) == {"path": expected}
    assert (BACKUP_STAMP.search(raw) is not None) == raw.endswith("/am-20261130T111236Z.db")
```

In `tests/scenario/test_recordings.py`, append to `RAW_VALUES`, after the `("a live run's raw pid", ...)` row:

```python
    ("a dead lease's raw pid", re.compile(r"held by pid \d+ on ")),
```

- [ ] **Step 6: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_masking.py -q`
Expected: collection error, `ImportError: cannot import name 'BACKUP_STAMP'`.

- [ ] **Step 7: Implement the two masks**

In `tests/scenario/masking.py`, in `MASKS`, insert after the `run-is-live` row:

```python
    Mask(
        "dead-lease",
        "held by pid <pid> on <host>, last heartbeat <age>s ago",
        "the holder's pid, host and heartbeat age a DeadRunError message names for a dead lease, inside any string value",
    ),
```

and after the `board-file` row:

```python
    Mask("backup-stamp", "am-<stamp>.db", "the stamp of am's default backup file, am- 8 digits T 6 digits Z .db, as a whole token"),
```

After `RUN_IS_LIVE_PLACEHOLDER` and its docstring, add:

```python
DEAD_LEASE = re.compile(r"held by pid \d+ on [^\s,]+, last heartbeat \d+s ago")
"""The holder `am` names in a `DeadRunError` message for a dead lease (pin `cli.py` l. 4235-4240; the age is whole
seconds, `_heartbeat_age`)."""

DEAD_LEASE_PLACEHOLDER = "held by pid <pid> on <host>, last heartbeat <age>s ago"
"""What `DEAD_LEASE` is replaced by."""

BACKUP_STAMP = _token(r"am-\d{8}T\d{6}Z\.db")
"""The file name of `am backup`'s default target (pin `paths.default_backup_path`): `am-` and a UTC stamp."""

BACKUP_STAMP_PLACEHOLDER = "am-<stamp>.db"
"""What `BACKUP_STAMP` is replaced by."""
```

In `_stages`, after `learn(_numbered(BOARD_FILE, texts, "board"))`, add:

```python
    learn(lambda text: BACKUP_STAMP.sub(BACKUP_STAMP_PLACEHOLDER, text))
```

Replace `_without_holders`'s string branch with:

```python
    if isinstance(value, str):
        held = CLAIM_HOLDER.sub(CLAIM_HOLDER_PLACEHOLDER, value)
        return DEAD_LEASE.sub(DEAD_LEASE_PLACEHOLDER, RUN_IS_LIVE.sub(RUN_IS_LIVE_PLACEHOLDER, held))
```

In `tests/scenario/README.md`'s Masking table, insert after the `run-is-live` row:

```markdown
| `dead-lease` | inside any string value, the holder a `DeadRunError` message names for a dead lease, `held by pid <digits> on <host>, last heartbeat <digits>s ago`: `<host>` has no `,` or whitespace. Neither `claim-holder` nor `run-is-live` matches that text, and neither is widened | `held by pid <pid> on <host>, last heartbeat <age>s ago` |
```

and after the `board-file` row:

```markdown
| `backup-stamp` | the file name of `am backup`'s default target, `am-\d{8}T\d{6}Z.db`, as a whole token: the stamp is neither a run id (no `-8hex`) nor an ISO time. `contract_backup` keeps `observed.default_stamp_near`, that the raw stamp lay between the times read just before and just after the command | `am-<stamp>.db` |
```

- [ ] **Step 8: Run the masking and recordings tests**

Run: `uv run pytest tests/scenario/test_masking.py tests/scenario/test_recordings.py -q`
Expected: PASS. (No committed recording holds `held by pid <digits> on `; if `test_each_recording_holds_no_raw_varying_value`
fails on one, stop: an existing recording would have to be re-recorded, which this card must not do — report it.)

- [ ] **Step 9: Lint and architecture**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 10: Commit**

```bash
git add tests/scenario/drive.py tests/scenario/masking.py tests/scenario/README.md tests/scenario/test_drive.py tests/scenario/test_masking.py tests/scenario/test_recordings.py
git commit -m "test: pin am's terminal, AM_VERIFY_JSON and cwd for run_am; the dead-lease and backup-stamp masks"
```

### Task 2: `contract_setup.py`: what the contract families share (B3)

**Files:**
- Create: `tests/scenario/contract_setup.py`
- Test: `tests/scenario/test_contract_setup.py`

**Interfaces:**
- Consumes: `drive.run_am(..., cwd=)`, `drive.run_am_with_stdout` (Task 1); `drive.Holds`, `start_am`, `finish_am`,
  `kill_am`, `stop_group`, `wait_until`, `milestone_args`, `answered_ok`, `refused_as`, `data_of`, `printed`,
  `RecordingError`, `VERIFY`; `fake_claude.HOLD_SUFFIX`, `RELEASE_SUFFIX`, `short_id`; `detached_run.HELD`, `clause`;
  `milestone_run.run_id_of`; `multi_process.card_args`, `error_message`; `sandbox.Sandbox`, `add_card`, `brd`, `git`.
- Produces (every later task uses these exact names):
  - Constants: `CONTRACT_PREFIX = "c1"`, `RESUME_PREFIX = "c2"`, `DATA_FOLDER = "agent-manager"`, `BOX = "│"`,
    `USAGE_HEAD = "Usage: am"`, `HELP = "help"`, `USAGE = "usage"`, `REFUSAL = "refusal"`, `ANSWERED = "answered"`,
    `CONTRACT_BOARD`, `MILESTONE_BOARD`, `SECOND_BOARD` (rows `(name, title, parent name or None)`),
    `TASK_AGENT_PHASES`, `MILESTONE_AGENT_PHASES` (tuples of phase names), `BLANK` (an empty command entry).
  - `add_cards(sandbox, rows) -> dict[str, str]`
  - `second_repo(sandbox, base: Path) -> Sandbox`, `plain_dir(base) -> Path`, `git_only_dir(sandbox, base) -> Path`,
    `missing_dir(base) -> Path`, `repo_file(base) -> Path`
  - `data_tree(sandbox) -> list[str]`
  - `listed_run_ids(sandbox, pin) -> list[str]`, `one_new_run(sandbox, pin, before: Sequence[str]) -> str | None`
  - `clear_marks(holds: Holds, card: str, phase: str = HELD) -> None`, `stopped(process) -> None`
  - `contract_card_args(sandbox, card) -> tuple[str, ...]`, `resume_argv(sandbox, run_id) -> tuple[str, ...]`
  - `hold_while(sandbox, pin, card, *args) -> tuple[subprocess.Popen, Holds]`
  - `done_card_run(sandbox, pin, card) -> tuple[dict, str]`, `held_card_run(sandbox, pin, card) -> tuple[subprocess.Popen, Holds, str]`,
    `killed_card_run(sandbox, pin, card) -> tuple[dict, str]`, `canceled_card_run(sandbox, pin, card) -> tuple[list[dict], str]`,
    `done_milestone_run(sandbox, pin, milestone) -> tuple[dict, str]`
  - `Expect(kind, exit_code, error_type=None, fragments=(), absent=())` and its builders `help_text(*fragments, absent=())`,
    `usage(*fragments, absent=())`, `refusal(error_type, *fragments, exit_code=3)`, `answered(exit_code=0)`
  - `Row(label, argv, expect, switches=(), cwd=None, probe=False, pretty=False)`; `expects_of(rows) -> dict[str, Expect]`,
    `probed(rows) -> list[str]`, `prettied(rows) -> list[str]`; `Log.row(row, names, sandbox=None) -> dict`
  - `numbered(label, items) -> list[tuple[str, object]]`, `flatten(text) -> str`, `filled(fragment, names) -> str`
  - `names_of(value) -> dict[str, str]`, `by_label(value, label) -> dict | None`, `entry_of(value, label) -> dict`
  - `meets(entry, expect, names) -> bool`, `described(expect) -> str`
  - `labels_failures(value)`, `expect_failures(value, label, expect)`, `created_failures(value, labels)`,
    `pretty_failures(value, labels)`, `contract_failures(value, expects, created=(), pretty=())` — each `-> list[str]`
  - `same_refusal(first, second) -> bool`, `run_listed(entry) -> list`, `run_shown(entry) -> object`
  - `class Log` with `commands`, `labels`, `created`, `pretty`, `names`, and `add`, `run`, `probe`, `pretty_run`, `name`,
    `observed`; `contract_body(log, cards, before, runs, **facts) -> dict`
  - `example_entry(argv, expect, names=None, data=None) -> dict`,
    `example_value(cards, names, expects, *, created=(), pretty=(), data=None, observed=None) -> dict`

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/scenario/contract_setup.py && uv run xarch where tests/scenario/test_contract_setup.py`
Expected: `kind: support, scenario tier` for the first; `kind: test`, scenario tier, for the second.

- [ ] **Step 2: Write the failing tests**

Create `tests/scenario/test_contract_setup.py`:

```python
"""What the contract families share, without `am`: the data-folder probe, labels, the four kinds of clause on
hand-built entries, the folders a command names, and the labelled log against a stand-in `uv`."""

import shutil
import sys
from pathlib import Path

import pytest

from tests.scenario.contract_setup import (
    BLANK,
    CONTRACT_BOARD,
    Holds,
    Log,
    Row,
    add_cards,
    answered,
    by_label,
    clear_marks,
    contract_failures,
    created_failures,
    data_tree,
    entry_of,
    example_entry,
    example_value,
    expect_failures,
    expects_of,
    filled,
    flatten,
    git_only_dir,
    help_text,
    labels_failures,
    meets,
    missing_dir,
    names_of,
    numbered,
    plain_dir,
    prettied,
    pretty_failures,
    probed,
    refusal,
    repo_file,
    run_listed,
    run_shown,
    same_refusal,
    second_repo,
    usage,
)
from tests.scenario.drive import Pin, RecordingError
from tests.scenario.fake_claude import HOLD_SUFFIX, RELEASE_SUFFIX, short_id
from tests.scenario.masking import mask
from tests.scenario.sandbox import brd, build_sandbox, git

FAKE_PIN_COMMIT = "74cc2a0" + "0" * 33
"""A commit a faked pin claims; no real checkout is at it."""

ROOT = Path("/tmp/unlit-contract-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

CARD = "0affffff-0000-4000-8000-000000000001"
RUN = "20261130T120001Z-0a0a0a0a"


def _entry(argv, exit_code, envelope=None, stdout=None, stderr=""):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": envelope, "stdout": stdout, "stderr": stderr}


def _value(commands, labels, cards=None, names=None, **observed):
    return {"cards": cards or {"s1": CARD}, "commands": commands, "observed": {"labels": labels, "names": names or {}, **observed}}


def _with_uv(tmp_path, script):
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("git", "brd"):
        (tools / name).symlink_to(shutil.which(name))
    uv = tools / "uv"
    uv.write_text(f"#!{sys.executable}\nimport json, os, sys, pathlib\n{script}\n", encoding="utf-8")
    uv.chmod(0o755)
    return build_sandbox(tmp_path / "sandbox", search_path=str(tools))


def test_data_tree_lists_the_data_folder_relative_to_the_data_home(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    absent = data_tree(sandbox)
    (sandbox.data_home / "agent-manager").mkdir()
    empty = data_tree(sandbox)
    (sandbox.data_home / "agent-manager" / "runs" / "r1").mkdir(parents=True)
    (sandbox.data_home / "agent-manager" / "am.db").write_text("", encoding="utf-8")
    (sandbox.data_home / "other.txt").write_text("", encoding="utf-8")

    nested = data_tree(sandbox)

    assert (absent, empty) == ([], ["agent-manager"])
    assert nested == ["agent-manager", "agent-manager/am.db", "agent-manager/runs", "agent-manager/runs/r1"]


def test_by_label_finds_a_command_and_a_missing_label_is_a_failure():
    first, second = _entry(["a"], 0, {"ok": True, "data": {}}), _entry(["b"], 0, {"ok": True, "data": {}})
    value = _value([first, second], ["one", "two"])

    assert by_label(value, "two") is second
    assert by_label(value, "three") is None
    assert entry_of(value, "three") == BLANK
    assert expect_failures(value, "three", answered()) == ["label: three missing"]


@pytest.mark.parametrize(
    "labels, failure",
    [
        pytest.param(["one"], "labels: ['one'] for 2 commands, expected one label per command", id="fewer labels than commands"),
        pytest.param(["one", "one"], "labels: ['one'] repeated, expected each label once", id="a repeated label"),
        pytest.param(None, "labels: None for 2 commands, expected one label per command", id="no labels"),
    ],
)
def test_the_label_check_names_what_is_wrong(labels, failure):
    entry = _entry(["a"], 0, {"ok": True, "data": {}})

    assert labels_failures(_value([entry, entry], labels)) == [failure]


def test_flatten_reads_a_boxed_wrapped_panel_as_one_line():
    text = "\n Usage: am resume [OPTIONS] RUN_ID\n\n╭─ Options ─╮\n│ --verify  TEXT  the recorded │\n│ suite is used   │\n╰──────╯\n"

    assert flatten(text) == "Usage: am resume [OPTIONS] RUN_ID ╭─ Options ─╮ --verify TEXT the recorded suite is used ╰──────╯"


def test_a_help_clause_reads_fragments_and_forbidden_words_on_the_flattened_text():
    stdout = "\n Usage: am run [OPTIONS]\n\n│ --verify  TEXT  the recorded │\n│ suite is used │\n"
    entry = _entry(["run", "--help"], 0, stdout=stdout)

    assert meets(entry, help_text("recorded suite is used", "--verify", absent=("--engine",)), {})
    assert not meets(entry, help_text("--verify", absent=("suite is",)), {})
    assert not meets(_entry(["run", "--help"], 0, stdout="no usage line\n│ --verify │"), help_text("--verify"), {})
    assert not meets(_entry(["run", "--help"], 2, stdout=stdout), help_text("--verify"), {})


def test_a_usage_clause_wants_exit_2_no_envelope_and_its_words_on_stderr():
    entry = _entry(["run"], 2, stdout="", stderr="Usage: am run [OPTIONS]\n│ Error: Missing option '--branch-prefix'. │\n")

    assert meets(entry, usage("--branch-prefix"), {})
    assert not meets(entry, usage("--branch-prefix", absent=("Missing",)), {})
    assert not meets({**entry, "stderr": ""}, usage("--branch-prefix"), {})
    assert not meets({**entry, "stdout": '{"ok": false'}, usage("--branch-prefix"), {})
    assert not meets(_entry(["run"], 3, {"ok": False, "error": {"type": "E", "message": "--branch-prefix"}}), usage("--branch-prefix"), {})


def test_a_refusal_clause_reads_its_fragments_in_the_message_with_names_filled():
    message = f"run '{RUN}' is not in the projection"
    entry = _entry(["status", RUN], 3, {"ok": False, "error": {"type": "UnknownRunError", "message": message}})

    assert meets(entry, refusal("UnknownRunError", "run '{R}' is not in the projection"), {"R": RUN})
    assert not meets(entry, refusal("UnknownRunError", "run '{R}' is not in the projection"), {"R": "other"})
    assert not meets(entry, refusal("RepoDirError"), {})
    assert not meets(entry, refusal("UnknownRunError", exit_code=1), {})


def test_an_answered_clause_wants_its_exit_code_and_ok_true():
    escalated = _entry(["run"], 1, {"ok": True, "data": {"status": "escalated"}})

    assert meets(escalated, answered(1), {})
    assert not meets(escalated, answered(), {})
    assert not meets(_entry(["run"], 1, {"ok": False, "error": {"type": "E", "message": "m"}}), answered(1), {})


def test_filled_leaves_a_fragment_whose_name_is_unknown_as_written():
    assert filled("card {s2} and run {R}", {"s2": CARD, "R": RUN}) == f"card {CARD} and run {RUN}"
    assert filled("card {nobody}", {}) == "card {nobody}"


def test_names_of_joins_the_cards_and_the_observed_names():
    value = _value([], [], cards={"s1": CARD}, names={"R": RUN})

    assert names_of(value) == {"s1": CARD, "R": RUN}


def test_numbered_keeps_a_single_label_and_numbers_a_table():
    assert numbered("help", ["x"]) == [("help", "x")]
    assert numbered("form", ["x", "y"]) == [("form-1", "x"), ("form-2", "y")]


def test_created_and_pretty_failures_start_with_their_label():
    value = _value([], [], created={"probe": ["agent-manager"], "clean": []}, pretty={"p": False, "q": True})

    assert created_failures(value, ["probe", "clean", "gone"]) == [
        "probe: created ['agent-manager'], expected nothing",
        "gone: created None, expected nothing",
    ]
    assert pretty_failures(value, ["p", "q"]) == ["p: pretty False, expected the envelope indented by two with sorted keys"]


def test_same_refusal_ignores_only_the_heartbeat_age():
    def claimed(age):
        return _entry(["run"], 3, {"ok": False, "error": {"type": "ClaimedError", "message": f"(pid 7 on h, heartbeat {age}s ago)"}})

    assert same_refusal(claimed("0"), claimed("1.5"))
    assert not same_refusal(
        claimed("0"), _entry(["run"], 3, {"ok": False, "error": {"type": "ClaimedError", "message": "(pid 8 on h, heartbeat 0s ago)"}})
    )


def test_run_listed_and_run_shown_read_ids_or_nothing():
    listing = _entry(["runs"], 0, {"ok": True, "data": {"runs": [{"id": "a"}, {"id": "b"}]}})
    status = _entry(["status"], 0, {"ok": True, "data": {"run": {"id": "a"}}})

    assert (run_listed(listing), run_shown(status)) == (["a", "b"], "a")
    assert (run_listed(BLANK), run_shown(BLANK)) == ([], None)


@pytest.mark.parametrize(
    "expect",
    [
        pytest.param(help_text("--verify", absent=("--engine",)), id="help"),
        pytest.param(usage("unset", absent=("SECRET",)), id="usage"),
        pytest.param(refusal("UnknownRunError", "run '{R}' is", "{s1}"), id="refusal"),
        pytest.param(answered(1), id="answered"),
    ],
)
def test_an_example_entry_meets_its_expect_raw_and_masked(expect):
    names = {"R": RUN, "s1": CARD}
    value = example_value({"s1": CARD}, {"R": RUN}, {"only": expect})

    assert meets(example_entry(["x"], expect, names), expect, names)
    assert contract_failures(value, {"only": expect}) == []
    assert contract_failures(mask(value, ROOT), {"only": expect}) == []


def test_contract_failures_names_every_broken_clause_by_its_label():
    expects = {"help": help_text("--verify"), "gone": refusal("UnknownRunError", "{R}")}
    value = example_value({"s1": CARD}, {"R": RUN}, expects, created=("gone",), pretty=("gone",))
    value["commands"][1]["exit_code"] = 99
    value["observed"]["created"]["gone"] = ["agent-manager"]
    value["observed"]["pretty"]["gone"] = False

    failures = contract_failures(value, expects, created=("gone",), pretty=("gone",))

    assert [failure.split(":")[0] for failure in failures] == ["gone", "gone", "gone"]


def test_clear_marks_removes_a_pair_s_hold_and_release_markers(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    holds = Holds(sandbox, [(CARD, "implement")])
    for suffix in (HOLD_SUFFIX, RELEASE_SUFFIX):
        (holds.folder / f"{short_id(CARD)}.implement{suffix}").write_text("1", encoding="utf-8")

    clear_marks(holds, CARD)
    clear_marks(holds, CARD)

    assert sorted(path.name for path in holds.folder.iterdir()) == []


def test_the_folders_a_command_names(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    plain, missing, file = plain_dir(sandbox.base), missing_dir(sandbox.base), repo_file(sandbox.base)
    only_git = git_only_dir(sandbox, sandbox.base)

    assert (plain.is_dir(), list(plain.iterdir())) == (True, [])
    assert not missing.exists()
    assert file.is_file()
    assert git(sandbox.env, only_git, "branch", "--show-current").strip() == "main"
    assert sorted(path.name for path in only_git.iterdir()) == [".git"]


def test_a_second_repository_is_a_board_on_main_in_the_first_sandbox_s_environment(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    second = second_repo(sandbox, sandbox.base)
    cards = add_cards(second, [("M2", "Second milestone", None), ("t1", "Second subtask", "M2")])

    assert second.root == sandbox.base / "second"
    assert (second.env, second.data_home) == (sandbox.env, sandbox.data_home)
    assert git(sandbox.env, second.root, "branch", "--show-current").strip() == "main"
    assert [card["id"] for card in brd(second, "list")] == [cards["M2"], cards["t1"]]
    assert [card["id"] for card in brd(sandbox, "list")] == []


def test_the_contract_board_has_a_milestone_story_four_subtasks_and_a_loose_card(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    cards = add_cards(sandbox, CONTRACT_BOARD)

    parents = {card["id"]: card["parent_id"] for card in brd(sandbox, "list")}
    assert list(cards) == ["M", "S", "s1", "s2", "s3", "s4", "loose"]
    assert [parents[cards[name]] for name in ("M", "S", "s1", "s4", "loose")] == [None, cards["M"], cards["S"], cards["S"], None]


def test_rows_give_their_expects_and_which_are_probed_or_pretty():
    rows = (
        Row("a", ("status",), answered()),
        Row("b", ("runs",), answered(), probe=True),
        Row("c", ("status", "--pretty"), refusal("E"), pretty=True),
    )

    assert expects_of(rows) == {"a": answered(), "b": answered(), "c": refusal("E")}
    assert (probed(rows), prettied(rows)) == (["b"], ["c"])


def test_a_row_runs_with_its_names_filled_its_folder_and_its_switches(tmp_path):
    script = "print(json.dumps({'ok': True, 'data': {'argv': sys.argv[5:], 'cwd': os.getcwd(), 'env': os.environ.get('AM_VERIFY_JSON')}}))"
    sandbox = _with_uv(tmp_path, script)
    log = Log(sandbox, Pin(tmp_path / "pin", FAKE_PIN_COMMIT))
    row = Row("one", ("status", "{R}", "--repo-dir", "{root}"), answered(), switches=(("AM_VERIFY_JSON", '["a"]'),), cwd="{here}")

    entry = log.row(row, {"R": RUN, "root": "/r", "here": str(tmp_path)})

    assert entry["envelope"]["data"] == {"argv": ["status", RUN, "--repo-dir", "/r"], "cwd": str(tmp_path.resolve()), "env": '["a"]'}
    assert log.labels == ["one"]


def test_the_log_labels_probes_and_reads_pretty_output(tmp_path):
    script = (
        "folder = pathlib.Path(os.environ['XDG_DATA_HOME']) / 'agent-manager'\n"
        "if 'make' in sys.argv: folder.mkdir(parents=True, exist_ok=True)\n"
        "envelope = {'ok': True, 'data': {'cwd': os.getcwd()}}\n"
        "print(json.dumps(envelope, indent=2 if '--pretty' in sys.argv else None, sort_keys=True))"
    )
    sandbox = _with_uv(tmp_path, script)
    log = Log(sandbox, Pin(tmp_path / "pin", FAKE_PIN_COMMIT))

    log.probe("quiet", "runs")
    log.probe("makes", "runs", "make", cwd=tmp_path)
    log.pretty_run("indented", "runs", "--pretty")
    log.run("plain", "runs")
    log.name("R", RUN)

    observed = log.observed(extra=1)
    assert observed == {
        "labels": ["quiet", "makes", "indented", "plain"],
        "created": {"quiet": [], "makes": ["agent-manager"]},
        "pretty": {"indented": True},
        "names": {"R": RUN},
        "extra": 1,
    }
    assert log.commands[1]["envelope"]["data"]["cwd"] == str(tmp_path.resolve())
    with pytest.raises(RecordingError, match="label plain is used twice"):
        log.run("plain", "runs")
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_contract_setup.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.contract_setup'`.

- [ ] **Step 4: Write `contract_setup.py`**

Create `tests/scenario/contract_setup.py`:

```python
"""What the `contract_*` families share: the boards and the setup runs, a second repository and the other folders a
command names, what a command created under the data folder, a labelled log of the commands a scenario ran, and the
clauses each labelled command is held to.

A usage error is Typer's: exit 2, text on stderr, no envelope. A refusal is an `{"ok": false, "error": {"type",
"message"}}` envelope at exit 3. Help and usage text is read `flatten`ed, since Rich boxes and wraps it. A fragment
may name a card or a run as `{name}`, filled from the body's own `cards` and `observed.names`, so a check reads a raw
and a masked body alike.
"""

import dataclasses
import json
import re
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tests.scenario.detached_run import HELD, clause
from tests.scenario.drive import (
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    data_of,
    finish_am,
    kill_am,
    milestone_args,
    printed,
    refused_as,
    run_am,
    run_am_with_stdout,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import HOLD_SUFFIX, RELEASE_SUFFIX, short_id
from tests.scenario.milestone_run import run_id_of, sides
from tests.scenario.multi_process import card_args, error_message
from tests.scenario.sandbox import Sandbox, add_card, brd, git

CONTRACT_PREFIX = "c1"
"""The branch prefix of every card run the contract families start."""

RESUME_PREFIX = "c2"
"""The branch prefix of the one milestone run `contract_resume` starts."""

DATA_FOLDER = "agent-manager"
"""`am`'s folder in the data home: its store, runs, boards and backups."""

BOX = "│"
"""The vertical line of Rich's panels, read as a space."""

USAGE_HEAD = "Usage: am"
"""What a help text starts with once stripped of Rich's padding."""

HELP = "help"
USAGE = "usage"
REFUSAL = "refusal"
ANSWERED = "answered"

CONTRACT_BOARD = (
    ("M", "Contract milestone", None),
    ("S", "Contract story", "M"),
    ("s1", "First subtask", "S"),
    ("s2", "Second subtask", "S"),
    ("s3", "Third subtask", "S"),
    ("s4", "Fourth subtask", "S"),
    ("loose", "Loose card", None),
)
"""The contract board: a milestone, its story, four independent subtasks, and a top-level card with no parent."""

MILESTONE_BOARD = (("MM", "Resume milestone", None), ("MS", "Resume story", "MM"), ("ms1", "Resume subtask", "MS"))
"""A second milestone tree on the same board, one story of one subtask, for `contract_resume`'s milestone run."""

SECOND_BOARD = (("M2", "Second milestone", None), ("S2", "Second story", "M2"), ("t1", "Second subtask", "S2"))
"""The board of the second repository: one milestone, one story, one subtask."""

TASK_AGENT_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
"""The agent phases of a task run, in order (pin `cli.TASK_AGENT_PHASES`)."""

MILESTONE_AGENT_PHASES = (*TASK_AGENT_PHASES, "resolve")
"""The agent phases of a milestone run, in order (pin `cli.MILESTONE_AGENT_PHASES`)."""

SECOND_FOLDER = "second"
PLAIN_FOLDER = "plain"
GIT_ONLY_FOLDER = "git-only"
MISSING_FOLDER = "missing"
REPO_FILE_NAME = "repo-file"

BLANK = {"argv": [], "exit_code": None, "envelope": None, "stdout": None, "stderr": ""}
"""The entry a check reads for a label the body does not hold; its own clause already failed as missing."""

AGE = re.compile(r"\d+(?:\.\d+)?s ago")
"""A heartbeat age in a message, which two refusals a moment apart may differ in."""


def add_cards(sandbox: Sandbox, rows: Sequence[tuple[str, str, str | None]]) -> dict[str, str]:
    """Add each `(name, title, parent name)` row to the sandbox's board in order and return the ids by name."""
    cards: dict[str, str] = {}
    for name, title, parent in rows:
        cards[name] = add_card(sandbox, title, parent=None if parent is None else cards[parent])
    return cards


def second_repo(sandbox: Sandbox, base: Path) -> Sandbox:
    """`sandbox` with its root moved to `base / "second"`, made a git repository on `main` and a `brd` board there with
    the first sandbox's environment, so `am` sees both repositories' runs in one store."""
    root = base / SECOND_FOLDER
    root.mkdir(parents=True, exist_ok=True)
    git(sandbox.env, root, "init", "-b", "main")
    (root / "README.md").write_text("second\n", encoding="utf-8")
    git(sandbox.env, root, "add", "README.md")
    git(sandbox.env, root, "commit", "-m", "base")
    second = dataclasses.replace(sandbox, root=root)
    brd(second, "init", "--name", "second-board")
    git(sandbox.env, root, "add", "-A")
    git(sandbox.env, root, "commit", "--allow-empty", "-m", "brd init")
    return second


def plain_dir(base: Path) -> Path:
    """An existing empty folder under `base`: no git, no board, a repository `am` never ran in."""
    folder = base / PLAIN_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def git_only_dir(sandbox: Sandbox, base: Path) -> Path:
    """A git repository under `base` on `main` with one empty commit, which is not a `brd` board."""
    folder = base / GIT_ONLY_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    git(sandbox.env, folder, "init", "-b", "main")
    git(sandbox.env, folder, "commit", "--allow-empty", "-m", "base")
    return folder


def missing_dir(base: Path) -> Path:
    """A path under `base` that nothing creates."""
    return base / MISSING_FOLDER


def repo_file(base: Path) -> Path:
    """A file under `base`, named as a repository a command is pointed at."""
    path = base / REPO_FILE_NAME
    path.write_text("not a folder\n", encoding="utf-8")
    return path


def data_tree(sandbox: Sandbox) -> list[str]:
    """`am`'s data folder and every path under it, relative to the data home, sorted; `[]` when it does not exist."""
    folder = sandbox.data_home / DATA_FOLDER
    if not folder.exists():
        return []
    return sorted([DATA_FOLDER, *(str(path.relative_to(sandbox.data_home)) for path in folder.rglob("*"))])


def listed_run_ids(sandbox: Sandbox, pin: Pin) -> list[str]:
    """The ids `am runs --repo-dir <root>` lists, in its order. A probe: never recorded."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    return [row["id"] for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)]


def one_new_run(sandbox: Sandbox, pin: Pin, before: Sequence[str]) -> str | None:
    """The one id `am runs` lists that `before` does not hold; None while there is none or more than one."""
    fresh = [run_id for run_id in listed_run_ids(sandbox, pin) if run_id not in before]
    return fresh[0] if len(fresh) == 1 else None


def clear_marks(holds: Holds, card: str, phase: str = HELD) -> None:
    """Delete the `.held` and `.release` markers of `(card, phase)` an earlier hold left, so a new hold waits."""
    for suffix in (HOLD_SUFFIX, RELEASE_SUFFIX):
        (holds.folder / f"{short_id(card)}.{phase}{suffix}").unlink(missing_ok=True)


def stopped(process: subprocess.Popen) -> None:
    """Kill the group of a child the recorder started, if it still runs, and reap it."""
    if process.poll() is None:
        stop_group(process.pid)
        process.communicate()


def contract_card_args(sandbox: Sandbox, card: str) -> tuple[str, ...]:
    """`am run --card` as `multi_process.card_args` builds it under `CONTRACT_PREFIX`, with `--isolation none`."""
    return (*card_args(sandbox, card, CONTRACT_PREFIX), "--isolation", "none")


def resume_argv(sandbox: Sandbox, run_id: str) -> tuple[str, ...]:
    """`am resume <run_id> --repo-dir <root>`, with no `--verify`: the recorded suite is used."""
    return ("resume", run_id, "--repo-dir", str(sandbox.root))


def hold_while(sandbox: Sandbox, pin: Pin, card: str, *args: str) -> tuple[subprocess.Popen, Holds]:
    """Start `am <args>` with `card` held in `implement`, its old markers cleared, and return once it is held.

    On failure the child is stopped and the hold released before the error is raised.
    """
    holds = Holds(sandbox, [(card, HELD)])
    clear_marks(holds, card)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(card, HELD)
    except Exception:
        stopped(process)
        holds.release_all()
        raise
    return process, holds


def done_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[dict, str]:
    """Run `card` to its end with `contract_card_args`; return its entry and run id. A run not done raises."""
    entry = run_am(sandbox, pin, *contract_card_args(sandbox, card))
    if not (answered_ok(entry) and data_of(entry).get("status") == "done"):
        raise RecordingError(f"the setup run of {short_id(card)} did not end done: {printed(entry)}")
    return entry, run_id_of(entry)


def held_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[subprocess.Popen, Holds, str]:
    """Start `card`'s run held in `implement` and return once held and its one new run id is listed."""
    before = listed_run_ids(sandbox, pin)
    process, holds = hold_while(sandbox, pin, card, *contract_card_args(sandbox, card))
    try:
        run_id = wait_until(lambda: one_new_run(sandbox, pin, before), f"the run of {short_id(card)} to be listed")
    except Exception:
        stopped(process)
        holds.release_all()
        raise
    return process, holds, run_id


def killed_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[dict, str]:
    """Hold `card`'s run, `SIGKILL` `am`, kill the held stand-in by the pid it wrote, and release: the run is left
    `started` with a dead lease. Return the killed entry and the run id."""
    process, holds, run_id = held_card_run(sandbox, pin, card)
    try:
        stand_in = holds.wait_held(card, HELD)
        entry = kill_am(process, contract_card_args(sandbox, card))
        stop_group(stand_in)
    finally:
        stopped(process)
        holds.release_all()
    return entry, run_id


def canceled_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[list[dict], str]:
    """Hold `card`'s run, `am cancel` it, release and finish it; return `[cancel, finished]` and the run id. A run not
    `canceled` afterwards raises."""
    process, holds, run_id = held_card_run(sandbox, pin, card)
    try:
        cancel = run_am(sandbox, pin, "cancel", run_id, "--repo-dir", str(sandbox.root))
        holds.release(card, HELD)
        finished = finish_am(process, contract_card_args(sandbox, card))
    finally:
        stopped(process)
        holds.release_all()
    status = data_of(run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root)))
    if not answered_ok(cancel) or (status.get("run") or {}).get("status") != "canceled":
        raise RecordingError(f"the setup run of {short_id(card)} was not canceled: {printed(cancel)}, then {printed(finished)}")
    return [cancel, finished], run_id


def done_milestone_run(sandbox: Sandbox, pin: Pin, milestone: str) -> tuple[dict, str]:
    """Run `milestone` to its end under `RESUME_PREFIX`, one slot, `--isolation none`; return its entry and run id."""
    entry = run_am(sandbox, pin, *milestone_args(sandbox, milestone, "--max-concurrent", "1", "--isolation", "none", prefix=RESUME_PREFIX))
    if not (answered_ok(entry) and data_of(entry).get("done") is True):
        raise RecordingError(f"the setup milestone run did not end done: {printed(entry)}")
    return entry, run_id_of(entry)


@dataclass(frozen=True)
class Expect:
    """What one labelled command must show.

    `kind` is `HELP` (exit 0, no envelope, stdout starting `USAGE_HEAD`), `USAGE` (exit 2, no envelope, no `"ok"` on
    stdout), `REFUSAL`
    (exit `exit_code`, a failed envelope of `error_type`) or `ANSWERED` (exit `exit_code`, an ok envelope).
    `fragments` must be in the text the kind reads (a help's flattened stdout, a usage error's flattened stderr, a
    refusal's message); `absent` must be in nothing the command printed.
    """

    kind: str
    exit_code: int
    error_type: str | None = None
    fragments: tuple[str, ...] = ()
    absent: tuple[str, ...] = ()


def help_text(*fragments: str, absent: Sequence[str] = ()) -> Expect:
    """A help text holding `fragments` and none of `absent`."""
    return Expect(HELP, 0, None, fragments, tuple(absent))


def usage(*fragments: str, absent: Sequence[str] = ()) -> Expect:
    """A usage error whose stderr holds `fragments`, printing none of `absent`."""
    return Expect(USAGE, 2, None, fragments, tuple(absent))


def refusal(error_type: str, *fragments: str, exit_code: int = 3) -> Expect:
    """A refusal as `error_type` whose message holds `fragments`."""
    return Expect(REFUSAL, exit_code, error_type, fragments)


def answered(exit_code: int = 0) -> Expect:
    """An ok envelope at `exit_code`."""
    return Expect(ANSWERED, exit_code)


@dataclass(frozen=True)
class Row:
    """One labelled command of a contract table: its argv and working folder, each `{name}` filled at run time, what
    it must show, the variables (`AM_VERIFY_JSON`) it runs with, and whether it is probed for what it created or run
    for its raw `--pretty` stdout."""

    label: str
    argv: tuple[str, ...]
    expect: Expect
    switches: tuple[tuple[str, str], ...] = ()
    cwd: str | None = None
    probe: bool = False
    pretty: bool = False


def expects_of(rows: Sequence[Row]) -> dict[str, Expect]:
    """Each row's `Expect`, by label, in the rows' order."""
    return {row.label: row.expect for row in rows}


def probed(rows: Sequence[Row]) -> list[str]:
    """The labels of the rows probed for what they created, in order."""
    return [row.label for row in rows if row.probe]


def prettied(rows: Sequence[Row]) -> list[str]:
    """The labels of the rows run for their raw `--pretty` stdout, in order."""
    return [row.label for row in rows if row.pretty]


def numbered(label: str, items: Sequence) -> list[tuple[str, object]]:
    """`[(label, item)]` for one item, else `[(f"{label}-1", first), (f"{label}-2", second), ...]`."""
    if len(items) == 1:
        return [(label, items[0])]
    return [(f"{label}-{index}", item) for index, item in enumerate(items, start=1)]


def flatten(text: str) -> str:
    """`text` with every `BOX` read as a space and every run of whitespace as one space."""
    return " ".join(text.replace(BOX, " ").split())


def filled(fragment: str, names: Mapping[str, str]) -> str:
    """`fragment` with each `{name}` replaced by `names[name]`; a fragment naming an unknown name stays as written."""
    try:
        return fragment.format_map(names)
    except (KeyError, IndexError, ValueError):
        return fragment


def names_of(value: dict) -> dict[str, str]:
    """The names a fragment may use: the body's cards, then `observed.names`."""
    observed = value.get("observed") or {}
    return {**(value.get("cards") or {}), **(observed.get("names") or {})}


def by_label(value: dict, label: str) -> dict | None:
    """The command `observed.labels` names `label`; None when no label is it."""
    labels = (value.get("observed") or {}).get("labels") or []
    if label not in labels or labels.index(label) >= len(value["commands"]):
        return None
    return value["commands"][labels.index(label)]


def entry_of(value: dict, label: str) -> dict:
    """`by_label`'s command, or `BLANK` when the body holds none."""
    found = by_label(value, label)
    return BLANK if found is None else found


def _read(entry: dict, kind: str) -> str:
    if kind == HELP:
        return flatten(entry["stdout"] or "")
    if kind == USAGE:
        return flatten(entry["stderr"] or "")
    return error_message(entry)


def _everything(entry: dict) -> str:
    shown = "" if entry["envelope"] is None else json.dumps(entry["envelope"])
    return flatten(f"{entry['stdout'] or ''} {entry['stderr'] or ''} {shown}")


def _shaped(entry: dict, expect: Expect) -> bool:
    envelope = entry["envelope"]
    if expect.kind == HELP:
        return entry["exit_code"] == 0 and envelope is None and (entry["stdout"] or "").strip().startswith(USAGE_HEAD)
    if expect.kind == USAGE:
        return entry["exit_code"] == 2 and envelope is None and '"ok"' not in (entry["stdout"] or "")
    if expect.kind == REFUSAL:
        return refused_as(entry, expect.error_type, expect.exit_code)
    return entry["exit_code"] == expect.exit_code and isinstance(envelope, dict) and envelope.get("ok") is True


def meets(entry: dict, expect: Expect, names: Mapping[str, str]) -> bool:
    """Whether `entry` has `expect`'s shape, holds each of its fragments (names filled) and prints none of `absent`."""
    text, printed_text = _read(entry, expect.kind), _everything(entry)
    present = all(flatten(filled(fragment, names)) in text for fragment in expect.fragments)
    return _shaped(entry, expect) and present and not any(word in printed_text for word in expect.absent)


def described(expect: Expect) -> str:
    """`expect` in words, for a failure message."""
    heads = {
        HELP: "exit 0 and a help text",
        USAGE: "exit 2 and a usage error with no envelope",
        REFUSAL: f"exit {expect.exit_code} refused as {expect.error_type}",
        ANSWERED: f"exit {expect.exit_code} with ok true",
    }
    parts = [heads[expect.kind]]
    if expect.fragments:
        parts.append(f"holding {list(expect.fragments)}")
    if expect.absent:
        parts.append(f"printing none of {list(expect.absent)}")
    return ", ".join(parts)


def labels_failures(value: dict) -> list[str]:
    """A `labels:` failure when `observed.labels` is not one label per command, or repeats one."""
    labels = (value.get("observed") or {}).get("labels")
    if not isinstance(labels, list) or len(labels) != len(value["commands"]):
        return [f"labels: {labels!r} for {len(value['commands'])} commands, expected one label per command"]
    repeated = sorted({label for label in labels if labels.count(label) > 1})
    return clause(not repeated, f"labels: {repeated} repeated, expected each label once")


def expect_failures(value: dict, label: str, expect: Expect) -> list[str]:
    """`[]` when the command labelled `label` meets `expect`; else one failure starting `<label>:`, or `label: <label>
    missing` when no command has the label."""
    entry = by_label(value, label)
    if entry is None:
        return [f"label: {label} missing"]
    return clause(meets(entry, expect, names_of(value)), f"{label}: {printed(entry)}, expected {described(expect)}")


def created_failures(value: dict, labels: Sequence[str]) -> list[str]:
    """A `<label>:` failure for each label whose `observed.created` is not `[]`."""
    created = (value.get("observed") or {}).get("created") or {}
    failures: list[str] = []
    for label in labels:
        failures += clause(created.get(label) == [], f"{label}: created {created.get(label)!r}, expected nothing")
    return failures


def pretty_failures(value: dict, labels: Sequence[str]) -> list[str]:
    """A `<label>:` failure for each label whose `observed.pretty` is not true."""
    pretty = (value.get("observed") or {}).get("pretty") or {}
    failures: list[str] = []
    for label in labels:
        failures += clause(
            pretty.get(label) is True, f"{label}: pretty {pretty.get(label)!r}, expected the envelope indented by two with sorted keys"
        )
    return failures


def contract_failures(value: dict, expects: Mapping[str, Expect], created: Sequence[str] = (), pretty: Sequence[str] = ()) -> list[str]:
    """The label check, each label's `Expect`, and the `created` and `pretty` clauses of the labels given."""
    failures = labels_failures(value)
    for label, expect in expects.items():
        failures += expect_failures(value, label, expect)
    return failures + created_failures(value, created) + pretty_failures(value, pretty)


def same_refusal(first: dict, second: dict) -> bool:
    """Whether two refusals have one error type and one message but for a heartbeat age."""
    errors = [(entry["envelope"] or {}).get("error") or {} for entry in (first, second)]
    return (
        refused_as(first, str(errors[0].get("type")))
        and errors[0].get("type") == errors[1].get("type")
        and AGE.sub("Ns ago", error_message(first)) == AGE.sub("Ns ago", error_message(second))
    )


def run_listed(entry: dict) -> list:
    """The ids of `data.runs` in an `am runs` entry, in its order."""
    return [row.get("id") for row in data_of(entry).get("runs") or [] if isinstance(row, dict)]


def run_shown(entry: dict) -> object:
    """`data.run.id` of an `am status` entry; None when it has none."""
    return (data_of(entry).get("run") or {}).get("id")


class Log:
    """The commands one contract scenario ran, in order, each under a label used once, and what was seen of them:
    `created` (what a probed command added to `data_tree`), `pretty` (whether a `--pretty` command's raw stdout was its
    envelope indented by two with sorted keys) and `names` (the run ids fragments may name)."""

    def __init__(self, sandbox: Sandbox, pin: Pin) -> None:
        self.sandbox = sandbox
        self.pin = pin
        self.commands: list[dict] = []
        self.labels: list[str] = []
        self.created: dict[str, list[str]] = {}
        self.pretty: dict[str, bool] = {}
        self.names: dict[str, str] = {}

    def add(self, label: str, entry: dict) -> dict:
        """Keep `entry` under `label` and return it; a label used twice raises `RecordingError`."""
        if label in self.labels:
            raise RecordingError(f"label {label} is used twice")
        self.labels.append(label)
        self.commands.append(entry)
        return entry

    def run(
        self,
        label: str,
        *args: str,
        sandbox: Sandbox | None = None,
        switches: Mapping[str, str] | None = None,
        cwd: Path | None = None,
    ) -> dict:
        """`run_am` in `sandbox` (this log's when None), kept under `label`."""
        entry = run_am(sandbox or self.sandbox, self.pin, *args, switches=switches, cwd=cwd)
        return self.add(label, entry)

    def probe(
        self,
        label: str,
        *args: str,
        sandbox: Sandbox | None = None,
        switches: Mapping[str, str] | None = None,
        cwd: Path | None = None,
    ) -> dict:
        """`run`, keeping in `created[label]` every path `data_tree` holds after the command and not before."""
        before = data_tree(self.sandbox)
        entry = self.run(label, *args, sandbox=sandbox, switches=switches, cwd=cwd)
        self.created[label] = [path for path in data_tree(self.sandbox) if path not in before]
        return entry

    def pretty_run(self, label: str, *args: str, sandbox: Sandbox | None = None, cwd: Path | None = None) -> dict:
        """`run` through `run_am_with_stdout`, keeping in `pretty[label]` whether the raw stdout was the envelope
        rendered as `json.dumps(envelope, indent=2, sort_keys=True)` and a newline."""
        entry, stdout = run_am_with_stdout(sandbox or self.sandbox, self.pin, *args, cwd=cwd)
        envelope = entry["envelope"]
        self.pretty[label] = envelope is not None and stdout == json.dumps(envelope, indent=2, sort_keys=True) + "\n"
        return self.add(label, entry)

    def name(self, name: str, run_id: str) -> str:
        """Let fragments name `run_id` as `{name}`; return `run_id`."""
        self.names[name] = run_id
        return run_id

    def row(self, row: Row, names: Mapping[str, str], sandbox: Sandbox | None = None) -> dict:
        """Run `row`: its argv and `cwd` with each `{name}` filled from `names`, its switches set, probed or read for
        `--pretty` as it says."""
        argv = [filled(part, names) for part in row.argv]
        cwd = None if row.cwd is None else Path(filled(row.cwd, names))
        if row.pretty:
            return self.pretty_run(row.label, *argv, sandbox=sandbox, cwd=cwd)
        runner = self.probe if row.probe else self.run
        return runner(row.label, *argv, sandbox=sandbox, switches=dict(row.switches) or None, cwd=cwd)

    def observed(self, **facts: object) -> dict:
        """The body's `observed`: `labels`, `created`, `pretty`, `names`, then `facts`."""
        return {"labels": list(self.labels), "created": dict(self.created), "pretty": dict(self.pretty), "names": dict(self.names), **facts}


def contract_body(log: Log, cards: dict, before: tuple, runs: list[dict], **facts: object) -> dict:
    """A format-2 body of `log`'s commands: `runs` as given, the final `am runs --repo-dir <root>`, the board and git
    sides since `before`, and `log.observed(**facts)`."""
    board, git_section = sides(before, log.sandbox)
    return {
        "cards": cards,
        "commands": log.commands,
        "streams": [],
        "runs": runs,
        "listing": run_am(log.sandbox, log.pin, "runs", "--repo-dir", str(log.sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": log.observed(**facts),
    }


def example_entry(argv: Sequence[str], expect: Expect, names: Mapping[str, str] | None = None, data: object = None) -> dict:
    """A command entry that meets `expect`, its fragments filled from `names`; an `ANSWERED` one carries `data`
    (`{}` when None). For hand-building a passing body without `am`."""
    text = [filled(fragment, names or {}) for fragment in expect.fragments]
    entry = {"argv": list(argv), "exit_code": expect.exit_code, "envelope": None, "stdout": None, "stderr": ""}
    if expect.kind == HELP:
        return {**entry, "stdout": f"\n {USAGE_HEAD} {' '.join(argv)} [OPTIONS]\n\n" + "".join(f"{BOX} {part} {BOX}\n" for part in text)}
    if expect.kind == USAGE:
        return {**entry, "stdout": "", "stderr": f"Usage: am {' '.join(argv)}\n" + "".join(f"{BOX} {part} {BOX}\n" for part in text)}
    if expect.kind == REFUSAL:
        message = " ".join(text) or "refused"
        return {**entry, "envelope": {"ok": False, "error": {"type": expect.error_type, "message": message}}}
    return {**entry, "envelope": {"ok": True, "data": {} if data is None else data}}


def example_value(
    cards: dict,
    names: dict,
    expects: Mapping[str, Expect],
    *,
    created: Sequence[str] = (),
    pretty: Sequence[str] = (),
    data: Mapping[str, object] | None = None,
    observed: Mapping[str, object] | None = None,
) -> dict:
    """A hand-built body whose commands meet `expects` in order, each argv its label; `created` labels created
    nothing, `pretty` labels were indented; `data` gives an `ANSWERED` label its data; `observed` adds facts."""
    every = {**cards, **names}
    commands = [example_entry([label], expect, every, (data or {}).get(label)) for label, expect in expects.items()]
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [],
        "listing": example_entry(["runs"], answered(), every, {"runs": []}),
        "board": {"before": [], "after": [], "changes": []},
        "git": {"changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {
            "labels": list(expects),
            "created": {label: [] for label in created},
            "pretty": {label: True for label in pretty},
            "names": dict(names),
            **(observed or {}),
        },
    }
```

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/scenario/test_contract_setup.py -q`
Expected: PASS.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: both clean. If `--strict` reports a `weak` finding on a function that only forwards, inline it into its one
caller as the `fix:` line says (no function here is meant to only forward).

- [ ] **Step 7: Commit**

```bash
git add tests/scenario/contract_setup.py tests/scenario/test_contract_setup.py
git commit -m "test: contract_setup, what the contract families share: boards, setup runs, folders, labels and clauses"
```

### Task 3: `contract_run.py`: `contract_am` and `contract_run` (B4)

**Files:**
- Create: `tests/scenario/contract_run.py`
- Test: `tests/scenario/test_contract_run.py`

**Interfaces:**
- Consumes (Task 2, `contract_setup`): `CONTRACT_BOARD`, `CONTRACT_PREFIX`, `TASK_AGENT_PHASES`,
  `MILESTONE_AGENT_PHASES`, `Row`, `Log`, `add_cards`, `answered`, `contract_body`, `contract_card_args`,
  `contract_failures`, `entry_of`, `expects_of`, `git_only_dir`, `held_card_run`, `help_text`, `missing_dir`,
  `numbered`, `plain_dir`, `probed`, `refusal`, `resume_argv`, `same_refusal`, `stopped`, `usage`, `HELD`;
  (Task 1) `drive.VERIFY_VARIABLE`; `drive.VERIFY`, `board_state`, `git_state`, `data_of`, `finish_am`, `printed`, `Pin`;
  `milestone_run.MilestoneCase`, `checked`, `recorded_runs`, `run_id_of`; `detached_run.clause`.
- Produces: `contract_run.CASES` (names `contract_am`, `contract_run`, in that order), `SCENARIOS`, `CHECKS`,
  `AM_ROWS`, `AM_EXPECTS`, `RUN_ROWS`, `RUN_EXPECTS`, `RUN_CREATED`, `KEPT_COMMANDS`, `TABLE_CARD`, `UNKNOWN_CARD`,
  `contract_run_failures(value) -> list[str]`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/scenario/contract_run.py && uv run xarch where tests/scenario/test_contract_run.py`
Expected: `support, scenario tier`; `test`, scenario tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/scenario/test_contract_run.py`:

```python
"""The `contract_am` and `contract_run` checks without `am`: a hand-built passing value passes raw and masked, and
each label's clause, broken alone, fails naming the label."""

import copy
from pathlib import Path

import pytest

from tests.scenario.contract_run import (
    AM_EXPECTS,
    CASES,
    CHECKS,
    RUN_CREATED,
    RUN_EXPECTS,
    SCENARIOS,
    UNKNOWN_CARD,
)
from tests.scenario.contract_setup import example_value
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-contract_run-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

NAMES = ("M", "S", "s1", "s2", "s3", "s4", "loose")
CARDS = {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}
HELD_RUN = "20261130T120001Z-0a0a0a0a"
ESCALATED_RUN = "20261130T120002Z-0b0b0b0b"
RUN_NAMES = {"unknown": UNKNOWN_CARD, "L": HELD_RUN, "N": ESCALATED_RUN}
ESCALATED = {"run_id": ESCALATED_RUN, "status": "escalated", "failed_phase": "explore", "detail": "blocked=verification: no suite"}


def _am():
    return example_value(CARDS, {}, AM_EXPECTS)


def _run():
    return example_value(CARDS, RUN_NAMES, RUN_EXPECTS, created=RUN_CREATED, data={"no-verify": ESCALATED})


VALUES = {"contract_am": _am, "contract_run": _run}


def _index(value, label):
    return value["observed"]["labels"].index(label)


def test_the_cases_are_named_in_order_and_registered():
    assert [case.name for case in CASES] == ["contract_am", "contract_run"]
    assert list(SCENARIOS) == list(CHECKS) == ["contract_am", "contract_run"]


@pytest.mark.parametrize("name", list(VALUES))
def test_a_passing_value_passes_raw_and_masked(name):
    value = VALUES[name]()

    assert CHECKS[name](value) == []
    assert CHECKS[name](mask(value, ROOT)) == []


@pytest.mark.parametrize(
    "name, label",
    [pytest.param("contract_am", label, id=f"am-{label}") for label in AM_EXPECTS]
    + [pytest.param("contract_run", label, id=f"run-{label}") for label in RUN_EXPECTS],
)
def test_each_label_s_clause_names_its_label(name, label):
    value = VALUES[name]()
    value["commands"][_index(value, label)]["exit_code"] = 99

    failures = CHECKS[name](value)

    assert [failure for failure in failures if failure.startswith(f"{label}:")] != []


def _help_with(value, word):
    entry = value["commands"][_index(value, "help")]
    entry["stdout"] += f"│ {word} │\n"


def _drop_fragment(value):
    entry = value["commands"][_index(value, "unknown-card")]
    entry["envelope"]["error"]["message"] = "brd refused the card"


def _wrong_type(value):
    value["commands"][_index(value, "parentless")]["envelope"]["error"]["type"] = "BoardError"


def _detach_differs(value):
    value["commands"][_index(value, "claimed-detach")]["envelope"]["error"]["message"] += " (detached)"


def _created(value):
    value["observed"]["created"]["dry-run-creates-nothing"] = ["agent-manager", "agent-manager/am.db"]


def _not_escalated(value):
    value["commands"][_index(value, "no-verify")]["envelope"]["data"]["status"] = "done"


def _no_gate(value):
    value["commands"][_index(value, "no-verify")]["envelope"]["data"]["detail"] = "a critic blocked"


def _secret_echoed(value):
    value["commands"][_index(value, "verify-env-bad-2")]["stderr"] += "Error: bad value SECRET\n"


def _journal_check_listed(value):
    _help_with(value, "journal-check")


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("contract_run", lambda value: _help_with(value, "--engine"), "help:", id="run help offers --engine"),
        pytest.param("contract_run", lambda value: _help_with(value, "--verify-from-env"), "help:", id="run help shows the hidden flag"),
        pytest.param("contract_am", _journal_check_listed, "help:", id="am help lists journal-check"),
        pytest.param("contract_run", _drop_fragment, "unknown-card:", id="a refusal without the card id"),
        pytest.param("contract_run", _wrong_type, "parentless:", id="a refusal of another type"),
        pytest.param("contract_run", _detach_differs, "claimed-detach:", id="detach refused differently"),
        pytest.param("contract_run", _created, "dry-run-creates-nothing:", id="a dry run that created the store"),
        pytest.param("contract_run", _not_escalated, "no-verify:", id="a missing verify that did not escalate"),
        pytest.param("contract_run", _no_gate, "no-verify:", id="an escalation not at the verification gate"),
        pytest.param("contract_run", _secret_echoed, "verify-env-bad-2:", id="a bad verify value echoed"),
    ],
)
def test_each_further_clause_names_its_failure(name, change, start):
    value = VALUES[name]()
    change(value)

    failures = CHECKS[name](copy.deepcopy(value))

    assert [failure for failure in failures if failure.startswith(start)] != [], failures
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_contract_run.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.contract_run'`.

- [ ] **Step 4: Write `contract_run.py`**

Create `tests/scenario/contract_run.py`:

```python
"""The `contract_am` and `contract_run` scenarios: `am`'s own help and its unknown command, and `am run`'s help, usage
errors and refusals.

Re-expresses the command-contract subset of the pinned `am`'s `tests/test_cli.py` about `am` and `am run`, and
`test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing` of `tests/test_cli_read_only.py`. Each table is copied
from the `am` test its docstring names; each of its rows is one labelled command. A missing `--verify` is not a
refusal: the run escalates at explore's verification gate (exit 1, ok true), and resuming it is refused as
`NotResumableError` because nothing is in flight.
"""

from functools import partial

from tests.scenario.contract_setup import (
    CONTRACT_BOARD,
    CONTRACT_PREFIX,
    HELD,
    MILESTONE_AGENT_PHASES,
    TASK_AGENT_PHASES,
    Log,
    Row,
    add_cards,
    answered,
    contract_body,
    contract_card_args,
    contract_failures,
    entry_of,
    expects_of,
    git_only_dir,
    held_card_run,
    help_text,
    missing_dir,
    numbered,
    plain_dir,
    probed,
    refusal,
    resume_argv,
    same_refusal,
    stopped,
    usage,
)
from tests.scenario.detached_run import clause
from tests.scenario.drive import VERIFY, VERIFY_VARIABLE, Pin, board_state, data_of, finish_am, git_state, printed
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of
from tests.scenario.sandbox import Sandbox

KEPT_COMMANDS = (
    ("run", "Drive"),
    ("status", "Report"),
    ("runs", "List"),
    ("events", "List"),
    ("logs", "Print"),
    ("watch", "Print"),
    ("resume", "Continue"),
    ("pause", "Ask"),
    ("cancel", "Ask"),
    ("reset", "Close"),
    ("backup", "Copy"),
)
"""The eleven kept commands, each with the first word of its line in `am --help`."""

TABLE_CARD = "cbe34d00-9d8d-4f41-9c94-f99e665771b0"
"""The card id `am`'s usage tables name (`SOME_CARD`, `VERIFY_CARD_ID`); a usage error never reads it."""

UNKNOWN_CARD = "0f0f0f0f-0000-4000-8000-000000000404"
"""A card id shaped like `brd`'s that is on no board."""

ROOT_ARGS = (
    "--repo-dir",
    "{root}",
    "--base-branch",
    "main",
    "--branch-prefix",
    CONTRACT_PREFIX,
    "--verify",
    VERIFY,
    "--isolation",
    "none",
)
"""What every `am run` row that could start a run is given after its target."""

JOURNAL_CHECK_ARGVS = ((), ("--all",), ("some-run",), ("--all", "--pretty"))
"""`test_journal_check_with_any_arguments_is_no_such_command`'s table: each is run as `am journal-check <argv>`."""

RUN_TARGETS = (
    (("--card", TABLE_CARD, "--milestone", "2"), "both"),
    (("--card", TABLE_CARD, "--milestone", "2", "--dry-run"), "both"),
    ((), "required"),
    (("--dry-run",), "required"),
    (("--card", TABLE_CARD, "--dry-run"), "previews"),
    (("--milestone", "", "--dry-run"), "blank"),
    (("--milestone", "   ", "--dry-run"), "blank"),
    (("--milestone", "2", "--max-concurrent", "0"), "least"),
    (("--milestone", "2", "--max-concurrent=-1"), "least"),
    (("--milestone", "2", "--dry-run", "--max-concurrent", "0"), "least"),
    (("--card", TABLE_CARD, "--max-concurrent", "2"), "only"),
    (("--card", TABLE_CARD, "--max-concurrent", "4"), "only"),
)
"""`test_bad_run_targets_are_usage_errors_that_start_nothing`'s table, `(targets, word)`: each is run as
`am run <targets> --repo-dir <root> --branch-prefix m2`."""

BOARD_TARGETS = (
    (("--board", "--card", TABLE_CARD, "--branch-prefix", "m2"), "both"),
    (("--board", "--milestone", "2", "--branch-prefix", "m2"), "both"),
    (("--board", "--milestone", "2", "--dry-run"), "both"),
    (("--branch-prefix", "m2"), "required"),
    (("--milestone", "2"), "required"),
    (("--milestone", "2", "--dry-run"), "required"),
    (("--card", TABLE_CARD), "required"),
    (("--board", "--branch-prefix", ""), "blank"),
    (("--board", "--branch-prefix", "   "), "blank"),
    (("--board", "--max-concurrent", "0"), "least"),
    (("--board", "--dry-run", "--max-concurrent", "0"), "least"),
    (("--card", TABLE_CARD, "--branch-prefix", "m2", "--max-concurrent", "2"), "only"),
)
"""`test_bad_board_targets_are_usage_errors_that_start_nothing`'s table, `(targets, word)`: each is run as
`am run <targets> --repo-dir <root>`."""

STORY_TARGETS = (
    (("--story", "S", "--board", "--branch-prefix", "m3"), "both"),
    (("--story", "S", "--card", TABLE_CARD, "--branch-prefix", "m3"), "both"),
    (("--story", "S", "--milestone", "M", "--branch-prefix", "m3"), "both"),
    (("--branch-prefix", "m3"), "required"),
    (("--story", "", "--branch-prefix", "m3"), "blank"),
    (("--story", "   ", "--branch-prefix", "m3"), "blank"),
    (("--story", "S"), "required"),
    (("--story", "S", "--branch-prefix", "m3", "--max-concurrent", "1"), "only"),
    (("--story", "S", "--branch-prefix", "m3", "--max-concurrent", "4"), "only"),
    (("--story", "S", "--branch-prefix", "m3", "--dry-run", "--detach"), "detached"),
)
"""`test_story_usage_errors_exit_2_and_dispatch_nothing`'s table, `(targets, word)`: each is run as
`am run <targets> --repo-dir <root>`."""

ENGINE_COMMANDS = (("run", "--card", "cbe34d00"), ("resume", "any-run"))
ENGINE_VALUES = ("yaml", "pygents")
"""`test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing`'s two tables: each command is run as
`am <command> --repo-dir <root> --engine <value>`, run's two values first."""

DETACH_TARGETS = (("--milestone", "{M}", "--branch-prefix", CONTRACT_PREFIX, "--dry-run"), ("--board", "--dry-run"))
"""`test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing`'s table, with the contract milestone: each is
run as `am run <targets> --detach --repo-dir <root>`."""

FROM_ENV = (
    "run",
    "--verify-from-env",
    "--card",
    "{s1}",
    "--repo-dir",
    "{root}",
    "--base-branch",
    "main",
    "--branch-prefix",
    CONTRACT_PREFIX,
)
"""`am run --verify-from-env` as `am`'s `_from_env_run` builds it, on s1 under `CONTRACT_PREFIX`."""

BAD_VERIFY_VALUES = ("not json SECRET", '"SECRET"', '{"SECRET": 1}', '["SECRET", 1]')
"""`test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it`'s values of `AM_VERIFY_JSON`."""

BAD_TIMEOUTS = (
    ("",),
    ("abc",),
    ("spec=abc",),
    ("spec=600=1",),
    ("nan",),
    ("inf",),
    ("-inf",),
    ("spec=nan",),
    ("59",),
    ("59.9",),
    ("86401",),
    ("0",),
    ("-5",),
    ("spec=59",),
    ("=600",),
    ("spec=",),
    ("600", "600"),
    ("600", "900"),
    ("spec=600", "spec=900"),
)
"""`test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing`'s table: each is run as `am run --card
<TABLE_CARD> --repo-dir <root> --branch-prefix m3` with one `--harness-timeout=<value>` per value."""

UNKNOWN_PHASE_TARGETS = (("--card", TABLE_CARD), ("--story", "S"))
"""`test_run_refuses_an_unknown_phase_and_lists_the_agent_phases`'s targets, each run with
`--harness-timeout=resolve=600`."""

DRY_RUN_TIMEOUTS = ("abc", "59", "bogus=600")
"""`test_run_dry_run_still_refuses_a_malformed_harness_timeout`'s values, on `am run --milestone M --dry-run`."""


def _m3(*targets: str) -> tuple[str, ...]:
    return ("run", *targets, "--repo-dir", "{root}", "--branch-prefix", "m3")


AM_ROWS = (
    Row("help", ("--help",), help_text(*(f"{name} {word}" for name, word in KEPT_COMMANDS), absent=("journal-check",))),
    *(
        Row(label, ("journal-check", *argv), usage("No such command 'journal-check'"))
        for label, argv in numbered("journal-check", JOURNAL_CHECK_ARGVS)
    ),
)
"""`contract_am`'s commands, in order."""

RUN_ROWS = (
    Row("help", ("run", "--help"), help_text("--board", "--detach", "--story", "--verify", absent=("--engine", "verify-from-env"))),
    Row("no-prefix", ("run", "--card", "{s1}", "--repo-dir", "{root}", "--base-branch", "main"), usage("--branch-prefix")),
    *(
        Row(label, ("run", *targets, "--repo-dir", "{root}", "--branch-prefix", "m2"), usage(word))
        for label, (targets, word) in numbered("run-target", RUN_TARGETS)
    ),
    *(
        Row(label, ("run", *targets, "--repo-dir", "{root}"), usage(word))
        for label, (targets, word) in numbered("board-target", BOARD_TARGETS)
    ),
    *(
        Row(label, ("run", *targets, "--repo-dir", "{root}"), usage(word, absent=("No such option",)))
        for label, (targets, word) in numbered("story-usage", STORY_TARGETS)
    ),
    *(
        Row(label, (*command, "--repo-dir", "{root}", "--engine", value), usage("--engine"))
        for label, (command, value) in numbered("engine-flag", [(command, value) for command in ENGINE_COMMANDS for value in ENGINE_VALUES])
    ),
    *(
        Row(label, ("run", *targets, "--detach", "--repo-dir", "{root}"), usage("detached"))
        for label, targets in numbered("detach-dry-run", DETACH_TARGETS)
    ),
    Row("verify-env-unset", FROM_ENV, usage("unset")),
    *(
        Row(label, FROM_ENV, usage(absent=("SECRET",)), switches=((VERIFY_VARIABLE, raw),))
        for label, raw in numbered("verify-env-bad", BAD_VERIFY_VALUES)
    ),
    Row("verify-env-and-verify", (*FROM_ENV, "--verify", "x"), usage("exclusive"), switches=((VERIFY_VARIABLE, '["a"]'),)),
    Row(
        "isolation-unknown",
        (
            "run",
            "--milestone",
            "{M}",
            "--repo-dir",
            "{root}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--isolation",
            "bogus",
        ),
        usage(),
    ),
    *(
        Row(label, _m3("--card", TABLE_CARD, *(f"--harness-timeout={value}" for value in values)), usage("--harness-timeout"))
        for label, values in numbered("timeout-bad", BAD_TIMEOUTS)
    ),
    *(
        Row(label, (*_m3(*targets), "--harness-timeout=resolve=600"), usage("--harness-timeout", *TASK_AGENT_PHASES))
        for label, targets in numbered("timeout-unknown-phase", UNKNOWN_PHASE_TARGETS)
    ),
    Row("timeout-milestone-resolve", (*_m3("--milestone", "M"), "--harness-timeout=bogus=600"), usage(*MILESTONE_AGENT_PHASES)),
    *(
        Row(label, (*_m3("--milestone", "M", "--dry-run"), f"--harness-timeout={value}"), usage("--harness-timeout"))
        for label, value in numbered("timeout-dry-run", DRY_RUN_TIMEOUTS)
    ),
    Row("timeout-after-target", (*_m3("--card", TABLE_CARD, "--milestone", "M"), "--harness-timeout=abc"), usage("both")),
    Row("non-uuid-card", ("run", "--card", "nope", *ROOT_ARGS), refusal("BoardError", "nope")),
    Row("unknown-card", ("run", "--card", "{unknown}", *ROOT_ARGS), refusal("BoardError", "{unknown}")),
    Row("parentless", ("run", "--card", "{loose}", *ROOT_ARGS), refusal("ParentlessCardError", "{loose}")),
    Row("parentless-detach", ("run", "--card", "{loose}", *ROOT_ARGS, "--detach"), refusal("ParentlessCardError", "{loose}")),
    Row(
        "repo-dir-missing",
        (
            "run",
            "--card",
            "{s1}",
            "--repo-dir",
            "{missing}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--verify",
            VERIFY,
            "--isolation",
            "none",
        ),
        refusal("RepoDirError", "missing"),
    ),
    Row(
        "unknown-milestone",
        ("run", "--milestone", "Milestone 404", "--dry-run", *ROOT_ARGS),
        refusal("MilestoneNotFoundError", "Milestone 404"),
    ),
    Row(
        "dry-run-missing-repo",
        (
            "run",
            "--milestone",
            "{M}",
            "--dry-run",
            "--repo-dir",
            "{missing}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--verify",
            VERIFY,
            "--isolation",
            "none",
        ),
        refusal("RepoDirError", "missing"),
        probe=True,
    ),
    Row(
        "dry-run-no-board",
        (
            "run",
            "--milestone",
            "{M}",
            "--dry-run",
            "--repo-dir",
            "{git_only}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--verify",
            VERIFY,
            "--isolation",
            "none",
        ),
        refusal("BoardError"),
    ),
    Row("dry-run-creates-nothing", ("run", "--milestone", "{M}", "--dry-run", *ROOT_ARGS), answered(), probe=True),
)
"""`contract_run`'s commands before its held run, in order; none of them starts a run."""

CLAIMED = refusal("ClaimedError", "card {s2} is being driven by run {L}")
"""What a card run of s2 is refused with while run L holds s2."""

AM_EXPECTS = expects_of(AM_ROWS)
"""What each `contract_am` command must show, by label."""

RUN_EXPECTS = {
    **expects_of(RUN_ROWS),
    "claimed": CLAIMED,
    "claimed-detach": CLAIMED,
    "no-verify": answered(1),
    "no-verify-resume": refusal("NotResumableError", "no work in flight", "escalated"),
}
"""What each `contract_run` command must show, by label."""

RUN_CREATED = probed(RUN_ROWS)
"""The `contract_run` commands that must create nothing under the data folder."""


def _alike(value: dict, plain: str, detached: str) -> list[str]:
    entry = entry_of(value, detached)
    return clause(same_refusal(entry_of(value, plain), entry), f"{detached}: {printed(entry)}, expected the same refusal as {plain}")


def contract_run_failures(value: dict) -> list[str]:
    """Every check of `contract_run` the recording fails; empty when it passed."""
    failures = contract_failures(value, RUN_EXPECTS, created=RUN_CREATED)
    failures += _alike(value, "parentless", "parentless-detach")
    failures += _alike(value, "claimed", "claimed-detach")
    data = data_of(entry_of(value, "no-verify"))
    failures += clause(
        data.get("status") == "escalated" and data.get("failed_phase") == "explore" and "blocked=verification" in str(data.get("detail")),
        f"no-verify: data {data}, expected escalated at explore with blocked=verification in its detail",
    )
    return failures


def _places(sandbox: Sandbox, cards: dict) -> dict[str, str]:
    base = sandbox.base
    plain_dir(base)
    return {
        **cards,
        "root": str(sandbox.root),
        "missing": str(missing_dir(base)),
        "git_only": str(git_only_dir(sandbox, base)),
    }


def contract_am(sandbox: Sandbox, pin: Pin) -> dict:
    """Run `am --help` and `am journal-check` with each argv of `am`'s table; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    names = {**cards, "root": str(sandbox.root)}
    for row in AM_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, []), CHECKS["contract_am"])


def contract_run(sandbox: Sandbox, pin: Pin) -> dict:
    """Run every `am run` row; then, while a card run holds s2, a card run of s2 plain and detached; release it; then
    a card run of s3 with no `--verify` and a resume of it; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    log.name("unknown", UNKNOWN_CARD)
    names = {**_places(sandbox, cards), **log.names}
    before = board_state(sandbox), git_state(sandbox)
    for row in RUN_ROWS:
        log.row(row, names)
    process, holds, held = held_card_run(sandbox, pin, cards["s2"])
    log.name("L", held)
    try:
        log.run("claimed", *contract_card_args(sandbox, cards["s2"]))
        log.run("claimed-detach", *contract_card_args(sandbox, cards["s2"]), "--detach")
        holds.release(cards["s2"], HELD)
        log.add("setup-claimed-finish", finish_am(process, contract_card_args(sandbox, cards["s2"])))
    finally:
        stopped(process)
        holds.release_all()
    escalated = log.run(
        "no-verify",
        "run",
        "--card",
        cards["s3"],
        "--repo-dir",
        str(sandbox.root),
        "--base-branch",
        "main",
        "--branch-prefix",
        CONTRACT_PREFIX,
        "--isolation",
        "none",
    )
    log.name("N", run_id_of(escalated))
    log.run("no-verify-resume", *resume_argv(sandbox, log.names["N"]))
    body = contract_body(log, cards, before, recorded_runs(sandbox, pin, [log.names["L"], log.names["N"]]))
    return checked(body, contract_run_failures)


CASES = (
    MilestoneCase(
        "contract_am",
        runs="am --help; am journal-check with each argv of am's table",
        leaves="the help lists the eleven kept commands and no journal-check; each journal-check exits 2 with No such command",
        scenario=contract_am,
        check=partial(contract_failures, expects=AM_EXPECTS),
    ),
    MilestoneCase(
        "contract_run",
        runs="am run --help; every usage table of am's run tests; the refusals by card, milestone and repository; a card "
        "run of s2 plain and detached while s2 is held; a card run of s3 with no --verify, then am resume of it",
        leaves="help offers --board, --detach, --story, --verify, never --engine or --verify-from-env; each usage error exit 2 "
        "with its word; each refusal exit 3 with its type; the dry runs create nothing; the claimed pair refused alike; "
        "no --verify escalates at explore's verification gate and its resume is refused as NotResumableError",
        scenario=contract_run,
        check=contract_run_failures,
    ),
)
"""The family's first two cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name."""
```

`contract_am` reads `CHECKS["contract_am"]` at call time, after the module has finished loading, so the forward
reference is safe.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/scenario/test_contract_run.py -q`
Expected: PASS. Then count the labels:
`uv run python -c "from tests.scenario.contract_run import RUN_EXPECTS, AM_EXPECTS; print(len(AM_EXPECTS), len(RUN_EXPECTS))"`
Expected: `5 88` (`contract_am`: help and four `journal-check-*`; `contract_run`: 84 rows of `RUN_ROWS` and the four
labels after them; `setup-*` labels carry no `Expect`).

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add tests/scenario/contract_run.py tests/scenario/test_contract_run.py
git commit -m "test: the contract_am and contract_run scenarios, checked without am"
```

### Task 4: `contract_reads.py`: `contract_status`, `contract_runs`, `contract_events`, `contract_logs`, `contract_watch`, `contract_backup` (B5-B9, B11)

**Files:**
- Create: `tests/scenario/contract_reads.py`
- Test: `tests/scenario/test_contract_reads.py`

**Interfaces:**
- Consumes (Task 2, `contract_setup`): `CONTRACT_BOARD`, `SECOND_BOARD`, `DATA_FOLDER`, `Row`, `Log`, `add_cards`,
  `answered`, `contract_body`, `contract_failures`, `data_tree`, `done_card_run`, `entry_of`, `expects_of`,
  `help_text`, `missing_dir`, `names_of`, `numbered`, `plain_dir`, `prettied`, `probed`, `refusal`, `repo_file`,
  `run_listed`, `run_shown`, `second_repo`, `usage`; (Task 1) `masking.BACKUP_STAMP`;
  `store_contention.DbLock`, `store_path`; `drive.board_state`, `git_state`, `data_of`, `printed`, `Pin`;
  `milestone_run.MilestoneCase`, `checked`, `recorded_runs`; `detached_run.clause`.
- Produces: `contract_reads.CASES` (names `contract_status`, `contract_runs`, `contract_events`, `contract_logs`,
  `contract_watch`, `contract_backup`, in that order), `SCENARIOS`, `CHECKS`; `STATUS_EXPECTS`, `STATUS_CREATED`,
  `STATUS_PRETTY`, `RUNS_EXPECTS`, `RUNS_CREATED`, `EVENTS_EXPECTS`, `EVENTS_CREATED`, `LOGS_EXPECTS`, `LOGS_CREATED`,
  `WATCH_EXPECTS`, `WATCH_CREATED`, `BACKUP_EXPECTS`, `BACKUP_CREATED`, `BACKUP_PRETTY`; `stamp_near(path, started,
  ended) -> bool`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/scenario/contract_reads.py && uv run xarch where tests/scenario/test_contract_reads.py`
Expected: `support, scenario tier`; `test`, scenario tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/scenario/test_contract_reads.py`:

```python
"""The read commands' contract checks without `am`: each hand-built passing value passes raw and masked, each label's
clause broken alone fails naming the label, and each further clause names its failure."""

import copy
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.scenario.contract_reads import (
    BACKUP_CREATED,
    BACKUP_EXPECTS,
    BACKUP_PRETTY,
    CASES,
    CHECKS,
    EVENTS_CREATED,
    EVENTS_EXPECTS,
    LOGS_CREATED,
    LOGS_EXPECTS,
    RUNS_CREATED,
    RUNS_EXPECTS,
    SCENARIOS,
    STATUS_CREATED,
    STATUS_EXPECTS,
    STATUS_PRETTY,
    WATCH_CREATED,
    WATCH_EXPECTS,
    stamp_near,
)
from tests.scenario.contract_setup import example_value
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-contract_reads-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
SECOND = f"{ROOT}/sandbox/second"
BACKUPS = f"{ROOT}/sandbox/data/agent-manager/backups"

NAMES = ("M", "S", "s1", "s2", "s3", "s4", "loose", "M2", "S2", "t1")
CARDS = {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}
RUN_R = "20261130T120001Z-0a0a0a0a"
RUN_B = "20261130T120002Z-0b0b0b0b"
PLACES = {"R": RUN_R, "B": RUN_B, "root_resolved": PROJECT, "second_resolved": SECOND}


def _ids(*run_ids):
    return {"runs": [{"id": run_id} for run_id in run_ids]}


def _status(run_id, repo_dir=PROJECT):
    return {"run": {"id": run_id, "repo_dir": repo_dir}}


def _status_value():
    data = {
        **{label: _ids(RUN_R) for label in ("scoped-runs", "dotted-runs", "under-lock-runs")},
        **{label: _status(RUN_R) for label in ("scoped-status", "machine-wide-plain", "cwd-latest", "relative-repo", "under-lock")},
        "machine-wide": _status(RUN_B, SECOND),
    }
    return example_value(
        CARDS, PLACES, STATUS_EXPECTS, created=STATUS_CREATED, pretty=STATUS_PRETTY, data=data, observed={"store_created": True}
    )


def _runs_value():
    both = {"runs": [{"id": RUN_B, "project": {"repo_dir": SECOND}}, {"id": RUN_R, "project": {"repo_dir": PROJECT}}]}
    data = {
        "all-projects-no-db": _ids(),
        "empty-unknown": _ids(),
        "all-projects": both,
        "all-projects-missing": _ids(RUN_B, RUN_R),
        "before-other-all": _ids(RUN_R),
    }
    return example_value(CARDS, PLACES, RUNS_EXPECTS, created=RUNS_CREATED, data=data)


def _events_value():
    events = {"events": [{"seq": 1, "gseq": 1, "event": "run_upsert"}]}
    data = {"here": events, "there": copy.deepcopy(events), "escalations-empty-1": {"events": []}, "escalations-empty-2": {"events": []}}
    return example_value(CARDS, PLACES, EVENTS_EXPECTS, created=EVENTS_CREATED, data=data)


def _logs_value():
    return example_value(CARDS, PLACES, LOGS_EXPECTS, created=LOGS_CREATED)


def _watch_value():
    return example_value(CARDS, PLACES, WATCH_EXPECTS, created=WATCH_CREATED)


def _backup_value():
    names = {"b1": f"{ROOT}/sandbox/b1.db", "b2": f"{ROOT}/sandbox/b2.db", "backups": BACKUPS}
    data = {
        "explicit": {"path": names["b1"], "size_bytes": 4096},
        "default": {"path": f"{BACKUPS}/am-20261130T120000Z.db", "size_bytes": 4096},
        "pretty": {"path": names["b2"], "size_bytes": 4096},
    }
    observed = {"size_matches": True, "default_stamp_near": True}
    return example_value(CARDS, names, BACKUP_EXPECTS, created=BACKUP_CREATED, pretty=BACKUP_PRETTY, data=data, observed=observed)


VALUES = {
    "contract_status": (_status_value, STATUS_EXPECTS),
    "contract_runs": (_runs_value, RUNS_EXPECTS),
    "contract_events": (_events_value, EVENTS_EXPECTS),
    "contract_logs": (_logs_value, LOGS_EXPECTS),
    "contract_watch": (_watch_value, WATCH_EXPECTS),
    "contract_backup": (_backup_value, BACKUP_EXPECTS),
}


def _index(value, label):
    return value["observed"]["labels"].index(label)


def _data(value, label):
    return value["commands"][_index(value, label)]["envelope"]["data"]


def test_the_cases_are_named_in_order_and_registered():
    assert [case.name for case in CASES] == list(VALUES)
    assert list(SCENARIOS) == list(CHECKS) == list(VALUES)


@pytest.mark.parametrize("name", list(VALUES))
def test_a_passing_value_passes_raw_and_masked(name):
    value = VALUES[name][0]()

    assert CHECKS[name](value) == []
    assert CHECKS[name](mask(value, ROOT)) == []


@pytest.mark.parametrize(
    "name, label",
    [pytest.param(name, label, id=f"{name}-{label}") for name, (_, expects) in VALUES.items() for label in expects],
)
def test_each_label_s_clause_names_its_label(name, label):
    value = VALUES[name][0]()
    value["commands"][_index(value, label)]["exit_code"] = 99

    assert [failure for failure in CHECKS[name](value) if failure.startswith(f"{label}:")] != []


def _set(path, item):
    def change(value):
        *keys, last = path
        target = value["observed"] if keys == ["observed"] else _data(value, keys[0])
        target[last] = item

    return change


def _other_run_listed(value):
    _data(value, "scoped-runs")["runs"].append({"id": RUN_B})


def _pretty_differs(value):
    value["commands"][_index(value, "machine-wide-pretty")]["envelope"]["error"]["message"] += "!"


def _created(label):
    def change(value):
        value["observed"]["created"][label] = ["agent-manager"]

    return change


def _there_differs(value):
    _data(value, "there")["events"].append({"seq": 2, "gseq": 2, "event": "run_end"})


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("contract_status", _other_run_listed, "scoped-runs:", id="status-another-repo-s-run-listed"),
        pytest.param("contract_status", _set(["machine-wide", "run"], {"id": RUN_R}), "machine-wide:", id="status-machine-wide-wrong-run"),
        pytest.param(
            "contract_status",
            _set(["machine-wide", "run"], {"id": RUN_B, "repo_dir": PROJECT}),
            "machine-wide:",
            id="status-machine-wide-wrong-repo",
        ),
        pytest.param("contract_status", _pretty_differs, "machine-wide-pretty:", id="status-pretty-differs"),
        pytest.param(
            "contract_status",
            _set(["observed", "pretty"], {"machine-wide-pretty": False}),
            "machine-wide-pretty:",
            id="status-not-indented",
        ),
        pytest.param("contract_status", _set(["observed", "store_created"], False), "store_created:", id="status-no-store-made"),
        pytest.param("contract_status", _created("other-repo-reset"), "other-repo-reset:", id="status-a-refusal-that-wrote"),
        pytest.param(
            "contract_runs",
            _set(["all-projects", "runs"], [{"id": RUN_R, "project": {"repo_dir": PROJECT}}]),
            "all-projects:",
            id="runs-one-project-only",
        ),
        pytest.param("contract_runs", _set(["before-other-all", "runs"], []), "before-other-all:", id="runs-before-other-empty"),
        pytest.param("contract_runs", _set(["empty-unknown", "runs"], [{"id": RUN_R}]), "empty-unknown:", id="runs-unknown-repo-not-empty"),
        pytest.param("contract_events", _there_differs, "there:", id="events-working-directory-matters"),
        pytest.param(
            "contract_events",
            _set(["escalations-empty-2", "events"], [{"seq": 1}]),
            "escalations-empty-2:",
            id="events-escalations-not-empty",
        ),
        pytest.param("contract_logs", _created("unknown-repo-3"), "unknown-repo-3:", id="logs-follow-created-something"),
        pytest.param("contract_watch", _created("all-before"), "all-before:", id="watch-all-made-the-store"),
        pytest.param("contract_backup", _set(["observed", "size_matches"], False), "explicit:", id="backup-size-differs"),
        pytest.param("contract_backup", _set(["explicit", "path"], f"{ROOT}/sandbox/other.db"), "explicit:", id="backup-wrong-path"),
        pytest.param("contract_backup", _set(["observed", "default_stamp_near"], False), "default:", id="backup-stamp-far"),
        pytest.param("contract_backup", _set(["default", "path"], f"{ROOT}/sandbox/am-x.db"), "default:", id="backup-default-elsewhere"),
        pytest.param("contract_backup", _created("no-database"), "no-database:", id="backup-made-the-data-folder"),
    ],
)
def test_each_further_clause_names_its_failure(name, change, start):
    value = VALUES[name][0]()
    change(value)

    failures = CHECKS[name](value)

    assert [failure for failure in failures if failure.startswith(start)] != [], failures


@pytest.mark.parametrize(
    "path, expected",
    [
        pytest.param("/d/agent-manager/backups/am-20261130T120005Z.db", True, id="inside the window"),
        pytest.param("/d/agent-manager/backups/am-20261130T120000Z.db", True, id="the first second of the window"),
        pytest.param("/d/agent-manager/backups/am-20261130T115959Z.db", False, id="before the command"),
        pytest.param("/d/agent-manager/backups/am-20261130T120011Z.db", False, id="after the command"),
        pytest.param("/d/agent-manager/backups/am-<stamp>.db", False, id="already masked"),
        pytest.param(None, False, id="no path"),
    ],
)
def test_stamp_near_wants_the_stamp_between_the_two_readings(path, expected):
    started = datetime(2026, 11, 30, 12, 0, 0, 400000, tzinfo=UTC)
    ended = datetime(2026, 11, 30, 12, 0, 10, 900000, tzinfo=UTC)

    assert stamp_near(path, started, ended) is expected
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_contract_reads.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.contract_reads'`.

- [ ] **Step 4: Write `contract_reads.py`**

Create `tests/scenario/contract_reads.py`:

```python
"""The read commands' contract: `contract_status`, `contract_runs`, `contract_events`, `contract_logs`,
`contract_watch` and `contract_backup`.

Re-expresses the command-contract subset of the pinned `am`'s `tests/test_cli.py` about `status`, `runs`, `events`,
`logs`, `watch` and `backup`, most of `tests/test_cli_read_only.py`, and `tests/test_cli_backup.py`. Each table is
copied from the `am` test its docstring names. A second repository's run shares the one store (`second_repo`), so a
run of one repository can be asked for from the other. Every refusal here is an envelope at exit 3; the only usage
errors are `events --repo-dir` and `watch --since-seq abc`. Probed commands must create nothing under the data folder.
"""

from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from tests.scenario.contract_setup import (
    CONTRACT_BOARD,
    DATA_FOLDER,
    SECOND_BOARD,
    Log,
    Row,
    add_cards,
    answered,
    contract_body,
    contract_failures,
    data_tree,
    done_card_run,
    entry_of,
    expects_of,
    help_text,
    missing_dir,
    names_of,
    numbered,
    plain_dir,
    prettied,
    probed,
    refusal,
    repo_file,
    run_listed,
    run_shown,
    second_repo,
    usage,
)
from tests.scenario.detached_run import clause
from tests.scenario.drive import Pin, board_state, data_of, git_state, printed
from tests.scenario.masking import BACKUP_STAMP
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs
from tests.scenario.sandbox import Sandbox
from tests.scenario.store_contention import DbLock, store_path

STORE_ENTRY = f"{DATA_FOLDER}/am.db"
"""`am`'s store as `data_tree` names it."""

MACHINE_WIDE = "is not in the projection (`agent-manager runs --all-projects` lists the ones that are)"
"""The end of the `UnknownRunError` message of a read that names no repository."""

EVENTS_UNKNOWN = f"run 'no-such-run' {MACHINE_WIDE}"
"""`am`'s `EVENTS_UNKNOWN_MESSAGE`: `events` and `watch` of a run no repository recorded."""

WATCH_PROJECT_WITH_RUN = "--project cannot be combined with RUN"
WATCH_PROJECT_WITH_ALL = "--project cannot be combined with --all or --all-projects"
WATCH_EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project: `am watch RUN_ID` reads one run, `am watch --all` "
    "every run of every project, `am watch --project PATH` one repository's runs"
)
WATCH_SINCE_SEQ_EXCLUSIVE = (
    "--from-now and --since-seq are exclusive: --from-now starts at head, --since-seq resumes after a cursor you already "
    "hold; give one of them"
)
"""`am`'s watch refusal messages, as its tests name them."""


def _places(sandbox: Sandbox) -> dict[str, str]:
    base, root = sandbox.base, sandbox.root
    return {
        "base": str(base),
        "root": str(root),
        "plain": str(plain_dir(base)),
        "missing": str(missing_dir(base)),
        "repo_file": str(repo_file(base)),
        "dotted": f"{root}/../{root.name}",
        "second_root": str(base / "second"),
    }


def _lists(value: dict, label: str, *names: str) -> list[str]:
    entry, known = entry_of(value, label), names_of(value)
    expected = [known.get(name) for name in names]
    return clause(run_listed(entry) == expected, f"{label}: {printed(entry)}, expected the runs {expected}")


def _shows(value: dict, label: str, name: str) -> list[str]:
    entry = entry_of(value, label)
    expected = names_of(value).get(name)
    return clause(run_shown(entry) == expected, f"{label}: {printed(entry)}, expected run {expected}")


def _setup_run(log: Log, sandbox: Sandbox, card: str, name: str) -> str:
    entry, run_id = done_card_run(sandbox, log.pin, card)
    log.add(f"setup-{name}", entry)
    return log.name(name, run_id)


OTHER_REPO_ARGVS = (("status", "{B}"), ("logs", "{B}", "{t1}"), ("resume", "{B}"), ("reset", "{B}"), ("cancel", "{B}"), ("pause", "{B}"))
"""`test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written`'s table, with B the second repository's run:
each is run as `am <argv> --repo-dir <root>`."""

NO_RUNS_LATEST = Row("no-runs-latest", ("status", "--repo-dir", "{second_root}"), refusal("UnknownRunError", "most recent"))
"""`am status` of a repository with no run, before the second repository's run exists."""

STATUS_ROWS = (
    Row("help", ("status", "--help"), help_text("--help")),
    Row("unknown-run", ("status", "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run", "{root_resolved}")),
    Row("missing-repo-status", ("status", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing"), probe=True),
    Row("missing-repo-runs", ("runs", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing"), probe=True),
    Row("missing-repo-run", ("status", "{R}", "--repo-dir", "{missing}"), refusal("RepoDirError"), probe=True),
    Row("file-repo-status", ("status", "--repo-dir", "{repo_file}"), refusal("RepoDirError")),
    Row("file-repo-runs", ("runs", "--repo-dir", "{repo_file}"), refusal("RepoDirError")),
    Row(
        "unknown-repo-run",
        ("status", "nope", "--repo-dir", "{plain}"),
        refusal("UnknownRunError", "is not in the projection for"),
        probe=True,
    ),
    Row("unknown-repo-latest", ("status", "--repo-dir", "{plain}"), refusal("UnknownRunError", "no run has been recorded for"), probe=True),
    *(
        Row(
            f"other-repo-{argv[0]}",
            (*argv, "--repo-dir", "{root}"),
            refusal("UnknownRunError", "run '{B}' is not in the projection"),
            probe=True,
        )
        for argv in OTHER_REPO_ARGVS
    ),
    Row("scoped-runs", ("runs", "--repo-dir", "{root}"), answered()),
    Row("scoped-status", ("status", "--repo-dir", "{root}"), answered()),
    Row("dotted-runs", ("runs", "--repo-dir", "{dotted}"), answered()),
    Row("machine-wide", ("status", "{B}"), answered(), cwd="{root}"),
    Row("machine-wide-plain", ("status", "{R}"), answered(), cwd="{plain}"),
    Row("machine-wide-unknown", ("status", "no-such-run"), refusal("UnknownRunError", MACHINE_WIDE), cwd="{plain}"),
    Row("machine-wide-pretty", ("status", "no-such-run", "--pretty"), refusal("UnknownRunError", MACHINE_WIDE), cwd="{plain}", pretty=True),
    Row("cwd-latest", ("status",), answered(), cwd="{root}"),
    Row("relative-repo", ("status", "{R}", "--repo-dir", "."), answered(), cwd="{root}"),
    Row(
        "relative-repo-other",
        ("status", "{B}", "--repo-dir", "."),
        refusal("UnknownRunError", "run '{B}' is not in the projection for"),
        cwd="{root}",
    ),
)
"""`contract_status`'s commands once both runs exist, in order."""

LOCKED_ROWS = (
    Row("under-lock", ("status", "{R}", "--repo-dir", "{root}"), answered()),
    Row("under-lock-runs", ("runs", "--repo-dir", "{root}"), answered()),
)
"""`contract_status`'s reads while another process holds `am.db`'s write lock."""

STATUS_EXPECTS = expects_of((NO_RUNS_LATEST, *STATUS_ROWS, *LOCKED_ROWS))
STATUS_CREATED = probed(STATUS_ROWS)
STATUS_PRETTY = prettied(STATUS_ROWS)


def contract_status_failures(value: dict) -> list[str]:
    """Every check of `contract_status` the recording fails; empty when it passed."""
    failures = contract_failures(value, STATUS_EXPECTS, created=STATUS_CREATED, pretty=STATUS_PRETTY)
    for label in ("scoped-runs", "dotted-runs", "under-lock-runs"):
        failures += _lists(value, label, "R")
    for label, name in (
        ("scoped-status", "R"),
        ("machine-wide", "B"),
        ("machine-wide-plain", "R"),
        ("cwd-latest", "R"),
        ("relative-repo", "R"),
        ("under-lock", "R"),
    ):
        failures += _shows(value, label, name)
    machine = entry_of(value, "machine-wide")
    second = names_of(value).get("second_resolved")
    failures += clause(
        (data_of(machine).get("run") or {}).get("repo_dir") == second, f"machine-wide: {printed(machine)}, expected repo_dir {second}"
    )
    pretty, plain = entry_of(value, "machine-wide-pretty"), entry_of(value, "machine-wide-unknown")
    failures += clause(
        pretty["envelope"] == plain["envelope"], f"machine-wide-pretty: {printed(pretty)}, expected the envelope of machine-wide-unknown"
    )
    store = value["observed"].get("store_created")
    failures += clause(store is True, f"store_created: {store!r}, expected am.db made by the first run and absent before it")
    return failures


def contract_status(sandbox: Sandbox, pin: Pin) -> dict:
    """Run R (s1) here and B (t1) in a second repository; ask `am status` and `am runs` for each from the wrong
    repository, a missing one, a file, an empty folder and no repository at all, and under another process's write
    lock; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    second = second_repo(sandbox, sandbox.base)
    cards.update(add_cards(second, SECOND_BOARD))
    places = _places(sandbox)
    log = Log(sandbox, pin)
    log.name("root_resolved", str(sandbox.root.resolve()))
    log.name("second_resolved", str(second.root.resolve()))
    before = board_state(sandbox), git_state(sandbox)
    log.row(NO_RUNS_LATEST, {**cards, **places})
    store_before = STORE_ENTRY in data_tree(sandbox)
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    store_after = STORE_ENTRY in data_tree(sandbox)
    run_b = _setup_run(log, second, cards["t1"], "B")
    names = {**cards, **places, **log.names}
    for row in STATUS_ROWS:
        log.row(row, names)
    lock = DbLock(store_path(sandbox), sandbox.env)
    try:
        lock.take()
        for row in LOCKED_ROWS:
            log.row(row, names)
        lock.release()
    finally:
        lock.close()
    runs = recorded_runs(sandbox, pin, [run_r]) + recorded_runs(second, pin, [run_b])
    body = contract_body(log, cards, before, runs, store_created=not store_before and store_after)
    return checked(body, contract_status_failures)


ALL_PROJECTS_NO_DB = Row("all-projects-no-db", ("runs", "--all-projects"), answered(), probe=True)
"""`am runs --all-projects` before any store exists."""

RUNS_ROWS = (
    Row("help", ("runs", "--help"), help_text("--help")),
    Row("empty-unknown", ("runs", "--repo-dir", "{plain}"), answered(), probe=True),
    Row("limit-zero", ("runs", "--repo-dir", "{root}", "--limit", "0"), refusal("CliError", "--limit must be at least 1, got 0")),
    Row("before-without-limit", ("runs", "--repo-dir", "{root}", "--before", "{R}"), refusal("CliError", "--before requires --limit")),
    Row(
        "before-neither",
        ("runs", "--repo-dir", "{root}", "--limit", "1", "--before", "not-a-run"),
        refusal("UnknownRunError", "is neither a run id nor an ISO 8601 timestamp"),
    ),
    Row(
        "before-no-project",
        ("runs", "--repo-dir", "{plain}", "--limit", "1", "--before", "{R}"),
        refusal("UnknownRunError", "run '{R}' is not in the projection for"),
    ),
    Row("all-projects", ("runs", "--all-projects", "--repo-dir", "{root}"), answered(), probe=True),
    Row("all-projects-missing", ("runs", "--all-projects", "--repo-dir", "{missing}"), answered()),
    Row(
        "before-other",
        ("runs", "--limit", "1", "--before", "{B}", "--repo-dir", "{root}"),
        refusal("UnknownRunError", "run '{B}' is not in the projection for"),
    ),
    Row("before-other-all", ("runs", "--limit", "1", "--before", "{B}", "--repo-dir", "{root}", "--all-projects"), answered()),
)
"""`contract_runs`'s commands once both runs exist, in order."""

RUNS_EXPECTS = expects_of((ALL_PROJECTS_NO_DB, *RUNS_ROWS))
RUNS_CREATED = probed((ALL_PROJECTS_NO_DB, *RUNS_ROWS))


def contract_runs_failures(value: dict) -> list[str]:
    """Every check of `contract_runs` the recording fails; empty when it passed."""
    failures = contract_failures(value, RUNS_EXPECTS, created=RUNS_CREATED)
    failures += _lists(value, "all-projects-no-db")
    failures += _lists(value, "empty-unknown")
    failures += _lists(value, "all-projects-missing", "B", "R")
    failures += _lists(value, "before-other-all", "R")
    entry, known = entry_of(value, "all-projects"), names_of(value)
    pairs = [(row.get("id"), (row.get("project") or {}).get("repo_dir")) for row in data_of(entry).get("runs") or []]
    expected = [(known.get("B"), known.get("second_resolved")), (known.get("R"), known.get("root_resolved"))]
    failures += clause(pairs == expected, f"all-projects: {printed(entry)}, expected B then R with their repositories {expected}")
    return failures


def contract_runs(sandbox: Sandbox, pin: Pin) -> dict:
    """`am runs --all-projects` before any store; run R here and B in a second repository; then `am runs` with each
    refused or scoped option; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    second = second_repo(sandbox, sandbox.base)
    cards.update(add_cards(second, SECOND_BOARD))
    places = _places(sandbox)
    log = Log(sandbox, pin)
    log.name("root_resolved", str(sandbox.root.resolve()))
    log.name("second_resolved", str(second.root.resolve()))
    before = board_state(sandbox), git_state(sandbox)
    log.row(ALL_PROJECTS_NO_DB, {**cards, **places})
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    run_b = _setup_run(log, second, cards["t1"], "B")
    names = {**cards, **places, **log.names}
    for row in RUNS_ROWS:
        log.row(row, names)
    runs = recorded_runs(sandbox, pin, [run_r]) + recorded_runs(second, pin, [run_b])
    return checked(contract_body(log, cards, before, runs), contract_runs_failures)


LIMITS = ("0", "-1")
"""`test_events_rejects_limit_below_one_before_opening_the_db`'s values."""

AFTER_SEQS = ("-1", "-100")
"""`test_events_rejects_negative_after_seq_before_opening_the_db`'s values."""

UNKNOWN_BEFORE_SEQ = (("--before-seq", "5"), ("--before-seq", "5", "--limit", "1"))
"""The `--before-seq` rows of `test_events_tail_and_before_seq_of_an_unknown_run_refuse` (its `--tail 2` row is
`tail-unknown`)."""

TAILS = ("0", "-1")
BEFORE_SEQS = ("0", "-5")
"""`test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db`'s values, by flag."""

PAGING = (
    (("--tail", "5", "--after-seq", "3"), "--tail cannot be combined with --after-seq"),
    (("--tail", "5", "--after-seq", "0"), "--tail cannot be combined with --after-seq"),
    (("--tail", "5", "--before-seq", "9"), "--tail cannot be combined with --before-seq"),
    (("--tail", "5", "--limit", "2"), "--tail cannot be combined with --limit"),
    (("--before-seq", "9", "--after-seq", "3"), "--before-seq cannot be combined with --after-seq"),
    (("--before-seq", "9", "--after-seq", "0"), "--before-seq cannot be combined with --after-seq"),
    (("--tail", "5", "--before-seq", "9", "--after-seq", "3", "--limit", "2"), "--tail cannot be combined with --after-seq"),
)
"""`test_events_rejects_conflicting_paging_flags_before_opening_the_db`'s table, `(flags, message)`."""

VALUE_FIRST = (
    (("--tail", "0", "--limit", "2"), "--tail must be at least 1, got 0"),
    (("--before-seq", "0", "--after-seq", "3"), "--before-seq must be at least 1, got 0"),
    (("--tail", "5", "--limit", "0"), "--limit must be at least 1, got 0"),
    (("--tail", "0", "--after-seq", "-1"), "--after-seq must be 0 or more, got -1"),
)
"""`test_events_value_checks_come_before_combination_checks`'s table, `(flags, message)`."""

FORMS = (
    (("{R}", "--escalations"), "--escalations cannot be combined with RUN"),
    ((), "RUN is required unless --escalations is given"),
    (("--after-seq", "3"), "RUN is required unless --escalations is given"),
    (("--project", "."), "--project requires --escalations"),
    (("{R}", "--project", "."), "--project requires --escalations"),
    (("--escalations", "--tail", "1"), "--escalations cannot be combined with --tail"),
    (("--escalations", "--before-seq", "5"), "--escalations cannot be combined with --before-seq"),
    (("--escalations", "--tail", "1", "--before-seq", "5"), "--escalations cannot be combined with --tail"),
    (("--escalations", "--limit", "0"), "--limit must be at least 1, got 0"),
    (("--escalations", "--after-seq", "-1"), "--after-seq must be 0 or more, got -1"),
    (("--escalations", "--limit", "0", "--tail", "1"), "--limit must be at least 1, got 0"),
    (("{R}", "--escalations", "--tail", "0"), "--tail must be at least 1, got 0"),
    (("{R}", "--escalations", "--tail", "5", "--after-seq", "3"), "--escalations cannot be combined with RUN"),
    (("{R}", "--project", ".", "--tail", "5", "--limit", "2"), "--project requires --escalations"),
)
"""`test_events_refuses_a_bad_form_before_opening_the_db`'s table, `(argv, message)`, with R for `EVENTS_RUN_A`."""

ESCALATIONS_EMPTY = tuple(
    Row(label, argv, answered(), cwd="{plain}", probe=True)
    for label, argv in numbered("escalations-empty", (("events", "--escalations"), ("events", "--escalations", "--project", "{plain}")))
)
"""`am events --escalations`, machine-wide and of an unknown repository, before any run."""

EVENTS_ROWS = (
    Row("help", ("events", "--help"), help_text("--help")),
    Row("here", ("events", "{R}"), answered(), cwd="{root}"),
    Row("there", ("events", "{R}"), answered(), cwd="{plain}"),
    Row("repo-dir", ("events", "{R}", "--repo-dir", "{root}"), usage()),
    Row("unknown-run", ("events", "no-such-run"), refusal("UnknownRunError", EVENTS_UNKNOWN), probe=True),
    *(
        Row(label, ("events", "{R}", "--limit", limit), refusal("CliError", f"--limit must be at least 1, got {limit}"))
        for label, limit in numbered("limit-zero", LIMITS)
    ),
    *(
        Row(label, ("events", "{R}", "--after-seq", seq), refusal("CliError", f"--after-seq must be 0 or more, got {seq}"))
        for label, seq in numbered("after-seq-negative", AFTER_SEQS)
    ),
    Row("tail-unknown", ("events", "no-such-run", "--tail", "2"), refusal("UnknownRunError", EVENTS_UNKNOWN)),
    *(
        Row(label, ("events", "no-such-run", *flags), refusal("UnknownRunError", EVENTS_UNKNOWN))
        for label, flags in numbered("before-seq-unknown", UNKNOWN_BEFORE_SEQ)
    ),
    *(
        Row(label, ("events", "{R}", "--tail", tail), refusal("CliError", f"--tail must be at least 1, got {tail}"))
        for label, tail in numbered("tail-zero", TAILS)
    ),
    *(
        Row(label, ("events", "{R}", "--before-seq", seq), refusal("CliError", f"--before-seq must be at least 1, got {seq}"))
        for label, seq in numbered("before-seq-zero", BEFORE_SEQS)
    ),
    *(Row(label, ("events", "{R}", *flags), refusal("CliError", message)) for label, (flags, message) in numbered("paging", PAGING)),
    *(
        Row(label, ("events", "{R}", *flags), refusal("CliError", message))
        for label, (flags, message) in numbered("value-before-combination", VALUE_FIRST)
    ),
    *(Row(label, ("events", *argv), refusal("CliError", message)) for label, (argv, message) in numbered("form", FORMS)),
)
"""`contract_events`'s commands once R exists, in order."""

EVENTS_EXPECTS = expects_of((*ESCALATIONS_EMPTY, *EVENTS_ROWS))
EVENTS_CREATED = probed((*ESCALATIONS_EMPTY, *EVENTS_ROWS))


def contract_events_failures(value: dict) -> list[str]:
    """Every check of `contract_events` the recording fails; empty when it passed."""
    failures = contract_failures(value, EVENTS_EXPECTS, created=EVENTS_CREATED)
    here, there = entry_of(value, "here"), entry_of(value, "there")
    failures += clause(there["envelope"] == here["envelope"], f"there: {printed(there)}, expected the envelope of here")
    for row in ESCALATIONS_EMPTY:
        entry = entry_of(value, row.label)
        failures += clause(data_of(entry).get("events") == [], f"{row.label}: {printed(entry)}, expected no events")
    return failures


def contract_events(sandbox: Sandbox, pin: Pin) -> dict:
    """`am events --escalations` before any run; run R; then `am events` from two folders and with each refused
    option; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    for row in ESCALATIONS_EMPTY:
        log.row(row, {**cards, **places})
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    names = {**cards, **places, **log.names}
    for row in EVENTS_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r])), contract_events_failures)


UNKNOWN_REPO_EXTRAS = ((), ("--phase", "verify"), ("--follow",))
"""`test_logs_on_an_unknown_repo_refuses_and_creates_nothing`'s table: each is run as `am logs nope card --repo-dir
<plain> <extra>`."""

LOGS_ROWS = (
    Row("help", ("logs", "--help"), help_text("--help")),
    Row("unknown-run", ("logs", "no-such-run", "{s1}", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run")),
    *(
        Row(
            label,
            ("logs", "nope", "card", "--repo-dir", "{plain}", *extra),
            refusal("UnknownRunError", "run 'nope' is not in the projection"),
            probe=True,
        )
        for label, extra in numbered("unknown-repo", UNKNOWN_REPO_EXTRAS)
    ),
    Row("unknown-card", ("logs", "{R}", "{s2}", "--repo-dir", "{root}"), refusal("UnknownCardError", "{s2}", "{R}")),
    Row(
        "unknown-phase",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--phase", "reveiw"),
        refusal("UnknownPhaseError", "reveiw", "implement"),
    ),
    Row(
        "unknown-attempt",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--phase", "explore", "--attempt", "9"),
        refusal("UnknownAttemptError", "9"),
    ),
    Row("repo-dir-missing", ("logs", "{R}", "{s1}", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing")),
    Row(
        "step-no-attempt",
        ("logs", "{R}", "{s1}", "--phase", "docs_commit", "--repo-dir", "{root}"),
        refusal("UnknownAttemptError", "has no recorded attempt yet"),
    ),
    *(
        Row(
            label,
            ("logs", "{R}", "{s1}", "--phase", "verify", "--repo-dir", "{root}", "--attempt", attempt),
            refusal("UnknownAttemptError", "recorded attempts: 1"),
        )
        for label, attempt in numbered("step-names-attempts", ("7", "0"))
    ),
    Row(
        "since-offset-no-follow",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--since-offset", "0"),
        refusal("CliError", "--since-offset needs --follow"),
    ),
    Row(
        "since-offset-negative",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--follow", "--since-offset", "-1"),
        refusal("CliError", "--since-offset must be 0 or more, got -1"),
    ),
)
"""`contract_logs`'s commands once R exists, in order."""

LOGS_EXPECTS = expects_of(LOGS_ROWS)
LOGS_CREATED = probed(LOGS_ROWS)


def contract_logs(sandbox: Sandbox, pin: Pin) -> dict:
    """Run R (s1); then `am logs` of an unknown run, repository, card, phase and attempt, and each refused option;
    return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    names = {**cards, **places, **log.names}
    for row in LOGS_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r])), CHECKS["contract_logs"])


PATH_LIKE = ("../escape", "a/b", ".", "..", "")
"""`test_watch_path_like_run_ids_are_unknown_runs`'s run ids."""

SELECTORS = (
    (("no-such-run", "--project", "."), WATCH_PROJECT_WITH_RUN),
    (("no-such-run", "--project", ".", "--all"), WATCH_PROJECT_WITH_RUN),
    (("no-such-run", "--project", ".", "--since", "-1"), WATCH_PROJECT_WITH_RUN),
    (("--project", ".", "--all"), WATCH_PROJECT_WITH_ALL),
    (("--project", ".", "--all-projects"), WATCH_PROJECT_WITH_ALL),
    (("--project", ".", "--all", "--since", "-1"), WATCH_PROJECT_WITH_ALL),
    (("run-a", "--all-projects"), WATCH_EXACTLY_ONE),
    (("run-a", "--all"), WATCH_EXACTLY_ONE),
    ((), WATCH_EXACTLY_ONE),
    (("--since", "-1"), WATCH_EXACTLY_ONE),
    (("--since", "3"), WATCH_EXACTLY_ONE),
)
"""`test_watch_selector_refusals`'s table, `(argv, message)`, one-shot."""

FOLLOW_REFUSED = (
    (("../escape",), "UnknownRunError"),
    (("{R}", "--since", "-1"), "CliError"),
    (("--all", "{R}"), "CliError"),
    ((), "CliError"),
    (("{R}", "--project", "{root}"), "CliError"),
    (("--project", "{root}", "--all-projects"), "CliError"),
)
"""`test_watch_follow_refusal_prints_envelope_and_no_stream`'s further argvs, `(argv, error type)`, each run with
`--follow`."""

FROM_NOW_SINCE = (
    ("{R}", "--from-now", "--since", "0"),
    ("{R}", "--from-now", "--since", "2"),
    ("--all", "--from-now", "--since", "0"),
    ("--project", "{root}", "--from-now", "--since", "0"),
)
"""`test_watch_from_now_refused_with_since`'s argvs, each run with `--follow`."""

SINCE_SEQ_SELECTORS = (("{R}",), ("--all",), ("--project", "{root}"))
"""The selectors of `test_watch_from_now_refused_with_since_seq` and `test_watch_since_seq_negative_refused`."""

FROM_NOW_KEPT = (
    (("no-such-run", "--from-now"), "UnknownRunError"),
    (("../escape", "--from-now"), "UnknownRunError"),
    (("{R}", "--all", "--from-now"), "CliError"),
    (("{R}", "--project", "{root}", "--from-now"), "CliError"),
)
"""`test_watch_from_now_keeps_existing_refusals_and_since_zero`'s refused argvs, `(argv, error type)`, each run with
`--follow`."""

ALL_BEFORE = Row("all-before", ("watch", "--all"), answered(), probe=True)
"""`am watch --all` before any store exists."""

WATCH_ROWS = (
    Row("help", ("watch", "--help"), help_text("--help")),
    Row("unknown-run", ("watch", "no-such-run"), refusal("UnknownRunError", EVENTS_UNKNOWN), probe=True),
    *(
        Row(label, ("watch", run_id), refusal("UnknownRunError", f"run {run_id!r} is not in the projection"))
        for label, run_id in numbered("path-like", PATH_LIKE)
    ),
    Row("since-negative", ("watch", "{R}", "--since", "-1"), refusal("CliError", "--since must be 0 or more, got -1")),
    *(Row(label, ("watch", *argv), refusal("CliError", message)) for label, (argv, message) in numbered("selector", SELECTORS)),
    Row("follow-unknown", ("watch", "no-such-run", "--follow"), refusal("UnknownRunError", EVENTS_UNKNOWN)),
    *(Row(label, ("watch", *argv, "--follow"), refusal(kind)) for label, (argv, kind) in numbered("follow-refused", FOLLOW_REFUSED)),
    *(
        Row(label, ("watch", *argv, "--follow"), refusal("CliError", "--from-now", "--since", "exclusive"))
        for label, argv in numbered("from-now-since", FROM_NOW_SINCE)
    ),
    *(
        Row(label, ("watch", *selector, "--from-now", "--since-seq", seq, "--follow"), refusal("CliError", WATCH_SINCE_SEQ_EXCLUSIVE))
        for label, (selector, seq) in numbered(
            "from-now-since-seq", [(selector, seq) for selector in SINCE_SEQ_SELECTORS for seq in ("0", "2")]
        )
    ),
    *(Row(label, ("watch", *argv, "--follow"), refusal(kind)) for label, (argv, kind) in numbered("from-now-kept", FROM_NOW_KEPT)),
    Row("since-zero", ("watch", "{R}", "--since", "0"), answered()),
    *(
        Row(label, ("watch", *selector, "--since-seq", "-1"), refusal("CliError", "--since-seq must be 0 or more, got -1"))
        for label, selector in numbered("since-seq-negative", SINCE_SEQ_SELECTORS)
    ),
    Row("since-seq-not-int", ("watch", "--all", "--since-seq", "abc"), usage()),
)
"""`contract_watch`'s commands once R exists, in order; a refused `--follow` prints one envelope and no stream."""

WATCH_EXPECTS = expects_of((ALL_BEFORE, *WATCH_ROWS))
WATCH_CREATED = probed((ALL_BEFORE, *WATCH_ROWS))


def contract_watch(sandbox: Sandbox, pin: Pin) -> dict:
    """`am watch --all` before any store; run R (s1); then `am watch` with every refused selector and option, one-shot
    and following; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    log.row(ALL_BEFORE, {**cards, **places})
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    names = {**cards, **places, **log.names}
    for row in WATCH_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r])), CHECKS["contract_watch"])


BACKUP_FIRST = (
    Row("help", ("backup", "--help"), help_text("--help")),
    Row("no-database", ("backup", "--out", "{base}/b0.db"), refusal("BackupRefusedError", "no_database"), probe=True),
)
"""`contract_backup`'s commands before any store exists."""

BACKUP_ROWS = (
    Row("explicit", ("backup", "--out", "{b1}"), answered()),
    Row("exists", ("backup", "--out", "{b1}"), refusal("BackupRefusedError", "target_exists")),
    Row("no-target-dir", ("backup", "--out", "{missing}/b.db"), refusal("BackupRefusedError", "no_target_dir")),
)
"""`contract_backup`'s commands once R exists, before the default target."""

BACKUP_PRETTY_ROW = Row("pretty", ("backup", "--out", "{b2}", "--pretty"), answered(), pretty=True)
"""The last command: a backup whose envelope is printed indented."""

BACKUP_EXPECTS = {**expects_of((*BACKUP_FIRST, *BACKUP_ROWS)), "default": answered(), **expects_of((BACKUP_PRETTY_ROW,))}
BACKUP_CREATED = probed(BACKUP_FIRST)
BACKUP_PRETTY = prettied((BACKUP_PRETTY_ROW,))


def stamp_near(path: object, started: datetime, ended: datetime) -> bool:
    """Whether `path` ends in `am-<stamp>.db` whose UTC stamp lies from `started`, to the second, to `ended`."""
    found = BACKUP_STAMP.search(str(path)) if isinstance(path, str) else None
    if found is None:
        return False
    stamp = datetime.strptime(found.group(0), "am-%Y%m%dT%H%M%SZ.db").replace(tzinfo=UTC)
    return started.replace(microsecond=0) <= stamp <= ended


def contract_backup_failures(value: dict) -> list[str]:
    """Every check of `contract_backup` the recording fails; empty when it passed."""
    failures = contract_failures(value, BACKUP_EXPECTS, created=BACKUP_CREATED, pretty=BACKUP_PRETTY)
    known, observed = names_of(value), value["observed"]
    explicit, default, pretty = (entry_of(value, label) for label in ("explicit", "default", "pretty"))
    failures += clause(
        data_of(explicit).get("path") == known.get("b1") and observed.get("size_matches") is True,
        f"explicit: {printed(explicit)} with size_matches {observed.get('size_matches')!r}, expected the path given and its size",
    )
    path = str(data_of(default).get("path"))
    failures += clause(
        path.startswith(f"{known.get('backups')}/am-") and path.endswith(".db") and observed.get("default_stamp_near") is True,
        f"default: {printed(default)} with default_stamp_near {observed.get('default_stamp_near')!r}, expected "
        f"{known.get('backups')}/am-<stamp>.db stamped while it ran",
    )
    failures += clause(data_of(pretty).get("path") == known.get("b2"), f"pretty: {printed(pretty)}, expected the path given")
    return failures


def contract_backup(sandbox: Sandbox, pin: Pin) -> dict:
    """`am backup` before any store; run R (s1); then a backup to a new file, the same file again, a missing folder,
    the default target and `--pretty`; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    log.name("b1", str(sandbox.base / "b1.db"))
    log.name("b2", str(sandbox.base / "b2.db"))
    log.name("backups", str(sandbox.data_home / DATA_FOLDER / "backups"))
    before = board_state(sandbox), git_state(sandbox)
    names = {**cards, **places, **log.names}
    for row in BACKUP_FIRST:
        log.row(row, names)
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    explicit = log.row(BACKUP_ROWS[0], names)
    copy = Path(log.names["b1"])
    size_matches = copy.is_file() and data_of(explicit).get("size_bytes") == copy.stat().st_size
    for row in BACKUP_ROWS[1:]:
        log.row(row, names)
    started = datetime.now(UTC)
    default = log.run("default", "backup")
    ended = datetime.now(UTC)
    log.row(BACKUP_PRETTY_ROW, names)
    observed = {"size_matches": size_matches, "default_stamp_near": stamp_near(data_of(default).get("path"), started, ended)}
    body = contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r]), **observed)
    return checked(body, contract_backup_failures)


CASES = (
    MilestoneCase(
        "contract_status",
        runs="am status --repo-dir <second> before any run; card runs R here and B in a second repository; am status, runs, "
        "logs, resume, reset, cancel and pause from the wrong, a missing, a file, an empty and no repository; two reads "
        "under another process's write lock",
        leaves="each refusal at exit 3 with its type, creating nothing; each repository sees only its own run; status by id "
        "alone finds either; the readers answer under the lock; am.db made by the first run",
        scenario=contract_status,
        check=contract_status_failures,
    ),
    MilestoneCase(
        "contract_runs",
        runs="am runs --all-projects before any store; R here and B in a second repository; am runs with each refused, "
        "scoped and all-projects option",
        leaves="empty lists creating nothing; --limit and --before refused as their tests name; --all-projects lists B then R "
        "with their repositories, ignoring a missing --repo-dir",
        scenario=contract_runs,
        check=contract_runs_failures,
    ),
    MilestoneCase(
        "contract_events",
        runs="am events --escalations twice before any run; R; am events from two folders, with --repo-dir, and with every "
        "refused value, pairing and form of am's tables",
        leaves="the same envelope from both folders; --repo-dir a usage error; each refusal an envelope at exit 3 with am's "
        "own message; the escalations empty, creating nothing",
        scenario=contract_events,
        check=contract_events_failures,
    ),
    MilestoneCase(
        "contract_logs",
        runs="R; am logs of an unknown run, repository (plain, --phase, --follow), card, phase and attempt, a missing "
        "repository, a step with no attempt, the attempts a step has, and the refused --since-offset",
        leaves="each refusal at exit 3 with its type and the words its test names; the unknown repository creates nothing",
        scenario=contract_logs,
        check=partial(contract_failures, expects=LOGS_EXPECTS, created=LOGS_CREATED),
    ),
    MilestoneCase(
        "contract_watch",
        runs="am watch --all before any store; R; am watch with every refused run id, selector and option of am's tables, "
        "one-shot and following; --since 0",
        leaves="every refusal one envelope at exit 3, a follow included; --since-seq abc a usage error; watch --all and an "
        "unknown run create nothing",
        scenario=contract_watch,
        check=partial(contract_failures, expects=WATCH_EXPECTS, created=WATCH_CREATED),
    ),
    MilestoneCase(
        "contract_backup",
        runs="am backup --out before any store; R; am backup to a new file, the same file, a missing folder, the default "
        "target, and --pretty",
        leaves="no_database creating nothing; the path given and its size; target_exists; no_target_dir; the stamped default "
        "under backups; the pretty envelope indented",
        scenario=contract_backup,
        check=contract_backup_failures,
    ),
)
"""The read commands' cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name."""
```

`contract_logs` and `contract_watch` read `CHECKS[...]` when they run, after the module has loaded, so the reference
to the name defined at the bottom is safe.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/scenario/test_contract_reads.py -q`
Expected: PASS.

- [ ] **Step 6: Check the module's length**

Run: `wc -l tests/scenario/contract_reads.py`
If it is over ~800 lines, move `contract_events`, `contract_logs` and `contract_watch` (their tables, rows, expects,
checks, scenarios and `MilestoneCase` rows) into `tests/scenario/contract_watch.py` (run `uv run xarch where` on it
first), and their tests into `tests/scenario/test_contract_watch.py`; `contract_reads.CASES` then keeps status, runs and
backup, and Task 6 registers `contract_watch` between `contract_reads` and `contract_control`. No case name changes. If
you split, `_places`, `_setup_run`, `MACHINE_WIDE` and `EVENTS_UNKNOWN` stay in `contract_reads.py` and the new module
imports them.

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 8: Commit**

```bash
git add tests/scenario/contract_reads.py tests/scenario/test_contract_reads.py
git commit -m "test: the contract_status, runs, events, logs, watch and backup scenarios, checked without am"
```

### Task 5: `contract_control.py`: `contract_resume`, `contract_pause`, `contract_cancel`, `contract_reset` (B10)

**Files:**
- Create: `tests/scenario/contract_control.py`
- Test: `tests/scenario/test_contract_control.py`

**Interfaces:**
- Consumes (Task 2, `contract_setup`): `CONTRACT_BOARD`, `MILESTONE_BOARD`, `HELD`, `MILESTONE_AGENT_PHASES`,
  `TASK_AGENT_PHASES`, `Log`, `Row`, `add_cards`, `answered`, `canceled_card_run`, `contract_body`,
  `contract_card_args`, `contract_failures`, `done_card_run`, `done_milestone_run`, `entry_of`, `expects_of`,
  `held_card_run`, `help_text`, `hold_while`, `killed_card_run`, `missing_dir`, `numbered`, `probed`, `refusal`,
  `resume_argv`, `stopped`, `usage`; (Task 1) `drive.VERIFY_VARIABLE`, `masking.DEAD_LEASE`,
  `masking.DEAD_LEASE_PLACEHOLDER`; `drive.VERIFY`, `Pin`, `board_state`, `git_state`, `data_of`, `finish_am`,
  `printed`; `multi_process.error_message`; `milestone_run.MilestoneCase`, `checked`, `recorded_runs`;
  `detached_run.clause`.
- Produces: `contract_control.CASES` (names `contract_resume`, `contract_pause`, `contract_cancel`, `contract_reset`,
  in that order), `SCENARIOS`, `CHECKS`; `RESUME_EXPECTS`, `RESUME_CREATED`, `PAUSE_EXPECTS`, `CANCEL_EXPECTS`,
  `RESET_EXPECTS`, `RESET_CREATED`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/scenario/contract_control.py && uv run xarch where tests/scenario/test_contract_control.py`
Expected: `support, scenario tier`; `test`, scenario tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/scenario/test_contract_control.py`:

```python
"""The control commands' contract checks without `am`: each hand-built passing value passes raw and masked, each
label's clause broken alone fails naming the label, and each further clause names its failure."""

from pathlib import Path

import pytest

from tests.scenario.contract_control import (
    CANCEL_EXPECTS,
    CASES,
    CHECKS,
    PAUSE_EXPECTS,
    RESET_CREATED,
    RESET_EXPECTS,
    RESUME_CREATED,
    RESUME_EXPECTS,
    SCENARIOS,
)
from tests.scenario.contract_setup import example_value
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-contract_control-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

NAMES = ("M", "S", "s1", "s2", "s3", "s4", "loose", "MM", "MS", "ms1")
CARDS = {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}
RUNS = {
    name: f"20261130T12000{index}Z-0{index}0{index}0{index}0{index}" for index, name in enumerate(("D", "C", "K", "MD", "L", "Q"), start=1)
}


def _dead(value):
    index = value["observed"]["labels"].index("dead-run")
    run_id = RUNS["K"]
    value["commands"][index]["envelope"]["error"]["message"] = (
        f"run {run_id} is not running: its lease is held by pid 4242 on host-1, last heartbeat 12s ago;"
        f" `am resume {run_id}` picks it up, or `am reset {run_id}` closes it"
    )
    return value


def _resume_value():
    return example_value(CARDS, RUNS, RESUME_EXPECTS, created=RESUME_CREATED)


def _pause_value():
    return _dead(example_value(CARDS, RUNS, PAUSE_EXPECTS))


def _cancel_value():
    return _dead(example_value(CARDS, RUNS, CANCEL_EXPECTS))


def _reset_value():
    data = {"reset-dead": {"already_canceled": False}, "reset-again": {"already_canceled": True}}
    return example_value(CARDS, RUNS, RESET_EXPECTS, created=RESET_CREATED, data=data)


VALUES = {
    "contract_resume": (_resume_value, RESUME_EXPECTS),
    "contract_pause": (_pause_value, PAUSE_EXPECTS),
    "contract_cancel": (_cancel_value, CANCEL_EXPECTS),
    "contract_reset": (_reset_value, RESET_EXPECTS),
}


def _entry(value, label):
    return value["commands"][value["observed"]["labels"].index(label)]


def test_the_cases_are_named_in_order_and_registered():
    assert [case.name for case in CASES] == list(VALUES)
    assert list(SCENARIOS) == list(CHECKS) == list(VALUES)


@pytest.mark.parametrize("name", list(VALUES))
def test_a_passing_value_passes_raw_and_masked(name):
    value = VALUES[name][0]()

    assert CHECKS[name](value) == []
    assert CHECKS[name](mask(value, ROOT)) == []


@pytest.mark.parametrize(
    "name, label",
    [pytest.param(name, label, id=f"{name}-{label}") for name, (_, expects) in VALUES.items() for label in expects],
)
def test_each_label_s_clause_names_its_label(name, label):
    value = VALUES[name][0]()
    _entry(value, label)["exit_code"] = 99

    assert [failure for failure in CHECKS[name](value) if failure.startswith(f"{label}:")] != []


def _message(label, text):
    def change(value):
        _entry(value, label)["envelope"]["error"]["message"] = text

    return change


def _help_without_the_suite(value):
    _entry(value, "help")["stdout"] = _entry(value, "help")["stdout"].replace("recorded suite is used", "suite")


def _help_with_engine(value):
    _entry(value, "help")["stdout"] += "│ --engine │\n"


def _created(label):
    def change(value):
        value["observed"]["created"][label] = ["agent-manager/runs"]

    return change


def _already(label, flag):
    def change(value):
        _entry(value, label)["envelope"]["data"]["already_canceled"] = flag

    return change


def _wrong_type(label, error_type):
    def change(value):
        _entry(value, label)["envelope"]["error"]["type"] = error_type

    return change


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("contract_resume", _help_without_the_suite, "help:", id="resume-help-silent-on-the-suite"),
        pytest.param("contract_resume", _help_with_engine, "help:", id="resume-help-offers-engine"),
        pytest.param("contract_resume", _created("done-milestone-run"), "done-milestone-run:", id="resume-milestone-wrote"),
        pytest.param(
            "contract_resume",
            _message("claimed-by-live", f"card {CARDS['s3']} is being driven by run {RUNS['D']}"),
            "claimed-by-live:",
            id="resume-claim-of-another-run",
        ),
        pytest.param(
            "contract_resume", _message("canceled-run", f"run {RUNS['C']} has no subtask"), "canceled-run:", id="resume-canceled-not-named"
        ),
        pytest.param(
            "contract_pause",
            _message("dead-run", f"its lease is held by pid; `am resume {RUNS['K']}` picks it up, or `am reset {RUNS['K']}` closes it"),
            "dead-run:",
            id="pause-dead-holder-not-named",
        ),
        pytest.param(
            "contract_pause", _message("done-run", f"run {RUNS['D']} is stopped, not started"), "done-run:", id="pause-wrong-status-named"
        ),
        pytest.param(
            "contract_cancel",
            _message("dead-run", f"run {RUNS['K']} is not running: its lease is held by pid 1 on h, last heartbeat 3s ago;"),
            "dead-run:",
            id="cancel-dead-without-the-way-out",
        ),
        pytest.param(
            "contract_cancel", _wrong_type("canceled-pause", "DeadRunError"), "canceled-pause:", id="cancel-pause-of-canceled-wrong-type"
        ),
        pytest.param(
            "contract_cancel",
            _wrong_type("resumed-canceled-resume", "RunIsLiveError"),
            "resumed-canceled-resume:",
            id="cancel-resumed-run-still-live",
        ),
        pytest.param("contract_reset", _already("reset-dead", True), "reset-dead:", id="reset-first-already-canceled"),
        pytest.param("contract_reset", _already("reset-again", False), "reset-again:", id="reset-second-not-already-canceled"),
        pytest.param(
            "contract_reset", _message("live-run", f"run {RUNS['L']} is still running"), "live-run:", id="reset-live-without-am-cancel"
        ),
        pytest.param("contract_reset", _created("unknown-run"), "unknown-run:", id="reset-unknown-wrote"),
    ],
)
def test_each_further_clause_names_its_failure(name, change, start):
    value = VALUES[name][0]()
    change(value)

    failures = CHECKS[name](value)

    assert [failure for failure in failures if failure.startswith(start)] != [], failures
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_contract_control.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.contract_control'`.

- [ ] **Step 4: Write `contract_control.py`**

Create `tests/scenario/contract_control.py`:

```python
"""The control commands' contract: `contract_resume`, `contract_pause`, `contract_cancel` and `contract_reset`.

Re-expresses the command-contract subset of the pinned `am`'s `tests/test_cli.py` about `resume`, `pause`, `cancel`
and `reset`. The states `am`'s tests plant in its store are made here by command: a done card run (D), a canceled one
(C, canceled while held), a killed one (K, `started` with a dead lease), a done milestone run (MD), a live one (L,
held), and a run resumed after a kill and canceled mid-phase (Q). `pause` and `cancel` share one shape, recorded twice
so each command's replay is its own. A run left `started` is a fact of the recording, not a failure.
"""

from functools import partial

from tests.scenario.contract_setup import (
    CONTRACT_BOARD,
    HELD,
    MILESTONE_AGENT_PHASES,
    MILESTONE_BOARD,
    TASK_AGENT_PHASES,
    Log,
    Row,
    add_cards,
    answered,
    canceled_card_run,
    contract_body,
    contract_card_args,
    contract_failures,
    done_card_run,
    done_milestone_run,
    entry_of,
    expects_of,
    held_card_run,
    help_text,
    hold_while,
    killed_card_run,
    missing_dir,
    numbered,
    probed,
    refusal,
    resume_argv,
    stopped,
    usage,
)
from tests.scenario.detached_run import clause
from tests.scenario.drive import VERIFY, VERIFY_VARIABLE, Pin, board_state, data_of, finish_am, git_state, printed
from tests.scenario.masking import DEAD_LEASE, DEAD_LEASE_PLACEHOLDER
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs
from tests.scenario.multi_process import error_message
from tests.scenario.sandbox import Sandbox

ISOLATIONS = ("bwrap", "unshare", "auto", "bogus")
"""`test_resume_isolation_accepts_only_none`'s values: each is run as `am resume D --repo-dir <root> --isolation <v>`."""

RESUME_TIMEOUTS = ((("59",), ()), (("bogus=600",), MILESTONE_AGENT_PHASES), (("600", "900"), ()), (("nan",), ()))
"""`test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing`'s table, `(values, phases the error
lists)`: each is run as `am resume D --repo-dir <root>` with one `--harness-timeout=<value>` per value."""

CLAIMED_BY_LIVE = refusal("ClaimedError", "card {s3} is being driven by run {L}")
"""What resuming K is refused with while L holds s3."""

RESUME_ROWS = (
    Row("help", ("resume", "--help"), help_text("recorded suite is used", "--verify", absent=("--engine", "verify-from-env"))),
    Row("unknown-run", ("resume", "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run")),
    Row("done-card-run", ("resume", "{D}", "--repo-dir", "{root}"), refusal("NotResumableError", "no work in flight", "done")),
    Row("repo-dir-missing", ("resume", "{D}", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing")),
    Row(
        "done-milestone-run",
        ("resume", "{MD}", "--repo-dir", "{root}"),
        refusal("NotResumableError", "finished; start new work with am run --milestone"),
        probe=True,
    ),
    Row("canceled-run", ("resume", "{C}", "--repo-dir", "{root}"), refusal("NotResumableError", "was canceled")),
    Row(
        "verify-env-bad",
        ("resume", "--verify-from-env", "{D}", "--repo-dir", "{root}"),
        usage(absent=("SECRET",)),
        switches=((VERIFY_VARIABLE, '["SECRET", 1]'),),
    ),
    *(
        Row(label, ("resume", "{D}", "--repo-dir", "{root}", "--isolation", value), usage())
        for label, value in numbered("isolation", ISOLATIONS)
    ),
    *(
        Row(
            label,
            ("resume", "{D}", "--repo-dir", "{root}", *(f"--harness-timeout={value}" for value in values)),
            usage("--harness-timeout", *phases),
        )
        for label, (values, phases) in numbered("timeout-bad", RESUME_TIMEOUTS)
    ),
    Row(
        "timeout-resolve-task-run",
        ("resume", "{D}", "--repo-dir", "{root}", "--harness-timeout=resolve=600"),
        usage("--harness-timeout", *TASK_AGENT_PHASES),
    ),
)
"""`contract_resume`'s commands once D, C, K and MD exist, in order; none is run while a run is live."""

RESUME_EXPECTS = {**expects_of(RESUME_ROWS), "claimed-by-live": CLAIMED_BY_LIVE}
RESUME_CREATED = probed(RESUME_ROWS)


def _control_rows(command: str) -> tuple[Row, ...]:
    return (
        Row("help", (command, "--help"), help_text("--help")),
        Row("unknown-run", (command, "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run")),
        Row("done-run", (command, "{D}", "--repo-dir", "{root}"), refusal("NotRunningError", "run {D} is done, not started", "am status")),
        Row(
            "dead-run",
            (command, "{K}", "--repo-dir", "{root}"),
            refusal("DeadRunError", "its lease is held by pid", "`am resume {K}` picks it up, or `am reset {K}` closes it"),
        ),
    )


PAUSE_ROWS = _control_rows("pause")
"""`contract_pause`'s commands once D and K exist."""

CANCEL_ROWS = _control_rows("cancel")
"""`contract_cancel`'s commands once D and K exist."""

CANCELED_ROWS = (
    Row("canceled-pause", ("pause", "{C}", "--repo-dir", "{root}"), refusal("NotRunningError", "is canceled, not started")),
    Row("canceled-resume", ("resume", "{C}", "--repo-dir", "{root}"), refusal("NotResumableError", "was canceled")),
)
"""`contract_cancel`'s commands on its canceled card run C."""

PAUSE_EXPECTS = expects_of(PAUSE_ROWS)
CANCEL_EXPECTS = {
    **expects_of(CANCEL_ROWS),
    **expects_of(CANCELED_ROWS),
    "setup-Q-cancel": answered(),
    "resumed-canceled-resume": refusal("NotResumableError"),
}

RESET_ROWS = (
    Row("help", ("reset", "--help"), help_text("--help")),
    Row("unknown-run", ("reset", "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run"), probe=True),
    Row(
        "done-run", ("reset", "{D}", "--repo-dir", "{root}"), refusal("NotResettableError", "finished (done), so there is nothing to close")
    ),
)
"""`contract_reset`'s commands before L is held."""

RESET_AFTER = (
    Row("reset-dead", ("reset", "{K}", "--repo-dir", "{root}"), answered()),
    Row("reset-again", ("reset", "{K}", "--repo-dir", "{root}"), answered()),
    Row("reset-then-resume", ("resume", "{K}", "--repo-dir", "{root}"), refusal("NotResumableError", "was canceled")),
)
"""`contract_reset`'s commands on K once L has ended."""

RESET_EXPECTS = {
    **expects_of(RESET_ROWS),
    "live-run": refusal("RunIsLiveError", "`am cancel {L}` stops it"),
    "setup-L-cancel": answered(),
    **expects_of(RESET_AFTER),
}
RESET_CREATED = probed(RESET_ROWS)


def _setup(log: Log, made: tuple[dict, str], name: str) -> str:
    entry, run_id = made
    log.add(f"setup-{name}", entry)
    return log.name(name, run_id)


def _names(sandbox: Sandbox, cards: dict, log: Log) -> dict[str, str]:
    return {**cards, "root": str(sandbox.root), "missing": str(missing_dir(sandbox.base)), **log.names}


def _dead_lease_failures(value: dict) -> list[str]:
    entry = entry_of(value, "dead-run")
    message = error_message(entry)
    return clause(
        DEAD_LEASE.search(message) is not None or DEAD_LEASE_PLACEHOLDER in message,
        f"dead-run: {printed(entry)}, expected the dead holder's pid, host and heartbeat age",
    )


def contract_pause_failures(value: dict) -> list[str]:
    """Every check of `contract_pause` the recording fails; empty when it passed."""
    return contract_failures(value, PAUSE_EXPECTS) + _dead_lease_failures(value)


def contract_cancel_failures(value: dict) -> list[str]:
    """Every check of `contract_cancel` the recording fails; empty when it passed."""
    return contract_failures(value, CANCEL_EXPECTS) + _dead_lease_failures(value)


def contract_reset_failures(value: dict) -> list[str]:
    """Every check of `contract_reset` the recording fails; empty when it passed."""
    failures = contract_failures(value, RESET_EXPECTS, created=RESET_CREATED)
    for label, already in (("reset-dead", False), ("reset-again", True)):
        entry = entry_of(value, label)
        failures += clause(
            data_of(entry).get("already_canceled") is already, f"{label}: {printed(entry)}, expected already_canceled {already}"
        )
    return failures


def contract_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D (s1 done), C (s2 canceled), K (s3 killed) and MD (a done milestone run); run each `am resume` row; then,
    while a new run L holds s3, resume K; release L; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    cards.update(add_cards(sandbox, MILESTONE_BOARD))
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    _setup(log, done_card_run(sandbox, pin, cards["s1"]), "D")
    canceled, run_c = canceled_card_run(sandbox, pin, cards["s2"])
    log.add("setup-C-cancel", canceled[0])
    log.add("setup-C-finish", canceled[1])
    log.name("C", run_c)
    _setup(log, killed_card_run(sandbox, pin, cards["s3"]), "K")
    _setup(log, done_milestone_run(sandbox, pin, cards["MM"]), "MD")
    names = _names(sandbox, cards, log)
    for row in RESUME_ROWS:
        log.row(row, names)
    process, holds, live = held_card_run(sandbox, pin, cards["s3"])
    log.name("L", live)
    try:
        log.run("claimed-by-live", *resume_argv(sandbox, log.names["K"]), "--verify", VERIFY)
        holds.release(cards["s3"], HELD)
        log.add("setup-L-finish", finish_am(process, contract_card_args(sandbox, cards["s3"])))
    finally:
        stopped(process)
        holds.release_all()
    runs = recorded_runs(sandbox, pin, [log.names[name] for name in ("D", "C", "K", "MD", "L")])
    return checked(contract_body(log, cards, before, runs), CHECKS["contract_resume"])


def _controlled(sandbox: Sandbox, pin: Pin, rows: tuple[Row, ...]) -> tuple[Log, dict, tuple]:
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    _setup(log, done_card_run(sandbox, pin, cards["s1"]), "D")
    _setup(log, killed_card_run(sandbox, pin, cards["s2"]), "K")
    names = _names(sandbox, cards, log)
    for row in rows:
        log.row(row, names)
    return log, cards, before


def contract_pause(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D (s1 done) and K (s2 killed); run `am pause` on an unknown run, D and K; return the body."""
    log, cards, before = _controlled(sandbox, pin, PAUSE_ROWS)
    runs = recorded_runs(sandbox, pin, [log.names["D"], log.names["K"]])
    return checked(contract_body(log, cards, before, runs), contract_pause_failures)


def contract_cancel(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D and K as `contract_pause` does and run `am cancel` on an unknown run, D and K; make C (s3 canceled) and
    pause and resume it; then kill a held run Q of s4, resume it under a new hold, cancel it while held, release, and
    resume it again; return the body."""
    log, cards, before = _controlled(sandbox, pin, CANCEL_ROWS)
    canceled, run_c = canceled_card_run(sandbox, pin, cards["s3"])
    log.add("setup-C-cancel", canceled[0])
    log.add("setup-C-finish", canceled[1])
    log.name("C", run_c)
    names = _names(sandbox, cards, log)
    for row in CANCELED_ROWS:
        log.row(row, names)
    run_q = _setup(log, killed_card_run(sandbox, pin, cards["s4"]), "Q")
    process, holds = hold_while(sandbox, pin, cards["s4"], *resume_argv(sandbox, run_q))
    try:
        log.run("setup-Q-cancel", "cancel", run_q, "--repo-dir", str(sandbox.root))
        holds.release(cards["s4"], HELD)
        log.add("setup-Q-resume", finish_am(process, resume_argv(sandbox, run_q)))
    finally:
        stopped(process)
        holds.release_all()
    log.run("resumed-canceled-resume", *resume_argv(sandbox, run_q))
    runs = recorded_runs(sandbox, pin, [log.names[name] for name in ("D", "K", "C", "Q")])
    return checked(contract_body(log, cards, before, runs), contract_cancel_failures)


def contract_reset(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D (s1 done) and K (s3 killed); run `am reset` on an unknown run and D; while L holds s2, reset L, then
    cancel and release it; reset K twice and resume it; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    _setup(log, done_card_run(sandbox, pin, cards["s1"]), "D")
    _setup(log, killed_card_run(sandbox, pin, cards["s3"]), "K")
    names = _names(sandbox, cards, log)
    for row in RESET_ROWS:
        log.row(row, names)
    process, holds, live = held_card_run(sandbox, pin, cards["s2"])
    log.name("L", live)
    try:
        log.run("live-run", "reset", live, "--repo-dir", str(sandbox.root))
        log.run("setup-L-cancel", "cancel", live, "--repo-dir", str(sandbox.root))
        holds.release(cards["s2"], HELD)
        log.add("setup-L-finish", finish_am(process, contract_card_args(sandbox, cards["s2"])))
    finally:
        stopped(process)
        holds.release_all()
    for row in RESET_AFTER:
        log.row(row, names)
    runs = recorded_runs(sandbox, pin, [log.names[name] for name in ("D", "K", "L")])
    return checked(contract_body(log, cards, before, runs), contract_reset_failures)


CASES = (
    MilestoneCase(
        "contract_resume",
        runs="D (s1 done), C (s2 canceled while held), K (s3 killed), MD (a done milestone run); am resume --help, of an "
        "unknown run, D, a missing repository, MD, C; the refused --verify-from-env, --isolation and --harness-timeout; "
        "am resume K --verify while a new run L holds s3",
        leaves="help says the recorded suite is used and offers --verify, never --engine or --verify-from-env; each refusal "
        "at exit 3 with its type, MD's creating nothing; each usage error exit 2; K refused as ClaimedError naming L",
        scenario=contract_resume,
        check=partial(contract_failures, expects=RESUME_EXPECTS, created=RESUME_CREATED),
    ),
    MilestoneCase(
        "contract_pause",
        runs="D (s1 done), K (s2 killed); am pause --help, of an unknown run, D and K",
        leaves="UnknownRunError; NotRunningError naming done; DeadRunError naming the dead holder, am resume and am reset",
        scenario=contract_pause,
        check=contract_pause_failures,
    ),
    MilestoneCase(
        "contract_cancel",
        runs="as contract_pause with am cancel; C (s3 canceled) paused and resumed; Q (s4) killed, resumed under a hold, "
        "canceled mid-phase, released, resumed again",
        leaves="as contract_pause; C refused as NotRunningError naming canceled and NotResumableError; Q's last resume "
        "refused as NotResumableError",
        scenario=contract_cancel,
        check=contract_cancel_failures,
    ),
    MilestoneCase(
        "contract_reset",
        runs="D (s1 done), K (s3 killed); am reset --help, of an unknown run and D; reset of a live run L (s2, held), then "
        "L canceled; reset K twice; resume K",
        leaves="UnknownRunError creating nothing; NotResettableError; RunIsLiveError pointing at am cancel; K reset, then "
        "already canceled; its resume refused as canceled",
        scenario=contract_reset,
        check=contract_reset_failures,
    ),
)
"""The control commands' cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name."""
```

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/scenario/test_contract_control.py -q`
Expected: PASS.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add tests/scenario/contract_control.py tests/scenario/test_contract_control.py
git commit -m "test: the contract_resume, pause, cancel and reset scenarios, checked without am"
```

### Task 6: Registry, test map, `NOT_RECORDED.md`, `test_recordings.py`, README, and the twelve recordings (B12, B13)

**Files:**
- Modify: `tests/scenario/recorder.py` (imports, `SCENARIOS`, `CHECKS`)
- Modify: `tests/scenario/test_recorder.py` (imports, `test_every_scenario_is_registered_in_order_with_its_check`)
- Modify: `tests/scenario/test_recordings.py` (`AM_TESTS`, its docstring, new `CONTRACT_TESTS`, `UNRECORDED`,
  `test_the_map_has_a_row_for_every_am_test_in_its_order`, `test_every_test_left_unrecorded_has_a_reason_and_an_entry`,
  a new no-duplicate-heading test)
- Modify: `tests/scenario/TEST_MAP.md`, `tests/scenario/NOT_RECORDED.md`, `tests/scenario/README.md`
- Create (by the record command only): `tests/scenario/recordings/contract_am.json`, `contract_run.json`,
  `contract_status.json`, `contract_runs.json`, `contract_events.json`, `contract_logs.json`, `contract_watch.json`,
  `contract_resume.json`, `contract_pause.json`, `contract_cancel.json`, `contract_reset.json`, `contract_backup.json`

**Interfaces:**
- Consumes: `contract_run.CASES/SCENARIOS/CHECKS` (Task 3), `contract_reads.CASES/SCENARIOS/CHECKS` (Task 4),
  `contract_control.CASES/SCENARIOS/CHECKS` (Task 5); the masks (Task 1).
- Produces: `recorder.SCENARIOS` / `CHECKS` ending with the twelve `contract_*` names in B13's order;
  `test_recordings.CONTRACT_TESTS`.

- [ ] **Step 1: Write the failing registry test**

In `tests/scenario/test_recorder.py`, add `contract_control`, `contract_reads` and `contract_run` to the
`from tests.scenario import (...)` list, kept sorted (all three go after `board_run` and before
`detached_board_pause_resume`: `contract_control`, `contract_reads`, `contract_run`). In
`test_every_scenario_is_registered_in_order_with_its_check`, append after `store_contention.CASES,`:

```python
        contract_run.CASES,
        contract_reads.CASES,
        contract_control.CASES,
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/scenario/test_recorder.py -q -k registered`
Expected: FAIL, the lists differ (no `contract_*` name in `SCENARIOS`).

- [ ] **Step 3: Register the three families**

In `tests/scenario/recorder.py`, add `contract_control`, `contract_reads`, `contract_run` to the
`from tests.scenario import (...)` list in the same sorted places, and append to `SCENARIOS` after
`**store_contention.SCENARIOS,`:

```python
    **contract_run.SCENARIOS,
    **contract_reads.SCENARIOS,
    **contract_control.SCENARIOS,
```

and to `CHECKS` after `**store_contention.CHECKS,`:

```python
    **contract_run.CHECKS,
    **contract_reads.CHECKS,
    **contract_control.CHECKS,
```

(If Task 4 split `contract_watch.py` out, import it too and put `contract_watch.SCENARIOS`/`CHECKS`/`CASES` between
`contract_reads` and `contract_control` in all three places.)

- [ ] **Step 4: Run the recorder tests**

Run: `uv run pytest tests/scenario/test_recorder.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing map tests**

In `tests/scenario/test_recordings.py`:

1. Change `AM_TESTS`'s docstring to: `"""The test functions of the `am` files cards 03.0.2.1 to 03.0.2.7 re-express, by
   file, in each file's order."""`
2. Append these two entries at the end of the `AM_TESTS` dict, after the `tests/e2e/test_store_contention.py` entry:

```python
    "tests/test_cli_read_only.py": [
        "test_runs_on_an_unknown_repo_is_empty_and_creates_nothing",
        "test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing",
        "test_logs_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_watch_of_an_unknown_run_refuses_and_creates_nothing",
        "test_watch_all_creates_nothing",
        "test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing",
        "test_readers_see_a_run_while_a_writer_holds_a_write_transaction",
        "test_a_writer_still_creates_the_projection",
        "test_project_run_hides_a_run_another_project_recorded_in_the_same_file",
        "test_runs_and_status_of_one_repo_never_show_another_repos_run",
        "test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written",
        "test_runs_all_projects_lists_every_repos_runs_and_writes_nothing",
        "test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist",
        "test_runs_before_another_repos_run_is_unknown_unless_all_projects",
        "test_runs_all_projects_with_no_database_is_empty_and_creates_nothing",
        "test_runs_on_a_newer_machine_database_is_a_store_schema_error",
        "test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing",
        "test_export_refuses_an_unmigrated_machine_and_writes_nothing",
        "test_export_of_an_unknown_run_creates_nothing",
        "test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing",
        "test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it",
        "test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing",
        "test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing",
        "test_status_run_without_repo_dir_refuses_an_unmigrated_machine",
        "test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest",
        "test_status_run_with_a_relative_or_home_repo_dir_stays_scoped",
        "test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error",
        "test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing",
        "test_status_of_an_unknown_run_without_repo_dir_honours_pretty",
    ],
    "tests/test_cli_backup.py": [
        "test_backup_prints_path_and_size_envelope",
        "test_backup_without_out_writes_the_stamped_default",
        "test_backup_over_an_existing_file_is_a_refusal_envelope_at_exit_3",
        "test_backup_without_a_database_is_a_refusal_envelope_at_exit_3",
        "test_backup_pretty_indents_the_envelope",
    ],
```

3. After `AM_TESTS` and its docstring, add:

```python
CONTRACT_TESTS = {
    "tests/test_cli.py": [
        "test_error_envelope_carries_the_exception_class_name_and_message",
        "test_an_unknown_card_is_an_envelope_with_brds_own_message",
        "test_a_parentless_card_is_refused_before_a_run_exists",
        "test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory",
        "test_a_repo_dir_that_is_not_a_directory_is_an_envelope",
        "test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback",
        "test_an_engine_error_escaping_the_walk_reaches_the_operator",
        "test_run_without_branch_prefix_is_a_usage_error_not_an_envelope",
        "test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories",
        "test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check",
        "test_an_unknown_milestone_is_an_envelope",
        "test_a_milestone_dry_run_with_a_missing_repo_dir_is_an_envelope",
        "test_a_milestone_dry_run_outside_a_brd_project_is_a_board_error",
        "test_bad_run_targets_are_usage_errors_that_start_nothing",
        "test_bad_board_targets_are_usage_errors_that_start_nothing",
        "test_the_run_examples_and_help_show_the_board_mode",
        "test_status_for_an_unknown_run_id_is_an_envelope",
        "test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope",
        "test_status_error_paths_are_unchanged_and_close_the_snapshot",
        "test_runs_before_without_limit_is_refused_before_the_database_is_opened",
        "test_runs_limit_below_one_is_refused",
        "test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run",
        "test_runs_before_a_run_on_a_repo_with_no_project_is_unknown",
        "test_a_missing_repo_dir_is_an_envelope_for_both_read_commands",
        "test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands",
        "test_events_unknown_run_refuses",
        "test_events_rejects_limit_below_one_before_opening_the_db",
        "test_events_rejects_negative_after_seq_before_opening_the_db",
        "test_events_ignores_the_working_directory",
        "test_events_tail_and_before_seq_of_an_unknown_run_refuse",
        "test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db",
        "test_events_rejects_conflicting_paging_flags_before_opening_the_db",
        "test_events_value_checks_come_before_combination_checks",
        "test_events_refuses_a_bad_form_before_opening_the_db",
        "test_logs_for_an_unknown_run_is_an_envelope",
        "test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope",
        "test_logs_for_an_unknown_phase_or_attempt_is_an_envelope",
        "test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope",
        "test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope",
        "test_logs_for_a_deterministic_phase_names_the_attempts_it_has",
        "test_resume_of_an_unknown_run_is_an_envelope",
        "test_resume_of_a_run_with_nothing_in_flight_is_an_envelope",
        "test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope",
        "test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite",
        "test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged",
        "test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three",
        "test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing",
        "test_the_help_offers_no_engine_flag",
        "test_resume_help_says_the_recorded_suite_is_used",
        "test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing",
        "test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing",
        "test_a_request_to_an_unknown_run_is_refused",
        "test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status",
        "test_a_request_to_a_started_run_with_no_live_lease_is_refused",
        "test_a_request_to_a_run_whose_window_has_closed_is_refused",
        "test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed",
        "test_resume_refuses_run_canceled_in_either_spelling",
        "test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing",
        "test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it",
        "test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good",
        "test_a_card_run_is_refused_while_another_live_run_claims_the_card",
        "test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir",
        "test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3",
        "test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3",
        "test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing",
        "test_watch_refuses_a_negative_since",
        "test_watch_unknown_run_refuses_and_creates_nothing",
        "test_watch_path_like_run_ids_are_unknown_runs",
        "test_watch_selector_refusals",
        "test_watch_follow_refusal_prints_envelope_and_no_stream",
        "test_watch_follow_start_read_failure_is_an_envelope",
        "test_watch_from_now_refused_with_since",
        "test_watch_from_now_keeps_existing_refusals_and_since_zero",
        "test_watch_since_seq_one_shot_resumes_after_gseq",
        "test_watch_from_now_refused_with_since_seq",
        "test_watch_since_seq_negative_refused",
        "test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing",
        "test_the_detached_child_reports_a_handled_error_and_releases",
        "test_reset_refuses_an_unknown_run_and_creates_no_run_directory",
        "test_reset_refuses_a_run_whose_lease_is_live_and_points_at_am_cancel",
        "test_reset_refuses_a_finished_run_and_writes_nothing",
        "test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check",
        "test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done",
        "test_a_cancel_of_a_dead_run_points_at_am_resume_and_am_reset",
        "test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing",
        "test_a_parentless_card_is_refused_the_same_with_or_without_detach",
        "test_a_claimed_card_is_refused_the_same_with_or_without_detach",
        "test_run_help_and_examples_document_detach",
        "test_story_usage_errors_exit_2_and_dispatch_nothing",
        "test_run_help_and_examples_document_the_story_option",
        "test_verify_from_env_with_the_variable_unset_is_a_usage_error",
        "test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it",
        "test_resume_verify_from_env_with_a_bad_value_is_a_usage_error",
        "test_verify_from_env_and_verify_together_are_a_usage_error",
        "test_verify_from_env_is_hidden_from_help",
        "test_run_refuses_an_unknown_isolation_mode_as_a_usage_error",
        "test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written",
        "test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing",
        "test_resume_isolation_accepts_only_none",
        "test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing",
        "test_run_refuses_an_unknown_phase_and_lists_the_agent_phases",
        "test_a_milestone_run_lists_resolve_among_the_agent_phases",
        "test_run_dry_run_still_refuses_a_malformed_harness_timeout",
        "test_a_bad_run_target_is_refused_before_the_harness_timeout",
        "test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing",
        "test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing",
        "test_journal_check_with_any_arguments_is_no_such_command",
        "test_help_lists_no_journal_check",
    ],
}
"""The command-contract subset of the pinned `am`'s `tests/test_cli.py`, in file order: the tests that assert a
`--help` text, an exit 2 or a refusal envelope by its error type. The file's other tests drive `am` in-process and are
mapped by the engine milestones that carry the code they test."""
```

4. Append to `UNRECORDED`, after its last entry:

```python
    ("tests/test_cli.py", "test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback"): "contract_non_uuid_card",
    ("tests/test_cli.py", "test_an_engine_error_escaping_the_walk_reaches_the_operator"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories"): "contract_story_cycle",
    ("tests/test_cli.py", "test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check"): "contract_story_cycle",
    ("tests/test_cli.py", "test_status_error_paths_are_unchanged_and_close_the_snapshot"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite"): "contract_checkpoint_mismatch",
    ("tests/test_cli.py", "test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged"): "contract_checkpoint_mismatch",
    ("tests/test_cli.py", "test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three"): "contract_checkpoint_mismatch",
    (
        "tests/test_cli.py",
        "test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing",
    ): "contract_checkpoint_mismatch",
    ("tests/test_cli.py", "test_a_request_to_a_run_whose_window_has_closed_is_refused"): "contract_finishing_window",
    ("tests/test_cli.py", "test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed"): "contract_finishing_window",
    ("tests/test_cli.py", "test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_watch_follow_start_read_failure_is_an_envelope"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_the_detached_child_reports_a_handled_error_and_releases"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written"): "contract_isolation_host",
    ("tests/test_cli.py", "test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing"): "contract_isolation_host",
    (
        "tests/test_cli_read_only.py",
        "test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing",
    ): "contract_private_schema",
    ("tests/test_cli_read_only.py", "test_runs_on_a_newer_machine_database_is_a_store_schema_error"): "contract_private_schema",
    ("tests/test_cli_read_only.py", "test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing"): "contract_legacy_store",
    ("tests/test_cli_read_only.py", "test_export_refuses_an_unmigrated_machine_and_writes_nothing"): "contract_not_carried",
    ("tests/test_cli_read_only.py", "test_export_of_an_unknown_run_creates_nothing"): "contract_not_carried",
    ("tests/test_cli_read_only.py", "test_status_run_without_repo_dir_refuses_an_unmigrated_machine"): "contract_legacy_store",
    ("tests/test_cli_read_only.py", "test_status_run_with_a_relative_or_home_repo_dir_stays_scoped"): "contract_home_repo_dir",
    (
        "tests/test_cli_read_only.py",
        "test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing",
    ): "contract_private_schema",
```

5. Replace `test_the_map_has_a_row_for_every_am_test_in_its_order` with:

```python
def test_the_map_has_a_row_for_every_am_test_in_its_order():
    sections = _map_sections()

    for file, tests in {**AM_TESTS, **CONTRACT_TESTS}.items():
        assert list(dict.fromkeys(row["test"] for row in sections[file])) == tests, file
```

6. In `test_every_test_left_unrecorded_has_a_reason_and_an_entry`, replace the line
   `assert sorted(listed) == sorted(name for name in UNRECORDED.values() if name is not None)` with:

```python
    assert sorted(listed) == sorted({name for name in UNRECORDED.values() if name is not None})
```

7. Append:

```python
def test_not_recorded_names_each_entry_once():
    listed = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]

    assert sorted({name for name in listed if listed.count(name) > 1}) == []
```

- [ ] **Step 6: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_recordings.py -q -k "map or unrecorded or once"`
Expected: FAIL: `KeyError: 'tests/test_cli_read_only.py'` (no such map section yet) and the `UNRECORDED` list
comparison fails.

- [ ] **Step 7: Write the map sections**

In `tests/scenario/TEST_MAP.md`, add this paragraph to the introduction, after the paragraph that ends "is left out by
the design.":

```markdown
The `tests/test_cli.py` section lists only that file's command-contract subset: the 108 tests that assert a `--help`
text, an exit 2 or a refusal envelope by its error type. The file's other 540 tests drive `am` in-process (factories
replaced, store rows planted, clocks injected) and are mapped by the engine milestone that carries the code they test.
`tests/test_cli_read_only.py` and `tests/test_cli_backup.py` are mapped in full. In these three sections a label such
as `unknown-card` names a command of the scenario by its entry in `observed.labels`; a label ending `-*` names the
commands `<label>-1`, `<label>-2`, ... one per row of the `am` test's table, in its order.
```

Append at the end of the file (after the `## tests/e2e/test_store_contention.py` section):

```markdown
## tests/test_cli.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_error_envelope_carries_the_exception_class_name_and_message` | `contract_run` | In `contract_run`, `unknown-card`: a refusal's envelope carries the exception's class name and its message: exit 3, `{"ok": false, "error": {"type": "BoardError", "message": ...}}`, the class name `am` raised and `brd`'s message naming the id |
| `test_an_unknown_card_is_an_envelope_with_brds_own_message` | `contract_run` | In `contract_run`, `unknown-card`: exit 3, `BoardError`, the unknown id in the message |
| `test_a_parentless_card_is_refused_before_a_run_exists` | `contract_run` | In `contract_run`, `parentless`: exit 3, `ParentlessCardError` naming the loose card |
| `test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_run` | In `contract_run`, `repo-dir-missing`: exit 3, `RepoDirError` naming `missing` |
| `test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback` | not recorded | The `am` test makes the board answer with an id that is not a UUID; `brd` only mints UUIDs, and `--card nope` is recorded as `contract_run`'s `non-uuid-card`; see `contract_non_uuid_card` |
| `test_an_engine_error_escaping_the_walk_reaches_the_operator` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_run_without_branch_prefix_is_a_usage_error_not_an_envelope` | `contract_run` | In `contract_run`, `no-prefix`: exit 2, `--branch-prefix` on stderr, no envelope |
| `test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories` | not recorded | The `am` test serves a cyclic tree or census in-process; `brd block` refuses to store a cycle; see `contract_story_cycle` |
| `test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check` | not recorded | The `am` test serves a cyclic tree or census in-process; `brd block` refuses to store a cycle; see `contract_story_cycle` |
| `test_an_unknown_milestone_is_an_envelope` | `contract_run` | In `contract_run`, `unknown-milestone`: exit 3, `MilestoneNotFoundError` naming `Milestone 404` |
| `test_a_milestone_dry_run_with_a_missing_repo_dir_is_an_envelope` | `contract_run` | In `contract_run`, `dry-run-missing-repo`: exit 3, `RepoDirError` naming `missing`; `observed.created` holds `[]` for it |
| `test_a_milestone_dry_run_outside_a_brd_project_is_a_board_error` | `contract_run` | In `contract_run`, `dry-run-no-board`: exit 3, `BoardError` for a git repository that is not a board |
| `test_bad_run_targets_are_usage_errors_that_start_nothing` | `contract_run` | In `contract_run`, the `run-target-*` commands, one per argv of the test's table: each exit 2 with no envelope and the table's word on stderr |
| `test_bad_board_targets_are_usage_errors_that_start_nothing` | `contract_run` | In `contract_run`, the `board-target-*` commands, one per argv of the test's table: each exit 2 with no envelope and the table's word on stderr |
| `test_the_run_examples_and_help_show_the_board_mode` | `contract_run` | In `contract_run`, `help`: the board mode in the options and examples: exit 0, the help mentions `--board` |
| `test_status_for_an_unknown_run_id_is_an_envelope` | `contract_status` | In `contract_status`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope` | `contract_status` | In `contract_status`, `no-runs-latest`: exit 3, `UnknownRunError` saying there is no most recent run |
| `test_status_error_paths_are_unchanged_and_close_the_snapshot` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_runs_before_without_limit_is_refused_before_the_database_is_opened` | `contract_runs` | In `contract_runs`, `before-without-limit`: exit 3, `CliError` `--before requires --limit` |
| `test_runs_limit_below_one_is_refused` | `contract_runs` | In `contract_runs`, `limit-zero`: exit 3, `CliError` `--limit must be at least 1, got 0` |
| `test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run` | `contract_runs` | In `contract_runs`, `before-neither`: exit 3, `UnknownRunError`, neither a run id nor an ISO 8601 timestamp |
| `test_runs_before_a_run_on_a_repo_with_no_project_is_unknown` | `contract_runs` | In `contract_runs`, `before-no-project`: exit 3, `UnknownRunError`, R is not in the projection for the empty folder |
| `test_a_missing_repo_dir_is_an_envelope_for_both_read_commands` | `contract_status` | In `contract_status`, `missing-repo-status` and `missing-repo-runs`: both exit 3, `RepoDirError` naming `missing` |
| `test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands` | `contract_status` | In `contract_status`, `file-repo-status` and `file-repo-runs`: both exit 3, `RepoDirError` for a path that is a file |
| `test_events_unknown_run_refuses` | `contract_events` | In `contract_events`, `unknown-run`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_events_rejects_limit_below_one_before_opening_the_db` | `contract_events` | In `contract_events`, `limit-zero`: exit 3, `CliError` with `am`'s message for each value |
| `test_events_rejects_negative_after_seq_before_opening_the_db` | `contract_events` | In `contract_events`, `after-seq-negative`: exit 3, `CliError` with `am`'s message for each value |
| `test_events_ignores_the_working_directory` | `contract_events` | In `contract_events`, `here`, `there` (another working directory, same stdout) and `repo-dir` (exit 2): `here` and `there` exit 0 with the same envelope; `repo-dir` exits 2 |
| `test_events_tail_and_before_seq_of_an_unknown_run_refuse` | `contract_events` | In `contract_events`, `tail-unknown` and `before-seq-unknown`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db` | `contract_events` | In `contract_events`, `tail-zero` and `before-seq-zero`: exit 3, `CliError` with `am`'s message for each value |
| `test_events_rejects_conflicting_paging_flags_before_opening_the_db` | `contract_events` | In `contract_events`, the `paging-*` commands, one per pair of the test's table: exit 3, `CliError` with the message of each row |
| `test_events_value_checks_come_before_combination_checks` | `contract_events` | In `contract_events`, `value-before-combination`: exit 3, `CliError` with the value message, not the combination one |
| `test_events_refuses_a_bad_form_before_opening_the_db` | `contract_events` | In `contract_events`, the `form-*` commands, one per form of the test's table: exit 3, `CliError` with the message of each row |
| `test_logs_for_an_unknown_run_is_an_envelope` | `contract_logs` | In `contract_logs`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope` | `contract_logs` | In `contract_logs`, `unknown-card`: exit 3, `UnknownCardError` naming the card and the run |
| `test_logs_for_an_unknown_phase_or_attempt_is_an_envelope` | `contract_logs` | In `contract_logs`, `unknown-phase` and `unknown-attempt`: exit 3, `UnknownPhaseError` naming `reveiw` and `implement`; `UnknownAttemptError` naming `9` |
| `test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_logs` | In `contract_logs`, `repo-dir-missing`: exit 3, `RepoDirError` naming `missing` |
| `test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope` | `contract_logs` | In `contract_logs`, `step-no-attempt`: exit 3, `UnknownAttemptError`, `has no recorded attempt yet` |
| `test_logs_for_a_deterministic_phase_names_the_attempts_it_has` | `contract_logs` | In `contract_logs`, `step-names-attempts`: exit 3, `UnknownAttemptError`, `recorded attempts: 1`, for `--attempt 7` and `--attempt 0` |
| `test_resume_of_an_unknown_run_is_an_envelope` | `contract_resume` | In `contract_resume`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_resume_of_a_run_with_nothing_in_flight_is_an_envelope` | `contract_resume` | In `contract_resume`, `done-card-run`: exit 3, `NotResumableError`, no work in flight, naming `done` |
| `test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_resume` | In `contract_resume`, `repo-dir-missing`: exit 3, `RepoDirError` naming `missing` |
| `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing` | `contract_run` | In `contract_run`, the `engine-flag-*` commands, on `run` and on `resume`: each exit 2 with no envelope and `--engine` on stderr |
| `test_the_help_offers_no_engine_flag` | `contract_run` | In `contract_run`, `help`: no `--engine`; also `contract_resume`'s `help`: exit 0 and no `--engine` in the help |
| `test_resume_help_says_the_recorded_suite_is_used` | `contract_resume` | In `contract_resume`, `help`: the recorded suite is used: exit 0 and `recorded suite is used` in the flattened help |
| `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing` | `contract_resume` | In `contract_resume`, `done-milestone-run`: exit 3, `NotResumableError`, `finished; start new work with am run --milestone`; `observed.created` holds `[]` for it |
| `test_a_request_to_an_unknown_run_is_refused` | `contract_pause` | In `contract_pause`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run`; `contract_cancel`'s `unknown-run` is the same for `cancel` |
| `test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status` | `contract_pause` | In `contract_pause`, `done-run`: `NotRunningError` naming `done`: exit 3, `NotRunningError`, `run <D> is done, not started`; `contract_cancel`'s `done-run` is the same for `cancel`. The other planted statuses are not made by command |
| `test_a_request_to_a_started_run_with_no_live_lease_is_refused` | `contract_pause` | In `contract_pause`, `dead-run`: a dead holder refused as `DeadRunError` naming its pid, host and heartbeat age; the planted no-lease row is not made by any command: exit 3, `DeadRunError` holding `held by pid <pid> on <host>, last heartbeat <age>s ago` (masked by `dead-lease`) |
| `test_a_request_to_a_run_whose_window_has_closed_is_refused` | not recorded | `NotAcceptingError` needs a request inside the few statements a closing run takes; by command that is a race; see `contract_finishing_window` |
| `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed` | not recorded | `NotAcceptingError` needs a request inside the few statements a closing run takes; by command that is a race; see `contract_finishing_window` |
| `test_resume_refuses_run_canceled_in_either_spelling` | `contract_resume` | In `contract_resume`, `canceled-run`, the `canceled` spelling; the legacy `cancelled` spelling exists only as a row the `am` test plants, which no command writes: exit 3, `NotResumableError`, `was canceled` |
| `test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing` | `multi_claimed_card_refused` | In `multi_claimed_card_refused`, `commands[2]`, `RunIsLiveError`, as card 03.0.2.6 recorded it: exit 3, `RunIsLiveError` |
| `test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it` | `contract_cancel` | In `contract_cancel`, `canceled-pause` (`NotRunningError`) and `canceled-resume` (`NotResumableError`): `NotRunningError` naming `canceled`, and `NotResumableError` |
| `test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good` | `contract_cancel` | In `contract_cancel`, `resumed-canceled-resume`: a run resumed after a kill, canceled mid-phase, then refused: exit 3, `NotResumableError` |
| `test_a_card_run_is_refused_while_another_live_run_claims_the_card` | `multi_claimed_card_refused` | In `multi_claimed_card_refused`, `commands[1]`, `ClaimedError`, as card 03.0.2.6 recorded it: exit 3, `ClaimedError` |
| `test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3` | `store_busy_exit_3` | In `store_busy_exit_3`, `commands[0]`, `StoreBusyError` at exit 3, as card 03.0.2.6 recorded it, from a foreign lock rather than an injected one: exit 3, `StoreBusyError` |
| `test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing` | `contract_resume` | In `contract_resume`, `claimed-by-live`: exit 3, `ClaimedError` naming s3 and run L |
| `test_watch_refuses_a_negative_since` | `contract_watch` | In `contract_watch`, `since-negative`: exit 3, `CliError` `--since must be 0 or more, got -1` |
| `test_watch_unknown_run_refuses_and_creates_nothing` | `contract_watch` | In `contract_watch`, `unknown-run`, and `observed.created` is `[]`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_watch_path_like_run_ids_are_unknown_runs` | `contract_watch` | In `contract_watch`, the `path-like-*` commands: each exit 3, `UnknownRunError`, `run '<id>' is not in the projection` |
| `test_watch_selector_refusals` | `contract_watch` | In `contract_watch`, the `selector-*` commands, one per argv of the test's table: each exit 3, `CliError` with the row's message |
| `test_watch_follow_refusal_prints_envelope_and_no_stream` | `contract_watch` | In `contract_watch`, `follow-unknown` and `follow-refused-*`: an envelope at exit 3 and no stream line: each exit 3 with one JSON envelope on stdout (no stream line) and the row's error type |
| `test_watch_follow_start_read_failure_is_an_envelope` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_watch_from_now_refused_with_since` | `contract_watch` | In `contract_watch`, `from-now-since`: each exit 3, `CliError` naming `--from-now`, `--since` and `exclusive`, with `--follow` |
| `test_watch_from_now_keeps_existing_refusals_and_since_zero` | `contract_watch` | In `contract_watch`, the `from-now-kept-*` commands, `since-zero` and `since-negative`: each exit 3 with one envelope and the row's type, with `--follow`; `since-zero` exit 0; `since-negative` exit 3 `CliError` |
| `test_watch_since_seq_one_shot_resumes_after_gseq` | `feed_since_seq_resume` | In `feed_since_seq_resume`, as card 03.0.2.2 recorded it: as recorded there |
| `test_watch_from_now_refused_with_since_seq` | `contract_watch` | In `contract_watch`, `from-now-since-seq`: each exit 3, `CliError` with `am`'s exclusive message, with `--follow` |
| `test_watch_since_seq_negative_refused` | `contract_watch` | In `contract_watch`, the `since-seq-negative-*` commands (exit 3) and `since-seq-not-int` (exit 2): each exit 3, `CliError` `--since-seq must be 0 or more, got -1`; `since-seq-not-int` exit 2 with no envelope |
| `test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing` | `contract_run` | In `contract_run`, `detach-dry-run`: each exit 2 with no envelope and `detached` on stderr |
| `test_the_detached_child_reports_a_handled_error_and_releases` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_reset_refuses_an_unknown_run_and_creates_no_run_directory` | `contract_reset` | In `contract_reset`, `unknown-run`, and `observed.created` is `[]`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_reset_refuses_a_run_whose_lease_is_live_and_points_at_am_cancel` | `contract_reset` | In `contract_reset`, `live-run`: `RunIsLiveError` naming `am cancel`: exit 3, `RunIsLiveError` pointing at `` `am cancel <L>` `` (its holder masked by `run-is-live`) |
| `test_reset_refuses_a_finished_run_and_writes_nothing` | `contract_reset` | In `contract_reset`, `done-run`: exit 3, `NotResettableError`, `finished (done), so there is nothing to close` |
| `test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_cancel_of_a_dead_run_points_at_am_resume_and_am_reset` | `contract_cancel` | In `contract_cancel`, `dead-run`: `DeadRunError` naming `am resume` and `am reset`: exit 3, `DeadRunError` ending `` `am resume <K>` picks it up, or `am reset <K>` closes it `` |
| `test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing` | `contract_reset` | In `contract_reset`, `reset-then-resume`: `reset-dead` and `reset-again` exit 0, `already_canceled` false then true; the resume exit 3, `NotResumableError`, `was canceled` |
| `test_a_parentless_card_is_refused_the_same_with_or_without_detach` | `contract_run` | In `contract_run`, `parentless` and `parentless-detach`: both exit 3, `ParentlessCardError`, the same envelope |
| `test_a_claimed_card_is_refused_the_same_with_or_without_detach` | `contract_run` | In `contract_run`, `claimed` and `claimed-detach`: both exit 3, `ClaimedError`, the same envelope but for the heartbeat age |
| `test_run_help_and_examples_document_detach` | `contract_run` | In `contract_run`, `help`: `--detach` documented: exit 0, the help mentions `--detach` |
| `test_story_usage_errors_exit_2_and_dispatch_nothing` | `contract_run` | In `contract_run`, the `story-usage-*` commands, one per argv of the test's table: each exit 2 with no envelope, the table's word, and no `No such option` |
| `test_run_help_and_examples_document_the_story_option` | `contract_run` | In `contract_run`, `help`: `--story` documented: exit 0, the help mentions `--story` |
| `test_verify_from_env_with_the_variable_unset_is_a_usage_error` | `contract_run` | In `contract_run`, `verify-env-unset`: exit 2 with no envelope and `unset` on stderr |
| `test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it` | `contract_run` | In `contract_run`, `verify-env-bad`: exit 2 and the value never in stdout or stderr: each exit 2 with no envelope, and `SECRET` in neither stdout nor stderr |
| `test_resume_verify_from_env_with_a_bad_value_is_a_usage_error` | `contract_resume` | In `contract_resume`, `verify-env-bad`: exit 2 with no envelope, and `SECRET` in neither stdout nor stderr |
| `test_verify_from_env_and_verify_together_are_a_usage_error` | `contract_run` | In `contract_run`, `verify-env-and-verify`: exit 2 with no envelope and `exclusive` on stderr |
| `test_verify_from_env_is_hidden_from_help` | `contract_run` | In `contract_run`, `help`: no `--verify-from-env`; also `contract_resume`'s `help`: exit 0, `--verify` in the help and `verify-from-env` not |
| `test_run_refuses_an_unknown_isolation_mode_as_a_usage_error` | `contract_run` | In `contract_run`, `isolation-unknown`: exit 2 with no envelope |
| `test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written` | not recorded | Whether `bwrap` or `unshare` can start depends on the host, so it would record differently on another machine; see `contract_isolation_host` |
| `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing` | not recorded | Whether `bwrap` or `unshare` can start depends on the host, so it would record differently on another machine; see `contract_isolation_host` |
| `test_resume_isolation_accepts_only_none` | `contract_resume` | In `contract_resume`, the `isolation-*` commands: each exit 2 with no envelope |
| `test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing` | `contract_run` | In `contract_run`, the `timeout-bad-*` commands: each exit 2 with no envelope and `--harness-timeout` on stderr |
| `test_run_refuses_an_unknown_phase_and_lists_the_agent_phases` | `contract_run` | In `contract_run`, `timeout-unknown-phase`: exit 2 with no envelope, `--harness-timeout` and the seven task agent phases on stderr |
| `test_a_milestone_run_lists_resolve_among_the_agent_phases` | `contract_run` | In `contract_run`, `timeout-milestone-resolve`: exit 2 with no envelope and the eight milestone agent phases, `resolve` among them, on stderr |
| `test_run_dry_run_still_refuses_a_malformed_harness_timeout` | `contract_run` | In `contract_run`, `timeout-dry-run`: each exit 2 with no envelope and `--harness-timeout` on stderr |
| `test_a_bad_run_target_is_refused_before_the_harness_timeout` | `contract_run` | In `contract_run`, `timeout-after-target`: exit 2 with no envelope and `both` on stderr: the bad target is reported first |
| `test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing` | `contract_resume` | In `contract_resume`, the `timeout-bad-*` commands: each exit 2 with no envelope and `--harness-timeout`; `bogus=600` lists the milestone agent phases |
| `test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing` | `contract_resume` | In `contract_resume`, `timeout-resolve-task-run`: exit 2 with no envelope, `--harness-timeout` and the task agent phases, before D's status is judged |
| `test_journal_check_with_any_arguments_is_no_such_command` | `contract_am` | In `contract_am`, the `journal-check-*` commands: each exit 2 with no envelope and `No such command 'journal-check'` on stderr |
| `test_help_lists_no_journal_check` | `contract_am` | In `contract_am`, `help`: no `journal-check`: exit 0 and no `journal-check` in the help |

## tests/test_cli_read_only.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_runs_on_an_unknown_repo_is_empty_and_creates_nothing` | `contract_runs` | In `contract_runs`, `empty-unknown`: exit 0, `data.runs` `[]`; `observed.created` holds `[]` for it |
| `test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_status` | In `contract_status`, `unknown-repo-run`: exit 3, `UnknownRunError`, `is not in the projection for`; `observed.created` `[]` |
| `test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_status` | In `contract_status`, `unknown-repo-latest`: exit 3, `UnknownRunError`, `no run has been recorded for`; `observed.created` `[]` |
| `test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing` | not recorded | The state is a hand-written `am.db`: writing it is writing `am`'s private schema; see `contract_private_schema` |
| `test_logs_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_logs` | In `contract_logs`, the three `unknown-repo-*`: each exit 3, `UnknownRunError`, `run 'nope' is not in the projection`; `observed.created` `[]` for each |
| `test_watch_of_an_unknown_run_refuses_and_creates_nothing` | `contract_watch` | In `contract_watch`, `unknown-run`: exit 3, `UnknownRunError`; `observed.created` `[]` |
| `test_watch_all_creates_nothing` | `contract_watch` | In `contract_watch`, `all-before`: exit 0, ok, before any store exists; `observed.created` `[]` |
| `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing` | `contract_run` | In `contract_run`, `dry-run-creates-nothing`: exit 0, ok; `observed.created` `[]` |
| `test_readers_see_a_run_while_a_writer_holds_a_write_transaction` | `contract_status` | In `contract_status`, `under-lock` and `under-lock-runs`: both exit 0 while another process holds `am.db`'s write lock (`BEGIN IMMEDIATE`, reading no table), listing and showing R |
| `test_a_writer_still_creates_the_projection` | `contract_status` | In `contract_status`, `observed.store_created`: true: `agent-manager/am.db` is in `data_tree` after the first run and was not before it |
| `test_project_run_hides_a_run_another_project_recorded_in_the_same_file` | `contract_status` | In `contract_status`, `other-repo-status` (the in-process `project_run` is private; its effect is this refusal): exit 3, `UnknownRunError`, `run '<B>' is not in the projection` for B, recorded by the second repository in the same store |
| `test_runs_and_status_of_one_repo_never_show_another_repos_run` | `contract_status` | In `contract_status`, `scoped-runs`, `scoped-status`, `dotted-runs`: each exit 0, listing or showing only R, never B; `dotted-runs` names the root as `<root>/../<name>` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[status]` | `contract_status` | In `contract_status`, `other-repo-status`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[logs]` | `contract_status` | In `contract_status`, `other-repo-logs`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[resume]` | `contract_status` | In `contract_status`, `other-repo-resume`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[reset]` | `contract_status` | In `contract_status`, `other-repo-reset`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[cancel]` | `contract_status` | In `contract_status`, `other-repo-cancel`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[pause]` | `contract_status` | In `contract_status`, `other-repo-pause`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_runs_all_projects_lists_every_repos_runs_and_writes_nothing` | `contract_runs` | In `contract_runs`, `all-projects`: exit 0, B then R with their `project.repo_dir`; `observed.created` `[]` |
| `test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist` | `contract_runs` | In `contract_runs`, `all-projects-missing`: exit 0, B then R, the missing `--repo-dir` ignored |
| `test_runs_before_another_repos_run_is_unknown_unless_all_projects` | `contract_runs` | In `contract_runs`, `before-other`, `before-other-all`: `before-other` exit 3, `UnknownRunError` for B; `before-other-all` exit 0 listing R |
| `test_runs_all_projects_with_no_database_is_empty_and_creates_nothing` | `contract_runs` | In `contract_runs`, `all-projects-no-db`: exit 0, `data.runs` `[]`, before any store; `observed.created` `[]` |
| `test_runs_on_a_newer_machine_database_is_a_store_schema_error` | not recorded | The state is a hand-written `am.db`: writing it is writing `am`'s private schema; see `contract_private_schema` |
| `test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing` | not recorded | An unmigrated machine is a planted legacy layout; legacy import and `am migrate` are not carried; see `contract_legacy_store` |
| `test_export_refuses_an_unmigrated_machine_and_writes_nothing` | not recorded | `am export` is not carried; see `contract_not_carried` |
| `test_export_of_an_unknown_run_creates_nothing` | not recorded | `am export` is not carried; see `contract_not_carried` |
| `test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing` | `contract_status` | In `contract_status`, `machine-wide`: exit 0, run B with its `repo_dir`, asked with no `--repo-dir` from the first repository |
| `test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it` | `contract_status` | In `contract_status`, `machine-wide-plain`: exit 0, run R, asked from an empty folder |
| `test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing` | `contract_status` | In `contract_status`, `machine-wide-unknown`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_events` | In `contract_events`, `unknown-run`: exit 3, `UnknownRunError` with `am`'s machine-wide message; `observed.created` `[]` |
| `test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing` | `contract_events` | In `contract_events`, the two `escalations-empty-*`: each exit 0 with no events, before any run; `observed.created` `[]` for each |
| `test_status_run_without_repo_dir_refuses_an_unmigrated_machine` | not recorded | An unmigrated machine is a planted legacy layout; legacy import and `am migrate` are not carried; see `contract_legacy_store` |
| `test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest` | `contract_status` | In `contract_status`, `cwd-latest`: exit 0, run R, from the repository's folder with no id and no `--repo-dir` |
| `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped[a]` | `contract_status` | In `contract_status`, `relative-repo` and `relative-repo-other`: `relative-repo` exit 0 with R; `relative-repo-other` exit 3, `UnknownRunError` for B |
| `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped[~/a]` | not recorded | A `~/a` `--repo-dir` needs `am`'s `HOME` to hold the repository, and the recorder never changes `HOME`; see `contract_home_repo_dir` |
| `test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error` | `contract_status` | In `contract_status`, `missing-repo-run`: exit 3, `RepoDirError`; `observed.created` `[]` |
| `test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing` | not recorded | The state is a hand-written `am.db`: writing it is writing `am`'s private schema; see `contract_private_schema` |
| `test_status_of_an_unknown_run_without_repo_dir_honours_pretty` | `contract_status` | In `contract_status`, `machine-wide-pretty`: the same envelope as `machine-wide-unknown`, and `observed.pretty` true: stdout is the envelope indented by two with sorted keys |

## tests/test_cli_backup.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_backup_prints_path_and_size_envelope` | `contract_backup` | In `contract_backup`, `explicit`: exit 0, `data.path` the `--out` given and `data.size_bytes` the file's size (`observed.size_matches`) |
| `test_backup_without_out_writes_the_stamped_default` | `contract_backup` | In `contract_backup`, `default`: exit 0, `data.path` under `agent-manager/backups` as `am-<stamp>.db` (masked by `backup-stamp`), the raw stamp taken while the command ran (`observed.default_stamp_near`) |
| `test_backup_over_an_existing_file_is_a_refusal_envelope_at_exit_3` | `contract_backup` | In `contract_backup`, `exists`: exit 3, `BackupRefusedError`, `target_exists` |
| `test_backup_without_a_database_is_a_refusal_envelope_at_exit_3` | `contract_backup` | In `contract_backup`, `no-database`: exit 3, `BackupRefusedError`, `no_database`, before any store; `observed.created` `[]`, so not even the data folder was made |
| `test_backup_pretty_indents_the_envelope` | `contract_backup` | In `contract_backup`, `pretty`: exit 0, and `observed.pretty` true: stdout is the envelope indented by two with sorted keys |

```

- [ ] **Step 8: Write the `NOT_RECORDED.md` entries**

Append to `tests/scenario/NOT_RECORDED.md`:

```markdown

## contract_in_process_fault

Re-expresses the `tests/test_cli.py` tests that inject a fault into `am`'s process by replacing one of `am`'s
functions: a `brd` that fails on its second call, an `EngineError` from inside the walk, a lease lost or a claim taken
between two statements, a reset racing a holder, a failing read at a follow's start, a detached child's error, and a
status whose error paths close the snapshot. No command reaches those states but by a race. A busy store is the
exception: a foreign lock reaches it, and `store_busy_exit_3` records it.

## contract_checkpoint_mismatch

Re-expresses the `tests/test_cli.py` tests that plant a changed workflow digest in `am`'s private checkpoint rows
before a resume. No command changes `am`'s workflow at the pinned commit, and no command writes a checkpoint (see
also `resume_stale_checkpoint`).

## contract_non_uuid_card

Re-expresses `tests/test_cli.py::test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback`, which makes the
board answer with a card id that is not a UUID. `brd` only mints UUIDs, and `am run --card nope` is refused by `brd`
first: `contract_run` records that as `non-uuid-card` (`BoardError`).

## contract_story_cycle

Re-expresses the two `tests/test_cli.py` story-cycle tests, which serve a cyclic tree or census in-process. `brd block`
refuses to store a cycle (`CycleError`), so no board a command can build holds one.

## contract_home_repo_dir

Re-expresses the `~/a` case of `tests/test_cli_read_only.py::test_status_run_with_a_relative_or_home_repo_dir_stays_scoped`.
A `~/...` `--repo-dir` needs `am`'s `HOME` to hold the repository. The recorder never changes `HOME` (`uv`'s cache
lives under it), and the sandbox is outside it. The relative case is recorded by `contract_status`.

## contract_finishing_window

Re-expresses the two `tests/test_cli.py` tests of `NotAcceptingError`, which needs a pause or cancel to arrive in the
few statements between a run closing its window and recording its end (pin `cli.py` l. 4243-4247). By command that is
a timing race.

## contract_private_schema

Re-expresses the `tests/test_cli_read_only.py` tests whose state is a hand-written `am.db`: a newer `user_version`, no
`store_id`, a missing project row. Writing it is writing `am`'s private schema.

## contract_legacy_store

Re-expresses the `tests/test_cli_read_only.py` tests of an unmigrated machine, a planted legacy layout. Legacy import
and `am migrate` are not carried (design l. 44-46).

## contract_not_carried

Re-expresses the `tests/test_cli_read_only.py` tests of `am export`, which is not carried (design l. 44-45).

## contract_isolation_host

Re-expresses the two `tests/test_cli.py` tests of an isolation mode the host cannot start. Whether `bwrap` or
`unshare` can start depends on the host, so the same scenario would record differently on another machine; it is not
a contract of `am`.
```

- [ ] **Step 9: Run the map tests**

Run: `uv run pytest tests/scenario/test_recordings.py -q -k "map or unrecorded or once"`
Expected: `test_the_map_has_a_row_for_every_am_test_in_its_order`, `test_every_test_left_unrecorded_has_a_reason_and_an_entry`
and `test_not_recorded_names_each_entry_once` PASS; `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped`
still FAILS, naming the twelve `contract_*` scenarios the map cites and nothing records yet. That one passes after
Step 12.

- [ ] **Step 10: Update the README**

In `tests/scenario/README.md`:

1. In the module list, replace the `drive.py` item's opening "`run_am`, `start_am`" with "`run_am` (with `cwd=`) and
   `run_am_with_stdout` (the raw stdout too, for `--pretty`), `start_am`", and append to that item: "It pins the
   terminal for `am` (`TERMINAL_VARIABLES` removed, `TERMINAL_PINS` set: 100 columns, no colour, `TERM=dumb`, UTF-8),
   and lets a scenario set one `AM_` variable, `AM_VERIFY_JSON` (`VERIFY_VARIABLE`), for `--verify-from-env`."
2. In the families item of the module list, add `contract_run.py`, `contract_reads.py`, `contract_control.py` after
   `store_contention.py`, and add this item after it:

```markdown
- `contract_setup.py`: what the `contract_*` families share: the contract board, the setup runs (done, held, killed,
  canceled, a done milestone), a second repository in the same store and the other folders a command names,
  `data_tree` (what a command created), the labelled `Log`, `Row` and the `Expect` each labelled command is held to.
```

3. In the Masking table, the `dead-lease` and `backup-stamp` rows were added in Task 1. If Step 12 added `backup-size`,
   its row is added there too (see Step 12).
4. Append three rows to the Families table:

```markdown
| `contract_run.py`: the contract board, M (story S: s1-s4) and a loose card; a held run of s2; a run of s3 with no `--verify` | `contract_am`, `contract_run` | `labels` (one per command), `created` (what each probed command added under the data folder), `names` (the run and card ids fragments name) |
| `contract_reads.py`: the contract board; R (s1) and, for status and runs, B (t1) in a second repository sharing the store | `contract_status`, `contract_runs`, `contract_events`, `contract_logs`, `contract_watch`, `contract_backup` | `labels`, `created`, `pretty` (whether a `--pretty` command printed its envelope indented by two with sorted keys), `names`, `store_created` (am.db made by the first run), `size_matches` (an explicit backup's size), `default_stamp_near` (the default backup's raw stamp lay while the command ran) |
| `contract_control.py`: the contract board (and for resume a second milestone tree MM > MS > ms1); D done, C canceled, K killed, MD a done milestone, L held, Q resumed and canceled mid-phase | `contract_resume`, `contract_pause`, `contract_cancel`, `contract_reset` | `labels`, `created`, `names` |
```

5. Add this section before `## The test map`:

```markdown
## Help and usage text

The `contract_*` families record what a person at the command line sees: each command's `--help`, each usage error
and each refusal. Help and usage errors are recorded as printed, rendered by Typer through Rich at 100 columns with no
colour (`drive.TERMINAL_PINS`); a recording that shows ANSI escapes or another width means the pins are wrong, and the
pins are fixed, never the text masked. A check reads help and usage text flattened: every `│` read as a space, every
run of whitespace as one. `as_unlit` renames `am` to `unlit` but cannot re-wrap a boxed panel, so the replay
(milestones 2 and 5) compares help text after normalising the box and the padding; that normalisation is the
replay's, not the recording's.

Two facts of `am` these recordings hold, which the card first said otherwise:

- A usage error exits 2, with its text on stderr and no envelope. The envelope's exit codes are 0, 1 and 3; exit 2 is
  outside it.
- A missing `--verify` is not refused: `am run` without `--verify` or `--allow-no-verification` records an empty suite
  and escalates at explore's verification gate (exit 1, ok true, `blocked=verification`). `am resume` without
  `--verify` uses the recorded suite; resuming that escalated task run is refused as `NotResumableError` because
  nothing is in flight.
```

6. In `## The test map`, append after "Card 03.0.2.6 added ... `test_store_contention.py`.":
   "Card 03.0.2.7 added `tests/test_cli.py` (only its 108 command-contract tests; its other tests drive `am` in-process
   and are mapped by the engine milestones that carry the code they test, so `test_recordings.py` holds them in
   `CONTRACT_TESTS`, not `AM_TESTS`), `test_cli_read_only.py` and `test_cli_backup.py`. One `NOT_RECORDED.md` entry may
   be cited by several rows."

- [ ] **Step 11: Run the whole scenario tier, lint and architecture**

Run: `timeout 900 uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: one failure only, `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped` (the twelve
recordings do not exist yet); ruff and xarch clean.

- [ ] **Step 12: Record the twelve scenarios**

Record the cheap ones first, so a broken pin or terminal pin shows quickly:

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 3600 uv run python -m tests.scenario.recorder contract_am contract_run
```

Expected: `recorded contract_am -> .../contract_am.json` and the same for `contract_run`, exit 0. Open
`contract_am.json` and check the help's `stdout`: no `\u001b[` (ANSI escape) and no line wider than 100 characters
(`python -c "import json;t=json.load(open('tests/scenario/recordings/contract_am.json'))['commands'][0]['stdout'];print(max(map(len,t.splitlines())), '\x1b' in t)"`
prints `100` or less and `False`). If not, fix `TERMINAL_PINS` (Task 1), never the recording.

Then the rest, with exactly B13's command (it re-records the first two, which must come out identical):

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 7200 uv run python -m tests.scenario.recorder contract_am contract_run contract_status contract_runs contract_events contract_logs contract_watch contract_resume contract_pause contract_cancel contract_reset contract_backup
```

Expected: twelve `recorded ...` lines, exit 0.

When a case fails, read its message (it starts with the label) and decide which of these it is:

- **The two passes differ.** Find the one value that varies in the printed diff and mask it narrowly, or record it
  more narrowly; never widen a mask. If `contract_backup`'s passes differ only in `data.size_bytes`, first run
  `grep -l size_bytes tests/scenario/recordings/*.json`: if an existing recording holds the field, stop and report it
  (the new field mask would make that recording fail and it may not be re-recorded). Otherwise add the `backup-size`
  mask: in `masking.py` add to `MASKS`, after `duration`,
  `Mask("backup-size", "<bytes>", "the integer value of a field named size_bytes")`, and in `_field` add
  `if key == "size_bytes" and type(value) is int: return True, "<bytes>"` before the final `return`; add to
  `test_masking.py`'s README list `"backup-size"` after `"duration"`, and a test
  `assert mask({"data": {"size_bytes": 4096, "path": "x"}}, ROOT) == {"data": {"size_bytes": "<bytes>", "path": "x"}}`;
  add the README row
  `| `backup-size` | the integer value of a field named `size_bytes`; `contract_backup` keeps `observed.size_matches`, the raw size equal to the file's | `<bytes>` |`;
  and add `"size_bytes": re.compile(r"<bytes>")` to `test_recordings.FIELD_PLACEHOLDERS`. Then record again.
- **`am` answered differently from what its `am` test asserts** (another error type, another exit code, a missing
  fragment, a run that would not start or end as the setup needs). Do not change the `Expect`. Remove that command (its
  `Row`, or its lines in the scenario) and its `Expect`; mark each map row that cited it `not recorded`, with a proof
  naming a new `NOT_RECORDED.md` entry `contract_<label>` (for example `contract_step_no_attempt`) that says what `am`
  printed (exit code, envelope or stderr); add `(file, test): "contract_<label>"` to `UNRECORDED` in map order; then
  record again.
- **A wait timed out or a setup run did not end as it must** (`RecordingError` from `held_card_run`, `killed_card_run`,
  `canceled_card_run`, `done_card_run`). Read the stand-in log and `am status` of the run in a manual sandbox before
  changing anything; a setup that `am` cannot reach by command is the second case above.

- [ ] **Step 13: Run every gate**

Run: `timeout 900 uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; the scenario tier with no skips.

- [ ] **Step 14: Commit**

```bash
git add tests/scenario/recorder.py tests/scenario/test_recorder.py tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/NOT_RECORDED.md tests/scenario/README.md tests/scenario/recordings/contract_*.json
git commit -m "test: record the contract of each kept command against am 74cc2a0

Records contract_am, contract_run, contract_status, contract_runs, contract_events,
contract_logs, contract_watch, contract_resume, contract_pause, contract_cancel,
contract_reset and contract_backup against am at 74cc2a0, and maps the 108
command-contract tests of tests/test_cli.py and every test of test_cli_read_only.py
and test_cli_backup.py. NOT_RECORDED.md entries added: contract_in_process_fault,
contract_checkpoint_mismatch, contract_non_uuid_card, contract_story_cycle,
contract_home_repo_dir, contract_finishing_window, contract_private_schema,
contract_legacy_store, contract_not_carried, contract_isolation_host.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

If Step 12 added `contract_<label>` entries or the `backup-size` mask, name them in the message too, and add
`tests/scenario/masking.py tests/scenario/test_masking.py` to `git add`.

---

## Self-review against the spec

- **Coverage.** B1 (terminal pins, `AM_VERIFY_JSON`, `cwd`, `run_am_with_stdout`) and B2 (`dead-lease`,
  `backup-stamp`, the `RAW_VALUES` row) are Task 1; B3 is Task 2; B4 is Task 3; B5-B9 and B11 are Task 4; B10 is Task 5;
  B12 (the three map sections, the introduction paragraph, `CONTRACT_TESTS`, `UNRECORDED`, the set comparison, the
  no-duplicate-heading test, the ten entries) and B13 (registry order, the record command) are Task 6; `backup-size`
  is conditional in Task 6 Step 12, as B11 says; B14 is carried by the setup helpers' `try`/`finally` blocks and
  `DbLock.close()`. Every README bullet of the spec is Task 1 Step 7 (mask rows) or Task 6 Step 10.
- **The map.** 108 `tests/test_cli.py` rows, 38 `tests/test_cli_read_only.py` rows (32 tests; `[status]` ... `[pause]`
  for l. 351, `[a]`/`[~/a]` for l. 666), 5 `tests/test_cli_backup.py` rows; 28 `not recorded` rows, each citing exactly
  one of the ten entries and none of the older ones.
- **Dry run.** The code of Tasks 1-6 (every `Create` block, and Task 1's and Task 6's edits) was applied to a scratch
  copy of `5d6e333`: `uv run pytest tests/scenario -q` gave `1 failed, 2014 passed`, the one failure being
  `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped` (the twelve recordings Step 12 makes);
  `ruff check` and `xarch check --strict` were clean. Nothing was run against `am`: the fragments and argvs come from
  the pin's tests and source, and Task 6 Step 12's fallback rule governs any command `am` answers otherwise.
- **Names.** `Row`, `Expect`, `Log.row`, `held_card_run` (3-tuple), `hold_while` (2-tuple), `killed_card_run` /
  `done_card_run` / `done_milestone_run` (`(entry, run_id)`), `canceled_card_run` (`([cancel, finished], run_id)`) are
  used with those shapes in Tasks 3-5.
<!-- task-pipeline: validated -->
