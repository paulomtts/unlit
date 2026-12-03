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
