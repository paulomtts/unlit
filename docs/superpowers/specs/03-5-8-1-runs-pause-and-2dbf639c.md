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
