# 03.5.8.1 runs: pause and cancel — design spec

Card `2dbf639c`, the first card of story S8 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Source: `am` at
`74cc2a0` (`/home/mtts/Code/agent-manager-pin`, read only): `src/agent_manager/cli.py` l. 150-168 (`NotRunningError`,
`DeadRunError`, `NotAcceptingError`) and l. 4199-4415 (`CONTROL_COMMANDS`, `_heartbeat_age`, `_controllable_lease`,
`CONTROL_SUBSUMES`, `_record_control`, `_effective_command`, `_control_message`, `request_control`, `_control`, `pause`,
`cancel`), and `control.lease_is_live` (`control.py` l. 69-80), already carried as `LeaseRow.is_live`. Tests: the 18
`request_control` rows of `am`'s `tests/test_cli.py` l. 10362-10781 (§7). Recordings that show the commands:
`tests/scenario/recordings/contract_pause.json`, `contract_cancel.json` (read only).

## 1. What this card delivers

`unlit pause RUN_ID` and `unlit cancel RUN_ID` record a request, for the process that holds the run's lease, to park
(pause) or close (cancel) the run at its next phase boundary. The command only records the request; the process holding
the lease applies it (that side, `LiveControl` and `RunRecords.controlled`, is already in `unlit`). SQLite is the only
channel.

1. **`runstore` gains the use case `RequestControl`** (contract command, two result variants, a controller method, a
   service, a port, a SQLite adapter, three errors and the pure rules). Recording a control request is a store write
   that must be one `BEGIN IMMEDIATE` transaction over `runs`, `projects`, `run_leases`, `run_controls` and `events`;
   P §6 (the table, row `runstore`) puts `control (leases, heartbeat, control requests)` in `runstore`, so the
   transaction lives there (§3 D1).
2. **`runs` gains `Pause` and `Cancel`**: contract commands `PauseRun` and `CancelRun`, result variants
   `ControlRequested` and `ControlRefused`, `RunsController.pause` and `.cancel`, a `ControlService`, the payload and
   message rule, and one method on the existing `RunRecords` port (`request_control`) with its fake (§3 D2).
3. **Two command files**, `unlit/cli/commands/pause.py` and `cancel.py`, mapping the result to the frozen envelope and
   exit codes (M l. 85-88), with their rendering tests.
4. **The composition root builds `runstore`'s new service** (the `RunstoreController` constructor gains it); nothing
   else in `unlit/bootstrap/` changes (§3 D3).
5. The 18 test-map rows of `test_cli.md`, its Findings, its `Where each name went` rows, and the README's milestone-5
   rows (§7).

Out of scope, each with the card that owns it:

- Building `RunsController` in `unlit/bootstrap/app.py`, adding `App.runs`, registering `pause` and `cancel` in
  `_cli()`, the adapter that implements `RunRecords` over `runstore`'s controller (including `request_control`'s
  translation), and the acceptance tests `tests/acceptance/test_pause.py` and `test_cancel.py`: card `67fd98f3`
  (03.5.8.6), whose card text is "wire `workflow` and `runs` into `unlit/bootstrap/app.py` so `unlit run`, `resume`,
  `pause`, `cancel`, `reset` work" (§3 D3, Findings 40 and 41).
- Applying a request inside a running run (`LiveControl`, `StopSignal.request`, parking and closing at a phase
  boundary): already in `unlit` (milestones 2 and 4, card run `0a562e16`).
- The run-level pause and cancel tests of `am` (`test_cli.py` l. 11116-11428: a paused card run parks, a cancelled one
  is closed, a resumed one paused mid-phase): they need `run` and `resume`, cards `37e1719b` (03.5.8.3) and `76c49443`
  (03.5.8.5); their rows stay `left`.
- `reset` (card `625b4209`), `resume` (card `37e1719b`), the write side's `HANDLED` envelope for `run` (card
  `76c49443`).
- The replay of `contract_pause` and `contract_cancel` (story S9).

## 2. Inherited constraints

- **Placement** follows the profile (`uv run xarch where <path>`), not `am`'s folders (M l. 54-57). Pure rules go to
  `domain/` or `application/logic/`; code that touches the store goes behind a port with an adapter; a sequence is a
  service (M l. 59-62, l. 81-84). Every path in §4 was checked with `xarch where`.
- **Another module is reached only through its `contract/`**, by a port of this module with an adapter over that
  module's controller (M l. 61-63; P §6, "An arrow means ..."). `runs` names nothing of `runstore` but its `contract/`.
- **The `RunRecords` port** is "everything `runs` writes to the store (events, run, story and subtask rows,
  checkpoints, the outbox, leases, control requests) ... Its read side for `resume`, `reset` and `pause` is the same
  port" (M l. 64-66). So `runs` asks for a control request through `RunRecords`, not a new port.
- **A port lands in the card whose own code first uses it** (M l. 79-80). `runstore`'s new port `ControlRequests` is
  first used by `runstore`'s new `ControlService`, in this card.
- **Controller and contract**: one use case per command, each a command and result variants in the module's
  `contract/`; the `cli/` layer maps results to the frozen envelope and exit codes (0, 1, 3) and to `--pretty`, as the
  read commands do (M l. 85-88).
- **`pause`, `cancel` and `reset` read no settings** (M l. 102). Neither command reads `unlit.toml`.
- **The engine speaks as `unlit`** (P §5, "The engine speaks as `unlit`"; M l. 95-97): every message that names a
  command names `unlit status`, `unlit resume`, `unlit reset`, `unlit runs`, `unlit pause`. No other word changes.
- **Frozen**: the envelope `{"ok": true, "data": ...}` / `{"ok": false, "error": {"type", "message"}}`, exit codes 0,
  1, 3; the error `type` is the refusing error's class name, so `UnknownRunError`, `NotRunningError`, `DeadRunError`,
  `NotAcceptingError`, `RepoDirError`, `ValueError` keep `am`'s names.
- **"Code is brought over largely as it is ... a move may reshape how code is laid out, never what it does"** (card
  rule; M l. 83-84); an obvious defect is fixed and recorded in `docs/project/engine-deviations.md` (CLAUDE.md, "Rules
  for every card"). This card finds none (§7.4).
- **Tests** are reshaped to `docs/project/testing.md` (M l. 124-128; P §7 "How `am`'s tests come over"): each in its
  folder's tier and shape, no private names, nothing skipped, no wall clock (an injected `FakeClock`).
- **The test map**: one row per `am` test of this card in `docs/project/engine-test-map/test_cli.md`; a behaviour no
  `unlit` test proves is a Finding ending with its closing (M l. 126-132).
- **No `#` comments; contract-only docstrings**; never loosen the profile, a guard, a gate or a test (CLAUDE.md).
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the card's end.

## 3. Decisions that shape the card

**D1. The transaction is `runstore`'s.** `am`'s `request_control` opens the store, and in one `BEGIN IMMEDIATE`
transaction reads the project, the run's status and project, the lease and the control rows of that lease, then inserts a
row and its `control_requested` event. `runs` cannot open `runstore`'s database (M l. 61-63), and splitting the
transaction across several contract calls would let two requesters both insert, or leave a row behind a refused event.
So `runstore`'s contract gains `RequestControl`, which does the whole of it (the card rule: "If a use case `runs` needs
is missing from another module's contract, add it there as a small change with its own test and say so in the map").
The C8 refusals, the subsumption rule and the effective command live in `runstore/domain/` because the adapter must
apply them inside its transaction and an adapter may import only its module's `domain/`, `application/ports/`,
`kernel/` and `infra/` (`xarch where unlit/modules/runstore/adapters/db_control_requests.py`). The answer's text (the
`message`) and payload are `runs`' (`_control_message` is about what the run will do next, a `runs` matter), built in
`runs/application/logic/`.

**D2. `runs` asks through `RunRecords.request_control`**, as M l. 64-66 says, not through a new port. `RunRecords` has a
fake and no adapter yet; its adapter over `runstore`'s controller is card `67fd98f3`'s, as Findings 32 and 33 of
`test_cli.md` already record for `live_claim` and `hold`. This card therefore proves `runs` against the fake and
`runstore` against a real SQLite file, and leaves the translation between them to that adapter (Finding 40).

**D3. No acceptance test and no `_cli()` registration in this card.** The card asks for "acceptance tier for the
commands". An acceptance test builds the app with `bootstrap/` and runs one command (`docs/project/testing.md` §3.5).
`bootstrap` builds no `RunsController` (`App`, `unlit/bootstrap/app.py` l. 113-125), and `RunsController` needs seven
run services whose adapters (`RunRecords`, `RunsBoard`, `WorkflowSteps`, `SubtaskWalker`, `SubtaskDriver`,
`RunDetacher`, `OutboxRecords`) do not exist; writing them is card `67fd98f3`'s whole job. Registering `pause` and
`cancel` in `_cli()` before `App.runs` exists would make `unlit pause x` crash with an `AttributeError` traceback
instead of an envelope. So this card registers the commands only in the rendering tests' `client` fixture
(`tests/cli/conftest.py`), and card `67fd98f3` registers them in `_cli()` and writes the acceptance tests (Finding 41).
The commands' behaviour is fully proved here below the CLI: `runstore`'s adapter on a real database (unit tier, as every
`runstore` adapter test is), `runstore`'s use case and `runs`' use cases through their controllers (integration), and
the envelope through the rendering tests. The note of this card's result says so, for the maintainer.

**D4. One refusal variant per module, carrying the kind.** `runs`' `ControlRefused(kind, message)` and `runstore`'s
`ControlRequestRefused(kind, message)` each carry the refusing error's class name, as `StatusRefused` and the other read
results do. A variant per failure (M l. 85-87) would not survive the module boundary: the store's refusals include the
whole read-side set (`RepoDirError`, `StoreSchemaError`, `StoreColumnsError`, `StoreBusyError`, `ValueError`, ...),
and the envelope needs only `type` and `message`.

**D5. `UnknownRunError` keeps `am`'s rootless text for a control request.** `am`'s request names no repository:
"run 'x' is not in the projection (`agent-manager runs` lists the ones that are)". `runstore`'s `UnknownRunError`
already has a rootless form, but it names `unlit runs --all-projects`, which is the `status`-by-id flavour. The request
gets its own form whose text is exactly ``run 'x' is not in the projection (`unlit runs` lists the ones that are)``
(design §5 renames `agent-manager` to `unlit`; Finding 42).

**D6. The unknown-command guard is carried.** `Command` is `Literal["pause", "cancel"]` (`unlit/kernel/stop.py`), but
a `RequestControl` can still be built with another string at run time. `runstore`'s `ControlService` refuses it with
`ValueError`, as `am` did, before anything else is read, so `am`'s test of it maps to a row and not to a Finding.

## 4. Observable behaviour

### 4.1 `runstore` errors (`unlit/modules/runstore/domain/errors.py`)

Three new error classes (`NotRunningError`, `DeadRunError`, `NotAcceptingError`), each a subclass of the existing
`CliError` (as in `am`), plus a control form of the existing `UnknownRunError` (not a subclass; its other forms do not
change), giving five texts, with these exact messages (`R` the run id, `C` the command, `S` the run's recorded status):

| Error | Built from | `str(error)` |
|---|---|---|
| `NotRunningError` | `run_id`, `status`, `command` | ``run R is S, not started, so there is nothing to C; `unlit status R` shows it, and `unlit resume R` continues a stopped or escalated run`` |
| `DeadRunError`, no lease | `run_id`, no lease | ``run R is recorded started but no process holds its lease; it is not running, so `unlit resume R` picks it up, or `unlit reset R` closes it`` |
| `DeadRunError`, a lease | `run_id`, the lease row, `now` | ``run R is not running: its lease is held by pid P on H, last heartbeat Ns ago; `unlit resume R` picks it up, or `unlit reset R` closes it`` |
| `NotAcceptingError` | `run_id` | ``run R is finishing and no longer accepts pause or cancel; `unlit status R` shows how it ends`` |
| `UnknownRunError`, control form | `run_id` | ``run 'R' is not in the projection (`unlit runs` lists the ones that are)`` (`R` as `repr`) |

`N` is the whole seconds from the lease's `heartbeat_at` to `now`, truncated toward zero (`int(total_seconds)`), as
`am`'s `_heartbeat_age`. `S` is the canonical status `RunQueries.run_status` returns (a stored `cancelled` reads
`canceled`). Each error keeps `run_id` as an attribute. The existing forms of `UnknownRunError` do not change.

### 4.2 `runstore` pure rules (`unlit/modules/runstore/domain/control_request.py`)

- `CONTROL_SUBSUMES`: `pause` is covered by a recorded `pause` or `cancel`; `cancel` only by a recorded `cancel`.
- **The controllable lease** of a request, judged in C8's order, raising the first refusal that applies:
  1. no `runs` row, or the run's `project_id` is not the requesting repository's project id (including when the
     repository has no `projects` row): `UnknownRunError` (control form);
  2. status other than `started`: `NotRunningError`;
  3. no lease row: `DeadRunError` (no lease);
  4. the lease is not live by the given liveness predicate: `DeadRunError` (a lease), even when its window has closed;
  5. the lease's window is closed (`accepting` false): `NotAcceptingError`.
  Otherwise the lease row is the answer. The status is judged before the lease, so a live lease left on a stopped run
  is still `NotRunningError`.
- **The covering row**: among the rows addressed to the lease's token, in `seq` order, the first whose command covers the
  new one by `CONTROL_SUBSUMES`; none when there is none.
- **The effective command** of a set of rows: `cancel` if any row is a cancel, otherwise `pause`.
- `ControlRecord`: frozen value of `row` (the `ControlRow` reported: the new row, or the covering one for a no-op),
  `already` (`bool`) and `effective` (`Command`).

### 4.3 `runstore` port and adapter

`ControlRequests` (`unlit/modules/runstore/application/ports/control_requests.py`), one method:

`request(run_id: str, command: Command, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]) -> ControlRecord`

`DbControlRequests` (`unlit/modules/runstore/adapters/db_control_requests.py`) implements it on the run database:

- The database file is created with its schema when missing (as `am`'s `open_db`); everything else is one
  `BEGIN IMMEDIATE` transaction (`unlit/infra/sql/transactions.py` `immediate`) on one connection.
- Inside it: the repository's project id is looked up, never created (`DbProjects.lookup`); the run's status and
  project id are read; the lease is read; §4.2's controllable-lease rule is applied with `is_live`.
- A refusal raises its error and the transaction rolls back: no `projects`, `run_controls` or `events` row is written.
- Otherwise the rows addressed to the lease's token are read. A covering row makes the request a no-op: nothing is
  inserted, and the answer is that row with `already=True`. Otherwise one `run_controls` row is inserted (`seq` one past
  the run's highest, `lease` the token, the run's `project_id`, `requested_at=now`, no `handled_at`), and one event:
  kind `control_requested`, `project_id` the run's, `run_id`, `ts` `JournalLine.ts_text(now)`, `source` `live`,
  `schema` 1, no story, card, phase or attempt, `run_seq` one past the run's highest, payload
  `{"command": row.command, "lease": row.lease, "requested_at": iso(row.requested_at), "control_seq": row.seq}`.
- `effective` is computed over every row addressed to the token, read after the insert in the same transaction.
- `is_live` is asked at most once, about the lease row, and never without one.
- Any error inside the transaction, an event insert's included, rolls the row back and propagates unchanged; a
  `sqlite3.OperationalError` (a busy database) propagates unchanged, as in `am`.
- It touches no file but the database: no run folder is created.

### 4.4 `runstore` service, contract and controller

`ControlService` (`unlit/modules/runstore/application/services/control_service.py`), built from the port, `RepoFolders`,
`Clock` and `Processes` (the read services' collaborators), one method
`request(run_id: str, command: str, repo_dir: Path) -> ControlRecord`:

1. A `command` that is not `pause` or `cancel` raises
   ``ValueError(f"unknown control command {command!r}; expected one of pause, cancel")`` before anything is resolved,
   read or written.
2. `repo_dir` is resolved as the read commands resolve it (`RepoFolders.locate`); a path that is no folder raises
   `RepoDirError` before the clock is read or the port is called.
3. The clock is read **once**; that `now` judges liveness, stamps the row and the event.
4. `is_live(lease)` is `lease.is_live(now=now, here=host, pid_alive=...)`, the pid probed only for a lease of this
   host (the read services' rule, `RepoReadService._liveness`): a fresh lease of another host is live whatever its pid; a
   heartbeat exactly 30 s old is live, 31 s is dead; a lease of this host with a dead pid is dead.
5. The port's `ControlRecord` is the answer; its errors propagate.

Contract (`unlit/modules/runstore/contract/`):

- `RequestControl(run_id: str, command: Command, repo_dir: Path)`, frozen.
- `ControlRecorded(command: Command, effective: Command, requested_at: datetime, already_requested: bool)`: `command`
  is the command asked for (not the covering row's), `requested_at` the reported row's.
- `ControlRequestRefused(kind: str, message: str)`.
- `RequestControlResult = ControlRecorded | ControlRequestRefused`.

`RunstoreController.request_control(cmd: RequestControl) -> RequestControlResult`: `ControlRecorded` from the service's
record; `ControlRequestRefused(type(error).__name__, str(error))` for every error of `_REFUSED` and for
`NotRunningError`, `DeadRunError`, `NotAcceptingError` (subclasses of `CliError`, already in `_REFUSED`); any other
exception propagates. `RunstoreController.__init__` gains a keyword `control: ControlService`; the composition root
(`_runstore` in `unlit/bootstrap/app.py`) builds it over `DbControlRequests` sharing the run database's `SqliteClient`,
`DbProjects`, `RunQueries`, `DbLeases` and `DbEvents`, the `LocalRepoFolders`, the system clock and `LocalProcesses`.

### 4.5 `runs`: port method, service, payload, contract, controller

- **`RunRecords.request_control(run_id: str, command: Command, repo_dir: Path) -> ControlRequest`**
  (`unlit/modules/runs/application/ports/run_records.py`): records `command` for the process holding `run_id`, or
  raises `ControlRefusedError(kind, message)` with the store's refusal. The port's class docstring widens to name "a
  control request to a run another process drives".
- **`ControlRequest`** (`unlit/modules/runs/domain/control_request.py`): frozen `command`, `effective`,
  `requested_at: datetime`, `already_requested: bool`.
- **`ControlRefusedError(kind, message)`** (`unlit/modules/runs/domain/errors.py`): a `RuntimeError`; `kind` and
  `message` kept as attributes; `str(error) == message` (not `f"{kind}: {message}"`, unlike `RecordsRefusedError`).
- **`control_payload(run_id, request)`** (`unlit/modules/runs/application/logic/control_payload.py`): the dict
  `{"run_id", "command", "effective", "requested_at", "already_requested", "message"}`, `requested_at` the
  `isoformat()` string, `message`:
  - already requested: ``f"{command} was already requested for run {run_id}; the effective request is {effective}"``;
  - a new pause: ``f"pause requested for run {run_id}; it parks at its next phase boundary, and `unlit resume {run_id}` continues it"``;
  - a new cancel: ``f"cancel requested for run {run_id}; it stops at its next phase boundary and cannot be resumed"``.
- **`ControlService`** (`unlit/modules/runs/application/services/control_service.py`), built from `RunRecords`:
  `request(run_id, command, repo_dir) -> dict[str, object]`, the payload of the port's answer; a refusal propagates.
- **Contract** (`unlit/modules/runs/contract/`): commands `PauseRun(run_id: str, repo_dir: Path)` and
  `CancelRun(run_id: str, repo_dir: Path)`, frozen; results `ControlRequested(data: dict[str, object])` and
  `ControlRefused(kind: str, message: str)`; `ControlResult = ControlRequested | ControlRefused`; all exported from
  `unlit.modules.runs.contract`.
- **`RunsController.pause(cmd: PauseRun) -> ControlResult`** asks for `pause`, **`.cancel(cmd: CancelRun)`** for
  `cancel`, each with `cmd.run_id` and `cmd.repo_dir` as given; `ControlRequested(payload)` on success,
  `ControlRefused(error.kind, error.message)` for `ControlRefusedError`; any other exception propagates. Neither reads a
  setting, the clock or the board, and neither starts an event loop. `RunsController.__init__` gains a keyword
  `control: ControlService`; construction still does nothing.

### 4.6 The commands (`unlit/cli/commands/pause.py`, `cancel.py`)

Same names, argument and options as `am` (P §5):

- `pause RUN_ID [--repo-dir PATH] [--pretty]`, docstring (the help's summary)
  ``Ask a running run to park at its next phase boundary; `unlit resume` continues it.``, argument help
  `The running run to park.`;
- `cancel RUN_ID [--repo-dir PATH] [--pretty]`, docstring
  `Ask a running run to stop at its next phase boundary and close it for good.`, argument help
  `The running run to stop.`;
- both: `RUN_ID` required (metavar `RUN_ID`); `--repo-dir` a path, default `.`, help
  `The repository whose projection is written.`; `--pretty` help `Indent the JSON envelope.`
- `ControlRequested(data)` prints `{"ok": true, "data": data}` with `engine_show` and exits 0;
  `ControlRefused(kind, message)` prints `{"ok": false, "error": {"type": kind, "message": message}}` with
  `engine_fail` and exits 3. `--pretty` indents by 2, as every engine command. A missing `RUN_ID` is Typer's usage
  error (exit 2).
- `unlit/cli/dependencies.py` gains `runs_controller(ctx) -> RunsController` (`ctx.obj.runs`); each file has a
  `register(cli)` adding its command at the top level, as `status.py` does. `tests/cli/conftest.py`'s `client` takes a
  `runs` controller and registers both commands. `_cli()` in `bootstrap` does not register them (D3).

## 5. Error paths, collected

| Situation | Where decided | Envelope `type` | Written |
|---|---|---|---|
| command not `pause`/`cancel` (only reachable below the CLI) | `runstore` `ControlService` | `ValueError` | nothing; nothing read |
| `--repo-dir` names no folder | `runstore` `ControlService` | `RepoDirError` | nothing; clock not read |
| run unknown, of another project, or repository never seen | domain rule in the adapter | `UnknownRunError` | no row; no `projects` row |
| run not `started` (stopped, escalated, done, canceled) | domain rule | `NotRunningError` | no row |
| `started`, no lease | domain rule | `DeadRunError` | no row |
| `started`, lease stale (> 30 s) or its pid dead on this host | domain rule | `DeadRunError` | no row |
| lease live, window closed | domain rule | `NotAcceptingError` | no row |
| a newer database, a table missing a column | `RunsDatabase` | `StoreSchemaError`, `StoreColumnsError` | nothing |
| the event insert fails | adapter | propagates (no envelope, as `am`) | row rolled back |
| a busy database | adapter | propagates (as `am`) | nothing |
| repeated request already covered | adapter | ok, `already_requested: true` | nothing |

## 6. Tests

Aliases are the ones §7 adds to `test_cli.md`. Every table has an `id` per row; times come from a fixed `NOW` and a
`FakeClock`; no test reads the wall clock or sleeps.

### 6.1 Unit tier, `runstore` domain

`tests/modules/runstore/domain/test_errors.py` (`ER`, existing file), new rows:
- `test_a_control_refusal_names_the_run_and_what_to_run_instead`: one row per §4.1 line (five rows), the exact text;
  plus `stale-heartbeat-age-truncates` (heartbeat 31.9 s before `now` prints `31s ago`).

`tests/modules/runstore/domain/test_control_request.py` (`QD`), unit because the rules are pure:
- `test_the_controllable_lease_is_judged_in_c8_order`: rows `no-run`, `another-project`, `unseen-repository`,
  `stopped`, `escalated`, `done`, `canceled` (each with a live accepting lease, so the status wins), `no-lease`,
  `dead-lease`, `dead-lease-with-closed-window` (dead wins over closed), `closed-window`, `live-accepting` (answers the
  lease); `is_live` asked only when a lease exists.
- `test_a_pause_is_covered_by_a_pause_or_a_cancel_and_a_cancel_only_by_a_cancel`: rows `pause-after-pause`,
  `pause-after-cancel`, `cancel-after-pause` (none), `cancel-after-cancel`, `nothing-recorded` (none), `first-covering`
  (the earliest covering row is reported).
- `test_cancel_beats_pause_in_the_effective_command`: rows `pause-only`, `pause-then-cancel`, `cancel-only`.

### 6.2 Unit tier, `runstore` adapter, `tests/modules/runstore/adapters/test_db_control_requests.py` (`QA`)

On a real `runs.db` in `tmp_path`, seeded with `runs`, `projects`, `run_leases` and `run_controls` rows by SQL (the
pattern of `test_db_leases.py`), `is_live` an injected predicate:
- `test_a_refused_request_writes_nothing`: rows `unknown-run`, `another-projects-run`, `unseen-repository`,
  `not-started-stopped`, `not-started-escalated`, `not-started-done`, `not-started-cancelled` (stored spelling;
  the message says `canceled`), `no-lease`, `dead-lease`, `dead-lease-closed-window`, `closed-window`; each raises its
  error with §4.1's text, and afterwards `run_controls`, `events` and `projects` hold exactly what was seeded (the
  `unseen-repository` row seeds no project and leaves none).
- `test_an_accepted_request_is_recorded_under_its_lease`: rows `pause`, `cancel`: one `run_controls` row
  `(lease token, command)` with `requested_at == now`, `project_id` the run's, no `handled_at`; the record is
  `already=False`, `effective == command`.
- `test_a_repeated_pause_is_a_no_op_that_reports_the_first_request`, `test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective`,
  `test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op`,
  `test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op`: `am`'s four cases with their rows and
  `requested_at`s, as in `am`'s tests at l. 10571-10638.
- `test_each_recorded_request_inserts_one_control_requested_event`: a pause at `NOW` then a cancel at `NOW+1s`: two
  events with `project_id` the run's, `source` `live`, `schema` 1, no story/card/phase/attempt, `ts` the
  `JournalLine.ts_text` of each `now`, the payloads of §4.3, ascending `run_seq`.
- `test_a_no_op_request_inserts_no_event`: the second pause leaves only `control_seq` 0.
- `test_a_failed_event_insert_rolls_the_request_back`: the adapter built with a `DbEvents` whose `insert` raises
  `sqlite3.OperationalError("disk I/O error")`: it propagates, and no `run_controls` or `events` row remains.
- `test_a_missing_database_is_created_and_the_request_refused_as_unknown`: no file before; after an `UnknownRunError`
  the file exists with the schema and no `projects` row, and nothing else is created under `tmp_path`.
- `test_is_live_is_asked_once_about_the_lease_and_never_without_one`: rows `lease` (one call, with the lease row),
  `no-lease` (no call).

### 6.3 Integration tier, `runstore` use case, `tests/modules/runstore/application/test_request_control.py` (`QI`)

Through `RunstoreController.request_control`, built by `tests/modules/runstore/application/helpers.py`'s `controller`
(which gains a `control_requests` fake), with `FakeControlRequests` (new, `tests/fakes/fake_control_requests.py`:
answers a scripted `ControlRecord` or raises a scripted error, and records each call's arguments, `now` and the
verdicts of its `is_live` on given leases), `FakeRepoFolders`, `FakeClock`, `FakeProcesses`.
`test_request_control`, one Given/When/Then table:
- `recorded`: `ControlRecorded(command, effective, requested_at, already_requested)` from the scripted record; the port
  got the located root and `now == NOW`.
- `already-recorded`: `command` is the one asked for while `effective` is the record's.
- one row per store refusal: `unknown-run`, `not-running`, `dead-run`, `not-accepting`, `store-schema`:
  `ControlRequestRefused(kind, message)` with the error's class name and text.
- `repo-dir-missing`: `ControlRequestRefused("RepoDirError", ...)`, the port not called, the clock not read.
- `unknown-command`: `RequestControl(..., "resume", ...)`: `ControlRequestRefused("ValueError", "unknown control command 'resume'; expected one of pause, cancel")`,
  the port not called, nothing located.

`test_one_now_judges_liveness_and_stamps_the_request`: the clock is read exactly once per request and the port's `now`
is that reading. `test_liveness_is_judged_on_this_host`: rows `fresh-here-alive` (live), `fresh-here-dead-pid` (dead),
`fresh-other-host-dead-pid` (live, the pid not probed), `heartbeat-on-the-boundary` (30 s, live), `stale-31s` (dead):
the verdicts of the `is_live` the port received.

### 6.4 Unit tier, `runs` logic, `tests/modules/runs/application/logic/test_control_payload.py` (`QL`)

`test_the_payload_names_the_request_and_says_what_happens_next`: rows `new-pause`, `new-cancel`,
`pause-covered-by-cancel` (message names the effective `cancel`), `repeated-cancel`: the six keys exactly, the
`requested_at` `isoformat()` string, §4.5's message text.

### 6.5 Unit tier, `runs` contract, `tests/modules/runs/contract/` (existing files)

`test_commands.py` and `test_results.py` gain rows: `PauseRun`, `CancelRun`, `ControlRequested`, `ControlRefused` are
frozen and equal by value; `ControlResult`'s members are exactly the two variants.

### 6.6 Integration tier, `runs` port fake, `tests/modules/runs/application/ports/test_run_records.py` (existing)

`FakeRunRecords` gains `controls` (a mapping from run id to a `ControlRequest` or a `ControlRefusedError`) and
`request_control`, which journals `("request_control", run_id, command, repo_dir)` and answers or raises the scripted
value; an unscripted run raises `ControlRefusedError("UnknownRunError", "run 'x' is not in the projection (`unlit runs` lists the ones that are)")`.
New test `test_a_control_request_answers_its_script_and_is_journalled`: rows `answered`, `refused`, `unscripted`.

### 6.7 Integration tier, `runs` use cases (`QP`, `QC`)

`tests/modules/runs/application/test_pause.py` and `test_cancel.py`, each one Given/When/Then table through
`RunsController` built with the fakes the existing `controller(rig)` uses (moved to a shared helper the two files and
`test_run.py` import, so the eight-service construction exists once) plus `control=ControlService(records)`:
- `test_pause` rows `requested` (`ControlRequested` with the payload of §4.5, the port journalled with `"pause"`, the
  run id and the `repo_dir` as given), `already-requested`, and one `ControlRefused` row per kind: `unknown-run`,
  `not-running`, `dead-run`, `not-accepting`, `repo-dir`; nothing else journalled (no hold, no record, no board call).
- `test_cancel`: the same rows with `"cancel"` and the cancel message.

### 6.8 Rendering tier, `tests/cli/commands/test_pause.py` (`CP`) and `test_cancel.py` (`CC`)

The `client` fixture with a `Mock` runs controller whose `pause` (`cancel`) answers from the command it got, as
`test_status.py` does. `test_pause_renders_the_controllers_answer` rows: `requested` (compact JSON, exit 0, the
controller got `PauseRun("r1", Path("."))`), `requested-with-repo-dir` (`--repo-dir rel/dir` reaches the command as
`Path("rel/dir")`), `requested-pretty`, `refused` (`{"ok":false,"error":{...}}`, exit 3), `refused-pretty`; plus
`test_pause_help_names_its_argument_and_options` (the docstring, `RUN_ID`, `--repo-dir`, `--pretty`, `unlit resume`).
`test_cancel.py` the same for `cancel`.

### 6.9 Not in this card

Acceptance tests of the two commands through `bootstrap` (card `67fd98f3`, D3); the run-level pause and cancel
behaviour (cards `37e1719b`, `76c49443`).

## 7. The test map

### 7.1 `docs/project/engine-test-map/test_cli.md`, rows l. 601-618

Add card `2dbf639c` to the `Source:` line; add the aliases `QD`, `QA`, `QI`, `QL`, `QP`, `QC`, `CP`, `CC` (and reuse
`ER`) to the abbreviations; replace the 18 rows:

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_request_to_an_unknown_run_is_refused:10362` | reshaped | `QA::test_a_refused_request_writes_nothing`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`, `QP::test_pause`, `QC::test_cancel`, `CP`, `CC` | rows `unknown-run`; no run folder: the adapter touches only the database |
| `..._not_started_is_refused_and_names_its_status:10378` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing`, `ER` | rows `stopped`...`canceled` with a live lease; `not-started-*` |
| `..._started_run_with_no_live_lease_is_refused:10409` | reshaped | `QA` (rows `no-lease`, `dead-lease`), `QI::test_liveness_is_judged_on_this_host`, `ER` | rows `fresh-here-dead-pid`, `stale-31s`; age in the text |
| `..._whose_window_has_closed_is_refused:10430` | reshaped | `QD`, `QA` | rows `closed-window` |
| `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed:10448` | reshaped | `QD`, `QA` | rows `dead-lease-with-closed-window` / `dead-lease-closed-window` |
| `..._live_accepting_run_is_recorded_under_its_lease:10475` | reshaped | `QA::test_an_accepted_request_is_recorded_under_its_lease`, `QI`, `QL`, `QP`, `QC`, `CP`, `CC` | boundary and other host: `QI::test_liveness_is_judged_on_this_host` |
| `test_request_control_stamps_the_row_with_the_injected_clock:10503` | reshaped | `QI::test_one_now_judges_liveness_and_stamps_the_request`, `QA` | |
| `test_request_control_refuses_a_command_it_does_not_know_and_records_nothing:10515` | reshaped | `QI::test_request_control` | row `unknown-command`: the port is never called |
| `test_request_control_writes_the_projects_id:10531` | reshaped | `QA::test_an_accepted_request_is_recorded_under_its_lease` | |
| `test_a_refused_request_control_creates_no_project_row:10556` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QA::test_a_missing_database_is_created_and_the_request_refused_as_unknown` | row `unseen-repository` |
| the four no-op and upgrade tests, l. 10571, 10589, 10608, 10638 | moved | `QA::` the same names | |
| `test_a_recorded_pause_and_cancel_each_insert_one_control_requested_event:10691` | reshaped | `QA::test_each_recorded_request_inserts_one_control_requested_event` | |
| `test_a_no_op_request_inserts_no_control_requested_event:10727` | reshaped | `QA::test_a_no_op_request_inserts_no_event` | |
| `test_a_refused_request_inserts_no_control_requested_event:10769` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QI::test_request_control` | row `unknown-command` in `QI` |
| `test_a_failed_control_requested_insert_rolls_the_request_back:10781` | reshaped | `QA::test_a_failed_event_insert_rolls_the_request_back` | |

(The planner writes each row in full, one per `am` test, with the exact `unlit` test names the implementation ends
with; every name must exist, `tests/architecture/test_map_rows_name_real_tests.py` checks it.) The rows at l. 626-635 (`am` l. 11116-11402)
(run-level pause and cancel) keep `left`; their notes drop `pause: milestone 5` and `cancel: milestone 5` and keep the
`run`/`resume` reasons. Every new `unlit` test not behind an `am` row gets an `## Added` row.

`Where each name went` gains: `request_control` → `RunstoreController.request_control` over `ControlService.request` and
`DbControlRequests.request`, answered to `runs` through `RunRecords.request_control` (Finding 40);
`_controllable_lease`, `CONTROL_SUBSUMES`, `_record_control`'s rule, `_effective_command` →
`unlit/modules/runstore/domain/control_request.py`; `_heartbeat_age` → `DeadRunError`'s text; `NotRunningError`,
`DeadRunError`, `NotAcceptingError` → `unlit/modules/runstore/domain/errors.py`; `_control_message` and the payload →
`unlit/modules/runs/application/logic/control_payload.py`; `_control`, `pause`, `cancel` →
`unlit/cli/commands/pause.py`, `cancel.py` over `RunsController.pause` / `.cancel`.

### 7.2 `docs/project/engine-test-map/README.md`

- The `test_cli.md` row of `Milestone 5: the files mapped` gains card `2dbf639c` and its counts (18 more mapped, and
  the `## Added` rows), and the paragraph under the table says so.
- A new section `Milestone 5: use cases added to runstore`: `RequestControl` (`RunstoreController.request_control`),
  carrying `am`'s `request_control` (`cli.py` l. 4312), for `runs`' `Pause` and `Cancel`; proved by `QA` and `QI`.

### 7.3 Findings added to `test_cli.md` (numbered after 39)

40. `request_control` is `runstore`'s use case `RequestControl`, and `runs` reaches it through
    `RunRecords.request_control`, whose fake answers scripted values (`QP`, `QC`); the adapter that calls
    `RunstoreController.request_control` and turns `ControlRecorded` into `ControlRequest` and
    `ControlRequestRefused(kind, message)` into `ControlRefusedError(kind, message)` is the `RunRecords` adapter's.
    Closed by card `67fd98f3`.
41. No acceptance test runs `unlit pause` or `unlit cancel` through the real wiring: `bootstrap` builds no
    `RunsController` until the composition root, so the commands are registered in the rendering tests' `client` only.
    The composition root registers them in `_cli()` and adds `tests/acceptance/test_pause.py` and `test_cancel.py`
    (rows: unknown run, not started, dead run, a recorded request, `--pretty`, `--repo-dir` missing). Closed by card
    `67fd98f3`.
42. The control refusals name `unlit status`, `unlit resume`, `unlit reset` and `unlit runs` where `am` named `am` and
    `agent-manager runs` (design §5) (`ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`). None, by
    design.

### 7.4 Deviations

None. Every behaviour above is `am`'s, with the renames of design §5. `docs/project/engine-deviations.md` is not changed.

## 8. For the planner

- Suggested task order: (1) `runstore` errors and domain rules with `ER` and `QD`; (2) `DbControlRequests` with `QA`;
  (3) `runstore` port, fake, service, contract, controller and the `_runstore` wiring with `QI` (the existing
  acceptance tests then prove the composition root still builds); (4) `runs` domain value, error, port method, fake and
  `test_run_records.py` rows; (5) `control_payload` with `QL`; (6) `runs` contract, `ControlService`,
  `RunsController.pause`/`.cancel` with `QP`, `QC` and the contract rows; (7) the two command files,
  `dependencies.runs_controller`, the `client` fixture, `CP`, `CC`; (8) the map, the README and the Findings.
- Run `uv run xarch where <path>` before creating each file and `uv run xarch check --strict` after each task: the
  dead-code guard refuses a port no application file names, so `ControlRequests` lands with `runstore`'s
  `ControlService` in the same task.
- `RunstoreController`'s and `RunsController`'s constructors change: update every construction
  (`tests/modules/runstore/application/helpers.py`, `unlit/bootstrap/app.py`, `tests/modules/runs/application/test_run.py`).
- The adapter shares the thread's connection of the one `SqliteClient` its sub-adapters use, so the nested
  `connect()` calls of `DbProjects`, `RunQueries`, `DbLeases` and `DbEvents` join the `immediate` transaction.
- Review focus the spec implies: a request to a run of another repository is `UnknownRunError` and writes nothing; a
  pause never weakens a recorded cancel; a request to a resumed run is not a no-op because of an earlier life's rows;
  the refusal order (status before lease, liveness before window); the messages say `unlit`, never `am`.
- If a guard or the profile blocks any of this (for example the dead-code guard on `RunRecords.request_control` having
  no production caller until card `67fd98f3`), stop and say so; do not work around it.

---

# 03.5.8.1 runs: pause and cancel — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit pause RUN_ID` and `unlit cancel RUN_ID` record a control request for the process that holds a run's
lease. `runstore` gets the store transaction (use case `RequestControl`), `runs` gets `Pause`/`Cancel` over
`RunRecords.request_control`, and two CLI command files render the envelope.

**Architecture:** `runstore` owns the one `BEGIN IMMEDIATE` transaction (`DbControlRequests`), with its refusal order and
no-op rules in `runstore/domain/`. A `ControlService` sits behind the `ControlRequests` port and
`RunstoreController.request_control` exposes it. `runs` asks through its existing `RunRecords` port (fake only; the
adapter is card `67fd98f3`'s), builds the payload in `application/logic/control_payload.py`, and answers through
`RunsController.pause`/`.cancel`. The CLI files are registered only in the rendering tests' `client` fixture, not in
`_cli()` (spec D3).

**Tech Stack:** Python 3.13, `sqlite3`, Typer, pytest, ruff, `xarch` (architecture profile
`architecture/unlit/unlit.yaml`).

**Spec:** `docs/superpowers/specs/03-5-8-1-runs-pause-and-2dbf639c.md` (prepended above, verbatim).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only: never history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen; the `am` checkout `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. If a guard blocks a step, stop and report; do not work
  around it.
- Every message that names a command names `unlit status`, `unlit resume`, `unlit reset`, `unlit runs`; never `am` or
  `agent-manager`.
- Frozen envelope: `{"ok": true, "data": ...}` / `{"ok": false, "error": {"type", "message"}}`, exit codes 0, 1, 3; the
  error `type` is the refusing error's class name (`UnknownRunError`, `NotRunningError`, `DeadRunError`,
  `NotAcceptingError`, `RepoDirError`, `ValueError`).
- `pause` and `cancel` read no settings (`unlit.toml`).
- Tests: no wall clock (inject `FakeClock`/a fixed `NOW`), no sleeping, nothing skipped, every table row has an `id`.
  A use case's integration test is one Given/When/Then table (parameter names exactly `given, when, then`) with no
  branching in the test body.
- Run `uv run xarch where <path>` before creating any file (every path below was already checked).
- Line length 140; `pytest.mark.parametrize` names as one comma-separated string, values as a list.

## Deviations from the spec forced by the guards (read before Task 1)

The profile's guards change four details of the spec's §4. The behaviour and the texts stay the same.

1. **`no-twins`**: a probe class with the spec's `ControlRecorded(command, effective, requested_at, already_requested)`
   in `runstore/contract/`, next to runs' `ControlRequest` with the same four fields in `runs/domain/`, failed
   `xarch check`, which reported: "contract/ of modules/runstore and domain/ of modules/runs hold one type written
   twice". So:
   - `runstore`'s `ControlRecord` (row, already, effective) lives in `unlit/modules/runstore/domain/published.py`,
     re-exported by `runstore`'s contract.
   - `runstore`'s success variant is `ControlRecorded(record: ControlRecord)`.
   - The command that was asked for is not repeated in the result. The caller sent it, and card `67fd98f3`'s adapter
     uses it to build runs' `ControlRequest`.
2. **`no-callbacks`** (parts `domain`, `logic`): a domain method may not call a parameter typed as a callable. So the
   adapter works out `live = lease is not None and is_live(lease)` once and passes it in. `ControlTarget` carries the
   result as a field, `live: bool`, and the domain rule reads that field. `is_live` is still asked at most once, only
   about the lease row, and never when there is no lease.
3. **`scenario-coverage`**: every `<Name>Result` union in a contract needs an integration test file
   `test_<name>.py` with a `given, when, then` table. So `runs`' unions are `PauseResult` and `CancelResult` (each
   `ControlRequested | ControlRefused`), tested by `test_pause.py` and `test_cancel.py`; there is no `ControlResult`.
   `runstore`'s `RequestControlResult` is tested by `test_request_control.py`.
4. `FakeRunRecords` already has a `controls` argument (the commands `controlled` applies). The new script of
   `request_control` answers is therefore `control_answers`.

The test map records 1–3 in Finding 43 (Task 8).

## Review Focus

- A request from a repository whose project is not the run's (or that has no `projects` row at all) is
  `UnknownRunError` and writes no `projects`, `run_controls` or `events` row. Pinned by Task 2,
  `QA::test_a_refused_request_writes_nothing` rows `another-projects-run`, `unseen-repository`.
- A `pause` after a `cancel` never weakens it: it is a no-op that reports the cancel, and `effective` stays `cancel`.
  Pinned by Task 2, `QA::test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective`.
- A resumed run (new lease token) does not treat an earlier life's rows as covering a new request. Pinned by Task 2,
  `QA::test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op`.
- The refusals come in this order: the status before the lease, so a live lease on a stopped run is
  `NotRunningError`; liveness before the window, so a dead lease whose window has closed is `DeadRunError`. Pinned by
  Task 1, `QD::test_the_controllable_lease_is_judged_in_c8_order`.
- `--repo-dir` given as a relative path reaches the use case as typed (`Path("rel/dir")`), and a missing `RUN_ID` is
  Typer's usage error (exit 2) that never reaches the controller. Pinned by Task 7,
  `CP::test_pause_renders_the_controllers_answer` row `requested-with-repo-dir` and
  `CP::test_pause_without_a_run_id_is_a_usage_error`, with the same for `cancel`.

---

## File map

| File | Status | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/errors.py` | modify | `NotRunningError`, `DeadRunError`, `NotAcceptingError`; `UnknownRunError(..., control=True)` |
| `unlit/modules/runstore/domain/published.py` | modify | `ControlRecord` (the answer `runstore` hands out) |
| `unlit/modules/runstore/domain/control_request.py` | create | `CONTROL_SUBSUMES`, `ControlTarget.lease_for`, `ControlLife.covering`/`.effective` |
| `unlit/modules/runstore/adapters/db_control_requests.py` | create | the one `BEGIN IMMEDIATE` transaction |
| `unlit/modules/runstore/application/ports/control_requests.py` | create | `ControlRequests` port |
| `unlit/modules/runstore/application/services/repo_read_service.py` | modify | `_liveness(now=None)` |
| `unlit/modules/runstore/application/services/control_service.py` | create | `ControlService.request` |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` | modify | `RequestControl`, `ControlRecorded`, `ControlRequestRefused`, `RequestControlResult`, `ControlRecord` |
| `unlit/modules/runstore/application/controller.py` | modify | `request_control`, keyword `control` |
| `unlit/bootstrap/app.py` | modify | build `ControlService` over `DbControlRequests` |
| `unlit/modules/runs/domain/control_request.py` | create | `ControlRequest` |
| `unlit/modules/runs/domain/errors.py` | modify | `ControlRefusedError` |
| `unlit/modules/runs/application/ports/run_records.py` | modify | `RunRecords.request_control` |
| `unlit/modules/runs/application/logic/control_payload.py` | create | `control_payload` |
| `unlit/modules/runs/application/services/control_service.py` | create | runs' `ControlService` |
| `unlit/modules/runs/contract/commands.py`, `results.py`, `__init__.py` | modify | `PauseRun`, `CancelRun`, `ControlRequested`, `ControlRefused`, `PauseResult`, `CancelResult` |
| `unlit/modules/runs/application/controller.py` | modify | `pause`, `cancel`, keyword `control` |
| `unlit/cli/dependencies.py` | modify | `runs_controller` |
| `unlit/cli/commands/pause.py`, `cancel.py` | create | the commands |
| `tests/fakes/fake_control_requests.py` | create | `FakeControlRequests` |
| `tests/fakes/fake_run_records.py` | modify | `control_answers`, `request_control` |
| `tests/modules/runstore/...`, `tests/modules/runs/...`, `tests/cli/...` | create/modify | as each task says |
| `docs/project/engine-test-map/test_cli.md`, `README.md` | modify | rows, aliases, Findings 40–43, Added rows |

---

### Task 1: `runstore` refusals and pure control rules

**Files:**
- Modify: `unlit/modules/runstore/domain/errors.py` (`UnknownRunError` at l. 148-176; new classes after
  `UnknownAttemptError`, l. 200-201)
- Modify: `unlit/modules/runstore/domain/published.py` (append `ControlRecord`)
- Create: `unlit/modules/runstore/domain/control_request.py`
- Modify test: `tests/modules/runstore/domain/test_errors.py` (`ER`)
- Create test: `tests/modules/runstore/domain/test_control_request.py` (`QD`)

**Interfaces:**
- Produces:
  - `NotRunningError(run_id: str, status: str, command: str)`, `DeadRunError(run_id: str, lease: LeaseRow | None,
    now: datetime)`, `NotAcceptingError(run_id: str)`: each a `CliError`, each with `.run_id`.
  - `UnknownRunError(run_id, None, control=True)`.
  - `ControlRecord(row: ControlRow, already: bool, effective: Command)`, frozen, in `domain/published.py`.
  - `CONTROL_SUBSUMES: dict[str, tuple[str, ...]]`.
  - `ControlTarget(run_id: str, project_id: int | None, run_project_id: int | None, status: str | None,
    lease: LeaseRow | None, live: bool)` with `.lease_for(command: str, *, now: datetime) -> LeaseRow`.
  - `ControlLife(rows: tuple[ControlRow, ...])` with `.covering(command: str) -> ControlRow | None` and
    `.effective() -> Command`.

- [ ] **Step 1: Write the failing error test**

In `tests/modules/runstore/domain/test_errors.py`, change the `datetime` import to
`from datetime import UTC, datetime, timedelta`. Add `DeadRunError`, `NotAcceptingError` and `NotRunningError` to the
`from unlit.modules.runstore.domain.errors import (...)` list, keeping it sorted. Then append:

```python
_STALE = dataclasses.replace(_HOLDER, heartbeat_at=NOW - timedelta(seconds=31))

_STALE_FRACTION = dataclasses.replace(_HOLDER, heartbeat_at=NOW - timedelta(seconds=31.9))

_DEAD = (
    "run run-a is not running: its lease is held by pid 7 on h2, last heartbeat 31s ago; `unlit resume run-a` picks it"
    " up, or `unlit reset run-a` closes it"
)


@pytest.mark.parametrize("error, kind, base, message", [
    pytest.param(
        NotRunningError("run-a", "stopped", "pause"), "NotRunningError", CliError,
        "run run-a is stopped, not started, so there is nothing to pause; `unlit status run-a` shows it, and"
        " `unlit resume run-a` continues a stopped or escalated run",
        id="not-running",
    ),
    pytest.param(
        DeadRunError("run-a", None, NOW), "DeadRunError", CliError,
        "run run-a is recorded started but no process holds its lease; it is not running, so `unlit resume run-a` picks"
        " it up, or `unlit reset run-a` closes it",
        id="dead-no-lease",
    ),
    pytest.param(DeadRunError("run-a", _STALE, NOW), "DeadRunError", CliError, _DEAD, id="dead-lease"),
    pytest.param(DeadRunError("run-a", _STALE_FRACTION, NOW), "DeadRunError", CliError, _DEAD, id="stale-heartbeat-age-truncates"),
    pytest.param(
        NotAcceptingError("run-a"), "NotAcceptingError", CliError,
        "run run-a is finishing and no longer accepts pause or cancel; `unlit status run-a` shows how it ends",
        id="not-accepting",
    ),
    pytest.param(
        UnknownRunError("run-a", None, control=True), "UnknownRunError", RuntimeError,
        "run 'run-a' is not in the projection (`unlit runs` lists the ones that are)",
        id="unknown-run-control",
    ),
])
def test_a_control_refusal_names_the_run_and_what_to_run_instead(error, kind, base, message):
    assert (type(error).__name__, str(error), isinstance(error, base), error.run_id) == (kind, message, True, "run-a")
```

- [ ] **Step 2: Write the failing rules test**

Create `tests/modules/runstore/domain/test_control_request.py`:

```python
"""Unit: which lease a control request is addressed to, which recorded request covers a new one, and which command is
in effect."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runstore.domain.control_request import ControlLife, ControlTarget
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

RUN = "run-c"

LEASE = LeaseRow(
    run_id=RUN, token="life-2", pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

STALE = replace(LEASE, heartbeat_at=NOW - timedelta(seconds=31))

UNKNOWN = ("UnknownRunError", "run 'run-c' is not in the projection (`unlit runs` lists the ones that are)")

NO_LEASE = (
    "DeadRunError",
    "run run-c is recorded started but no process holds its lease; it is not running, so `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it",
)

DEAD = (
    "DeadRunError",
    "run run-c is not running: its lease is held by pid 41 on h, last heartbeat 31s ago; `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it",
)

CLOSING = ("NotAcceptingError", "run run-c is finishing and no longer accepts pause or cancel; `unlit status run-c` shows how it ends")


def _not_running(status: str) -> tuple[str, str]:
    return (
        "NotRunningError",
        f"run run-c is {status}, not started, so there is nothing to pause; `unlit status run-c` shows it, and"
        " `unlit resume run-c` continues a stopped or escalated run",
    )


def _target(
    *, project_id: int | None = 1, run_project_id: int | None = 1, status: str | None = "started",
    lease: LeaseRow | None = LEASE, live: bool = True,
) -> ControlTarget:
    return ControlTarget(run_id=RUN, project_id=project_id, run_project_id=run_project_id, status=status, lease=lease, live=live)


def _judged(target: ControlTarget) -> LeaseRow | tuple[str, str]:
    try:
        return target.lease_for("pause", now=NOW)
    except (UnknownRunError, NotRunningError, DeadRunError, NotAcceptingError) as error:
        return type(error).__name__, str(error)


def _row(seq: int, command: str) -> ControlRow:
    return ControlRow(run_id=RUN, seq=seq, lease="life-2", command=command, requested_at=NOW + timedelta(seconds=seq), handled_at=None)


@pytest.mark.parametrize("target, judged", [
    pytest.param(_target(status=None, run_project_id=None, lease=None, live=False), UNKNOWN, id="no-run"),
    pytest.param(_target(run_project_id=2), UNKNOWN, id="another-project"),
    pytest.param(_target(project_id=None, run_project_id=2), UNKNOWN, id="unseen-repository"),
    pytest.param(_target(status="stopped"), _not_running("stopped"), id="stopped"),
    pytest.param(_target(status="escalated"), _not_running("escalated"), id="escalated"),
    pytest.param(_target(status="done"), _not_running("done"), id="done"),
    pytest.param(_target(status="canceled"), _not_running("canceled"), id="canceled"),
    pytest.param(_target(lease=None, live=False), NO_LEASE, id="no-lease"),
    pytest.param(_target(lease=STALE, live=False), DEAD, id="dead-lease"),
    pytest.param(_target(lease=replace(STALE, accepting=False), live=False), DEAD, id="dead-lease-with-closed-window"),
    pytest.param(_target(lease=replace(LEASE, accepting=False)), CLOSING, id="closed-window"),
    pytest.param(_target(), LEASE, id="live-accepting"),
])
def test_the_controllable_lease_is_judged_in_c8_order(target, judged):
    assert _judged(target) == judged


@pytest.mark.parametrize("rows, command, covering", [
    pytest.param((_row(0, "pause"),), "pause", _row(0, "pause"), id="pause-after-pause"),
    pytest.param((_row(0, "cancel"),), "pause", _row(0, "cancel"), id="pause-after-cancel"),
    pytest.param((_row(0, "pause"),), "cancel", None, id="cancel-after-pause"),
    pytest.param((_row(0, "cancel"),), "cancel", _row(0, "cancel"), id="cancel-after-cancel"),
    pytest.param((), "pause", None, id="nothing-recorded"),
    pytest.param((_row(0, "pause"), _row(1, "cancel"), _row(2, "cancel")), "cancel", _row(1, "cancel"), id="first-covering"),
])
def test_a_pause_is_covered_by_a_pause_or_a_cancel_and_a_cancel_only_by_a_cancel(rows, command, covering):
    assert ControlLife(rows).covering(command) == covering


@pytest.mark.parametrize("rows, effective", [
    pytest.param((_row(0, "pause"),), "pause", id="pause-only"),
    pytest.param((_row(0, "pause"), _row(1, "cancel")), "cancel", id="pause-then-cancel"),
    pytest.param((_row(0, "cancel"),), "cancel", id="cancel-only"),
])
def test_cancel_beats_pause_in_the_effective_command(rows, effective):
    assert ControlLife(rows).effective() == effective
```

- [ ] **Step 3: Run both to verify they fail**

Run: `uv run pytest tests/modules/runstore/domain/test_errors.py tests/modules/runstore/domain/test_control_request.py -q`
Expected: collection errors, `ImportError: cannot import name 'DeadRunError'` and
`ModuleNotFoundError: ... control_request`.

- [ ] **Step 4: Implement the errors**

In `unlit/modules/runstore/domain/errors.py`, add `from datetime import datetime` to the imports (after
`from pathlib import Path` the order is `from datetime import datetime`, `from pathlib import Path`,
`from typing import Literal`; ruff's `I` rule sorts them).

Replace `UnknownRunError` (l. 148-176) with:

```python
class UnknownRunError(RuntimeError):
    """A run the projection does not hold was asked for.

    `run_id` `None` means the most recent run of `root`'s project was asked for and it has none. `root` is the resolved
    repository folder the lookup was scoped to, or `None` for a lookup by id across every project. With `cursor`,
    `run_id` is a `--before` value that is neither a run id nor an ISO 8601 timestamp, whatever `root` is. With
    `control`, a pause or cancel was asked of a run the requesting repository's project does not hold, and the message
    names `unlit runs`. With `gone` and a `root`, the run was found earlier and is not found any more. The message says
    which.
    """

    def __init__(
        self, run_id: str | None, root: Path | None, *, cursor: bool = False, gone: bool = False, control: bool = False
    ) -> None:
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
        elif control:
            message = f"run {run_id!r} is not in the projection (`unlit runs` lists the ones that are)"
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

After `class UnknownAttemptError(CliError): ...` add:

```python
class NotRunningError(CliError):
    """A pause or cancel (`command`) was asked of the run `run_id`, whose recorded `status` is not `started`.

    The message names the run, its status, `command`, `unlit status` and `unlit resume`. `run_id` and `status` are kept.
    """

    def __init__(self, run_id: str, status: str, command: str) -> None:
        super().__init__(
            f"run {run_id} is {status}, not started, so there is nothing to {command}; `unlit status {run_id}` shows it,"
            f" and `unlit resume {run_id}` continues a stopped or escalated run"
        )
        self.run_id = run_id
        self.status = status


class DeadRunError(CliError):
    """A pause or cancel was asked of the run `run_id`, recorded `started`, that no live process holds.

    `lease` `None`: no process holds its lease. Otherwise `lease` is the dead lease, and the message names its pid, its
    host and its heartbeat's age at `now` in whole seconds, truncated toward zero. The message points at `unlit resume`
    and `unlit reset`. `run_id` and `lease` are kept.
    """

    def __init__(self, run_id: str, lease: LeaseRow | None, now: datetime) -> None:
        if lease is None:
            message = (
                f"run {run_id} is recorded started but no process holds its lease; it is not running, so"
                f" `unlit resume {run_id}` picks it up, or `unlit reset {run_id}` closes it"
            )
        else:
            age = int((now - lease.heartbeat_at).total_seconds())
            message = (
                f"run {run_id} is not running: its lease is held by pid {lease.pid} on {lease.host}, last heartbeat"
                f" {age}s ago; `unlit resume {run_id}` picks it up, or `unlit reset {run_id}` closes it"
            )
        super().__init__(message)
        self.run_id = run_id
        self.lease = lease


class NotAcceptingError(CliError):
    """A pause or cancel was asked of the run `run_id`, whose lease is live but no longer accepts requests: it is
    finishing. The message names `unlit status`. `run_id` is kept."""

    def __init__(self, run_id: str) -> None:
        super().__init__(
            f"run {run_id} is finishing and no longer accepts pause or cancel; `unlit status {run_id}` shows how it ends"
        )
        self.run_id = run_id
```

- [ ] **Step 5: Implement `ControlRecord` and the rules**

In `unlit/modules/runstore/domain/published.py`, change the module docstring to
`"""The values the module hands out as they are: the records a run's journal writes, and the answer to a control request."""`.
Add the imports `from unlit.kernel.stop import Command` and
`from unlit.modules.runstore.domain.lease_row import ControlRow` (ruff sorts them), and append:

```python
@dataclass(frozen=True)
class ControlRecord:
    """The answer to a pause or cancel request: `row` is the request reported (the one just recorded, or the earlier one
    of the lease's life that covers it), `already` whether an earlier one covered it (then nothing was recorded), and
    `effective` the strongest command now recorded for the lease's life, `cancel` over `pause`."""

    row: ControlRow
    already: bool
    effective: Command
```

Create `unlit/modules/runstore/domain/control_request.py`:

```python
from dataclasses import dataclass
from datetime import datetime

from unlit.kernel.stop import Command
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

CONTROL_SUBSUMES: dict[str, tuple[str, ...]] = {"pause": ("pause", "cancel"), "cancel": ("cancel",)}
"""The recorded commands that make a new request a no-op: a pause is covered by a pause or a cancel, a cancel only by a
cancel, so a cancel after a pause is recorded."""


@dataclass(frozen=True)
class ControlTarget:
    """What a pause or cancel request to the run `run_id` finds in the run database.

    `project_id` is the requesting repository's project id, `None` when the repository has no `projects` row;
    `run_project_id` and `status` are the run's, both `None` when the run has no `runs` row (`status` canonical, a stored
    `cancelled` read as `canceled`); `lease` is the run's lease, `None` when no process holds one; `live` whether that
    lease still holds the run, `False` when there is none.
    """

    run_id: str
    project_id: int | None
    run_project_id: int | None
    status: str | None
    lease: LeaseRow | None
    live: bool

    def lease_for(self, command: str, *, now: datetime) -> LeaseRow:
        """The lease a request of `command` is addressed to, or the first refusal that applies, in this order:
        `UnknownRunError` (its control form) when the run has no row, or the requesting repository has none, or the run
        belongs to another project; `NotRunningError` when the status is not `started`; `DeadRunError` when there is no
        lease, or the lease is not live (its text naming the heartbeat's age at `now`); `NotAcceptingError` when the
        lease no longer accepts requests."""
        if self.status is None or self.project_id is None or self.run_project_id != self.project_id:
            raise UnknownRunError(self.run_id, None, control=True)
        if self.status != "started":
            raise NotRunningError(self.run_id, self.status, command)
        if self.lease is None:
            raise DeadRunError(self.run_id, None, now)
        if not self.live:
            raise DeadRunError(self.run_id, self.lease, now)
        if not self.lease.accepting:
            raise NotAcceptingError(self.run_id)
        return self.lease


@dataclass(frozen=True)
class ControlLife:
    """The control requests addressed to one lease token, in `seq` order."""

    rows: tuple[ControlRow, ...]

    def covering(self, command: str) -> ControlRow | None:
        """The first row, in `seq` order, whose command covers a new `command` by `CONTROL_SUBSUMES`; `None` when none
        does. `command` is `pause` or `cancel`."""
        return next((row for row in self.rows if row.command in CONTROL_SUBSUMES[command]), None)

    def effective(self) -> Command:
        """`cancel` when any row is a cancel, otherwise `pause`."""
        return "cancel" if any(row.command == "cancel" for row in self.rows) else "pause"
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/domain -q`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `no-twins` reports `ControlTarget` or `ControlLife` against another class, stop and report.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/domain/errors.py unlit/modules/runstore/domain/published.py \
  unlit/modules/runstore/domain/control_request.py tests/modules/runstore/domain/test_errors.py \
  tests/modules/runstore/domain/test_control_request.py
git commit -m "feat(runstore): the control refusals and the rules of a pause or cancel request"
```

---

### Task 2: `DbControlRequests`, the one transaction

**Files:**
- Create: `unlit/modules/runstore/adapters/db_control_requests.py`
- Create test: `tests/modules/runstore/adapters/test_db_control_requests.py` (`QA`)

**Interfaces:**
- Consumes (Task 1): `ControlTarget`, `ControlLife`, `ControlRecord`; existing `DbProjects.lookup(root, connection=)`,
  `RunQueries.run_project_id(run_id, connection=)`, `RunQueries.run_status(run_id)`,
  `DbLeases.read_lease(run_id, connection=)`, `DbLeases.control_requests(run_id, lease=, connection=)`,
  `DbLeases.add_control(run_id, *, project_id, lease, command, requested_at)`, `DbEvents.insert(...)`,
  `RunsDatabase.open_db()`, `immediate(connection)`, `JournalLine.ts_text(now)`, `iso(datetime)`.
- Produces: `DbControlRequests(*, client: SqliteClient, database: RunsDatabase, projects: DbProjects,
  queries: RunQueries, leases: DbLeases, events: DbEvents)` with
  `.request(run_id: str, command: Command, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]) -> ControlRecord`.
  The sub-adapters must all be built over `client`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runstore/adapters/test_db_control_requests.py`:

```python
"""Unit: `DbControlRequests` records a pause or a cancel on a real run database, or refuses it and writes nothing."""

import contextlib
import json
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import SqliteClient
from unlit.modules.runstore.adapters.db_control_requests import DbControlRequests
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TS = "2026-10-07T11:00:00+00:00"

RUN = "run-c"

LIFE = "life-2"

LEASE = LeaseRow(
    run_id=RUN, token=LIFE, pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

STALE = replace(LEASE, heartbeat_at=NOW - timedelta(seconds=31))

UNKNOWN = "run 'run-c' is not in the projection (`unlit runs` lists the ones that are)"

NO_LEASE = (
    "run run-c is recorded started but no process holds its lease; it is not running, so `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it"
)

DEAD = (
    "run run-c is not running: its lease is held by pid 41 on h, last heartbeat 31s ago; `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it"
)

CLOSING = "run run-c is finishing and no longer accepts pause or cancel; `unlit status run-c` shows how it ends"


def _not_running(status: str) -> str:
    return (
        f"run run-c is {status}, not started, so there is nothing to pause; `unlit status run-c` shows it, and"
        " `unlit resume run-c` continues a stopped or escalated run"
    )


def _at(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


def _live(lease: LeaseRow) -> bool:
    return True


def _dead(lease: LeaseRow) -> bool:
    return False


class _Asked:
    """An `is_live` that answers `True` and keeps every lease it was asked about."""

    def __init__(self) -> None:
        self.rows: list[LeaseRow] = []

    def __call__(self, lease: LeaseRow) -> bool:
        self.rows.append(lease)
        return True


class _FailingEvents(DbEvents):
    """A `DbEvents` whose every insert fails as a full disk does."""

    def insert(self, **fields: object) -> object:
        raise sqlite3.OperationalError("disk I/O error")


def _root(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    return LocalFiles().real_path(repo)


def _db(tmp_path: Path) -> Path:
    return tmp_path / "data" / "runs.db"


def _adapter(tmp_path: Path, events: type[DbEvents] = DbEvents) -> DbControlRequests:
    client = SqliteClient(_db(tmp_path), ())
    return DbControlRequests(
        client=client, database=RunsDatabase(_db(tmp_path), RandomIds()), projects=DbProjects(client, LocalFiles()),
        queries=RunQueries(client), leases=DbLeases(client), events=events(client),
    )


def _seed(
    tmp_path: Path, *, owner: str = "repo", status: str | None = "started", lease: LeaseRow | None = LEASE,
    controls: Sequence[ControlRow] = (),
) -> None:
    """Seed the run `RUN` with `status` (`None`: no `runs` row), `lease` (`None`: no lease row) and `controls`.

    `owner` `repo`: the run belongs to the requesting repository's project (id 1); `other`: to the project of
    `/elsewhere`, the requesting repository having a row too; `unseen`: to `/elsewhere`'s project, the requesting
    repository having no row."""
    root = _root(tmp_path)
    with closing(RunsDatabase(_db(tmp_path), RandomIds()).open_db()) as connection:
        own = None
        if owner != "unseen":
            own = connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (str(root), TS)).lastrowid
        other = connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES ('/elsewhere', ?)", (TS,)).lastrowid
        project = own if owner == "repo" else other
        if status is not None:
            connection.execute(
                "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at,"
                " config, milestone_id) VALUES (?, ?, 'task', '/repo', 'main', 'unlit/', ?, NULL, '{}', NULL)",
                (project, RUN, status),
            )
        if lease is not None:
            connection.execute(
                "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (project, RUN, lease.token, lease.pid, lease.host, lease.acquired_at.isoformat(),
                 lease.heartbeat_at.isoformat(), int(lease.accepting)),
            )
        for row in controls:
            connection.execute(
                "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (project, RUN, row.seq, row.lease, row.command, row.requested_at.isoformat(),
                 None if row.handled_at is None else row.handled_at.isoformat()),
            )
        connection.commit()


def _control(seq: int, lease: str, command: str, requested_at: datetime, handled_at: datetime | None = None) -> ControlRow:
    return ControlRow(run_id=RUN, seq=seq, lease=lease, command=command, requested_at=requested_at, handled_at=handled_at)


def _tables(tmp_path: Path) -> dict[str, list[tuple]]:
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        return {
            table: connection.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
            for table in ("projects", "run_controls", "events")
        }


def _controls(tmp_path: Path) -> list[tuple[str, str]]:
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        return connection.execute("SELECT lease, command FROM run_controls WHERE run_id = ? ORDER BY seq", (RUN,)).fetchall()


def _events(tmp_path: Path) -> list[tuple]:
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        return connection.execute(
            "SELECT project_id, source, schema, story_id, card_id, phase, attempt, ts, kind, payload, run_seq FROM events"
            " WHERE run_id = ? ORDER BY seq",
            (RUN,),
        ).fetchall()


@pytest.mark.parametrize("seed, is_live, error, message", [
    pytest.param({"status": None, "lease": None}, _live, UnknownRunError, UNKNOWN, id="unknown-run"),
    pytest.param({"owner": "other"}, _live, UnknownRunError, UNKNOWN, id="another-projects-run"),
    pytest.param({"owner": "unseen"}, _live, UnknownRunError, UNKNOWN, id="unseen-repository"),
    pytest.param({"status": "stopped"}, _live, NotRunningError, _not_running("stopped"), id="not-started-stopped"),
    pytest.param({"status": "escalated"}, _live, NotRunningError, _not_running("escalated"), id="not-started-escalated"),
    pytest.param({"status": "done"}, _live, NotRunningError, _not_running("done"), id="not-started-done"),
    pytest.param({"status": "cancelled"}, _live, NotRunningError, _not_running("canceled"), id="not-started-cancelled"),
    pytest.param({"lease": None}, _live, DeadRunError, NO_LEASE, id="no-lease"),
    pytest.param({"lease": STALE}, _dead, DeadRunError, DEAD, id="dead-lease"),
    pytest.param({"lease": replace(STALE, accepting=False)}, _dead, DeadRunError, DEAD, id="dead-lease-closed-window"),
    pytest.param({"lease": replace(LEASE, accepting=False)}, _live, NotAcceptingError, CLOSING, id="closed-window"),
])
def test_a_refused_request_writes_nothing(tmp_path, seed, is_live, error, message):
    _seed(tmp_path, **seed)
    before = _tables(tmp_path)
    with pytest.raises(error) as caught:
        _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, is_live)
    assert (str(caught.value), _tables(tmp_path)) == (message, before)


@pytest.mark.parametrize("command", [pytest.param("pause", id="pause"), pytest.param("cancel", id="cancel")])
def test_an_accepted_request_is_recorded_under_its_lease(tmp_path, command):
    _seed(tmp_path)

    record = _adapter(tmp_path).request(RUN, command, _root(tmp_path), NOW, _live)

    tables = _tables(tmp_path)
    assert (record, [row[:5] + row[6:] for row in tables["run_controls"]], len(tables["projects"])) == (
        ControlRecord(row=_control(0, LIFE, command, NOW), already=False, effective=command),
        [(1, RUN, 0, LIFE, command, None)],
        2,
    )
    assert [row[5] for row in tables["run_controls"]] == [NOW.isoformat()]


def test_a_repeated_pause_is_a_no_op_that_reports_the_first_request(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)
    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)

    repeat = adapter.request(RUN, "pause", _root(tmp_path), _at(5), _live)

    assert (repeat, _controls(tmp_path)) == (
        ControlRecord(row=_control(0, LIFE, "pause", NOW), already=True, effective="pause"), [(LIFE, "pause")]
    )


def test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective(tmp_path):
    _seed(tmp_path, controls=[_control(0, LIFE, "cancel", _at(-3))])

    record = _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, _live)

    assert (record, _controls(tmp_path)) == (
        ControlRecord(row=_control(0, LIFE, "cancel", _at(-3)), already=True, effective="cancel"), [(LIFE, "cancel")]
    )


def test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)
    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)

    upgrade = adapter.request(RUN, "cancel", _root(tmp_path), _at(1), _live)
    after_upgrade = _controls(tmp_path)
    repeat = adapter.request(RUN, "cancel", _root(tmp_path), _at(2), _live)

    assert (upgrade, after_upgrade, repeat, _controls(tmp_path)) == (
        ControlRecord(row=_control(1, LIFE, "cancel", _at(1)), already=False, effective="cancel"),
        [(LIFE, "pause"), (LIFE, "cancel")],
        ControlRecord(row=_control(1, LIFE, "cancel", _at(1)), already=True, effective="cancel"),
        [(LIFE, "pause"), (LIFE, "cancel")],
    )


def test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op(tmp_path):
    _seed(tmp_path, controls=[
        _control(0, "life-1", "pause", _at(-300), handled_at=_at(-299)),
        _control(1, "life-1", "cancel", _at(-200)),
    ])

    record = _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, _live)

    assert (record, _controls(tmp_path)) == (
        ControlRecord(row=_control(2, LIFE, "pause", NOW), already=False, effective="pause"),
        [("life-1", "pause"), ("life-1", "cancel"), (LIFE, "pause")],
    )


def test_each_recorded_request_inserts_one_control_requested_event(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)

    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)
    adapter.request(RUN, "cancel", _root(tmp_path), _at(1), _live)

    events = _events(tmp_path)
    assert ([row[:9] for row in events], [json.loads(row[9]) for row in events], events[0][10] < events[1][10]) == (
        [
            (1, "live", 1, None, None, None, None, JournalLine.ts_text(NOW), "control_requested"),
            (1, "live", 1, None, None, None, None, JournalLine.ts_text(_at(1)), "control_requested"),
        ],
        [
            {"command": "pause", "lease": LIFE, "requested_at": NOW.isoformat(), "control_seq": 0},
            {"command": "cancel", "lease": LIFE, "requested_at": _at(1).isoformat(), "control_seq": 1},
        ],
        True,
    )


def test_a_no_op_request_inserts_no_event(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)

    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)
    adapter.request(RUN, "pause", _root(tmp_path), _at(5), _live)

    assert [json.loads(row[9])["control_seq"] for row in _events(tmp_path)] == [0]


def test_a_failed_event_insert_rolls_the_request_back(tmp_path):
    _seed(tmp_path)

    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        _adapter(tmp_path, _FailingEvents).request(RUN, "pause", _root(tmp_path), NOW, _live)

    assert (_controls(tmp_path), _events(tmp_path)) == ([], [])


def test_a_missing_database_is_created_and_the_request_refused_as_unknown(tmp_path):
    root = _root(tmp_path)

    with pytest.raises(UnknownRunError):
        _adapter(tmp_path).request(RUN, "pause", root, NOW, _live)

    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        projects = connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    assert (
        {"projects", "runs", "run_leases", "run_controls", "events"} <= tables,
        projects,
        {path.name for path in tmp_path.iterdir()},
        {path.name for path in _db(tmp_path).parent.iterdir()} <= {"runs.db", "runs.db-wal", "runs.db-shm"},
    ) == (True, 0, {"repo", "data"}, True)


@pytest.mark.parametrize("lease, asked", [
    pytest.param(LEASE, [LEASE], id="lease"),
    pytest.param(None, [], id="no-lease"),
])
def test_is_live_is_asked_once_about_the_lease_and_never_without_one(tmp_path, lease, asked):
    _seed(tmp_path, lease=lease)
    is_live = _Asked()

    with contextlib.suppress(DeadRunError):
        _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, is_live)

    assert is_live.rows == asked
```

Notes for the engineer:
- `run_controls`' columns in order are `project_id, run_id, seq, lease, command, requested_at, handled_at`, so `row[5]`
  is `requested_at`. In `test_an_accepted_request_is_recorded_under_its_lease`, `row[:5] + row[6:]` is every other
  column.
- The own project is id 1 because `_seed` inserts it first.

- [ ] **Step 2: Run to verify it fails**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_control_requests.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_control_requests'`.

- [ ] **Step 3: Implement the adapter**

Create `unlit/modules/runstore/adapters/db_control_requests.py`:

```python
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.transactions import immediate
from unlit.kernel.logic.iso import iso
from unlit.kernel.stop import Command
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.control_request import ControlLife, ControlTarget
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord


class DbControlRequests:
    """Records a pause or cancel request in the run database for the process that holds the run's lease.

    `client` and `database` name the same file; `projects`, `queries`, `leases` and `events` work over `client`. Touches
    no file but the database.
    """

    def __init__(
        self,
        *,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        queries: RunQueries,
        leases: DbLeases,
        events: DbEvents,
    ) -> None:
        self._client = client
        self._database = database
        self._projects = projects
        self._queries = queries
        self._leases = leases
        self._events = events

    def request(
        self, run_id: str, command: Command, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]
    ) -> ControlRecord:
        """Record `command` for the run `run_id` as the repository `root` (resolved) asks, at `now`.

        The database file is created with its schema when missing; a newer file raises `StoreSchemaError`, a table
        lacking columns `StoreColumnsError`. Everything else is one `BEGIN IMMEDIATE` transaction. In it, the
        repository's project is looked up, never created. `is_live` is asked at most once, about the run's lease, and
        never when there is none. `ControlTarget.lease_for`'s refusal is raised, and nothing is written. Next the
        requests addressed to the lease's token are read. When one covers `command`, nothing is written and the answer
        is that row with `already`. Otherwise one `run_controls` row and its `control_requested` event (source `live`,
        stamped `now`) are written together, and the answer is the new row. `effective` is worked out over every row
        addressed to the token. Any error inside the transaction rolls it back and propagates unchanged; so does a busy
        database's `sqlite3.OperationalError`.
        """
        self._database.open_db().close()
        try:
            with self._client.connect() as connection, immediate(connection):
                lease = self._leases.read_lease(run_id, connection=connection)
                target = ControlTarget(
                    run_id=run_id,
                    project_id=self._projects.lookup(root, connection=connection),
                    run_project_id=self._queries.run_project_id(run_id, connection=connection),
                    status=self._queries.run_status(run_id),
                    lease=lease,
                    live=lease is not None and is_live(lease),
                )
                held = target.lease_for(command, now=now)
                life = ControlLife(tuple(self._leases.control_requests(run_id, lease=held.token, connection=connection)))
                covering = life.covering(command)
                if covering is not None:
                    return ControlRecord(row=covering, already=True, effective=life.effective())
                row = self._leases.add_control(
                    run_id, project_id=target.run_project_id, lease=held.token, command=command, requested_at=now
                )
                self._events.insert(
                    project_id=target.run_project_id,
                    run_id=run_id,
                    ts=JournalLine.ts_text(now),
                    kind="control_requested",
                    payload={
                        "command": row.command,
                        "lease": row.lease,
                        "requested_at": iso(row.requested_at),
                        "control_seq": row.seq,
                    },
                    source="live",
                )
                after = ControlLife(tuple(self._leases.control_requests(run_id, lease=held.token, connection=connection)))
                return ControlRecord(row=row, already=False, effective=after.effective())
        finally:
            self._client.close()
```

How the sharing works: `SqliteClient.connect()` blocks nested on one thread share one connection. So `run_status`,
`add_control` and `insert`, which open their own `connect()` block, join the `immediate` transaction. `client.close()`
closes the thread's connection, so a later `request` opens a fresh one.

- [ ] **Step 4: Run to verify it passes**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_control_requests.py -q`
Expected: 23 passed (11 refusal rows, 2 accepted rows, 8 single tests, 2 `is_live` rows), 0 failed.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. `xarch` may list `db_control_requests.py` as `weak` only if no unit test reaches it. QA does, so it
should not.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/db_control_requests.py tests/modules/runstore/adapters/test_db_control_requests.py
git commit -m "feat(runstore): DbControlRequests records a pause or cancel in one BEGIN IMMEDIATE transaction"
```

---

### Task 3: `runstore`'s port, service, contract, controller and wiring

**Files:**
- Create: `unlit/modules/runstore/application/ports/control_requests.py`
- Modify: `unlit/modules/runstore/application/services/repo_read_service.py:33-39` (`_liveness`)
- Create: `unlit/modules/runstore/application/services/control_service.py`
- Modify: `unlit/modules/runstore/contract/commands.py` (append), `contract/results.py` (append),
  `contract/__init__.py`
- Modify: `unlit/modules/runstore/application/controller.py`
- Modify: `unlit/bootstrap/app.py` (`_runstore`, l. 285-381; imports)
- Create: `tests/fakes/fake_control_requests.py`
- Modify: `tests/modules/runstore/application/helpers.py`
- Create test: `tests/modules/runstore/application/test_request_control.py` (`QI`)

**Interfaces:**
- Consumes: Task 1's errors and `ControlRecord`; Task 2's `DbControlRequests`.
- Produces:
  - `ControlRequests.request(run_id: str, command: Command, root: Path, now: datetime,
    is_live: Callable[[LeaseRow], bool]) -> ControlRecord`.
  - `ControlService(reader: ControlRequests, folders: RepoFolders, clock: Clock, processes: Processes)` with
    `.request(run_id: str, command: str, repo_dir: Path) -> ControlRecord`.
  - Contract: `RequestControl(run_id: str, command: Command, repo_dir: Path)`, `ControlRecorded(record: ControlRecord)`,
    `ControlRequestRefused(kind: str, message: str)`, `RequestControlResult`, and `ControlRecord` re-exported.
  - `RunstoreController(..., *, journal=..., control: ControlService)` and
    `.request_control(cmd: RequestControl) -> RequestControlResult`.
  - `FakeControlRequests(record=None, *, raises=None, probe=())` with `.calls` and `.verdicts`.
  - `controller(..., control_requests: FakeControlRequests | None = None)` in the test helpers.

- [ ] **Step 1: Write the fake**

Create `tests/fakes/fake_control_requests.py`:

```python
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord


class FakeControlRequests:
    """`ControlRequests` that answers `record`, or raises `raises` when it is set; with neither, a call raises
    `AssertionError`. Each call's `(run_id, command, root, now)` is kept in `calls`, and the answers its `is_live` gives
    about each lease of `probe`, in order, as one tuple in `verdicts`."""

    def __init__(
        self, record: ControlRecord | None = None, *, raises: BaseException | None = None, probe: Sequence[LeaseRow] = ()
    ) -> None:
        self.record = record
        self.raises = raises
        self.probe = tuple(probe)
        self.calls: list[tuple[str, str, Path, datetime]] = []
        self.verdicts: list[tuple[bool, ...]] = []

    def request(
        self, run_id: str, command: str, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]
    ) -> ControlRecord:
        self.calls.append((run_id, command, root, now))
        self.verdicts.append(tuple(is_live(lease) for lease in self.probe))
        if self.raises is not None:
            raise self.raises
        if self.record is None:
            raise AssertionError("FakeControlRequests was asked without a scripted record")
        return self.record
```

- [ ] **Step 2: Extend the test helper**

In `tests/modules/runstore/application/helpers.py` add the imports
`from tests.fakes.fake_control_requests import FakeControlRequests` and
`from unlit.modules.runstore.application.services.control_service import ControlService` (ruff sorts them). Add the
parameter `control_requests: FakeControlRequests | None = None,` after `journal: RunJournal | None = None,`, and add
this keyword to the `RunstoreController(...)` call after `journal=...`:

```python
        control=ControlService(
            reader=FakeControlRequests() if control_requests is None else control_requests,
            folders=folders,
            clock=clock,
            processes=processes,
        ),
```

- [ ] **Step 3: Write the failing use-case test**

Create `tests/modules/runstore/application/test_request_control.py`:

```python
"""Use case: record a pause or a cancel for the process that holds a run."""

from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_control_requests import FakeControlRequests
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ControlRecord, ControlRecorded, ControlRequestRefused, RequestControl
from unlit.modules.runstore.domain.errors import (
    DeadRunError,
    NotAcceptingError,
    NotRunningError,
    StoreSchemaError,
    UnknownRunError,
)
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

REPO = Path("/work/repo")

RUN = "run-c"

IN_REPO = FakeRepoFolders({REPO: REPO}, {REPO})

NOWHERE = FakeRepoFolders({Path("missing"): Path("/work/missing")}, set())

NEW_PAUSE = ControlRecord(row=ControlRow(RUN, 0, "life-2", "pause", NOW, None), already=False, effective="pause")

COVERED = ControlRecord(
    row=ControlRow(RUN, 0, "life-2", "cancel", NOW - timedelta(seconds=3), None), already=True, effective="cancel"
)


def _lease(*, host: str = HERE, pid: int = 41, age: float = 5.0) -> LeaseRow:
    return LeaseRow(
        run_id=RUN, token="life-2", pid=pid, host=host, acquired_at=NOW - timedelta(minutes=5),
        heartbeat_at=NOW - timedelta(seconds=age), accepting=True,
    )


UNKNOWN = UnknownRunError(RUN, None, control=True)

NOT_RUNNING = NotRunningError(RUN, "stopped", "pause")

DEAD = DeadRunError(RUN, _lease(age=31), NOW)

CLOSING = NotAcceptingError(RUN)

SCHEMA = StoreSchemaError(Path("/d/runs.db"), 2, 1)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"control_requests": FakeControlRequests(NEW_PAUSE), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(NEW_PAUSE), id="recorded",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(COVERED), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(COVERED), id="already-recorded",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=UNKNOWN), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("UnknownRunError", str(UNKNOWN)), id="unknown-run",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=NOT_RUNNING), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("NotRunningError", str(NOT_RUNNING)), id="not-running",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=DEAD), "folders": IN_REPO}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("DeadRunError", str(DEAD)), id="dead-run",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=CLOSING), "folders": IN_REPO}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("NotAcceptingError", str(CLOSING)), id="not-accepting",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=SCHEMA), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("StoreSchemaError", str(SCHEMA)), id="store-schema",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(NEW_PAUSE), "folders": NOWHERE}, RequestControl(RUN, "pause", Path("missing")),
        ControlRequestRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-missing",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(NEW_PAUSE), "folders": IN_REPO}, RequestControl(RUN, "resume", REPO),
        ControlRequestRefused("ValueError", "unknown control command 'resume'; expected one of pause, cancel"),
        id="unknown-command",
    ),
])
def test_request_control(given, when, then):
    assert controller(**given).request_control(when) == then


def test_one_now_judges_liveness_and_stamps_the_request():
    port, clock = FakeControlRequests(NEW_PAUSE), FakeClock(NOW)
    runstore = controller(control_requests=port, folders=IN_REPO, clock=clock)

    runstore.request_control(RequestControl(RUN, "pause", REPO))
    clock.advance(5)
    runstore.request_control(RequestControl(RUN, "cancel", REPO))

    assert (port.calls, clock.reads) == (
        [(RUN, "pause", REPO, NOW), (RUN, "cancel", REPO, NOW + timedelta(seconds=5))], 2
    )


@pytest.mark.parametrize("folders, when", [
    pytest.param(
        FakeRepoFolders({}, set(), raises=AssertionError("located before the command was checked")),
        RequestControl(RUN, "resume", REPO), id="unknown-command",
    ),
    pytest.param(NOWHERE, RequestControl(RUN, "pause", Path("missing")), id="repo-dir-missing"),
])
def test_nothing_is_asked_before_the_command_and_the_folder_are_checked(folders, when):
    port, clock = FakeControlRequests(NEW_PAUSE), FakeClock(NOW)

    answer = controller(control_requests=port, folders=folders, clock=clock).request_control(when)

    assert (type(answer), port.calls, clock.reads) == (ControlRequestRefused, [], 0)


@pytest.mark.parametrize("lease, alive, verdict", [
    pytest.param(_lease(), {41: True}, True, id="fresh-here-alive"),
    pytest.param(_lease(), {41: False}, False, id="fresh-here-dead-pid"),
    pytest.param(_lease(host="other-host", pid=99), {}, True, id="fresh-other-host-dead-pid"),
    pytest.param(_lease(age=30), {41: True}, True, id="heartbeat-on-the-boundary"),
    pytest.param(_lease(age=31), {41: True}, False, id="stale-31s"),
])
def test_liveness_is_judged_on_this_host(lease, alive, verdict):
    port = FakeControlRequests(NEW_PAUSE, probe=[lease])

    controller(control_requests=port, folders=IN_REPO, processes=FakeProcesses(HERE, alive)).request_control(
        RequestControl(RUN, "pause", REPO)
    )

    assert port.verdicts == [(verdict,)]
```

`fresh-other-host-dead-pid` gives `FakeProcesses` no pid at all, so any probe would raise `KeyError`. The row passing
therefore proves another host's pid is never probed.

- [ ] **Step 4: Run to verify it fails**

Run: `uv run pytest tests/modules/runstore/application/test_request_control.py -q`
Expected: collection error, `ImportError: cannot import name 'ControlRecord' from 'unlit.modules.runstore.contract'`
(or the helper's `ModuleNotFoundError` for `control_service`).

- [ ] **Step 5: Implement the port**

Create `unlit/modules/runstore/application/ports/control_requests.py`:

```python
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import Command
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord


class ControlRequests(Protocol):
    def request(
        self, run_id: str, command: Command, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]
    ) -> ControlRecord:
        """Record `command` at `now` for the process that holds the run `run_id`, as the repository folder `root`
        (resolved) asks, and answer the request reported, whether an earlier one of the lease's life already covered it,
        and the command now in effect. The refusal is raised with nothing written: `UnknownRunError` (control form)
        when the run is not the repository's project's, `NotRunningError`, `DeadRunError` (a lease is live when
        `is_live` says so; it is asked at most once, never without a lease), `NotAcceptingError`; and the store's own
        errors."""
        ...
```

- [ ] **Step 6: Let `_liveness` take a given `now`**

In `unlit/modules/runstore/application/services/repo_read_service.py`, add `from datetime import datetime` and replace
`_liveness` with:

```python
    def _liveness(self, now: datetime | None = None) -> Callable[[LeaseRow], bool]:
        now = self._clock.now() if now is None else now
        here = self._processes.host()

        def is_live(lease: LeaseRow) -> bool:
            return lease.is_live(now=now, here=here, pid_alive=lease.host == here and self._processes.alive(lease.pid))

        return is_live
```

(The existing callers pass nothing, so their single clock read is unchanged.)

- [ ] **Step 7: Implement the service**

Create `unlit/modules/runstore/application/services/control_service.py`:

```python
from pathlib import Path
from typing import get_args

from unlit.kernel.stop import Command
from unlit.modules.runstore.application.ports.control_requests import ControlRequests
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.domain.published import ControlRecord

_COMMANDS: tuple[str, ...] = get_args(Command)


class ControlService(RepoReadService[ControlRequests]):
    def request(self, run_id: str, command: str, repo_dir: Path) -> ControlRecord:
        """Record `command` for the process that holds the run `run_id`, as the repository `repo_dir` (as typed) asks.

        A `command` other than `pause` or `cancel` raises `ValueError` before anything is located, read or written; a
        `repo_dir` that is no folder raises `RepoDirError` before the clock is read. The clock is read once: that `now`
        judges the lease on this host, its pid probed only for a lease of this host, and stamps the request. The store's
        answer is returned and its refusals raised as they are.
        """
        if command not in _COMMANDS:
            raise ValueError(f"unknown control command {command!r}; expected one of {', '.join(_COMMANDS)}")
        root = self._root(repo_dir)
        now = self._clock.now()
        return self._reader.request(run_id, command, root, now, self._liveness(now))
```

- [ ] **Step 8: Implement the contract**

Append to `unlit/modules/runstore/contract/commands.py` (add `from unlit.kernel.stop import Command` to its imports):

```python
@dataclass(frozen=True)
class RequestControl:
    """Ask the process that holds the run `run_id` to `pause` or `cancel` it at its next phase boundary, as the
    repository `repo_dir` (as typed) asks."""

    run_id: str
    command: Command
    repo_dir: Path
```

Append to `unlit/modules/runstore/contract/results.py` (add
`from unlit.modules.runstore.domain.published import ControlRecord` to its imports):

```python
@dataclass(frozen=True)
class ControlRecorded:
    """The request is recorded, or an earlier one of the lease's life already covers it: `record` says which, with the
    request reported and the command now in effect."""

    record: ControlRecord


@dataclass(frozen=True)
class ControlRequestRefused:
    """The request was refused and nothing was written: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RequestControlResult = ControlRecorded | ControlRequestRefused
```

In `unlit/modules/runstore/contract/__init__.py`:
- add `RequestControl` to the `commands` import;
- add `ControlRecorded`, `ControlRequestRefused` and `RequestControlResult` to the `results` import;
- add `ControlRecord` to the `domain.published` import;
- append to `__all__`: `"RequestControl", "ControlRecorded", "ControlRequestRefused", "RequestControlResult", "ControlRecord",`.

- [ ] **Step 9: Implement the controller method**

In `unlit/modules/runstore/application/controller.py`:
- add `from unlit.modules.runstore.application.services.control_service import ControlService`;
- add `ControlRecorded`, `ControlRequestRefused`, `RequestControl` and `RequestControlResult` to the contract import
  list, in sorted position;
- in `__init__`, after `journal: JournalService,` add `control: ControlService,`, and in the body
  `self._control = control`;
- add the method after `save_checkpoint`:

```python
    def request_control(self, cmd: RequestControl) -> RequestControlResult:
        """`ControlRecorded` with the store's record once the request is recorded or found already covered;
        `ControlRequestRefused` with the error's class name and text for every refusal (`UnknownRunError`,
        `NotRunningError`, `DeadRunError`, `NotAcceptingError`, `RepoDirError`, an unknown command's `ValueError`, the
        store's schema, column, read and busy errors), nothing written. Any other exception, a busy write's
        `sqlite3.OperationalError` included, propagates."""
        try:
            record = self._control.request(cmd.run_id, cmd.command, cmd.repo_dir)
        except _REFUSED as error:
            return ControlRequestRefused(kind=type(error).__name__, message=str(error))
        return ControlRecorded(record)
```

(`NotRunningError`, `DeadRunError` and `NotAcceptingError` subclass `CliError`, which is already in `_REFUSED`.)

- [ ] **Step 10: Wire it in the composition root**

In `unlit/bootstrap/app.py` add the imports
`from unlit.modules.runstore.adapters.db_control_requests import DbControlRequests` and
`from unlit.modules.runstore.application.services.control_service import ControlService` (sorted). In `_runstore`,
after `store_folders_service = ...` add:

```python
    control_service = ControlService(
        reader=DbControlRequests(
            client=run_store, database=database, projects=projects, queries=queries, leases=leases, events=events
        ),
        folders=folders,
        clock=clock,
        processes=processes,
    )
```

and in the `RunstoreController(...)` call, after `journal=JournalService(ClosedRunJournal()),` add
`control=control_service,`. Nothing else in `bootstrap/` changes.

- [ ] **Step 11: Run to verify it passes**

Run: `uv run pytest tests/modules/runstore -q && uv run pytest tests/acceptance -q`
Expected: all pass (the acceptance tests prove the composition root still builds).

- [ ] **Step 12: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. `scenario-coverage` needs both variants of `RequestControlResult` in `test_request_control`'s table,
and it has both. If `pass-through` lists `request_control`, stop and report: it is not expected to, because the method
holds a `try`.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/runstore/application unlit/modules/runstore/contract unlit/bootstrap/app.py \
  tests/fakes/fake_control_requests.py tests/modules/runstore/application/helpers.py \
  tests/modules/runstore/application/test_request_control.py
git commit -m "feat(runstore): RequestControl through RunstoreController.request_control, built over DbControlRequests"
```

---

### Task 4: `runs`' control value, refusal, port method and fake

**Files:**
- Create: `unlit/modules/runs/domain/control_request.py`
- Modify: `unlit/modules/runs/domain/errors.py` (after `RecordsRefusedError`, l. 56-63)
- Modify: `unlit/modules/runs/application/ports/run_records.py`
- Modify: `tests/fakes/fake_run_records.py`
- Modify test: `tests/modules/runs/application/ports/test_run_records.py` (`PR`)
- Modify test: `tests/modules/runs/domain/test_errors.py` (`DE`)

**Interfaces:**
- Produces:
  - `ControlRequest(command: Command, effective: Command, requested_at: datetime, already_requested: bool)`, frozen.
  - `ControlRefusedError(kind: str, message: str)`: a `RuntimeError` with `.kind`, `.message` and
    `str(error) == message`.
  - `RunRecords.request_control(run_id: str, command: Command, repo_dir: Path) -> ControlRequest`.
  - `FakeRunRecords(..., control_answers: Mapping[str, ControlRequest | ControlRefusedError] | None = None)`. Its
    `.control_answers` is a mutable `dict`, and `request_control` journals
    `("request_control", run_id, command, repo_dir)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/domain/test_errors.py` add `ControlRefusedError` to the errors import (sorted) and append:

```python
def test_a_control_refusal_keeps_its_kind_and_reads_as_its_message():
    error = ControlRefusedError("NotRunningError", "run r1 is stopped")
    assert (error.kind, error.message, str(error), isinstance(error, RuntimeError)) == (
        "NotRunningError", "run r1 is stopped", "run r1 is stopped", True
    )
```

In `tests/modules/runs/application/ports/test_run_records.py` add the imports
`from unlit.modules.runs.domain.control_request import ControlRequest` and `ControlRefusedError` to the existing
`unlit.modules.runs.domain.errors` import, then append:

```python
REQUESTED = ControlRequest("pause", "pause", BEAT, False)

REFUSAL = ControlRefusedError("NotRunningError", "run r1 is stopped")

UNSCRIPTED = ("UnknownRunError", "run 'r9' is not in the projection (`unlit runs` lists the ones that are)")


def _answer(port: RunRecords, run_id: str) -> object:
    try:
        return port.request_control(run_id, "pause", Path("rel/repo"))
    except ControlRefusedError as error:
        return error if error is REFUSAL else (error.kind, error.message)


@pytest.mark.parametrize("run_id, answer", [
    pytest.param("r1", REQUESTED, id="answered"),
    pytest.param("r2", REFUSAL, id="refused"),
    pytest.param("r9", UNSCRIPTED, id="unscripted"),
])
def test_a_control_request_answers_its_script_and_is_journalled(run_id, answer):
    fake = FakeRunRecords(control_answers={"r1": REQUESTED, "r2": REFUSAL})

    assert (_answer(fake, run_id), fake.journal) == (answer, [("request_control", run_id, "pause", Path("rel/repo"))])
```

(`BEAT` and `Path` are already defined/imported in that file.)

- [ ] **Step 2: Run to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py tests/modules/runs/application/ports/test_run_records.py -q`
Expected: collection errors (`ImportError: cannot import name 'ControlRefusedError'`).

- [ ] **Step 3: Implement the value and the error**

Create `unlit/modules/runs/domain/control_request.py`:

```python
from dataclasses import dataclass
from datetime import datetime

from unlit.kernel.stop import Command


@dataclass(frozen=True)
class ControlRequest:
    """What asking a run to pause or cancel came to: `command` the one asked for, `effective` the strongest command now
    requested for the run's current lease (`cancel` over `pause`), `requested_at` when the reported request was made
    (the earlier covering one's time when `already_requested`), and `already_requested` whether an earlier request
    already covered this one, so that nothing new was recorded."""

    command: Command
    effective: Command
    requested_at: datetime
    already_requested: bool
```

In `unlit/modules/runs/domain/errors.py`, after `RecordsRefusedError`, add:

```python
class ControlRefusedError(RuntimeError):
    """The run store refused a pause or cancel request and recorded nothing: `kind` is the refusal's name as the store
    reports it (`UnknownRunError`, `NotRunningError`, `DeadRunError`, `NotAcceptingError`, `RepoDirError`, ...),
    `message` its text; `str(error)` is exactly `message`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(message)
```

- [ ] **Step 4: Add the port method**

In `unlit/modules/runs/application/ports/run_records.py`:
- imports: add `from pathlib import Path`; change `from unlit.kernel.stop import StopSignal` to
  `from unlit.kernel.stop import Command, StopSignal`; add
  `from unlit.modules.runs.domain.control_request import ControlRequest`;
- replace the class docstring with:

```python
    """The writes `runs` makes to the records of the run it is driving (its rows, its lease and the control requests it
    applies), a control request to a run another process drives, and the reads a resume makes of them."""
```

- add after `live_claim`:

```python
    def request_control(self, run_id: str, command: Command, repo_dir: Path) -> ControlRequest:
        """Record `command` for the process that holds the run `run_id`, as the repository `repo_dir` (as typed) asks,
        to apply at its next phase boundary, and answer what is now requested. When an earlier request of the lease's
        life covers it, nothing is recorded and that one is answered. A refusal raises `ControlRefusedError` with the
        store's kind and message, and nothing is recorded."""
        ...
```

- [ ] **Step 5: Extend the fake**

In `tests/fakes/fake_run_records.py`:
- imports: add `from pathlib import Path`, `from unlit.modules.runs.domain.control_request import ControlRequest`, and
  `ControlRefusedError` to the errors import;
- add the constructor keyword `control_answers: Mapping[str, ControlRequest | ControlRefusedError] | None = None,`
  after `holder_refusal`, and in the body
  `self.control_answers: dict[str, ControlRequest | ControlRefusedError] = dict(control_answers or {})`;
- append to the class docstring, as a last paragraph:

```
    `request_control(run_id, command, repo_dir)` appends `("request_control", run_id, command, repo_dir)` and answers
    `control_answers[run_id]`, raising it when it is a `ControlRefusedError`; a run with no entry raises
    `ControlRefusedError("UnknownRunError", "run '<run_id>' is not in the projection (`unlit runs` lists the ones that
    are)")`.
```

- add the method after `live_claim`:

```python
    def request_control(self, run_id: str, command: Command, repo_dir: Path) -> ControlRequest:
        self.journal.append(("request_control", run_id, command, repo_dir))
        answer = self.control_answers.get(run_id)
        if answer is None:
            raise ControlRefusedError(
                "UnknownRunError", f"run {run_id!r} is not in the projection (`unlit runs` lists the ones that are)"
            )
        if isinstance(answer, ControlRefusedError):
            raise answer
        return answer
```

- [ ] **Step 6: Run to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py tests/modules/runs/application/ports/test_run_records.py -q`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. A `dead-code` finding on `RunRecords.request_control` is not expected: the guard checks the Protocol
class, not its methods. If one appears, stop and report it (spec §8, last bullet).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/domain/control_request.py unlit/modules/runs/domain/errors.py \
  unlit/modules/runs/application/ports/run_records.py tests/fakes/fake_run_records.py \
  tests/modules/runs/domain/test_errors.py tests/modules/runs/application/ports/test_run_records.py
git commit -m "feat(runs): RunRecords.request_control, ControlRequest and ControlRefusedError, with the fake"
```

---

### Task 5: `control_payload`

**Files:**
- Create: `unlit/modules/runs/application/logic/control_payload.py`
- Create test: `tests/modules/runs/application/logic/test_control_payload.py` (`QL`)

**Interfaces:**
- Consumes: `ControlRequest` (Task 4).
- Produces: `control_payload(run_id: str, request: ControlRequest) -> dict[str, object]`, whose keys in order are
  `run_id`, `command`, `effective`, `requested_at` (an `isoformat()` string), `already_requested` and `message`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_control_payload.py`:

```python
"""Unit: the payload `unlit pause` and `unlit cancel` answer with."""

from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runs.application.logic.control_payload import control_payload
from unlit.modules.runs.domain.control_request import ControlRequest

AT = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

EARLIER = AT - timedelta(seconds=3)

KEYS = ["run_id", "command", "effective", "requested_at", "already_requested", "message"]


@pytest.mark.parametrize("asked, payload", [
    pytest.param(
        ControlRequest("pause", "pause", AT, False),
        {"run_id": "r1", "command": "pause", "effective": "pause", "requested_at": AT.isoformat(), "already_requested": False,
         "message": "pause requested for run r1; it parks at its next phase boundary, and `unlit resume r1` continues it"},
        id="new-pause",
    ),
    pytest.param(
        ControlRequest("cancel", "cancel", AT, False),
        {"run_id": "r1", "command": "cancel", "effective": "cancel", "requested_at": AT.isoformat(), "already_requested": False,
         "message": "cancel requested for run r1; it stops at its next phase boundary and cannot be resumed"},
        id="new-cancel",
    ),
    pytest.param(
        ControlRequest("pause", "cancel", EARLIER, True),
        {"run_id": "r1", "command": "pause", "effective": "cancel", "requested_at": EARLIER.isoformat(),
         "already_requested": True, "message": "pause was already requested for run r1; the effective request is cancel"},
        id="pause-covered-by-cancel",
    ),
    pytest.param(
        ControlRequest("cancel", "cancel", EARLIER, True),
        {"run_id": "r1", "command": "cancel", "effective": "cancel", "requested_at": EARLIER.isoformat(),
         "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel"},
        id="repeated-cancel",
    ),
])
def test_the_payload_names_the_request_and_says_what_happens_next(asked, payload):
    result = control_payload("r1", asked)
    assert (list(result), result) == (KEYS, payload)
```

- [ ] **Step 2: Run to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_control_payload.py -q`
Expected: `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.control_payload'`.

- [ ] **Step 3: Implement**

Create `unlit/modules/runs/application/logic/control_payload.py`:

```python
from unlit.modules.runs.domain.control_request import ControlRequest


def control_payload(run_id: str, request: ControlRequest) -> dict[str, object]:
    """The answer to `unlit pause` or `unlit cancel` for the run `run_id`; a new dict.

    Keys in order: `run_id`; `command`, `effective` and `already_requested` as `request` has them; `requested_at` as its
    `isoformat()`; `message`. When `already_requested`, the message says `command` was already requested and names the
    effective request. Otherwise a new pause says the run parks at its next phase boundary and that
    `unlit resume <run_id>` continues it, and a new cancel says it stops there and cannot be resumed.
    """
    return {
        "run_id": run_id,
        "command": request.command,
        "effective": request.effective,
        "requested_at": request.requested_at.isoformat(),
        "already_requested": request.already_requested,
        "message": _message(run_id, request),
    }


def _message(run_id: str, request: ControlRequest) -> str:
    if request.already_requested:
        return f"{request.command} was already requested for run {run_id}; the effective request is {request.effective}"
    if request.command == "pause":
        return f"pause requested for run {run_id}; it parks at its next phase boundary, and `unlit resume {run_id}` continues it"
    return f"cancel requested for run {run_id}; it stops at its next phase boundary and cannot be resumed"
```

- [ ] **Step 4: Run to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_control_payload.py -q`
Expected: 4 passed.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/control_payload.py tests/modules/runs/application/logic/test_control_payload.py
git commit -m "feat(runs): control_payload, the answer of unlit pause and unlit cancel"
```

---

### Task 6: `runs`' contract, `ControlService` and `RunsController.pause`/`.cancel`

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py` (append), `contract/results.py` (append), `contract/__init__.py`
- Create: `unlit/modules/runs/application/services/control_service.py`
- Modify: `unlit/modules/runs/application/controller.py`
- Create: `tests/modules/runs/application/helpers.py`
- Modify: `tests/modules/runs/application/test_run.py` (l. 44, 49, 298-302)
- Create tests: `tests/modules/runs/application/test_pause.py` (`QP`), `tests/modules/runs/application/test_cancel.py`
  (`QC`)
- Modify tests: `tests/modules/runs/contract/test_commands.py`, `tests/modules/runs/contract/test_results.py`

**Interfaces:**
- Consumes: `RunRecords.request_control`, `ControlRequest`, `ControlRefusedError` (Task 4); `control_payload`
  (Task 5).
- Produces:
  - Contract: `PauseRun(run_id: str, repo_dir: Path)`, `CancelRun(run_id: str, repo_dir: Path)`,
    `ControlRequested(data: dict[str, object])`, `ControlRefused(kind: str, message: str)`,
    `PauseResult = ControlRequested | ControlRefused`, `CancelResult = ControlRequested | ControlRefused`.
  - `ControlService(records: RunRecords)` with
    `.request(run_id: str, command: Command, repo_dir: Path) -> dict[str, object]`.
  - `RunsController(card, story, milestone, board, detached, detached_board, dry, *, control: ControlService)` with
    `.pause(cmd: PauseRun) -> PauseResult` and `.cancel(cmd: CancelRun) -> CancelResult`.
  - `tests/modules/runs/application/helpers.py`: `controller(rig: Rig) -> RunsController`.

- [ ] **Step 1: Write the failing contract tests**

In `tests/modules/runs/contract/test_commands.py`, add `CancelRun` and `PauseRun` to the contract import (sorted) and
append:

```python
def test_the_control_commands_are_frozen_and_compare_by_value():
    pause, cancel = PauseRun("r1", Path(".")), CancelRun("r1", Path("."))

    with pytest.raises(dataclasses.FrozenInstanceError):
        pause.run_id = "r2"

    assert [
        pause == PauseRun("r1", Path(".")),
        cancel == CancelRun("r1", Path(".")),
        pause != PauseRun("r2", Path(".")),
        pause != PauseRun("r1", Path("rel/dir")),
        cancel != CancelRun("r2", Path(".")),
        cancel != CancelRun("r1", Path("rel/dir")),
        pause != cancel,
    ] == [True] * 7
```

In `tests/modules/runs/contract/test_results.py`, add `import dataclasses`, add `CancelResult`, `ControlRefused`,
`ControlRequested` and `PauseResult` to the contract import (sorted), and append:

```python
def test_the_control_results_are_frozen_and_compare_by_value():
    with pytest.raises(dataclasses.FrozenInstanceError):
        ControlRefused("NotRunningError", "m").kind = "DeadRunError"

    assert [
        ControlRequested({"run_id": "r1"}) == ControlRequested({"run_id": "r1"}),
        ControlRequested({"run_id": "r1"}) != ControlRequested({"run_id": "r2"}),
        ControlRefused("NotRunningError", "m") == ControlRefused("NotRunningError", "m"),
        ControlRefused("NotRunningError", "m") != ControlRefused("DeadRunError", "m"),
        ControlRefused("NotRunningError", "m") != ControlRefused("NotRunningError", "n"),
    ] == [True] * 5


def test_a_pause_or_a_cancel_is_requested_or_refused():
    assert (set(get_args(PauseResult)), set(get_args(CancelResult))) == ({ControlRequested, ControlRefused},) * 2
```

- [ ] **Step 2: Move the shared controller builder**

Create `tests/modules/runs/application/helpers.py`:

```python
from tests.modules.runs.application.services.story_rig import Rig
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.services.control_service import ControlService
from unlit.modules.runs.application.services.story_run_service import StoryRunService


def controller(rig: Rig) -> RunsController:
    """A `RunsController` over `rig`'s fakes, its control requests asked of `rig.records`."""
    return RunsController(
        rig.card_runs(), StoryRunService(rig.preflights(), rig.engine()), rig.milestone_runs(), rig.board_runs(),
        rig.detach_runs(), rig.detach_boards(), rig.dry_runs(), control=ControlService(rig.records),
    )
```

In `tests/modules/runs/application/test_run.py`:
- delete the `def controller(rig: Rig) -> RunsController:` function (l. 298-302);
- delete the imports `from unlit.modules.runs.application.controller import RunsController` (l. 44) and
  `from unlit.modules.runs.application.services.story_run_service import StoryRunService` (l. 49);
- add `from tests.modules.runs.application.helpers import controller` among the `tests.` imports (sorted).

Before deleting anything, check with `grep -n "RunsController\|StoryRunService" tests/modules/runs/application/test_run.py`
that `controller` was their only use.

- [ ] **Step 3: Write the failing use-case tests**

Create `tests/modules/runs/application/test_pause.py`:

```python
"""Use case: ask the process that holds a run to park it at its next phase boundary."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.story_rig import a_bare_rig
from unlit.modules.runs.contract import ControlRefused, ControlRequested, PauseRun
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ControlRefusedError

RUN = "r1"

AT = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

EARLIER = AT - timedelta(seconds=3)

FOLDER = Path("rel/repo")

UNKNOWN = "run 'r1' is not in the projection (`unlit runs` lists the ones that are)"

NOT_RUNNING = (
    "run r1 is stopped, not started, so there is nothing to pause; `unlit status r1` shows it, and `unlit resume r1`"
    " continues a stopped or escalated run"
)

DEAD = (
    "run r1 is recorded started but no process holds its lease; it is not running, so `unlit resume r1` picks it up, or"
    " `unlit reset r1` closes it"
)

CLOSING = "run r1 is finishing and no longer accepts pause or cancel; `unlit status r1` shows how it ends"

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {RUN: ControlRequest("pause", "pause", AT, False)}, PauseRun(RUN, FOLDER),
        ControlRequested({
            "run_id": RUN, "command": "pause", "effective": "pause", "requested_at": AT.isoformat(), "already_requested": False,
            "message": "pause requested for run r1; it parks at its next phase boundary, and `unlit resume r1` continues it",
        }),
        id="requested",
    ),
    pytest.param(
        {RUN: ControlRequest("pause", "cancel", EARLIER, True)}, PauseRun(RUN, FOLDER),
        ControlRequested({
            "run_id": RUN, "command": "pause", "effective": "cancel", "requested_at": EARLIER.isoformat(),
            "already_requested": True, "message": "pause was already requested for run r1; the effective request is cancel",
        }),
        id="already-requested",
    ),
    pytest.param({}, PauseRun(RUN, FOLDER), ControlRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        {RUN: ControlRefusedError("NotRunningError", NOT_RUNNING)}, PauseRun(RUN, FOLDER),
        ControlRefused("NotRunningError", NOT_RUNNING), id="not-running",
    ),
    pytest.param(
        {RUN: ControlRefusedError("DeadRunError", DEAD)}, PauseRun(RUN, FOLDER), ControlRefused("DeadRunError", DEAD),
        id="dead-run",
    ),
    pytest.param(
        {RUN: ControlRefusedError("NotAcceptingError", CLOSING)}, PauseRun(RUN, FOLDER),
        ControlRefused("NotAcceptingError", CLOSING), id="not-accepting",
    ),
    pytest.param(
        {RUN: ControlRefusedError("RepoDirError", REPO_DIR)}, PauseRun(RUN, FOLDER), ControlRefused("RepoDirError", REPO_DIR),
        id="repo-dir",
    ),
])
def test_pause(given, when, then):
    rig = a_bare_rig()
    rig.records.control_answers.update(given)
    assert controller(rig).pause(when) == then


def test_a_pause_asks_the_records_once_with_the_run_and_the_folder_as_given():
    rig = a_bare_rig()
    rig.records.control_answers[RUN] = ControlRequest("pause", "pause", AT, False)

    controller(rig).pause(PauseRun(RUN, FOLDER))

    assert rig.journal == [("request_control", RUN, "pause", FOLDER)]
```

Create `tests/modules/runs/application/test_cancel.py`:

```python
"""Use case: ask the process that holds a run to stop it at its next phase boundary and close it for good."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.story_rig import a_bare_rig
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ControlRefusedError

RUN = "r1"

AT = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

EARLIER = AT - timedelta(seconds=3)

FOLDER = Path("rel/repo")

UNKNOWN = "run 'r1' is not in the projection (`unlit runs` lists the ones that are)"

NOT_RUNNING = (
    "run r1 is done, not started, so there is nothing to cancel; `unlit status r1` shows it, and `unlit resume r1`"
    " continues a stopped or escalated run"
)

DEAD = (
    "run r1 is not running: its lease is held by pid 41 on h, last heartbeat 31s ago; `unlit resume r1` picks it up, or"
    " `unlit reset r1` closes it"
)

CLOSING = "run r1 is finishing and no longer accepts pause or cancel; `unlit status r1` shows how it ends"

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {RUN: ControlRequest("cancel", "cancel", AT, False)}, CancelRun(RUN, FOLDER),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": AT.isoformat(),
            "already_requested": False,
            "message": "cancel requested for run r1; it stops at its next phase boundary and cannot be resumed",
        }),
        id="requested",
    ),
    pytest.param(
        {RUN: ControlRequest("cancel", "cancel", EARLIER, True)}, CancelRun(RUN, FOLDER),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": EARLIER.isoformat(),
            "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel",
        }),
        id="already-requested",
    ),
    pytest.param({}, CancelRun(RUN, FOLDER), ControlRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        {RUN: ControlRefusedError("NotRunningError", NOT_RUNNING)}, CancelRun(RUN, FOLDER),
        ControlRefused("NotRunningError", NOT_RUNNING), id="not-running",
    ),
    pytest.param(
        {RUN: ControlRefusedError("DeadRunError", DEAD)}, CancelRun(RUN, FOLDER), ControlRefused("DeadRunError", DEAD),
        id="dead-run",
    ),
    pytest.param(
        {RUN: ControlRefusedError("NotAcceptingError", CLOSING)}, CancelRun(RUN, FOLDER),
        ControlRefused("NotAcceptingError", CLOSING), id="not-accepting",
    ),
    pytest.param(
        {RUN: ControlRefusedError("RepoDirError", REPO_DIR)}, CancelRun(RUN, FOLDER), ControlRefused("RepoDirError", REPO_DIR),
        id="repo-dir",
    ),
])
def test_cancel(given, when, then):
    rig = a_bare_rig()
    rig.records.control_answers.update(given)
    assert controller(rig).cancel(when) == then


def test_a_cancel_asks_the_records_once_with_the_run_and_the_folder_as_given():
    rig = a_bare_rig()
    rig.records.control_answers[RUN] = ControlRequest("cancel", "cancel", AT, False)

    controller(rig).cancel(CancelRun(RUN, FOLDER))

    assert rig.journal == [("request_control", RUN, "cancel", FOLDER)]
```

- [ ] **Step 4: Run to verify they fail**

Run: `uv run pytest tests/modules/runs/contract tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py -q`
Expected: collection errors (`ImportError: cannot import name 'CancelRun'`, and `control_service` missing).

- [ ] **Step 5: Implement the contract**

Append to `unlit/modules/runs/contract/commands.py`:

```python
@dataclass(frozen=True)
class PauseRun:
    """Ask the process that holds the run `run_id` to park it at its next phase boundary, as the repository `repo_dir`
    (as typed) asks."""

    run_id: str
    repo_dir: Path


@dataclass(frozen=True)
class CancelRun:
    """Ask the process that holds the run `run_id` to stop it at its next phase boundary and close it for good, as the
    repository `repo_dir` (as typed) asks."""

    run_id: str
    repo_dir: Path
```

Append to `unlit/modules/runs/contract/results.py`:

```python
@dataclass(frozen=True)
class ControlRequested:
    """The request is recorded, or an earlier one already covers it: `data` is the answer, with `run_id`, `command`,
    `effective`, `requested_at`, `already_requested` and `message`."""

    data: dict[str, object]


@dataclass(frozen=True)
class ControlRefused:
    """The request was refused and nothing was recorded: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


PauseResult = ControlRequested | ControlRefused
"""What asking a run to pause answers."""

CancelResult = ControlRequested | ControlRefused
"""What asking a run to cancel answers."""
```

In `unlit/modules/runs/contract/__init__.py`, import `CancelRun` and `PauseRun` from `commands`, and `CancelResult`,
`ControlRefused`, `ControlRequested` and `PauseResult` from `results` (sorted). Add all six to `__all__` in its
alphabetical order: `"CancelResult"`, `"CancelRun"`, `"ControlRefused"`, `"ControlRequested"`, `"PauseResult"`,
`"PauseRun"`.

- [ ] **Step 6: Implement the service**

Create `unlit/modules/runs/application/services/control_service.py`:

```python
from pathlib import Path

from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.control_payload import control_payload
from unlit.modules.runs.application.ports.run_records import RunRecords


class ControlService:
    """Asks the process that holds a run to pause or cancel it, through the run records."""

    def __init__(self, records: RunRecords) -> None:
        self._records = records

    def request(self, run_id: str, command: Command, repo_dir: Path) -> dict[str, object]:
        """The `control_payload` of recording `command` for the run `run_id`, as the repository `repo_dir` (as typed)
        asks. The records' `ControlRefusedError` propagates."""
        return control_payload(run_id, self._records.request_control(run_id, command, repo_dir))
```

- [ ] **Step 7: Implement the controller methods**

In `unlit/modules/runs/application/controller.py`:
- imports: add `from pathlib import Path`, `from unlit.kernel.stop import Command`,
  `from unlit.modules.runs.application.services.control_service import ControlService`; add `CancelResult`,
  `CancelRun`, `ControlRefused`, `ControlRequested`, `PauseResult` and `PauseRun` to the contract import list; add
  `ControlRefusedError` to the errors import list (keep every list sorted);
- `__init__`: after `dry: DryRunService,` add `*,` and then `control: ControlService,`. In the body add
  `self._control = control`;
- add after `run` (before `_previewed`):

```python
    def pause(self, cmd: PauseRun) -> PauseResult:
        """Ask the process that holds `cmd.run_id` to park the run at its next phase boundary, with `cmd.repo_dir` as
        given: `ControlRequested` with the answer's payload, or `ControlRefused` with the store's refusal (its kind and
        message), nothing recorded. Reads no setting, no clock and no board, and starts no event loop; any other
        exception propagates."""
        return self._requested("pause", cmd.run_id, cmd.repo_dir)

    def cancel(self, cmd: CancelRun) -> CancelResult:
        """Ask the process that holds `cmd.run_id` to stop the run at its next phase boundary and close it for good, with
        `cmd.repo_dir` as given: `ControlRequested` with the answer's payload, or `ControlRefused` with the store's
        refusal (its kind and message), nothing recorded. Reads no setting, no clock and no board, and starts no event
        loop; any other exception propagates."""
        return self._requested("cancel", cmd.run_id, cmd.repo_dir)

    def _requested(self, command: Command, run_id: str, repo_dir: Path) -> ControlRequested | ControlRefused:
        try:
            return ControlRequested(self._control.request(run_id, command, repo_dir))
        except ControlRefusedError as error:
            return ControlRefused(error.kind, error.message)
```

- [ ] **Step 8: Run to verify they pass**

Run: `uv run pytest tests/modules/runs -q`
Expected: all pass, `test_run.py` included (it now builds through the shared helper).

If `test_a_pause_asks_the_records_once_...` shows journal entries from building the rig's services, stop and report.
It means `controller(rig)` journals on construction, and the expected journal must then be the slice after a snapshot
taken before `pause`. Do not loosen anything else.

- [ ] **Step 9: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. `scenario-coverage` finds `PauseResult`'s and `CancelResult`'s variants in `test_pause.py` and
`test_cancel.py`.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/contract unlit/modules/runs/application/services/control_service.py \
  unlit/modules/runs/application/controller.py tests/modules/runs/application/helpers.py \
  tests/modules/runs/application/test_run.py tests/modules/runs/application/test_pause.py \
  tests/modules/runs/application/test_cancel.py tests/modules/runs/contract
git commit -m "feat(runs): RunsController.pause and .cancel answer ControlRequested or ControlRefused"
```

---

### Task 7: the `pause` and `cancel` commands

**Files:**
- Modify: `unlit/cli/dependencies.py`
- Create: `unlit/cli/commands/pause.py`, `unlit/cli/commands/cancel.py`
- Modify: `tests/cli/conftest.py`
- Create tests: `tests/cli/commands/test_pause.py` (`CP`), `tests/cli/commands/test_cancel.py` (`CC`)

**Interfaces:**
- Consumes: `RunsController.pause`/`.cancel`, `PauseRun`, `CancelRun`, `ControlRequested`, `ControlRefused` (Task 6);
  `engine_show(data, *, pretty)` and `engine_fail(kind, message, *, pretty)` in `unlit/cli/terminal.py`.
- Produces: `runs_controller(ctx: typer.Context) -> RunsController`; `pause.register(cli)` and `cancel.register(cli)`;
  the fixture `client(runs=...)`.

- [ ] **Step 1: Register the commands in the test fixture**

In `tests/cli/conftest.py`:
- add `from unlit.cli.commands import cancel as cancel_commands` and
  `from unlit.cli.commands import pause as pause_commands` (sorted among the command imports), and
  `from unlit.modules.runs.application.controller import RunsController`;
- `_Obj.__init__` gains a last parameter `runs: RunsController | None` and `self.runs = runs`;
- `build(...)` gains a last parameter `runs: RunsController | None = None`. After `backup_commands.register(cli)` add
  `pause_commands.register(cli)` and `cancel_commands.register(cli)`. Pass `runs` as the last `_Obj` argument:
  `_Obj(version, profile, projects, board, runstore, runs)`.

- [ ] **Step 2: Write the failing rendering tests**

Create `tests/cli/commands/test_pause.py`:

```python
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import ControlRefused, ControlRequested, PauseRun


def _requested(cmd: PauseRun) -> ControlRequested:
    return ControlRequested({"command": "pause", "repo_dir": cmd.repo_dir, "run_id": cmd.run_id})


def _refused(cmd: PauseRun) -> ControlRefused:
    return ControlRefused("NotRunningError", f"run {cmd.run_id} is stopped")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed, sent", [
    pytest.param(
        _requested, ["pause", "r1"], 0, '{"data":{"command":"pause","repo_dir":".","run_id":"r1"},"ok":true}\n',
        PauseRun("r1", Path(".")), id="requested",
    ),
    pytest.param(
        _requested, ["pause", "r1", "--repo-dir", "rel/dir"], 0,
        '{"data":{"command":"pause","repo_dir":"rel/dir","run_id":"r1"},"ok":true}\n', PauseRun("r1", Path("rel/dir")),
        id="requested-with-repo-dir",
    ),
    pytest.param(
        _requested, ["pause", "r1", "--pretty"], 0,
        '{\n  "data": {\n    "command": "pause",\n    "repo_dir": ".",\n    "run_id": "r1"\n  },\n  "ok": true\n}\n',
        PauseRun("r1", Path(".")), id="requested-pretty",
    ),
    pytest.param(
        _refused, ["pause", "r1"], 3, '{"error":{"message":"run r1 is stopped","type":"NotRunningError"},"ok":false}\n',
        PauseRun("r1", Path(".")), id="refused",
    ),
    pytest.param(
        _refused, ["pause", "r1", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run r1 is stopped",\n    "type": "NotRunningError"\n  },\n  "ok": false\n}\n',
        PauseRun("r1", Path(".")), id="refused-pretty",
    ),
])
def test_pause_renders_the_controllers_answer(client, answer, args, code, printed, sent):
    runs = Mock(pause=Mock(side_effect=answer))
    result = client(runs=runs)(args)
    assert (result.exit_code, result.stdout, runs.pause.call_args.args) == (code, printed, (sent,))


def test_pause_without_a_run_id_is_a_usage_error(client):
    runs = Mock()
    result = client(runs=runs)(["pause"])
    assert (result.exit_code, runs.pause.called) == (2, False)


def test_pause_help_names_its_argument_and_options(client):
    shown = _plain(client()(["pause", "--help"]).output)
    texts = ("Ask a running run to park at its next phase boundary", "unlit resume", "The running run to park.",
             "The repository whose projection is written.", "Indent the JSON envelope.")
    flags = ("RUN_ID", "--repo-dir", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 5, [True] * 3)
```

Create `tests/cli/commands/test_cancel.py`:

```python
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested


def _requested(cmd: CancelRun) -> ControlRequested:
    return ControlRequested({"command": "cancel", "repo_dir": cmd.repo_dir, "run_id": cmd.run_id})


def _refused(cmd: CancelRun) -> ControlRefused:
    return ControlRefused("NotAcceptingError", f"run {cmd.run_id} is finishing")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed, sent", [
    pytest.param(
        _requested, ["cancel", "r1"], 0, '{"data":{"command":"cancel","repo_dir":".","run_id":"r1"},"ok":true}\n',
        CancelRun("r1", Path(".")), id="requested",
    ),
    pytest.param(
        _requested, ["cancel", "r1", "--repo-dir", "rel/dir"], 0,
        '{"data":{"command":"cancel","repo_dir":"rel/dir","run_id":"r1"},"ok":true}\n', CancelRun("r1", Path("rel/dir")),
        id="requested-with-repo-dir",
    ),
    pytest.param(
        _requested, ["cancel", "r1", "--pretty"], 0,
        '{\n  "data": {\n    "command": "cancel",\n    "repo_dir": ".",\n    "run_id": "r1"\n  },\n  "ok": true\n}\n',
        CancelRun("r1", Path(".")), id="requested-pretty",
    ),
    pytest.param(
        _refused, ["cancel", "r1"], 3,
        '{"error":{"message":"run r1 is finishing","type":"NotAcceptingError"},"ok":false}\n',
        CancelRun("r1", Path(".")), id="refused",
    ),
    pytest.param(
        _refused, ["cancel", "r1", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run r1 is finishing",\n    "type": "NotAcceptingError"\n  },\n  "ok": false\n}\n',
        CancelRun("r1", Path(".")), id="refused-pretty",
    ),
])
def test_cancel_renders_the_controllers_answer(client, answer, args, code, printed, sent):
    runs = Mock(cancel=Mock(side_effect=answer))
    result = client(runs=runs)(args)
    assert (result.exit_code, result.stdout, runs.cancel.call_args.args) == (code, printed, (sent,))


def test_cancel_without_a_run_id_is_a_usage_error(client):
    runs = Mock()
    result = client(runs=runs)(["cancel"])
    assert (result.exit_code, runs.cancel.called) == (2, False)


def test_cancel_help_names_its_argument_and_options(client):
    shown = _plain(client()(["cancel", "--help"]).output)
    texts = ("Ask a running run to stop at its next phase boundary and close it for good.", "The running run to stop.",
             "The repository whose projection is written.", "Indent the JSON envelope.")
    flags = ("RUN_ID", "--repo-dir", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 4, [True] * 3)
```

- [ ] **Step 3: Run to verify they fail**

Run: `uv run pytest tests/cli/commands/test_pause.py tests/cli/commands/test_cancel.py -q`
Expected: collection error from `conftest.py`:
`ImportError: cannot import name 'pause' from 'unlit.cli.commands'`.

- [ ] **Step 4: Implement**

In `unlit/cli/dependencies.py` add `from unlit.modules.runs.application.controller import RunsController` (sorted) and:

```python
def runs_controller(ctx: typer.Context) -> RunsController:
    return ctx.obj.runs
```

Create `unlit/cli/commands/pause.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runs.contract import ControlRefused, ControlRequested, PauseRun


def pause(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The running run to park."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is written."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Ask a running run to park at its next phase boundary; `unlit resume` continues it."""
    match runs_controller(ctx).pause(PauseRun(run_id, repo_dir)):
        case ControlRequested(data):
            engine_show(data, pretty=pretty)
        case ControlRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `pause` to `cli` as a top-level command."""
    cli.command()(pause)
```

Create `unlit/cli/commands/cancel.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested


def cancel(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The running run to stop."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is written."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Ask a running run to stop at its next phase boundary and close it for good."""
    match runs_controller(ctx).cancel(CancelRun(run_id, repo_dir)):
        case ControlRequested(data):
            engine_show(data, pretty=pretty)
        case ControlRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `cancel` to `cli` as a top-level command."""
    cli.command()(cancel)
```

Do **not** register either command in `_cli()` in `unlit/bootstrap/app.py` (spec D3; Finding 41).

- [ ] **Step 5: Run to verify they pass**

Run: `uv run pytest tests/cli -q`
Expected: all pass. `_plain` strips colour codes and box borders and joins whitespace, so a wrapped help line still
matches. If a help text is still missed, Typer split it across a box border. Shorten that asserted phrase to a part
that stays in one piece, keep `unlit resume`, and assert nothing weaker.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. `pause.register` and `cancel.register` have no production caller yet. The `dead-code` guard does not
check functions (it checks Protocols and fakes), so this is expected to pass. If it does not, stop and report it
(spec §8).

- [ ] **Step 7: Commit**

```bash
git add unlit/cli/dependencies.py unlit/cli/commands/pause.py unlit/cli/commands/cancel.py tests/cli/conftest.py \
  tests/cli/commands/test_pause.py tests/cli/commands/test_cancel.py
git commit -m "feat(cli): unlit pause and unlit cancel render RunsController's answer"
```

---

### Task 8: the test map, its Findings and the README

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md`
- Modify: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: every test name created in Tasks 1–7, exactly as written there.

- [ ] **Step 1: Source line and aliases**

In `test_cli.md` l. 3, append card `2dbf639c` to the `Source:` line's card list, after `` `f809f3cb` ``.

After the dry runs' abbreviation paragraph (the one ending ``... `DY` is `tests/modules/runs/application/services/test_dry_run_service.py`.``),
add a blank line and:

```markdown
For pause and cancel: `QD` is `tests/modules/runstore/domain/test_control_request.py`; `QA` is
`tests/modules/runstore/adapters/test_db_control_requests.py`; `QI` is
`tests/modules/runstore/application/test_request_control.py`; `QL` is
`tests/modules/runs/application/logic/test_control_payload.py`; `QP` is `tests/modules/runs/application/test_pause.py`;
`QC` is `tests/modules/runs/application/test_cancel.py`; `CP` is `tests/cli/commands/test_pause.py`; `CC` is
`tests/cli/commands/test_cancel.py`.
```

- [ ] **Step 2: Replace the 18 rows**

Replace the 18 rows from `` | `test_a_request_to_an_unknown_run_is_refused:10362` | left `` through
`` | `test_a_failed_control_requested_insert_rolls_the_request_back:10781` | left `` with:

```markdown
| `test_a_request_to_an_unknown_run_is_refused:10362` | reshaped | `QA::test_a_refused_request_writes_nothing`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`, `QP::test_pause`, `QC::test_cancel`, `CP::test_pause_renders_the_controllers_answer`, `CC::test_cancel_renders_the_controllers_answer` | rows `unknown-run`, `unknown-run-control`; `refused`; no run folder is made: the adapter touches only the database (`QA::test_a_missing_database_is_created_and_the_request_refused_as_unknown`) |
| `test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status:10378` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead` | rows `stopped`, `escalated`, `done`, `canceled`, each with a live accepting lease; `not-started-*` (a stored `cancelled` reads `canceled`); `not-running` |
| `test_a_request_to_a_started_run_with_no_live_lease_is_refused:10409` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QI::test_liveness_is_judged_on_this_host`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead` | rows `no-lease`, `dead-lease`; `fresh-here-dead-pid`, `stale-31s`; `dead-no-lease`, `dead-lease`, `stale-heartbeat-age-truncates` (pid, host and age in the text) |
| `test_a_request_to_a_run_whose_window_has_closed_is_refused:10430` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing` | rows `closed-window` |
| `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed:10448` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing` | rows `dead-lease-with-closed-window`, `dead-lease-closed-window` |
| `test_a_request_to_a_live_accepting_run_is_recorded_under_its_lease:10475` | reshaped | `QA::test_an_accepted_request_is_recorded_under_its_lease`, `QI::test_request_control`, `QI::test_liveness_is_judged_on_this_host`, `QL::test_the_payload_names_the_request_and_says_what_happens_next`, `QP::test_pause`, `QC::test_cancel`, `CP::test_pause_renders_the_controllers_answer`, `CC::test_cancel_renders_the_controllers_answer` | rows `pause`, `cancel`; `recorded`; `heartbeat-on-the-boundary`, `fresh-other-host-dead-pid`; `new-pause`, `new-cancel`; `requested` (compact JSON) |
| `test_request_control_stamps_the_row_with_the_injected_clock:10503` | reshaped | `QI::test_one_now_judges_liveness_and_stamps_the_request`, `QA::test_an_accepted_request_is_recorded_under_its_lease` | one clock read per request reaches the store; the row's `requested_at` is that `now` |
| `test_request_control_refuses_a_command_it_does_not_know_and_records_nothing:10515` | reshaped | `QI::test_request_control`, `QI::test_nothing_is_asked_before_the_command_and_the_folder_are_checked` | row `unknown-command`: `ValueError`, the store never asked |
| `test_request_control_writes_the_projects_id:10531` | reshaped | `QA::test_an_accepted_request_is_recorded_under_its_lease` | the row carries the run's `project_id`; no `projects` row is added |
| `test_a_refused_request_control_creates_no_project_row:10556` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QA::test_a_missing_database_is_created_and_the_request_refused_as_unknown` | row `unseen-repository` |
| `test_a_repeated_pause_is_a_no_op_that_reports_the_first_request:10571` | moved | `QA::test_a_repeated_pause_is_a_no_op_that_reports_the_first_request` | |
| `test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective:10589` | moved | `QA::test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective` | |
| `test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op:10608` | moved | `QA::test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op` | |
| `test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op:10638` | moved | `QA::test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op` | |
| `test_a_recorded_pause_and_cancel_each_insert_one_control_requested_event:10691` | reshaped | `QA::test_each_recorded_request_inserts_one_control_requested_event` | |
| `test_a_no_op_request_inserts_no_control_requested_event:10727` | reshaped | `QA::test_a_no_op_request_inserts_no_event` | |
| `test_a_refused_request_inserts_no_control_requested_event:10769` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QI::test_nothing_is_asked_before_the_command_and_the_folder_are_checked` | `events` unchanged by every refusal; row `unknown-command` in `QI` |
| `test_a_failed_control_requested_insert_rolls_the_request_back:10781` | reshaped | `QA::test_a_failed_event_insert_rolls_the_request_back` | |
```

- [ ] **Step 3: Re-note the run-level rows (they stay `left`)**

Change only the note cell of these rows (`am` l. 11116-11402), exactly:

| row | note before | note after |
|---|---|---|
| `test_a_paused_card_run_parks_after_the_running_phase:11116` | `` `pause`: milestone 5; `run`: milestone 5 `` | `` `run`: milestone 5 `` |
| `test_a_paused_card_run_resumes_from_the_parked_phase_to_done:11146` | `` `resume`: milestone 5; `run`: milestone 5; `pause`: milestone 5 `` | `` `resume`: milestone 5; `run`: milestone 5 `` |
| `test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it:11172` | `` `resume`: milestone 5; `pause`: milestone 5; `cancel`: milestone 5; `run`: milestone 5 `` | `` `resume`: milestone 5; `run`: milestone 5 `` |
| `test_card_cancel_journals_canceled:11210` | `` `run`: milestone 5; `pause`: milestone 5 `` | `` `run`: milestone 5 `` |
| `test_a_cancel_that_meets_an_escalation_closes_the_run_but_keeps_the_rows:11227` | same as above | `` `run`: milestone 5 `` |
| `test_a_control_and_an_escalation_follow_c6_at_the_command:11257` | same as above | `` `run`: milestone 5 `` |
| `test_an_uncontrolled_card_run_holds_its_lease_then_releases_it:11285` | same as above | `` `run`: milestone 5 `` |
| `test_a_resumed_card_run_paused_mid_phase_parks_and_releases_its_lease:11368` | `` `pause`: milestone 5; `run`: milestone 5 `` | `` `run`: milestone 5 `` |
| `test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good:11402` | `` `resume`: milestone 5; `pause`: milestone 5; `run`: milestone 5 `` | `` `resume`: milestone 5; `run`: milestone 5 `` |

- [ ] **Step 4: Findings 40–43**

After Finding 39 in `## Findings`, add:

```markdown
40. `request_control` is `runstore`'s use case `RequestControl`, and `runs` reaches it through
    `RunRecords.request_control`, whose fake answers scripted values (`QP::test_pause`, `QC::test_cancel`). The adapter
    that calls `RunstoreController.request_control` is the `RunRecords` adapter's. It turns `ControlRecorded(record)`
    and the command it asked for into `ControlRequest`, and `ControlRequestRefused(kind, message)` into
    `ControlRefusedError(kind, message)`. Closed by card `67fd98f3`.
41. No acceptance test runs `unlit pause` or `unlit cancel` through the real wiring: `bootstrap` builds no
    `RunsController` yet, so the commands are registered in the rendering tests' `client` only. The composition root
    registers them in `_cli()` and adds `tests/acceptance/test_pause.py` and `test_cancel.py` (rows: unknown run, not
    started, dead run, a recorded request, `--pretty`, `--repo-dir` missing). Closed by card `67fd98f3`.
42. The control refusals name `unlit status`, `unlit resume`, `unlit reset` and `unlit runs` where `am` named `am` and
    `agent-manager runs` (design §5) (`ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`). None, by
    design.
43. Three shapes differ from the card's design because guards require it; no behaviour differs.
    `ControlRecorded` carries `runstore`'s `ControlRecord` (the row reported, `already`, `effective`), not the
    payload's four fields, because the `no-twins` guard refuses a copy of `runs`' `ControlRequest` in `runstore`'s
    contract. The adapter judges the lease's liveness once and hands the answer to the domain rule as `live`, because
    the `no-callbacks` guard refuses a callable called in `domain/`; `is_live` is still asked at most once and never
    without a lease (`QA::test_is_live_is_asked_once_about_the_lease_and_never_without_one`). `runs`' results are
    `PauseResult` and `CancelResult` (`scenario-coverage` asks for `test_pause.py` and `test_cancel.py`). None, by
    design.
```

- [ ] **Step 5: `Where each name went`**

Append these rows to that table:

```markdown
| `request_control` | `RunstoreController.request_control` over `ControlService.request` and `DbControlRequests.request`, answered to `runs` through `RunRecords.request_control` (Finding 40) |
| `_controllable_lease`, `CONTROL_SUBSUMES`, `_record_control`'s rule, `_effective_command` | `ControlTarget.lease_for`, `CONTROL_SUBSUMES`, `ControlLife.covering`, `ControlLife.effective` in `unlit/modules/runstore/domain/control_request.py` |
| `_heartbeat_age` | `DeadRunError`'s text |
| `NotRunningError`, `DeadRunError`, `NotAcceptingError` | `unlit/modules/runstore/domain/errors.py` |
| `_control_message` and the payload | `control_payload` in `unlit/modules/runs/application/logic/control_payload.py` |
| `_control`, `pause`, `cancel` (the commands) | `unlit/cli/commands/pause.py`, `cancel.py` over `RunsController.pause` / `.cancel` |
```

- [ ] **Step 6: `## Added` rows**

Append to the `## Added` table:

```markdown
| `QD::test_a_pause_is_covered_by_a_pause_or_a_cancel_and_a_cancel_only_by_a_cancel` | `CONTROL_SUBSUMES` alone, with the first covering row reported |
| `QD::test_cancel_beats_pause_in_the_effective_command` | the effective command of a lease's life |
| `QA::test_is_live_is_asked_once_about_the_lease_and_never_without_one` | rows `lease`, `no-lease` |
| `PR::test_a_control_request_answers_its_script_and_is_journalled` | rows `answered`, `refused`, `unscripted` |
| `DE::test_a_control_refusal_keeps_its_kind_and_reads_as_its_message` | `ControlRefusedError` reads as its message, unlike `RecordsRefusedError` |
| `QP::test_a_pause_asks_the_records_once_with_the_run_and_the_folder_as_given` | nothing but the one request is asked |
| `QC::test_a_cancel_asks_the_records_once_with_the_run_and_the_folder_as_given` | nothing but the one request is asked |
| `CP::test_pause_help_names_its_argument_and_options` | the help's summary, `RUN_ID`, `--repo-dir`, `--pretty` |
| `CC::test_cancel_help_names_its_argument_and_options` | the help's summary, `RUN_ID`, `--repo-dir`, `--pretty` |
| `CP::test_pause_without_a_run_id_is_a_usage_error` | exit 2, the controller never asked |
| `CC::test_cancel_without_a_run_id_is_a_usage_error` | exit 2, the controller never asked |
| `tests/modules/runs/contract/test_commands.py::test_the_control_commands_are_frozen_and_compare_by_value` | `PauseRun`, `CancelRun` |
| `tests/modules/runs/contract/test_results.py::test_the_control_results_are_frozen_and_compare_by_value` | `ControlRequested`, `ControlRefused` |
| `tests/modules/runs/contract/test_results.py::test_a_pause_or_a_cancel_is_requested_or_refused` | the members of `PauseResult` and `CancelResult` |
```

- [ ] **Step 7: README**

In `docs/project/engine-test-map/README.md`, `## Milestone 5: the files mapped`:
- change the `test_cli.md` row to
  ``| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16`, `bfe79a91`, `2dbf639c` | 87 | 76 | 11 | 36 |``
  (18 more tests, all mapped; 14 more `## Added` rows);
- in the paragraph under the table, change `eleven by `bfe79a91`, eleven of them `left`, with 22 `## Added` rows` to
  ``eleven by `bfe79a91`, eighteen by `2dbf639c`, eleven of them `left`, with 36 `## Added` rows``.

After the whole `## Milestone 5: use cases added to workflow` section (just before `## Not yet brought over`), add:

```markdown
## Milestone 5: use cases added to runstore

`runs` reaches the run database only through `runstore`'s controller. The `runstore` use cases added for it, and the `am`
function each carries:

- `RequestControl` (`RunstoreController.request_control`), carrying `am`'s `request_control` (`cli.py` l. 4312), for
  `runs`' `Pause` and `Cancel`: the refusals, the no-op rule, the `run_controls` row and its `control_requested` event
  in one `BEGIN IMMEDIATE` transaction. Proved by `tests/modules/runstore/adapters/test_db_control_requests.py` and
  `tests/modules/runstore/application/test_request_control.py` ([test_cli.md](test_cli.md), Finding 40).
```

- [ ] **Step 8: Run the map guards and every gate**

Run: `uv run pytest tests/architecture -q`
Expected: pass. `test_map_rows_name_real_tests` resolves every name and `test_findings_name_their_closing` accepts
Findings 40–43.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): pause and cancel rows, Findings 40-43, aliases QD QA QI QL QP QC CP CC"
```

---

## Self-review (done by the planner)

1. **Spec coverage.**
   - §1.1 `RequestControl`: Tasks 1–3.
   - §1.2 `runs` `Pause`/`Cancel`: Tasks 4–6.
   - §1.3 command files: Task 7.
   - §1.4 composition root: Task 3, Step 10.
   - §1.5 map: Task 8.
   - §4.1 texts: Task 1.
   - §4.2 rules: Task 1. `ControlRecord` is in `published.py` and `is_live` became `live` (Deviations 1–2).
   - §4.3 adapter bullets: Task 2. The file is created, one transaction, lookup and never create, a refusal rolls back,
     covering is a no-op, the row and event fields, `effective` after the insert, `is_live` at most once, a failed
     insert rolls back, nothing but the database is touched.
   - §4.4: Task 3. `ControlRecorded(record)` replaces the four fields (Deviation 1).
   - §4.5: Tasks 4–6. `PauseResult`/`CancelResult` replace `ControlResult` (Deviation 3).
   - §4.6: Task 7.
   - §5's error table: every row except "a busy database" is pinned. That one propagates by construction (`immediate`
     re-raises) and stays as `am` had it.
   - §6.1–6.8: each table, with the spec's row ids. QI gains `test_nothing_is_asked_...` because the
     `scenario-coverage` table allows no extra column for the "port not called, clock not read" checks.
   - §7: Task 8.
   - D3 (no `_cli()` registration): Task 7, Step 4.
   - D5: Task 1.
   - D6: Task 3, Step 7.
2. **Placeholders.** None: every step carries its code, command and expected output.
3. **Type consistency.**
   - `ControlRecord(row, already, effective)` is the same in Tasks 1, 2 and 3.
   - `ControlRequest(command, effective, requested_at, already_requested)` is the same in Tasks 4, 5 and 6.
   - `FakeRunRecords.control_answers` is the same in Tasks 4 and 6.
   - `controller(..., control_requests=...)` is the same in Task 3.
   - `DbControlRequests(*, client, database, projects, queries, leases, events)` is the same in Tasks 2 and 3.
   - `RunsController(..., *, control=)` is the same in Task 6 and `helpers.py`.
4. **Review Focus.** All five lines are pinned by named tests in Tasks 1, 2 and 7.
<!-- task-pipeline: validated -->
