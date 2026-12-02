# 03.2.5.5 runstore: the `logs` command — spec

Card `d47a4cd8`, milestone 2 (`runstore`) of phase 03, story S5 (`705a2483`). Built on card 03.2.5.4 (`957604eb`, the
`events` command), 03.2.5.3 (`runs`: `CliError`), 03.2.5.2 (`status`: `RunstoreController`, `RepoFolders`,
`DbStatusReader`'s project-scoped `load_run`, `engine_show`/`engine_fail`), and the readers of story S3 (`RunQueries`,
`DbProjects`, `RunsDatabase`, `LocalRunTree`, `StoreLayout`), all done. Parent design:
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Source: `am` at `74cc2a0`,
the read-only checkout `/home/mtts/Code/agent-manager-pin` (cited as `am:<path>:<line>`; `cli.py` is
`src/agent_manager/cli.py`; `test_cli.py` is `tests/test_cli.py`; `read_only.py` is `tests/test_cli_read_only.py`).
Never edited, imported or installed.

Card 03.2.5.2 created both maps (`docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`); this card
replaces the rows (or the parts of shared rows) whose note names `card 03.2.5.5`.

## Intent

`unlit logs RUN_ID CARD [--phase NAME] [--attempt N] [--follow] [--since-offset BYTES] [--repo-dir PATH] [--pretty]`
comes over from `am logs` (`cli.py:3163-3235`), doing what it does, printing what it prints, exiting as it exits. The
card's line range omits code the command cannot work without; all of it comes with the card:

1. **One-shot**: `find_subtask` (`cli.py:409`), `select_attempt` (`:430-480`), `read_artifact` (`:483`),
   `logs_payload` (`:510`), `select_step_attempt` (`:547`), `step_logs_payload` (`:606`), `LogsSelection` (`:2929`),
   `select_logs` (`:2984-3047`), `logs_for` (`:3049`).
2. **Follow**: `logs_follow_for` (`:3069`), `logs_end_status` (`:3109`), `step_end_status` (`:577`), `_read_log_bytes`
   (`:3559`), `_utf8_complete_length` (`:3578`), `_logs_hello` (`:3606`), `_follow_logs` (`:3615`), `_stream_logs`
   (`:3662`), and of the helpers it shares with `watch` (`:3345-3500`): `WATCH_POLL_SECONDS`, `WATCH_MAX_POLLS`,
   `_watch_sleep`, `_emit_stream_line`, `_silence_stdout`. Card 03.2.5.6 (`watch`) reuses what this card lands for them.
3. **Errors**: `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError` (`cli.py:120-146`), all `CliError`s.

It is the fourth use case of `runstore`: a controller method, a service, three ports with their adapters, a logic file,
a domain value, three errors, terminal stream helpers and a command, wired where `events` is wired.

## Inherited constraints

| Constraint | Source |
|---|---|
| `logs` is one of the eleven commands, top level, same name, arguments and options as in `am` | design §5 l. 97-98; card |
| `runstore` takes the read sides of `cli` (`logs` among them); its database is `runs.db`, beside `unlit.db` | design §6 l. 131, 144; card |
| Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit`: `agent-manager status`/`runs` in a message → `unlit status`/`runs`; the stderr prefix `am logs:` → `unlit logs:`; no other word changes | design §5 l. 112-116; card |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen; the `logs` hello keeps `schema` 1 | design §3, §5; card; `test_cli.py:12701` |
| A port lands in the card whose application code first uses it: all three ports are used by `LogsService` here | card |
| `pydantic` only where the profile allows (`domain/`); `pygents`, `grafo` unused | design §6 l. 152-154; card |
| The `Run` records belong to `runs`: `runstore`'s logic, ports and domain see a run as its `model_dump()` tree (as `status` does, `test_cli.md` Finding 2) | profile (`xarch where`); design §6 l. 148 |
| Code that reads a file or sleeps is not pure: it goes behind a port with an adapter | card |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test loosened | card |
| Tests reshaped into this repository's tiers; no private names; no monkeypatching of a product module; nothing skipped or xfailed; no wall-clock assertion (polls are counted through an injected port) | design §7 l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task | card |

## Placement (checked with `uv run xarch where`; run it again before creating each file)

| What | Goes to | Its test (tier) |
|---|---|---|
| `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError`; `UnknownRunError(..., gone=True)` | `unlit/modules/runstore/domain/errors.py` (modified) | `D` = `tests/modules/runstore/domain/test_errors.py` (unit) |
| `STDOUT_LOG`, `STDERR_LOG` | `unlit/modules/runstore/domain/store_layout.py` (modified) | through `F`, `L` |
| `LogsSelection` (value) | `unlit/modules/runstore/domain/logs_selection.py` | through `L` |
| `find_subtask`, `select_attempt`, `select_step_attempt`, `agent_selection`, `step_selection`, `attempt_end_status`, `step_end_status`, `logs_payload`, `utf8_complete_length`, `logs_hello`, `log_chunk` | `unlit/modules/runstore/application/logic/logs.py` | `L` = `tests/modules/runstore/application/logic/test_logs.py` (unit) |
| `LogsReader` port | `unlit/modules/runstore/application/ports/logs_reader.py` | through `I` |
| `AttemptFiles` port | `unlit/modules/runstore/application/ports/attempt_files.py` | through `I` |
| `Polls` port | `unlit/modules/runstore/application/ports/polls.py` | through `I` |
| `DbLogsReader` | `unlit/modules/runstore/adapters/db_logs_reader.py` | `R` = `tests/modules/runstore/adapters/test_db_logs_reader.py` (unit) |
| `LocalAttemptFiles` | `unlit/modules/runstore/adapters/local_attempt_files.py` | `F` = `tests/modules/runstore/adapters/test_local_attempt_files.py` (unit) |
| `SleepingPolls`, `POLL_SECONDS` | `unlit/modules/runstore/adapters/sleeping_polls.py` | `P` = `tests/modules/runstore/adapters/test_sleeping_polls.py` (unit) |
| `LogsService` | `unlit/modules/runstore/application/services/logs_service.py` | `I` |
| `RunstoreController.logs` | `unlit/modules/runstore/application/controller.py` (modified) | `I` = `tests/modules/runstore/application/test_logs.py` (integration) |
| `ShowLogs`, `LogsShown`, `LogsFollowing`, `LogsBroken`, `LogsRefused`, `LogsResult` | `contract/commands.py`, `contract/results.py`, exported from `contract/__init__.py` | through `I`, `C` |
| `stream_line`, `silence_stdout`, `stream_fail` | `unlit/cli/terminal.py` (modified) | `T` = `tests/cli/test_terminal.py` (rendering) |
| the `logs` command and `register(cli)` | `unlit/cli/commands/logs.py` | `C` = `tests/cli/commands/test_logs.py` (rendering) |
| `_runstore(...)` builds the logs reader, files, polls and service; `_cli()` registers `logs` after `events` | `unlit/bootstrap/app.py` (modified) | `X` = `tests/acceptance/test_logs.py` (acceptance) |
| fakes | `tests/fakes/fake_logs_reader.py`, `fake_attempt_files.py`, `fake_polls.py` (new) | — |
| helpers | `tests/modules/runstore/application/helpers.py`: `controller(...)` gains `logs_reader=`, `attempt_files=`, `polls=`; `tests/cli/conftest.py`: `logs_commands.register(cli)` | — |

`xarch where` gives `application/logic/` the rule "a pure function over this module's domain objects … no port and no
I/O" and lets it import only `runstore`'s own `domain/` and `kernel/`: the logic walks the run tree as a
`Mapping[str, Any]` (the `run.model_dump()` dict, `Path` values kept), as `logic/status.py` does. The follow loop calls
three ports in turn, so it is a service step, not logic. If `xarch check` refuses a placement, the planner follows its
`fix:` line, not another folder.

## Behaviour

### B1. Errors and names (`domain/`)

- `UnknownCardError(CliError)`, `UnknownPhaseError(CliError)`, `UnknownAttemptError(CliError)`: each carries the message
  it is given, nothing else; the envelope's `type` is the class name. `_REFUSED` already covers them as `CliError`s.
- `UnknownRunError(run_id, root, *, gone: bool = False)`: with `gone` and a `root`, the text is
  `run {run_id!r} is not in the projection for {root} any more` (`cli.py:3133`); every other text is unchanged.
- `store_layout.py`: `STDOUT_LOG = "stdout.log"`, `STDERR_LOG = "stderr.log"` (`am:steps/verify.py:201-202`; `unlit`
  has no verify step yet).

### B2. `LogsSelection` (`domain/logs_selection.py`)

```python
@dataclass(frozen=True)
class LogsSelection:
    run_id: str
    story_id: str
    card: str
    phase: str
    deterministic: bool
    attempt: int
    status: str | None
    exit_code: int | None
    prompt_path: Path | None
    result_path: Path | None
    stdout_path: Path | None
    stderr_path: Path | None
```

An agent attempt: `deterministic` false, `attempt` its `n`, `status`/`exit_code`/the three paths from its `Attempt`
row, `stderr_path` `None` (the launcher merges stderr into stdout, `cli.py:540`). A deterministic attempt:
`deterministic` true, `attempt` the `<phase>.N` number, `status`, `exit_code`, `prompt_path`, `result_path` `None`,
`stdout_path`/`stderr_path` the folder's `stdout.log`/`stderr.log`. The followed file is `stdout_path`
(`LogsSelection.followed_path`, `cli.py:2965`). `am`'s selection with neither an attempt row nor a step folder
(`cli.py:2954`, `:3145`) cannot be built: `attempt` is always an `int`. Flagged below.

### B3. The rules (`application/logic/logs.py`)

Over `tree: Mapping[str, Any]` (a run's `model_dump()`); a story, subtask, phase or attempt is the nested mapping.

- `find_subtask(tree, card) -> tuple[story, subtask] | None`: the first subtask whose `card_id` is `card`, in tree
  order (stories, then subtasks), with its story (`cli.py:409-428`).
- `select_attempt(subtask, phase: str | None, attempt: int | None) -> tuple[phase, attempt]` (`cli.py:430-480`):
  - `phase` `None`: the last phase in order that has attempts; none → `UnknownAttemptError("no attempt has been
    recorded for card {card!r} yet (`unlit status` shows which phases exist)")`.
  - `phase` given: the first phase of that name; none → `UnknownPhaseError("card {card!r} has no phase {phase!r};
    recorded phases: {names}")`, `names` the phase names joined by `", "`, or `none`.
  - `attempt` `None`: the attempt with the highest `n` (not the last in the list); a phase with none →
    `UnknownAttemptError("phase {name!r} of card {card!r} has no recorded attempt yet")`.
  - `attempt` given: the attempt with that `n`; none → `UnknownAttemptError("phase {name!r} of card {card!r} has no
    attempt {attempt}; recorded attempts: {numbers}")`, `numbers` in list order joined by `", "`, or `none`.
- `select_step_attempt(subtask, phase, recorded: Sequence[int], attempt: int | None) -> int` (`cli.py:547-575`): `None`
  → `max(recorded)`, or with none recorded the "no recorded attempt yet" error above; given and in `recorded` → it;
  else the "no attempt {attempt}; recorded attempts: …" error (`0` and `7` alike).
- `agent_selection(run_id, story, subtask, phase, attempt) -> LogsSelection`; `step_selection(run_id, story, subtask,
  phase, n, folder: Path) -> LogsSelection` (B2).
- `step_end_status(subtask, phase, n, recorded) -> str | None` (`cli.py:577-602`): `n` not in `recorded` →
  `UnknownAttemptError("phase {name!r} of card {card!r} has no attempt {n} any more; recorded attempts: {numbers}")`;
  a higher number recorded → `"gate_failed"`; phase `pending`/`started` → `None`; `done` → `"ok"`; any other →
  `"gate_failed"`.
- `attempt_end_status(phase, card, n) -> str | None` (`cli.py:3155-3160`): the attempt of that `n` (never "the latest");
  none → `UnknownAttemptError("phase {name!r} of card {card!r} has no attempt {n} any more")`; `started` → `None`;
  else its status.
- `logs_payload(selection, texts: Mapping[str, str | None]) -> dict[str, object]` (`cli.py:510-549`, `:606-631`): keys
  `run_id`, `story_id`, `card`, `phase`, `attempt`, `status`, `exit_code`, `artifacts`; `artifacts` has `prompt`,
  `result`, `stdout`, `stderr`, each `{"path": path, "present": text is not None, "text": text}` with `path` the
  selection's (a `Path`, or `None`) and `text` the file's text read for it (`None` for a `None` path). `result` is
  text, never parsed.
- `utf8_complete_length(data: bytes) -> int` (`cli.py:3578-3603`): how many leading bytes end on a character boundary;
  only a valid lead byte whose continuation has not all arrived is held back (at most 3 bytes); a stray continuation
  or invalid lead counts as complete.
- `logs_hello(path, offset) -> dict` = `{"event": "logs", "schema": 1, "path": str(path), "offset": offset}`.
- `log_chunk(offset, data: bytes) -> dict` = `{"offset": offset, "text": data.decode("utf-8", errors="replace")}`.

### B4. The ports and adapters

```python
class LogsReader(Protocol):
    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None: ...

class AttemptFiles(Protocol):
    def read_text(self, path: Path) -> str | None: ...
    def read_bytes(self, path: Path, offset: int) -> bytes: ...
    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]: ...

class Polls(Protocol):
    def wait(self) -> bool: ...
```

**`DbLogsReader(database: RunsDatabase, queries: RunQueries, projects: DbProjects)`** — `run_tree`: one connection
from `database.open_db_for_reading()`, inside one `read_snapshot`: `queries.load_run(run_id, connection=c)`; `None` →
`None`; `queries.run_project_id(run_id, connection=c) != projects.lookup(root, connection=c)` → `None` (another
project's run, or `root` with no `projects` row: `cli.py:2400-2414`); else `run.model_dump()`. The connection closed on
every path. Nothing written (no row, no lease, no lock, no file, no folder); with no `runs.db` the in-memory database
answers `None` and nothing is created. `StoreSchemaError`, `StoreBusyError`, a record's `ValueError` propagate.

**`LocalAttemptFiles(tree: LocalRunTree, layout: StoreLayout)`**:
- `read_text`: `None` when `path` is no regular file (missing, a folder, a dead link) or reading raises `OSError`;
  else the text decoded as UTF-8 with `errors="replace"`; an empty file is `""` (`cli.py:483-507`).
- `read_bytes`: the bytes from `offset` to the current end; `b""` when the file is shorter, missing, a folder, or
  unreadable (any `OSError`); opens read-only (`cli.py:3559-3575`).
- `step_attempts`: `{n: layout.attempt_path(run_id, card, phase, n)}` for `n` in `tree.recorded_attempts(...)`,
  ascending: the contiguous `<phase>.N` folders from 1, a plain file stopping the scan (`am:paths.py:156`).
- None of them creates a file or a folder (never `run_dir`/`attempt_dir`).

**`SleepingPolls(seconds: float = POLL_SECONDS, sleep: Callable[[float], None] = time.sleep, max_polls: int | None =
None)`**, `POLL_SECONDS = 0.25` (`cli.py:3345`): `wait()` returns `False` without sleeping once `max_polls` waits have
been made; else calls `sleep(seconds)`, counts it, returns `True`. Production is unbounded.

### B5. The service (`LogsService(reader, files, folders, polls)`)

`show(run_id, card, phase, attempt, repo_dir) -> dict[str, object]` and `follow(run_id, card, phase, attempt,
since_offset, repo_dir) -> tuple[dict[str, object], Iterator[dict[str, object]]]`.

**Selecting** (`select_logs`, `cli.py:2984-3047`), shared by both:

1. `root, is_folder = folders.locate(repo_dir)`; not a folder → `RepoDirError(repo_dir, root)` before any read.
2. `tree = reader.run_tree(run_id, root)`; `None` → `UnknownRunError(run_id, root)` (text: `` run {run_id!r} is not in
   the projection for {root} (`unlit runs` lists the ones that are) ``).
3. `find_subtask`; `None` → `UnknownCardError("card {card!r} is not in run {run_id!r} (`unlit status {run_id}` lists
   the cards that are)")`.
4. `phase` names a phase of kind `deterministic` → `steps = files.step_attempts(run_id, card, phase)`,
   `n = select_step_attempt(subtask, phase, sorted(steps), attempt)`, `step_selection(..., n, steps[n])`. Otherwise
   `select_attempt(subtask, phase, attempt)` → `agent_selection(...)`. With no `phase`, only attempt rows count: a
   deterministic phase with folders on disk is never chosen.

**`show`**: the selection, then `logs_payload(selection, texts)`, each text `files.read_text(path)` for a non-`None`
path, after the database read is over.

**`follow`**, in this order (`cli.py:3069-3106`):

1. `since_offset < 0` → `CliError("--since-offset must be 0 or more, got {since_offset}")`, before `repo_dir` is
   resolved.
2. The selection (refusals as above).
3. `stdout_path` `None` → `CliError("attempt {n} of phase {phase!r} of card {card!r} recorded no stdout path, so there
   is no file to follow")`.
4. Returns `(logs_hello(stdout_path, since_offset), stream)`. Nothing of the stream runs until it is iterated.

**The stream** (`_follow_logs`, `cli.py:3615-3659`). One byte cursor, starting at `since_offset`. Each round:

1. `ended` = the end status, looked up afresh **before** the read: `folders.locate(repo_dir)` again (`RepoDirError` if
   the folder is gone, as `am` re-resolves), `reader.run_tree(run_id, root)` — `None` → `UnknownRunError(run_id, root,
   gone=True)`; the subtask — none → `UnknownCardError("card {card!r} is not in run {run_id!r} any more")`; the phase by
   name — none → `UnknownPhaseError("card {card!r} has no phase {phase!r} any more")`; then `step_end_status(subtask,
   phase, n, sorted(files.step_attempts(...)))` for a deterministic selection, else `attempt_end_status(phase, card, n)`.
2. `data = files.read_bytes(stdout_path, cursor)`; `complete = utf8_complete_length(data)`.
3. `complete > 0` → yield `log_chunk(cursor, data[:complete])`, advance the cursor by `complete`; if `ended`, go to the
   next round at once (no wait).
4. `ended` and nothing complete → if `data` (a partial character that cannot complete now) yield `log_chunk(cursor,
   data)`; yield `{"event": "end", "status": ended}`; stop.
5. Otherwise `polls.wait()`; `False` → stop with no `end` line (a bound is not an end); `True` → next round.

So: bytes appended before the status flips are still read; an attempt already over drains with no wait; a file not yet
there, shorter than the cursor, or truncated below it yields nothing and waits; chunks are contiguous in bytes, invalid
bytes become U+FFFD while offsets count raw bytes; a character split across reads is never split across chunks.

### B6. The controller and the contract

`RunstoreController(status, runs, events, logs: LogsService)`; `logs(cmd: ShowLogs) -> LogsResult`:

1. `cmd.since_offset is not None and not cmd.follow` → `LogsRefused("CliError", "--since-offset needs --follow: it
   resumes a stream, and without --follow there is no stream")`, first of all (`0` counts as given).
2. `follow` → `LogsFollowing(hello, lines)`, `lines` the service's stream wrapped so that a `_REFUSED` error raised
   while iterating ends it with one `LogsBroken(kind=type(error).__name__, message=str(error))` item. Other exceptions
   (`KeyboardInterrupt`, `BrokenPipeError`) propagate out of the iteration unchanged.
3. Otherwise `LogsShown(data)`.
4. A `_REFUSED` error raised before 2's return or in 3 → `LogsRefused(kind, message)`. `since_offset` `None` reaches the
   service as `0`.

Contract: `ShowLogs(run_id: str, card: str, phase: str | None, attempt: int | None, follow: bool, since_offset: int |
None, repo_dir: Path)`; `LogsShown(data: dict[str, object])`; `LogsFollowing(hello: dict[str, object], lines:
Iterator[dict[str, object] | LogsBroken])`; `LogsBroken(kind: str, message: str)`; `LogsRefused(kind: str, message:
str)`; `LogsResult = LogsShown | LogsFollowing | LogsRefused`.

### B7. The terminal helpers (`unlit/cli/terminal.py`)

- `stream_line(obj: Mapping[str, object]) -> None`: `obj` as compact JSON with sorted keys and `default=str` (the
  engine's non-pretty text) plus `"\n"` on stdout, flushed at once (`cli.py:3387-3391`).
- `silence_stdout() -> None`: points file descriptor 1 at `/dev/null`; a stdout with no descriptor is left alone
  (`cli.py:3487-3500`).
- `stream_fail(command: str, message: str) -> NoReturn`: `unlit {command}: {message}` and a newline on stderr, then exit
  `EXIT_ERROR` (3).

### B8. The command (`unlit/cli/commands/logs.py`)

Registered at the top level by `register(cli)`, with `am`'s arguments, options, help strings and docstring verbatim
(`cli.py:3163-3209`; none names `am`):

- `RUN_ID` (`run_id: str`, required, `metavar="RUN_ID"`, help `The run to read.`); `CARD` (`card: str`, required,
  help `The subtask card id.`).
- `--phase` (`str | None`): `Which phase. Defaults to the last one with attempts.`
- `--attempt` (`int | None`): `Which attempt. Defaults to the highest recorded.`
- `--follow` (`bool`): `Keep printing the attempt's stdout as it grows, one JSON object per line; once the attempt is
  over and the file stops growing, print {"event":"end","status":...} and exit 0.`
- `--since-offset` (`int | None`, `metavar="BYTES"`): `With --follow, start at this byte offset of the stdout file
  (default 0).`
- `--repo-dir` (`Path`, default `Path(".")`): `The repository whose projection is read.`
- `--pretty`: `Indent the JSON envelope.`
- docstring: `Print one attempt's prompt, result and captured stdout/stderr.` then the paragraph `With --follow, print a
  hello line naming the attempt's stdout file and then its bytes as `{"offset", "text"}` lines, the existing content
  first and then each append. Once the attempt has a terminal status and the file has stopped growing, a last
  `{"event": "end", "status": ...}` line follows and the exit is 0. A refusal is still one envelope at exit 3, printed
  before any stream line.`

Body: `match runstore_controller(ctx).logs(ShowLogs(...))`: `LogsShown(data)` → `engine_show(data, pretty=pretty)`;
`LogsRefused(kind, message)` → `engine_fail(kind, message, pretty=pretty)`; `LogsFollowing(hello, lines)` → inside one
`try`: `stream_line(hello)`, then each item: a `LogsBroken` → `stream_fail("logs", message)` (exit 3), else
`stream_line(item)`; `except KeyboardInterrupt` → return (exit 0, nothing on stderr); `except BrokenPipeError` →
`silence_stdout()`, return (exit 0, nothing on stderr). `--pretty` never changes a stream byte. A missing argument, a
non-integer `--attempt`/`--since-offset` and an unknown option are typer's usage error (exit 2).

### B9. The wiring

`bootstrap/app.py` `_runstore`: also builds `DbLogsReader(database=database, queries=queries, projects=projects)`,
`LocalAttemptFiles(tree=LocalRunTree(StoreLayout(settings.data_dir), files), layout=StoreLayout(settings.data_dir))`,
`SleepingPolls()` and `LogsService(reader=..., files=..., folders=folders, polls=...)`, and passes `logs=` to
`RunstoreController`. `_cli()` calls `logs_commands.register(cli)` after `events`. Building the app opens no file.

### B10. What the command shows, end to end

| Given | `unlit logs RUN CARD ...` | Output | Exit |
|---|---|---|---|
| a run of this repository | (no flags) | the latest attempt of the last phase with attempts: `ok: true`, B3's payload | 0 |
| | `--phase P --attempt N` | that attempt (`status`, `exit_code` from its row) | 0 |
| | `--phase V` (deterministic, `V.1`, `V.2` on disk) | attempt 2: `status`/`exit_code` `null`, `prompt`/`result` absent, `stdout`/`stderr` the folder's logs | 0 |
| | an artifact missing, a folder, unreadable, empty, bad JSON, bad UTF-8 | absent with its path / present `""` / raw text / U+FFFD — never a refusal | 0 |
| | an unknown card, phase, attempt; a deterministic phase with nothing on disk | `UnknownCardError` / `UnknownPhaseError` / `UnknownAttemptError`, B3's text | 3 |
| a run of another repository, or no `runs.db`, or an unrecorded `--repo-dir` | any form | `UnknownRunError`, the scoped text; nothing created | 3 |
| `--repo-dir` not a folder | any form | `RepoDirError` | 3 |
| | `--since-offset N` without `--follow` | `CliError` (B6.1) | 3 |
| | `--follow --since-offset -1`; `--follow` on an attempt with no stdout path | `CliError` (B5) | 3 |
| an attempt running | `--follow [--since-offset B]` | the hello line, then `{"offset","text"}` chunks as the file grows | 0 on Ctrl-C or a closed pipe |
| an attempt over (or ending) | `--follow` | hello, the rest of the file, `{"event":"end","status":S}` | 0 |
| the run, card, phase or attempt vanishes mid-stream | `--follow` | the lines so far; `unlit logs: <message>` on stderr | 3 |
| `runs.db` of a newer schema | any form | `StoreSchemaError` naming `runs.db`; file unchanged | 3 |
| any envelope | `--pretty` | the same envelope, indented by 2, keys sorted | same |

In every row nothing is written: no row, lease, lock, file or folder.

## Tests

`D` `tests/modules/runstore/domain/test_errors.py`; `L` `…/application/logic/test_logs.py`; `R`
`…/adapters/test_db_logs_reader.py`; `F` `…/adapters/test_local_attempt_files.py`; `P`
`…/adapters/test_sleeping_polls.py`; `I` `…/application/test_logs.py`; `T` `tests/cli/test_terminal.py`; `C`
`tests/cli/commands/test_logs.py`; `X` `tests/acceptance/test_logs.py`. Rules for all: no private name, no
monkeypatching of a product module (`am`'s patched `_read_log_bytes`, `_emit_stream_line`, `_watch_sleep` and
`WATCH_MAX_POLLS` become the fakes below); no wall-clock assertion; nothing skipped; rows of one shape are one
parametrized test with `pytest.param(..., id=...)`.

### Tiers, and why

| File | Tier | Why |
|---|---|---|
| `D`, `L` | unit | pure values and functions; trees and paths written by hand; no I/O |
| `R`, `F`, `P` | unit | `xarch where` gives `adapters/` tests this tier; real SQLite and files under `tmp_path`, an injected `sleep` |
| `I` | integration | one use case through the real controller, its three ports faked; one `given`/`when`/`then` table, a row per path with an `id` |
| `T`, `C` | rendering | terminal output and exit codes only; `C` injects a fake controller |
| `X` | acceptance | the app built by `bootstrap/`, one command, the output and exit code; seeds only files in `tmp_path` |

### `D`, `L`

1. `D::test_the_logs_errors`: each of the three is a `CliError` with its message; `UnknownRunError(r, root,
   gone=True)`'s text (B1); the existing texts unchanged.
2. `L::test_find_subtask`: rows `owning-story` (`:780`: the card in the second story names that story), `first-match`,
   `absent`.
3. `L::test_select_attempt`: rows `latest-of-last-phase-with-attempts` (`:6960`), `highest-n-not-last-in-list`,
   `phase-and-attempt` (`:6983`), and refusals with exact texts `no-attempt-at-all`, `unknown-phase` (`:7058`, names
   listed), `unknown-phase-no-phases` (`none`), `phase-without-attempts`, `unknown-attempt` (`:7058`),
   `unknown-attempt-none-recorded`.
4. `L::test_select_step_attempt`: rows `highest`, `given`, `none-recorded` (`:7219`), `not-recorded-7`,
   `not-recorded-0` (`:7241`), `numbered-none` (`:7259`).
5. `L::test_step_end_status` (`:7903`, the nine `am` rows and ids) and `…_refuses_an_attempt_no_longer_on_disk`
   (`:7912`, both rows).
6. `L::test_attempt_end_status`: rows `started-is-none`, one per terminal status (`ok`, `schema_invalid`,
   `gate_failed`, `harness_error`), `keyed-by-n-not-latest` (`:8258`), `gone` (`:8235` row `attempt`).
7. `L::test_a_selection`: `agent_selection` and `step_selection` field by field (B2); the followed path of each
   (`:7339`).
8. `L::test_logs_payload`: rows `agent` (`:798`), `agent-stdout-absent` (`:7010`: present false, text `None`, path kept),
   `null-path-is-absent` (`:821`), `empty-text-is-present` (`:838`), `step` (`:7154`), `step-stderr-absent` (`:7197`);
   and `…_survives_the_engine_text` (`:905`): `json.dumps(payload, default=str)` round-trips paths as strings and
   newlines intact.
9. `L::test_utf8_complete_length` (`:7392`, `:7400`, every `am` row).
10. `L::test_logs_hello_stays_schema_1` (`:12701`) and `L::test_log_chunk` (replacement, byte offsets kept).

### `R`, `F`, `P`

11. `R::test_a_run_of_this_project_reads_as_its_dumped_tree`: recorded with `DbRunStore`; equals `run.model_dump()`.
12. `R::test_other_runs_read_as_none`, rows `unknown-run`, `another-projects-run` (`read_only.py:351`),
    `unrecorded-root`.
13. `R::test_with_no_database_nothing_is_created` (`read_only.py:174`): `None`; `_files(tmp_path)` unchanged.
14. `R::test_a_newer_schema_is_refused_and_left_alone`: `StoreSchemaError`; bytes unchanged.
15. `R::test_one_connection_one_snapshot` and `…_the_connection_is_closed_on_every_path` (rows `found`, `none`,
    `a-query-raises`), shaped as `test_db_events_reader.py`'s.
16. `R::test_reading_writes_nothing` (`:7114`, `:7300` row halves, `:12064` `logs` half): with a lease row planted,
    every table (leases and claims included) and every file unchanged after reads of every kind.
17. `F::test_read_text`, rows `present` (`:798`), `missing` (`:821`), `empty` (`:838`), `a-folder` (`:853`),
    `unreadable` (`:867`, as `am`'s test makes it), `bad-json-is-raw` (`:881`), `bad-utf8-replaced` (`:892`).
18. `F::test_read_bytes` (`:7406`, `:7416`): offsets 0, 4, 10, 50; `missing`, `a-folder`; nothing created.
19. `F::test_step_attempts`: rows `contiguous` (`{1: …/verify.1, 2: …/verify.2}`), `gap-stops`, `plain-file-stops`,
    `no-runs-folder` (`:7259`: `{}`, `runs/` still absent); nothing created on any row.
20. `P::test_sleeping_polls`: each `wait` calls the injected `sleep` with `POLL_SECONDS` (0.25) and is `True`; with
    `max_polls=2` the third is `False` and does not sleep; unbounded by default (100 waits all `True`).

### `I`: the use case (B5, B6)

21. `test_logs`, one table. `given`: the fake reader's trees (one per call, or a raise), the fake files (texts, bytes,
    step folders, an `after_read` hook), the fake folders, and the fake polls' actions (each may change the fakes);
    `when`: `ShowLogs(...)`; `then`: the `Result` — `LogsShown` with its full payload, `LogsRefused` with exact kind and
    text, or `LogsFollowing` with its hello and the list of its lines drained (a trailing `LogsBroken` included), plus
    the polls' wait count and, where it matters, that the reader or the folders were never asked. Rows:
    - shown: `latest` (`:6960`, `:7321`), `earlier-attempt` (`:6983`), `stdout-never-written` (`:7010`),
      `deterministic-highest`, `deterministic-earlier` (`:7154`), `deterministic-missing-stderr` (`:7197`),
      `no-flags-skips-deterministic` (`:7283`).
    - refused: `since-offset-without-follow-0`, `-5` (`:7783`; reader and folders never asked), `unknown-run` (`:7029`),
      `unknown-card` (`:7043`), `unknown-phase`, `unknown-attempt` (`:7058`), `repo-dir-not-a-folder` (`:7076`: reader
      never asked), `deterministic-nothing-on-disk` (`:7219`, `:7259`), `deterministic-unknown-attempt` (`:7241`),
      `follow-unknown-run`, `follow-unknown-card`, `follow-unknown-phase`, `follow-unknown-attempt`,
      `follow-deterministic-none` (`:7783`), `follow-no-stdout-path` (`:7783`), `follow-since-offset-negative`
      (`:7783`: folders never asked), `store-schema`, `store-busy`, `validation` (the reader raises).
    - following: `hello-and-backlog` (`:7466`, `:7487`), `multibyte-not-split` (`:7503`), `since-offset-resumes`
      (`:7528`), `picks-up-appended` (`:7541`: two waits, no repeat, no `end`), `waits-for-missing-file` (`:7565`),
      `deterministic-follows-stdout-log` (`:7591`), `since-offset-beyond-end-waits` (`:7647`),
      `truncated-emits-nothing-new` (`:7675`), `invalid-bytes-keep-offsets` (`:7700`), `ends-on-ok`,
      `ends-on-schema_invalid`, `ends-on-gate_failed`, `ends-on-harness_error` (`:7980`: last bytes then `end`, one
      wait), `status-before-read` (`:8008`: the `after_read` hook appends and flips the status after the first empty
      read; one more wait, the bytes, then `end`), `complete-file-ends-without-waiting` (`:8050`: zero waits),
      `started-never-ends-on-poll-bound` (`:8072`), `terminal-missing-file-ends` (`:8090`),
      `terminal-flushes-partial-utf8` (`:8104`), `since-offset-at-eof`, `since-offset-past-eof` (`:8123`),
      `deterministic-latest-done`, `-latest-failed`, `-superseded`, `-latest-pending`, `-latest-started` (`:8152`),
      `followed-older-attempt`, `followed-latest-attempt` (`:8258`).
    - following, broken: `run-gone` (`:8180`: `LogsBroken("UnknownRunError", "run … for {root} any more")` after the
      first chunk), `card-gone`, `phase-gone`, `attempt-gone` (`:8235`), `step-folder-gone`, `repo-dir-gone`,
      `read-raises` (`:7845`: the files raise `CliError("the log went away")` on the second read; one wait).
    - following, interrupted: `ctrl-c-in-a-wait` (`:7808`), `ctrl-c-during-drain` (`:8298`): draining raises
      `KeyboardInterrupt` after the lines before it.
22. Fakes. `FakeLogsReader(*trees, raises=None)`: each `run_tree` call returns the next tree (the last repeats) or
    raises; keeps `calls`; a test may replace its trees between polls. `FakeAttemptFiles(texts, logs, steps,
    after_read=None)`: `read_text` from `texts` (`None` when absent), `read_bytes` slices `logs[path]` from the offset
    (`b""` when absent or short), `step_attempts` from `steps`; `after_read(count)` runs after each read and may change
    the fakes or raise; all mutable. `FakePolls(*actions)`: wait `i` runs `actions[i]` and returns `True`; once they are
    used up it returns `False`; `waits` counts them.

### `T`, `C`: rendering (B7, B8)

23. `T::test_stream_line` (compact, sorted, `str()` for a `Path`, one newline); `T::test_stream_fail` (stderr
    `unlit logs: m\n`, exit 3); `T::test_silence_stdout`, rows `no-descriptor` (nothing happens), `a-pipe` (sys.stdout
    set by the test to a pipe's write end: after the call, what is written reaches `/dev/null`, the pipe reads EOF).
24. `C::test_logs_renders_the_controllers_answer`, rows `shown`, `shown-pretty`, `refused`, `refused-pretty`,
    `arguments-reach-the-controller` (`RUN_ID`, `CARD`, `--phase`, `--attempt`, `--follow`, `--since-offset 0` kept as
    `0`, `--repo-dir` as typed; defaults `None`, `False`, `None`, `Path(".")`).
25. `C::test_logs_streams`, rows `hello-chunks-end` (each line compact and sorted, exit 0, stderr empty),
    `pretty-changes-no-stream-byte` (`:7466`, `:8050`), `broken` (lines so far, then stderr `unlit logs: …`, exit 3;
    `:7845`, `:8180`), `ctrl-c` (`:7808`, `:8298`: the lines iterator raises `KeyboardInterrupt`; exit 0, stderr empty),
    `closed-pipe-after-hello` (`:7824`), `closed-pipe-on-end` (`:8276`): the iterator raises `BrokenPipeError`; exit 0,
    stderr empty, the lines before it printed.

### `X`: through the wiring (B9, B10)

26. `test_logs`, a table over an empty data folder (`settings.data_dir` compared before and after; neither `runs.db`
    nor `unlit.db` created unless the row plants one): `unknown-run`, `unknown-run-phase`, `unknown-run-follow`
    (`read_only.py:174`: an existing folder; the scoped text), `repo-dir-not-a-folder` (`:7076`),
    `since-offset-without-follow`, `since-offset-negative`, `missing-card` (exit 2), `pretty`, `newer-runs-db`
    (`StoreSchemaError` naming `<data>/runs.db`, bytes unchanged). Every error output is `{"ok", "error"}` only, one
    line, before any stream line.
27. `test_logs_help_is_am_s`: `unlit logs --help` shows the docstring, the two metavars, `BYTES`, and every option's
    help text; `unlit --help` lists `logs`; neither shows `am ` or `agent-manager`.

## The test maps

### `test_cli.md`

Replace the rows noted `logs: card 03.2.5.5`; where a row also notes `watch: card 03.2.5.6`, keep that part of the note
and the verdict `left` (the `logs` half named as proved). Verdicts `reshaped` unless the test moved as it is:

| `am` test | `unlit` |
|---|---|
| `:780` | `LL` 2, 8 |
| `:798`, `:821`, `:838` | `LL` 8, `FL` 17 |
| `:853`, `:867`, `:881`, `:892` | `FL` 17 |
| `:905` | `LL` 8, `CL` 24 `shown` |
| `:6960`, `:6983`, `:7010`, `:7029`, `:7043`, `:7058` | `IL` 21 rows of those lines; `LL` 3 |
| `:7076` | `IL` 21 `repo-dir-not-a-folder`, `XL` 26 |
| `:7114`, `:7300` | `RL` 16, `FL` 17-19 (nothing created), `XL` 26 |
| `:7154`, `:7197`, `:7219`, `:7241`, `:7259`, `:7283` | `IL` 21 rows of those lines; `LL` 4; `FL` 19 |
| `:7321`, `:7339` | `IL` 21 `latest`, `LL` 7 |
| `:7360` | `left`: the selection it builds cannot be built (B2); flagged |
| `:7392`, `:7400` | `LL` 9 (`moved`) |
| `:7406`, `:7416` | `FL` 18 |
| `:7466` to `:7700`, `:7980` to `:8152`, `:8258` | `IL` 21 rows of those lines; `CL` 25 for the printing; `:7605` (`test_logs_follow_writes_nothing`): `RL` 16, `FL` 18-19 |
| `:7783` | `IL` 21 refused rows; `XL` 26 |
| `:7808`, `:7824`, `:7845`, `:8276`, `:8298` | `CL` 25, `IL` 21 interrupted/broken rows |
| `:7903`, `:7912` (now `left`, "milestone 5") | `LL` 5 (`moved`): `step_end_status` comes over with this card |
| `:8180`, `:8235` | `IL` 21 broken rows, `LL` 6; `:8235` row `no-attempt-key` is unbuildable (B2) |
| `:12064` | keeps `left` (the dry run: milestone 5); note gains "`logs` half: `RL` 16" |
| `:12701` | `LL` 10 (`moved`) |

`## Where each name went` gains: `find_subtask`, `select_attempt`, `select_step_attempt`, `step_end_status`,
`logs_payload`, `step_logs_payload`, `read_artifact`'s shaping → `application/logic/logs.py`; `read_artifact`'s reading,
`_read_log_bytes`, `paths.recorded_attempts`/`attempt_path` (for `logs`) → `LocalAttemptFiles`; `LogsSelection` →
`domain/logs_selection.py`; `select_logs`, `logs_for`, `logs_follow_for`, `logs_end_status`, `_follow_logs` →
`LogsService` + `DbLogsReader` (`_project_run` for `logs`) + `attempt_end_status`; `_utf8_complete_length`,
`_logs_hello` → `utf8_complete_length`, `logs_hello`; `WATCH_POLL_SECONDS`, `WATCH_MAX_POLLS`, `_watch_sleep` →
`SleepingPolls`, `POLL_SECONDS`; `_emit_stream_line`, `_silence_stdout`, `_stream_logs`'s stderr line → `stream_line`,
`silence_stdout`, `stream_fail`; `_stream_logs` → the `logs` command's follow branch; `UnknownCardError`,
`UnknownPhaseError`, `UnknownAttemptError` → `domain/errors.py`; `verify_step.STDOUT_LOG`/`STDERR_LOG` →
`store_layout.py`; `logs` (the command) → `unlit/cli/commands/logs.py`. Abbreviations `DL`, `LL`, `RL`, `FL`, `PL`,
`IL`, `TL`, `CL`, `XL` for this card's files. Before finishing, `grep -n 'card 03.2.5.5' docs/project/engine-test-map/`
finds nothing.

### `test_cli_read_only.md`

`:174` → `XL` 26 `unknown-run*`, `RL` 13 (`reshaped`). `:351` keeps `left` (milestone 5 commands); its note's `logs`
part becomes "`logs` half: `RL` 12 `another-projects-run`, `IL` 21 `unknown-run`".

### Findings to write (numbered from 19 in `test_cli.md`; `README.md` indexes them)

1. `logs`' texts name `unlit status`/`unlit runs` and the stderr prefix is `unlit logs:` where `am` named
   `agent-manager` and `am` (design §5). None, by design.
2. A `LogsSelection` with neither an attempt row nor a step folder cannot be built, so `am`'s two `CliError`s for it
   (`cli.py:2954`, `:3145`) are gone with the tests that built one by hand (`:7360`, `:8235` row `no-attempt-key`).
   Flagged for the maintainer.
3. The poll bound is the `Polls` port (`SleepingPolls(max_polls=…)`) instead of the module attributes
   `WATCH_MAX_POLLS`/`_watch_sleep`; `POLL_SECONDS` is still 0.25 (`PL` 20). None, by design.
4. A closed pipe is proved by the lines iterator raising `BrokenPipeError` (`CL` 25), not by the write raising it, since
   no product function may be patched; both reach the same `except`. None, by design.
5. No acceptance test shows a recorded attempt or a stream through the real wiring, because no command writes `runs.db`
   until milestone 5. `XL` proves the wiring on refusal paths; `RL`, `FL`, `IL`, `CL` prove the rest. Story S6's outside
   proof closes it, as it closes Findings 7, 14 and 18.
6. `step_end_status`'s two tests were marked `milestone 5`; the function comes over here, so they are mapped (`LL` 5).

### `README.md`

Update the milestone 2 table's Mapped / Left / Added counts of `test_cli.md` and `test_cli_read_only.md`, and the
findings index, as commit `55237b8` did.

## Out of scope

- `watch` (card 03.2.5.6) beyond the helpers it will reuse (`SleepingPolls`, `stream_line`, `silence_stdout`,
  `stream_fail`); `backup` (03.2.5.7); the `watch` halves of shared map rows; the write commands, the verify step that
  writes `<phase>.N` folders, and `orchestrate` (milestones 4-5); the outside proof (story S6).
- Any change to `status`', `runs`' or `events`' behaviour, `engine_show`/`engine_fail`, `RunQueries`, `DbProjects`,
  `LocalRunTree`, or the existing `UnknownRunError` texts.
- `migrate`, `export`, `store/legacy.py`; the profile, `tests/architecture/test_rules.py`, `tests/scenario/`,
  `pyproject.toml`, the `am` checkout.

## Calls flagged for the maintainer

1. **The follow loop is a service generator** (`LogsService`), not logic: each round calls three ports.
2. **`LogsFollowing` carries an iterator** and a mid-stream refusal is a `LogsBroken` item, so failures stay results;
   `KeyboardInterrupt` and `BrokenPipeError` pass through to the command.
3. **`Polls` is a `runstore` port**, not a `kernel/` primitive: only `runstore`'s streams poll.
4. **`LogsSelection` cannot be half-empty** (Finding 2).
5. **`UnknownRunError` gains `gone=True`** for the re-lookup text rather than a new error type: the envelope's `type`
   stays `UnknownRunError`, as in `am`.

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green. A port, its adapter and its
first user land together (the dead-code guard refuses a port no application file names).

1. B1-B3: the errors, the constants, `LogsSelection`, `logic/logs.py`; `D` 1, `L` 2-10.
2. B4 adapters with B5-B6 one-shot: the three ports, `DbLogsReader`, `LocalAttemptFiles`, `SleepingPolls`,
   `LogsService.show` and `follow` with the stream, the controller method, the contract, the fakes, `helpers.py`;
   `R` 11-16, `F` 17-19, `P` 20, `I` 21-22. (If this is too large for one reviewer, split one-shot from follow, keeping
   `Polls` and `SleepingPolls` in the follow task.)
3. B7-B9: the terminal helpers, the command, `conftest.py`, `bootstrap/`; `T` 23, `C` 24-25, `X` 26-27.
4. The maps and `README.md`.

If a guard refuses something (an `Iterator` in `contract/`, `CliError` subclasses raised from `logic/`, a `Callable`
default in an adapter), stop and say so; do not move code to escape it.

### Review focus candidates

1. The end status is looked up before each read, and keyed by the followed attempt's own number: bytes written just
   before the status flips are streamed, and an older attempt ends with its own status (`IL` 21 `status-before-read`,
   `followed-*`; `LL` 6).
2. The stream's byte cursor: chunks contiguous in raw bytes, a split character never split, invalid bytes U+FFFD
   without shifting offsets, a cursor past EOF or a truncated file yields nothing and waits, a terminal attempt
   flushes a partial tail then ends (`IL` 21; `LL` 9).
3. Refusal order: `--since-offset` without `--follow` first, then a negative offset before `--repo-dir` is resolved,
   then the selection, then a missing stdout path — each one envelope at exit 3 with no stream line (`IL` 21; `XL` 26).
4. Nothing is written or created on any path — no `runs/<id>` folder for an unknown run, no `runs/` for a deterministic
   phase, no stdout file while waiting, no lease (`RL` 13, 16; `FL` 17-19; `XL` 26).
5. After the hello, a refusal is one stderr line `unlit logs: …` at exit 3; Ctrl-C and a closed pipe are exit 0 with
   nothing on stderr; `--pretty` changes no stream byte (`CL` 25; `TL` 23).

---

# 03.2.5.5 runstore: the `logs` command Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am logs` over as `unlit logs RUN_ID CARD [--phase] [--attempt] [--follow] [--since-offset BYTES] [--repo-dir] [--pretty]`, one-shot and streaming, with `am`'s output, texts (speaking as `unlit`) and exit codes.

**Architecture:** The fourth `runstore` use case. Pure rules in `application/logic/logs.py` walk the run tree as a `model_dump()` mapping and build a `LogsSelection` (domain value). `LogsService` selects through three ports (`LogsReader` → `DbLogsReader`, `AttemptFiles` → `LocalAttemptFiles`, `Polls` → `SleepingPolls`), reads the artifacts for the one-shot, and for `--follow` returns a hello line plus a lazy generator that re-looks the end status up before every read. `RunstoreController.logs` turns refusals into `LogsRefused`, and a refusal raised mid-stream into one trailing `LogsBroken` item. The `logs` command prints envelopes with `engine_show`/`engine_fail` and stream lines with new `stream_line`/`stream_fail`/`silence_stdout` helpers in `unlit/cli/terminal.py`.

**Tech Stack:** Python 3.13, typer, SQLite (`sqlite3` via `RunsDatabase`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/03-2-5-5-runstore-the-d47a4cd8.md` (it is prepended above; read it first).

## Global Constraints

- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- The engine speaks as `unlit`: `agent-manager status`/`runs` in a message → `unlit status`/`runs`; the stderr prefix `am logs:` → `unlit logs:`; no other word changes.
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen; the `logs` hello keeps `schema` 1.
- Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller.
- The `Run` records belong to `runs`: `runstore`'s logic, ports and domain see a run as its `model_dump()` tree.
- Code that reads a file or sleeps is not pure: it goes behind a port with an adapter.
- No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test loosened.
- Tests: no private names imported from product code; no monkeypatching of a product module; nothing skipped or xfailed; no wall-clock assertion (polls are counted through an injected port); rows of one shape are one parametrized test with `pytest.param(..., id=...)`.
- `pydantic` only where the profile allows (`domain/`); `pygents`, `grafo` unused.
- `tests/scenario/`, the profile, `tests/architecture/test_rules.py`, `pyproject.toml` and the `am` checkout are never edited.
- Run `uv run xarch where <path>` before creating each file. If `xarch check` refuses a placement (an `Iterator` in `contract/`, `CliError` subclasses raised from `logic/`, a `Callable` default in an adapter), stop and report it; do not move code to escape it.
- Never `cd` out of the worktree; never use `pkill`/`killall`; wrap long runs in `timeout` (for example `timeout 600 uv run pytest -q`).

## Review Focus

1. **The end status is looked up before each read, keyed by the followed attempt's own `n`.** Bytes appended just before the status flips are still streamed; an older attempt ends with its own status. Pinned in Task 3 by `IL::test_logs_follows` rows `status-before-read`, `followed-older-attempt`, `followed-latest-attempt`, and in Task 1 by `LL::test_attempt_end_status` row `keyed-by-n-not-latest`.
2. **The byte cursor.** Chunks contiguous in raw bytes; a split character never split; invalid bytes U+FFFD without shifting offsets; a cursor past EOF or a truncated file yields nothing and waits; a terminal attempt flushes a partial tail then ends. Pinned in Task 3 by `IL::test_logs_follows` rows `multibyte-not-split`, `invalid-bytes-keep-offsets`, `since-offset-beyond-end-waits`, `truncated-emits-nothing-new`, `terminal-flushes-partial-utf8`, and Task 1's `LL::test_utf8_complete_length`.
3. **Refusal order.** `--since-offset` without `--follow` first (no folder, no read), then a negative offset before `--repo-dir` is resolved, then the selection, then a missing stdout path: one envelope at exit 3, no stream line. Pinned in Task 2 by rows `since-offset-without-follow-0`/`-negative` (reader and folders raise if asked), Task 3 by `follow-since-offset-negative`, `follow-no-stdout-path`, and Task 4 by `XL::test_logs`.
4. **Nothing is written or created on any path**: no `runs/<id>` for an unknown run, no `runs/` for a deterministic phase, no stdout file while waiting, no lease. Pinned in Task 2 by `RL::test_with_no_database_nothing_is_created`, `RL::test_reading_writes_nothing`, every `FL` test's "nothing created" assertion, and Task 4's `XL::test_logs` data-folder snapshot.
5. **After the hello, a refusal is one stderr line `unlit logs: …` at exit 3; Ctrl-C and a closed pipe are exit 0 with nothing on stderr; `--pretty` changes no stream byte.** Pinned in Task 4 by `CL::test_logs_streams` and `TL::test_stream_fail`.

---

## File Structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/errors.py` (modify) | 1 | `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError`; `UnknownRunError(..., gone=True)` |
| `unlit/modules/runstore/domain/store_layout.py` (modify) | 1 | `STDOUT_LOG`, `STDERR_LOG` |
| `unlit/modules/runstore/domain/logs_selection.py` (create) | 1 | `LogsSelection` value |
| `unlit/modules/runstore/application/logic/logs.py` (create) | 1 | the pure rules of B3, plus `artifact_paths` |
| `tests/modules/runstore/domain/test_errors.py` (modify) | 1 | `DL` |
| `tests/modules/runstore/application/logic/test_logs.py` (create) | 1 | `LL` |
| `unlit/modules/runstore/application/ports/logs_reader.py` (create) | 2 | `LogsReader` |
| `unlit/modules/runstore/application/ports/attempt_files.py` (create) | 2 | `AttemptFiles` |
| `unlit/modules/runstore/adapters/db_logs_reader.py` (create) | 2 | `DbLogsReader` |
| `unlit/modules/runstore/adapters/local_attempt_files.py` (create) | 2 | `LocalAttemptFiles` |
| `unlit/modules/runstore/application/services/repo_read_service.py` (modify) | 2 | `RepoFolderService`: the folder check `_root`, lifted out of `RepoReadService` so `LogsService` shares it (the `no-duplicates` guard refuses a copy) |
| `unlit/modules/runstore/application/services/logs_service.py` (create, Task 3 extends) | 2, 3 | `LogsService` |
| `unlit/modules/runstore/application/controller.py` (modify) | 2, 3 | `RunstoreController.logs` |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (modify) | 2, 3 | `ShowLogs`, `LogsShown`, `LogsRefused`, `LogsResult`; then `LogsFollowing`, `LogsBroken` |
| `tests/fakes/fake_logs_reader.py`, `fake_attempt_files.py` (create) | 2 | fakes |
| `tests/fakes/fake_polls.py` (create) | 3 | fake |
| `tests/modules/runstore/application/helpers.py` (modify) | 2, 3 | `controller(...)` gains `logs_reader=`, `attempt_files=`, then `polls=` |
| `tests/modules/runstore/adapters/test_db_logs_reader.py` (create) | 2 | `RL` |
| `tests/modules/runstore/adapters/test_local_attempt_files.py` (create) | 2 | `FL` |
| `tests/modules/runstore/application/test_logs.py` (create, Task 3 extends) | 2, 3 | `IL` |
| `unlit/modules/runstore/application/ports/polls.py` (create) | 3 | `Polls` |
| `unlit/infra/sleeper.py` (create) | 3 | `sleep`: the one `time.sleep` call (an `adapters/` file must import from `infra/`, `contract/` or an outside package) |
| `unlit/modules/runstore/adapters/sleeping_polls.py` (create) | 3 | `SleepingPolls`, `POLL_SECONDS` |
| `tests/modules/runstore/adapters/test_sleeping_polls.py` (create) | 3 | `PL` |
| `unlit/bootstrap/app.py` (modify) | 2, 3, 4 | wiring |
| `unlit/cli/terminal.py` (modify) | 4 | `stream_line`, `silence_stdout`, `stream_fail` |
| `unlit/cli/commands/logs.py` (create) | 4 | the command |
| `tests/cli/conftest.py` (modify) | 4 | registers `logs` |
| `tests/cli/test_terminal.py` (modify) | 4 | `TL` |
| `tests/cli/commands/test_logs.py` (create) | 4 | `CL` |
| `tests/acceptance/test_logs.py` (create) | 4 | `XL` |
| `docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`, `README.md` (modify) | 5 | the maps |

Abbreviations used below (also written into the map): `DL` `tests/modules/runstore/domain/test_errors.py`; `LL` `tests/modules/runstore/application/logic/test_logs.py`; `RL` `tests/modules/runstore/adapters/test_db_logs_reader.py`; `FL` `tests/modules/runstore/adapters/test_local_attempt_files.py`; `PL` `tests/modules/runstore/adapters/test_sleeping_polls.py`; `IL` `tests/modules/runstore/application/test_logs.py`; `TL` `tests/cli/test_terminal.py`; `CL` `tests/cli/commands/test_logs.py`; `XL` `tests/acceptance/test_logs.py`.

---

### Task 1: The errors, the log names, `LogsSelection` and the pure rules (B1-B3)

**Files:**
- Modify: `unlit/modules/runstore/domain/errors.py` (class `UnknownRunError`; append three classes after `CliError`)
- Modify: `unlit/modules/runstore/domain/store_layout.py` (two constants after the imports)
- Create: `unlit/modules/runstore/domain/logs_selection.py`
- Create: `unlit/modules/runstore/application/logic/logs.py`
- Modify: `tests/modules/runstore/domain/test_errors.py`
- Create: `tests/modules/runstore/application/logic/test_logs.py`

**Interfaces:**
- Consumes: `CliError`, `UnknownRunError` (existing, `domain/errors.py`).
- Produces:
  - `UnknownCardError(CliError)`, `UnknownPhaseError(CliError)`, `UnknownAttemptError(CliError)` — each `(message: str)`.
  - `UnknownRunError(run_id: str | None, root: Path | None, *, cursor: bool = False, gone: bool = False)`.
  - `STDOUT_LOG = "stdout.log"`, `STDERR_LOG = "stderr.log"` in `domain/store_layout.py`.
  - `LogsSelection(run_id: str, story_id: str, card: str, phase: str, deterministic: bool, attempt: int, status: str | None, exit_code: int | None, prompt_path: Path | None, result_path: Path | None, stdout_path: Path | None, stderr_path: Path | None)` (frozen dataclass).
  - In `application/logic/logs.py`, with `Node = Mapping[str, Any]`:
    - `find_subtask(tree: Node, card: str) -> tuple[Node, Node] | None`
    - `select_attempt(subtask: Node, phase: str | None, attempt: int | None) -> tuple[Node, Node]`
    - `select_step_attempt(subtask: Node, phase: Node, recorded: Sequence[int], attempt: int | None) -> int`
    - `agent_selection(run_id: str, story: Node, subtask: Node, phase: Node, attempt: Node) -> LogsSelection`
    - `step_selection(run_id: str, story: Node, subtask: Node, phase: Node, n: int, folder: Path) -> LogsSelection`
    - `step_end_status(subtask: Node, phase: Node, n: int, recorded: Sequence[int]) -> str | None`
    - `attempt_end_status(phase: Node, card: str, n: int) -> str | None`
    - `artifact_paths(selection: LogsSelection) -> dict[str, Path | None]` (keys `prompt`, `result`, `stdout`, `stderr`, in that order)
    - `logs_payload(selection: LogsSelection, texts: Mapping[str, str | None]) -> dict[str, object]` (`texts` keyed by artifact name)
    - `utf8_complete_length(data: bytes) -> int`
    - `logs_hello(path: Path, offset: int) -> dict[str, object]`
    - `log_chunk(offset: int, data: bytes) -> dict[str, object]`

- [ ] **Step 1: Check the placements**

Run:
```bash
uv run xarch where unlit/modules/runstore/domain/logs_selection.py
uv run xarch where unlit/modules/runstore/application/logic/logs.py
uv run xarch where tests/modules/runstore/application/logic/test_logs.py
```
Expected: `domain/` in module `runstore` (unit); `application/logic/` in module `runstore` (unit, may import its own `domain/` and `kernel/`). If either says otherwise, stop and report.

- [ ] **Step 2: Write the failing error test**

In `tests/modules/runstore/domain/test_errors.py`, extend the import block to:

```python
from unlit.modules.runstore.domain.errors import (
    ClaimHeldError,
    CliError,
    CorruptJournalError,
    JournalError,
    LeaseHeldError,
    LeaseLostError,
    MissingJournalError,
    ProjectionDivergedError,
    RepoDirError,
    StoreBusyError,
    StoreSchemaError,
    UnknownAttemptError,
    UnknownCardError,
    UnknownPhaseError,
    UnknownRunError,
)
```

and append at the end of the file:

```python
@pytest.mark.parametrize("error, kind, message", [
    pytest.param(UnknownCardError("card 'c' is not in run 'r'"), "UnknownCardError", "card 'c' is not in run 'r'", id="card"),
    pytest.param(UnknownPhaseError("card 'c' has no phase 'p'"), "UnknownPhaseError", "card 'c' has no phase 'p'", id="phase"),
    pytest.param(
        UnknownAttemptError("phase 'p' of card 'c' has no attempt 7"), "UnknownAttemptError", "phase 'p' of card 'c' has no attempt 7",
        id="attempt",
    ),
    pytest.param(
        UnknownRunError("run-a", Path("/w/repo"), gone=True), "UnknownRunError",
        "run 'run-a' is not in the projection for /w/repo any more", id="run-gone",
    ),
    pytest.param(
        UnknownRunError("run-a", None, gone=True), "UnknownRunError",
        "run 'run-a' is not in the projection (`unlit runs --all-projects` lists the ones that are)", id="gone-without-a-root",
    ),
])
def test_the_logs_errors(error, kind, message):
    refused = isinstance(error, CliError) if kind != "UnknownRunError" else isinstance(error, RuntimeError)
    assert (type(error).__name__, str(error), refused) == (kind, message, True)
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/domain/test_errors.py -q`
Expected: collection error, `ImportError: cannot import name 'UnknownAttemptError'`.

- [ ] **Step 4: Implement the errors**

In `unlit/modules/runstore/domain/errors.py`, replace the whole `UnknownRunError` class with:

```python
class UnknownRunError(RuntimeError):
    """A run the projection does not hold was asked for.

    `run_id` `None` means the most recent run of `root`'s project was asked for and it has none. `root` is the resolved
    repository folder the lookup was scoped to, or `None` for a lookup by id across every project. With `cursor`,
    `run_id` is a `--before` value that is neither a run id nor an ISO 8601 timestamp, whatever `root` is. With `gone`
    and a `root`, the run was found earlier and is not found any more. The message says which.
    """

    def __init__(self, run_id: str | None, root: Path | None, *, cursor: bool = False, gone: bool = False) -> None:
        if cursor:
            message = (
                f"--before {run_id!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous"
                " page)"
            )
        elif run_id is None:
            message = (
                f"no run has been recorded for {root}, so there is no most recent run to report on; pass a run id or start"
                " one with `run --card`"
            )
        elif root is None:
            message = f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)"
        elif gone:
            message = f"run {run_id!r} is not in the projection for {root} any more"
        else:
            message = f"run {run_id!r} is not in the projection for {root} (`unlit runs` lists the ones that are)"
        super().__init__(message)
        self.run_id = run_id
        self.root = root
```

and append at the end of the file (after `CliError`):

```python


class UnknownCardError(CliError):
    """The run holds no subtask with that card id. The message names the card and the run."""


class UnknownPhaseError(CliError):
    """The card has no phase of that name. The message names the phases it has."""


class UnknownAttemptError(CliError):
    """The selected phase has no such attempt, or none at all. The message says which."""
```

- [ ] **Step 5: Run the error test**

Run: `uv run pytest tests/modules/runstore/domain/test_errors.py -q`
Expected: all pass.

- [ ] **Step 6: Write the failing logic test**

Create `tests/modules/runstore/application/logic/test_logs.py`:

```python
import dataclasses
import json
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.logs import (
    agent_selection,
    artifact_paths,
    attempt_end_status,
    find_subtask,
    log_chunk,
    logs_hello,
    logs_payload,
    select_attempt,
    select_step_attempt,
    step_end_status,
    step_selection,
    utf8_complete_length,
)
from unlit.modules.runstore.domain.errors import UnknownAttemptError, UnknownPhaseError
from unlit.modules.runstore.domain.logs_selection import LogsSelection

EXIT_CODES = {"ok": 0, "started": None}


def _attempt(n: int, status: str = "ok", *, stdout: bool = True) -> dict[str, object]:
    folder = Path(f"/a/{n}")
    return {
        "n": n, "status": status, "exit_code": EXIT_CODES.get(status, 1), "prompt_path": folder / "prompt.txt",
        "result_path": folder / "result.json", "stdout_path": folder / "stdout.log" if stdout else None,
    }


def _phase(name: str, *attempts: dict[str, object], status: str = "done", kind: str = "agent") -> dict[str, object]:
    return {"name": name, "kind": kind, "status": status, "attempts": list(attempts)}


def _subtask(card_id: str, *phases: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "phases": list(phases)}


def _story(card_id: str, *subtasks: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "subtasks": list(subtasks)}


SHUFFLED = _subtask(
    "card-1", _phase("spec", _attempt(1)), _phase("implement", _attempt(1), _attempt(3), _attempt(2)), _phase("review"),
)
LINEAR = _subtask("card-1", _phase("spec", _attempt(1)), _phase("implement", _attempt(1), _attempt(2)), _phase("review"))
VERIFY = _phase("verify", status="started", kind="deterministic")
STORY = _story("story-1")
STEP_FOLDER = Path("/d/runs/run-a/card-1/verify.2")

TREE = {"stories": [
    _story("story-a", _subtask("card-0"), _subtask("card-x")),
    _story("story-b", _subtask("card-1")),
    _story("story-c", _subtask("card-1", _phase("spec"))),
]}


@pytest.mark.parametrize("card, expected", [
    pytest.param("card-x", (TREE["stories"][0], TREE["stories"][0]["subtasks"][1]), id="owning-story"),
    pytest.param("card-1", (TREE["stories"][1], TREE["stories"][1]["subtasks"][0]), id="first-match"),
    pytest.param("card-9", None, id="absent"),
])
def test_find_subtask(card, expected):
    assert find_subtask(TREE, card) == expected


def _chosen(subtask, phase, attempt):
    try:
        chosen_phase, chosen_attempt = select_attempt(subtask, phase, attempt)
    except (UnknownAttemptError, UnknownPhaseError) as error:
        return type(error).__name__, str(error)
    return chosen_phase["name"], chosen_attempt["n"]


@pytest.mark.parametrize("subtask, phase, attempt, expected", [
    pytest.param(LINEAR, None, None, ("implement", 2), id="latest-of-last-phase-with-attempts"),
    pytest.param(SHUFFLED, "implement", None, ("implement", 3), id="highest-n-not-last-in-list"),
    pytest.param(SHUFFLED, "spec", 1, ("spec", 1), id="phase-and-attempt"),
    pytest.param(
        _subtask("card-1", _phase("review")), None, None,
        ("UnknownAttemptError", "no attempt has been recorded for card 'card-1' yet (`unlit status` shows which phases exist)"),
        id="no-attempt-at-all",
    ),
    pytest.param(
        SHUFFLED, "deploy", None,
        ("UnknownPhaseError", "card 'card-1' has no phase 'deploy'; recorded phases: spec, implement, review"), id="unknown-phase",
    ),
    pytest.param(
        _subtask("card-1"), "deploy", None, ("UnknownPhaseError", "card 'card-1' has no phase 'deploy'; recorded phases: none"),
        id="unknown-phase-no-phases",
    ),
    pytest.param(
        SHUFFLED, "review", None, ("UnknownAttemptError", "phase 'review' of card 'card-1' has no recorded attempt yet"),
        id="phase-without-attempts",
    ),
    pytest.param(
        SHUFFLED, "implement", 7,
        ("UnknownAttemptError", "phase 'implement' of card 'card-1' has no attempt 7; recorded attempts: 1, 3, 2"),
        id="unknown-attempt",
    ),
    pytest.param(
        SHUFFLED, "review", 1, ("UnknownAttemptError", "phase 'review' of card 'card-1' has no attempt 1; recorded attempts: none"),
        id="unknown-attempt-none-recorded",
    ),
])
def test_select_attempt(subtask, phase, attempt, expected):
    assert _chosen(subtask, phase, attempt) == expected


def _step(recorded, attempt):
    try:
        return select_step_attempt(LINEAR, VERIFY, recorded, attempt)
    except UnknownAttemptError as error:
        return str(error)


@pytest.mark.parametrize("recorded, attempt, expected", [
    pytest.param([1, 2, 3], None, 3, id="highest"),
    pytest.param([1, 2, 3], 2, 2, id="given"),
    pytest.param([], None, "phase 'verify' of card 'card-1' has no recorded attempt yet", id="none-recorded"),
    pytest.param([1, 2], 7, "phase 'verify' of card 'card-1' has no attempt 7; recorded attempts: 1, 2", id="not-recorded-7"),
    pytest.param([1, 2], 0, "phase 'verify' of card 'card-1' has no attempt 0; recorded attempts: 1, 2", id="not-recorded-0"),
    pytest.param([], 1, "phase 'verify' of card 'card-1' has no attempt 1; recorded attempts: none", id="numbered-none"),
])
def test_select_step_attempt(recorded, attempt, expected):
    assert _step(recorded, attempt) == expected


@pytest.mark.parametrize("status, recorded, n, expected", [
    pytest.param("done", [1, 2], 2, "ok", id="latest-done"),
    pytest.param("failed", [1, 2], 2, "gate_failed", id="latest-failed"),
    pytest.param("escalated", [1], 1, "gate_failed", id="latest-escalated"),
    pytest.param("stopped", [1], 1, "gate_failed", id="latest-stopped"),
    pytest.param("cancelled", [1], 1, "gate_failed", id="latest-cancelled"),
    pytest.param("started", [1, 2], 1, "gate_failed", id="superseded-while-started"),
    pytest.param("done", [1, 2], 1, "gate_failed", id="superseded-while-done"),
    pytest.param("pending", [1], 1, None, id="latest-pending"),
    pytest.param("started", [1], 1, None, id="latest-started"),
])
def test_step_end_status(status, recorded, n, expected):
    assert step_end_status(LINEAR, _phase("verify", status=status, kind="deterministic"), n, recorded) == expected


@pytest.mark.parametrize("n, recorded, message", [
    pytest.param(3, [1, 2], "phase 'verify' of card 'card-1' has no attempt 3 any more; recorded attempts: 1, 2", id="past-the-last"),
    pytest.param(1, [], "phase 'verify' of card 'card-1' has no attempt 1 any more; recorded attempts: none", id="none-left"),
])
def test_step_end_status_refuses_an_attempt_no_longer_on_disk(n, recorded, message):
    with pytest.raises(UnknownAttemptError) as caught:
        step_end_status(LINEAR, _phase("verify", status="done", kind="deterministic"), n, recorded)
    assert str(caught.value) == message


def _ended(phase, n):
    try:
        return attempt_end_status(phase, "card-1", n)
    except UnknownAttemptError as error:
        return str(error)


@pytest.mark.parametrize("phase, n, expected", [
    pytest.param(_phase("implement", _attempt(1, "started")), 1, None, id="started-is-none"),
    pytest.param(_phase("implement", _attempt(1, "ok")), 1, "ok", id="ok"),
    pytest.param(_phase("implement", _attempt(1, "schema_invalid")), 1, "schema_invalid", id="schema_invalid"),
    pytest.param(_phase("implement", _attempt(1, "gate_failed")), 1, "gate_failed", id="gate_failed"),
    pytest.param(_phase("implement", _attempt(1, "harness_error")), 1, "harness_error", id="harness_error"),
    pytest.param(
        _phase("implement", _attempt(1, "gate_failed"), _attempt(2, "started")), 1, "gate_failed", id="keyed-by-n-not-latest",
    ),
    pytest.param(
        _phase("implement", _attempt(1, "ok")), 2, "phase 'implement' of card 'card-1' has no attempt 2 any more", id="gone",
    ),
])
def test_attempt_end_status(phase, n, expected):
    assert _ended(phase, n) == expected


AGENT_ATTEMPT = _attempt(2, "gate_failed")
AGENT = agent_selection("run-a", STORY, LINEAR, _phase("implement", AGENT_ATTEMPT), AGENT_ATTEMPT)
STEP = step_selection("run-a", STORY, LINEAR, VERIFY, 2, STEP_FOLDER)


def test_a_selection():
    assert AGENT == LogsSelection(
        run_id="run-a", story_id="story-1", card="card-1", phase="implement", deterministic=False, attempt=2,
        status="gate_failed", exit_code=1, prompt_path=Path("/a/2/prompt.txt"), result_path=Path("/a/2/result.json"),
        stdout_path=Path("/a/2/stdout.log"), stderr_path=None,
    )
    assert STEP == LogsSelection(
        run_id="run-a", story_id="story-1", card="card-1", phase="verify", deterministic=True, attempt=2, status=None,
        exit_code=None, prompt_path=None, result_path=None, stdout_path=STEP_FOLDER / "stdout.log",
        stderr_path=STEP_FOLDER / "stderr.log",
    )
    assert (AGENT.stdout_path, STEP.stdout_path) == (Path("/a/2/stdout.log"), STEP_FOLDER / "stdout.log")


def test_artifact_paths():
    assert list(artifact_paths(STEP).items()) == [
        ("prompt", None), ("result", None), ("stdout", STEP_FOLDER / "stdout.log"), ("stderr", STEP_FOLDER / "stderr.log"),
    ]


def _artifact(path: Path | None, text: str | None) -> dict[str, object]:
    return {"path": path, "present": text is not None, "text": text}


def _payload(selection: LogsSelection, **artifacts: dict[str, object]) -> dict[str, object]:
    return {
        "run_id": "run-a", "story_id": "story-1", "card": "card-1", "phase": selection.phase, "attempt": 2,
        "status": selection.status, "exit_code": selection.exit_code, "artifacts": artifacts,
    }


@pytest.mark.parametrize("selection, texts, expected", [
    pytest.param(
        AGENT, {"prompt": "p", "result": "r", "stdout": "o"},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(Path("/a/2/result.json"), "r"),
            stdout=_artifact(Path("/a/2/stdout.log"), "o"), stderr=_artifact(None, None),
        ),
        id="agent",
    ),
    pytest.param(
        AGENT, {"prompt": "p", "result": "r", "stdout": None},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(Path("/a/2/result.json"), "r"),
            stdout=_artifact(Path("/a/2/stdout.log"), None), stderr=_artifact(None, None),
        ),
        id="agent-stdout-absent",
    ),
    pytest.param(
        dataclasses.replace(AGENT, result_path=None), {"prompt": "p", "result": "never read", "stdout": "o"},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(None, None),
            stdout=_artifact(Path("/a/2/stdout.log"), "o"), stderr=_artifact(None, None),
        ),
        id="null-path-is-absent",
    ),
    pytest.param(
        AGENT, {"prompt": "p", "result": "r", "stdout": ""},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(Path("/a/2/result.json"), "r"),
            stdout=_artifact(Path("/a/2/stdout.log"), ""), stderr=_artifact(None, None),
        ),
        id="empty-text-is-present",
    ),
    pytest.param(
        STEP, {"stdout": "s", "stderr": "e"},
        _payload(
            STEP, prompt=_artifact(None, None), result=_artifact(None, None),
            stdout=_artifact(STEP_FOLDER / "stdout.log", "s"), stderr=_artifact(STEP_FOLDER / "stderr.log", "e"),
        ),
        id="step",
    ),
    pytest.param(
        STEP, {"stdout": "s"},
        _payload(
            STEP, prompt=_artifact(None, None), result=_artifact(None, None),
            stdout=_artifact(STEP_FOLDER / "stdout.log", "s"), stderr=_artifact(STEP_FOLDER / "stderr.log", None),
        ),
        id="step-stderr-absent",
    ),
])
def test_logs_payload(selection, texts, expected):
    assert logs_payload(selection, texts) == expected


def test_the_logs_payload_survives_the_engine_text():
    payload = logs_payload(AGENT, {"prompt": "line one\nline two\n", "result": "{not json", "stdout": None})
    printed = json.loads(json.dumps(payload, default=str))
    assert printed["artifacts"] == {
        "prompt": {"path": "/a/2/prompt.txt", "present": True, "text": "line one\nline two\n"},
        "result": {"path": "/a/2/result.json", "present": True, "text": "{not json"},
        "stdout": {"path": "/a/2/stdout.log", "present": False, "text": None},
        "stderr": {"path": None, "present": False, "text": None},
    }


@pytest.mark.parametrize("data, expected", [
    pytest.param(b"", 0, id="empty"),
    pytest.param(b"abc", 3, id="ascii"),
    pytest.param("é".encode(), 2, id="whole-two-byte"),
    pytest.param("é".encode()[:1], 0, id="lead-only"),
    pytest.param(b"caf\xc3", 3, id="trailing-lead"),
    pytest.param(b"x" + "€".encode()[:2], 1, id="three-byte-cut"),
    pytest.param(b"x" + "€".encode(), 4, id="three-byte-whole"),
    pytest.param(b"ab" + "😀".encode()[:3], 2, id="four-byte-cut"),
    pytest.param(b"ab" + "😀".encode(), 6, id="four-byte-whole"),
    pytest.param(b"ok\xff", 3, id="invalid-ff"),
    pytest.param(b"ok\xc0", 3, id="invalid-c0"),
    pytest.param(b"\x80\x80\x80\x80", 4, id="stray-continuations"),
    pytest.param(b"ok\x80", 3, id="one-stray-continuation"),
])
def test_utf8_complete_length(data, expected):
    assert utf8_complete_length(data) == expected


def test_logs_hello_stays_schema_1():
    assert logs_hello(Path("/x/stdout.log"), 7) == {"event": "logs", "schema": 1, "path": "/x/stdout.log", "offset": 7}


@pytest.mark.parametrize("offset, data, expected", [
    pytest.param(3, b"caf", {"offset": 3, "text": "caf"}, id="plain"),
    pytest.param(40, b"ok\xff\n", {"offset": 40, "text": "ok�\n"}, id="replaced-offset-kept"),
])
def test_log_chunk(offset, data, expected):
    assert log_chunk(offset, data) == expected
```

- [ ] **Step 7: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/application/logic/test_logs.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.logic.logs'`.

- [ ] **Step 8: Add the log names**

In `unlit/modules/runstore/domain/store_layout.py`, after the import lines and before `@dataclass(frozen=True)`, insert:

```python
STDOUT_LOG = "stdout.log"
"""A deterministic attempt's captured stdout, in its `<phase>.N` folder."""

STDERR_LOG = "stderr.log"
"""A deterministic attempt's captured stderr, in its `<phase>.N` folder."""

```

- [ ] **Step 9: Create `LogsSelection`**

Create `unlit/modules/runstore/domain/logs_selection.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LogsSelection:
    """The attempt `logs` reports on, and the file `--follow` reads: `stdout_path`.

    An agent attempt (`deterministic` false) carries its row's `n` as `attempt`, its `status`, `exit_code` and three
    paths, and no `stderr_path` (the launcher merges stderr into stdout). A deterministic attempt carries its `<phase>.N`
    number as `attempt`, no `status`, `exit_code`, `prompt_path` or `result_path`, and its folder's `stdout.log` and
    `stderr.log`.
    """

    run_id: str
    story_id: str
    card: str
    phase: str
    deterministic: bool
    attempt: int
    status: str | None
    exit_code: int | None
    prompt_path: Path | None
    result_path: Path | None
    stdout_path: Path | None
    stderr_path: Path | None
```

- [ ] **Step 10: Create the rules**

Create `unlit/modules/runstore/application/logic/logs.py`:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runstore.domain.errors import UnknownAttemptError, UnknownPhaseError
from unlit.modules.runstore.domain.logs_selection import LogsSelection
from unlit.modules.runstore.domain.store_layout import STDERR_LOG, STDOUT_LOG

Node = Mapping[str, Any]
"""A run, story, subtask, phase or attempt of a run's `model_dump()` tree."""


def find_subtask(tree: Node, card: str) -> tuple[Node, Node] | None:
    """The first subtask whose `card_id` is `card`, in tree order (stories, then their subtasks), with its story; `None`
    when no subtask has it."""
    for story in tree["stories"]:
        for subtask in story["subtasks"]:
            if subtask["card_id"] == card:
                return story, subtask
    return None


def _numbers(recorded: Sequence[int]) -> str:
    return ", ".join(str(n) for n in recorded) or "none"


def _no_attempt_yet(phase: Node, card: str) -> UnknownAttemptError:
    return UnknownAttemptError(f"phase {phase['name']!r} of card {card!r} has no recorded attempt yet")


def _no_such_attempt(phase: Node, card: str, attempt: int, recorded: Sequence[int]) -> UnknownAttemptError:
    return UnknownAttemptError(
        f"phase {phase['name']!r} of card {card!r} has no attempt {attempt}; recorded attempts: {_numbers(recorded)}"
    )


def select_attempt(subtask: Node, phase: str | None, attempt: int | None) -> tuple[Node, Node]:
    """The phase and attempt `logs` reports on for an agent phase.

    With no `phase`, the last phase in order that has attempts, else `UnknownAttemptError`; with one, the first phase of
    that name, else `UnknownPhaseError` naming the phases there are. With no `attempt`, the attempt with the highest
    `n` (not the last in the list), else `UnknownAttemptError`; with one, the attempt of that `n`, else
    `UnknownAttemptError` naming the attempts there are, in list order.
    """
    card = subtask["card_id"]
    if phase is None:
        chosen = next((item for item in reversed(subtask["phases"]) if item["attempts"]), None)
        if chosen is None:
            raise UnknownAttemptError(f"no attempt has been recorded for card {card!r} yet (`unlit status` shows which phases exist)")
    else:
        chosen = next((item for item in subtask["phases"] if item["name"] == phase), None)
        if chosen is None:
            names = ", ".join(item["name"] for item in subtask["phases"]) or "none"
            raise UnknownPhaseError(f"card {card!r} has no phase {phase!r}; recorded phases: {names}")
    if attempt is None:
        if not chosen["attempts"]:
            raise _no_attempt_yet(chosen, card)
        return chosen, max(chosen["attempts"], key=lambda item: item["n"])
    for candidate in chosen["attempts"]:
        if candidate["n"] == attempt:
            return chosen, candidate
    raise _no_such_attempt(chosen, card, attempt, [item["n"] for item in chosen["attempts"]])


def select_step_attempt(subtask: Node, phase: Node, recorded: Sequence[int], attempt: int | None) -> int:
    """The `<phase>.N` number `logs` reports on for a deterministic phase whose attempts on disk are `recorded`: the
    highest with no `attempt`, else `attempt` when recorded; `UnknownAttemptError` otherwise, worded as
    `select_attempt`'s."""
    card = subtask["card_id"]
    if attempt is None:
        if not recorded:
            raise _no_attempt_yet(phase, card)
        return max(recorded)
    if attempt in recorded:
        return attempt
    raise _no_such_attempt(phase, card, attempt, recorded)


def agent_selection(run_id: str, story: Node, subtask: Node, phase: Node, attempt: Node) -> LogsSelection:
    """The selection of an agent phase's attempt row: its `n`, `status`, `exit_code` and three paths; no stderr path."""
    return LogsSelection(
        run_id=run_id,
        story_id=story["card_id"],
        card=subtask["card_id"],
        phase=phase["name"],
        deterministic=False,
        attempt=attempt["n"],
        status=attempt["status"],
        exit_code=attempt["exit_code"],
        prompt_path=attempt["prompt_path"],
        result_path=attempt["result_path"],
        stdout_path=attempt["stdout_path"],
        stderr_path=None,
    )


def step_selection(run_id: str, story: Node, subtask: Node, phase: Node, n: int, folder: Path) -> LogsSelection:
    """The selection of a deterministic phase's attempt `n` in `folder`: no status, exit code, prompt or result; the
    folder's `stdout.log` and `stderr.log`."""
    return LogsSelection(
        run_id=run_id,
        story_id=story["card_id"],
        card=subtask["card_id"],
        phase=phase["name"],
        deterministic=True,
        attempt=n,
        status=None,
        exit_code=None,
        prompt_path=None,
        result_path=None,
        stdout_path=folder / STDOUT_LOG,
        stderr_path=folder / STDERR_LOG,
    )


def step_end_status(subtask: Node, phase: Node, n: int, recorded: Sequence[int]) -> str | None:
    """How deterministic attempt `n` ended, or `None` while it runs: `UnknownAttemptError` when `n` is not in `recorded`;
    `gate_failed` when a higher number is recorded; `None` while the phase is `pending` or `started`; `ok` when it is
    `done`; `gate_failed` for any other status."""
    if n not in recorded:
        raise UnknownAttemptError(
            f"phase {phase['name']!r} of card {subtask['card_id']!r} has no attempt {n} any more;"
            f" recorded attempts: {_numbers(recorded)}"
        )
    if max(recorded) > n:
        return "gate_failed"
    if phase["status"] in ("pending", "started"):
        return None
    return "ok" if phase["status"] == "done" else "gate_failed"


def attempt_end_status(phase: Node, card: str, n: int) -> str | None:
    """How agent attempt `n` of `phase` ended, or `None` while it is `started`; `UnknownAttemptError` when the phase has
    no attempt `n` any more. Keyed by `n`, never by the latest attempt."""
    row = next((item for item in phase["attempts"] if item["n"] == n), None)
    if row is None:
        raise UnknownAttemptError(f"phase {phase['name']!r} of card {card!r} has no attempt {n} any more")
    return None if row["status"] == "started" else row["status"]


def artifact_paths(selection: LogsSelection) -> dict[str, Path | None]:
    """The selection's four artifacts by name, in payload order: `prompt`, `result`, `stdout`, `stderr`."""
    return {
        "prompt": selection.prompt_path,
        "result": selection.result_path,
        "stdout": selection.stdout_path,
        "stderr": selection.stderr_path,
    }


def logs_payload(selection: LogsSelection, texts: Mapping[str, str | None]) -> dict[str, object]:
    """`logs`' payload: what was selected, and each artifact as `{path, present, text}`. `texts` maps an artifact's name
    to the text read for it; a name it lacks, or whose path is `None`, is absent. Paths stay `Path`s; the result is text,
    never parsed."""
    artifacts: dict[str, object] = {}
    for name, path in artifact_paths(selection).items():
        text = None if path is None else texts.get(name)
        artifacts[name] = {"path": path, "present": text is not None, "text": text}
    return {
        "run_id": selection.run_id,
        "story_id": selection.story_id,
        "card": selection.card,
        "phase": selection.phase,
        "attempt": selection.attempt,
        "status": selection.status,
        "exit_code": selection.exit_code,
        "artifacts": artifacts,
    }


def utf8_complete_length(data: bytes) -> int:
    """How many leading bytes of `data` end on a UTF-8 character boundary. Only a trailing sequence whose lead byte is
    valid and whose continuation bytes have not all arrived is held back (at most 3 bytes); a stray continuation byte or
    an invalid lead byte counts as complete."""
    end = len(data)
    for index in range(end - 1, max(end - 4, 0) - 1, -1):
        byte = data[index]
        if byte & 0xC0 == 0x80:
            continue
        if byte < 0x80:
            return end
        if 0xC2 <= byte <= 0xDF:
            needed = 2
        elif 0xE0 <= byte <= 0xEF:
            needed = 3
        elif 0xF0 <= byte <= 0xF4:
            needed = 4
        else:
            return end
        return index if end - index < needed else end
    return end


def logs_hello(path: Path, offset: int) -> dict[str, object]:
    """The first line of `logs --follow`: the followed file and the byte offset it starts at, under `schema` 1."""
    return {"event": "logs", "schema": 1, "path": str(path), "offset": offset}


def log_chunk(offset: int, data: bytes) -> dict[str, object]:
    """One stream line: `data` decoded as UTF-8 with invalid bytes replaced, at the raw byte `offset` it was read from."""
    return {"offset": offset, "text": data.decode("utf-8", errors="replace")}
```

- [ ] **Step 11: Run the logic test**

Run: `uv run pytest tests/modules/runstore/application/logic/test_logs.py tests/modules/runstore/domain -q`
Expected: all pass.

- [ ] **Step 12: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff check` reports formatting-only issues, fix them in place (`uv run ruff check --fix` for import order). If `xarch check --strict` refuses `CliError` subclasses raised from `logic/`, stop and report (spec Hand-off).

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/runstore/domain/errors.py unlit/modules/runstore/domain/store_layout.py \
  unlit/modules/runstore/domain/logs_selection.py unlit/modules/runstore/application/logic/logs.py \
  tests/modules/runstore/domain/test_errors.py tests/modules/runstore/application/logic/test_logs.py
git commit -m "runstore: the logs rules: UnknownCard/Phase/AttemptError, LogsSelection, the selection, end statuses, payload and byte rules (d47a4cd8)"
```

---

### Task 2: The one-shot `logs` use case: two ports, two adapters, `LogsService.show`, the controller, the contract, the wiring (B4 reader/files, B5 select/show, B6.1/3/4, B9 part)

**Files:**
- Create: `unlit/modules/runstore/application/ports/logs_reader.py`
- Create: `unlit/modules/runstore/application/ports/attempt_files.py`
- Create: `unlit/modules/runstore/adapters/db_logs_reader.py`
- Create: `unlit/modules/runstore/adapters/local_attempt_files.py`
- Create: `unlit/modules/runstore/application/services/logs_service.py`
- Modify: `unlit/modules/runstore/application/services/repo_read_service.py` (the folder check moves to a base class `RepoFolderService`)
- Modify: `unlit/modules/runstore/application/controller.py`
- Modify: `unlit/modules/runstore/contract/commands.py`, `contract/results.py`, `contract/__init__.py`
- Modify: `unlit/bootstrap/app.py` (`_runstore`)
- Create: `tests/fakes/fake_logs_reader.py`, `tests/fakes/fake_attempt_files.py`
- Modify: `tests/modules/runstore/application/helpers.py`
- Create: `tests/modules/runstore/adapters/test_db_logs_reader.py`
- Create: `tests/modules/runstore/adapters/test_local_attempt_files.py`
- Create: `tests/modules/runstore/application/test_logs.py`

**Interfaces:**
- Consumes (Task 1): `find_subtask`, `select_attempt`, `select_step_attempt`, `agent_selection`, `step_selection`, `artifact_paths`, `logs_payload`, `LogsSelection`, `UnknownCardError`. Existing: `RepoFolders.locate(path) -> tuple[Path, bool]`, `RepoDirError(given, resolved)`, `UnknownRunError(run_id, root)`, `RunsDatabase.open_db_for_reading()`, `read_snapshot(connection)`, `RunQueries.load_run(run_id, *, connection)`, `RunQueries.run_project_id(run_id, *, connection)`, `DbProjects.lookup(repo_dir, *, connection)`, `LocalRunTree.recorded_attempts(run_id, card, phase) -> list[int]`, `StoreLayout.attempt_path(run_id, card, phase, attempt)`.
- Produces:
  - `LogsReader.run_tree(run_id: str, root: Path) -> dict[str, object] | None`
  - `AttemptFiles.read_text(path: Path) -> str | None`; `.read_bytes(path: Path, offset: int) -> bytes`; `.step_attempts(run_id: str, card: str, phase: str) -> dict[int, Path]`
  - `DbLogsReader(database: RunsDatabase, queries: RunQueries, projects: DbProjects)`
  - `LocalAttemptFiles(tree: LocalRunTree, layout: StoreLayout)`
  - `RepoFolderService[Reader](reader, folders)` (base of `RepoReadService` and `LogsService`; holds `_root`)
  - `LogsService(reader: LogsReader, files: AttemptFiles, folders: RepoFolders)` (a `RepoFolderService[LogsReader]`) with `show(run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> dict[str, object]` (Task 3 adds `polls` and `follow`)
  - `RunstoreController(status, runs, events, logs: LogsService)`; `.logs(cmd: ShowLogs) -> LogsResult`
  - Contract: `ShowLogs(run_id: str, card: str, phase: str | None, attempt: int | None, follow: bool, since_offset: int | None, repo_dir: Path)`; `LogsShown(data: dict[str, object])`; `LogsRefused(kind: str, message: str)`; `LogsResult = LogsShown | LogsRefused` (Task 3 widens it)
  - Fakes: `FakeLogsReader(*trees, raises=None)` (`.trees`, `.raises`, `.calls`); `FakeAttemptFiles(texts=None, logs=None, steps=None, after_read=None)` (`.texts`, `.logs`, `.steps`, `.after_read`, `.reads`)
  - `controller(..., logs_reader: FakeLogsReader | None = None, attempt_files: FakeAttemptFiles | None = None)` in `tests/modules/runstore/application/helpers.py`

- [ ] **Step 1: Check the placements**

Run:
```bash
for p in unlit/modules/runstore/application/ports/logs_reader.py unlit/modules/runstore/application/ports/attempt_files.py \
  unlit/modules/runstore/adapters/db_logs_reader.py unlit/modules/runstore/adapters/local_attempt_files.py \
  unlit/modules/runstore/application/services/logs_service.py tests/fakes/fake_logs_reader.py tests/fakes/fake_attempt_files.py \
  tests/modules/runstore/adapters/test_db_logs_reader.py tests/modules/runstore/adapters/test_local_attempt_files.py \
  tests/modules/runstore/application/test_logs.py; do uv run xarch where $p | head -3; done
```
Expected: ports in `application/ports/`, adapters in `adapters/` (unit tests), service in `application/services/`, fakes are `fake`, `test_logs.py` integration. Stop and report if not.

- [ ] **Step 2: Write the failing `DbLogsReader` test**

Create `tests/modules/runstore/adapters/test_db_logs_reader.py`:

```python
import re
import sqlite3
from collections.abc import Callable
from contextlib import closing, nullcontext
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_logs_reader import DbLogsReader
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

Notes = list[tuple[str, sqlite3.Connection | None, bool]]


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _projects_of(client: SqliteClient) -> DbProjects:
    return DbProjects(client, LocalFiles())


def _reader(
    root: Path,
    *,
    database: RunsDatabase | None = None,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
    projects: Callable[[SqliteClient], DbProjects] = _projects_of,
) -> DbLogsReader:
    """A reader of `root`'s database whose client is never connected; the keywords replace the real collaborators."""
    client = _client(root)
    return DbLogsReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        projects=projects(client),
    )


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


def _record(root: Path, run_id: str, repo: Path) -> None:
    """Record `run_id` of `repo` through the store: the run, story `story-1`, subtask `card-1`, phase `implement` and
    its attempt 1 with its three artifact paths."""
    repo.mkdir(parents=True, exist_ok=True)
    store = _open_store(root, repo, run_id)
    try:
        store.record_run(Run(
            id=run_id, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status="started",
            started_at=NOW, config=RunConfig(),
        ))
        store.record_story(StoryRun(card_id="story-1", title="The CLI", level=0, status="started"))
        store.record_subtask("story-1", SubtaskRun(card_id="card-1", branch="m1/task-card-1", base_branch="main", status="started"))
        store.record_phase("story-1", "card-1", PhaseRun(name="implement", kind="agent", status="started", started_at=NOW))
        store.record_attempt("story-1", "card-1", "implement", Attempt(
            n=1,
            dispatch=Dispatch(
                harness="claude", model="sonnet", role="coder", cwd=repo, prompt_path=repo / "prompt.txt",
                result_path=repo / "result.json",
            ),
            prompt_path=repo / "prompt.txt", result_path=repo / "result.json", stdout_path=repo / "stdout.log",
        ))
    finally:
        store.close()


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _project_id(root: Path, repo: Path) -> int:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (str(repo),)).fetchone()[0]


def _plant_lease_and_claim(root: Path, run_id: str, repo: Path) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (_project_id(root, repo), run_id, NOW.isoformat(), NOW.isoformat()),
    )
    _execute(
        root,
        "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, 't1', ?)",
        (_project_id(root, repo), "card:card-1", run_id, NOW.isoformat()),
    )


def _loaded(root: Path, run_id: str) -> dict[str, object]:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.row_factory = sqlite3.Row
        run = RunQueries(_client(root)).load_run(run_id, connection=connection)
    assert run is not None
    return run.model_dump()


def _tables(root: Path) -> dict[str, list[tuple]]:
    """Every row of every table, each table's rows in one stable order."""
    with closing(sqlite3.connect(_db(root))) as connection:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {name: sorted((tuple(row) for row in connection.execute(f"SELECT * FROM {name}")), key=repr) for name in names}


def _files(root: Path) -> list[Path]:
    """Every path under `root`, but SQLite's `-wal` and `-shm` files, which come and go with connections."""
    return sorted(path for path in root.rglob("*") if not path.name.endswith(("-wal", "-shm")))


def _closed(connection: sqlite3.Connection) -> bool:
    try:
        connection.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def _note(notes: Notes, name: str, connection: sqlite3.Connection | None) -> None:
    notes.append((name, connection, connection is not None and connection.in_transaction))


class _NotedQueries(RunQueries):
    """`RunQueries` noting, for `load_run` and `run_project_id`, its name, its connection and whether a transaction was
    open on it."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store)
        self.notes = notes

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        _note(self.notes, "load_run", connection)
        return super().load_run(run_id, connection=connection)

    def run_project_id(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> int | None:
        _note(self.notes, "run_project_id", connection)
        return super().run_project_id(run_id, connection=connection)


class _NotedProjects(DbProjects):
    """`DbProjects` noting each `lookup` as `_NotedQueries` notes its reads."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store, LocalFiles())
        self.notes = notes

    def lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None:
        _note(self.notes, "lookup", connection)
        return super().lookup(repo_dir, connection=connection)


class _LoadRaises(RunQueries):
    """`RunQueries` whose `load_run` raises."""

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        raise RuntimeError("load_run failed")


class _Watched(RunsDatabase):
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection


def test_a_run_of_this_project_reads_as_its_dumped_tree(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    tree = _reader(tmp_path).run_tree(RUN_A, repo)
    assert tree == _loaded(tmp_path, RUN_A)
    assert tree["stories"][0]["subtasks"][0]["phases"][0]["attempts"][0]["stdout_path"] == repo / "stdout.log"


@pytest.mark.parametrize("run_id, folder", [
    pytest.param("run-nope", "repo", id="unknown-run"),
    pytest.param(RUN_B, "repo", id="another-projects-run"),
    pytest.param(RUN_A, "stranger", id="unrecorded-root"),
])
def test_other_runs_read_as_none(tmp_path, run_id, folder):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    _record(tmp_path, RUN_B, tmp_path / "other")
    (tmp_path / "stranger").mkdir()
    assert _reader(tmp_path).run_tree(run_id, tmp_path / folder) is None


def test_with_no_database_nothing_is_created(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    before = _files(tmp_path)
    assert (_reader(tmp_path).run_tree(RUN_A, repo), _files(tmp_path)) == (None, before)


def test_a_newer_schema_is_refused_and_left_alone(tmp_path):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        _reader(tmp_path).run_tree(RUN_A, tmp_path)
    assert _db(tmp_path).read_bytes() == before


@pytest.mark.parametrize("run_id, expected", [
    pytest.param(RUN_A, ["load_run", "run_project_id", "lookup"], id="found"),
    pytest.param("run-nope", ["load_run"], id="unknown"),
])
def test_one_connection_one_snapshot(tmp_path, run_id, expected):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    notes: Notes = []
    database = _Watched(_db(tmp_path))
    reader = _reader(
        tmp_path,
        database=database,
        queries=lambda client: _NotedQueries(client, notes),
        projects=lambda client: _NotedProjects(client, notes),
    )
    reader.run_tree(run_id, repo)
    assert len(database.opened) == 1
    assert notes == [(name, database.opened[0], True) for name in expected]


@pytest.mark.parametrize("run_id, queries, outcome", [
    pytest.param(RUN_A, RunQueries, nullcontext(), id="found"),
    pytest.param("run-nope", RunQueries, nullcontext(), id="none"),
    pytest.param(RUN_A, _LoadRaises, pytest.raises(RuntimeError, match="load_run failed"), id="a-query-raises"),
])
def test_the_connection_is_closed_on_every_path(tmp_path, run_id, queries, outcome):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    database = _Watched(_db(tmp_path))
    with outcome:
        _reader(tmp_path, database=database, queries=queries).run_tree(run_id, tmp_path / "repo")
    assert (len(database.opened), _closed(database.opened[0])) == (1, True)


def test_reading_writes_nothing(tmp_path):
    repo, other, stranger = tmp_path / "repo", tmp_path / "other", tmp_path / "stranger"
    _record(tmp_path, RUN_A, repo)
    _record(tmp_path, RUN_B, other)
    _plant_lease_and_claim(tmp_path, RUN_A, repo)
    stranger.mkdir()
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    trees = [
        reader.run_tree(RUN_A, repo), reader.run_tree(RUN_B, repo), reader.run_tree("run-nope", repo),
        reader.run_tree(RUN_A, stranger),
    ]
    assert [tree is not None for tree in trees] == [True, False, False, False]
    assert (_tables(tmp_path), _files(tmp_path), (tmp_path / "data" / "runs").exists()) == (tables, files, False)
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_logs_reader.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_logs_reader'`.

- [ ] **Step 4: Create the `LogsReader` port and `DbLogsReader`**

Create `unlit/modules/runstore/application/ports/logs_reader.py`:

```python
from pathlib import Path
from typing import Protocol


class LogsReader(Protocol):
    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None:
        """`run_id`'s tree, the run's `model_dump()` with its `Path` values kept, when the project of the resolved folder
        `root` recorded it, read in one snapshot of the run database. `None` for a run the projection does not hold,
        another project's run, or a `root` with no `projects` row. Writes nothing."""
        ...
```

Create `unlit/modules/runstore/adapters/db_logs_reader.py`:

```python
import sqlite3
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase


class DbLogsReader:
    """`logs`' read of the run database: one connection from `database.open_db_for_reading()`, every read inside one
    `read_snapshot` on it, and the connection closed on every path, a raise included. Nothing is written; with no
    database file the in-memory one answers and nothing is created on disk.

    `queries` and `projects` are only ever given that connection, so their client is never opened. Any error of theirs
    (`StoreSchemaError`, `StoreBusyError`, a record's `ValueError`) propagates unchanged.
    """

    def __init__(self, database: RunsDatabase, queries: RunQueries, projects: DbProjects) -> None:
        self._database = database
        self._queries = queries
        self._projects = projects

    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None:
        """`run_id`'s `model_dump()` when `root`'s project recorded it; `None` for an unknown run, another project's
        run, or a `root` with no `projects` row."""
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._tree(connection, run_id, root)
        finally:
            connection.close()

    def _tree(self, connection: sqlite3.Connection, run_id: str, root: Path) -> dict[str, object] | None:
        run = self._queries.load_run(run_id, connection=connection)
        if run is None:
            return None
        if self._queries.run_project_id(run_id, connection=connection) != self._projects.lookup(root, connection=connection):
            return None
        return run.model_dump()
```

- [ ] **Step 5: Run the reader test**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_logs_reader.py -q`
Expected: all pass.

- [ ] **Step 6: Write the failing `LocalAttemptFiles` test**

Create `tests/modules/runstore/adapters/test_local_attempt_files.py`:

```python
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.adapters.local_attempt_files import LocalAttemptFiles
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.domain.store_layout import StoreLayout


def _files_of(data: Path) -> LocalAttemptFiles:
    layout = StoreLayout(data)
    return LocalAttemptFiles(LocalRunTree(layout, LocalFiles()), layout)


def _everything(root: Path) -> list[Path]:
    return sorted(root.rglob("*"))


def _written(text: str | bytes) -> Callable[[Path], Path]:
    def prepare(root: Path) -> Path:
        path = root / "artifact"
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
        return path
    return prepare


def _missing(root: Path) -> Path:
    return root / "missing.txt"


def _a_folder(root: Path) -> Path:
    (root / "folder").mkdir()
    return root / "folder"


def _unreadable(root: Path) -> Path:
    path = root / "stdout.log"
    path.write_text("secret\n", encoding="utf-8")
    path.chmod(0o000)
    return path


def _dead_link(root: Path) -> Path:
    (root / "link").symlink_to(root / "nowhere")
    return root / "link"


@pytest.mark.parametrize("prepare, expected", [
    pytest.param(_written("prompt text\n"), "prompt text\n", id="present"),
    pytest.param(_missing, None, id="missing"),
    pytest.param(_written(""), "", id="empty"),
    pytest.param(_a_folder, None, id="a-folder"),
    pytest.param(_unreadable, None, id="unreadable"),
    pytest.param(_dead_link, None, id="a-dead-link"),
    pytest.param(_written("{not json"), "{not json", id="bad-json-is-raw"),
    pytest.param(_written(b"caf\xff\n"), "caf�\n", id="bad-utf8-replaced"),
])
def test_read_text(tmp_path, prepare, expected):
    path = prepare(tmp_path)
    before = _everything(tmp_path)
    assert (_files_of(tmp_path / "data").read_text(path), _everything(tmp_path)) == (expected, before)


@pytest.mark.parametrize("prepare, offset, expected", [
    pytest.param(_written(b"0123456789"), 0, b"0123456789", id="from-0"),
    pytest.param(_written(b"0123456789"), 4, b"456789", id="from-4"),
    pytest.param(_written(b"0123456789"), 10, b"", id="at-the-end"),
    pytest.param(_written(b"0123456789"), 50, b"", id="past-the-end"),
    pytest.param(_missing, 0, b"", id="missing"),
    pytest.param(_a_folder, 0, b"", id="a-folder"),
])
def test_read_bytes(tmp_path, prepare, offset, expected):
    path = prepare(tmp_path)
    before = _everything(tmp_path)
    assert (_files_of(tmp_path / "data").read_bytes(path, offset), _everything(tmp_path)) == (expected, before)


def _card(data: Path) -> Path:
    return data / "runs" / "run-a" / "card-1"


def _folders(*names: str) -> Callable[[Path], None]:
    def prepare(data: Path) -> None:
        for name in names:
            (_card(data) / name).mkdir(parents=True)
    return prepare


def _file_between(data: Path) -> None:
    (_card(data) / "verify.1").mkdir(parents=True)
    (_card(data) / "verify.2").write_text("not an attempt", encoding="utf-8")
    (_card(data) / "verify.3").mkdir()


def _nothing(data: Path) -> None:
    return None


@pytest.mark.parametrize("prepare, expected", [
    pytest.param(_folders("verify.1", "verify.2", "implement.1"), [1, 2], id="contiguous"),
    pytest.param(_folders("verify.1", "verify.3"), [1], id="gap-stops"),
    pytest.param(_file_between, [1], id="plain-file-stops"),
    pytest.param(_nothing, [], id="no-runs-folder"),
])
def test_step_attempts(tmp_path, prepare, expected):
    data = tmp_path / "data"
    data.mkdir()
    prepare(data)
    before = _everything(tmp_path)
    found = _files_of(data).step_attempts("run-a", "card-1", "verify")
    assert (found, _everything(tmp_path)) == ({n: _card(data) / f"verify.{n}" for n in expected}, before)
    assert list(found) == expected
```

Note for the engineer: the `unreadable` row (mode `000`) holds for any non-root user, which is how this project's gates run; do not skip it.

- [ ] **Step 7: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_local_attempt_files.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.local_attempt_files'`.

- [ ] **Step 8: Create the `AttemptFiles` port and `LocalAttemptFiles`**

Create `unlit/modules/runstore/application/ports/attempt_files.py`:

```python
from pathlib import Path
from typing import Protocol


class AttemptFiles(Protocol):
    def read_text(self, path: Path) -> str | None:
        """`path`'s text decoded as UTF-8, invalid bytes replaced; `None` when `path` is no regular file or cannot be
        read. An empty file is `""`. Creates nothing."""
        ...

    def read_bytes(self, path: Path, offset: int) -> bytes:
        """`path`'s bytes from `offset` to its current end; `b""` when the file is shorter, missing, a folder or
        unreadable. Opens it read-only; creates nothing."""
        ...

    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]:
        """The `<phase>.N` folders of `card` in run `run_id`, ascending by `N`: the contiguous ones from 1, a plain file
        ending the scan, each with its path. `{}` when there are none. Creates nothing."""
        ...
```

Create `unlit/modules/runstore/adapters/local_attempt_files.py`:

```python
from pathlib import Path

from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.domain.store_layout import StoreLayout


class LocalAttemptFiles:
    """An attempt's files on this machine, read-only: no method creates a file or a folder, the run's included."""

    def __init__(self, tree: LocalRunTree, layout: StoreLayout) -> None:
        self._tree = tree
        self._layout = layout

    def read_text(self, path: Path) -> str | None:
        """`path`'s text as UTF-8 with invalid bytes replaced; `None` for no regular file (missing, a folder, a dead
        link) or an `OSError` while reading."""
        if not path.is_file():
            return None
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

    def read_bytes(self, path: Path, offset: int) -> bytes:
        """`path`'s bytes from `offset` to its current end; `b""` on any `OSError` (missing, a folder, unreadable)."""
        try:
            with path.open("rb") as handle:
                handle.seek(offset)
                return handle.read()
        except OSError:
            return b""

    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]:
        """`{N: <phase>.N folder}` for the numbers `LocalRunTree.recorded_attempts` finds, ascending."""
        return {n: self._layout.attempt_path(run_id, card, phase, n) for n in self._tree.recorded_attempts(run_id, card, phase)}
```

- [ ] **Step 9: Run the files test**

Run: `uv run pytest tests/modules/runstore/adapters/test_local_attempt_files.py -q`
Expected: all pass.

- [ ] **Step 10: Write the fakes**

Create `tests/fakes/fake_logs_reader.py`:

```python
from pathlib import Path


class FakeLogsReader:
    """`LogsReader`: each `run_tree` call answers the first of `trees`, dropping it while more than one is left, so the
    last one repeats; with no tree it answers `None`. With `raises`, every call raises it. Every call's `(run_id, root)`
    is kept in `calls`. A test may replace `trees` or `raises` between calls."""

    def __init__(self, *trees: dict[str, object] | None, raises: BaseException | None = None) -> None:
        self.trees: list[dict[str, object] | None] = list(trees)
        self.raises = raises
        self.calls: list[tuple[str, Path]] = []

    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None:
        self.calls.append((run_id, root))
        if self.raises is not None:
            raise self.raises
        if not self.trees:
            return None
        if len(self.trees) > 1:
            return self.trees.pop(0)
        return self.trees[0]
```

Create `tests/fakes/fake_attempt_files.py`:

```python
from collections.abc import Callable
from pathlib import Path


class FakeAttemptFiles:
    """`AttemptFiles` over dicts. `read_text` answers from `texts` (`None` for a path it lacks); `read_bytes` slices
    `logs[path]` from the offset (`b""` for a path it lacks or one shorter than the offset); `step_attempts` answers
    `steps[(run_id, card, phase)]` (`{}` when absent). Each `read_bytes` is kept in `reads` as `(path, offset)`; after
    the slice is taken, `after_read(count)` runs with the number of reads so far, and may change the fakes or raise.
    Every attribute may be replaced between calls."""

    def __init__(
        self,
        texts: dict[Path, str] | None = None,
        logs: dict[Path, bytes] | None = None,
        steps: dict[tuple[str, str, str], dict[int, Path]] | None = None,
        after_read: Callable[[int], None] | None = None,
    ) -> None:
        self.texts = dict(texts or {})
        self.logs = dict(logs or {})
        self.steps = dict(steps or {})
        self.after_read = after_read
        self.reads: list[tuple[Path, int]] = []

    def read_text(self, path: Path) -> str | None:
        return self.texts.get(path)

    def read_bytes(self, path: Path, offset: int) -> bytes:
        data = self.logs.get(path, b"")[offset:]
        self.reads.append((path, offset))
        if self.after_read is not None:
            self.after_read(len(self.reads))
        return data

    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]:
        return dict(self.steps.get((run_id, card, phase), {}))
```

- [ ] **Step 11: Write the failing use-case test**

Replace `tests/modules/runstore/application/helpers.py` with:

```python
from datetime import UTC, datetime

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader
from tests.fakes.fake_status_reader import FakeStatusReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.events_service import EventsService
from unlit.modules.runstore.application.services.logs_service import LogsService
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

HERE = "this-host"


def controller(
    reader: FakeStatusReader | None = None,
    folders: FakeRepoFolders | None = None,
    processes: FakeProcesses | None = None,
    runs_reader: FakeRunsReader | None = None,
    clock: FakeClock | None = None,
    events_reader: FakeEventsReader | None = None,
    logs_reader: FakeLogsReader | None = None,
    attempt_files: FakeAttemptFiles | None = None,
) -> RunstoreController:
    folders = FakeRepoFolders({}, set()) if folders is None else folders
    processes = FakeProcesses(HERE, {}) if processes is None else processes
    clock = FakeClock(NOW) if clock is None else clock
    return RunstoreController(
        status=StatusService(
            reader=FakeStatusReader() if reader is None else reader, folders=folders, clock=clock, processes=processes
        ),
        runs=RunsService(
            reader=FakeRunsReader() if runs_reader is None else runs_reader, folders=folders, clock=clock, processes=processes
        ),
        events=EventsService(reader=FakeEventsReader() if events_reader is None else events_reader, folders=folders),
        logs=LogsService(
            reader=FakeLogsReader() if logs_reader is None else logs_reader,
            files=FakeAttemptFiles() if attempt_files is None else attempt_files,
            folders=folders,
        ),
    )
```

Create `tests/modules/runstore/application/test_logs.py`:

```python
"""Use case: show one attempt's artifacts, or follow its stdout."""
from pathlib import Path

import pytest

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import LogsRefused, LogsShown, ShowLogs
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError

RUN, STORY, CARD = "run-a", "story-1", "card-1"
REPO = Path("/w/repo")
EXIT_CODES = {"started": None, "ok": 0}
NAMES = {"prompt": "prompt.txt", "result": "result.json", "stdout": "stdout.log"}
STEP1, STEP2 = Path("/d/runs/run-a/card-1/verify.1"), Path("/d/runs/run-a/card-1/verify.2")
STEPS = {(RUN, CARD, "verify"): {1: STEP1, 2: STEP2}}

ASKS_NOTHING = FakeRepoFolders({}, set(), raises=AssertionError("a folder was asked for"))
NOT_A_FOLDER = FakeRepoFolders({Path("gone"): Path("/w/gone")}, set())
NEVER_READ = AssertionError("the run database was read")

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"
UNKNOWN_RUN = "run 'run-a' is not in the projection for /w/repo (`unlit runs` lists the ones that are)"
UNKNOWN_CARD = "card 'card-9' is not in run 'run-a' (`unlit status run-a` lists the cards that are)"
UNKNOWN_PHASE = "card 'card-1' has no phase 'deploy'; recorded phases: spec, implement, verify, review"
UNKNOWN_ATTEMPT = "phase 'implement' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
STEP_NONE = "phase 'verify' of card 'card-1' has no recorded attempt yet"
STEP_UNKNOWN = "phase 'verify' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
RECORD_ERROR = ValueError("1 validation error for Run")


def _attempt(phase: str, n: int, status: str, *, stdout: bool = True) -> dict[str, object]:
    folder = Path(f"/runs/{phase}.{n}")
    return {
        "n": n, "status": status, "exit_code": EXIT_CODES.get(status, 1), "prompt_path": folder / "prompt.txt",
        "result_path": folder / "result.json", "stdout_path": folder / "stdout.log" if stdout else None,
    }


def _phase(name: str, status: str, *attempts: dict[str, object], kind: str = "agent") -> dict[str, object]:
    return {"name": name, "kind": kind, "status": status, "attempts": list(attempts)}


def _tree(*phases: dict[str, object]) -> dict[str, object]:
    """Run `run-a`: story `story-0` holding `card-0`, then story `story-1` holding `card-1` with `phases`."""
    return {"id": RUN, "stories": [
        {"card_id": "story-0", "subtasks": [{"card_id": "card-0", "phases": []}]},
        {"card_id": STORY, "subtasks": [{"card_id": CARD, "phases": list(phases)}]},
    ]}


SPEC = _phase("spec", "done", _attempt("spec", 1, "ok"))
REVIEW = _phase("review", "pending")


def _tree_with(latest: str = "started", verify: str = "started", *, stdout: bool = True) -> dict[str, object]:
    """`spec` (done), `implement` (attempt 1 `gate_failed`, attempt 2 `latest`), `verify` (deterministic, `verify`
    status, no attempt row) and `review` (pending, no attempt)."""
    implement = _phase(
        "implement", "started", _attempt("implement", 1, "gate_failed"), _attempt("implement", 2, latest, stdout=stdout),
    )
    return _tree(SPEC, implement, _phase("verify", verify, kind="deterministic"), REVIEW)


TREE = _tree_with()


def _texts(phase: str, n: int, **texts: str) -> dict[Path, str]:
    return {Path(f"/runs/{phase}.{n}") / NAMES[name]: text for name, text in texts.items()}


def _artifact(path: Path | None, text: str | None) -> dict[str, object]:
    return {"path": path, "present": text is not None, "text": text}


def _agent(phase: str, n: int, status: str, *, stdout_path: bool = True, **texts: str) -> dict[str, object]:
    attempt = _attempt(phase, n, status, stdout=stdout_path)
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": phase, "attempt": n, "status": status,
        "exit_code": attempt["exit_code"], "artifacts": {
            "prompt": _artifact(attempt["prompt_path"], texts.get("prompt")),
            "result": _artifact(attempt["result_path"], texts.get("result")),
            "stdout": _artifact(attempt["stdout_path"], texts.get("stdout")),
            "stderr": _artifact(None, None),
        },
    }


def _step(n: int, *, stdout: str | None = None, stderr: str | None = None) -> dict[str, object]:
    folder = {1: STEP1, 2: STEP2}[n]
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": "verify", "attempt": n, "status": None, "exit_code": None,
        "artifacts": {
            "prompt": _artifact(None, None), "result": _artifact(None, None),
            "stdout": _artifact(folder / "stdout.log", stdout), "stderr": _artifact(folder / "stderr.log", stderr),
        },
    }


def _show(**given: object) -> ShowLogs:
    """`logs run-a card-1 --repo-dir /w/repo`, with `given` replacing any field."""
    fields = {
        "run_id": RUN, "card": CARD, "phase": None, "attempt": None, "follow": False, "since_offset": None, "repo_dir": REPO,
        **given,
    }
    return ShowLogs(**fields)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"texts": _texts("implement", 2, prompt="p2", result="r2", stdout="o2")}, _show(),
        LogsShown(_agent("implement", 2, "started", prompt="p2", result="r2", stdout="o2")), id="latest",
    ),
    pytest.param(
        {"texts": _texts("implement", 1, prompt="p1", result="{not json", stdout="o1")}, _show(phase="implement", attempt=1),
        LogsShown(_agent("implement", 1, "gate_failed", prompt="p1", result="{not json", stdout="o1")), id="earlier-attempt",
    ),
    pytest.param(
        {"texts": _texts("implement", 2, prompt="p2", result="r2")}, _show(),
        LogsShown(_agent("implement", 2, "started", prompt="p2", result="r2")), id="stdout-never-written",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2", STEP2 / "stderr.log": "err 2"}}, _show(phase="verify"),
        LogsShown(_step(2, stdout="out 2", stderr="err 2")), id="deterministic-highest",
    ),
    pytest.param(
        {"texts": {STEP1 / "stdout.log": "out 1", STEP1 / "stderr.log": "err 1"}}, _show(phase="verify", attempt=1),
        LogsShown(_step(1, stdout="out 1", stderr="err 1")), id="deterministic-earlier",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2"}}, _show(phase="verify"), LogsShown(_step(2, stdout="out 2")),
        id="deterministic-missing-stderr",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2"}}, _show(), LogsShown(_agent("implement", 2, "started")),
        id="no-flags-skips-deterministic",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": ASKS_NOTHING}, _show(since_offset=0), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-0",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": ASKS_NOTHING}, _show(since_offset=-5), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-negative",
    ),
    pytest.param({"trees": []}, _show(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="unknown-run"),
    pytest.param({}, _show(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="unknown-card"),
    pytest.param({}, _show(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="unknown-phase"),
    pytest.param(
        {}, _show(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="unknown-attempt",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": NOT_A_FOLDER}, _show(repo_dir=Path("gone")),
        LogsRefused("RepoDirError", "--repo-dir 'gone' is not a directory (resolved to /w/gone)"), id="repo-dir-not-a-folder",
    ),
    pytest.param(
        {"steps": {}}, _show(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="deterministic-nothing-on-disk",
    ),
    pytest.param(
        {}, _show(phase="verify", attempt=7), LogsRefused("UnknownAttemptError", STEP_UNKNOWN), id="deterministic-unknown-attempt",
    ),
    pytest.param({"raises": SCHEMA_ERROR}, _show(), LogsRefused("StoreSchemaError", str(SCHEMA_ERROR)), id="store-schema"),
    pytest.param({"raises": BUSY_ERROR}, _show(), LogsRefused("StoreBusyError", str(BUSY_ERROR)), id="store-busy"),
    pytest.param({"raises": RECORD_ERROR}, _show(), LogsRefused("ValueError", str(RECORD_ERROR)), id="validation"),
])
def test_logs(given, when, then):
    reader = FakeLogsReader(*given.get("trees", [TREE]), raises=given.get("raises"))
    files = FakeAttemptFiles(given.get("texts"), given.get("logs"), given.get("steps", STEPS))
    folders = given.get("folders") or FakeRepoFolders({}, {REPO})
    result = controller(logs_reader=reader, attempt_files=files, folders=folders).logs(when)
    assert result == then


def test_an_error_the_controller_does_not_handle_propagates():
    reader = FakeLogsReader(raises=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        controller(logs_reader=reader, folders=FakeRepoFolders({}, {REPO})).logs(_show())
```

- [ ] **Step 12: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/application/test_logs.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.services.logs_service'` (or `ImportError` for `LogsRefused`).

- [ ] **Step 13: Add the contract**

Append to `unlit/modules/runstore/contract/commands.py`:

```python


@dataclass(frozen=True)
class ShowLogs:
    """Show one attempt of `card` in run `run_id`, as the repository `repo_dir` (as typed) recorded it. `phase` and
    `attempt` `None` mean the defaults: the last phase with attempts, the highest attempt. With `follow`, stream the
    attempt's stdout from `since_offset` bytes; `since_offset` `None` means not given, which streams from 0."""

    run_id: str
    card: str
    phase: str | None
    attempt: int | None
    follow: bool
    since_offset: int | None
    repo_dir: Path
```

Append to `unlit/modules/runstore/contract/results.py`:

```python


@dataclass(frozen=True)
class LogsShown:
    """The `logs` payload: `run_id`, `story_id`, `card`, `phase`, `attempt`, `status`, `exit_code` and `artifacts` (each
    of `prompt`, `result`, `stdout`, `stderr` as `{path, present, text}`), paths kept as `Path` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class LogsRefused:
    """`logs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


LogsResult = LogsShown | LogsRefused
```

Replace `unlit/modules/runstore/contract/__init__.py` with:

```python
from unlit.modules.runstore.contract.commands import ListRuns, ShowEvents, ShowLogs, ShowStatus
from unlit.modules.runstore.contract.results import (
    EventsRefused,
    EventsResult,
    EventsShown,
    LogsRefused,
    LogsResult,
    LogsShown,
    RunsRefused,
    RunsResult,
    RunsShown,
    StatusRefused,
    StatusResult,
    StatusShown,
)

__all__ = [
    "ShowStatus",
    "StatusShown",
    "StatusRefused",
    "StatusResult",
    "ListRuns",
    "RunsShown",
    "RunsRefused",
    "RunsResult",
    "ShowEvents",
    "EventsShown",
    "EventsRefused",
    "EventsResult",
    "ShowLogs",
    "LogsShown",
    "LogsRefused",
    "LogsResult",
]
```

- [ ] **Step 14: Share the folder check, then create `LogsService` (one-shot)**

`LogsService` needs the repository folder check `RepoReadService._root` already has, and `xarch check --strict`'s `no-duplicates` guard refuses a second copy of it. Lift the check into a base the new service can use without a clock or a process table. In `unlit/modules/runstore/application/services/repo_read_service.py`, replace the `RepoReadService` class (its head up to and including `_root`) so the file reads:

```python
class RepoFolderService[Reader]:
    """What the read commands share: a `Reader` port and the repository folder check."""

    def __init__(self, reader: Reader, folders: RepoFolders) -> None:
        self._reader = reader
        self._folders = folders

    def _root(self, given: Path) -> Path:
        resolved, is_folder = self._folders.locate(given)
        if not is_folder:
            raise RepoDirError(given, resolved)
        return resolved


class RepoReadService[Reader](RepoFolderService[Reader]):
    """What the read commands that tell a live run share: `RepoFolderService` and the liveness of a lease."""

    def __init__(self, reader: Reader, folders: RepoFolders, clock: Clock, processes: Processes) -> None:
        super().__init__(reader, folders)
        self._clock = clock
        self._processes = processes

    def _liveness(self) -> Callable[[LeaseRow], bool]:
        now, here = self._clock.now(), self._processes.host()

        def is_live(lease: LeaseRow) -> bool:
            return lease.is_live(now=now, here=here, pid_alive=lease.host == here and self._processes.alive(lease.pid))

        return is_live
```

(The imports at the top of the file stay as they are. `StatusService` and `RunsService` still subclass `RepoReadService` and keep their constructors and behaviour; `uv run pytest tests/modules/runstore/application -q` stays green.)

Then create `unlit/modules/runstore/application/services/logs_service.py`:

```python
from pathlib import Path

from unlit.modules.runstore.application.logic.logs import (
    agent_selection,
    artifact_paths,
    find_subtask,
    logs_payload,
    select_attempt,
    select_step_attempt,
    step_selection,
)
from unlit.modules.runstore.application.ports.attempt_files import AttemptFiles
from unlit.modules.runstore.application.ports.logs_reader import LogsReader
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.services.repo_read_service import RepoFolderService
from unlit.modules.runstore.domain.errors import UnknownCardError, UnknownRunError
from unlit.modules.runstore.domain.logs_selection import LogsSelection


class LogsService(RepoFolderService[LogsReader]):
    def __init__(self, reader: LogsReader, files: AttemptFiles, folders: RepoFolders) -> None:
        super().__init__(reader, folders)
        self._files = files

    def show(self, run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> dict[str, object]:
        """The `logs` payload of the selected attempt, each artifact's text read after the run database read is over.

        `repo_dir` is located first; `RepoDirError` when it is no folder, before anything is read. Then the run of that
        project (`UnknownRunError` when absent), its card (`UnknownCardError`), and the attempt: a `phase` naming a
        deterministic phase is answered from its `<phase>.N` folders on disk, any other choice from the attempt rows
        (`UnknownPhaseError`, `UnknownAttemptError`). Writes nothing.
        """
        selection = self._select(run_id, card, phase, attempt, repo_dir)
        texts = {name: None if path is None else self._files.read_text(path) for name, path in artifact_paths(selection).items()}
        return logs_payload(selection, texts)

    def _select(self, run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> LogsSelection:
        root = self._root(repo_dir)
        tree = self._reader.run_tree(run_id, root)
        if tree is None:
            raise UnknownRunError(run_id, root)
        found = find_subtask(tree, card)
        if found is None:
            raise UnknownCardError(f"card {card!r} is not in run {run_id!r} (`unlit status {run_id}` lists the cards that are)")
        story, subtask = found
        step = next((item for item in subtask["phases"] if item["name"] == phase and item["kind"] == "deterministic"), None)
        if step is not None:
            steps = self._files.step_attempts(run_id, card, step["name"])
            n = select_step_attempt(subtask, step, sorted(steps), attempt)
            return step_selection(run_id, story, subtask, step, n, steps[n])
        chosen_phase, chosen_attempt = select_attempt(subtask, phase, attempt)
        return agent_selection(run_id, story, subtask, chosen_phase, chosen_attempt)
```

- [ ] **Step 15: Add `RunstoreController.logs` (one-shot)**

In `unlit/modules/runstore/application/controller.py`:

Add the import `from unlit.modules.runstore.application.services.logs_service import LogsService` after the `events_service` import. In the `from unlit.modules.runstore.contract import (...)` block add `LogsRefused`, `LogsResult`, `LogsShown`, `ShowLogs` (keep the block sorted: `ListRuns, LogsRefused, LogsResult, LogsShown, RunsRefused, RunsResult, RunsShown, ShowEvents, ShowLogs, ShowStatus, StatusRefused, StatusResult, StatusShown` together with the `Events*` names already there — run `uv run ruff check --fix` to sort).

Replace the `__init__` with:

```python
    def __init__(self, status: StatusService, runs: RunsService, events: EventsService, logs: LogsService) -> None:
        self._status = status
        self._runs = runs
        self._events = events
        self._logs = logs
```

Append the method:

```python

    def logs(self, cmd: ShowLogs) -> LogsResult:
        try:
            if cmd.since_offset is not None and not cmd.follow:
                raise CliError("--since-offset needs --follow: it resumes a stream, and without --follow there is no stream")
            data = self._logs.show(cmd.run_id, cmd.card, cmd.phase, cmd.attempt, cmd.repo_dir)
        except _REFUSED as error:
            return LogsRefused(kind=type(error).__name__, message=str(error))
        return LogsShown(data)
```

- [ ] **Step 16: Wire it in `bootstrap/app.py`**

In `unlit/bootstrap/app.py`:

Add imports (keep them sorted):

```python
from unlit.modules.runstore.adapters.db_logs_reader import DbLogsReader
from unlit.modules.runstore.adapters.local_attempt_files import LocalAttemptFiles
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.application.services.logs_service import LogsService
```

In `_runstore`, replace the line `    db_path = StoreLayout(settings.data_dir).db_path` with:

```python
    layout = StoreLayout(settings.data_dir)
    db_path = layout.db_path
```

After the `events_reader = DbEventsReader(...)` block add:

```python
    logs_reader = DbLogsReader(
        database=database,
        queries=queries,
        projects=projects,
    )
    attempt_files = LocalAttemptFiles(tree=LocalRunTree(layout, files), layout=layout)
```

After the `events_service = EventsService(...)` block add:

```python
    logs_service = LogsService(
        reader=logs_reader,
        files=attempt_files,
        folders=folders,
    )
```

Replace the return line with:

```python
    return (
        RunstoreController(status=status_service, runs=runs_service, events=events_service, logs=logs_service),
        run_store,
    )
```

Then confirm nothing else constructs the controller: `grep -rn "RunstoreController(" unlit tests` lists only `bootstrap/app.py` and `tests/modules/runstore/application/helpers.py`.

- [ ] **Step 17: Run the use-case test**

Run: `uv run pytest tests/modules/runstore/application -q`
Expected: all pass (the existing `status`, `runs`, `events` tables too).

- [ ] **Step 18: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 19: Commit**

```bash
git add unlit/modules/runstore/application/ports/logs_reader.py unlit/modules/runstore/application/ports/attempt_files.py \
  unlit/modules/runstore/adapters/db_logs_reader.py unlit/modules/runstore/adapters/local_attempt_files.py \
  unlit/modules/runstore/application/services/logs_service.py unlit/modules/runstore/application/services/repo_read_service.py \
  unlit/modules/runstore/application/controller.py \
  unlit/modules/runstore/contract unlit/bootstrap/app.py tests/fakes/fake_logs_reader.py tests/fakes/fake_attempt_files.py \
  tests/modules/runstore/application/helpers.py tests/modules/runstore/application/test_logs.py \
  tests/modules/runstore/adapters/test_db_logs_reader.py tests/modules/runstore/adapters/test_local_attempt_files.py
git commit -m "runstore: the logs use case, one-shot: DbLogsReader, LocalAttemptFiles, LogsService.show, RunstoreController.logs, contract and wiring (d47a4cd8)"
```

---

### Task 3: `--follow`: the `Polls` port, `SleepingPolls`, the stream, `LogsFollowing`/`LogsBroken` (B4 polls, B5 follow and stream, B6.2)

**Files:**
- Create: `unlit/modules/runstore/application/ports/polls.py`
- Create: `unlit/infra/sleeper.py`
- Create: `unlit/modules/runstore/adapters/sleeping_polls.py`
- Create: `tests/modules/runstore/adapters/test_sleeping_polls.py`
- Create: `tests/fakes/fake_polls.py`
- Modify: `unlit/modules/runstore/application/services/logs_service.py`
- Modify: `unlit/modules/runstore/application/controller.py`
- Modify: `unlit/modules/runstore/contract/results.py`, `contract/__init__.py`
- Modify: `unlit/bootstrap/app.py`
- Modify: `tests/modules/runstore/application/helpers.py`
- Modify: `tests/modules/runstore/application/test_logs.py`

**Interfaces:**
- Consumes (Task 1): `step_end_status`, `attempt_end_status`, `utf8_complete_length`, `logs_hello`, `log_chunk`, `UnknownPhaseError`, `UnknownRunError(..., gone=True)`. (Task 2): `LogsService`, `FakeLogsReader`, `FakeAttemptFiles`, `test_logs.py`'s helpers `_tree_with`, `_tree`, `_phase`, `_attempt`, `SPEC`, `STEPS`, `STEP1`, `STEP2`, `REPO`, `NEVER_READ`, `ASKS_NOTHING`, the message constants.
- Produces:
  - `Polls.wait() -> bool`
  - `SleepingPolls(seconds: float = POLL_SECONDS, sleep: Callable[[float], None] = unlit.infra.sleeper.sleep, max_polls: int | None = None)`; `POLL_SECONDS = 0.25`
  - `unlit.infra.sleeper.sleep(seconds: float) -> None` (the one place `time.sleep` is called; the profile makes every `adapters/` file import something from `infra/`, `contract/` or an outside package, and the standard library is none of them)
  - `LogsService(reader, files, folders, polls: Polls)`; `.follow(run_id: str, card: str, phase: str | None, attempt: int | None, since_offset: int, repo_dir: Path) -> tuple[dict[str, object], Iterator[dict[str, object]]]`
  - Contract: `LogsBroken(kind: str, message: str)`; `LogsFollowing(hello: dict[str, object], lines: Iterator[dict[str, object] | LogsBroken])`; `LogsResult = LogsShown | LogsFollowing | LogsRefused`
  - `FakePolls(*actions: Callable[[], None])` with `.waits` (every call counted)
  - `controller(..., polls: FakePolls | None = None)`

- [ ] **Step 1: Check the placements**

Run:
```bash
for p in unlit/infra/sleeper.py unlit/modules/runstore/application/ports/polls.py unlit/modules/runstore/adapters/sleeping_polls.py \
  tests/modules/runstore/adapters/test_sleeping_polls.py tests/fakes/fake_polls.py; do uv run xarch where $p | head -3; done
```
Expected: `infra/` (tested by nothing: it wraps outside technology), `application/ports/`, `adapters/` (unit test), `fake`.

- [ ] **Step 2: Write the failing `SleepingPolls` test**

Create `tests/modules/runstore/adapters/test_sleeping_polls.py`:

```python
import pytest

from unlit.modules.runstore.adapters.sleeping_polls import POLL_SECONDS, SleepingPolls


def _bounded(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(sleep=slept.append, max_polls=2)
    return [polls.wait() for _ in range(3)]


def _unbounded(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(sleep=slept.append)
    return [polls.wait() for _ in range(100)]


def _own_seconds(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(seconds=1.5, sleep=slept.append, max_polls=1)
    return [polls.wait(), polls.wait()]


@pytest.mark.parametrize("wait, answers, slept", [
    pytest.param(_bounded, [True, True, False], [0.25, 0.25], id="bound-reached-does-not-sleep"),
    pytest.param(_unbounded, [True] * 100, [0.25] * 100, id="unbounded-by-default"),
    pytest.param(_own_seconds, [True, False], [1.5], id="own-seconds"),
])
def test_sleeping_polls(wait, answers, slept):
    seen: list[float] = []
    assert (wait(seen), seen, POLL_SECONDS) == (answers, slept, 0.25)
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_sleeping_polls.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.sleeping_polls'`.

- [ ] **Step 4: Create the port and the adapter**

Create `unlit/modules/runstore/application/ports/polls.py`:

```python
from typing import Protocol


class Polls(Protocol):
    def wait(self) -> bool:
        """Pause before a stream's next poll and return `True`; `False`, without pausing, once the stream must stop
        polling."""
        ...
```

Create `unlit/infra/sleeper.py`:

```python
import time


def sleep(seconds: float) -> None:
    """Block the calling thread for `seconds`, as `time.sleep` does."""
    time.sleep(seconds)
```

Create `unlit/modules/runstore/adapters/sleeping_polls.py`:

```python
from collections.abc import Callable

from unlit.infra.sleeper import sleep as system_sleep

POLL_SECONDS = 0.25
"""How long a stream sleeps between polls. No output line carries it."""


class SleepingPolls:
    """The pause between a stream's polls: each `wait` calls `sleep(seconds)`. Unbounded unless `max_polls` is given;
    then, once that many waits were made, `wait` returns `False` without sleeping."""

    def __init__(self, seconds: float = POLL_SECONDS, sleep: Callable[[float], None] = system_sleep, max_polls: int | None = None) -> None:
        self._seconds = seconds
        self._sleep = sleep
        self._max_polls = max_polls
        self._made = 0

    def wait(self) -> bool:
        """`False` once `max_polls` waits were made; else sleep, count the wait and return `True`."""
        if self._max_polls is not None and self._made >= self._max_polls:
            return False
        self._sleep(self._seconds)
        self._made += 1
        return True
```

Create `tests/fakes/fake_polls.py`:

```python
from collections.abc import Callable


class FakePolls:
    """`Polls`: wait `i` (from 0) runs `actions[i]` and returns `True`; once they are used up every wait returns `False`.
    `waits` counts every call, those that returned `False` included. An action may change the other fakes or raise."""

    def __init__(self, *actions: Callable[[], None]) -> None:
        self.actions = list(actions)
        self.waits = 0

    def wait(self) -> bool:
        self.waits += 1
        if self.waits > len(self.actions):
            return False
        self.actions[self.waits - 1]()
        return True
```

- [ ] **Step 5: Run the polls test**

Run: `uv run pytest tests/modules/runstore/adapters/test_sleeping_polls.py -q`
Expected: all pass. (`xarch check` will report `polls.py` as a port no application file names until Step 9; that is expected now.)

- [ ] **Step 6: Extend the use-case test (failing)**

In `tests/modules/runstore/application/helpers.py`: add `from tests.fakes.fake_polls import FakePolls` to the imports, add the parameter `polls: FakePolls | None = None,` after `attempt_files`, and pass it to `LogsService`:

```python
        logs=LogsService(
            reader=FakeLogsReader() if logs_reader is None else logs_reader,
            files=FakeAttemptFiles() if attempt_files is None else attempt_files,
            folders=folders,
            polls=FakePolls() if polls is None else polls,
        ),
```

In `tests/modules/runstore/application/test_logs.py`:

Replace the imports block (everything above `RUN, STORY, CARD = ...`) with:

```python
"""Use case: show one attempt's artifacts, or follow its stdout."""
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import LogsBroken, LogsFollowing, LogsRefused, LogsResult, LogsShown, ShowLogs
from unlit.modules.runstore.domain.errors import CliError, StoreBusyError, StoreSchemaError
```

After the `_show` function, add the helpers the `--follow` rows share (`_follow`, the stdout paths, the world the fakes live in and the actions that change it, and the builders of the lines a row expects):

```python
def _follow(**given: object) -> ShowLogs:
    """`_show(**given)` with `--follow`."""
    return _show(follow=True, **given)


OUT1, OUT2 = Path("/runs/implement.1/stdout.log"), Path("/runs/implement.2/stdout.log")
STEP_OUT1, STEP_OUT2 = STEP1 / "stdout.log", STEP2 / "stdout.log"
NO_CARD = {"id": RUN, "stories": [{"card_id": "story-0", "subtasks": [{"card_id": "card-0", "phases": []}]}]}
ONLY_ATTEMPT_1 = _tree(SPEC, _phase("implement", "started", _attempt("implement", 1, "gate_failed")))
COMPLETE = "first line\nsecond líne\n€uro\n"


@dataclass
class _World:
    """The fakes one row drives; a poll's action or a read's hook may change them."""

    reader: FakeLogsReader
    files: FakeAttemptFiles
    folders: FakeRepoFolders
    polls: FakePolls


Act = Callable[[_World], None]


def _idle(world: _World) -> None:
    return None


def _append(path: Path, data: bytes) -> Act:
    def act(world: _World) -> None:
        world.files.logs[path] = world.files.logs.get(path, b"") + data
    return act


def _put(path: Path, data: bytes) -> Act:
    def act(world: _World) -> None:
        world.files.logs[path] = data
    return act


def _trees(*trees: dict[str, object] | None) -> Act:
    def act(world: _World) -> None:
        world.reader.trees = list(trees)
    return act


def _steps(found: dict[int, Path]) -> Act:
    def act(world: _World) -> None:
        world.files.steps = {(RUN, CARD, "verify"): found}
    return act


def _no_folder(world: _World) -> None:
    world.folders.real = set()


def _raise(error: BaseException) -> Act:
    def act(world: _World) -> None:
        raise error
    return act


def _both(*acts: Act) -> Act:
    def act(world: _World) -> None:
        for each in acts:
            each(world)
    return act


def _on_read(number: int, act: Act) -> Callable[[_World, int], None]:
    def hook(world: _World, count: int) -> None:
        if count == number:
            act(world)
    return hook


def _hello(path: Path, offset: int = 0) -> dict[str, object]:
    return {"event": "logs", "schema": 1, "path": str(path), "offset": offset}


def _chunk(offset: int, text: str) -> dict[str, object]:
    return {"offset": offset, "text": text}


def _end(status: str) -> dict[str, object]:
    return {"event": "end", "status": status}
```

Inside the `@pytest.mark.parametrize("given, when, then", [...])` list of `test_logs`, after the `validation` row and before the closing `])`, insert the rows that refuse a `--follow`: each is a `LogsRefused`, so each belongs to the table `test_logs` already runs (its body is unchanged):

```python
    pytest.param({"trees": []}, _follow(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="follow-unknown-run"),
    pytest.param({}, _follow(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="follow-unknown-card"),
    pytest.param({}, _follow(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="follow-unknown-phase"),
    pytest.param(
        {}, _follow(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="follow-unknown-attempt",
    ),
    pytest.param(
        {"steps": {}}, _follow(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="follow-deterministic-none",
    ),
    pytest.param(
        {"trees": [_tree_with(stdout=False)]}, _follow(),
        LogsRefused(
            "CliError",
            "attempt 2 of phase 'implement' of card 'card-1' recorded no stdout path, so there is no file to follow",
        ),
        id="follow-no-stdout-path",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": ASKS_NOTHING}, _follow(since_offset=-1),
        LogsRefused("CliError", "--since-offset must be 0 or more, got -1"), id="follow-since-offset-negative",
    ),
```

The rows that follow a stream have a `LogsFollowing` for `then`, which carries an iterator, and need the poll count as a fourth column, so they are a second table of their own, after `test_logs` and before `test_an_error_the_controller_does_not_handle_propagates`. `xarch`'s `scenario-coverage` guard reads every row as a literal `pytest.param(..., id=...)` whose `then` names a variant of `LogsResult`, and reports an `if`, `try` or `for` in a table test's body, a bare tuple for `then`, or a row built by a helper call; so the branches live in the module-level helpers `_drained` and `_world`, and each row is written out:

```python
def _drained(result: LogsResult) -> LogsResult:
    """`result` as it is, or for `LogsFollowing` the same with its lines drained into a list; a `KeyboardInterrupt`
    raised while draining ends the list with the text `"KeyboardInterrupt"`."""
    if not isinstance(result, LogsFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    return LogsFollowing(result.hello, lines)


def _unhooked(world: _World, count: int) -> None:
    return None


def _world(given: dict[str, object]) -> _World:
    """The fakes of one `--follow` row: the poll actions and the read hook, if any, run against the world itself."""
    reader = FakeLogsReader(*given.get("trees", [TREE]))
    files = FakeAttemptFiles(given.get("texts"), given.get("logs"), given.get("steps", STEPS))
    world = _World(reader, files, FakeRepoFolders({}, {REPO}), FakePolls())
    files.after_read = partial(given.get("after_read", _unhooked), world)
    world.polls.actions = [partial(action, world) for action in given.get("actions", ())]
    return world


@pytest.mark.parametrize("given, when, then, waits", [
    pytest.param(
        {"logs": {OUT2: b"line one\nline two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "line one\nline two\n")]), 1, id="hello-and-backlog",
    ),
    pytest.param(
        {"logs": {OUT2: b"caf\xc3"}, "actions": [_append(OUT2, b"\xa9 ok\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "é ok\n")]), 3, id="multibyte-not-split",
    ),
    pytest.param(
        {"logs": {OUT2: b"stdout of implement.2\n"}}, _follow(since_offset=10),
        LogsFollowing(_hello(OUT2, 10), [_chunk(10, "implement.2\n")]), 1, id="since-offset-resumes",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_append(OUT2, b"more\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "more\n")]), 3, id="picks-up-appended",
    ),
    pytest.param(
        {"actions": [_put(OUT2, b"late\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "late\n")]), 3, id="waits-for-missing-file",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"verify 2\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "verify 2\n")]), 1, id="deterministic-follows-stdout-log",
    ),
    pytest.param(
        {"logs": {OUT2: b"short\n"}, "actions": [_idle]}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), []), 2, id="since-offset-beyond-end-waits",
    ),
    pytest.param(
        {"logs": {OUT2: b"0123456789"}, "actions": [_put(OUT2, b"012"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "0123456789")]), 3, id="truncated-emits-nothing-new",
    ),
    pytest.param(
        {"logs": {OUT2: b"ok\xff\n"}, "actions": [_append(OUT2, b"next\n")]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "ok�\n"), _chunk(4, "next\n")]), 2, id="invalid-bytes-keep-offsets",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("ok")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("ok")]), 1,
        id="ends-on-ok",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("schema_invalid")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("schema_invalid")]), 1,
        id="ends-on-schema_invalid",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("gate_failed")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("gate_failed")]), 1,
        id="ends-on-gate_failed",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("harness_error")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("harness_error")]), 1,
        id="ends-on-harness_error",
    ),
    pytest.param(
        {
            "logs": {OUT2: b"first\n"}, "actions": [_idle],
            "after_read": _on_read(1, _both(_append(OUT2, b"last words\n"), _trees(_tree_with("ok")))),
        },
        _follow(since_offset=6),
        LogsFollowing(_hello(OUT2, 6), [_chunk(6, "last words\n"), _end("ok")]), 1, id="status-before-read",
    ),
    pytest.param(
        {"trees": [_tree_with("gate_failed")], "logs": {OUT2: COMPLETE.encode()}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, COMPLETE), _end("gate_failed")]), 0, id="complete-file-ends-without-waiting",
    ),
    pytest.param(
        {"logs": {OUT2: b"x\n"}, "actions": [_idle, _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "x\n")]), 3, id="started-never-ends-on-poll-bound",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")]}, _follow(), LogsFollowing(_hello(OUT2), [_end("ok")]), 0, id="terminal-missing-file-ends",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"caf\xc3"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "�"), _end("ok")]), 0, id="terminal-flushes-partial-utf8",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"done\n"}}, _follow(since_offset=5),
        LogsFollowing(_hello(OUT2, 5), [_end("ok")]), 0, id="since-offset-at-eof",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"done\n"}}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), [_end("ok")]), 0, id="since-offset-past-eof",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="done")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("ok")]), 0, id="deterministic-latest-done",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="failed")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-latest-failed",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="started")], "logs": {STEP_OUT1: b"v\n"}}, _follow(phase="verify", attempt=1),
        LogsFollowing(_hello(STEP_OUT1), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-superseded",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="pending")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-pending",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="started")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-started",
    ),
    pytest.param(
        {"logs": {OUT1: b"one\n"}}, _follow(phase="implement", attempt=1),
        LogsFollowing(_hello(OUT1), [_chunk(0, "one\n"), _end("gate_failed")]), 0, id="followed-older-attempt",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "two\n"), _end("ok")]), 0, id="followed-latest-attempt",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(None)]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownRunError", "run 'run-a' is not in the projection for /w/repo any more")],
        ),
        1, id="run-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(NO_CARD)]}, _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownCardError", "card 'card-1' is not in run 'run-a' any more")]
        ),
        1, id="card-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(_tree(SPEC))]}, _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownPhaseError", "card 'card-1' has no phase 'implement' any more")]
        ),
        1, id="phase-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(ONLY_ATTEMPT_1)]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownAttemptError", "phase 'implement' of card 'card-1' has no attempt 2 any more")],
        ),
        1, id="attempt-gone",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"first\n"}, "actions": [_steps({1: STEP1})]}, _follow(phase="verify"),
        LogsFollowing(
            _hello(STEP_OUT2),
            [
                _chunk(0, "first\n"),
                LogsBroken("UnknownAttemptError", "phase 'verify' of card 'card-1' has no attempt 2 any more; recorded attempts: 1"),
            ],
        ),
        1, id="step-folder-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_no_folder]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("RepoDirError", "--repo-dir '/w/repo' is not a directory (resolved to /w/repo)")],
        ),
        1, id="repo-dir-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_idle], "after_read": _on_read(2, _raise(CliError("the log went away")))},
        _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), LogsBroken("CliError", "the log went away")]), 1, id="read-raises",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_raise(KeyboardInterrupt())]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), "KeyboardInterrupt"]), 1, id="ctrl-c-in-a-wait",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"first\n"}, "after_read": _on_read(2, _raise(KeyboardInterrupt()))},
        _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), "KeyboardInterrupt"]), 0, id="ctrl-c-during-drain",
    ),
])
def test_logs_follows(given, when, then, waits):
    world = _world(given)
    result = controller(
        logs_reader=world.reader, attempt_files=world.files, folders=world.folders, polls=world.polls
    ).logs(when)
    assert (_drained(result), world.polls.waits) == (then, waits)
```

- [ ] **Step 7: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/application/test_logs.py -q`
Expected: collection error, `ImportError: cannot import name 'LogsBroken' from 'unlit.modules.runstore.contract'` (and `LogsService.__init__` rejecting `polls`).

- [ ] **Step 8: Widen the contract**

In `unlit/modules/runstore/contract/results.py`: add `from collections.abc import Iterator` above `from dataclasses import dataclass`, and replace the line `LogsResult = LogsShown | LogsRefused` with:

```python
@dataclass(frozen=True)
class LogsBroken:
    """A refusal that ended a `logs --follow` stream after its hello: `kind` is the refusing error's class name,
    `message` its text. Always the stream's last item."""

    kind: str
    message: str


@dataclass(frozen=True)
class LogsFollowing:
    """`logs --follow` accepted: `hello` is the first line; `lines` the rest, produced as they are iterated: chunks as
    `{offset, text}`, then `{event: end, status}` once the attempt is over, or a `LogsBroken` last when a refusal ends
    the stream. Ctrl-C and a closed pipe propagate out of the iteration unchanged."""

    hello: dict[str, object]
    lines: Iterator[dict[str, object] | LogsBroken]


LogsResult = LogsShown | LogsFollowing | LogsRefused
```

In `contract/__init__.py`, import `LogsBroken` and `LogsFollowing` from `contract.results` (sorted with the others) and add `"LogsFollowing"`, `"LogsBroken"` to `__all__` after `"LogsShown"`.

If `uv run xarch check` refuses `collections.abc.Iterator` in `contract/`, stop and report it (spec Hand-off).

- [ ] **Step 9: Add `follow` and the stream to `LogsService`**

Replace `unlit/modules/runstore/application/services/logs_service.py` with:

```python
from collections.abc import Iterator
from pathlib import Path

from unlit.modules.runstore.application.logic.logs import (
    agent_selection,
    artifact_paths,
    attempt_end_status,
    find_subtask,
    log_chunk,
    logs_hello,
    logs_payload,
    select_attempt,
    select_step_attempt,
    step_end_status,
    step_selection,
    utf8_complete_length,
)
from unlit.modules.runstore.application.ports.attempt_files import AttemptFiles
from unlit.modules.runstore.application.ports.logs_reader import LogsReader
from unlit.modules.runstore.application.ports.polls import Polls
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.services.repo_read_service import RepoFolderService
from unlit.modules.runstore.domain.errors import CliError, UnknownCardError, UnknownPhaseError, UnknownRunError
from unlit.modules.runstore.domain.logs_selection import LogsSelection


class LogsService(RepoFolderService[LogsReader]):
    def __init__(self, reader: LogsReader, files: AttemptFiles, folders: RepoFolders, polls: Polls) -> None:
        super().__init__(reader, folders)
        self._files = files
        self._polls = polls

    def show(self, run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> dict[str, object]:
        """The `logs` payload of the selected attempt, each artifact's text read after the run database read is over.

        `repo_dir` is located first; `RepoDirError` when it is no folder, before anything is read. Then the run of that
        project (`UnknownRunError` when absent), its card (`UnknownCardError`), and the attempt: a `phase` naming a
        deterministic phase is answered from its `<phase>.N` folders on disk, any other choice from the attempt rows
        (`UnknownPhaseError`, `UnknownAttemptError`). Writes nothing.
        """
        selection = self._select(run_id, card, phase, attempt, repo_dir)
        texts = {name: None if path is None else self._files.read_text(path) for name, path in artifact_paths(selection).items()}
        return logs_payload(selection, texts)

    def follow(
        self, run_id: str, card: str, phase: str | None, attempt: int | None, since_offset: int, repo_dir: Path
    ) -> tuple[dict[str, object], Iterator[dict[str, object]]]:
        """The hello line and the stream of the selected attempt's stdout from byte `since_offset`.

        Refused, in this order: `CliError` for a negative `since_offset`, before `repo_dir` is located; `show`'s
        refusals; `CliError` when the attempt recorded no stdout path. Nothing of the stream runs until it is iterated.
        Each round of the stream looks the attempt's end status up afresh before it reads (the folder, the run, the card,
        the phase and the attempt must all still be there, or their error ends the stream), then reads from its byte
        cursor: complete characters are yielded as one chunk; an attempt over drains with no wait, then yields a held-back
        partial character as one chunk, then `{event: end, status}`; an attempt still running waits for the next poll,
        and the stream stops with no `end` line once `Polls.wait` says so.
        """
        if since_offset < 0:
            raise CliError(f"--since-offset must be 0 or more, got {since_offset}")
        selection = self._select(run_id, card, phase, attempt, repo_dir)
        path = selection.stdout_path
        if path is None:
            raise CliError(
                f"attempt {selection.attempt} of phase {selection.phase!r} of card {selection.card!r} recorded no stdout"
                " path, so there is no file to follow"
            )
        return logs_hello(path, since_offset), self._stream(selection, path, since_offset, repo_dir)

    def _select(self, run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> LogsSelection:
        root = self._root(repo_dir)
        tree = self._reader.run_tree(run_id, root)
        if tree is None:
            raise UnknownRunError(run_id, root)
        found = find_subtask(tree, card)
        if found is None:
            raise UnknownCardError(f"card {card!r} is not in run {run_id!r} (`unlit status {run_id}` lists the cards that are)")
        story, subtask = found
        step = next((item for item in subtask["phases"] if item["name"] == phase and item["kind"] == "deterministic"), None)
        if step is not None:
            steps = self._files.step_attempts(run_id, card, step["name"])
            n = select_step_attempt(subtask, step, sorted(steps), attempt)
            return step_selection(run_id, story, subtask, step, n, steps[n])
        chosen_phase, chosen_attempt = select_attempt(subtask, phase, attempt)
        return agent_selection(run_id, story, subtask, chosen_phase, chosen_attempt)

    def _stream(self, selection: LogsSelection, path: Path, offset: int, repo_dir: Path) -> Iterator[dict[str, object]]:
        cursor = offset
        while True:
            ended = self._end_status(selection, repo_dir)
            data = self._files.read_bytes(path, cursor)
            complete = utf8_complete_length(data)
            if complete:
                yield log_chunk(cursor, data[:complete])
                cursor += complete
                if ended is not None:
                    continue
            if ended is not None:
                if data:
                    yield log_chunk(cursor, data)
                yield {"event": "end", "status": ended}
                return
            if not self._polls.wait():
                return

    def _end_status(self, selection: LogsSelection, repo_dir: Path) -> str | None:
        root = self._root(repo_dir)
        tree = self._reader.run_tree(selection.run_id, root)
        if tree is None:
            raise UnknownRunError(selection.run_id, root, gone=True)
        found = find_subtask(tree, selection.card)
        if found is None:
            raise UnknownCardError(f"card {selection.card!r} is not in run {selection.run_id!r} any more")
        _, subtask = found
        phase = next((item for item in subtask["phases"] if item["name"] == selection.phase), None)
        if phase is None:
            raise UnknownPhaseError(f"card {selection.card!r} has no phase {selection.phase!r} any more")
        if selection.deterministic:
            steps = self._files.step_attempts(selection.run_id, selection.card, selection.phase)
            return step_end_status(subtask, phase, selection.attempt, sorted(steps))
        return attempt_end_status(phase, selection.card, selection.attempt)
```

- [ ] **Step 10: Add the follow branch to the controller**

In `unlit/modules/runstore/application/controller.py`: add `from collections.abc import Iterator` at the top; add `LogsBroken` and `LogsFollowing` to the contract import. Replace the `logs` method with:

```python
    def logs(self, cmd: ShowLogs) -> LogsResult:
        try:
            if cmd.since_offset is not None and not cmd.follow:
                raise CliError("--since-offset needs --follow: it resumes a stream, and without --follow there is no stream")
            if cmd.follow:
                hello, lines = self._logs.follow(cmd.run_id, cmd.card, cmd.phase, cmd.attempt, cmd.since_offset or 0, cmd.repo_dir)
                return LogsFollowing(hello, _until_refused(lines))
            data = self._logs.show(cmd.run_id, cmd.card, cmd.phase, cmd.attempt, cmd.repo_dir)
        except _REFUSED as error:
            return LogsRefused(kind=type(error).__name__, message=str(error))
        return LogsShown(data)
```

and append at module level, after the class:

```python


def _until_refused(lines: Iterator[dict[str, object]]) -> Iterator[dict[str, object] | LogsBroken]:
    try:
        yield from lines
    except _REFUSED as error:
        yield LogsBroken(kind=type(error).__name__, message=str(error))
```

- [ ] **Step 11: Wire `SleepingPolls`**

In `unlit/bootstrap/app.py`: add `from unlit.modules.runstore.adapters.sleeping_polls import SleepingPolls` (sorted), and add `polls=SleepingPolls(),` to the `LogsService(...)` call after `folders=folders,`.

- [ ] **Step 12: Run the use-case tests**

Run: `uv run pytest tests/modules/runstore -q`
Expected: all pass.

- [ ] **Step 13: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 14: Commit**

```bash
git add unlit/infra/sleeper.py unlit/modules/runstore/application/ports/polls.py unlit/modules/runstore/adapters/sleeping_polls.py \
  unlit/modules/runstore/application/services/logs_service.py unlit/modules/runstore/application/controller.py \
  unlit/modules/runstore/contract unlit/bootstrap/app.py tests/fakes/fake_polls.py \
  tests/modules/runstore/adapters/test_sleeping_polls.py tests/modules/runstore/application/helpers.py \
  tests/modules/runstore/application/test_logs.py
git commit -m "runstore: logs --follow: Polls and SleepingPolls, LogsService.follow and its stream, LogsFollowing and LogsBroken (d47a4cd8)"
```

---

### Task 4: The terminal helpers, the `logs` command and the acceptance proof (B7, B8, B9's `_cli`, B10)

**Files:**
- Modify: `unlit/cli/terminal.py`
- Create: `unlit/cli/commands/logs.py`
- Modify: `tests/cli/conftest.py`
- Modify: `tests/cli/test_terminal.py`
- Create: `tests/cli/commands/test_logs.py`
- Modify: `unlit/bootstrap/app.py` (`_cli` and imports)
- Create: `tests/acceptance/test_logs.py`

**Interfaces:**
- Consumes: `runstore_controller(ctx)` (`unlit/cli/dependencies.py`), `engine_show`, `engine_fail`, `EXIT_ERROR`, `_engine_text` (all in `terminal.py`); contract `ShowLogs`, `LogsShown`, `LogsFollowing`, `LogsBroken`, `LogsRefused`.
- Produces: `stream_line(obj: Mapping[str, object]) -> None`; `silence_stdout() -> None`; `stream_fail(command: str, message: str) -> NoReturn` in `unlit/cli/terminal.py`; `unlit.cli.commands.logs.register(cli: typer.Typer) -> None`. Card 03.2.5.6 (`watch`) reuses the three helpers.

- [ ] **Step 1: Check the placements**

Run:
```bash
for p in unlit/cli/commands/logs.py tests/cli/commands/test_logs.py tests/acceptance/test_logs.py; do uv run xarch where $p | head -3; done
```
Expected: `cli/`, rendering tier, acceptance tier.

- [ ] **Step 2: Write the failing terminal tests**

In `tests/cli/test_terminal.py`: change the imports to

```python
import io
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
import typer

from unlit.cli.terminal import (
    EXIT_ERROR,
    engine_fail,
    engine_show,
    fail,
    refuse,
    render,
    show,
    silence_stdout,
    stream_fail,
    stream_line,
)
```

and append:

```python
def test_stream_line(capsys):
    stream_line({"text": "café\n", "path": Path("/x/stdout.log"), "offset": 3})
    assert capsys.readouterr().out == '{"offset":3,"path":"/x/stdout.log","text":"caf\\u00e9\\n"}\n'


def test_stream_fail(capsys):
    with pytest.raises(typer.Exit) as caught:
        stream_fail("logs", "m")
    captured = capsys.readouterr()
    assert (captured.out, captured.err, caught.value.exit_code) == ("", "unlit logs: m\n", 3)


def _no_descriptor(monkeypatch: pytest.MonkeyPatch) -> object:
    stream = io.StringIO()
    monkeypatch.setattr(sys, "stdout", stream)
    silence_stdout()
    stream.write("kept\n")
    return stream.getvalue()


def _a_pipe(monkeypatch: pytest.MonkeyPatch) -> object:
    read_end, write_end = os.pipe()
    stream = os.fdopen(write_end, "w")
    monkeypatch.setattr(sys, "stdout", stream)
    silence_stdout()
    stream.write("lost\n")
    stream.flush()
    stream.close()
    with os.fdopen(read_end, "rb") as reader:
        return reader.read()


@pytest.mark.parametrize("case, observed", [
    pytest.param(_no_descriptor, "kept\n", id="no-descriptor"),
    pytest.param(_a_pipe, b"", id="a-pipe"),
])
def test_silence_stdout(monkeypatch, case, observed):
    assert case(monkeypatch) == observed
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/cli/test_terminal.py -q`
Expected: collection error, `ImportError: cannot import name 'silence_stdout'`.

- [ ] **Step 4: Add the helpers**

In `unlit/cli/terminal.py`: change the imports to

```python
import json
import os
import sys
from collections.abc import Mapping
from typing import NoReturn

import typer
```

and append at the end of the file:

```python


def stream_line(obj: Mapping[str, object]) -> None:
    """Print one stream line: `obj` as one line of compact JSON with sorted keys, a value JSON has no type for printed as
    its `str()`, flushed at once so a reader of a pipe gets it as it is written."""
    typer.echo(_engine_text(dict(obj), False))


def silence_stdout() -> None:
    """Point the file descriptor behind `sys.stdout` at `/dev/null`, so the interpreter's own flush at exit raises no
    second `BrokenPipeError` once the reader has closed the pipe. A stdout with no descriptor is left alone."""
    try:
        descriptor = sys.stdout.fileno()
    except (OSError, ValueError):
        return
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, descriptor)
    os.close(devnull)


def stream_fail(command: str, message: str) -> NoReturn:
    """End a stream that can no longer print an envelope: `unlit <command>: <message>` on stderr, then exit with
    `EXIT_ERROR`."""
    typer.echo(f"unlit {command}: {message}", err=True)
    raise typer.Exit(EXIT_ERROR)
```

- [ ] **Step 5: Run the terminal tests**

Run: `uv run pytest tests/cli/test_terminal.py -q`
Expected: all pass.

- [ ] **Step 6: Write the failing command test**

In `tests/cli/conftest.py`: add `from unlit.cli.commands import logs as logs_commands` after the `issues_commands` import (sorted), and `logs_commands.register(cli)` after `events_commands.register(cli)`.

Create `tests/cli/commands/test_logs.py`:

```python
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import LogsBroken, LogsFollowing, LogsRefused, LogsShown, ShowLogs

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"


def _echo(cmd: ShowLogs) -> LogsShown:
    return LogsShown({
        "run_id": cmd.run_id, "card": cmd.card, "phase": cmd.phase, "attempt": cmd.attempt, "follow": cmd.follow,
        "since_offset": cmd.since_offset, "repo_dir": cmd.repo_dir, "text": "line\n",
    })


def _refused(cmd: ShowLogs) -> LogsRefused:
    return LogsRefused("CliError", SINCE_NEEDS_FOLLOW)


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _echo, ["logs", "run-a", "card-1"], 0,
        '{"data":{"attempt":null,"card":"card-1","follow":false,"phase":null,"repo_dir":".","run_id":"run-a",'
        '"since_offset":null,"text":"line\\n"},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _echo, ["logs", "run-a", "card-1", "--pretty"], 0,
        '{\n  "data": {\n    "attempt": null,\n    "card": "card-1",\n    "follow": false,\n    "phase": null,\n'
        '    "repo_dir": ".",\n    "run_id": "run-a",\n    "since_offset": null,\n    "text": "line\\n"\n  },\n'
        '  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["logs", "run-a", "card-1", "--since-offset", "0"], 3,
        '{"error":{"message":"' + SINCE_NEEDS_FOLLOW + '","type":"CliError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["logs", "run-a", "card-1", "--since-offset", "0", "--pretty"], 3,
        '{\n  "error": {\n    "message": "' + SINCE_NEEDS_FOLLOW + '",\n    "type": "CliError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo,
        ["logs", "run-a", "card-1", "--phase", "implement", "--attempt", "2", "--follow", "--since-offset", "0", "--repo-dir", "~/x"],
        0,
        '{"data":{"attempt":2,"card":"card-1","follow":true,"phase":"implement","repo_dir":"~/x","run_id":"run-a",'
        '"since_offset":0,"text":"line\\n"},"ok":true}\n',
        id="arguments-reach-the-controller",
    ),
])
def test_logs_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(logs=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


@pytest.mark.parametrize("args", [
    pytest.param(["logs", "run-a"], id="missing-card"),
    pytest.param(["logs", "run-a", "card-1", "--attempt", "x"], id="attempt-not-an-integer"),
    pytest.param(["logs", "run-a", "card-1", "--since-offset", "x"], id="since-offset-not-an-integer"),
    pytest.param(["logs", "run-a", "card-1", "--nope"], id="unknown-option"),
])
def test_a_usage_error_never_reaches_the_controller(client, args):
    runstore = Mock()
    result = client(runstore=runstore)(args)
    assert (result.exit_code, runstore.logs.called) == (2, False)


HELLO = {"event": "logs", "schema": 1, "path": "/r/stdout.log", "offset": 0}
HELLO_LINE = '{"event":"logs","offset":0,"path":"/r/stdout.log","schema":1}\n'
CHUNK = {"offset": 0, "text": "café\n"}
CHUNK_LINE = '{"offset":0,"text":"caf\\u00e9\\n"}\n'
MORE = {"offset": 6, "text": "more\n"}
MORE_LINE = '{"offset":6,"text":"more\\n"}\n'
END = {"event": "end", "status": "ok"}
END_LINE = '{"event":"end","status":"ok"}\n'
GONE = "run 'run-a' is not in the projection for /w any more"


def _lines(*items: object, then: BaseException | None = None):
    def answer(cmd: ShowLogs) -> LogsFollowing:
        def lines():
            yield from items
            if then is not None:
                raise then
        return LogsFollowing(HELLO, lines())
    return answer


@pytest.mark.parametrize("answer, extra, code, out, err", [
    pytest.param(_lines(CHUNK, MORE, END), [], 0, HELLO_LINE + CHUNK_LINE + MORE_LINE + END_LINE, "", id="hello-chunks-end"),
    pytest.param(
        _lines(CHUNK, MORE, END), ["--pretty"], 0, HELLO_LINE + CHUNK_LINE + MORE_LINE + END_LINE, "",
        id="pretty-changes-no-stream-byte",
    ),
    pytest.param(
        _lines(CHUNK, LogsBroken("UnknownRunError", GONE), MORE), [], 3, HELLO_LINE + CHUNK_LINE, f"unlit logs: {GONE}\n",
        id="broken",
    ),
    pytest.param(_lines(CHUNK, then=KeyboardInterrupt()), [], 0, HELLO_LINE + CHUNK_LINE, "", id="ctrl-c"),
    pytest.param(_lines(then=BrokenPipeError()), [], 0, HELLO_LINE, "", id="closed-pipe-after-hello"),
    pytest.param(_lines(CHUNK, END, then=BrokenPipeError()), [], 0, HELLO_LINE + CHUNK_LINE + END_LINE, "", id="closed-pipe-on-end"),
])
def test_logs_streams(client, answer, extra, code, out, err):
    result = client(runstore=Mock(logs=answer))(["logs", "run-a", "card-1", "--follow", *extra])
    assert (result.exit_code, result.stdout, result.stderr) == (code, out, err)
```

- [ ] **Step 7: Run it to see it fail**

Run: `uv run pytest tests/cli -q`
Expected: collection error, `ImportError: cannot import name 'logs' from 'unlit.cli.commands'`.

- [ ] **Step 8: Create the command**

Create `unlit/cli/commands/logs.py`:

```python
from collections.abc import Iterator
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show, silence_stdout, stream_fail, stream_line
from unlit.modules.runstore.contract import LogsBroken, LogsFollowing, LogsRefused, LogsShown, ShowLogs


def logs(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The run to read."),
    card: str = typer.Argument(..., metavar="CARD", help="The subtask card id."),
    phase: str | None = typer.Option(None, "--phase", help="Which phase. Defaults to the last one with attempts."),
    attempt: int | None = typer.Option(None, "--attempt", help="Which attempt. Defaults to the highest recorded."),
    follow: bool = typer.Option(
        False,
        "--follow",
        help=(
            "Keep printing the attempt's stdout as it grows, one JSON object"
            " per line; once the attempt is over and the file stops growing,"
            ' print {"event":"end","status":...} and exit 0.'
        ),
    ),
    since_offset: int | None = typer.Option(
        None,
        "--since-offset",
        metavar="BYTES",
        help="With --follow, start at this byte offset of the stdout file (default 0).",
    ),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is read."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Print one attempt's prompt, result and captured stdout/stderr.

    With --follow, print a hello line naming the attempt's stdout file and
    then its bytes as `{"offset", "text"}` lines, the existing content first
    and then each append. Once the attempt has a terminal status and the
    file has stopped growing, a last `{"event": "end", "status": ...}` line
    follows and the exit is 0. A refusal is still one envelope at exit 3,
    printed before any stream line.
    """
    match runstore_controller(ctx).logs(ShowLogs(run_id, card, phase, attempt, follow, since_offset, repo_dir)):
        case LogsShown(data):
            engine_show(data, pretty=pretty)
        case LogsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case LogsFollowing(hello, lines):
            _stream(hello, lines)


def _stream(hello: dict[str, object], lines: Iterator[dict[str, object] | LogsBroken]) -> None:
    try:
        stream_line(hello)
        for line in lines:
            if isinstance(line, LogsBroken):
                stream_fail("logs", line.message)
            stream_line(line)
    except KeyboardInterrupt:
        return
    except BrokenPipeError:
        silence_stdout()
        return


def register(cli: typer.Typer) -> None:
    """Add `logs` to `cli` as a top-level command."""
    cli.command()(logs)
```

- [ ] **Step 9: Run the CLI tests**

Run: `uv run pytest tests/cli -q`
Expected: all pass.

- [ ] **Step 10: Write the failing acceptance test**

Create `tests/acceptance/test_logs.py`:

```python
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"


def _nothing(tmp: Path) -> None:
    return None


def _repo(tmp: Path) -> None:
    (tmp / "repo").mkdir()


def _a_file(tmp: Path) -> None:
    (tmp / "f").write_text("x", encoding="utf-8")


def _newer_runs_db(tmp: Path) -> None:
    _repo(tmp)
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _scoped(tmp: Path) -> dict[str, object]:
    folder = tmp.resolve() / "repo"
    return _refused("UnknownRunError", f"run 'run-x' is not in the projection for {folder} (`unlit runs` lists the ones that are)")


def _repo_args(tmp: Path, *extra: str) -> list[str]:
    return ["logs", "run-x", "card-1", *extra, "--repo-dir", str(tmp / "repo")]


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, pretty, expected", [
    pytest.param(_repo, lambda t: _repo_args(t), False, _scoped, id="unknown-run"),
    pytest.param(_repo, lambda t: _repo_args(t, "--phase", "implement", "--attempt", "1"), False, _scoped, id="unknown-run-phase"),
    pytest.param(_repo, lambda t: _repo_args(t, "--follow"), False, _scoped, id="unknown-run-follow"),
    pytest.param(
        _a_file, lambda t: ["logs", "run-x", "card-1", "--repo-dir", str(t / "f")], False,
        lambda t: _refused("RepoDirError", f"--repo-dir {str(t / 'f')!r} is not a directory (resolved to {t.resolve() / 'f'})"),
        id="repo-dir-not-a-folder",
    ),
    pytest.param(
        _nothing, lambda t: ["logs", "run-x", "card-1", "--since-offset", "0"], False,
        lambda t: _refused("CliError", SINCE_NEEDS_FOLLOW), id="since-offset-without-follow",
    ),
    pytest.param(
        _nothing, lambda t: ["logs", "run-x", "card-1", "--follow", "--since-offset", "-1"], False,
        lambda t: _refused("CliError", "--since-offset must be 0 or more, got -1"), id="since-offset-negative",
    ),
    pytest.param(_repo, lambda t: _repo_args(t, "--pretty"), True, _scoped, id="pretty"),
    pytest.param(
        _newer_runs_db, lambda t: _repo_args(t), False,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_logs(client, settings, tmp_path, prepare, args, pretty, expected):
    prepare(tmp_path)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (3, printed + "\n")
    assert set(json.loads(result.stdout)) == {"ok", "error"}
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)
    assert (settings.data_dir / "runs").exists() is False


@pytest.mark.parametrize("args", [
    pytest.param(["logs", "run-x"], id="missing-card"),
    pytest.param(["logs", "run-x", "card-1", "--attempt", "x"], id="attempt-not-an-integer"),
    pytest.param(["logs", "run-x", "card-1", "--since-offset", "x"], id="since-offset-not-an-integer"),
    pytest.param(["logs", "run-x", "card-1", "--nope"], id="unknown-option"),
])
def test_logs_usage_errors(client, settings, args):
    before = _snapshot(settings.data_dir)
    result = client(args)
    assert (result.exit_code, _snapshot(settings.data_dir)) == (2, before)


HELP = (
    "Print one attempt's prompt, result and captured stdout/stderr.",
    "With --follow, print a hello line naming the attempt's stdout file and then its bytes as",
    "A refusal is still one envelope at exit 3, printed before any stream line.",
    "The run to read.",
    "The subtask card id.",
    "Which phase. Defaults to the last one with attempts.",
    "Which attempt. Defaults to the highest recorded.",
    "Keep printing the attempt's stdout as it grows, one JSON object per line;",
    "With --follow, start at this byte offset of the stdout file (default 0).",
    "The repository whose projection is read.",
    "Indent the JSON envelope.",
    "RUN_ID",
    "CARD",
    "BYTES",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_logs_help_is_am_s(client):
    own, root = _flat(client(["logs", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\blogs\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
```

- [ ] **Step 11: Run it to see it fail**

Run: `uv run pytest tests/acceptance/test_logs.py -q`
Expected: FAIL: every `test_logs` row exits 2 (`No such command 'logs'`).

- [ ] **Step 12: Register the command in the app**

In `unlit/bootstrap/app.py`: add `from unlit.cli.commands import logs as logs_commands` after the `issues_commands` import, and in `_cli()` add `logs_commands.register(cli)` on the line after `events_commands.register(cli)`.

- [ ] **Step 13: Run the acceptance test**

Run: `uv run pytest tests/acceptance/test_logs.py -q`
Expected: all pass. If `test_logs_help_is_am_s` lists a missing phrase, print `client(["logs", "--help"]).stdout` and check how typer wrapped it; change only the test's phrase boundaries (never the help text, which is `am`'s verbatim).

- [ ] **Step 14: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 15: Commit**

```bash
git add unlit/cli/terminal.py unlit/cli/commands/logs.py unlit/bootstrap/app.py tests/cli/conftest.py \
  tests/cli/test_terminal.py tests/cli/commands/test_logs.py tests/acceptance/test_logs.py
git commit -m "logs: the command, stream_line/silence_stdout/stream_fail, registered beside events (d47a4cd8)"
```

---

### Task 5: The test maps and the README

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md`
- Modify: `docs/project/engine-test-map/test_cli_read_only.md`
- Modify: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: every test name of Tasks 1-4 (listed in the rows below).
- Produces: no code.

- [ ] **Step 1: Add the findings to `test_cli.md`**

In `docs/project/engine-test-map/test_cli.md`, after finding 18 (the line ending `Story S6's outside proof closes it, as it closes Findings 7 and 14.`) and before `## Where each name went`, insert:

```markdown
19. `logs`' texts name `unlit status`/`unlit runs`, and its stderr prefix is `unlit logs:`, where `am` named
    `agent-manager` and `am` (design §5) (`IL::test_logs` rows `unknown-run`, `unknown-card`; `TL::test_stream_fail`).
    None, by design.
20. A `LogsSelection` with neither an attempt row nor a step folder cannot be built (its `attempt` is always an `int`), so
    `am`'s two `CliError`s for it (`cli.py:2954`, `:3145`) are gone with the tests that built one by hand (`:7360`,
    `:8235` row `no-attempt-key`). Flagged for the maintainer.
21. The poll bound is the `Polls` port (`SleepingPolls(max_polls=…)`) instead of the module attributes
    `WATCH_MAX_POLLS`/`_watch_sleep`; `POLL_SECONDS` is still 0.25 (`PL::test_sleeping_polls`). None, by design.
22. A closed pipe is proved by the lines iterator raising `BrokenPipeError` (`CL::test_logs_streams` rows
    `closed-pipe-after-hello`, `closed-pipe-on-end`), not by the write raising it, since no product function may be
    patched; both reach the same `except`. None, by design.
23. No acceptance test shows a recorded attempt or a stream through the real wiring, because no command writes `runs.db`
    until milestone 5. `XL::test_logs` proves the wiring on refusal paths; `RL`, `FL`, `IL`, `CL` prove the rest. Story
    S6's outside proof closes it, as it closes Findings 7, 14 and 18.
24. `step_end_status`'s two tests were marked `milestone 5`; the function comes over with this card, so they are mapped
    (`LL::test_step_end_status`, `LL::test_step_end_status_refuses_an_attempt_no_longer_on_disk`). None, by design.
```

- [ ] **Step 2: Add the names to `## Where each name went`**

Append these rows at the end of that table (after `| \`events\` (the command) | \`unlit/cli/commands/events.py\` |`):

```markdown
| `find_subtask`, `select_attempt`, `select_step_attempt`, `step_end_status`, `logs_payload`, `step_logs_payload`, `read_artifact`'s shaping | `unlit/modules/runstore/application/logic/logs.py` (`logs_payload` serves both; `artifact_paths` names the four artifacts) |
| `read_artifact`'s reading, `_read_log_bytes`, `paths.recorded_attempts`/`attempt_path` (for `logs`) | `LocalAttemptFiles` (`read_text`, `read_bytes`, `step_attempts`) |
| `LogsSelection` | `unlit/modules/runstore/domain/logs_selection.py`; `followed_path` is its `stdout_path` |
| `select_logs`, `logs_for`, `logs_follow_for`, `logs_end_status`, `_follow_logs` | `LogsService` (`show`, `follow`, its stream) + `DbLogsReader.run_tree` (`_project_run` for `logs`) + `attempt_end_status` |
| `_utf8_complete_length`, `_logs_hello` | `utf8_complete_length`, `logs_hello` (and `log_chunk`) in `application/logic/logs.py` |
| `WATCH_POLL_SECONDS`, `WATCH_MAX_POLLS`, `_watch_sleep` | `SleepingPolls`, `POLL_SECONDS` (`adapters/sleeping_polls.py`) behind the `Polls` port |
| `_emit_stream_line`, `_silence_stdout`, `_stream_logs`'s stderr line | `stream_line`, `silence_stdout`, `stream_fail` in `unlit/cli/terminal.py` |
| `_stream_logs` | the `logs` command's follow branch (`unlit/cli/commands/logs.py`) |
| `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError` | `unlit/modules/runstore/domain/errors.py` |
| `verify_step.STDOUT_LOG`, `STDERR_LOG` | `STDOUT_LOG`, `STDERR_LOG` in `unlit/modules/runstore/domain/store_layout.py` |
| `HANDLED` (for `logs`) | `RunstoreController.logs`'s refused errors, before the stream and as its `LogsBroken` |
| `logs` (the command) | `unlit/cli/commands/logs.py` |
```

- [ ] **Step 3: Add the abbreviations**

In `## Tests`, after the sentence ending `` `CE` is `tests/cli/commands/test_events.py`; `XE` is `tests/acceptance/test_events.py`. `` add a new line:

```markdown
For `logs`: `DL` is `tests/modules/runstore/domain/test_errors.py`; `LL` is
`tests/modules/runstore/application/logic/test_logs.py`; `RL` is `tests/modules/runstore/adapters/test_db_logs_reader.py`;
`FL` is `tests/modules/runstore/adapters/test_local_attempt_files.py`; `PL` is
`tests/modules/runstore/adapters/test_sleeping_polls.py`; `IL` is `tests/modules/runstore/application/test_logs.py`;
`TL` is `tests/cli/test_terminal.py`; `CL` is `tests/cli/commands/test_logs.py`; `XL` is `tests/acceptance/test_logs.py`.
```

- [ ] **Step 4: Replace the rows**

In the `## Tests` table, replace each row whose first cell is the `am` test below with the row given (match the row by its first cell; leave every other row alone):

```markdown
| `test_the_payload_names_the_story_that_actually_owns_the_card:780` | reshaped | `LL::test_find_subtask`, `LL::test_logs_payload` | row `owning-story`; `story_id` comes from the selection |
| `test_the_payload_reads_the_three_artifacts_off_disk:798` | reshaped | `LL::test_logs_payload`, `FL::test_read_text` | row `agent`; row `present` |
| `test_a_missing_file_and_a_null_path_are_both_absent_not_a_refusal:821` | reshaped | `LL::test_logs_payload`, `FL::test_read_text` | rows `agent-stdout-absent`, `null-path-is-absent`; row `missing` |
| `test_an_empty_artifact_is_present_with_empty_text:838` | reshaped | `LL::test_logs_payload`, `FL::test_read_text` | row `empty-text-is-present`; row `empty` |
| `test_a_recorded_path_that_names_a_directory_reads_as_absent:853` | reshaped | `FL::test_read_text` | row `a-folder` |
| `test_an_unreadable_artifact_reads_as_absent_rather_than_raising:867` | reshaped | `FL::test_read_text` | row `unreadable` (mode `000`, as `am` makes it); row `a-dead-link` |
| `test_a_result_json_that_is_not_valid_json_comes_back_as_raw_text:881` | reshaped | `FL::test_read_text` | row `bad-json-is-raw` |
| `test_undecodable_bytes_in_an_artifact_are_replaced_not_raised:892` | reshaped | `FL::test_read_text` | row `bad-utf8-replaced` |
| `test_the_logs_payload_survives_render_with_its_paths_and_newlines:905` | reshaped | `LL::test_the_logs_payload_survives_the_engine_text`, `CL::test_logs_renders_the_controllers_answer` | row `shown` |
| `test_logs_with_no_flags_reports_the_latest_attempt_of_the_latest_phase:6960` | reshaped | `IL::test_logs`, `LL::test_select_attempt` | row `latest`; row `latest-of-last-phase-with-attempts` |
| `test_logs_phase_and_attempt_together_select_an_earlier_attempt:6983` | reshaped | `IL::test_logs`, `LL::test_select_attempt` | row `earlier-attempt`; row `phase-and-attempt` |
| `test_logs_reports_an_attempt_whose_stdout_was_never_written:7010` | reshaped | `IL::test_logs`, `LL::test_logs_payload` | row `stdout-never-written`; row `agent-stdout-absent` |
| `test_logs_for_an_unknown_run_is_an_envelope:7029` | reshaped | `IL::test_logs` | rows `unknown-run`, `follow-unknown-run` (the text names `unlit runs`, Finding 19) |
| `test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope:7043` | reshaped | `IL::test_logs` | rows `unknown-card`, `follow-unknown-card` |
| `test_logs_for_an_unknown_phase_or_attempt_is_an_envelope:7058` | reshaped | `IL::test_logs`, `LL::test_select_attempt` | rows `unknown-phase`, `unknown-attempt`; rows `unknown-phase`, `unknown-attempt` |
| `test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope:7076` | reshaped | `IL::test_logs`, `XL::test_logs` | row `repo-dir-not-a-folder` (the reader never asked); row `repo-dir-not-a-folder` |
| `test_logs_writes_nothing:7114` | reshaped | `RL::test_reading_writes_nothing`, `FL::test_read_text`, `FL::test_read_bytes`, `FL::test_step_attempts`, `XL::test_logs` | tables and files unchanged with a lease planted; nothing created on any row |
| `test_logs_for_a_deterministic_phase_reads_its_highest_attempt_off_disk:7154` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt`, `FL::test_step_attempts` | rows `deterministic-highest`, `deterministic-earlier`; row `highest`; row `contiguous` |
| `test_logs_for_a_deterministic_phase_reports_a_missing_log_file_as_absent:7197` | reshaped | `IL::test_logs`, `LL::test_logs_payload` | row `deterministic-missing-stderr`; row `step-stderr-absent` |
| `test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope:7219` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt` | row `deterministic-nothing-on-disk`; row `none-recorded` |
| `test_logs_for_a_deterministic_phase_names_the_attempts_it_has:7241` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt` | row `deterministic-unknown-attempt`; rows `not-recorded-7`, `not-recorded-0` |
| `test_logs_for_a_deterministic_phase_with_no_runs_directory_creates_nothing:7259` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt`, `FL::test_step_attempts` | row `deterministic-nothing-on-disk`; row `numbered-none`; row `no-runs-folder` (`runs/` still absent) |
| `test_logs_with_no_flags_still_skips_a_deterministic_phase_with_logs_on_disk:7283` | reshaped | `IL::test_logs` | row `no-flags-skips-deterministic` |
| `test_logs_for_a_deterministic_phase_writes_nothing:7300` | reshaped | `RL::test_reading_writes_nothing`, `FL::test_step_attempts` | nothing created on any row |
| `test_logs_without_follow_unchanged:7321` | reshaped | `IL::test_logs` | row `latest` |
| `test_select_logs_names_the_file_a_follow_reads:7339` | reshaped | `LL::test_a_selection`, `IL::test_logs_follows` | the followed file is `stdout_path`; rows `hello-and-backlog`, `deterministic-follows-stdout-log` |
| `test_logs_selection_without_attempt_or_step_names_nothing:7360` | left | | the selection it builds cannot be built (Finding 20) |
| `test_utf8_complete_length_holds_back_only_a_truncated_tail:7392` | moved | `LL::test_utf8_complete_length` | every `am` row |
| `test_utf8_complete_length_never_holds_back_invalid_bytes:7400` | moved | `LL::test_utf8_complete_length` | rows `invalid-ff`, `invalid-c0`, `stray-continuations`, `one-stray-continuation` |
| `test_read_log_bytes_reads_from_the_offset:7406` | reshaped | `FL::test_read_bytes` | rows `from-0`, `from-4`, `at-the-end`, `past-the-end` |
| `test_read_log_bytes_is_empty_for_anything_unreadable:7416` | reshaped | `FL::test_read_bytes` | rows `missing`, `a-folder`; nothing created; a `None` path never reaches the port (B2) |
| `test_logs_follow_hello_shape:7466` | reshaped | `IL::test_logs_follows`, `CL::test_logs_streams` | row `hello-and-backlog`; rows `hello-chunks-end`, `pretty-changes-no-stream-byte` |
| `test_logs_follow_streams_backlog_with_offsets:7487` | reshaped | `IL::test_logs_follows` | row `hello-and-backlog` |
| `test_logs_follow_multibyte_not_split:7503` | reshaped | `IL::test_logs_follows` | row `multibyte-not-split` |
| `test_logs_follow_since_offset_resumes:7528` | reshaped | `IL::test_logs_follows` | row `since-offset-resumes` |
| `test_logs_follow_picks_up_appended_data:7541` | left | `IL::test_logs_follows`, `PL::test_sleeping_polls` | `logs` half: row `picks-up-appended` (two waits, no repeat, no `end`); `watch`: card 03.2.5.6 |
| `test_logs_follow_waits_for_missing_file:7565` | reshaped | `IL::test_logs_follows` | row `waits-for-missing-file` |
| `test_logs_follow_deterministic_phase_follows_stdout_log:7591` | reshaped | `IL::test_logs_follows` | row `deterministic-follows-stdout-log` |
| `test_logs_follow_writes_nothing:7605` | left | `RL::test_reading_writes_nothing`, `FL::test_read_bytes`, `FL::test_step_attempts` | `logs` half: nothing created; `watch`: card 03.2.5.6 |
| `test_logs_follow_since_offset_beyond_end_waits:7647` | reshaped | `IL::test_logs_follows` | row `since-offset-beyond-end-waits` |
| `test_logs_follow_truncated_file_emits_nothing_new:7675` | reshaped | `IL::test_logs_follows` | row `truncated-emits-nothing-new` |
| `test_logs_follow_invalid_bytes_keep_byte_offsets:7700` | reshaped | `IL::test_logs_follows` | row `invalid-bytes-keep-offsets` |
| `test_logs_follow_refusals:7783` | reshaped | `IL::test_logs`, `XL::test_logs` | rows `since-offset-without-follow-0`, `since-offset-without-follow-negative`, `follow-since-offset-negative`, `follow-deterministic-none`, `follow-no-stdout-path`; rows `since-offset-without-follow`, `since-offset-negative` |
| `test_logs_follow_ctrl_c_exits_zero:7808` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `ctrl-c`; row `ctrl-c-in-a-wait` |
| `test_logs_follow_closed_pipe_exits_zero_quietly:7824` | left | `CL::test_logs_streams` | `logs` half: row `closed-pipe-after-hello` (Finding 22); `watch`: card 03.2.5.6 |
| `test_logs_follow_mid_stream_error_goes_to_stderr:7845` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `broken`; row `read-raises` |
| `test_step_end_status:7903` | moved | `LL::test_step_end_status` | the nine rows and ids (Finding 24) |
| `test_step_end_status_refuses_an_attempt_no_longer_on_disk:7912` | moved | `LL::test_step_end_status_refuses_an_attempt_no_longer_on_disk` | both rows (Finding 24) |
| `test_logs_follow_ends_on_terminal_status:7980` | left | `IL::test_logs_follows` | `logs` half: rows `ends-on-ok`, `ends-on-schema_invalid`, `ends-on-gate_failed`, `ends-on-harness_error`; `watch`: card 03.2.5.6 |
| `test_logs_follow_checks_status_before_the_read_it_applies_to:8008` | left | `IL::test_logs_follows` | `logs` half: row `status-before-read`; `watch`: card 03.2.5.6 |
| `test_logs_follow_already_complete_file_ends_without_waiting:8050` | reshaped | `IL::test_logs_follows`, `CL::test_logs_streams` | row `complete-file-ends-without-waiting` (zero waits); row `pretty-changes-no-stream-byte` |
| `test_logs_follow_started_attempt_never_ends_on_poll_bound:8072` | left | `IL::test_logs_follows` | `logs` half: row `started-never-ends-on-poll-bound`; `watch`: card 03.2.5.6 |
| `test_logs_follow_terminal_missing_file_ends:8090` | reshaped | `IL::test_logs_follows` | row `terminal-missing-file-ends` |
| `test_logs_follow_terminal_flushes_partial_utf8_tail:8104` | reshaped | `IL::test_logs_follows` | row `terminal-flushes-partial-utf8` |
| `test_logs_follow_since_offset_at_eof_on_terminal_attempt:8123` | reshaped | `IL::test_logs_follows` | rows `since-offset-at-eof`, `since-offset-past-eof` |
| `test_logs_follow_deterministic_phase_end_status:8152` | left | `IL::test_logs_follows` | `logs` half: rows `deterministic-latest-done`, `deterministic-latest-failed`, `deterministic-superseded`, `deterministic-latest-pending`, `deterministic-latest-started`; `watch`: card 03.2.5.6 |
| `test_logs_follow_relookup_lost_attempt_errors:8180` | left | `IL::test_logs_follows` | `logs` half: row `run-gone`; `watch`: card 03.2.5.6 |
| `test_logs_end_status_refuses_what_it_can_no_longer_find:8235` | reshaped | `IL::test_logs_follows`, `LL::test_attempt_end_status` | rows `run-gone`, `card-gone`, `phase-gone`, `attempt-gone`, `step-folder-gone`, `repo-dir-gone`; row `gone`; row `no-attempt-key` cannot be built (Finding 20) |
| `test_logs_follow_ends_with_the_followed_attempts_own_status:8258` | reshaped | `IL::test_logs_follows`, `LL::test_attempt_end_status` | rows `followed-older-attempt`, `followed-latest-attempt`; row `keyed-by-n-not-latest` |
| `test_logs_follow_closed_pipe_on_end_exits_zero_quietly:8276` | left | `CL::test_logs_streams` | `logs` half: row `closed-pipe-on-end` (Finding 22); `watch`: card 03.2.5.6 |
| `test_logs_follow_ctrl_c_during_drain_exits_zero:8298` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `ctrl-c`; row `ctrl-c-during-drain` |
| `test_readers_never_take_a_lease_or_a_lock:12064` | left | `R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing`, `RL::test_reading_writes_nothing` | the status and `runs` halves; `logs` half: `RL::test_reading_writes_nothing`; the dry run: milestone 5 |
| `test_logs_hello_stays_schema_1:12701` | moved | `LL::test_logs_hello_stays_schema_1` | |
```

- [ ] **Step 5: Update `test_cli_read_only.md`**

In `docs/project/engine-test-map/test_cli_read_only.md`:

- Change the header line to: ``Source: `am` at `74cc2a0`, `tests/test_cli_read_only.py`. Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`.``
- After finding 4, add:

```markdown
5. No acceptance test shows a recorded attempt or a stream through the real wiring; see
   [test_cli.md, Finding 23](test_cli.md#findings).
```

- Replace the `:174` row with:

```markdown
| `test_logs_on_an_unknown_repo_refuses_and_creates_nothing:174` | reshaped | `XL::test_logs`, `RL::test_with_no_database_nothing_is_created` | rows `unknown-run`, `unknown-run-phase`, `unknown-run-follow` (an existing folder; the scoped text); nothing created |
```

- Replace the `:351` row's note so the row reads:

```markdown
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written:351` | left | `R::test_a_project_sees_only_its_own_runs`, `R::test_reading_writes_nothing`, `RL::test_other_runs_read_as_none`, `IL::test_logs` | the status row; `logs` half: `RL::test_other_runs_read_as_none` row `another-projects-run`, `IL::test_logs` row `unknown-run`; `resume`, `reset`, `cancel`, `pause`: milestone 5 |
```

(Keep the tail of the existing `:351` note after `pause` exactly as it was if it says more; only the `logs` part changes.)

- [ ] **Step 6: Check the maps**

Run:
```bash
grep -n 'card 03.2.5.5' docs/project/engine-test-map/ || echo "none left"
for f in test_cli.md test_cli_read_only.md; do
  echo "$f total=$(grep -c '^| `test_' docs/project/engine-test-map/$f) left=$(grep -c '^| `test_[^|]*| left |' docs/project/engine-test-map/$f)"
done
```
Expected: `none left`; `test_cli.md total=648 left=473`; `test_cli_read_only.md total=32 left=8`. If the numbers differ, find the row you missed or doubled (`grep -n ':7541\|:7605' ...`) before going on.

- [ ] **Step 7: Update `README.md`**

In `docs/project/engine-test-map/README.md`, in the milestone 2 table replace

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb` | 648 | 123 | 525 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb` | 32 | 23 | 9 | 0 |
```

with

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8` | 648 | 175 | 473 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8` | 32 | 24 | 8 | 0 |
```

(using the totals Step 6 printed: Mapped = total − left), and after item 138 (`138. As item 137. [test_cli_read_only.md, Finding 4](test_cli_read_only.md#findings)`) insert:

```markdown

**test_cli.md (card `d47a4cd8`)**

139. `logs`' texts name `unlit status`/`unlit runs`; the stderr prefix is `unlit logs:`. None, by design.
    [test_cli.md, Finding 19](test_cli.md#findings)
140. A `LogsSelection` with neither an attempt row nor a step folder cannot be built; `am`'s two errors for it are gone.
    Flagged for the maintainer. [test_cli.md, Finding 20](test_cli.md#findings)
141. The poll bound is the `Polls` port; `POLL_SECONDS` stays 0.25. None, by design.
    [test_cli.md, Finding 21](test_cli.md#findings)
142. A closed pipe is proved by the lines iterator raising `BrokenPipeError`. None, by design.
    [test_cli.md, Finding 22](test_cli.md#findings)
143. No acceptance test shows a recorded attempt or a stream through the real wiring. Story S6.
    [test_cli.md, Finding 23](test_cli.md#findings)
144. `step_end_status`'s two tests, once `milestone 5`, are mapped. None, by design.
    [test_cli.md, Finding 24](test_cli.md#findings)

**test_cli_read_only.md (card `d47a4cd8`)**

145. As item 143. [test_cli_read_only.md, Finding 5](test_cli_read_only.md#findings)
```

- [ ] **Step 8: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (docs only; nothing should change).

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_cli_read_only.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: logs rows of test_cli.md and test_cli_read_only.md mapped; findings 19-24 (d47a4cd8)"
```

---

## Self-review against the spec

**Coverage.** B1 → Task 1 (errors, `gone`, constants; `DL::test_the_logs_errors`). B2 → Task 1 (`LogsSelection`; `LL::test_a_selection`; the followed path is `stdout_path`, no extra property, so the strict "only forwards" check has nothing to find). B3 → Task 1, every function with its own `LL` test, plus `artifact_paths` (added so the service and the payload name the four artifacts once). B4 → Task 2 (`DbLogsReader`, `LocalAttemptFiles`, `RL` 11-16, `FL` 17-19) and Task 3 (`SleepingPolls`, `PL` 20). B5 → Task 2 (selection, `show`) and Task 3 (`follow`, the stream, the re-lookup). B6 → Task 2 (refusal first, one-shot) and Task 3 (`LogsFollowing`, `_until_refused`, `LogsBroken`). B7, B8 → Task 4. B9 → Tasks 2-4 (`_runstore` grows per task so the gates stay green; `_cli` in Task 4). B10 → `IL`, `CL`, `XL` rows. Test maps, findings 19-24, `README.md` → Task 5. Every `I` row the spec lists is in the table (Task 2: shown and one-shot refused; Task 3: follow refused, following, broken, interrupted).

**Deviations forced by the guards (`uv run xarch check --strict`), found by running the plan's code.** (1) The spec's `I` item 21 is one table; `scenario-coverage` reads every row of a `given`/`when`/`then` table as a literal `pytest.param` whose `then` names a `LogsResult` variant and allows no `if`/`try`/`for` in the body, so the `LogsShown` and `LogsRefused` rows (follow refusals included) stay in `test_logs`, and the rows that follow a stream, whose `then` is a `LogsFollowing`, are a second table `test_logs_follows` (columns `given, when, then, waits`) with the same row ids; the branches (draining a stream, the interrupt marker, wiring the fakes) are in module-level helpers. (2) `RepoReadService._root` is lifted into a base `RepoFolderService` that `LogsService` also extends: the `no-duplicates` guard refuses a copy, and `LogsService` has no use for `RepoReadService`'s clock and process table. `StatusService` and `RunsService` are unchanged in behaviour. (3) `SleepingPolls`' default `sleep` is `unlit.infra.sleeper.sleep` rather than `time.sleep`: the profile makes each `adapters/` file import something from `infra/`, `contract/` or an outside package, and the standard library is none of them. The spec's text (`sleep = time.sleep`) is the one place this plan departs from it, with the same behaviour.

**Other deviations, each small and stated.** `IL` row `since-offset-without-follow-negative` is the spec's `-5`; `IL` row `validation` raises a plain `ValueError` (the test may not build a pydantic error), so its `kind` is `ValueError`; `FL::test_read_text` adds a `a-dead-link` row; `FakePolls.waits` counts every call (so a bounded stream shows one more than its `True` waits); `PL::test_sleeping_polls` adds an `own-seconds` row; `CL` adds `test_a_usage_error_never_reaches_the_controller`, `XL` adds `test_logs_usage_errors` (the spec's `missing-card` row with three more usage errors).

**Placeholders.** None: every step shows its code or its exact edit.

**Types.** `LogsService(reader, files, folders)` in Task 2 becomes `(reader, files, folders, polls)` in Task 3, and both `helpers.py` and `bootstrap/app.py` are updated in the same task. `RunstoreController(..., logs=)` is updated in both builders in Task 2. `LogsResult` widens in Task 3 before the controller returns `LogsFollowing`. `FakeLogsReader.trees`, `FakeAttemptFiles.logs/steps/after_read`, `FakeRepoFolders.real` are the attributes the Task 3 actions mutate.
<!-- task-pipeline: validated -->
