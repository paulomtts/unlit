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
