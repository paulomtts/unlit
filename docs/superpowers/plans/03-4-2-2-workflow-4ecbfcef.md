# 03.4.2.2 workflow: verify, running the commands and the suite

Card `4ecbfcef`, story S2 Verify (`85c5d3e0`). Sibling, already landed in this branch: `03.4.2.1 workflow: verify,
planning the commands and the child environment` (`b17113d5`), spec `docs/superpowers/specs/03-4-2-1-workflow-b17113d5.md`.

Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin/src/agent_manager/steps/verify.py` lines 165 to 516
(`run_command`, `DETAIL_MAX`, `_display`, `STDOUT_LOG`, `STDERR_LOG`, `_start_logs`, `_append_section`, `_log_command`,
`_explore_command_runnable`, `_required_worktree`, `run_suite`), and `tests/steps/test_verify.py` lines 151 to 1390 (the
74 test functions from l. 151 on, 71 of which card 03.4.2.1 left as `card 03.4.2.2`). Read, never edited, never imported.

Parent designs:

- Milestone design, `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` ("MD" below).
- Phase design, `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` ("PD" below), sections 5, 6, 7.

## 1. What this card delivers

The running half of the verify step:

- the `CommandRunner` port (MD §3 l. 62) and its adapter, which runs an argument list in a folder with an environment
  and a timeout, as a real child process, and kills the child with everything it started when the timeout passes;
- a second port, `SuiteLogs`, for the two log files of a suite, and its adapter;
- the pure rules of a suite's report (`DETAIL_MAX`, how a command is shown, a green row, a red row, the failure detail,
  a log section);
- the service `VerifyService.run_suite`: check the worktree, plan the commands (03.4.2.1's planners), drop the Explore
  commands whose program does not resolve, start the logs, run each command in order, stop at the first red one;
- the replay of the 102 `verify` cases of the steps seam that drive `run_suite` or `run_command`;
- the 71 `left` rows of `docs/project/engine-test-map/test_verify.md` and the 102 `left` rows of
  `docs/project/engine-test-map/steps_seam_verify.md` replaced, and the findings card 03.4.2.1 assigned here closed.

Nothing wires the service into the controller, `contract/`, `bootstrap/` or `cli/`: its caller is the walk (S6) and
milestone 5.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Code that touches processes, files or the environment goes behind a port in `application/ports/` with an adapter in `adapters/`; the sequence that uses it is a service. | MD §3 l. 55-65; PD §6 l. 138-140 |
| `CommandRunner` is the port for running a card's verification commands. | MD §3 l. 62 |
| A port lands in the card whose code first uses it; the dead-code guard refuses a Protocol no other application file names. | MD §3 l. 74-75; card text |
| Placement follows `uv run xarch where <path>`, not `am`'s folders. | MD §3 l. 52-53; `AGENTS.md` |
| Adapters must import an `infra/` client (`imports.must`); adapters and their tests never use `os.environ`, `os.getenv`, `.resolve()`, `os.path.realpath`, `os.getcwd`. | `architecture/unlit/unlit.yaml`; `xarch where` output, section 3 |
| The engine speaks as `unlit`: `UNLIT_RUN_ID`, `UNLIT_CARD_ID`; no other word changes. | PD §5 l. 112-116; card text |
| Code moves as it is; an obvious, fixable defect is fixed and gets a section in `docs/project/engine-deviations.md` (the `am` behaviour, the `unlit` behaviour, what it differs from, the commit, what milestone 5's replay must expect). | PD §6 l. 161-162; MD §6 l. 123-124; `CLAUDE.md` |
| Tests are reshaped to the repository's rules: the tier their folder gives, no private names, nothing skipped, no wall clock. | PD §7 l. 177-182; MD §7 l. 128-131; `docs/project/testing.md` |
| One map row per `am` test; `Findings` entries end with what closes them; the seam's cases replayed in `steps_seam_verify.md`, `replayed` or `left` per case. | PD §7 l. 186-199; MD §7 l. 128-136 |
| The process tree dies on a timeout (the lesson of milestone 3). | card text; `docs/project/engine-deviations.md` l. 191-224 |
| Tests that run real commands use `python -c` and never assert on time. | card text; `tests/architecture/test_no_wall_clock.py` |
| No `#` comments; contract-only docstrings; `tests/scenario/` never edited. | `CLAUDE.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. | `CLAUDE.md` |

## 3. Placement (checked with `uv run xarch where`)

| File | Part, tier of its test | Holds |
|---|---|---|
| `unlit/modules/workflow/application/ports/command_runner.py` (new) | `application/ports/`; integration | `CommandRunner` Protocol |
| `unlit/modules/workflow/application/ports/suite_logs.py` (new) | `application/ports/`; integration | `SuiteLogs` Protocol |
| `unlit/modules/workflow/application/logic/suite_report.py` (new) | `application/logic/`; unit | `DETAIL_MAX`, `display`, `green_row`, `red_row`, `failure_detail`, `log_section` |
| `unlit/modules/workflow/application/services/verify.py` (new) | `application/services/`; integration | `VerifyService` |
| `unlit/modules/workflow/domain/command_result.py` (existing) | `domain/`; unit | gains `TIMED_OUT_EXIT_CODE` and `CommandResult.timed_out` |
| `unlit/modules/workflow/adapters/subprocess_command_runner.py` (new) | `adapters/`; unit | `VERIFY_TIMEOUT`, `SubprocessCommandRunner` |
| `unlit/modules/workflow/adapters/local_suite_logs.py` (new) | `adapters/`; unit | `STDOUT_LOG`, `STDERR_LOG`, `LocalSuiteLogs` |
| `unlit/infra/child_processes.py` (existing) | `infra/`; tested through the adapter | gains `ChildProcesses.run_captured` |
| `unlit/infra/files.py` (existing) | `infra/`; tested through the adapter | gains `LocalFiles.write_text`, `LocalFiles.append_text` and `LocalFiles.is_file` |
| `tests/fakes/fake_command_runner.py`, `tests/fakes/fake_suite_logs.py` (new) | fakes | `FakeCommandRunner`, `FakeSuiteLogs` |

Why two ports and not one: running a command and writing a suite's logs are two outside needs with two adapters over two
`infra/` clients (`ChildProcesses`, `LocalFiles`). The worktree check and the Explore program check ask the place where
commands run, so they are methods of `CommandRunner`. The name `FilesPort` of MD §3 l. 61 is left to the S1 cards
(`plan_check`, `docs_commit`), which run in parallel; this card must not create a file another card creates.

Every new file is created only after `uv run xarch where <path>` agrees; if it disagrees, `xarch where` wins and the
plan says so. If `uv run xarch check --strict` refuses the service, a port or an adapter as unused because nothing in
`unlit/` outside tests calls the service, stop and report it: no controller use case is added for verify in this card.

## 4. Behaviour

Messages are exact strings. `{x!r}` is Python's `repr`. "Raises before anything runs" means: no `CommandRunner.run`
call and no `SuiteLogs` call has happened.

### 4.1 `CommandResult.timed_out` (domain)

- `TIMED_OUT_EXIT_CODE = -9` (`-signal.SIGKILL`; written as the literal or computed, whichever the domain part allows).
- `CommandResult.timed_out(seconds: float, stdout: str, stderr: str) -> CommandResult` (a classmethod): exit code
  `TIMED_OUT_EXIT_CODE`, `stdout` as given, `stderr` as given followed by the line
  `unlit: timed out after {seconds:g}s; the command and what it started were killed\n`, with a `"\n"` put before that
  line only when `stderr` is not empty and does not end with one. Example: `timed_out(2.0, "", "half")` →
  `CommandResult(-9, "", "half\nunlit: timed out after 2s; the command and what it started were killed\n")`.
- So a timed-out command reads as a red command everywhere downstream: `exit_label(-9)` is
  `exit -9 (signal SIGKILL)` and the diagnostic is the added line.

### 4.2 `suite_report.py` (logic)

- `DETAIL_MAX = 600`.
- `display(command: object, argv: list[str]) -> str`: `command` when it is a `str`, else `" ".join(argv)`.
- `green_row(command: object, result: CommandResult) -> dict[str, object]`:
  `{"command": command, "ok": True, "tail": plain_text(last_line(result.stdout))}`; exactly these three keys, `command`
  exactly as given (a tuple stays a tuple).
- `red_row(command: object, result: CommandResult) -> dict[str, object]`:
  `{"command": command, "ok": False, "exit_code": result.exit_code, "tail": plain_text(f"{label} — {diagnostic}")}`,
  with `label = exit_label(result.exit_code)` and `diagnostic = command_diagnostic(result.stdout, result.stderr, None)`.
  The dash is U+2014 with one space each side.
- `failure_detail(shown: str, result: CommandResult) -> str`:
  `plain_text(f"verification failed: {shown} — {label} — {diagnostic}", DETAIL_MAX)`.
- `log_section(shown: str, exit_code: int, text: str) -> str`: `f"==> {shown} ({exit_label(exit_code)})\n"` then `text`
  verbatim, then `"\n"` only when `text` is not empty and does not end with `"\n"`. Example:
  `log_section("second", -9, "killed")` → `"==> second (exit -9 (signal SIGKILL))\nkilled\n"`;
  `log_section("first", 0, "")` → `"==> first (exit 0)\n"`.

### 4.3 `CommandRunner` (port)

```python
class CommandRunner(Protocol):
    def is_directory(self, path: str) -> bool: ...
    def resolves(self, program: str, cwd: str) -> bool: ...
    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult: ...
```

Contract (the docstrings say this, and the fake and the adapter both honour it):

- `is_directory(path)`: whether a folder exists at `path`, symlinks followed.
- `resolves(program, cwd)`: whether `program` names something that can be run from `cwd` (section 4.6 for the rule).
- `run(argv, cwd, env)`: runs `argv` in `cwd`, no shell, and returns its `CommandResult`. `env` is an overlay of
  `UNLIT_RUN_ID` / `UNLIT_CARD_ID` on the environment the runner gives every child, or `None` for no overlay. A non-zero
  exit is a value. A command that does not end within the runner's timeout is answered with `CommandResult.timed_out`.
  Raises `FileNotFoundError`, `PermissionError` or `NotADirectoryError` when the command cannot be started at all.

### 4.4 `SuiteLogs` (port)

```python
class SuiteLogs(Protocol):
    def start(self, log_dir: Path) -> None: ...
    def append(self, log_dir: Path, stdout: str, stderr: str) -> None: ...
```

- `start(log_dir)`: creates, or empties, the suite's stdout log and stderr log in the existing folder `log_dir`. A
  missing folder raises `FileNotFoundError` whose text names the stdout log's path
  (`[Errno 2] No such file or directory: '<log_dir>/stdout.log'`); any other `OSError` propagates.
- `append(log_dir, stdout, stderr)`: appends `stdout` to the stdout log and `stderr` to the stderr log; each file is
  closed before the call returns, so a process that dies later keeps what was appended. `OSError` propagates.

### 4.5 `VerifyService.run_suite` (service)

`VerifyService(runner: CommandRunner, logs: SuiteLogs)`;
`run_suite(self, commands: object, worktree: object, explore: object = None, *, log_dir: Path | None = None,
run_id: str | None = None, card: str | None = None) -> dict[str, object]`. Parameter names and kinds are pinned:
`commands`, `worktree` and `explore` positional-or-keyword (`explore` defaults to `None`); `log_dir`, `run_id`, `card`
keyword-only, each defaulting to `None`. (`am`'s `runner` keyword is the constructor's `runner` here.)

In order:

1. **Worktree.** Not a `str` or `pathlib.PurePath` → `ValueError(f"verify.run_suite needs an absolute worktree path,
   got {worktree!r}")`. Else `text = str(worktree).strip()`; when `text == ""`, `PurePath(text)` is not absolute, or
   `runner.is_directory(text)` is false → `ValueError(f"verify.run_suite needs an existing absolute worktree directory,
   got {worktree!r}")`. The worktree used from here on is `text`. Raises before anything runs.
2. **Plan.** `planned = plan_commands(commands)` followed by every `(entry, argv)` of `plan_explore_commands(explore)`
   for which `runner.resolves(argv[0], text)` is true; an entry whose program does not resolve is skipped like a blank
   one. The card's own `commands` are never checked with `resolves`. A planner's `ValueError` propagates; raises
   before anything runs.
3. **Ids.** `overlay = id_overlay(run_id, card)`; its `ValueError` propagates, before anything runs (so before the logs
   are started).
4. **Logs.** When `log_dir` is not `None`: `logs.start(log_dir)`; its `OSError` propagates before any command runs.
5. **Run.** For each `(command, argv)` in order: `result = runner.run(argv, text, overlay or None)` (the runner gets
   `None`, never `{}`, when no id is present). A `FileNotFoundError`, `PermissionError` or `NotADirectoryError` from the
   runner becomes `VerifyError(f"could not run {shown}: {error}", argv=argv)`, chained, where
   `shown = display(command, argv)`; the sections already appended stay. Then, when `log_dir` is set,
   `logs.append(log_dir, log_section(shown, result.exit_code, result.stdout), log_section(shown, result.exit_code, result.stderr))`. Then a zero
   exit appends `green_row` and goes on; a non-zero exit appends `red_row`, sets `detail` to
   `failure_detail(shown, result)` and returns at once with `passed` `False`: no later command runs or is logged.
6. **Result.** Every command green (or none planned): `{"passed": True, "verified": [...], "detail": ""}`. The dict has
   exactly the keys `passed`, `verified`, `detail`, in that order, with or without `log_dir`, with or without ids.

`run_suite` writes nothing but through `SuiteLogs`, and reaches the worktree only through `CommandRunner`.

### 4.6 `SubprocessCommandRunner` (adapter)

`SubprocessCommandRunner(processes: ChildProcesses, environment: Mapping[str, str], files: LocalFiles,
timeout: float = VERIFY_TIMEOUT)`, `VERIFY_TIMEOUT = 3600.0`. `environment` is the parent environment every child is
given (its caller, `bootstrap` in milestone 5, passes `os.environ`); the adapter copies it at construction and never
mutates it.

- `is_directory(path)`: `files.is_folder(Path(path))`.
- `resolves(program, cwd)`:
  - a `program` holding no `/`: `shutil.which(program, path=<the environment's PATH, else os.defpath>)` is not `None`;
    when it is `None`, `Path(cwd) / program` is a file;
  - an absolute `program`: it is a file;
  - a relative `program` holding a `/`: `Path(cwd) / program` is a file.
  Nothing is resolved against this process's own working directory (deviation 2, section 5).
  "Is a file" is `files.is_file(path)` (`LocalFiles.is_file(path: Path) -> bool`, symlinks followed, `False` for a
  missing path or a folder); the adapter calls no `Path` method that reads the disk.
- `run(argv, cwd, env)`: `processes.run_captured(argv, cwd=Path(cwd), env=child_environment(environment, env),
  timeout=timeout)`. An exit code becomes `CommandResult(code, stdout, stderr)`; a timeout becomes
  `CommandResult.timed_out(timeout, stdout, stderr)` with whatever the streams held when the tree was killed. The
  launch errors of `run_captured` propagate.

`ChildProcesses.run_captured(argv: list[str], *, cwd: Path, env: Mapping[str, str], timeout: float)
-> tuple[int | None, str, str]` (infra):

- starts `argv` with no shell in `cwd`, with exactly `env` as its environment, stdin on the null device, stdout and
  stderr on two pipes, as the leader of a new session (`start_new_session=True`);
- reads both streams to their end as text: UTF-8 whatever the locale, undecodable bytes replaced by U+FFFD
  (`errors="replace"`), universal newlines (`\r\n` and a lone `\r` read as `\n`), exactly as `subprocess` reads text
  mode with `encoding="utf-8", errors="replace"`;
- returns `(exit_code, stdout, stderr)`, the exit code negative when a signal ended the child;
- when `timeout` seconds pass before the child ends and both streams close, calls `kill_tree` on it (its whole group
  dies), drains what is left of both streams, and returns `(None, stdout, stderr)`;
- the leader is not reaped (no `wait`, no `poll`) before the timeout decision, because `kill_tree` signals nothing for a
  reaped process: a command that exits 0 but leaves a grandchild holding a pipe open still has its group killed;
- on any other exception while waiting, kills the tree and re-raises;
- a missing executable, a non-executable file or a missing `cwd` raise the `OSError` `subprocess.Popen` raises
  (`FileNotFoundError`, `PermissionError`, `NotADirectoryError`), and no process is left.

### 4.7 `LocalSuiteLogs` (adapter)

`LocalSuiteLogs(files: LocalFiles)`, `STDOUT_LOG = "stdout.log"`, `STDERR_LOG = "stderr.log"` (the names `runstore`'s
`logs` command reads, `unlit/modules/runstore/domain/store_layout.py`).

- `start(log_dir)`: `files.write_text(log_dir / STDOUT_LOG, "")`, then the same for `STDERR_LOG`.
- `append(log_dir, stdout, stderr)`: `files.append_text(log_dir / STDOUT_LOG, stdout)`, then `STDERR_LOG`.
- `LocalFiles.write_text(path, text)`: writes `text` as UTF-8 (`errors="replace"`), replacing what the file held; the
  folder is not created (a missing one raises `FileNotFoundError`, text as `Path.write_text` gives it).
  `LocalFiles.append_text(path, text)`: opens for append, UTF-8, `errors="replace"`, writes, closes; the folder is not
  created.

### 4.8 Error paths

| Input or event | Answer |
|---|---|
| A worktree that is not a `str` or path | `ValueError` ("needs an absolute worktree path"), before anything runs |
| A blank, relative, missing or non-folder worktree | `ValueError` ("needs an existing absolute worktree directory"), before anything runs |
| A malformed `commands`, Explore entry or id | the planner's `ValueError`, before anything runs and before the logs start |
| An Explore command whose program does not resolve | skipped, as a blank entry is |
| A card command whose program does not exist | `VerifyError("could not run <shown>: <error>", argv=...)`, the earlier sections kept |
| A missing `log_dir` | `FileNotFoundError` naming `<log_dir>/stdout.log`, before any command runs |
| A command that exits non-zero, or is killed by a signal | a red row; the suite stops |
| A command that runs past the timeout | its tree killed; a red row `exit -9 (signal SIGKILL) — unlit: timed out after <s>s; …` |
| Output that is not UTF-8 | replaced by U+FFFD in the row, the detail and the logs |
| Stale `UNLIT_RUN_ID` / `UNLIT_CARD_ID` in the parent environment | never reach the child unless the overlay sets them |

## 5. Deviations (each a section of `docs/project/engine-deviations.md`)

1. **A verification command has a timeout and its tree dies with it.** `am`: `run_command` waits forever; stdin is the
   parent's; the child shares the engine's process group; text is decoded with the locale's encoding. `unlit`: each
   command runs in a session of its own with stdin at EOF and UTF-8 decoding; after `VERIFY_TIMEOUT` (3600 s) the whole
   group is killed and the command reads as red with the `timed out` line. Differs from: no recording or `am` test
   holds a hung command, a command reading stdin, or a non-UTF-8 locale. Pins: the adapter tests of section 6.3 on the
   timeout, stdin and session. Milestone 5's replay must expect nothing different: no recording runs a verification
   command that hangs or reads stdin.
2. **An Explore command's program is never resolved against the engine's own working folder.** `am`:
   `shutil.which(head)` resolves a relative name holding a `/` against the process's working folder, so a file there
   can make an Explore command run (and then fail to launch in the worktree, escalating the run). `unlit`: such a name
   is resolved only against the worktree, and a bare name against the given environment's `PATH`, then the worktree.
   Differs from: no recording or `am` test. Pin: `U::test_resolves`. Milestone 5's replay must expect nothing
   different.

The `AM_` → `UNLIT_` names in the replayed cases are the naming rule (PD §5 l. 112-116), not a deviation; the seam
map's preamble says how the replay translates them. Passing `None` instead of calling a two-parameter runner is the
port's shape (the strict-runner rule of `am` is about a Python callable; the port has one signature), so it is a
reshaping, written in the map, not a deviation.

## 6. Tests

Abbreviations used here and in the maps: `L` `tests/modules/workflow/application/logic/test_suite_report.py`;
`R` `tests/modules/workflow/domain/test_command_result.py`; `V`
`tests/modules/workflow/application/services/test_verify.py`; `S`
`tests/modules/workflow/application/services/test_verify_replay.py`; `PC`
`tests/modules/workflow/application/ports/test_command_runner.py`; `PL`
`tests/modules/workflow/application/ports/test_suite_logs.py`; `U`
`tests/modules/workflow/adapters/test_subprocess_command_runner.py`; `G`
`tests/modules/workflow/adapters/test_local_suite_logs.py`; `C`
`tests/modules/workflow/adapters/test_verify_command_replay.py`; `A`
`tests/modules/workflow/application/logic/test_command_output_replay.py` (existing).

No test reads the clock, sleeps to wait, asserts a duration, reads `os.environ` in an adapter test, or reaches a
private name.

### 6.1 Unit, pure: `L` and `R`

Why unit: pure functions and a value, built and asked.

- `L::test_display` (table: a string shown as given; a tuple and a list joined by spaces).
- `L::test_a_green_row_has_exactly_three_keys` (tail from the last stdout line, flattened; tuple command kept).
- `L::test_a_red_row_leads_with_the_exit_label` (table from `am` l. 274-420: ANSI and 400 `E`s → `"exit 1 — " +
  "E" * 291 + "…"`; `-11` with `Segmentation fault`; `-200` silent → `exit -200 (signal 200) — no output`; 5000 `P`s
  on stdout; stderr beats a green stdout; CRLF; `300`).
- `L::test_failure_detail_is_capped_at_six_hundred` (the 400 `E`s whole; 5000 `P`s → length 601, no `\x1b`).
- `L::test_log_section` (table: text with and without a trailing newline; empty text; a signal code in the header).
- `R::test_a_timed_out_result_is_red_and_says_so` (table: empty stderr; stderr ending in `\n`; stderr without one;
  `seconds` `2.0` → `2s`, `0.5` → `0.5s`).

### 6.2 Integration, the service: `V`, `S`, `PC`, `PL`

Why integration: the service is driven over its two ports, faked in `tests/fakes/` (the precedent:
`tests/modules/harness/application/services/test_probe_replay.py`). There is no controller use case to drive yet.

Fakes:

- `FakeCommandRunner(answers=(), *, directories=(), unresolvable=())`: `answers` is a sequence of
  `(when: list[str], answer: CommandResult | BaseException)`; `run` appends `(list(argv), cwd, dict(env) or None)` to
  `calls`, then answers with the first entry whose every `when` token is an element of `argv`, raising it when it is
  an exception; no match raises `AssertionError` naming the argv. `is_directory(path)` is `path in directories`;
  `resolves(program, cwd)` is `program not in unresolvable` and appends `(program, cwd)` to `resolved`.
- `FakeSuiteLogs(folders=())`: `files: dict[Path, str]`; `start(log_dir)` raises
  `FileNotFoundError(2, "No such file or directory", str(log_dir / "stdout.log"))` when `log_dir` is not in `folders`,
  else sets both `log_dir / "stdout.log"` and `log_dir / "stderr.log"` to `""`; `append` concatenates, raising the same
  way for an unknown folder.

Tests:

- `PC::test_the_fake` and `PL::test_the_fake`: each method of each fake answers as its port's contract says (the
  pattern of `test_role_files.py`), including the scripted exception, the no-match `AssertionError`, and the missing
  folder's exact text.
- `V::test_run_suite_takes_explore_before_the_keyword_only_options` (`inspect.signature` of `VerifyService.run_suite`).
- `V::test_an_explore_command_whose_program_does_not_resolve_is_skipped` (closes Finding 1 of `test_verify.md`):
  typecheck `"no separate lint command; see CLAUDE.md"` and lint `["ruff check ."]` with `no` unresolvable → only the
  suite and `ruff` run; `resolved` is `[("no", <worktree>), ("ruff", <worktree>)]`; a card command whose program is in
  `unresolvable` is still run (and `resolved` never names it).
- `V::test_a_timed_out_command_is_a_red_row_and_stops_the_suite`: the fake answers `CommandResult.timed_out(3600.0,
  "partial\n", "")` for the first of two commands → one red row with tail
  `exit -9 (signal SIGKILL) — unlit: timed out after 3600s; the command and what it started were killed`, the detail
  likewise, the second never run, both log sections carry the added line.
- `V::test_the_runner_gets_no_overlay_without_ids` (table: no ids, both blank, `None` and blank → `env` `None`).
- `S::test_each_run_suite_case_answers_what_am_recorded` — parametrized over the 97 cases that call `run_suite` and
  not `run_command`, id = case id (section 6.4).

### 6.3 Unit, the adapters: `U`, `G`, `C`

Why unit: an adapter over its `infra/` client, checked for what it translates. Like
`tests/modules/harness/adapters/test_subprocess_probe_runner.py`, the client is the real one and the child is
`sys.executable -c ...`; folders are made in `tmp_path`. The parent environment is a dict the test builds (never
`os.environ`), holding at least `PATH: os.defpath`.

`U`:

- `test_the_exit_code_and_both_streams_are_returned` (stdout and stderr kept apart).
- `test_the_command_runs_in_its_cwd` (the child prints `os.getcwd()`; compared with `LocalFiles().real_path(tmp_path)`).
- `test_stdin_is_at_eof` and `test_the_command_runs_in_a_session_of_its_own`.
- `test_undecodable_output_is_replaced` (`b'ok \xff done\n'` → `"ok � done\n"`) and
  `test_crlf_output_reads_as_newlines`.
- `test_a_signal_kill_is_a_negative_code` (`os.kill(os.getpid(), SIGKILL)` → `-9`).
- `test_shell_metacharacters_are_argv_words` (`;`, `touch <marker>` handed as argv; the marker never appears).
- `test_a_command_that_cannot_start_raises` (table: missing executable → `FileNotFoundError`; a file without the
  execute bit → `PermissionError`; a missing `cwd` → `FileNotFoundError`).
- `test_the_child_environment` (table, `am` l. 1163-1240 reshaped: parent with a sentinel and `PATH`, overlay both ids →
  both seen, sentinel and `PATH` kept; parent with stale ids and a full overlay → the overlay's; stale ids and no
  overlay → neither; stale ids and an overlay of `UNLIT_CARD_ID` only → only that). Closes Finding 2 of
  `test_verify.md`.
- `test_the_parent_environment_is_never_changed` (the dict passed in compares equal to its copy afterwards).
- `test_a_timeout_kills_what_the_command_started` (timeout `2.0`; a child that writes `ready` on stdout, starts a
  grandchild holding a FIFO, then sleeps; the grandchild's FIFO reaches EOF after `run` returns, read through
  `select`/`os.read` as in `test_a_timeout_kills_what_the_probe_started`; the result is
  `CommandResult.timed_out(2.0, "ready\n", "")`).
- `test_the_default_timeout_is_an_hour` (`VERIFY_TIMEOUT == 3600.0` and the constructor's default is it).
- `test_is_directory` (table: a folder, a file, a missing path, a symlink to a folder).
- `test_resolves` (table: a bare name in a `bin` folder named by the given `PATH` → true; a bare name nowhere → false;
  a bare name not on `PATH` but a file in `cwd` → true; an absolute file → true; an absolute missing path → false;
  `./tool` present in `cwd` → true; `./tool` absent → false). Pins deviation 2.

`G`:

- `test_start_creates_or_empties_both_logs` (stale content truncated, both files present and empty).
- `test_start_in_a_missing_folder_raises_naming_the_stdout_log` (exact text).
- `test_append_adds_to_each_log_in_order` (two appends read back in order between calls).
- `test_a_replacement_character_is_written_back_out` (`"ok � done\n"` round trip; a lone surrogate does not
  raise).

`C` (the adapter half of the seam replay, section 6.4):

- `test_each_run_command_case_answers_what_am_recorded` — the 5 `run_command` cases.
- `test_each_recorded_command_runs_as_the_suite_replay_says` — parametrized over the `RUNS` table: each entry runs
  through `SubprocessCommandRunner` in the case folder, with its overlay, over a parent holding `UNLIT_RUN_ID` and
  `UNLIT_CARD_ID` both `stale`, and gives the entry's exit code, stdout and stderr and writes the entry's files.

### 6.4 The seam replay

The support file `tests/modules/workflow/verify_recording.py` gains (the recording stays read-only):

- `suite_cases()` and `command_cases()`: a `pytest.param` per case calling `run_suite` (and not `run_command`), and per
  case calling `run_command`, in recording order, id = case id.
- `translate(value)`: every string and key with `AM_RUN_ID` → `UNLIT_RUN_ID` and `AM_CARD_ID` → `UNLIT_CARD_ID`
  (`AM_TEST_SENTINEL` and every other word unchanged). Applied to every case's `given`, `returned` and `observed`
  before use. That this changes nothing else is asserted once: the translated recording holds no `AM_RUN_ID` or
  `AM_CARD_ID`.
- `build(value)`: `{"$path": p}` → `Path(p)`, `{"$tuple": [...]}` → a tuple, `{"$bytes": s}` → `s.encode()`; and
  `plain(value)`, its inverse for the service's answers (a tuple → `{"$tuple": ...}`).
- `RUNS`: a table from a recorded command text (masked, translated) to what it gives when it runs: `exit_code`,
  `stdout`, `stderr` (they may hold `<case>`), `writes` (masked path → text, for the commands that write a marker or
  an id file), and `overlay` (the overlay its case hands it, `None` when absent). One entry per distinct command of the
  30 cases with a `run_suite` step that has no `runner` (33 such steps, 37 distinct commands; the non-iterable `7` is
  not a command). Its truth is
  `C::test_each_recorded_command_runs_as_the_suite_replay_says`.

`S` replays a case's steps in order, each with a fresh `FakeCommandRunner` and the case's one `FakeSuiteLogs`:

- masks: `<case>` becomes `/case` (an absolute path nothing creates), `<python>` is kept as written; recorded values
  are expanded the same way before comparing;
- setup steps: `mkdir` adds the folder to the runner's `directories` and the logs' `folders`; `write`, `chmod`,
  `path_prepend`, `env`, `repo`, `capture` and `snapshot` set nothing up at this tier (the fake runner resolves every
  program; the service reads no environment), and `snapshot` and `capture` contribute nothing to compare;
- a step's runner: its recorded `answers` (`when` tokens; a `raise` name built as
  `FileNotFoundError(2, "No such file or directory", argv[0])`, `PermissionError(13, "Permission denied", argv[0])` or
  `NotADirectoryError(20, "Not a directory", argv[0])`, the recorder's `COMMAND_ERRORS`); a step with no `runner` takes
  its answers from `RUNS`, keyed by the full argv of each command;
- each step's answer is compared with the recorded entry: `{"returned": plain(result)}`, or `{"raised": {type,
  message, attributes}}` (the class name, the whole `str`, and for `VerifyError` `.message` and `.argv`);
- observations: `command_calls` (only for steps whose runner has `record: true`) is the fake's calls as
  `{"argv", "cwd", "env": "absent" if None else env}`; `files` of a log file is the fake logs' text, of a marker or id
  file is the `RUNS` entry's `writes` text when its command ran and `None` when it did not; `digests` are the length and
  sha256 of the fake log text with `/case` written back as `<case>`; `dirs` and `snapshots` are `[]` (the service wrote
  nothing outside the logs); `environ`, `trees` and `captured` are not compared here.

`C::test_each_run_command_case_answers_what_am_recorded`: the case's `env` step becomes the adapter's parent
environment (its non-`None` values; translated); the `run_command` step runs through `SubprocessCommandRunner` with
`<case>` = `tmp_path`, `<python>` = `sys.executable`; the returned `CommandResult` is compared with the recorded one
(its stdout is the JSON the probe prints, translated); `environ` is compared with the parent dict after the call.

`A::test_every_verify_case_is_accounted_for` is extended, never loosened: 119 cases = 17 pure + 97 suite + 5 command,
each case in exactly one group, plus its existing assertions.

## 7. The maps

### 7.1 `docs/project/engine-test-map/test_verify.md`

- `Source:` names both cards (`b17113d5`, `4ecbfcef`); the abbreviations line gains `L`, `V`, `S`, `U`, `G`, `C` (`R` already
  names `tests/modules/workflow/domain/test_command_result.py`).
- Every row now `left` with `card 03.4.2.2` is replaced. Rules:
  - an `am` test whose recorded case calls `run_suite` → `reshaped`, naming `S::test_each_run_suite_case_answers_what_am_recorded[<case id>]`
    (every parameter id for a parametrized test), and, for a case whose step has no `runner`,
    `C::test_each_recorded_command_runs_as_the_suite_replay_says`; the note says "replayed over the fakes; the real
    commands in `C`" where that applies;
  - the five `run_command` tests (l. 1163-1220) → `reshaped`, naming `C::test_each_run_command_case_answers_what_am_recorded[<case id>]`
    and `U::test_the_child_environment` (or `U::test_the_parent_environment_is_never_changed` for l. 1220);
  - `test_run_suite_takes_explore_by_name_before_the_keyword_only_runner:547` → `reshaped`,
    `V::test_run_suite_takes_explore_before_the_keyword_only_options`, note: the runner is the constructor's;
  - `test_the_engine_binds_the_real_explore_dump_into_the_run:867` and
    `test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase:895` stay `left`, note: the binding is the
    walk (arguments) card of S6; the `run_suite` half: the `S` row of its case.
- `## Where each name went`: the `card 03.4.2.2` row is replaced by real places (`run_command` → `SubprocessCommandRunner.run`
  over `ChildProcesses.run_captured`; `_explore_command_runnable` → `CommandRunner.resolves` and its adapter;
  `_required_worktree` → step 1 of `VerifyService.run_suite` with `CommandRunner.is_directory`; `CommandRunner` → the
  port; `DETAIL_MAX`, `_display`, `_log_command`/`_append_section` → `suite_report.py`; `STDOUT_LOG`, `STDERR_LOG`,
  `_start_logs` → `local_suite_logs.py` behind `SuiteLogs`; `run_suite` → `VerifyService.run_suite`).
- Findings 1 and 2 are rewritten as closed by the tests that close them (`V::test_an_explore_command_whose_program_does_not_resolve_is_skipped`;
  `U::test_the_child_environment`), each ending `Closed by card 4ecbfcef.`; Findings 3 and 4 stay. New findings:
  - the composition of the service and the real adapters is proved in two halves joined by `RUNS`, never in one test,
    because no tier may hold a service and an adapter together; milestone 5's replay of the full recordings runs them
    together. Milestone 5.
- `## Added` gains every new test of section 6 not named in a row.

### 7.2 `docs/project/engine-test-map/steps_seam_verify.md`

- The preamble gains: the masks of each tier (section 6.4), the `AM_` → `UNLIT_` translation, and the split of a
  real-runner case into `S` and `C`.
- The 102 `left` rows become `replayed`: the 97 suite cases naming `S::test_each_run_suite_case_answers_what_am_recorded[<id>]`
  (and `C::test_each_recorded_command_runs_as_the_suite_replay_says` for the 30 real-runner cases); the 5 command cases
  naming `C::test_each_run_command_case_answers_what_am_recorded[<id>]`. The note of
  `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` says `trees` and `captured` are not compared.
- Finding 1 is replaced by: (1) `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` observes a real
  repository, which no tier of this card builds around the service; the service reaches the worktree only through
  `CommandRunner`, and `C` runs that case's command for real. None, by design. (2) The real-runner cases are proved in
  two halves (as in 7.1). Milestone 5.
- The accounted-for sentence names the 17 / 97 / 5 split.

### 7.3 `docs/project/engine-deviations.md`

The two sections of section 5, in the file's style, after the last section, each naming its pinning tests and the
commit that lands it.

## 8. Out of scope

- Any controller use case, `contract/` change, `bootstrap/` wiring of the adapters, or `cli/` command (S6, milestone 5).
- Reading a verify timeout from `unlit.toml` (milestone 5, with the run settings).
- Binding `explore`, `run_id` and `card` from a running context (the walk cards of S6).
- `FilesPort`, `GitPort` and every other step (S1, S3).
- The README's milestone 4 section (S7).

## 9. Done when

- The files of section 3 exist with the behaviour of section 4 and contract-only docstrings.
- The tests of section 6 pass; the maps of section 7 hold no `card 03.4.2.2` row and no row naming a missing test; the
  deviations file has the two sections.
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are green.

## 10. For the planner

- Four tasks fit, in this order, each leaving the gates green:
  1. `CommandResult.timed_out` and `suite_report.py` with `R` and `L`.
  2. The two ports, the two fakes, `VerifyService`, with `PC`, `PL`, `V` (the ports land with their user, so the
     dead-code guard is satisfied in the same task).
  3. `ChildProcesses.run_captured`, `LocalFiles.write_text`/`append_text`, the two adapters, with `U` and `G`.
  4. The replay (`verify_recording.py` additions, `RUNS`, `S`, `C`, the extended `A`), both maps, the deviations file.
- Run `uv run xarch where` on every new path before creating it, and `uv run xarch check --strict` after each task.
- The `RUNS` table is the riskiest piece: write it by reading each recorded command, then let
  `C::test_each_recorded_command_runs_as_the_suite_replay_says` correct it; never weaken `S` to make a wrong entry pass.
- Review focus to pin in the owning task: a command that exits 0 but leaves a grandchild holding its stdout (the
  timeout fires; the row is red, not green) in `U`; a `log_dir` that disappears between two commands (`append`'s
  `OSError` propagates, the earlier sections kept) in `V`; a worktree given as a `Path` with surrounding spaces in its
  `str` (stripped, then checked) in `V`; an Explore lint list holding the same program twice (both run, `resolves`
  asked twice) in `V`; an overlay never mutating the adapter's copy of the parent environment across two runs in `U`.

---

# 03.4.2.2 workflow: verify, running the commands and the suite — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over the running half of `am`'s verify step: the `CommandRunner` and `SuiteLogs` ports with their real adapters, the report rules of a suite, `VerifyService.run_suite`, a timeout that kills a command's whole process tree, the replay of the 102 seam cases that run commands, and both maps closed.

**Architecture:** The pure report rules go in `application/logic/suite_report.py`, `CommandResult.timed_out` in `domain/`. `VerifyService` (`application/services/verify.py`) runs the suite over two ports: `CommandRunner` (worktree check, program resolution, running a command) and `SuiteLogs` (the two log files). `SubprocessCommandRunner` sits over a new `ChildProcesses.run_captured` (`infra/`), and `LocalSuiteLogs` over three new `LocalFiles` methods. The child-environment rule moves from `application/logic/` to `domain/` as `ChildEnvironment`, because an adapter may not import `application/logic/` (see "Where this plan departs from the spec"). The seam replay is split: `S` drives the service over fakes, `C` runs the real commands, and the `RUNS` table in the support file joins the two.

**Tech Stack:** Python 3.13, stdlib (`subprocess`, `shutil`, `shlex`, `signal`, `pathlib`, `dataclasses`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/03-4-2-2-workflow-4ecbfcef.md` (prepended above, verbatim). The executor reads both.

## Global Constraints

- Gates, every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green before the commit.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, no implementation notes, no comparison with `am`.
- `tests/scenario/` is frozen: read `tests/scenario/recordings/seams/steps.json`, never write it.
- The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`) is read, never edited, never imported.
- Never loosen the profile, a guard, a gate or an existing test. Moving a test to the file of the code it tests (Task 3) is not loosening it: its rows stay.
- The engine speaks as `unlit`: `UNLIT_RUN_ID`, `UNLIT_CARD_ID`; no other word changes.
- Messages are the spec's exact strings (section 4); the dash in rows and details is U+2014 with one space each side.
- Adapters and their tests never use `os.environ`, `os.getenv`, `.resolve()`, `os.path.realpath`, `os.getcwd` (the test of a child's cwd compares with `LocalFiles().real_path(tmp_path)`); an adapter must import an `infra/` client.
- No test reads the clock, sleeps to wait, asserts a duration, or reaches a private name. Real commands are `sys.executable -c ...`.
- Lines are at most 140 characters (`ruff.toml`). Tables are `pytest.mark.parametrize` with `pytest.param(..., id=...)`; no branch in a test body.
- Nothing wires the service into a controller, `contract/`, `bootstrap/` or `cli/`.
- `uv run xarch where <path>` before creating each new file; every path below was checked while writing this plan and agrees with the spec's section 3 except `domain/child_environment.py`, which is new here (see below).

## Where this plan departs from the spec's text (and why)

1. **`child_environment` moves to `domain/` as the class `ChildEnvironment`.** Spec 4.6 has `SubprocessCommandRunner.run` call `child_environment(environment, env)` from `application/logic/command_plan.py`, but `uv run xarch where unlit/modules/workflow/adapters/subprocess_command_runner.py` says an adapter may import only its module's `adapters/`, `application/ports/` and `domain/`, `kernel/`, `infra/` and `contract/`s; `xarch where` wins (spec section 3). A top-level function in `domain/` fails `xarch check --strict` (`domain/ of modules/workflow holds classes`), so the rule becomes `ChildEnvironment(parent).with_overlay(overlay)` in `unlit/modules/workflow/domain/child_environment.py`, with `RUN_ID_ENV` and `CARD_ID_ENV` beside it; `command_plan.py` imports the two names from there for `id_overlay`. Behaviour is unchanged; `ChildEnvironment` copies the parent when it is built, which is what the adapter needs ("copies it at construction and never mutates it"). Card `b17113d5`'s three tests move with it, to `tests/modules/workflow/domain/test_child_environment.py` (alias `N` in the map), unchanged in their rows. Task 3.
2. **`FakeCommandRunner.calls` records `None if env is None else dict(env)`**, not `dict(env) or None`, so an empty overlay passed by mistake would show as `{}` and `V::test_the_runner_gets_no_overlay_without_ids` could catch it.
3. **`RUNS` entries carry `cwd`** (masked, default `"<case>"`) besides the spec's fields: the command that prints its working folder must run in `<case>/wt` for `C` to prove its recorded `<case>/wt`. `C` makes that folder.
4. **`repo` makes a folder in `S`**, like `mkdir`: the case `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` uses the repository as its worktree, which the fake runner must know as a directory. Nothing else about the repository is replayed.
5. **More test names than the spec lists**, each under `## Added` of `test_verify.md`: `PC::test_the_fake_records_its_calls_and_copies_them`, `PC::test_the_fake_raises_a_scripted_error_and_refuses_an_unscripted_argv`, `PL::test_the_fake_refuses_a_missing_folder_naming_the_stdout_log`, the four Review Focus tests of `V`, and `A::test_the_translation_renames_only_the_id_variables` (the spec's "asserted once"). The Review Focus case of `U` is a second row of `U::test_a_timeout_kills_what_the_command_started`.
6. **Six tasks, not four.** The spec's task 3 is split into the `ChildEnvironment` move (Task 3), the runner (Task 4) and the logs (Task 5): each can be rejected on its own.
7. **`C` also checks no other file is written**: the files under the case folder after a `RUNS` entry runs are exactly its `writes`, which proves the `; touch` marker of the shell-metacharacter case never appears.

## Review Focus

1. A command that exits 0 but leaves a grandchild holding its stdout: the timeout still fires and the row is red, not green — row `a command that exits 0 but leaves a grandchild holding its streams` of `U::test_a_timeout_kills_what_the_command_started` (Task 4).
2. A `log_dir` that disappears between two commands: `append`'s `FileNotFoundError` propagates and the first command's sections stay — `V::test_a_log_dir_that_disappears_between_two_commands_raises_and_keeps_the_first_section` (Task 2).
3. A worktree given as a `Path` whose text has surrounding spaces: stripped, then checked, and the stripped text is the cwd — `V::test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked` (Task 2).
4. An Explore lint list naming the same program twice: both run, `resolves` is asked twice — `V::test_an_explore_lint_list_naming_one_program_twice_runs_both` (Task 2).
5. An overlay never mutating the adapter's copy of the parent environment across two runs, nor a later change to the caller's dict reaching a child — `U::test_the_parent_environment_is_never_changed` (Task 4).

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/command_result.py` (modify) | 1 | gains `TIMED_OUT_EXIT_CODE` and `CommandResult.timed_out` |
| `unlit/modules/workflow/application/logic/suite_report.py` (create) | 1 | `DETAIL_MAX`, `display`, `green_row`, `red_row`, `failure_detail`, `log_section` |
| `tests/modules/workflow/domain/test_command_result.py` (modify) | 1 | `R` |
| `tests/modules/workflow/application/logic/test_suite_report.py` (create) | 1 | `L` |
| `unlit/modules/workflow/application/ports/command_runner.py` (create) | 2 | `CommandRunner` |
| `unlit/modules/workflow/application/ports/suite_logs.py` (create) | 2 | `SuiteLogs` |
| `unlit/modules/workflow/application/services/verify.py` (create) | 2 | `VerifyService.run_suite` |
| `tests/fakes/fake_command_runner.py`, `tests/fakes/fake_suite_logs.py` (create) | 2 | `FakeCommandRunner`, `FakeSuiteLogs` |
| `tests/modules/workflow/application/ports/test_command_runner.py`, `test_suite_logs.py` (create) | 2 | `PC`, `PL` |
| `tests/modules/workflow/application/services/__init__.py`, `test_verify.py` (create) | 2 | `V` |
| `unlit/modules/workflow/domain/child_environment.py` (create) | 3 | `RUN_ID_ENV`, `CARD_ID_ENV`, `ChildEnvironment` |
| `unlit/modules/workflow/application/logic/command_plan.py` (modify) | 3 | loses the two names and `child_environment` |
| `tests/modules/workflow/domain/test_child_environment.py` (create) | 3 | `N` |
| `tests/modules/workflow/application/logic/test_command_plan.py` (modify) | 3 | loses the three moved tests |
| `unlit/infra/child_processes.py` (modify) | 4 | `ChildProcesses.run_captured`; `kill_tree` takes any `Popen` |
| `unlit/infra/files.py` (modify) | 4, 5 | `LocalFiles.is_file` (4); `write_text`, `append_text` (5) |
| `unlit/modules/workflow/adapters/subprocess_command_runner.py` (create) | 4 | `VERIFY_TIMEOUT`, `SubprocessCommandRunner` |
| `tests/modules/workflow/adapters/test_subprocess_command_runner.py` (create) | 4 | `U` |
| `unlit/modules/workflow/adapters/local_suite_logs.py` (create) | 5 | `STDOUT_LOG`, `STDERR_LOG`, `LocalSuiteLogs` |
| `tests/modules/workflow/adapters/test_local_suite_logs.py` (create) | 5 | `G` |
| `tests/modules/workflow/verify_recording.py` (modify) | 6 | `translate`, `TRANSLATED`, `is_suite`, `is_command`, `suite_cases`, `command_cases`, `expand`, `build`, `plain`, `Run`, `py`, `RUNS` |
| `tests/modules/workflow/application/services/test_verify_replay.py` (create) | 6 | `S` |
| `tests/modules/workflow/adapters/test_verify_command_replay.py` (create) | 6 | `C` |
| `tests/modules/workflow/application/logic/test_command_output_replay.py` (modify) | 6 | `A`, extended |
| `docs/project/engine-test-map/test_verify.md`, `steps_seam_verify.md`, `docs/project/engine-deviations.md` (modify) | 6 | the maps and the two deviations |

Where a command below prints a test count, the count is what the prototype of this plan printed; a different count with every test passing is not a failure.

---

### Task 1: `CommandResult.timed_out` and the report rules

**Files:**
- Modify: `unlit/modules/workflow/domain/command_result.py` (whole file below)
- Create: `unlit/modules/workflow/application/logic/suite_report.py`
- Modify: `tests/modules/workflow/domain/test_command_result.py` (whole file below)
- Create: `tests/modules/workflow/application/logic/test_suite_report.py`

**Interfaces:**
- Consumes: `command_output.py` (existing): `last_line(text) -> str`, `plain_text(text, max_chars=300) -> str`, `command_diagnostic(stdout, stderr, fallback) -> str`, `exit_label(exit_code: int) -> str`.
- Produces: `TIMED_OUT_EXIT_CODE: int` (`-9`); `CommandResult.timed_out(seconds: float, stdout: str, stderr: str) -> CommandResult`; in `suite_report.py`: `DETAIL_MAX = 600`, `display(command: object, argv: list[str]) -> str`, `green_row(command: object, result: CommandResult) -> dict[str, object]`, `red_row(command: object, result: CommandResult) -> dict[str, object]`, `failure_detail(shown: str, result: CommandResult) -> str`, `log_section(shown: str, exit_code: int, text: str) -> str`.

- [ ] **Step 1: Write the failing tests**

Replace `tests/modules/workflow/domain/test_command_result.py` with:

```python
"""Unit: `CommandResult`, the record of a finished command."""

import dataclasses

import pytest

from unlit.modules.workflow.domain.command_result import TIMED_OUT_EXIT_CODE, CommandResult


def test_a_command_result_is_a_frozen_value():
    result = CommandResult(2, "out\n", "err\n")
    assert [field.name for field in dataclasses.fields(CommandResult)] == ["exit_code", "stdout", "stderr"]
    assert (result.exit_code, result.stdout, result.stderr) == (2, "out\n", "err\n")
    assert result == CommandResult(exit_code=2, stdout="out\n", stderr="err\n")
    assert result != CommandResult(exit_code=0, stdout="out\n", stderr="err\n")
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.exit_code = 0


NOTICE = "unlit: timed out after {}; the command and what it started were killed\n"


@pytest.mark.parametrize("seconds, stderr, expected", [
    pytest.param(2.0, "", NOTICE.format("2s"), id="empty stderr"),
    pytest.param(2.0, "half\n", "half\n" + NOTICE.format("2s"), id="stderr ending in a newline"),
    pytest.param(2.0, "half", "half\n" + NOTICE.format("2s"), id="stderr without a newline"),
    pytest.param(0.5, "", NOTICE.format("0.5s"), id="a fraction of a second"),
    pytest.param(3600.0, "", NOTICE.format("3600s"), id="an hour"),
])
def test_a_timed_out_result_is_red_and_says_so(seconds, stderr, expected):
    result = CommandResult.timed_out(seconds, "partial\n", stderr)
    assert result == CommandResult(-9, "partial\n", expected)
    assert TIMED_OUT_EXIT_CODE == -9
```

Create `tests/modules/workflow/application/logic/test_suite_report.py`:

```python
"""Unit: how a verification suite reports a command."""

import pytest

from unlit.modules.workflow.application.logic.suite_report import (
    DETAIL_MAX,
    display,
    failure_detail,
    green_row,
    log_section,
    red_row,
)
from unlit.modules.workflow.domain.command_result import CommandResult

ANSI_ES = CommandResult(1, "", "\x1b[31m" + "E" * 400 + "\x1b[0m")
LONG_PS = CommandResult(2, "\x1b[32m" + "P" * 5000 + "\x1b[0m", "")


@pytest.mark.parametrize("command, argv, shown", [
    pytest.param("uv run pytest -k 'not slow'", ["uv", "run", "pytest", "-k", "not slow"], "uv run pytest -k 'not slow'",
                 id="a string is shown as given"),
    pytest.param(("fake", "suite"), ["fake", "suite"], "fake suite", id="a tuple is its argv joined"),
    pytest.param(["fake", "suite"], ["fake", "suite"], "fake suite", id="a list is its argv joined"),
])
def test_display(command, argv, shown):
    assert display(command, argv) == shown


def test_a_green_row_has_exactly_three_keys():
    row = green_row(("fake", "suite"), CommandResult(0, "banner\n\x1b[32m7 passed\x1b[0m\n", "warn\n"))
    assert row == {"command": ("fake", "suite"), "ok": True, "tail": "7 passed"}
    assert list(row) == ["command", "ok", "tail"]
    assert isinstance(row["command"], tuple)


@pytest.mark.parametrize("result, tail", [
    pytest.param(ANSI_ES, "exit 1 — " + "E" * 291 + "…", id="ansi and an over-long stderr line"),
    pytest.param(CommandResult(-11, "", "Segmentation fault\n"), "exit -11 (signal SIGSEGV) — Segmentation fault", id="a signal code"),
    pytest.param(CommandResult(-200, "", ""), "exit -200 (signal 200) — no output", id="an unknown signal, silent"),
    pytest.param(LONG_PS, "exit 2 — " + "P" * 291 + "…", id="an over-long stdout line"),
    pytest.param(CommandResult(1, "7 passed\n", "DeprecationWarning: old API\n"), "exit 1 — DeprecationWarning: old API",
                 id="stderr beats a green stdout"),
    pytest.param(CommandResult(1, "", "boom  \r\n\r\n"), "exit 1 — boom", id="crlf"),
    pytest.param(CommandResult(300, "", "weird\n"), "exit 300 — weird", id="an out of range code"),
])
def test_a_red_row_leads_with_the_exit_label(result, tail):
    row = red_row("fake-suite", result)
    assert row == {"command": "fake-suite", "ok": False, "exit_code": result.exit_code, "tail": tail}
    assert list(row) == ["command", "ok", "exit_code", "tail"]


def test_failure_detail_is_capped_at_six_hundred():
    whole = failure_detail("fake-linter", ANSI_ES)
    capped = failure_detail("fake-suite", LONG_PS)
    assert whole == "verification failed: fake-linter — exit 1 — " + "E" * 400
    assert capped == "verification failed: fake-suite — exit 2 — " + "P" * 557 + "…"
    assert (DETAIL_MAX, len(capped), "\x1b" in capped) == (600, 601, False)


@pytest.mark.parametrize("shown, exit_code, text, section", [
    pytest.param("first", 0, "no newline", "==> first (exit 0)\nno newline\n", id="text without a trailing newline gains one"),
    pytest.param("first", 0, "one\ntwo\n", "==> first (exit 0)\none\ntwo\n", id="text with a trailing newline is kept"),
    pytest.param("first", 0, "", "==> first (exit 0)\n", id="empty text is the header alone"),
    pytest.param("second", -9, "killed", "==> second (exit -9 (signal SIGKILL))\nkilled\n", id="a signal code in the header"),
])
def test_log_section(shown, exit_code, text, section):
    assert log_section(shown, exit_code, text) == section
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_command_result.py tests/modules/workflow/application/logic/test_suite_report.py`
Expected: FAIL, two collection errors: `ImportError: cannot import name 'TIMED_OUT_EXIT_CODE'` and `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.suite_report'`.

- [ ] **Step 3: Write the implementation**

Replace `unlit/modules/workflow/domain/command_result.py` with:

```python
"""The record of a finished command."""

import signal
from dataclasses import dataclass

TIMED_OUT_EXIT_CODE = -signal.SIGKILL
"""The exit code of a command killed because it ran past its timeout: a kill by `SIGKILL`."""


@dataclass(frozen=True)
class CommandResult:
    """A command that ran to its end: its exit code and its captured streams.

    Equal by value and immutable. A non-zero `exit_code` is a value, never an error.
    """

    exit_code: int
    stdout: str
    stderr: str

    @classmethod
    def timed_out(cls, seconds: float, stdout: str, stderr: str) -> "CommandResult":
        """A command killed, with everything it started, after `seconds`: exit code `TIMED_OUT_EXIT_CODE`, `stdout` as
        given, and `stderr` followed by the line `unlit: timed out after <seconds:g>s; the command and what it started
        were killed`, on a line of its own."""
        separator = "\n" if stderr and not stderr.endswith("\n") else ""
        notice = f"unlit: timed out after {seconds:g}s; the command and what it started were killed\n"
        return cls(TIMED_OUT_EXIT_CODE, stdout, stderr + separator + notice)
```

Create `unlit/modules/workflow/application/logic/suite_report.py`:

```python
"""How a verification suite reports a command: how it is shown, its green or red row, the detail of a failed suite,
and its section of a log."""

from unlit.modules.workflow.application.logic.command_output import command_diagnostic, exit_label, last_line, plain_text
from unlit.modules.workflow.domain.command_result import CommandResult

DETAIL_MAX = 600
"""The most characters of a failed suite's detail, before its `ELLIPSIS`."""


def display(command: object, argv: list[str]) -> str:
    """`command` when it is a string, else the words of `argv` joined by single spaces."""
    return command if isinstance(command, str) else " ".join(argv)


def green_row(command: object, result: CommandResult) -> dict[str, object]:
    """The row of a command that exited 0: exactly `command` (kept as given), `ok` `True` and `tail`, the last stdout
    line flattened by `plain_text`."""
    return {"command": command, "ok": True, "tail": plain_text(last_line(result.stdout))}


def _reason(result: CommandResult) -> str:
    return f"{exit_label(result.exit_code)} — {command_diagnostic(result.stdout, result.stderr, None)}"


def red_row(command: object, result: CommandResult) -> dict[str, object]:
    """The row of a command that exited non-zero: exactly `command` (kept as given), `ok` `False`, its `exit_code`, and
    `tail`, `"<exit label> — <diagnostic>"` flattened by `plain_text`, so the exit label always leads."""
    return {"command": command, "ok": False, "exit_code": result.exit_code, "tail": plain_text(_reason(result))}


def failure_detail(shown: str, result: CommandResult) -> str:
    """`"verification failed: <shown> — <exit label> — <diagnostic>"` flattened by `plain_text` to at most
    `DETAIL_MAX` characters."""
    return plain_text(f"verification failed: {shown} — {_reason(result)}", DETAIL_MAX)


def log_section(shown: str, exit_code: int, text: str) -> str:
    """One command's section of a log: the line `==> <shown> (<exit label>)`, then `text` verbatim, then a newline only
    when `text` is not empty and does not end with one."""
    ending = "\n" if text and not text.endswith("\n") else ""
    return f"==> {shown} ({exit_label(exit_code)})\n{text}{ending}"
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_command_result.py tests/modules/workflow/application/logic/test_suite_report.py`
Expected: `22 passed`.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass, `All checks passed!`, `OK: no violations` with no `strict:` line.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain/command_result.py unlit/modules/workflow/application/logic/suite_report.py tests/modules/workflow/domain/test_command_result.py tests/modules/workflow/application/logic/test_suite_report.py
git commit -m "feat(workflow): a timed-out CommandResult, and the report rules of a verification suite"
```

---

### Task 2: The two ports, their fakes, and `VerifyService.run_suite`

**Files:**
- Create: `unlit/modules/workflow/application/ports/command_runner.py`
- Create: `unlit/modules/workflow/application/ports/suite_logs.py`
- Create: `unlit/modules/workflow/application/services/verify.py`
- Create: `tests/fakes/fake_command_runner.py`, `tests/fakes/fake_suite_logs.py`
- Create: `tests/modules/workflow/application/ports/test_command_runner.py`, `tests/modules/workflow/application/ports/test_suite_logs.py`
- Create: `tests/modules/workflow/application/services/__init__.py` (empty), `tests/modules/workflow/application/services/test_verify.py`

**Interfaces:**
- Consumes: Task 1's `suite_report.py` (`display`, `green_row`, `red_row`, `failure_detail`, `log_section`) and `CommandResult.timed_out`; `command_plan.py` (existing): `plan_commands(commands) -> list[tuple[object, list[str]]]`, `plan_explore_commands(explore) -> list[tuple[object, list[str]]]`, `id_overlay(run_id, card) -> dict[str, str]`; `domain/errors.py` (existing): `VerifyError(message, *, argv)`.
- Produces:
  - `CommandRunner` Protocol: `is_directory(path: str) -> bool`, `resolves(program: str, cwd: str) -> bool`, `run(argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult`.
  - `SuiteLogs` Protocol: `start(log_dir: Path) -> None`, `append(log_dir: Path, stdout: str, stderr: str) -> None`.
  - `VerifyService(runner: CommandRunner, logs: SuiteLogs)`, `run_suite(self, commands: object, worktree: object, explore: object = None, *, log_dir: Path | None = None, run_id: str | None = None, card: str | None = None) -> dict[str, object]`.
  - `FakeCommandRunner(answers=(), *, directories=(), unresolvable=())` with public `answers`, `directories` (a `set[str]`), `unresolvable`, `calls: list[tuple[list[str], str, dict[str, str] | None]]`, `resolved: list[tuple[str, str]]`.
  - `FakeSuiteLogs(folders=())` with public `folders: set[Path]` and `files: dict[Path, str]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/ports/test_command_runner.py`:

```python
from operator import methodcaller

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.domain.command_result import CommandResult

GREEN = CommandResult(0, "fine\n", "")
RED = CommandResult(1, "", "boom\n")
SCRIPT = [(["red"], RED), ([], GREEN)]


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"directories": ["/wt"]}, methodcaller("is_directory", "/wt"), True, id="a known folder is a directory"),
    pytest.param({"directories": ["/wt"]}, methodcaller("is_directory", "/elsewhere"), False, id="an unknown path is not"),
    pytest.param({}, methodcaller("resolves", "ruff", "/wt"), True, id="a program resolves by default"),
    pytest.param({"unresolvable": ["no"]}, methodcaller("resolves", "no", "/wt"), False, id="an unresolvable program does not"),
    pytest.param({"answers": SCRIPT}, methodcaller("run", ["uv", "run", "red"], "/wt", None), RED, id="the first matching answer"),
    pytest.param({"answers": SCRIPT}, methodcaller("run", ["uv", "run"], "/wt", None), GREEN, id="an empty when matches any argv"),
])
def test_the_fake(given, when, then):
    port: CommandRunner = FakeCommandRunner(**given)
    assert when(port) == then


def test_the_fake_records_its_calls_and_copies_them():
    runner = FakeCommandRunner([([], GREEN)])
    port: CommandRunner = runner
    argv, overlay = ["a"], {"UNLIT_RUN_ID": "r-1"}
    port.run(argv, "/wt", overlay)
    port.run(["b"], "/wt", None)
    port.resolves("ruff", "/wt")
    argv.append("changed")
    overlay["UNLIT_CARD_ID"] = "changed"
    assert runner.calls == [(["a"], "/wt", {"UNLIT_RUN_ID": "r-1"}), (["b"], "/wt", None)]
    assert runner.resolved == [("ruff", "/wt")]


def test_the_fake_raises_a_scripted_error_and_refuses_an_unscripted_argv():
    missing = FileNotFoundError(2, "No such file or directory", "missing-cmd")
    port: CommandRunner = FakeCommandRunner([(["missing-cmd"], missing)])
    with pytest.raises(FileNotFoundError) as raised:
        port.run(["missing-cmd"], "/wt", None)
    with pytest.raises(AssertionError, match=r"^no scripted answer for \['other'\]$"):
        port.run(["other"], "/wt", None)
    assert raised.value is missing
```

Create `tests/modules/workflow/application/ports/test_suite_logs.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs

LOGS = Path("/case/logs")


def test_the_fake():
    fake = FakeSuiteLogs([LOGS])
    fake.files[LOGS / "stdout.log"] = "stale\n"
    port: SuiteLogs = fake
    port.start(LOGS)
    started = dict(fake.files)
    port.append(LOGS, "==> a (exit 0)\none\n", "==> a (exit 0)\n")
    port.append(LOGS, "==> b (exit 1)\n", "==> b (exit 1)\nboom\n")
    assert started == {LOGS / "stdout.log": "", LOGS / "stderr.log": ""}
    assert fake.files == {
        LOGS / "stdout.log": "==> a (exit 0)\none\n==> b (exit 1)\n",
        LOGS / "stderr.log": "==> a (exit 0)\n==> b (exit 1)\nboom\n",
    }


@pytest.mark.parametrize("call", [
    pytest.param(lambda port: port.start(Path("/case/absent")), id="start"),
    pytest.param(lambda port: port.append(Path("/case/absent"), "a", "b"), id="append"),
])
def test_the_fake_refuses_a_missing_folder_naming_the_stdout_log(call):
    port: SuiteLogs = FakeSuiteLogs([LOGS])
    with pytest.raises(FileNotFoundError) as raised:
        call(port)
    assert str(raised.value) == "[Errno 2] No such file or directory: '/case/absent/stdout.log'"
```

Create the empty file `tests/modules/workflow/application/services/__init__.py`, then `tests/modules/workflow/application/services/test_verify.py`:

```python
"""Integration: `VerifyService.run_suite` over a fake runner and fake logs."""

import inspect
from collections.abc import Mapping
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult

WT = "/case/wt"
LOGS = Path("/case/logs")
GREEN = CommandResult(0, "fine\n", "")
TIMED_OUT_TAIL = "exit -9 (signal SIGKILL) — unlit: timed out after 3600s; the command and what it started were killed"


def test_run_suite_takes_explore_before_the_keyword_only_options():
    parameters = inspect.signature(VerifyService.run_suite).parameters
    shape = [(name, parameter.kind.name, parameter.default) for name, parameter in parameters.items()]
    assert shape == [
        ("self", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("commands", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("worktree", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("explore", "POSITIONAL_OR_KEYWORD", None),
        ("log_dir", "KEYWORD_ONLY", None),
        ("run_id", "KEYWORD_ONLY", None),
        ("card", "KEYWORD_ONLY", None),
    ]


def test_an_explore_command_whose_program_does_not_resolve_is_skipped():
    runner = FakeCommandRunner([([], GREEN)], directories=[WT], unresolvable=["no", "card-tool"])
    explore = {"verification": {"typecheck": "no separate lint command; see CLAUDE.md", "lint": ["ruff check ."]}}
    result = VerifyService(runner, FakeSuiteLogs()).run_suite(["uv run pytest", "card-tool --all"], WT, explore)
    assert [call[0] for call in runner.calls] == [["uv", "run", "pytest"], ["card-tool", "--all"], ["ruff", "check", "."]]
    assert runner.resolved == [("no", WT), ("ruff", WT)]
    assert [row["command"] for row in result["verified"]] == ["uv run pytest", "card-tool --all", "ruff check ."]


def test_an_explore_lint_list_naming_one_program_twice_runs_both():
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])
    explore = {"verification": {"lint": ["ruff check .", "ruff format --check ."]}}
    result = VerifyService(runner, FakeSuiteLogs()).run_suite([], WT, explore)
    assert runner.resolved == [("ruff", WT), ("ruff", WT)]
    assert [call[0] for call in runner.calls] == [["ruff", "check", "."], ["ruff", "format", "--check", "."]]
    assert result["passed"] is True


def test_a_timed_out_command_is_a_red_row_and_stops_the_suite():
    timed_out = CommandResult.timed_out(3600.0, "partial\n", "")
    runner = FakeCommandRunner([(["first"], timed_out), ([], GREEN)], directories=[WT])
    logs = FakeSuiteLogs([LOGS])
    result = VerifyService(runner, logs).run_suite(["first", "second"], WT, log_dir=LOGS)
    header = "==> first (exit -9 (signal SIGKILL))\n"
    notice = "unlit: timed out after 3600s; the command and what it started were killed\n"
    assert result == {
        "passed": False,
        "verified": [{"command": "first", "ok": False, "exit_code": -9, "tail": TIMED_OUT_TAIL}],
        "detail": f"verification failed: first — {TIMED_OUT_TAIL}",
    }
    assert [call[0] for call in runner.calls] == [["first"]]
    assert logs.files == {LOGS / "stdout.log": header + "partial\n", LOGS / "stderr.log": header + notice}


@pytest.mark.parametrize("ids", [
    pytest.param({}, id="no ids"),
    pytest.param({"run_id": "", "card": "  "}, id="both blank"),
    pytest.param({"run_id": None, "card": "\t"}, id="none and blank"),
])
def test_the_runner_gets_no_overlay_without_ids(ids: Mapping[str, object]):
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])
    VerifyService(runner, FakeSuiteLogs()).run_suite(["a"], WT, **ids)
    assert runner.calls == [(["a"], WT, None)]


def test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked():
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])
    result = VerifyService(runner, FakeSuiteLogs()).run_suite(["a"], Path(f"  {WT} "))
    assert runner.calls == [(["a"], WT, None)]
    assert result["passed"] is True


class VanishingLogsRunner(FakeCommandRunner):
    """Removes `LOGS` from `logs` when it is asked to run `second`."""

    def __init__(self, logs: FakeSuiteLogs) -> None:
        super().__init__([([], GREEN)], directories=[WT])
        self.logs = logs

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        if argv == ["second"]:
            self.logs.folders.discard(LOGS)
        return super().run(argv, cwd, env)


def test_a_log_dir_that_disappears_between_two_commands_raises_and_keeps_the_first_section():
    logs = FakeSuiteLogs([LOGS])
    runner = VanishingLogsRunner(logs)
    with pytest.raises(FileNotFoundError) as raised:
        VerifyService(runner, logs).run_suite(["first", "second", "third"], WT, log_dir=LOGS)
    assert str(raised.value) == "[Errno 2] No such file or directory: '/case/logs/stdout.log'"
    assert [call[0] for call in runner.calls] == [["first"], ["second"]]
    assert logs.files == {LOGS / "stdout.log": "==> first (exit 0)\nfine\n", LOGS / "stderr.log": "==> first (exit 0)\n"}
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_command_runner.py tests/modules/workflow/application/ports/test_suite_logs.py tests/modules/workflow/application/services/test_verify.py`
Expected: FAIL, three collection errors, each `ModuleNotFoundError` (`tests.fakes.fake_command_runner`, `tests.fakes.fake_suite_logs`).

- [ ] **Step 3: Write the fakes**

Create `tests/fakes/fake_command_runner.py`:

```python
from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.command_result import CommandResult


class FakeCommandRunner:
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair: `run` appends `(argv copy, cwd, env copy
    or None)` to `calls`, then answers with the first pair whose every `when` token is an element of `argv`, raising
    the answer when it is an exception; no match raises `AssertionError` naming the argv. `is_directory(path)` is
    `path in directories`; `resolves(program, cwd)` appends `(program, cwd)` to `resolved` and is `program not in
    unresolvable`."""

    def __init__(
        self,
        answers: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
        *,
        directories: Iterable[str] = (),
        unresolvable: Iterable[str] = (),
    ) -> None:
        self.answers = [(list(when), answer) for when, answer in answers]
        self.directories = set(directories)
        self.unresolvable = set(unresolvable)
        self.calls: list[tuple[list[str], str, dict[str, str] | None]] = []
        self.resolved: list[tuple[str, str]] = []

    def is_directory(self, path: str) -> bool:
        return path in self.directories

    def resolves(self, program: str, cwd: str) -> bool:
        self.resolved.append((program, cwd))
        return program not in self.unresolvable

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        for when, answer in self.answers:
            if all(token in argv for token in when):
                if isinstance(answer, BaseException):
                    raise answer
                return answer
        raise AssertionError(f"no scripted answer for {argv!r}")
```

Create `tests/fakes/fake_suite_logs.py`:

```python
from collections.abc import Iterable
from pathlib import Path


class FakeSuiteLogs:
    """`SuiteLogs` in memory: `files` maps a log's path to its text. A `log_dir` not in `folders` raises
    `FileNotFoundError(2, "No such file or directory", "<log_dir>/stdout.log")`, as a missing folder does."""

    def __init__(self, folders: Iterable[Path] = ()) -> None:
        self.folders = set(folders)
        self.files: dict[Path, str] = {}

    def _require(self, log_dir: Path) -> None:
        if log_dir not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(log_dir / "stdout.log"))

    def start(self, log_dir: Path) -> None:
        self._require(log_dir)
        self.files[log_dir / "stdout.log"] = ""
        self.files[log_dir / "stderr.log"] = ""

    def append(self, log_dir: Path, stdout: str, stderr: str) -> None:
        self._require(log_dir)
        self.files[log_dir / "stdout.log"] = self.files.get(log_dir / "stdout.log", "") + stdout
        self.files[log_dir / "stderr.log"] = self.files.get(log_dir / "stderr.log", "") + stderr
```

- [ ] **Step 4: Write the ports and the service**

Create `unlit/modules/workflow/application/ports/command_runner.py`:

```python
from collections.abc import Mapping
from typing import Protocol

from unlit.modules.workflow.domain.command_result import CommandResult


class CommandRunner(Protocol):
    """Where a card's verification commands run."""

    def is_directory(self, path: str) -> bool:
        """Whether a folder exists at `path`, symlinks followed."""
        ...

    def resolves(self, program: str, cwd: str) -> bool:
        """Whether `program` names something that can be run from the folder `cwd`."""
        ...

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        """Run `argv` in `cwd`, with no shell, and return its `CommandResult`.

        `env` is an overlay of `UNLIT_RUN_ID` and `UNLIT_CARD_ID` on the environment the runner gives every child, or
        `None` for no overlay. A non-zero exit is a value. A command that does not end within the runner's timeout is
        answered with `CommandResult.timed_out`. Raises `FileNotFoundError`, `PermissionError` or `NotADirectoryError`
        when the command cannot be started at all.
        """
        ...
```

Create `unlit/modules/workflow/application/ports/suite_logs.py`:

```python
from pathlib import Path
from typing import Protocol


class SuiteLogs(Protocol):
    """The stdout log and the stderr log of a verification suite, in a folder of their own."""

    def start(self, log_dir: Path) -> None:
        """Create, or empty, both logs in the existing folder `log_dir`.

        A missing folder raises `FileNotFoundError` naming the stdout log's path; any other `OSError` propagates.
        """
        ...

    def append(self, log_dir: Path, stdout: str, stderr: str) -> None:
        """Append `stdout` to the stdout log and `stderr` to the stderr log; both are closed before this returns, so a
        process that dies later keeps what was appended. `OSError` propagates."""
        ...
```

Create `unlit/modules/workflow/application/services/verify.py`:

```python
from pathlib import Path, PurePath

from unlit.modules.workflow.application.logic.command_plan import id_overlay, plan_commands, plan_explore_commands
from unlit.modules.workflow.application.logic.suite_report import display, failure_detail, green_row, log_section, red_row
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.domain.errors import VerifyError


class VerifyService:
    def __init__(self, runner: CommandRunner, logs: SuiteLogs) -> None:
        self._runner = runner
        self._logs = logs

    def _worktree(self, worktree: object) -> str:
        if not isinstance(worktree, (str, PurePath)):
            raise ValueError(f"verify.run_suite needs an absolute worktree path, got {worktree!r}")
        text = str(worktree).strip()
        if text == "" or not PurePath(text).is_absolute() or not self._runner.is_directory(text):
            raise ValueError(f"verify.run_suite needs an existing absolute worktree directory, got {worktree!r}")
        return text

    def run_suite(
        self,
        commands: object,
        worktree: object,
        explore: object = None,
        *,
        log_dir: Path | None = None,
        run_id: str | None = None,
        card: str | None = None,
    ) -> dict[str, object]:
        """Run the card's `commands`, then the Explore phase's commands, in `worktree`, in order, stopping at the first
        that exits non-zero, and report `{"passed", "verified", "detail"}` (exactly those keys, in that order).

        Before anything runs: a `worktree` that is not a string or path, or that is not an existing absolute folder
        once stripped, raises `ValueError`; a malformed `commands`, Explore entry or id raises the planner's
        `ValueError`. An Explore command whose program does not resolve from the worktree is skipped, as a blank one
        is; the card's own commands are never checked. Every command gets `UNLIT_RUN_ID` and `UNLIT_CARD_ID` for the
        ids that are present, and no overlay when none is.

        With `log_dir`, both logs are started before the first command (their `OSError` propagates) and each command
        that ran appends its section to each. `verified` holds a green row per command that exited 0 and, when one
        did not, its red row last, with `passed` `False` and `detail` saying why; else `passed` is `True` and `detail`
        is `""`. A command that cannot be started raises `VerifyError` naming it and its argv, the sections already
        appended kept.
        """
        text = self._worktree(worktree)
        planned = plan_commands(commands)
        planned.extend(
            (entry, argv) for entry, argv in plan_explore_commands(explore) if self._runner.resolves(argv[0], text)
        )
        overlay = id_overlay(run_id, card)
        if log_dir is not None:
            self._logs.start(log_dir)
        verified: list[dict[str, object]] = []
        for command, argv in planned:
            shown = display(command, argv)
            try:
                result = self._runner.run(argv, text, overlay or None)
            except (FileNotFoundError, PermissionError, NotADirectoryError) as error:
                raise VerifyError(f"could not run {shown}: {error}", argv=argv) from error
            if log_dir is not None:
                self._logs.append(
                    log_dir,
                    log_section(shown, result.exit_code, result.stdout),
                    log_section(shown, result.exit_code, result.stderr),
                )
            if result.exit_code != 0:
                verified.append(red_row(command, result))
                return {"passed": False, "verified": verified, "detail": failure_detail(shown, result)}
            verified.append(green_row(command, result))
        return {"passed": True, "verified": verified, "detail": ""}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_command_runner.py tests/modules/workflow/application/ports/test_suite_logs.py tests/modules/workflow/application/services/test_verify.py`
Expected: `20 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `OK: no violations` with no `strict:` line. If `xarch check --strict` reports the service, a port or an adapter as unused because nothing in `unlit/` calls the service, stop and report it (spec section 3); do not add a controller use case. (The prototype of this plan saw no such finding.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/ports/command_runner.py unlit/modules/workflow/application/ports/suite_logs.py unlit/modules/workflow/application/services/verify.py tests/fakes/fake_command_runner.py tests/fakes/fake_suite_logs.py tests/modules/workflow/application/ports/test_command_runner.py tests/modules/workflow/application/ports/test_suite_logs.py tests/modules/workflow/application/services/__init__.py tests/modules/workflow/application/services/test_verify.py
git commit -m "feat(workflow): VerifyService.run_suite over the CommandRunner and SuiteLogs ports"
```

---

### Task 3: The child environment moves to `domain/` as `ChildEnvironment`

**Files:**
- Create: `unlit/modules/workflow/domain/child_environment.py`
- Modify: `unlit/modules/workflow/application/logic/command_plan.py:1-15` (docstring, imports, constants) and its end (`child_environment` removed)
- Create: `tests/modules/workflow/domain/test_child_environment.py`
- Modify: `tests/modules/workflow/application/logic/test_command_plan.py` (docstring, imports, `CLEAN`/`STALE`, the last three tests removed)

**Interfaces:**
- Consumes: nothing new.
- Produces: in `unlit/modules/workflow/domain/child_environment.py`: `RUN_ID_ENV = "UNLIT_RUN_ID"`, `CARD_ID_ENV = "UNLIT_CARD_ID"`, `class ChildEnvironment` with `__init__(self, parent: Mapping[str, str])` and `with_overlay(self, overlay: Mapping[str, str] | None) -> dict[str, str]`. `command_plan.py` no longer defines `RUN_ID_ENV`, `CARD_ID_ENV` or `child_environment`; it imports the first two.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/domain/test_child_environment.py`:

```python
"""Unit: the environment a verification command's child is given."""

import pytest

from unlit.modules.workflow.domain.child_environment import CARD_ID_ENV, RUN_ID_ENV, ChildEnvironment

CLEAN = {"PATH": "/usr/bin", "UNLIT_TEST_SENTINEL": "kept"}
STALE = {**CLEAN, "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}
BOTH = {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"}


@pytest.mark.parametrize("parent, overlay, child", [
    pytest.param(CLEAN, BOTH, {**CLEAN, **BOTH}, id="both ids are overlaid and every other key is kept"),
    pytest.param(STALE, BOTH, {**CLEAN, **BOTH}, id="the overlay replaces stale inherited ids"),
    pytest.param(STALE, None, CLEAN, id="no overlay never leaks an inherited id"),
    pytest.param(STALE, {"UNLIT_CARD_ID": "c-1"}, {**CLEAN, "UNLIT_CARD_ID": "c-1"},
                 id="one overlaid id still drops the other inherited one"),
    pytest.param({}, None, {}, id="an empty parent and no overlay give an empty child"),
    pytest.param({}, BOTH, BOTH, id="an empty parent gives only the overlay"),
    pytest.param(CLEAN, {"EXTRA": "x"}, {**CLEAN, "EXTRA": "x"}, id="an overlay key other than the ids is applied"),
    pytest.param(CLEAN, {}, CLEAN, id="an empty overlay changes nothing"),
])
def test_child_environment(parent, overlay, child):
    assert ChildEnvironment(parent).with_overlay(overlay) == child


def test_child_environment_leaves_its_inputs_alone():
    parent = dict(STALE)
    overlay = {"UNLIT_CARD_ID": "c-1"}
    environment = ChildEnvironment(parent)
    child = environment.with_overlay(overlay)
    child["PATH"] = "changed"
    parent["PATH"] = "changed too"
    bare = environment.with_overlay(None)
    assert overlay == {"UNLIT_CARD_ID": "c-1"}
    assert bare == CLEAN


def test_the_id_variables_speak_as_unlit():
    assert (RUN_ID_ENV, CARD_ID_ENV) == ("UNLIT_RUN_ID", "UNLIT_CARD_ID")
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/domain/test_child_environment.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.child_environment'`.

- [ ] **Step 3: Create the domain file**

Create `unlit/modules/workflow/domain/child_environment.py`:

```python
"""The environment a verification command's child is given, and the two variables that tell it which run and card it
verifies."""

from collections.abc import Mapping

RUN_ID_ENV = "UNLIT_RUN_ID"
"""The variable a verification command reads to learn which run it verifies."""

CARD_ID_ENV = "UNLIT_CARD_ID"
"""The variable a verification command reads to learn which card it verifies."""


class ChildEnvironment:
    """The environment every verification command's child starts from: a copy, taken when it is built, of a parent
    environment less `UNLIT_RUN_ID` and `UNLIT_CARD_ID`. An id inherited from the parent never reaches a child, and no
    later change to the parent does."""

    def __init__(self, parent: Mapping[str, str]) -> None:
        self._base = {key: value for key, value in parent.items() if key not in (RUN_ID_ENV, CARD_ID_ENV)}

    def with_overlay(self, overlay: Mapping[str, str] | None) -> dict[str, str]:
        """A new environment: the base with `overlay` applied on top when it is not `None`. Only `overlay` can set an
        id; neither the base nor `overlay` is mutated."""
        child = dict(self._base)
        if overlay is not None:
            child.update(overlay)
        return child
```

- [ ] **Step 4: Remove the rule from `command_plan.py`**

In `unlit/modules/workflow/application/logic/command_plan.py`, replace the head of the file, from the first line to the `CARD_ID_ENV` docstring inclusive:

```python
"""How the verification commands of a card and of the Explore phase become argument lists, which run and card ids a
verification command is handed, and the environment its child is given."""

import re
import shlex
from collections.abc import Iterable, Mapping, Sequence

RUN_ID_ENV = "UNLIT_RUN_ID"
"""The variable a verification command reads to learn which run it verifies."""

CARD_ID_ENV = "UNLIT_CARD_ID"
"""The variable a verification command reads to learn which card it verifies."""
```

with:

```python
"""How the verification commands of a card and of the Explore phase become argument lists, and which run and card ids
a verification command is handed."""

import re
import shlex
from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.child_environment import CARD_ID_ENV, RUN_ID_ENV
```

Then delete the whole function `child_environment` at the end of the file (from `def child_environment(` to its `return child`) and the two blank lines before it, so the file ends with `id_overlay`'s `    return overlay` and one newline. `Mapping` stays imported: `_field` uses it.

- [ ] **Step 5: Remove the moved tests from `test_command_plan.py`**

In `tests/modules/workflow/application/logic/test_command_plan.py`:

- replace the first line with `"""Unit: how verification commands become argument lists, and which ids a command is handed."""`;
- in the `from unlit.modules.workflow.application.logic.command_plan import (...)` block, delete the lines `    CARD_ID_ENV,`, `    RUN_ID_ENV,` and `    child_environment,`;
- delete the two lines `CLEAN = {"PATH": "/usr/bin", "UNLIT_TEST_SENTINEL": "kept"}` and `STALE = {**CLEAN, "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}` (keep `BOTH`: `test_id_overlay` uses it);
- delete everything from `@pytest.mark.parametrize("parent, overlay, child", [` to the end of the file (`test_child_environment`, `test_child_environment_leaves_its_inputs_alone`, `test_the_id_variables_speak_as_unlit`, which now live in `test_child_environment.py`) and the blank lines before it, so the file ends with `test_id_overlay_refuses_a_non_string_id`'s `        id_overlay(run_id, card)` and one newline.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_child_environment.py tests/modules/workflow/application/logic/test_command_plan.py`
Expected: all pass (`test_child_environment.py` has 10).

Run: `grep -rn "child_environment(" unlit tests`
Expected: no output.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `OK: no violations`, no `strict:` line.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain/child_environment.py unlit/modules/workflow/application/logic/command_plan.py tests/modules/workflow/domain/test_child_environment.py tests/modules/workflow/application/logic/test_command_plan.py
git commit -m "refactor(workflow): the child environment is a domain value, ChildEnvironment, so an adapter can build it"
```

---

### Task 4: `ChildProcesses.run_captured` and `SubprocessCommandRunner`

**Files:**
- Modify: `unlit/infra/child_processes.py` (imports; `kill_tree`'s annotation; new method `run_captured` at the end of the class)
- Modify: `unlit/infra/files.py` (new method `is_file`, before `write_atomic`)
- Create: `unlit/modules/workflow/adapters/subprocess_command_runner.py`
- Create: `tests/modules/workflow/adapters/test_subprocess_command_runner.py`

**Interfaces:**
- Consumes: Task 3's `ChildEnvironment(parent).with_overlay(overlay)`; Task 1's `CommandResult.timed_out`; Task 2's `CommandRunner` contract (the adapter answers it structurally; it does not import the port); `ChildProcesses.kill_tree(process)` and `LocalFiles.is_folder(path)`, `LocalFiles.real_path(path)` (existing).
- Produces: `ChildProcesses.run_captured(self, argv: list[str], *, cwd: Path, env: Mapping[str, str], timeout: float) -> tuple[int | None, str, str]`; `LocalFiles.is_file(self, path: Path) -> bool`; `VERIFY_TIMEOUT = 3600.0`; `SubprocessCommandRunner(processes: ChildProcesses, environment: Mapping[str, str], files: LocalFiles, timeout: float = VERIFY_TIMEOUT)` with `is_directory`, `resolves`, `run` as the port says.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/adapters/test_subprocess_command_runner.py`:

```python
import inspect
import json
import os
import select
import signal
import sys

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.subprocess_command_runner import VERIFY_TIMEOUT, SubprocessCommandRunner
from unlit.modules.workflow.domain.command_result import CommandResult

PARENT = {"PATH": os.defpath}

STDIN_AT_EOF = "import sys\nraise SystemExit(0 if sys.stdin.read() == '' else 4)\n"

IN_A_SESSION_OF_ITS_OWN = "import os\nraise SystemExit(0 if os.getsid(0) == os.getpid() else 5)\n"

SHOWS_THE_IDS = (
    "import json, os\n"
    "print(json.dumps({k: os.environ.get(k) for k in ('UNLIT_RUN_ID', 'UNLIT_CARD_ID', 'UNLIT_TEST_SENTINEL', 'PATH')}))\n"
)

GRANDCHILD = "import os, sys, time\nos.write(os.open(sys.argv[1], os.O_WRONLY), b'r')\ntime.sleep(30)\n"

HANGING_WITH_A_GRANDCHILD = (
    "import subprocess, sys, time\n"
    "print('ready', flush=True)\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
    "time.sleep(30)\n"
)

EXITING_UNDER_A_GRANDCHILD = (
    "import subprocess, sys\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
)


def _python(code: str, *args: str) -> list[str]:
    return [sys.executable, "-c", code, *args]


def _runner(parent: dict[str, str] = PARENT, timeout: float = VERIFY_TIMEOUT) -> SubprocessCommandRunner:
    return SubprocessCommandRunner(ChildProcesses(), parent, LocalFiles(), timeout)


def test_the_exit_code_and_both_streams_are_returned(tmp_path):
    code = "import sys\nprint('out')\nsys.stderr.write('err\\n')\nraise SystemExit(3)\n"
    assert _runner().run(_python(code), str(tmp_path), None) == CommandResult(3, "out\n", "err\n")


def test_the_command_runs_in_its_cwd(tmp_path):
    result = _runner().run(_python("import os\nprint(os.getcwd())\n"), str(tmp_path), None)
    assert result == CommandResult(0, f"{LocalFiles().real_path(tmp_path)}\n", "")


def test_stdin_is_at_eof(tmp_path):
    assert _runner().run(_python(STDIN_AT_EOF), str(tmp_path), None).exit_code == 0


def test_the_command_runs_in_a_session_of_its_own(tmp_path):
    assert _runner().run(_python(IN_A_SESSION_OF_ITS_OWN), str(tmp_path), None).exit_code == 0


def test_undecodable_output_is_replaced(tmp_path):
    result = _runner().run(_python("import sys\nsys.stdout.buffer.write(b'ok \\xff done\\n')\n"), str(tmp_path), None)
    assert result == CommandResult(0, "ok � done\n", "")


def test_crlf_output_reads_as_newlines(tmp_path):
    result = _runner().run(_python("import sys\nsys.stdout.buffer.write(b'one\\r\\ntwo\\rthree\\n')\n"), str(tmp_path), None)
    assert result == CommandResult(0, "one\ntwo\nthree\n", "")


def test_a_signal_kill_is_a_negative_code(tmp_path):
    result = _runner().run(_python("import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n"), str(tmp_path), None)
    assert result == CommandResult(-signal.SIGKILL, "", "")


def test_shell_metacharacters_are_argv_words(tmp_path):
    marker = tmp_path / "shell-ran.txt"
    argv = _python("import sys\nprint(sys.argv[1:])\n", ";", "touch", str(marker))
    result = _runner().run(argv, str(tmp_path), None)
    assert result == CommandResult(0, f"[';', 'touch', '{marker}']\n", "")
    assert not marker.exists()


@pytest.mark.parametrize("make, error", [
    pytest.param(lambda folder: ([str(folder / "no-such-tool")], str(folder)), FileNotFoundError, id="a missing executable"),
    pytest.param(lambda folder: ([str(folder / "plain.sh")], str(folder)), PermissionError, id="a file without the execute bit"),
    pytest.param(lambda folder: ([sys.executable, "-c", "pass"], str(folder / "absent")), FileNotFoundError, id="a missing cwd"),
])
def test_a_command_that_cannot_start_raises(tmp_path, make, error):
    (tmp_path / "plain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    argv, cwd = make(tmp_path)
    with pytest.raises(error):
        _runner().run(argv, cwd, None)


STALE = {"UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}


@pytest.mark.parametrize("parent, overlay, seen", [
    pytest.param({"UNLIT_TEST_SENTINEL": "kept", **PARENT}, {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"},
                 {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": "kept", "PATH": os.defpath},
                 id="both ids are overlaid and the rest is kept"),
    pytest.param({**STALE, "UNLIT_TEST_SENTINEL": "kept", **PARENT}, {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"},
                 {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": "kept", "PATH": os.defpath},
                 id="the overlay replaces stale inherited ids"),
    pytest.param({**STALE, "UNLIT_TEST_SENTINEL": "kept", **PARENT}, None,
                 {"UNLIT_RUN_ID": None, "UNLIT_CARD_ID": None, "UNLIT_TEST_SENTINEL": "kept", "PATH": os.defpath},
                 id="no overlay never leaks an inherited id"),
    pytest.param({**STALE, **PARENT}, {"UNLIT_CARD_ID": "c-1"},
                 {"UNLIT_RUN_ID": None, "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": None, "PATH": os.defpath},
                 id="one overlaid id still drops the other inherited one"),
])
def test_the_child_environment(tmp_path, parent, overlay, seen):
    result = _runner(parent).run(_python(SHOWS_THE_IDS), str(tmp_path), overlay)
    assert result == CommandResult(0, json.dumps(seen) + "\n", "")


def test_the_parent_environment_is_never_changed(tmp_path):
    parent = {"UNLIT_RUN_ID": "outer", **PARENT}
    runner = _runner(parent)
    first = runner.run(_python(SHOWS_THE_IDS), str(tmp_path), {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"})
    parent["UNLIT_TEST_SENTINEL"] = "added after construction"
    second = runner.run(_python(SHOWS_THE_IDS), str(tmp_path), None)
    seen = [json.loads(result.stdout) for result in (first, second)]
    assert parent == {"UNLIT_RUN_ID": "outer", "PATH": os.defpath, "UNLIT_TEST_SENTINEL": "added after construction"}
    assert seen == [
        {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": None, "PATH": os.defpath},
        {"UNLIT_RUN_ID": None, "UNLIT_CARD_ID": None, "UNLIT_TEST_SENTINEL": None, "PATH": os.defpath},
    ]


def _grandchild_fifo(tmp_path):
    fifo = tmp_path / "alive.fifo"
    os.mkfifo(fifo)
    return fifo, os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)


def _ready_then_closed(reader: int) -> tuple[bytes, bytes]:
    select.select([reader], [], [], 5.0)
    ready = os.read(reader, 1)
    select.select([reader], [], [], 5.0)
    return ready, os.read(reader, 1)


@pytest.mark.parametrize("code, stdout", [
    pytest.param(HANGING_WITH_A_GRANDCHILD, "ready\n", id="a hung command"),
    pytest.param(EXITING_UNDER_A_GRANDCHILD, "", id="a command that exits 0 but leaves a grandchild holding its streams"),
])
def test_a_timeout_kills_what_the_command_started(tmp_path, code, stdout):
    fifo, reader = _grandchild_fifo(tmp_path)
    try:
        result = _runner(timeout=2.0).run(_python(code, str(fifo)), str(tmp_path), None)
        seen = _ready_then_closed(reader)
    finally:
        os.close(reader)
    assert result == CommandResult.timed_out(2.0, stdout, "")
    assert seen == (b"r", b"")


def test_the_default_timeout_is_an_hour():
    default = inspect.signature(SubprocessCommandRunner).parameters["timeout"].default
    assert (VERIFY_TIMEOUT, default) == (3600.0, VERIFY_TIMEOUT)


@pytest.mark.parametrize("name, directory", [
    pytest.param("folder", True, id="a folder"),
    pytest.param("file.txt", False, id="a file"),
    pytest.param("missing", False, id="a missing path"),
    pytest.param("link", True, id="a symlink to a folder"),
])
def test_is_directory(tmp_path, name, directory):
    (tmp_path / "folder").mkdir()
    (tmp_path / "file.txt").write_text("", encoding="utf-8")
    (tmp_path / "link").symlink_to(tmp_path / "folder")
    assert _runner().is_directory(str(tmp_path / name)) is directory


@pytest.mark.parametrize("program, resolves", [
    pytest.param("tool-on-path", True, id="a bare name in a folder on the given PATH"),
    pytest.param("tool-nowhere", False, id="a bare name nowhere"),
    pytest.param("tool-in-cwd", True, id="a bare name not on PATH but a file in cwd"),
    pytest.param("{root}/bin/tool-on-path", True, id="an absolute file"),
    pytest.param("{root}/bin/absent", False, id="an absolute missing path"),
    pytest.param("./tool-in-cwd", True, id="a relative path present in cwd"),
    pytest.param("./absent", False, id="a relative path absent from cwd"),
])
def test_resolves(tmp_path, program, resolves):
    (tmp_path / "bin").mkdir()
    (tmp_path / "wt").mkdir()
    (tmp_path / "bin" / "tool-on-path").write_text("#!/bin/sh\n", encoding="utf-8")
    (tmp_path / "bin" / "tool-on-path").chmod(0o755)
    (tmp_path / "wt" / "tool-in-cwd").write_text("#!/bin/sh\n", encoding="utf-8")
    runner = _runner({"PATH": str(tmp_path / "bin")})
    assert runner.resolves(program.format(root=tmp_path), str(tmp_path / "wt")) is resolves
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.subprocess_command_runner'`.

- [ ] **Step 3: Add `run_captured` to `ChildProcesses`**

In `unlit/infra/child_processes.py`, replace the imports

```python
import os
import signal
import subprocess
from pathlib import Path
```

with

```python
import os
import signal
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any
```

replace the line `    def kill_tree(self, process: subprocess.Popen[bytes]) -> None:` with `    def kill_tree(self, process: subprocess.Popen[Any]) -> None:` (it now also kills a text-mode child; its body is unchanged), and append this method at the end of the class, after `run_silently`:

```python
    def run_captured(
        self, argv: list[str], *, cwd: Path, env: Mapping[str, str], timeout: float
    ) -> tuple[int | None, str, str]:
        """Run `argv` in `cwd` as the leader of a new session, with no shell, exactly `env` as its environment and stdin
        on the null device, and return `(exit_code, stdout, stderr)`; the exit code is negative when a signal ended it.

        Both streams are read to their end as UTF-8, undecodable bytes replaced by U+FFFD, `\\r\\n` and a lone `\\r`
        read as `\\n`. When `timeout` seconds pass before the child ends and both streams close, the child is killed
        together with every process it started that stayed in its group, what is left of both streams is read, and the
        exit code is `None`; the child is not reaped before that decision, so a child that exited but left a process
        holding a stream open still has its group killed. Any other exception while waiting kills the group and
        propagates. A missing executable, a non-executable file or a missing `cwd` raise the `OSError` of starting it,
        and leave no process.
        """
        with subprocess.Popen(
            argv,
            cwd=cwd,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        ) as process:
            try:
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.kill_tree(process)
                stdout, stderr = process.communicate()
                return None, stdout, stderr
            except BaseException:
                self.kill_tree(process)
                raise
            return process.returncode, stdout, stderr
```

Why `communicate` and not `wait`: `Popen.communicate(timeout=...)` reads both pipes until both close and only then reaps the child, so when a grandchild holds a pipe open the leader is still unreaped (`returncode is None`) at the timeout, and `kill_tree` signals its group; calling `communicate()` again after the kill returns everything read before and after the timeout.

- [ ] **Step 4: Add `is_file` to `LocalFiles`**

In `unlit/infra/files.py`, insert before `    def write_atomic(`:

```python
    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; `False` for a missing path or a folder."""
        return path.is_file()

```

- [ ] **Step 5: Write the adapter**

Create `unlit/modules/workflow/adapters/subprocess_command_runner.py`:

```python
import os
import shutil
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.modules.workflow.domain.child_environment import ChildEnvironment
from unlit.modules.workflow.domain.command_result import CommandResult

VERIFY_TIMEOUT = 3600.0
"""Seconds a verification command gets before it is killed, with everything it started, and read as timed out."""


class SubprocessCommandRunner:
    """Runs a verification command as a real child process in a session of its own, under a copy of `environment` (the
    parent environment every child is given), for at most `timeout` seconds."""

    def __init__(
        self,
        processes: ChildProcesses,
        environment: Mapping[str, str],
        files: LocalFiles,
        timeout: float = VERIFY_TIMEOUT,
    ) -> None:
        self._processes = processes
        self._environment = ChildEnvironment(environment)
        self._path = environment.get("PATH", os.defpath)
        self._files = files
        self._timeout = timeout

    def is_directory(self, path: str) -> bool:
        """Whether a folder exists at `path`, symlinks followed."""
        return self._files.is_folder(Path(path))

    def resolves(self, program: str, cwd: str) -> bool:
        """Whether `program` can be run from `cwd`: a name holding no `/` is found on the environment's `PATH` (else
        `os.defpath`) or is a file in `cwd`; an absolute path is a file; any other path is a file under `cwd`. Nothing is
        resolved against this process's own working folder."""
        if "/" not in program:
            if shutil.which(program, path=self._path) is not None:
                return True
            return self._files.is_file(Path(cwd) / program)
        if Path(program).is_absolute():
            return self._files.is_file(Path(program))
        return self._files.is_file(Path(cwd) / program)

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        """Run `argv` in `cwd` with no shell, under the parent environment less any inherited `UNLIT_RUN_ID` and
        `UNLIT_CARD_ID`, with `env` laid over it, and return its `CommandResult`. A command still running after the
        timeout is killed with everything it started and answered with `CommandResult.timed_out`. `FileNotFoundError`,
        `PermissionError` or `NotADirectoryError` propagates when it cannot be started."""
        code, stdout, stderr = self._processes.run_captured(
            argv, cwd=Path(cwd), env=self._environment.with_overlay(env), timeout=self._timeout
        )
        if code is None:
            return CommandResult.timed_out(self._timeout, stdout, stderr)
        return CommandResult(code, stdout, stderr)
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/harness`
Expected: all pass (`test_subprocess_command_runner.py` has 30; the two timeout rows take about two seconds each). The harness tests run too because `kill_tree`'s annotation changed.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `OK: no violations`, no `strict:` line (`tests/architecture/test_no_wall_clock.py` included).

- [ ] **Step 8: Commit**

```bash
git add unlit/infra/child_processes.py unlit/infra/files.py unlit/modules/workflow/adapters/subprocess_command_runner.py tests/modules/workflow/adapters/test_subprocess_command_runner.py
git commit -m "feat(workflow): SubprocessCommandRunner runs a verification command in its own session and kills its tree on a timeout"
```

---

### Task 5: `LocalFiles.write_text`/`append_text` and `LocalSuiteLogs`

**Files:**
- Modify: `unlit/infra/files.py` (two methods, after `is_file`)
- Create: `unlit/modules/workflow/adapters/local_suite_logs.py`
- Create: `tests/modules/workflow/adapters/test_local_suite_logs.py`

**Interfaces:**
- Consumes: `LocalFiles` (existing).
- Produces: `LocalFiles.write_text(self, path: Path, text: str) -> None`, `LocalFiles.append_text(self, path: Path, text: str) -> None`; `STDOUT_LOG = "stdout.log"`, `STDERR_LOG = "stderr.log"`, `LocalSuiteLogs(files: LocalFiles)` with `start(log_dir: Path) -> None` and `append(log_dir: Path, stdout: str, stderr: str) -> None` as `SuiteLogs` says.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/adapters/test_local_suite_logs.py`:

```python
import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.local_suite_logs import STDERR_LOG, STDOUT_LOG, LocalSuiteLogs


def test_start_creates_or_empties_both_logs(tmp_path):
    (tmp_path / "stdout.log").write_text("stale\n", encoding="utf-8")
    LocalSuiteLogs(LocalFiles()).start(tmp_path)
    logs = sorted((path.name, path.read_text(encoding="utf-8")) for path in tmp_path.iterdir())
    assert logs == [("stderr.log", ""), ("stdout.log", "")]
    assert (STDOUT_LOG, STDERR_LOG) == ("stdout.log", "stderr.log")


def test_start_in_a_missing_folder_raises_naming_the_stdout_log(tmp_path):
    with pytest.raises(FileNotFoundError) as raised:
        LocalSuiteLogs(LocalFiles()).start(tmp_path / "absent")
    assert str(raised.value) == f"[Errno 2] No such file or directory: '{tmp_path / 'absent' / 'stdout.log'}'"
    assert list(tmp_path.iterdir()) == []


def test_append_adds_to_each_log_in_order(tmp_path):
    logs = LocalSuiteLogs(LocalFiles())
    logs.start(tmp_path)
    logs.append(tmp_path, "==> a (exit 0)\none\n", "==> a (exit 0)\n")
    first = ((tmp_path / "stdout.log").read_text(encoding="utf-8"), (tmp_path / "stderr.log").read_text(encoding="utf-8"))
    logs.append(tmp_path, "==> b (exit 1)\n", "==> b (exit 1)\nboom\n")
    second = ((tmp_path / "stdout.log").read_text(encoding="utf-8"), (tmp_path / "stderr.log").read_text(encoding="utf-8"))
    assert first == ("==> a (exit 0)\none\n", "==> a (exit 0)\n")
    assert second == ("==> a (exit 0)\none\n==> b (exit 1)\n", "==> a (exit 0)\n==> b (exit 1)\nboom\n")


def test_a_replacement_character_is_written_back_out(tmp_path):
    logs = LocalSuiteLogs(LocalFiles())
    logs.start(tmp_path)
    logs.append(tmp_path, "ok � done\n", "lone \ud800 surrogate\n")
    assert (tmp_path / "stdout.log").read_bytes() == "ok � done\n".encode()
    assert (tmp_path / "stderr.log").read_bytes() == b"lone ? surrogate\n"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_local_suite_logs.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.local_suite_logs'`.

- [ ] **Step 3: Add the two writers to `LocalFiles`**

In `unlit/infra/files.py`, insert after `is_file` (so before `    def write_atomic(`):

```python
    def write_text(self, path: Path, text: str) -> None:
        """Replace what the file at `path` holds with `text`, written as UTF-8 with unencodable characters replaced; its
        folder is not created, so a missing one raises `FileNotFoundError`."""
        path.write_text(text, encoding="utf-8", errors="replace")

    def append_text(self, path: Path, text: str) -> None:
        """Append `text` to the file at `path`, created when missing, as UTF-8 with unencodable characters replaced, and
        close it before returning; its folder is not created, so a missing one raises `FileNotFoundError`."""
        with path.open("a", encoding="utf-8", errors="replace") as handle:
            handle.write(text)

```

- [ ] **Step 4: Write the adapter**

Create `unlit/modules/workflow/adapters/local_suite_logs.py`:

```python
from pathlib import Path

from unlit.infra.files import LocalFiles

STDOUT_LOG = "stdout.log"
"""The name of a suite's stdout log in its folder."""

STDERR_LOG = "stderr.log"
"""The name of a suite's stderr log in its folder."""


class LocalSuiteLogs:
    """A suite's two logs as the files `STDOUT_LOG` and `STDERR_LOG` of its folder, written as UTF-8."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def start(self, log_dir: Path) -> None:
        """Create, or empty, both logs in the existing folder `log_dir`; a missing folder raises `FileNotFoundError`
        naming the stdout log, before the stderr log is touched."""
        self._files.write_text(log_dir / STDOUT_LOG, "")
        self._files.write_text(log_dir / STDERR_LOG, "")

    def append(self, log_dir: Path, stdout: str, stderr: str) -> None:
        """Append `stdout` to the stdout log, then `stderr` to the stderr log, each closed before the next; `OSError`
        propagates."""
        self._files.append_text(log_dir / STDOUT_LOG, stdout)
        self._files.append_text(log_dir / STDERR_LOG, stderr)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_local_suite_logs.py`
Expected: `4 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `OK: no violations`, no `strict:` line.

- [ ] **Step 7: Commit**

```bash
git add unlit/infra/files.py unlit/modules/workflow/adapters/local_suite_logs.py tests/modules/workflow/adapters/test_local_suite_logs.py
git commit -m "feat(workflow): LocalSuiteLogs writes a suite's stdout and stderr logs"
```

---

### Task 6: The seam replay, the maps and the deviations

**Files:**
- Modify: `tests/modules/workflow/verify_recording.py` (imports; append the block below)
- Create: `tests/modules/workflow/application/services/test_verify_replay.py`
- Create: `tests/modules/workflow/adapters/test_verify_command_replay.py`
- Modify: `tests/modules/workflow/application/logic/test_command_output_replay.py` (whole file below)
- Modify: `docs/project/engine-test-map/test_verify.md`, `docs/project/engine-test-map/steps_seam_verify.md`, `docs/project/engine-deviations.md`

**Interfaces:**
- Consumes: Tasks 1–5: `VerifyService`, `FakeCommandRunner`, `FakeSuiteLogs`, `SubprocessCommandRunner`, `ChildProcesses`, `LocalFiles`, `CommandResult`, `VerifyError`; the existing `CASES`, `Case`, `is_pure`, `pure_cases` of `verify_recording.py`.
- Produces (in `tests/modules/workflow/verify_recording.py`): `TRANSLATION`, `translate(value) -> Any`, `TRANSLATED: tuple[Case, ...]`, `is_suite(case) -> bool`, `is_command(case) -> bool`, `suite_cases() -> list[pytest.ParameterSet]`, `command_cases() -> list[pytest.ParameterSet]`, `expand(value, masks: dict[str, str]) -> Any`, `build(value) -> Any`, `plain(value) -> Any`, `Run` (frozen dataclass: `exit_code: int`, `stdout: str = ""`, `stderr: str = ""`, `cwd: str = "<case>"`, `overlay: dict[str, str] | None = None`, `writes: dict[str, str]`), `py(code: str) -> str`, `RUNS: dict[str, Run]` (37 entries).

How `RUNS` was made: each entry is one distinct command of the 30 cases with a `run_suite` step that names no `runner` (33 steps), keyed by its recorded text after `translate`; `py(code)` rebuilds that text exactly, because the recording quoted each `-c` argument with `shlex.quote`. Its values were read off the recording and then checked by running every command. `C::test_each_recorded_command_runs_as_the_suite_replay_says` is its truth: if an entry is wrong, correct the entry from what the command really gives, never `S`.

- [ ] **Step 1: Extend the support file**

In `tests/modules/workflow/verify_recording.py`, replace the import block

```python
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
```

with

```python
import json
import shlex
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import pytest
```

and append, after `pure_cases`:

```python
TRANSLATION = (("AM_RUN_ID", "UNLIT_RUN_ID"), ("AM_CARD_ID", "UNLIT_CARD_ID"))
"""The two words `unlit` renames in a recorded value: the id variables a verification command reads."""


def translate(value: Any) -> Any:
    """`value` with every string and key holding `AM_RUN_ID` or `AM_CARD_ID` renamed as `TRANSLATION` says; every other
    word, `AM_TEST_SENTINEL` included, unchanged."""
    if isinstance(value, str):
        for old, new in TRANSLATION:
            value = value.replace(old, new)
        return value
    if isinstance(value, list):
        return [translate(item) for item in value]
    if isinstance(value, dict):
        return {translate(key): translate(item) for key, item in value.items()}
    return value


TRANSLATED: tuple[Case, ...] = tuple(
    replace(case, given=translate(case.given), returned=translate(case.returned), observed=translate(case.observed))
    for case in CASES
)
"""Every case of `CASES`, its `given`, `returned` and `observed` translated."""


def _calls(case: Case) -> set[str]:
    return {step["call"] for step in case.given["do"] if "call" in step}


def is_suite(case: Case) -> bool:
    """Whether `case` calls `run_suite` and never `run_command`."""
    return "run_suite" in _calls(case) and "run_command" not in _calls(case)


def is_command(case: Case) -> bool:
    """Whether `case` calls `run_command`."""
    return "run_command" in _calls(case)


def suite_cases() -> list[pytest.ParameterSet]:
    """A `pytest.param` of each translated case that `is_suite`, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in TRANSLATED if is_suite(case)]


def command_cases() -> list[pytest.ParameterSet]:
    """A `pytest.param` of each translated case that `is_command`, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in TRANSLATED if is_command(case)]


def expand(value: Any, masks: dict[str, str]) -> Any:
    """`value` with each mask of `masks` (`"<case>"`, `"<python>"`) replaced in every string and key."""
    if isinstance(value, str):
        for mask, text in masks.items():
            value = value.replace(mask, text)
        return value
    if isinstance(value, list):
        return [expand(item, masks) for item in value]
    if isinstance(value, dict):
        return {expand(key, masks): expand(item, masks) for key, item in value.items()}
    return value


def build(value: Any) -> Any:
    """A recorded argument as Python: `{"$path": p}` is `Path(p)`, `{"$tuple": [...]}` a tuple, `{"$bytes": s}`
    `s.encode()`; lists and other mappings are built item by item."""
    if isinstance(value, dict):
        if set(value) == {"$path"}:
            return Path(value["$path"])
        if set(value) == {"$tuple"}:
            return tuple(build(item) for item in value["$tuple"])
        if set(value) == {"$bytes"}:
            return value["$bytes"].encode()
        return {key: build(item) for key, item in value.items()}
    if isinstance(value, list):
        return [build(item) for item in value]
    return value


def plain(value: Any) -> Any:
    """An answer as the recording writes it: a tuple is `{"$tuple": [...]}`; lists and mappings item by item."""
    if isinstance(value, tuple):
        return {"$tuple": [plain(item) for item in value]}
    if isinstance(value, list):
        return [plain(item) for item in value]
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    return value


@dataclass(frozen=True)
class Run:
    """What one recorded verification command gives when it runs: its exit code and streams (masked), the folder it ran
    in (masked), the id overlay its case hands it, and the files it writes (masked path to text)."""

    exit_code: int
    stdout: str = ""
    stderr: str = ""
    cwd: str = "<case>"
    overlay: dict[str, str] | None = None
    writes: dict[str, str] = field(default_factory=dict)


def py(code: str) -> str:
    """The recorded text of a `<python> -c <code>` command."""
    return "<python> -c " + shlex.quote(code)


def _ids_probe(name: str) -> str:
    return py(
        f"import json, os, pathlib; pathlib.Path('<case>/{name}').write_text(json.dumps({{k: os.environ.get(k) for k in "
        "('UNLIT_RUN_ID', 'UNLIT_CARD_ID')}))"
    )


RUNS: dict[str, Run] = {
    py("print('banner'); print('7 passed')"): Run(0, "banner\n7 passed\n"),
    py("print('one')"): Run(0, "one\n"),
    py("print('two')"): Run(0, "two\n"),
    py("print('three')"): Run(0, "three\n"),
    py("import os; print(os.path.realpath(os.getcwd()))"): Run(0, "<case>/wt\n", cwd="<case>/wt"),
    py("print('green')"): Run(0, "green\n", cwd="<case>/repo"),
    py("import sys; sys.stderr.write('AssertionError: boom\\n'); sys.exit(1)"): Run(1, "", "AssertionError: boom\n"),
    py("print('ERROR: 3 lint problems'); raise SystemExit(2)"): Run(2, "ERROR: 3 lint problems\n"),
    py("raise SystemExit(1)"): Run(1),
    py("open('<case>/second-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/second-ran.txt": "ran"}),
    py("raise SystemExit(3)"): Run(3),
    py("import sys; sys.stdout.buffer.write(b'\\xff\\xfe done\\n')"): Run(0, "�� done\n"),
    py("print('z' * 5000)"): Run(0, "z" * 5000 + "\n"),
    py("print('7 passed'); raise SystemExit(1)"): Run(1, "7 passed\n"),
    py("import os, signal; os.kill(os.getpid(), signal.SIGKILL)"): Run(-9),
    py("print(1)") + " ; touch <case>/shell-ran.txt": Run(0, "1\n"),
    py("print('5 passed')"): Run(0, "5 passed\n"),
    py("import sys; sys.stderr.write('error: 2 type errors\\n'); sys.exit(1)"): Run(1, "", "error: 2 type errors\n"),
    py("open('<case>/lint-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/lint-ran.txt": "ran"}),
    py("print('ok')"): Run(0, "ok\n"),
    py("print('0 errors')"): Run(0, "0 errors\n"),
    py("print('E501 line too long'); raise SystemExit(1)"): Run(1, "E501 line too long\n"),
    py("open('<case>/second-lint-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/second-lint-ran.txt": "ran"}),
    py("open('<case>/typecheck-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/typecheck-ran.txt": "ran"}),
    py("open('<case>/lint-ran.txt', 'w').write('ran'); print('clean')"): Run(
        0, "clean\n", writes={"<case>/lint-ran.txt": "ran"}
    ),
    py(
        "import sys; sys.stdout.write('A' * 700 + '\\nline two\\n7 passed\\n'); sys.stderr.write('E first\\nE second\\n'); "
        "raise SystemExit(1)"
    ): Run(1, "A" * 700 + "\nline two\n7 passed\n", "E first\nE second\n", cwd="<case>/wt"),
    py("import sys; print('one'); sys.stderr.write('warn one\\n')"): Run(0, "one\n", "warn one\n", cwd="<case>/wt"),
    py("print('red'); raise SystemExit(2)"): Run(2, "red\n", cwd="<case>/wt"),
    py("print('never')"): Run(0, "never\n", cwd="<case>/wt"),
    py("print('bad'); raise SystemExit(1)"): Run(1, "bad\n", cwd="<case>/wt"),
    py("print('suite')"): Run(0, "suite\n", cwd="<case>/wt"),
    py("print('types')"): Run(0, "types\n", cwd="<case>/wt"),
    py("print('lint')"): Run(0, "lint\n", cwd="<case>/wt"),
    py("import sys; sys.stdout.write('y' * 200000)"): Run(0, "y" * 200000, cwd="<case>/wt"),
    py("import sys; sys.stdout.buffer.write(b'ok \\xff done\\n')"): Run(0, "ok � done\n", cwd="<case>/wt"),
    _ids_probe("with-ids.json"): Run(
        0,
        cwd="<case>/wt",
        overlay={"UNLIT_RUN_ID": "run-7", "UNLIT_CARD_ID": "e2efd21d"},
        writes={"<case>/with-ids.json": '{"UNLIT_RUN_ID": "run-7", "UNLIT_CARD_ID": "e2efd21d"}'},
    ),
    _ids_probe("without-ids.json"): Run(
        0, cwd="<case>/wt", writes={"<case>/without-ids.json": '{"UNLIT_RUN_ID": null, "UNLIT_CARD_ID": null}'}
    ),
}
"""Each command a recorded `run_suite` step with no scripted runner runs for real, by its recorded text (masked,
translated), and what it gives."""
```

- [ ] **Step 2: Write the failing tests**

Replace `tests/modules/workflow/application/logic/test_command_output_replay.py` with:

```python
"""Unit: the pure `verify` cases of the steps seam recording, replayed against the output-reading rules."""

import json
from collections import Counter

import pytest

from tests.modules.workflow.verify_recording import CASES, TRANSLATED, Case, is_command, is_pure, is_suite, pure_cases
from unlit.modules.workflow.application.logic.command_output import command_diagnostic, exit_label, last_line, plain_text

FUNCTIONS = {"last_line": last_line, "plain_text": plain_text, "command_diagnostic": command_diagnostic, "exit_label": exit_label}


@pytest.mark.parametrize("case", pure_cases())
def test_a_pure_verify_call_answers_what_am_recorded(case: Case):
    answers = [{"returned": FUNCTIONS[step["call"]](**step["args"])} for step in case.given["do"]]
    assert (answers, case.raised, case.observed) == (case.returned, None, {})


def test_every_verify_case_is_accounted_for():
    pure = [case for case in CASES if is_pure(case)]
    others = [case for case in CASES if not is_pure(case)]
    first = Counter(case.given["do"][0]["call"] for case in pure)
    per_step = Counter(step["call"] for case in pure for step in case.given["do"])
    driven = [case.id for case in others if {step.get("call") for step in case.given["do"]} & {"run_suite", "run_command"}]
    assert (len(CASES), len({case.id for case in CASES}), len(pure), len(others)) == (119, 119, 17, 102)
    assert first == {"last_line": 3, "plain_text": 3, "command_diagnostic": 4, "exit_label": 7}
    assert per_step == {"last_line": 5, "plain_text": 5, "command_diagnostic": 5, "exit_label": 7}
    assert driven == [case.id for case in others]
    groups = [(is_pure(case), is_suite(case), is_command(case)) for case in CASES]
    assert Counter(groups) == {(True, False, False): 17, (False, True, False): 97, (False, False, True): 5}


def test_the_translation_renames_only_the_id_variables():
    recorded = json.dumps([[case.given, case.returned, case.observed] for case in CASES])
    translated = json.dumps([[case.given, case.returned, case.observed] for case in TRANSLATED])
    renamed = recorded.replace("AM_RUN_ID", "UNLIT_RUN_ID").replace("AM_CARD_ID", "UNLIT_CARD_ID")
    assert ("AM_RUN_ID" in recorded, "AM_CARD_ID" in recorded) == (True, True)
    assert ("AM_RUN_ID" in translated, "AM_CARD_ID" in translated) == (False, False)
    assert translated == renamed
    assert [(case.id, case.call, case.raised) for case in TRANSLATED] == [(case.id, case.call, case.raised) for case in CASES]
```

Create `tests/modules/workflow/application/services/test_verify_replay.py`:

```python
"""Integration: the `run_suite` cases of the steps seam recording, replayed against `VerifyService.run_suite` over a
fake runner and fake logs: one `FakeSuiteLogs` per case, a fresh `FakeCommandRunner` per step, `<case>` read as
`/case`, `<python>` kept as written."""

import hashlib
import shlex
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from tests.modules.workflow.verify_recording import RUNS, Case, Run, build, expand, plain, suite_cases
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import VerifyError

CASE = "/case"
MASKS = {"<case>": CASE}
LAUNCH_ERRORS = {
    "FileNotFoundError": lambda argv: FileNotFoundError(2, "No such file or directory", argv[0]),
    "PermissionError": lambda argv: PermissionError(13, "Permission denied", argv[0]),
    "NotADirectoryError": lambda argv: NotADirectoryError(20, "Not a directory", argv[0]),
}
NOT_COMPARED = {"environ", "trees", "captured"}


def _named(args: dict[str, Any]) -> list[Any]:
    """Every command a recorded `run_suite` step names, as recorded: its commands, then Explore's typecheck and lint."""
    commands = args.get("commands")
    if isinstance(commands, dict) and "$tuple" in commands:
        commands = commands["$tuple"]
    named = list(commands) if isinstance(commands, list) else []
    explore = args.get("explore")
    verification = explore.get("verification") if isinstance(explore, dict) else None
    if isinstance(verification, dict):
        named.append(verification.get("typecheck"))
        lint = verification.get("lint")
        named.extend(lint if isinstance(lint, list) else [])
    return named


def _argv(command: Any) -> list[str] | None:
    """The argv a recorded command is run as, `<case>` expanded; `None` for anything that is not a command."""
    built = build(expand(command, MASKS))
    if isinstance(built, str):
        try:
            return shlex.split(built) or None
        except ValueError:
            return None
    if isinstance(built, (list, tuple)) and built and all(isinstance(word, str) for word in built):
        return list(built)
    return None


def _real(run: Run) -> CommandResult:
    return CommandResult(run.exit_code, expand(run.stdout, MASKS), expand(run.stderr, MASKS))


def _scripted(answer: dict[str, Any], argv: list[str]) -> CommandResult | BaseException:
    if "raise" in answer:
        return LAUNCH_ERRORS[answer["raise"]](argv)
    return CommandResult(answer["exit_code"], answer["stdout"], answer["stderr"])


def _script(step: dict[str, Any]) -> tuple[list[tuple[list[str], CommandResult | BaseException]], dict[tuple[str, ...], Run]]:
    """The fake runner's answers for a step, one per command it names, and the `RUNS` entry of each real command."""
    named = [(command, _argv(command)) for command in _named(step["args"])]
    if "runner" not in step:
        runs = {tuple(argv): RUNS[command] for command, argv in named if argv is not None}
        return [(list(argv), _real(run)) for argv, run in runs.items()], runs
    answers: list[tuple[list[str], CommandResult | BaseException]] = []
    for _, argv in named:
        recorded = [answer for answer in step["runner"]["answers"] if argv and all(token in argv for token in answer["when"])]
        if argv and recorded:
            answers.append((argv, _scripted(recorded[0], argv)))
    return answers, {}


def _raised(error: Exception) -> dict[str, Any]:
    attributes = {"argv": error.argv, "message": error.message} if isinstance(error, VerifyError) else {}
    return {"attributes": attributes, "message": str(error), "type": type(error).__name__}


def _call(call: tuple[list[str], str, dict[str, str] | None]) -> dict[str, Any]:
    argv, cwd, env = call
    return {"argv": argv, "cwd": cwd, "env": "absent" if env is None else env}


def _digest(text: str) -> dict[str, Any]:
    masked = text.replace(CASE, "<case>")
    return {"length": len(masked), "sha256": hashlib.sha256(masked.encode()).hexdigest()}


@pytest.mark.parametrize("case", suite_cases())
def test_each_run_suite_case_answers_what_am_recorded(case: Case):
    directories = {CASE}
    logs = FakeSuiteLogs()
    answers: list[dict[str, Any]] = []
    calls: dict[str, list[dict[str, Any]]] = {}
    written: dict[str, str] = {}
    snapshots: list[str] = []
    for step in case.given["do"]:
        if "mkdir" in step or "repo" in step:
            folder = expand(step.get("mkdir") or step.get("repo"), MASKS)
            directories.add(folder)
            logs.folders.add(Path(folder))
        if "snapshot" in step:
            snapshots.append(step["snapshot"]["name"])
        if step.get("call") != "run_suite":
            continue
        script, runs = _script(step)
        runner = FakeCommandRunner(script, directories=directories)
        try:
            answers.append({"returned": plain(VerifyService(runner, logs).run_suite(**build(expand(step["args"], MASKS))))})
        except (ValueError, VerifyError, OSError) as error:
            answers.append({"raised": _raised(error)})
        if step.get("runner", {}).get("record"):
            calls[str(len(answers) - 1)] = [_call(call) for call in runner.calls]
        for argv, _, _ in runner.calls:
            if tuple(argv) in runs:
                written.update(expand(runs[tuple(argv)].writes, MASKS))
    wanted = case.given.get("observe", {})
    seen: dict[str, Any] = {}
    if calls:
        seen["command_calls"] = calls
    if "files" in wanted:
        seen["files"] = {
            path: logs.files.get(Path(path), written.get(path)) for path in expand(wanted["files"], MASKS)
        }
    if "digests" in wanted:
        seen["digests"] = {path: _digest(logs.files[Path(path)]) for path in expand(wanted["digests"], MASKS)}
    if "dirs" in wanted:
        seen["dirs"] = {path: [] for path in expand(wanted["dirs"], MASKS)}
    if snapshots:
        seen["snapshots"] = {name: [] for name in snapshots}
    expected = {key: value for key, value in expand(case.observed, MASKS).items() if key not in NOT_COMPARED}
    assert (answers, case.raised, seen) == (expand(case.returned, MASKS), None, expected)
```

Create `tests/modules/workflow/adapters/test_verify_command_replay.py`:

```python
"""Unit: the adapter half of verify's seam replay. The `run_command` cases run through `SubprocessCommandRunner`, and
every real command the `run_suite` replay answers from `RUNS` is run for real, to prove `RUNS` says what it gives."""

import os
import shlex
import sys
from pathlib import Path

import pytest

from tests.modules.workflow.verify_recording import RUNS, Case, Run, build, command_cases, expand
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.subprocess_command_runner import SubprocessCommandRunner
from unlit.modules.workflow.domain.command_result import CommandResult

STALE_PARENT = {"PATH": os.defpath, "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}


def _masks(tmp_path: Path) -> dict[str, str]:
    return {"<case>": str(LocalFiles().real_path(tmp_path)), "<python>": sys.executable}


@pytest.mark.parametrize("case", command_cases())
def test_each_run_command_case_answers_what_am_recorded(case: Case, tmp_path):
    masks = _masks(tmp_path)
    parent: dict[str, str] = {}
    answers = []
    for step in case.given["do"]:
        if "env" in step:
            parent = {name: value for name, value in step["env"].items() if value is not None}
        if step.get("call") == "run_command":
            args = build(expand(step["args"], masks))
            result = SubprocessCommandRunner(ChildProcesses(), parent, LocalFiles()).run(args["argv"], args["cwd"], args.get("env"))
            answers.append({"returned": {"exit_code": result.exit_code, "stderr": result.stderr, "stdout": result.stdout}})
    seen = {"environ": {name: parent.get(name) for name in case.observed["environ"]}} if "environ" in case.observed else {}
    assert (answers, case.raised, seen) == (expand(case.returned, masks), None, expand(case.observed, masks))


@pytest.mark.parametrize("command, run", [pytest.param(command, run, id=command) for command, run in RUNS.items()])
def test_each_recorded_command_runs_as_the_suite_replay_says(command: str, run: Run, tmp_path):
    masks = _masks(tmp_path)
    folder = Path(masks["<case>"])
    cwd = Path(expand(run.cwd, masks))
    cwd.mkdir(parents=True, exist_ok=True)
    runner = SubprocessCommandRunner(ChildProcesses(), STALE_PARENT, LocalFiles())
    result = runner.run([expand(word, masks) for word in shlex.split(command)], str(cwd), run.overlay)
    written = {str(path): path.read_text(encoding="utf-8") for path in folder.rglob("*") if path.is_file()}
    assert result == CommandResult(run.exit_code, expand(run.stdout, masks), expand(run.stderr, masks))
    assert written == expand(run.writes, masks)
```

- [ ] **Step 3: Run them**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_command_output_replay.py tests/modules/workflow/application/services/test_verify_replay.py tests/modules/workflow/adapters/test_verify_command_replay.py`
Expected: `158 passed` (`A` 19, `S` 97, `C` 5 + 37). The code under test landed in Tasks 1–5, so these pass at once; a failure is a real difference between the service or adapters and the recording. Diagnose it from the assertion diff (superpowers:systematic-debugging); do not edit `S`, `C` or the recording to hide it.

- [ ] **Step 4: Check the replay can fail**

Run, then undo:

```bash
sed -i 's/if text and not text.endswith/if not text.endswith/' unlit/modules/workflow/application/logic/suite_report.py
uv run pytest -q tests/modules/workflow/application/services/test_verify_replay.py | tail -1
git checkout unlit/modules/workflow/application/logic/suite_report.py
```

Expected: the middle command prints `6 failed, 91 passed` (every logged case with an empty stream); after the checkout, `git status --short unlit` shows nothing.

- [ ] **Step 5: Rewrite the map rows**

Create `/tmp/rewrite_verify_maps.py` (outside the repository; not committed):

```python
"""One-off: replace the `card 03.4.2.2` rows of verify's two test maps. Run from the repository root:
`PYTHONPATH=. uv run python /tmp/rewrite_verify_maps.py`. Not committed."""

import re
from pathlib import Path

from tests.modules.workflow.verify_recording import TRANSLATED, is_command, is_suite

SUITE = "S::test_each_run_suite_case_answers_what_am_recorded"
REAL = "C::test_each_recorded_command_runs_as_the_suite_replay_says"
COMMAND = "C::test_each_run_command_case_answers_what_am_recorded"
BY_ID = {case.id: case for case in TRANSLATED}
WALK = {"test_the_engine_binds_the_real_explore_dump_into_the_run", "test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase"}
ENVIRONMENT = {
    "test_run_command_overlays_both_ids_on_the_inherited_environment": "U::test_the_child_environment",
    "test_run_command_overlay_replaces_a_stale_inherited_id": "U::test_the_child_environment",
    "test_run_command_without_env_never_leaks_an_inherited_id": "U::test_the_child_environment",
    "test_run_command_overlay_with_one_id_still_drops_the_other_inherited_one": "U::test_the_child_environment",
    "test_run_command_does_not_change_the_parents_environment": "U::test_the_parent_environment_is_never_changed",
}


def real(case_id: str) -> bool:
    return any(step.get("call") == "run_suite" and "runner" not in step for step in BY_ID[case_id].given["do"])


def case_ids(test: str) -> list[str]:
    stem = "verify." + test.removeprefix("test_")
    found = [case_id for case_id in BY_ID if case_id == stem or case_id.startswith(stem + "_")]
    exact = [case_id for case_id in found if case_id == stem]
    return exact or found


def test_row(match: re.Match[str]) -> str:
    test, line = match["test"], match["line"]
    first = f"| `{test}:{line}` |"
    if test in WALK:
        replay = f"`{SUITE}[verify.{test.removeprefix('test_')}]`"
        return f"{first} left | — | the binding of `explore` is the walk (arguments) card of S6; the `run_suite` half: {replay} |"
    if test == "test_run_suite_takes_explore_by_name_before_the_keyword_only_runner":
        return f"{first} reshaped | `V::test_run_suite_takes_explore_before_the_keyword_only_options` | the runner is the constructor's |"
    ids = case_ids(test)
    assert ids, test
    if test in ENVIRONMENT:
        names = ", ".join([f"`{COMMAND}[{case_id}]`" for case_id in ids] + [f"`{ENVIRONMENT[test]}`"])
        return f"{first} reshaped | {names} | the parent environment is the adapter's, never `os.environ` |"
    names = [f"`{SUITE}[{case_id}]`" for case_id in ids]
    note = "replayed over the fakes"
    if any(real(case_id) for case_id in ids):
        names.append(f"`{REAL}`")
        note = "replayed over the fakes; the real commands in `C`"
    return f"{first} reshaped | {', '.join(names)} | {note} |"


def seam_row(match: re.Match[str]) -> str:
    case_id = match["case"]
    case = BY_ID[case_id]
    if is_command(case):
        return f"| `{case_id}` | replayed | `{COMMAND}[{case_id}]` | the parent environment is the case's `env` step |"
    assert is_suite(case), case_id
    names = f"`{SUITE}[{case_id}]`"
    note = "over the fakes"
    if real(case_id):
        names += f", `{REAL}`"
        note = "over the fakes; the real commands in `C`"
    if case_id == "verify.run_suite_leaves_the_worktree_and_the_repo_untouched":
        note += "; `trees` and `captured` are not compared"
    return f"| `{case_id}` | replayed | {names} | {note} |"


tests_map = Path("docs/project/engine-test-map/test_verify.md")
text = re.sub(r"^\| `(?P<test>test_\w+):(?P<line>\d+)` \| left \| — \| card 03\.4\.2\.2;.*\|$", test_row, tests_map.read_text(), flags=re.M)
tests_map.write_text(text)
seam_map = Path("docs/project/engine-test-map/steps_seam_verify.md")
text = re.sub(r"^\| `(?P<case>verify\.\w+)` \| left \| — \| card 03\.4\.2\.2: \w+ \|$", seam_row, seam_map.read_text(), flags=re.M)
seam_map.write_text(text)
```

Run from the repository root: `PYTHONPATH=. uv run python /tmp/rewrite_verify_maps.py`

- [ ] **Step 6: Rewrite the maps' prose**

Create `/tmp/verify_map_prose.py` (not committed):

```python
from pathlib import Path

def swap(path, old, new):
    p = Path(path); s = p.read_text()
    assert s.count(old) == 1, (path, old[:60])
    p.write_text(s.replace(old, new))

M = "docs/project/engine-test-map/test_verify.md"
swap(M, "Source: `am` at `74cc2a0`, `tests/steps/test_verify.py`. Card `b17113d5`.",
     "Source: `am` at `74cc2a0`, `tests/steps/test_verify.py`. Cards `b17113d5` and `4ecbfcef`.")
swap(M, """`tests/modules/workflow/domain/test_command_result.py`, `E` is `tests/modules/workflow/domain/test_errors.py`.
""", """`tests/modules/workflow/domain/test_command_result.py`, `E` is `tests/modules/workflow/domain/test_errors.py`, `N` is
`tests/modules/workflow/domain/test_child_environment.py`, `L` is
`tests/modules/workflow/application/logic/test_suite_report.py`, `V` is
`tests/modules/workflow/application/services/test_verify.py`, `S` is
`tests/modules/workflow/application/services/test_verify_replay.py`, `PC` is
`tests/modules/workflow/application/ports/test_command_runner.py`, `PL` is
`tests/modules/workflow/application/ports/test_suite_logs.py`, `U` is
`tests/modules/workflow/adapters/test_subprocess_command_runner.py`, `G` is
`tests/modules/workflow/adapters/test_local_suite_logs.py`, `C` is
`tests/modules/workflow/adapters/test_verify_command_replay.py`, `A` is
`tests/modules/workflow/application/logic/test_command_output_replay.py`.
""")
swap(M, """1. `plan_explore_commands` plans an Explore entry whose program resolves to nothing (`am` skips it through
   `_explore_command_runnable`, PATH and the worktree). No test yet proves such an entry is skipped. Closed by card
   `4ecbfcef`.
2. `child_environment` takes the parent environment as a parameter; nothing yet passes the real environment, and no
   test proves a real child sees `UNLIT_RUN_ID` and `UNLIT_CARD_ID` or never inherits a stale one. Closed by card
   `4ecbfcef`.
""", """1. `plan_explore_commands` plans an Explore entry whose program resolves to nothing; `VerifyService.run_suite` skips
   it when `CommandRunner.resolves` says no, and never asks for the card's own commands:
   `V::test_an_explore_command_whose_program_does_not_resolve_is_skipped`. Closed by card `4ecbfcef`.
2. The parent environment is `SubprocessCommandRunner`'s constructor argument, laid under each command through
   `ChildEnvironment`; a real child sees `UNLIT_RUN_ID` and `UNLIT_CARD_ID` from the overlay and never a stale inherited
   one: `U::test_the_child_environment`. Closed by card `4ecbfcef`.
""")
swap(M, """   is kept because the seam recording's raised messages carry it. None, by design.
""", """   is kept because the seam recording's raised messages carry it. None, by design.
5. The composition of `VerifyService` and the real adapters is proved in two halves joined by `RUNS`
   (`tests/modules/workflow/verify_recording.py`), never in one test, because no tier may hold a service and an adapter
   together: `S` runs the service over fakes answering from `RUNS`, and
   `C::test_each_recorded_command_runs_as_the_suite_replay_says` proves each `RUNS` entry by running it. Milestone 5's
   replay of the full recordings runs them together. Milestone 5.
""")
swap(M, """| `steps/verify.py`: `RUN_ID_ENV` (now `"UNLIT_RUN_ID"`), `CARD_ID_ENV` (now `"UNLIT_CARD_ID"`), `_argv_for` → `argv_for`, `_plan_commands` → `plan_commands`, `_is_none_like` → `is_none_like`, `_plan_explore_commands` → `plan_explore_commands` (no `worktree_path`, no PATH check), `_id_overlay` → `id_overlay`, `_child_environment` → `child_environment` (takes the parent environment), `_field` (a private helper) | `unlit/modules/workflow/application/logic/command_plan.py` |
""", """| `steps/verify.py`: `_argv_for` → `argv_for`, `_plan_commands` → `plan_commands`, `_is_none_like` → `is_none_like`, `_plan_explore_commands` → `plan_explore_commands` (no `worktree_path`, no PATH check), `_id_overlay` → `id_overlay`, `_field` (a private helper) | `unlit/modules/workflow/application/logic/command_plan.py` |
| `steps/verify.py`: `RUN_ID_ENV` (now `"UNLIT_RUN_ID"`), `CARD_ID_ENV` (now `"UNLIT_CARD_ID"`), `_child_environment` → `ChildEnvironment(parent).with_overlay(overlay)` (the parent environment copied when built) | `unlit/modules/workflow/domain/child_environment.py` |
""")
swap(M, """| `steps/verify.py`: `_explore_command_runnable`, `_required_worktree`, `CommandRunner`, `run_command`, `DETAIL_MAX`, `_display`, `STDOUT_LOG`, `STDERR_LOG`, `_start_logs`, `_append_section`, `_log_command`, `run_suite` | card 03.4.2.2 (`4ecbfcef`) |
""", """| `steps/verify.py`: `run_command` → `SubprocessCommandRunner.run` over `ChildProcesses.run_captured` (`unlit/infra/child_processes.py`), with `VERIFY_TIMEOUT` | `unlit/modules/workflow/adapters/subprocess_command_runner.py` |
| `steps/verify.py`: `_explore_command_runnable` → `CommandRunner.resolves`, answered by `SubprocessCommandRunner.resolves` | `unlit/modules/workflow/application/ports/command_runner.py`, `unlit/modules/workflow/adapters/subprocess_command_runner.py` |
| `steps/verify.py`: `_required_worktree` → step 1 of `VerifyService.run_suite`, with `CommandRunner.is_directory` | `unlit/modules/workflow/application/services/verify.py` |
| `steps/verify.py`: `CommandRunner` → the port `CommandRunner` | `unlit/modules/workflow/application/ports/command_runner.py` |
| `steps/verify.py`: `DETAIL_MAX`, `_display` → `display`, `_log_command` and `_append_section` → `log_section`; the rows of `run_suite` → `green_row`, `red_row`, `failure_detail` | `unlit/modules/workflow/application/logic/suite_report.py` |
| `steps/verify.py`: `STDOUT_LOG`, `STDERR_LOG`, `_start_logs` → `LocalSuiteLogs.start`, behind the port `SuiteLogs` | `unlit/modules/workflow/adapters/local_suite_logs.py`, `unlit/modules/workflow/application/ports/suite_logs.py` |
| `steps/verify.py`: `run_suite` → `VerifyService.run_suite` | `unlit/modules/workflow/application/services/verify.py` |
""")
swap(M, "| `test_commands_that_are_not_iterable_raise_value_error:490` | reshaped | `P::test_plan_commands_refuses_a_malformed_list_before_planning_any` | the row `7`; `run_suite` itself is card 03.4.2.2's |",
     "| `test_commands_that_are_not_iterable_raise_value_error:490` | reshaped | `P::test_plan_commands_refuses_a_malformed_list_before_planning_any`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.commands_that_are_not_iterable_raise_value_error]` | the row `7`; `run_suite` replayed over the fakes |")
swap(M, "| `test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell:508` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` | it asserts only the argv: the row `a redirect and quoted words stay argv words` |",
     "| `test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell:508` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell]` | it asserts only the argv: the row `a redirect and quoted words stay argv words`; `run_suite` replayed over the fakes |")
swap(M, "| `test_a_none_like_verify_command_from_the_cli_is_still_run:712` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` | it asserts only the argv: the row `a none-like command of the card is planned as given` |",
     "| `test_a_none_like_verify_command_from_the_cli_is_still_run:712` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_verify_command_from_the_cli_is_still_run]` | it asserts only the argv: the row `a none-like command of the card is planned as given`; `run_suite` replayed over the fakes |")
swap(M, """- `P::test_the_id_variables_speak_as_unlit`: `UNLIT_RUN_ID` and `UNLIT_CARD_ID`.
- `P::test_child_environment_leaves_its_inputs_alone`: neither the parent nor the overlay is mutated, and the child is
  a new dict.
""", """- `N::test_the_id_variables_speak_as_unlit`: `UNLIT_RUN_ID` and `UNLIT_CARD_ID`.
- `N::test_child_environment`: the parent less inherited ids, the overlay on top (card `b17113d5`'s
  `P::test_child_environment`, moved to `domain/` by card `4ecbfcef` so the adapter may use it).
- `N::test_child_environment_leaves_its_inputs_alone`: neither the parent nor the overlay is mutated, a later change to
  the parent does not reach a child, and each child is a new dict.
""")
swap(M, """- `E::test_a_verify_error_names_its_argv`: `.message`, a copied `.argv`, the exact text, a `RuntimeError`.
""", """- `E::test_a_verify_error_names_its_argv`: `.message`, a copied `.argv`, the exact text, a `RuntimeError`.
- `R::test_a_timed_out_result_is_red_and_says_so`: exit code `-9`, the `timed out` line after the streams.
- `L::test_display`, `L::test_a_green_row_has_exactly_three_keys`, `L::test_a_red_row_leads_with_the_exit_label`,
  `L::test_failure_detail_is_capped_at_six_hundred`, `L::test_log_section`: the report rules, pure.
- `PC::test_the_fake`, `PC::test_the_fake_records_its_calls_and_copies_them`,
  `PC::test_the_fake_raises_a_scripted_error_and_refuses_an_unscripted_argv`: `FakeCommandRunner` keeps the port's
  contract.
- `PL::test_the_fake`,
  `PL::test_the_fake_refuses_a_missing_folder_naming_the_stdout_log`: `FakeSuiteLogs` keeps the port's contract.
- `V::test_a_timed_out_command_is_a_red_row_and_stops_the_suite`, `V::test_the_runner_gets_no_overlay_without_ids`,
  `V::test_an_explore_lint_list_naming_one_program_twice_runs_both`,
  `V::test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked`,
  `V::test_a_log_dir_that_disappears_between_two_commands_raises_and_keeps_the_first_section`: the service's edges no
  recording holds.
- `U::test_the_exit_code_and_both_streams_are_returned`, `U::test_the_command_runs_in_its_cwd`,
  `U::test_stdin_is_at_eof`, `U::test_the_command_runs_in_a_session_of_its_own`, `U::test_undecodable_output_is_replaced`,
  `U::test_crlf_output_reads_as_newlines`, `U::test_a_signal_kill_is_a_negative_code`,
  `U::test_shell_metacharacters_are_argv_words`, `U::test_a_command_that_cannot_start_raises`,
  `U::test_a_timeout_kills_what_the_command_started`, `U::test_the_default_timeout_is_an_hour`,
  `U::test_is_directory`, `U::test_resolves`: the real runner.
- `G::test_start_creates_or_empties_both_logs`, `G::test_start_in_a_missing_folder_raises_naming_the_stdout_log`,
  `G::test_append_adds_to_each_log_in_order`, `G::test_a_replacement_character_is_written_back_out`: the real logs.
- `A::test_the_translation_renames_only_the_id_variables`: the `AM_` → `UNLIT_` translation of the recording changes
  nothing else.
""")

S = "docs/project/engine-test-map/steps_seam_verify.md"
swap(S, "Source: card `b17113d5`; the steps' seam recording,", "Source: cards `b17113d5` and `4ecbfcef`; the steps' seam recording,")
swap(S, """recorded arguments; its replay calls the function of that name with them and compares each answer with the recorded
one.
""", """recorded arguments; its replay calls the function of that name with them and compares each answer with the recorded
one.

A suite case calls `run_suite` and never `run_command`; a command case calls `run_command`. Every case is read through
`translate` (`tests/modules/workflow/verify_recording.py`) first: `AM_RUN_ID` becomes `UNLIT_RUN_ID` and `AM_CARD_ID`
becomes `UNLIT_CARD_ID` in every string and key, the naming rule of the phase design (section 5), and nothing else
changes (`A::test_the_translation_renames_only_the_id_variables`).

- `S` replays a suite case against `VerifyService.run_suite` over `FakeCommandRunner` and `FakeSuiteLogs`, `<case>`
  read as `/case` (a path nothing creates) and `<python>` kept as written. `mkdir` and `repo` make a folder the fake
  runner and the fake logs know; `write`, `chmod`, `path_prepend`, `env`, `capture` and `snapshot` set nothing up (the
  fake runner resolves every program; the service reads no environment). A step with a scripted runner answers as its
  script says; a step with none (a real-runner case) answers each command from `RUNS`. `environ`, `trees` and
  `captured` are not compared; `dirs` and `snapshots` are empty, since the service writes nothing but its logs.
- `C` runs, for real through `SubprocessCommandRunner`, each command case (`<case>` is the test's folder, `<python>`
  this interpreter, the case's `env` step the parent environment) and each `RUNS` entry, so a real-runner case is proved
  in two halves: `S` over the fakes, `C` for the commands.
""")
swap(S, """1. 102 of the 119 `verify` cases drive `run_suite` or `run_command` and are not replayed here; they need the runner
   and the suite. Closed by card `4ecbfcef`.
""", """1. `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` observes a real repository, which no tier of card
   `4ecbfcef` builds around the service; the service reaches the worktree only through `CommandRunner`, and `C` runs
   that case's command for real. None, by design.
2. The real-runner cases are proved in two halves joined by `RUNS`, never in one test, because no tier may hold a
   service and an adapter together; milestone 5's replay of the full recordings runs them together. Milestone 5.
""")
swap(S, """Abbreviations: `A` is `tests/modules/workflow/application/logic/test_command_output_replay.py`.
""", """Abbreviations: `A` is `tests/modules/workflow/application/logic/test_command_output_replay.py`, `S` is
`tests/modules/workflow/application/services/test_verify_replay.py`, `C` is
`tests/modules/workflow/adapters/test_verify_command_replay.py`.
""")
swap(S, """other case has a `run_suite` or `run_command` step.
""", """other case has a `run_suite` or `run_command` step; and the 119 split into 17 pure, 97 suite and 5 command cases, each
case in exactly one group.
""")
```

Run from the repository root: `uv run python /tmp/verify_map_prose.py` (each `swap` asserts its old text occurs exactly once; an `AssertionError` names the text that did not match).

Run: `grep -n "card 03.4.2.2" docs/project/engine-test-map/test_verify.md docs/project/engine-test-map/steps_seam_verify.md; grep -c "| left |" docs/project/engine-test-map/test_verify.md docs/project/engine-test-map/steps_seam_verify.md`
Expected: no `card 03.4.2.2` line; `test_verify.md:2` (the two walk rows, 867 and 895) and `steps_seam_verify.md:0`.

- [ ] **Step 7: Add the two deviations**

Create `/tmp/verify_deviations.md` (not committed) holding exactly:

````markdown
## A verification command has a timeout and its tree dies with it

- **`am`.** `run_command` runs a verification command with `subprocess.run` and waits for it forever; its stdin is the
  engine's, it shares the engine's process group, and its output is decoded with the locale's encoding.
- **`unlit`.** `SubprocessCommandRunner.run` (`unlit/modules/workflow/adapters/subprocess_command_runner.py`) runs it
  through `ChildProcesses.run_captured` in a session of its own, stdin at EOF, output read as UTF-8 with undecodable bytes
  replaced. After `VERIFY_TIMEOUT` (3600 s) the whole group is killed and the command reads as red:
  `CommandResult.timed_out`, exit `-9 (signal SIGKILL)`, its stderr ending `unlit: timed out after 3600s; the command and
  what it started were killed`. A command that exits but leaves a process holding its output open also times out.
- **Differs from.** No recording and no `am` test holds a hung command, a command reading stdin, or a non-UTF-8 locale.
  The `unlit` pins are `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_a_timeout_kills_what_the_command_started`,
  `...::test_stdin_is_at_eof`, `...::test_the_command_runs_in_a_session_of_its_own` and
  `...::test_the_default_timeout_is_an_hour`.
- **Commit.** `COMMIT`.
- **Milestone 5.** The replay need expect nothing: no recording runs a verification command that hangs or reads stdin.

## An Explore command's program is never resolved against the engine's own working folder

- **`am`.** `_explore_command_runnable` calls `shutil.which(head)`, which resolves a relative name holding a `/` against
  the engine's working folder, so a file there can make an Explore command run (and then fail to launch in the worktree,
  escalating the run).
- **`unlit`.** `SubprocessCommandRunner.resolves` resolves such a name only against the worktree, an absolute one as
  given, and a bare name against the given environment's `PATH`, then the worktree.
- **Differs from.** No recording and no `am` test. The `unlit` pin is
  `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_resolves`.
- **Commit.** `COMMIT`.
- **Milestone 5.** The replay need expect nothing: no recording resolves an Explore program from the engine's folder.
````

Then, from the repository root:

```bash
COMMIT=$(git log --format=%h -1 --grep='SubprocessCommandRunner runs a verification command')
test -n "$COMMIT" && sed "s/\`COMMIT\`/\`$COMMIT\`/" /tmp/verify_deviations.md >> docs/project/engine-deviations.md
tail -5 docs/project/engine-deviations.md
```

Expected: the last lines end with `- **Milestone 5.** The replay need expect nothing: no recording resolves an Explore program from the engine's folder.`, and `grep -cF 'Commit.** `COMMIT`' docs/project/engine-deviations.md` prints `0` (both sections name Task 4's commit, which lands both deviations).

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, including `tests/architecture/test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py` and `test_no_wall_clock.py`; `OK: no violations`, no `strict:` line.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/verify_recording.py tests/modules/workflow/application/services/test_verify_replay.py tests/modules/workflow/adapters/test_verify_command_replay.py tests/modules/workflow/application/logic/test_command_output_replay.py docs/project/engine-test-map/test_verify.md docs/project/engine-test-map/steps_seam_verify.md docs/project/engine-deviations.md
git commit -m "test(workflow): replay verify's run_suite and run_command seam cases; close both maps and record two deviations"
```

---

## Self-review against the spec

- **Spec 1 (deliverables).** `CommandRunner` + adapter with tree kill: Tasks 2, 4. `SuiteLogs` + adapter: Tasks 2, 5. Report rules: Task 1. `VerifyService.run_suite`: Task 2. Replay of the 102 cases: Task 6 (`S` 97, `C` 5, plus `RUNS` 37). Maps: Task 6. Nothing wired into controller, `contract/`, `bootstrap/` or `cli/`: no task touches them.
- **Spec 3 (placement).** Every file of the table is created or modified where it says; `domain/child_environment.py` is added (departure 1).
- **Spec 4.1.** `TIMED_OUT_EXIT_CODE = -signal.SIGKILL`, `timed_out` with the `"\n"` only when needed: Task 1, `R::test_a_timed_out_result_is_red_and_says_so` (`2s`, `0.5s`, `3600s`).
- **Spec 4.2.** `display`, `green_row` (three keys, tuple kept), `red_row` (label leads, U+2014), `failure_detail` (600 + `…`), `log_section`: Task 1, `L`.
- **Spec 4.3–4.4.** Protocol signatures and contracts verbatim in the docstrings; both fakes honour them: Task 2, `PC`, `PL`.
- **Spec 4.5.** Order worktree → plan → resolves (Explore only) → ids → logs → run; `overlay or None`; `VerifyError` chained with sections kept; key order `passed, verified, detail`: Task 2 (`V`) and Task 6 (`S`: worktree errors, planner errors, id errors before logs, `log_dir` missing, launch errors keeping sections).
- **Spec 4.6.** `run_captured` (new session, stdin devnull, UTF-8 replace, universal newlines, no reap before the timeout decision, kill and drain, kill on any other exception, launch `OSError`s); adapter `is_directory`, `resolves` (bare name → given `PATH` else `os.defpath`, then cwd; absolute; relative), `run` (`ChildEnvironment.with_overlay`, `timed_out(timeout, ...)`): Task 4, `U`.
- **Spec 4.7.** `LocalSuiteLogs` and `LocalFiles.write_text`/`append_text`: Task 5, `G`.
- **Spec 4.8.** Every row has a test: non-path worktree, blank/relative/missing/file worktree, malformed commands/explore/id (all `S`); unresolvable Explore program (`V`); unlaunchable card command (`S`, `PC`); missing `log_dir` (`S`, `G`, `PL`); non-zero and signal exits (`S`, `U`); timeout (`R`, `V`, `U`); non-UTF-8 output (`U`, `G`, `S`); stale ids (`U`, `C`).
- **Spec 5.** Both deviations in `engine-deviations.md` with their pins and Task 4's commit: Task 6 Step 7.
- **Spec 6.** Every named test exists under its name, `PL::test_the_fake` included; the spec's support helpers are in `verify_recording.py`; `A` is extended (117 + 2 assertions kept, the 17/97/5 split added, the translation checked once).
- **Spec 7.** `test_verify.md`: both card ids, the new aliases, every `card 03.4.2.2` row replaced by the spec's rules, the two walk rows left with their new note, names table, Findings 1–2 closed by card `4ecbfcef`, Finding 5 (two halves) to milestone 5, `## Added`. `steps_seam_verify.md`: preamble (masks, translation, split), 102 rows `replayed`, the new Findings, the 17/97/5 sentence. Deviations: Step 7.
- **Spec 9.** Gates run at the end of every task.
- **Placeholder scan.** No `TBD`, `TODO` or "similar to"; the only substitution is the commit hash, computed by the command in Task 6 Step 7.
- **Type consistency.** `CommandRunner.run(argv, cwd, env)` has the same signature in the port, the fake, the adapter and the service's call; `FakeCommandRunner.calls` triples are what `S` turns into `command_calls`; `Run` fields match `RUNS` and both replays; `ChildEnvironment.with_overlay` is the only name Task 4 uses from Task 3.
- **Review Focus.** Each of the five lines names its test and task above.
<!-- task-pipeline: validated -->
