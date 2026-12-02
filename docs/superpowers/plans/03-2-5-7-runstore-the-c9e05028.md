# 03.2.5.7 runstore: the `backup` command — spec

Card `c9e05028`, milestone 2 (`runstore`) of phase 03, story S5 (`705a2483`). Built on card 03.2.5.6 (`81e48b56`,
`watch`), 03.2.5.2 (`status`: `RunstoreController`, `engine_show`/`engine_fail`) and the store of stories S1-S3
(`RunsDatabase.open_reader`, `StoreLayout.backup_path`, `LocalRunTree.default_backup_path`, `DbEvents`), all done.

- Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design*, by line.
- Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`. It is never edited, imported
  or installed. Citations use these short names:
  - `backup.py` is `src/agent_manager/store/backup.py`.
  - `cli.py` is `src/agent_manager/cli.py`.
  - `TB` is `tests/store/test_backup.py`.
  - `TC` is `tests/test_cli_backup.py`.

No map names these two `am` test files yet. This card creates `docs/project/engine-test-map/test_backup.md` and
`test_cli_backup.md`, and no other card shares them.

## Intent

`unlit backup [--out PATH] [--pretty]` comes over from `am backup` (`cli.py:4573-4589`). It does what that command
does, prints what it prints, and exits as it exits, except for the `unlit` names in its text (B6, Finding 1). It
copies the run database `runs.db` to a new file through SQLite's online-backup API. The copy is safe while runs are
live, and an existing file is never overwritten.

What comes with it:

- From `backup.py` (all 103 lines): `backup`, `BackupResult`, `BackupRefusedError`, `BackupRefusal`, `_copy` and
  `_sidecars`.
- From `cli.py`: the command `backup_command`, and `BackupRefusedError`'s place in `HANDLED` (`cli.py:1579`).

This is `runstore`'s sixth use case, and its first that writes a file. The card adds:

- a domain value and an error;
- a port with its adapter;
- a technology helper in `infra/`, and one `LocalFiles` method;
- a service and a controller method;
- the contract types, the command and the wiring.

## Inherited constraints

| Constraint | Source |
|---|---|
| `backup` is one of the eleven commands, top level, same name and options as in `am` | design §5 l. 97-98; card |
| `runstore` takes the read sides of `cli`, `backup` among them; its database is `runs.db`, beside `unlit.db` | design §6 l. 131, 144; §7 l. 172; card |
| Pure code goes to `domain/` or `application/logic/`, outside access to `adapters/` behind a port, sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit`: `am` in text a person sees becomes `unlit`; no other word changes | design §5 l. 112-119; card |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1 and 3 are frozen | design §5; card |
| A port lands in the card whose application code first uses it (`Backups` is used by `BackupService` here) | card |
| `pydantic` only where the profile allows it; `pygents` and `grafo` are not used | design §6 l. 152-154; card |
| Code that reads the clock or a file is not pure, so it goes behind a port with an adapter | card |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test is loosened | card |
| Tests are reshaped into this repository's tiers: no private names, no monkeypatching of a product module, nothing skipped or xfailed, no wall-clock assertion (the time comes from an injected `Clock`) | design §7 l. 177-181; card |
| The test map: each `am` test of `TB` and `TC` maps to the `unlit` test that proves the same thing, or is `left` with the reason; a behaviour no test proves is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen; `contract_backup.json` keeps the `am` text | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are all green at the end of every task | card |

## Placement

Each row was checked with `uv run xarch where`. Run it again before creating each file.

| What | Goes to | Its test (tier) |
|---|---|---|
| `BackupCopy` (value) | `unlit/modules/runstore/domain/backup_copy.py` | through `R`, `I` |
| `BackupRefusal`, `BackupRefusedError` | `unlit/modules/runstore/domain/errors.py` (modified) | `E` = `tests/modules/runstore/domain/test_errors.py` (unit, modified) |
| `LocalFiles.absolute` | `unlit/infra/files.py` (modified) | through `R` (infra is tested through its adapters) |
| `copy_database` | `unlit/infra/sql/backup.py` (new) | through `R` |
| `Backups` port | `unlit/modules/runstore/application/ports/backups.py` | through `I` |
| `SqliteBackups` | `unlit/modules/runstore/adapters/sqlite_backups.py` | `R` = `tests/modules/runstore/adapters/test_sqlite_backups.py` (unit) |
| `BackupService` | `unlit/modules/runstore/application/services/backup_service.py` | `I` |
| `RunstoreController.backup` | `unlit/modules/runstore/application/controller.py` (modified) | `I` = `tests/modules/runstore/application/test_backup.py` (integration) |
| `TakeBackup`, `BackupTaken`, `BackupRefused`, `BackupResult` | `contract/commands.py`, `contract/results.py`, exported from `contract/__init__.py` | through `I`, `C` |
| the `backup` command and `register(cli)` | `unlit/cli/commands/backup.py` | `C` = `tests/cli/commands/test_backup.py` (rendering) |
| `_runstore(...)` builds the adapter and the service; `_cli()` registers `backup` after `watch` | `unlit/bootstrap/app.py` (modified) | `X` = `tests/acceptance/test_backup.py` (acceptance) |
| fake | `tests/fakes/fake_backups.py` (new); `FakeClock` reused | — |
| helpers | `tests/modules/runstore/application/helpers.py`: `controller(...)` gains `backups=` (and uses its `clock`); `tests/cli/conftest.py`: `backup_commands.register(cli)` after `watch` | — |

Why the split falls where it does:

- `adapters/` may not call `.absolute()`. A relative `--out` is taken from the current folder with symlinks *not*
  followed. So the adapter asks `LocalFiles.absolute`, beside `real_path` and `expand_user`. `RepoFolders.locate`
  follows symlinks, so it must not be used for the target: a dangling symlink must stay the target and be refused.
- The page copy into a fresh file (temporary file, one backup step, link into place, clean-up) knows no module's type,
  so it is `infra/`'s.
- The refusal checks and their order, and the translation of a link race into `BackupRefusedError`, name the module's
  error, so they are the adapter's.

If `xarch check` refuses a placement, follow its `fix:` line, not another folder. If it refuses the plan's own
reasoning (for example, it reports `copy_database` as a file no test reaches), stop and say so.

## Behaviour

### B1. The value and the error

```python
@dataclass(frozen=True)
class BackupCopy:
    path: Path
    size_bytes: int
```

`BackupCopy` is the copy written: its absolute path, as `LocalFiles.absolute` gave it, and its size in bytes. It is
`am`'s `BackupResult` under a new name, because `BackupResult` is the contract's union here (Where each name went).

```python
BackupRefusal = Literal["no_database", "target_exists", "no_target_dir"]

class BackupRefusedError(RuntimeError):
    def __init__(self, reason: BackupRefusal, path: Path) -> None: ...
```

- The message is `unlit backup refused ({reason}): {path}; nothing has been written` (`backup.py:38-40`, with `am`
  → `unlit`).
- `reason` and `path` are kept as attributes.
- `path` is the `runs.db` path for `no_database`, and the target for the other two reasons.

### B2. `LocalFiles.absolute(path: Path) -> Path`

Returns `path.absolute()`: `path` made absolute against the current folder.

- Symlinks are not followed and `..` is kept.
- Nothing is read or created.
- An absolute path is returned unchanged.

### B3. `copy_database(open_source: Callable[[], sqlite3.Connection], target: Path) -> None` (`infra/sql/backup.py`)

This is `backup.py:72-85` and `_copy`/`_sidecars` (`:89-103`), unchanged. In this order:

1. `tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")`. The handle is closed at once.
2. Inside one `try`:
   1. `source = open_source()`.
   2. `writer = sqlite3.connect(temporary)`.
   3. `source.backup(writer)`, in one step with no `pages` argument.
   4. `writer` is closed, then `source`, each in its own `finally`.
   5. `os.link(temporary, target)`. A `FileExistsError` propagates as it is.
3. In its `finally`, the temporary file and its `-wal`, `-shm` and `-journal` sidecars are each unlinked
   (`missing_ok=True`). This runs on every path: success, a failed copy, and a link race.

The function knows no module's types. It does not check the target or its folder; the caller does that (B4).

### B4. The port and its adapter

```python
class Backups(Protocol):
    def take(self, out: Path | None, now: datetime) -> BackupCopy: ...
```

The port docstring states the refusals and their order, as below.

**`SqliteBackups(database: RunsDatabase, layout: StoreLayout, tree: LocalRunTree, files: LocalFiles)`.**
`take(out, now)` is `backup.py:53-86`. In this order:

1. `source = layout.db_path`. If `not source.exists()`, raise `BackupRefusedError("no_database", source)`. Nothing has
   been created at this point: not the data folder, not `backups/`, not the target's folder.
2. `target = files.absolute(out if out is not None else tree.default_backup_path(now))`.
   - The default is `<data dir>/backups/unlit-<YYYYMMDDTHHMMSSZ>.db`, stamped from `now` in UTC.
   - `default_backup_path` creates `backups/`, and only on this step, after step 1.
3. If `os.path.lexists(target)`, raise `BackupRefusedError("target_exists", target)`. This means anything at the
   path: a file, a folder, `runs.db` itself, or a symlink, dangling ones included.
4. If `not target.parent.is_dir()`, raise `BackupRefusedError("no_target_dir", target)`. This covers a folder that is
   missing and one that is a file. Nothing is created.
5. `copy_database(self._database.open_reader, target)`.
   - A `FileExistsError` (the target appeared while the copy ran) becomes
     `BackupRefusedError("target_exists", target)`, raised `from None`.
   - Any other error propagates as it is, for example `sqlite3.OperationalError` from a failed copy, or from a
     `runs.db` removed between steps 1 and 5.
6. Returns `BackupCopy(target, target.stat().st_size)`.

What the copy is:

- It is a page copy taken through `open_reader`, which uses `mode=ro` and never `immutable`. So it holds no write
  lock, and live writers keep committing.
- It is one backup step under one read transaction. So it is a consistent prefix of the events, and it includes rows
  that are committed but still only in the `-wal`.
- It never goes through `open_db` or `open_db_for_reading`. So a `runs.db` of a newer or foreign schema is copied as
  it is, and not refused.
- An existing target's bytes and mtime are never touched. The source is never written.

### B5. The service (`BackupService(backups: Backups, clock: Clock)`)

`backup(out: Path | None) -> dict[str, object]`:

1. Reads `clock.now()` once, whether or not `out` is given, as `am` reads `_utcnow()` (`cli.py:4585`).
2. Calls `copy = backups.take(out, now)`.
3. Returns `{"path": str(copy.path), "size_bytes": copy.size_bytes}`. These are the two keys exactly, the keys of
   `asdict(BackupResult)`.

`out` is handed on as typed. The service never makes it absolute.

### B6. The controller and the contract

`RunstoreController(status, runs, events, logs, watch, backup: BackupService)` has
`backup(cmd: TakeBackup) -> BackupResult`:

- On success it returns `BackupTaken(data)`.
- A `_REFUSED` error returns `BackupRefused(kind=type(error).__name__, message=str(error))`.
- `_REFUSED` gains `BackupRefusedError`, as `am`'s `HANDLED` lists it (`cli.py:1579`). It is the same tuple every
  command uses, so a `ValueError` or `StoreBusyError` is a refusal here too, as in `am`.
- Any other error propagates (exit 1, no envelope). Examples: `sqlite3.OperationalError` and `OSError`. In `am`,
  neither is in `HANDLED`.

Contract:

- `TakeBackup(out: Path | None)`. `out` is as typed, and `None` means "not given".
- `BackupTaken(data: dict[str, object])`.
- `BackupRefused(kind: str, message: str)`.
- `BackupResult = BackupTaken | BackupRefused`.

All four are added to `__all__`.

### B7. The command (`unlit/cli/commands/backup.py`)

`register(cli)` registers the command at the top level as `backup`. The `--help` text follows `cli.py:4574-4583`,
with the changes Finding 1 lists:

- `--out` (`out: Path | None`, default `None`), help: `The file to create; default <data dir>/backups/unlit-<UTC
  stamp>.db.`
- `--pretty`, help: `Indent the JSON envelope.`
- Docstring: ``Copy `runs.db` to a new file through SQLite's online-backup API: safe while runs are live, never
  overwriting an existing file.``

Body: `match runstore_controller(ctx).backup(TakeBackup(out))`:

- `BackupTaken(data)` → `engine_show(data, pretty=pretty)`: exit 0.
- `BackupRefused(kind, message)` → `engine_fail(kind, message, pretty=pretty)`: one envelope, exit 3.

An unknown option is typer's usage error: exit 2, no envelope.

The wiring (`bootstrap/app.py`):

- `_runstore` builds `SqliteBackups(database=database, layout=layout, tree=LocalRunTree(layout, files), files=files)`
  and `BackupService(backups=..., clock=clock)`. It passes `backup=` to `RunstoreController`.
- `_cli()` calls `backup_commands.register(cli)` after `watch`.
- Building the app opens and creates no file.

### B8. What the command shows, end to end

| Given | `unlit backup ...` | Output | Exit |
|---|---|---|---|
| a `runs.db` | `--out <abs path>` | `{"ok": true, "data": {"path": "<abs path>", "size_bytes": <size of the file>}}`; the folder holds only the new file | 0 |
| | `--out rel.db` | `path` is `<current folder>/rel.db` | 0 |
| | (no `--out`) | `path` is `<data dir>/backups/unlit-<UTC stamp>.db`, and that file exists | 0 |
| | `--out` naming an existing file, a dangling symlink, or `runs.db` | `BackupRefusedError`, `unlit backup refused (target_exists): <path>; nothing has been written`; the target unchanged | 3 |
| | `--out` in a missing folder, or under a file | `… (no_target_dir): <path> …`; nothing created | 3 |
| | no `--out`, twice in the same second | the second is `target_exists`; the first copy unchanged | 3 |
| no `runs.db` | any form | `… (no_database): <data dir>/runs.db …`; the data folder not created, nor the `--out` folder | 3 |
| any | `--pretty` | the same envelope, indented | same |

In every row, nothing but the one new file is left behind: no temporary file and no sidecar.

## Tests

The test files are:

- `E` `tests/modules/runstore/domain/test_errors.py` (modified)
- `R` `tests/modules/runstore/adapters/test_sqlite_backups.py`
- `I` `tests/modules/runstore/application/test_backup.py`
- `C` `tests/cli/commands/test_backup.py`
- `X` `tests/acceptance/test_backup.py`

Rules for all of them:

- No private name.
- No monkeypatching of a product module. `am` patched `store_db.open_reader` and `cli._utcnow`. Here, a test-local
  subclass of `RunsDatabase` is handed to the adapter, whose `open_reader` fails or intrudes, and the time is
  `FakeClock`'s.
- No wall-clock assertion, and nothing skipped.
- Rows of one shape are one parametrized test with `pytest.param(..., id=...)`.

### Tiers, and why

| File | Tier | Why |
|---|---|---|
| `E` | unit | builds the error and reads its message; no I/O |
| `R` | unit | `xarch where` gives `adapters/` tests this tier. They use real SQLite and real files under `tmp_path`, with the real `copy_database` and `LocalFiles`, as `test_db_watch_reader.py` and `test_local_run_tree.py` do. Rows are written with `DbEvents` as there. A relative path is built with `os.path.relpath` against the folder the test runs in, as `test_local_repo_folders.py` does, never by changing folder |
| `I` | integration | one use case through the real controller with its port faked; one `given`/`when`/`then` table, a row per `Result` variant and per refusal, each with an `id` |
| `C` | rendering | terminal output only; a fake controller injected through `tests/cli/conftest.py`, shaped as `test_watch.py` |
| `X` | acceptance | the app built by `bootstrap/`, one command, output and exit code; seeds only files under `tmp_path` (`runs.db` made with `sqlite3` under `<tmp>/data/unlit/`); may change folder with `monkeypatch.chdir`, as `test_export.py` does |

### `E`

1. `test_backup_refused_names_its_reason_and_path`, with rows `no-database`, `target-exists` and `no-target-dir`.
   Each checks the exact message `unlit backup refused (<reason>): <path>; nothing has been written`, and the
   attributes `reason` and `path`.

### `R`: the adapter, over real files (B2-B4)

2. `test_the_copy_holds_every_event_and_reports_path_and_size` (`TB:69`):
   - The result is `BackupCopy(out, out.stat().st_size)`.
   - The folder lists only `copy.db`.
   - The copy's events equal the source's (5 rows).
   - `PRAGMA integrity_check` on the copy is `ok`.
3. `test_under_a_concurrent_writer_the_copy_is_a_consistent_prefix` (`TB:83`):
   - A writer thread commits one event per transaction.
   - The head is read before (`h0`) and after (`h1`) the copy, and `h0 <= last copied seq <= h1`.
   - The copy equals the source's rows up to that seq.
   - The copy's integrity is `ok`, and the writer raised nothing.
4. `test_the_copy_holds_rows_still_in_the_wal` (`TB:124`): with autocheckpoint off, a naive file copy of `runs.db`
   holds no event, while the backup holds seqs `[1, 2, 3]`.
5. `test_a_settled_database_is_copied` (`TB:141`): all connections are closed, and there is no `-wal` or `-shm`. The
   folder lists only the copy, which holds every event.
6. `test_a_copy_that_fails_leaves_no_temporary_file` (`TB:159`):
   - The `RunsDatabase` subclass's reader copies one page and then raises `sqlite3.OperationalError("disk I/O error")`.
   - The error propagates as it is, after exactly one page.
   - The target folder is empty: no `.copy.db.*.tmp` and no sidecar.
7. `test_the_target_is_made_absolute_and_symlinks_are_not_followed`, with rows:
   - `relative` (`TB:192`): the path is `<cwd>/<relpath>`, and it is absolute.
   - `dotdot-kept`: `a/../copy.db` is reported with its `..`.
   - `through-a-symlinked-folder`: the reported path keeps the link's name.
8. `test_the_default_target_is_stamped_under_backups` (`TB:204`): `out=None`, `now=2026-10-07T09:00Z`. The path is
   `<data>/backups/unlit-20261007T090000Z.db`, and `backups/` lists only that file.
9. `test_a_database_of_any_schema_is_copied_as_it_is` (`TB:213`), with rows:
   - `foreign-table`: a raw file with table `kept` and one row; the copy holds that row.
   - `newer-schema`: `PRAGMA user_version = 1000`; the copy has the same `user_version`.

   Neither is refused.
10. `test_refusals`, one table. `then` is the reason and the path. The message ends with `nothing has been written`.
    The listing of the folder is unchanged, and so are the existing target's bytes and mtime. Rows:
    - `existing-target` (`TB:235`)
    - `dangling-symlink` (`TB:254`): it stays a symlink.
    - `runs-db-itself` (`TB:266`): the source's events are unchanged.
    - `missing-target-dir` (`TB:324`): the folder is not created.
    - `target-dir-is-a-file` (`TB:335`): the file's bytes are unchanged.
    - `second-default-same-second` (`TB:346`): the first copy's bytes are unchanged, and `backups/` lists one file.
    - `no-database-explicit`, `no-database-default`, `no-database-missing-out-dir` (`TB:300`): `path` is
      `layout.db_path`. Neither the data folder, nor `backups/`, nor the `--out` folder is created.
11. `test_a_target_created_while_copying_is_refused` (`TB:280`):
    - The subclass's `open_reader` writes `b"intruder"` at the target, then opens the real reader.
    - The result is `target_exists`.
    - The target still holds `intruder`, and the folder lists only it.
12. `test_the_documented_restore_keeps_store_id_and_rolls_head_back` (`TB:359`):
    1. Back up after three events, then append two more.
    2. Close every connection.
    3. Move `runs.db` and its sidecars aside, and copy the backup into its place.
    4. `RunsDatabase.open_db()` on it reads the original `store_id` and the head at the time of the backup.
    5. The next insert takes `head + 1`, a seq the file set aside already used.

### `I`: the use case (B5, B6)

13. `test_backup`, one table. `given` is the `FakeBackups` answer or raise, and `FakeClock(NOW)`. `when` is a
    `TakeBackup`. `then` is the exact `Result`, plus `FakeBackups.calls`, plus `clock.reads == 1`. Rows:
    - `taken-explicit` (`TC:35`): `out` reaches the port as typed. The result is
      `BackupTaken({"path": str(path), "size_bytes": n})`, and its keys are exactly those two.
    - `taken-default` (`TC:49`): `out=None` and `now=NOW` reach the port.
    - `refused-no-database` (`TC:79`), `refused-target-exists` (`TC:63`), `refused-no-target-dir`: each gives
      `BackupRefused("BackupRefusedError", <the error's message>)`.
14. `test_an_error_the_controller_does_not_handle_propagates`, as in `test_logs.py`: the port raises
    `sqlite3.OperationalError`, and `backup` raises it.
15. `FakeBackups(copy: BackupCopy | None = None, raises: BaseException | None = None)`:
    - `take` records `(out, now)` in `calls`.
    - It raises `raises` when one is set, and otherwise returns `copy`.

### `C`: rendering (B7)

16. `test_backup_renders_the_controllers_answer`, with rows:
    - `taken` and `taken-pretty` (`TC:35`, `TC:90`): the compact envelope with sorted keys, or the indented one.
    - `refused` and `refused-pretty` (`TC:63`).
    - `arguments-reach-the-controller`: `--out rel/x.db` reaches the controller as `Path("rel/x.db")`, not made
      absolute. With no `--out`, it reaches it as `None`.
17. `test_a_usage_error_never_reaches_the_controller`: an unknown option exits 2 with no envelope.

### `X`: through the wiring (B7, B8)

18. `test_backup`, a table over `<tmp>/data`. Rows:
    - `explicit` (`TC:35`): the envelope's `path` is `str(out)` and its `size_bytes` the file's size.
    - `relative-out`: after `monkeypatch.chdir`, the `path` is under that folder.
    - `default` (`TC:49`): the `path` matches `<data>/unlit/backups/unlit-\d{8}T\d{6}Z\.db`, and the file exists.
      There is no assertion on the time itself.
    - `existing-target` (`TC:63`): exit 3, `BackupRefusedError`, `target_exists`, the path in the message, the bytes
      unchanged.
    - `no-target-dir`: exit 3.
    - `no-database` (`TC:79`): exit 3. The message names `<tmp>/data/unlit/runs.db`, and `<tmp>/data/unlit` is not
      created.
    - `pretty` (`TC:90`): more than one line, and the same document.

    Every envelope is one document of `{"ok", "data"}` or `{"ok", "error"}` only.
19. `test_backup_help_speaks_as_unlit`:
    - `unlit backup --help` shows the docstring of B7, `--out` with its help text, and `--pretty`.
    - `unlit --help` lists `backup`.
    - Neither shows `am ` or `am.db`.

## The test maps

Create both maps in the format of `test_cli_read_only.md`: a `Source:` line, `## Findings`,
`## Where each name went` and `## Tests` (`am` test | verdict | `unlit` test | note). Every row is `reshaped`, unless
it moved as it is (`moved`).

### `test_backup.md` (`TB`, 17 tests)

| `am` test | `unlit` |
|---|---|
| `:69` | `R` 2 |
| `:83` | `R` 3 |
| `:124` | `R` 4 |
| `:141` | `R` 5 |
| `:159` | `R` 6 |
| `:192` | `R` 7 `relative` |
| `:204` | `R` 8 |
| `:213` | `R` 9 (Finding 3) |
| `:235`, `:254`, `:266`, `:324`, `:335`, `:346` | `R` 10, the row of each |
| `:280` | `R` 11 |
| `:300` | `R` 10 `no-database-*`, `X` 18 `no-database` |
| `:359` | `R` 12 (Finding 4) |

Add `added` rows for `R` 7 `dotdot-kept` and `through-a-symlinked-folder`, `R` 9 `newer-schema`, and `E` 1.

`## Where each name went`:

| `am` name | `unlit` |
|---|---|
| `backup` | the checks: `SqliteBackups.take` |
| `_copy`, `_sidecars`, `_SIDECARS`, the temporary-file and link steps | `copy_database` |
| `.absolute()` | `LocalFiles.absolute` |
| `BackupResult` | `BackupCopy` |
| `BackupRefusedError`, `BackupRefusal` | `domain/errors.py` |
| `paths.db_path` | `StoreLayout.db_path` |
| `paths.default_backup_path` | `LocalRunTree.default_backup_path` (already mapped in `test_paths.md`) |
| `store_db.open_reader` | `RunsDatabase.open_reader` |

Findings:

1. The text speaks as `unlit` and names the file it copies. Three places differ from `am`:
   - The refusal message starts `unlit backup refused`.
   - The `--out` help names `unlit-<UTC stamp>.db`.
   - The docstring and the error's docstring name `runs.db` where `am` names `am.db`.

   A word-for-word `am` → `unlit` swap would name `unlit.db`, the board's database. That file is not what is copied
   (design l. 144). Flagged for the maintainer. `contract_backup.json` keeps `am`'s text, and story S6's outside
   proof maps it.
2. The default file is `backups/unlit-<stamp>.db` (`test_paths.md` Finding 3). None, by design.
3. `:213`'s unmigrated machine has no `unlit` counterpart, because no legacy database is brought over (design
   l. 100-101). The property it proves, that a backup never opens through `open_db` and so never refuses a schema, is
   `R` 9 on a foreign table and on a newer `user_version`. None, by design.
4. `:359` proves `am`'s README procedure "Backing up and restoring `am.db`". `R` 12 proves the same property on
   `runs.db`. `unlit` has no written restore procedure yet. Flagged for the maintainer: a document for it is not in
   this card.
5. `am` monkeypatched `store_db.open_reader` (`:159`, `:280`). Here, a test-local `RunsDatabase` subclass is handed to
   the adapter instead. None, by design.

### `test_cli_backup.md` (`TC`, 5 tests)

| `am` test | `unlit` |
|---|---|
| `:35` | `X` 18 `explicit`, `I` 13 `taken-explicit`, `C` 16 `taken` |
| `:49` | `X` 18 `default`, `I` 13 `taken-default`, `R` 8 |
| `:63` | `X` 18 `existing-target`, `I` 13 `refused-target-exists`, `C` 16 `refused` |
| `:79` | `X` 18 `no-database`, `I` 13 `refused-no-database` |
| `:90` | `X` 18 `pretty`, `C` 16 `taken-pretty` |

`## Where each name went`: `backup_command` → `unlit/cli/commands/backup.py`, and `BackupRefusedError` in `HANDLED`
→ `_REFUSED`.

Findings:

1. `:49` patched `cli._utcnow` to a fixed time. Here, three tests share that proof:
   - `I` 13 proves the clock's `now` reaches the port.
   - `R` 8 proves the exact stamp.
   - `X` 18 proves the name's shape through the real wiring, with no time assertion.

   None, by design.
2. The help text differs from `am`'s as `test_backup.md` Finding 1 says.

### `README.md`

- Add two rows to the milestone 2 table:
  - `test_backup.md`: card `c9e05028`, Tests 17, Mapped 17, Left 0, and Added counted from the map.
  - `test_cli_backup.md`: card `c9e05028`, Tests 5, Mapped 5, Left 0, Added 0.
- Add both maps' findings to "Milestone 2 findings", numbered from 152.
- In "Not yet brought over", remove `store/backup.py` and `backup` from the `2, runstore` source row, and remove
  `tests/store/test_{backup,…}.py`'s `backup` and `tests/test_cli_backup.py` from the milestone-2 test row.
  Leave every other name.
- Add `store/backup.py` in full and `cli.py`'s `backup` to the prose list of what milestone 2 brought over.

## Out of scope

- The outside proof (story S6), the write commands and `orchestrate` (milestones 4-5).
- `export`, `migrate` and `store/legacy.py`.
- A written restore procedure (Finding 4).
- Any change to the other commands' behaviour, to `engine_show`/`engine_fail`, `RunsDatabase`, `StoreLayout`,
  `LocalRunTree`, or the existing error texts. The one exception is `_REFUSED`, which gains one class.
- The profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml`, and the `am` checkout.

## Calls flagged for the maintainer

1. **The text names `runs.db`, not `unlit.db`** (`test_backup.md` Finding 1).
2. **The page copy is `infra/`'s `copy_database`**, and the checks and refusals are the adapter's. `LocalFiles`
   gains `absolute`, because `adapters/` may not call `.absolute()`.
3. **`am`'s `BackupResult` is `BackupCopy`**, because the contract's union takes the name `BackupResult`.
4. **No restore document** (Finding 4).

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green. The port, its adapter, the
service and the controller method land together, because the dead-code guard refuses a port no application file names.

1. B1-B6: the value, the error, `LocalFiles.absolute`, `copy_database`, the port and the adapter, the service, the
   controller method, the contract, `FakeBackups` and `helpers.py`. Tests `E` 1, `R` 2-12 and `I` 13-15.
2. B7: the command, `tests/cli/conftest.py` and `bootstrap/`. Tests `C` 16-17 and `X` 18-19.
3. The two maps and `README.md`.

If a guard refuses something, stop and say so; do not move code to escape it. Examples: `copy_database` as a file no
test reaches, `os.link` or `tempfile` in `infra/`, or the subclass of `RunsDatabase` in a unit test.

### Review focus candidates

1. The order of the checks, and what each creates. The order is `no_database` before any folder is made, then
   `target_exists`, then `no_target_dir`. `backups/` is created only on the default path, and only after the database
   check (`R` 10).
2. `lexists`, not `exists`: a dangling symlink and `runs.db` itself are refused, and a symlink is never followed to
   write through it (`R` 7, 10).
3. No leftovers on any path: success, a refusal, a failed copy, a link race. No `.<name>.*.tmp`, `-wal`, `-shm` or
   `-journal` beside the target (`R` 2, 5, 6, 11).
4. The copy is a live snapshot: WAL rows included, a consistent prefix under a writer, never `immutable`, and no
   schema refused (`R` 3, 4, 9).
5. The envelope: the keys are exactly `path` (an absolute string) and `size_bytes` (an int); a refusal is one envelope
   at exit 3; an unhandled `OSError` or `sqlite3` error is not swallowed into an envelope (`I` 13-14; `X` 18).

---

# 03.2.5.7 runstore: the `backup` command Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am backup` over as `unlit backup [--out PATH] [--pretty]`: copy `runs.db` to a new file through SQLite's online-backup API, safe while runs are live and never overwriting, with `am`'s output, refusals and exit codes, speaking as `unlit`.

**Architecture:** `runstore`'s sixth use case, built the way `logs` and `watch` were. `BackupService` reads the `Clock` once and calls one new port, `Backups` → `SqliteBackups` (the refusal checks in `am`'s order, and the translation of a link race into `BackupRefusedError`). The page copy itself (temporary file, one backup step, `os.link`, clean-up) is `infra/`'s `copy_database`, since it knows no module's type; a relative `--out` is made absolute by a new `LocalFiles.absolute`, because `adapters/` may not call `.absolute()`. `RunstoreController.backup` turns a refusal into `BackupRefused`; the command prints with the existing `engine_show`/`engine_fail`.

**Tech Stack:** Python 3.13, typer, SQLite (`sqlite3` via `RunsDatabase.open_reader`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/03-2-5-7-runstore-the-c9e05028.md` (prepended above; read it first).

## Global Constraints

- Gates, green at the end of every task: `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- `backup` is a top-level command with `am`'s name and options (`--out`, `--pretty`).
- The engine speaks as `unlit`: the refusal message starts `unlit backup refused`, the `--out` help names `unlit-<UTC stamp>.db`, and the docstrings name `runs.db` (spec Finding 1); no other word changes.
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1 and 3 are frozen; the data keys are exactly `path` and `size_bytes`.
- Pure code goes to `domain/` or `application/logic/`, outside access to `adapters/` behind a port, sequences to `application/services/`; failures become results in the controller. Code that reads the clock or a file is not pure.
- A port lands in the task whose application code first uses it: `Backups`, `SqliteBackups`, `BackupService` and `RunstoreController.backup` land together (Task 1).
- `pydantic` only where the profile allows it; `pygents` and `grafo` are not used.
- No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test is loosened.
- Tests: no private names imported from product code; no monkeypatching of a product module (a test-local `RunsDatabase` subclass is handed to the adapter instead); nothing skipped or xfailed; no wall-clock assertion (the time is `FakeClock`'s); rows of one shape are one parametrized test with `pytest.param(..., id=...)`; no `if`/`for`/`try` in a table test's body (put them in module-level helpers).
- `tests/scenario/` (and its `contract_backup.json`, which keeps `am`'s text), the profile (`architecture/unlit/unlit.yaml`), `tests/architecture/test_rules.py`, `pyproject.toml` and the `am` checkout are never edited.
- Run `uv run xarch where <path>` before creating each file. If `xarch check` refuses a placement, follow its `fix:` line; if it refuses this plan's reasoning (for example `copy_database` as a file no test reaches, `os.link` or `tempfile` in `infra/`, or a `RunsDatabase` subclass in a unit test), stop and report it; do not move code to escape it.
- Never `cd` out of the worktree; never use `pkill`/`killall`; wrap long runs in `timeout`.

## Review Focus

1. **The order of the checks, and what each creates.** `no_database` comes before any folder is made, then `target_exists`, then `no_target_dir`; `backups/` is created only on the default path and only after the database check; a missing `--out` folder is never created. Pinned in Task 1 by `R::test_refusals` (rows `no-database-explicit`, `no-database-default`, `no-database-missing-out-dir`, `missing-target-dir`, `target-dir-is-a-file`: the watched folder's entries are compared before and after, and the `absent` paths must still not exist), and in Task 2 by `X::test_backup` rows `no-database` and `no-target-dir` (every path under the test folder compared).
2. **`lexists`, not `exists`, and no symlink followed.** A dangling symlink and `runs.db` itself are refused and stay as they were; a target reached through a symlinked folder is reported with the link's name. Pinned in Task 1 by `R::test_refusals` rows `dangling-symlink`, `runs-db-itself` and `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` rows `dotdot-kept`, `through-a-symlinked-folder`.
3. **No leftovers on any path.** Success, a refusal, a failed copy and a link race leave no `.<name>.*.tmp`, `-wal`, `-shm` or `-journal` beside the target. Pinned in Task 1 by `R` tests 2, 5, 6 and 11 (`_listing` of the target's folder), and in Task 2 by `X::test_backup` (`_left` lists every path under the test folder).
4. **The copy is a live snapshot.** Rows still only in the `-wal` are included; under a concurrent writer the copy is a consistent prefix; a foreign table or a newer `user_version` is copied, never refused. Pinned in Task 1 by `R::test_the_copy_holds_rows_still_in_the_wal`, `R::test_under_a_concurrent_writer_the_copy_is_a_consistent_prefix`, `R::test_a_database_of_any_schema_is_copied_as_it_is`.
5. **The envelope.** The keys are exactly `path` (an absolute string) and `size_bytes` (an int); a refusal is one envelope at exit 3 with nothing on stderr; an `sqlite3`/`OSError` failure is not swallowed into an envelope. Pinned in Task 1 by `I::test_backup` (the whole `BackupTaken`/`BackupRefused` compared) and `I::test_an_error_the_controller_does_not_handle_propagates`, and in Task 2 by `X::test_backup` (the whole printed document compared, stderr `""`).

## Where this plan departs from the spec, and why

1. `bootstrap/app.py`'s `_runstore` builds `SqliteBackups` and `BackupService` and passes `backup=` in **Task 1**, not with the command in Task 2: `RunstoreController` gains a required `backup` argument in Task 1, and every acceptance test builds the app, so Task 1's gates need the wiring. Task 2 only adds `backup_commands.register(cli)` to `_cli()`.
2. `R` 7 (`relative` row): no test may name the current folder (`os.getcwd`, `Path.cwd`, `.absolute()` are banned in the adapter tests), so "the path is `<cwd>/<relpath>`" is proved as: the reported path is absolute, its trailing parts are exactly the relative path's, and it is the same file (`os.path.samefile`) as the one written in the test folder. The absolute rows prove equality the same way (the trailing parts of an absolute path that start with `/` are the whole path).
3. `I` 13's table has a fourth column, `calls`, for the port's recorded `(out, now)`, so that `then` stays a literal `BackupTaken(...)`/`BackupRefused(...)` (the `scenario-coverage` guard reads it); `clock.reads == 1` is asserted for every row.
4. `C` 16's `arguments-reach-the-controller` is two rows: `arguments-reach-the-controller` (`--out rel/x.db` reaches the controller as `Path("rel/x.db")`) and `arguments-no-out` (no `--out` reaches it as `None`). The echoing fake also reports `isinstance(cmd.out, Path)`, since a `Path` and a `str` print the same.
5. `X` 18 compares, for every row, every path under the test folder (`_left`: folders, SQLite files, other files' bytes, a backup stamp masked as `<stamp>`), which proves "nothing but the one new file is left behind", "the bytes unchanged" and "the data folder not created" in one assertion.

---

## File Structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/errors.py` (modify) | 1 | `BackupRefusal`, `BackupRefusedError` |
| `unlit/modules/runstore/domain/backup_copy.py` (create) | 1 | `BackupCopy` |
| `unlit/infra/files.py` (modify) | 1 | `LocalFiles.absolute` |
| `unlit/infra/sql/backup.py` (create) | 1 | `copy_database` |
| `unlit/modules/runstore/application/ports/backups.py` (create) | 1 | `Backups` |
| `unlit/modules/runstore/adapters/sqlite_backups.py` (create) | 1 | `SqliteBackups` |
| `unlit/modules/runstore/application/services/backup_service.py` (create) | 1 | `BackupService` |
| `unlit/modules/runstore/application/controller.py` (modify) | 1 | `RunstoreController.backup`; `_REFUSED` gains `BackupRefusedError` |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (modify) | 1 | `TakeBackup`, `BackupTaken`, `BackupRefused`, `BackupResult` |
| `unlit/bootstrap/app.py` (modify) | 1, 2 | `_runstore` wiring (1); `_cli` registers `backup` (2) |
| `tests/modules/runstore/domain/test_errors.py` (modify) | 1 | `E` |
| `tests/modules/runstore/adapters/test_sqlite_backups.py` (create) | 1 | `R` |
| `tests/fakes/fake_backups.py` (create) | 1 | `FakeBackups` |
| `tests/modules/runstore/application/helpers.py` (modify) | 1 | `controller(...)` gains `backups=` |
| `tests/modules/runstore/application/test_backup.py` (create) | 1 | `I` |
| `unlit/cli/commands/backup.py` (create) | 2 | the command |
| `tests/cli/conftest.py` (modify) | 2 | registers `backup` |
| `tests/cli/commands/test_backup.py` (create) | 2 | `C` |
| `tests/acceptance/test_backup.py` (create) | 2 | `X` |
| `docs/project/engine-test-map/test_backup.md`, `test_cli_backup.md` (create), `README.md` (modify) | 3 | the maps |

Abbreviations (also written into the maps): `E` `tests/modules/runstore/domain/test_errors.py`; `R` `tests/modules/runstore/adapters/test_sqlite_backups.py`; `I` `tests/modules/runstore/application/test_backup.py`; `C` `tests/cli/commands/test_backup.py`; `X` `tests/acceptance/test_backup.py`.

---

### Task 1: The use case: the error, the value, `LocalFiles.absolute`, `copy_database`, the port and its adapter, the service, the controller, the contract, the wiring (B1-B6)

**Files:**
- Modify: `unlit/modules/runstore/domain/errors.py` (imports at the top; append at the end)
- Create: `unlit/modules/runstore/domain/backup_copy.py`
- Modify: `unlit/infra/files.py` (append a method at the end of `LocalFiles`)
- Create: `unlit/infra/sql/backup.py`
- Create: `unlit/modules/runstore/application/ports/backups.py`
- Create: `unlit/modules/runstore/adapters/sqlite_backups.py`
- Create: `unlit/modules/runstore/application/services/backup_service.py`
- Modify: `unlit/modules/runstore/contract/commands.py`, `unlit/modules/runstore/contract/results.py`, `unlit/modules/runstore/contract/__init__.py`
- Modify: `unlit/modules/runstore/application/controller.py`
- Modify: `unlit/bootstrap/app.py` (`_runstore` and its imports)
- Modify: `tests/modules/runstore/domain/test_errors.py`
- Create: `tests/modules/runstore/adapters/test_sqlite_backups.py`
- Create: `tests/fakes/fake_backups.py`
- Modify: `tests/modules/runstore/application/helpers.py`
- Create: `tests/modules/runstore/application/test_backup.py`

**Interfaces:**
- Consumes (all existing): `RunsDatabase(path, ids)` with `open_reader() -> sqlite3.Connection` (mode=ro, live), `open_db()`, `RunsDatabase.store_id(connection)`; `StoreLayout(data_dir)` with `.db_path`; `LocalRunTree(layout, files).default_backup_path(now: datetime) -> Path` (creates `backups/`); `LocalFiles`; `SqliteClient(path, ())`; `DbEvents(client)` with `insert(...)`, `read(connection=...)`, `head(connection=...)`; `DbProjects(client, files).register(repo_dir, now) -> int`; `immediate(connection)` (`unlit/infra/sql/transactions.py`); `live_reader_uri(path)` (`unlit/infra/sql/opening.py`); `Clock` (`unlit/kernel/time.py`); `FakeClock(now)` with `.reads`; `helpers.controller(...)`, `helpers.NOW`.
- Produces:
  - `BackupRefusal = Literal["no_database", "target_exists", "no_target_dir"]`; `BackupRefusedError(reason: BackupRefusal, path: Path)` with `.reason`, `.path`, message `unlit backup refused ({reason}): {path}; nothing has been written` (`unlit/modules/runstore/domain/errors.py`).
  - `BackupCopy(path: Path, size_bytes: int)`, frozen dataclass (`unlit/modules/runstore/domain/backup_copy.py`).
  - `LocalFiles.absolute(path: Path) -> Path`.
  - `copy_database(open_source: Callable[[], sqlite3.Connection], target: Path) -> None` (`unlit/infra/sql/backup.py`).
  - `Backups.take(out: Path | None, now: datetime) -> BackupCopy` (port); `SqliteBackups(database: RunsDatabase, layout: StoreLayout, tree: LocalRunTree, files: LocalFiles)`.
  - `BackupService(backups: Backups, clock: Clock).backup(out: Path | None) -> dict[str, object]`.
  - `TakeBackup(out: Path | None)`; `BackupTaken(data: dict[str, object])`; `BackupRefused(kind: str, message: str)`; `BackupResult = BackupTaken | BackupRefused`; all four in `unlit.modules.runstore.contract.__all__`.
  - `RunstoreController(status, runs, events, logs, watch, backup: BackupService).backup(cmd: TakeBackup) -> BackupResult`.
  - `FakeBackups(copy: BackupCopy | None = None, raises: BaseException | None = None)` with `.calls: list[tuple[Path | None, datetime]]` (`tests/fakes/fake_backups.py`); `helpers.controller(..., backups: FakeBackups | None = None)`.

- [ ] **Step 1: Check every new path's placement**

Run:
```bash
for p in unlit/modules/runstore/domain/backup_copy.py unlit/infra/sql/backup.py unlit/modules/runstore/application/ports/backups.py unlit/modules/runstore/adapters/sqlite_backups.py unlit/modules/runstore/application/services/backup_service.py tests/modules/runstore/adapters/test_sqlite_backups.py tests/modules/runstore/application/test_backup.py tests/fakes/fake_backups.py; do uv run xarch where "$p" | head -3; done
```
Expected: each prints its `part:` (`domain/`, `infra/`, `application/ports/`, `adapters/`, `application/services/`) or `kind:` (`test, unit tier`, `test, integration tier`, `fake`) as in the File Structure table. If one names another part, stop and report it.

- [ ] **Step 2: Write the failing error test (`E` 1)**

In `tests/modules/runstore/domain/test_errors.py`, add `BackupRefusedError` as the first name of the `from unlit.modules.runstore.domain.errors import (...)` block:

```python
from unlit.modules.runstore.domain.errors import (
    BackupRefusedError,
    ClaimHeldError,
```

and append at the end of the file:

```python


@pytest.mark.parametrize("reason, path", [
    pytest.param("no_database", Path("/d/unlit/runs.db"), id="no-database"),
    pytest.param("target_exists", Path("/w/copy.db"), id="target-exists"),
    pytest.param("no_target_dir", Path("/w/missing/copy.db"), id="no-target-dir"),
])
def test_backup_refused_names_its_reason_and_path(reason, path):
    error = BackupRefusedError(reason, path)
    assert (str(error), error.reason, error.path, isinstance(error, RuntimeError)) == (
        f"unlit backup refused ({reason}): {path}; nothing has been written", reason, path, True
    )
```

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_errors.py`
Expected: FAIL, a collection error: `ImportError: cannot import name 'BackupRefusedError'`.

- [ ] **Step 4: Add the error**

In `unlit/modules/runstore/domain/errors.py`, change the first import line from `from pathlib import Path` to:

```python
from pathlib import Path
from typing import Literal
```

and append at the end of the file:

```python


BackupRefusal = Literal["no_database", "target_exists", "no_target_dir"]
"""Which check refused a backup."""


class BackupRefusedError(RuntimeError):
    """A backup will not write the copy; nothing has been written.

    `reason` names the check that refused, `path` the file it is about: the `runs.db` path for `no_database`, the target
    otherwise.
    """

    def __init__(self, reason: BackupRefusal, path: Path) -> None:
        super().__init__(f"unlit backup refused ({reason}): {path}; nothing has been written")
        self.reason = reason
        self.path = path
```

- [ ] **Step 5: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_errors.py`
Expected: PASS (the three new rows among the file's tests).

- [ ] **Step 6: Write the failing adapter tests (`R` 2-12)**

Create `tests/modules/runstore/adapters/test_sqlite_backups.py`:

```python
import os
import shutil
import sqlite3
import threading
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.opening import live_reader_uri
from unlit.infra.sql.transactions import immediate
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.sqlite_backups import SqliteBackups
from unlit.modules.runstore.domain.backup_copy import BackupCopy
from unlit.modules.runstore.domain.errors import BackupRefusedError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.store_layout import StoreLayout

NOW = datetime(2026, 10, 7, 9, 0, tzinfo=UTC)

TS = "2026-10-07T12:00:00Z"

RUN = "run-a"


def _layout(tmp: Path) -> StoreLayout:
    return StoreLayout(tmp / "data")


def _backups(tmp: Path, database: RunsDatabase | None = None) -> SqliteBackups:
    """The adapter over `<tmp>/data`, with the real collaborators; `database` replaces the real `RunsDatabase`."""
    layout, files = _layout(tmp), LocalFiles()
    return SqliteBackups(
        database=RunsDatabase(layout.db_path, RandomIds()) if database is None else database,
        layout=layout,
        tree=LocalRunTree(layout, files),
        files=files,
    )


@dataclass(frozen=True)
class _Store:
    """The run database `path`, its writing client and the id of the project `<tmp>/repo`."""

    path: Path
    client: SqliteClient
    project_id: int

    def append(self, count: int) -> None:
        """Commit `count` events of `RUN` on the calling thread's connection, one transaction each."""
        events = DbEvents(self.client)
        for _ in range(count):
            with self.client.connect() as connection, immediate(connection):
                events.insert(project_id=self.project_id, run_id=RUN, ts=TS, kind="phase_started", payload={"n": 1}, source="live")


def _store(tmp: Path, events: int = 0) -> _Store:
    """`<tmp>/data/runs.db` made by `open_db`, the project `<tmp>/repo` registered and `events` events appended; its
    client's connection on this thread stays open."""
    path = _layout(tmp).db_path
    RunsDatabase(path, RandomIds()).open_db().close()
    client = SqliteClient(path, ())
    with client.connect() as connection:
        project_id = DbProjects(client, LocalFiles()).register(tmp / "repo", NOW)
        connection.commit()
    store = _Store(path, client, project_id)
    store.append(events)
    return store


def _closed(tmp: Path, events: int = 1) -> _Store:
    """`_store(tmp, events)` with its client closed, so no connection holds the file and no `-wal` or `-shm` is left."""
    store = _store(tmp, events)
    store.client.close()
    return store


def _out_dir(tmp: Path) -> Path:
    folder = tmp / "out"
    folder.mkdir(exist_ok=True)
    return folder


def _rows(path: Path) -> list[EventRow]:
    """Every `events` row of the database file `path`, ascending by `seq`, read on a fresh read-only connection."""
    with closing(RunsDatabase(path, RandomIds()).open_reader()) as connection:
        return DbEvents(SqliteClient(path, ())).read(connection=connection)


def _head(path: Path) -> int:
    with closing(RunsDatabase(path, RandomIds()).open_reader()) as connection:
        return DbEvents(SqliteClient(path, ())).head(connection=connection)


def _integrity(path: Path) -> str:
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("PRAGMA integrity_check").fetchone()[0]


def _listing(folder: Path) -> list[str]:
    return sorted(entry.name for entry in folder.iterdir())


def _entries(folder: Path) -> dict[str, object]:
    """Each entry directly in `folder` with what it holds: a symlink its target, a folder `"folder"`, a file its bytes
    and its mtime; `{}` when `folder` is no folder."""
    if not folder.is_dir():
        return {}
    return {entry.name: _entry(entry) for entry in sorted(folder.iterdir())}


def _entry(path: Path) -> object:
    if path.is_symlink():
        return ("symlink", os.readlink(path))
    if path.is_dir():
        return "folder"
    return (path.read_bytes(), path.stat().st_mtime_ns)


class _OnePageThenFails(sqlite3.Connection):
    """A connection whose `backup` copies one page, notes in `copied` how many pages it has copied, then raises
    `disk I/O error`."""

    copied: list[int]

    def backup(self, target, *, pages=-1, progress=None, name="main", sleep=0.25):
        def fail(status: int, remaining: int, total: int) -> None:
            self.copied.append(total - remaining)
            raise sqlite3.OperationalError("disk I/O error")

        super().backup(target, pages=1, progress=fail)


class _FailingDatabase(RunsDatabase):
    """`RunsDatabase` whose `open_reader` is a live read-only `_OnePageThenFails` connection on `location`."""

    def __init__(self, location: Path) -> None:
        super().__init__(location, RandomIds())
        self.location = location
        self.copied: list[int] = []

    def open_reader(self) -> sqlite3.Connection:
        connection = sqlite3.connect(live_reader_uri(self.location), uri=True, factory=_OnePageThenFails)
        connection.copied = self.copied
        return connection


class _IntrudingDatabase(RunsDatabase):
    """`RunsDatabase` whose `open_reader` first writes `intruder` at `target`, then opens the real reader."""

    def __init__(self, location: Path, target: Path) -> None:
        super().__init__(location, RandomIds())
        self.target = target

    def open_reader(self) -> sqlite3.Connection:
        self.target.write_bytes(b"intruder")
        return super().open_reader()


def test_the_copy_holds_every_event_and_reports_path_and_size(tmp_path: Path):
    store = _store(tmp_path, events=5)
    out = _out_dir(tmp_path) / "copy.db"
    copy = _backups(tmp_path).take(out, NOW)
    assert (copy, _listing(out.parent)) == (BackupCopy(out, out.stat().st_size), ["copy.db"])
    assert (_rows(out), len(_rows(out)), _integrity(out)) == (_rows(store.path), 5, "ok")


def test_under_a_concurrent_writer_the_copy_is_a_consistent_prefix(tmp_path: Path):
    store = _store(tmp_path)
    out = _out_dir(tmp_path) / "copy.db"
    started, stop = threading.Event(), threading.Event()
    errors: list[BaseException] = []

    def write() -> None:
        try:
            for index in range(200):
                if stop.is_set():
                    return
                store.append(1)
                if index == 19:
                    started.set()
        except BaseException as error:
            errors.append(error)
        finally:
            store.client.close()
            started.set()

    writer = threading.Thread(target=write)
    writer.start()
    try:
        assert started.wait(timeout=10)
        before = _head(store.path)
        _backups(tmp_path).take(out, NOW)
        after = _head(store.path)
    finally:
        stop.set()
        writer.join(timeout=10)
    copied = _rows(out)
    last = copied[-1].seq
    assert (errors, _integrity(out), before <= last <= after) == ([], "ok", True)
    assert copied == [row for row in _rows(store.path) if row.seq <= last]


def test_the_copy_holds_rows_still_in_the_wal(tmp_path: Path):
    store = _store(tmp_path)
    with store.client.connect() as connection:
        connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        connection.execute("PRAGMA wal_autocheckpoint=0")
    store.append(3)
    wal = store.path.with_name(store.path.name + "-wal").stat().st_size
    naive = tmp_path / "naive.db"
    shutil.copyfile(store.path, naive)
    out = _out_dir(tmp_path) / "copy.db"
    _backups(tmp_path).take(out, NOW)
    assert (wal > 0, _rows(naive), [row.seq for row in _rows(out)]) == (True, [], [1, 2, 3])


def test_a_settled_database_is_copied(tmp_path: Path):
    store = _store(tmp_path, events=4)
    expected = _rows(store.path)
    store.client.close()
    sidecars = [suffix for suffix in ("-wal", "-shm") if store.path.with_name(store.path.name + suffix).exists()]
    out = _out_dir(tmp_path) / "copy.db"
    _backups(tmp_path).take(out, NOW)
    assert (sidecars, _listing(out.parent)) == ([], ["copy.db"])
    assert (_integrity(out), _rows(out)) == ("ok", expected)


def test_a_copy_that_fails_leaves_no_temporary_file(tmp_path: Path):
    store = _store(tmp_path, events=50)
    out = _out_dir(tmp_path) / "copy.db"
    database = _FailingDatabase(store.path)
    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        _backups(tmp_path, database).take(out, NOW)
    assert (database.copied, _listing(out.parent)) == ([1], [])


def _relative(tmp: Path) -> tuple[Path, Path]:
    written = _out_dir(tmp) / "copy.db"
    return Path(os.path.relpath(written)), written


def _dotdot(tmp: Path) -> tuple[Path, Path]:
    (_out_dir(tmp) / "a").mkdir()
    return tmp / "out" / "a" / ".." / "copy.db", tmp / "out" / "copy.db"


def _through_a_symlinked_folder(tmp: Path) -> tuple[Path, Path]:
    (_out_dir(tmp) / "real").mkdir()
    (tmp / "out" / "link").symlink_to(tmp / "out" / "real")
    return tmp / "out" / "link" / "copy.db", tmp / "out" / "real" / "copy.db"


@pytest.mark.parametrize("given", [
    pytest.param(_relative, id="relative"),
    pytest.param(_dotdot, id="dotdot-kept"),
    pytest.param(_through_a_symlinked_folder, id="through-a-symlinked-folder"),
])
def test_the_target_is_made_absolute_and_symlinks_are_not_followed(tmp_path: Path, given):
    _closed(tmp_path)
    out, written = given(tmp_path)
    copy = _backups(tmp_path).take(out, NOW)
    tail = Path(*copy.path.parts[len(copy.path.parts) - len(out.parts):])
    assert (copy.path.is_absolute(), tail) == (True, out)
    assert (os.path.samefile(copy.path, written), copy.size_bytes) == (True, written.stat().st_size)


def test_the_default_target_is_stamped_under_backups(tmp_path: Path):
    _closed(tmp_path)
    copy = _backups(tmp_path).take(None, NOW)
    expected = tmp_path / "data" / "backups" / "unlit-20261007T090000Z.db"
    assert (copy.path, expected.is_file(), _listing(expected.parent)) == (expected, True, [expected.name])


@pytest.mark.parametrize("statements, query, expected", [
    pytest.param(
        ("CREATE TABLE kept (value TEXT)", "INSERT INTO kept VALUES ('before')"), "SELECT value FROM kept", [("before",)],
        id="foreign-table",
    ),
    pytest.param(
        ("CREATE TABLE kept (value TEXT)", "PRAGMA user_version = 1000"), "PRAGMA user_version", [(1000,)],
        id="newer-schema",
    ),
])
def test_a_database_of_any_schema_is_copied_as_it_is(tmp_path: Path, statements, query, expected):
    path = _layout(tmp_path).db_path
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        for statement in statements:
            connection.execute(statement)
        connection.commit()
    out = _out_dir(tmp_path) / "copy.db"
    _backups(tmp_path).take(out, NOW)
    with closing(sqlite3.connect(out)) as connection:
        assert connection.execute(query).fetchall() == expected


@dataclass(frozen=True)
class _Refusal:
    """What a refused `take` is given (`out`), what it must raise (`reason`, `path`), the folder whose entries must not
    change (`watched`), and the paths that must still not exist after it (`absent`)."""

    out: Path | None
    reason: str
    path: Path
    watched: Path
    absent: tuple[Path, ...] = ()


def _existing_target(tmp: Path) -> _Refusal:
    _closed(tmp)
    out = _out_dir(tmp) / "copy.db"
    out.write_bytes(b"precious")
    return _Refusal(out, "target_exists", out, out.parent)


def _dangling_symlink(tmp: Path) -> _Refusal:
    _closed(tmp)
    out = _out_dir(tmp) / "copy.db"
    out.symlink_to(tmp / "out" / "nowhere.db")
    return _Refusal(out, "target_exists", out, out.parent)


def _runs_db_itself(tmp: Path) -> _Refusal:
    store = _closed(tmp, events=2)
    return _Refusal(store.path, "target_exists", store.path, store.path.parent)


def _missing_target_dir(tmp: Path) -> _Refusal:
    _closed(tmp)
    out = tmp / "missing" / "copy.db"
    return _Refusal(out, "no_target_dir", out, tmp, (tmp / "missing",))


def _target_dir_is_a_file(tmp: Path) -> _Refusal:
    _closed(tmp)
    blocker = tmp / "blocker"
    blocker.write_bytes(b"file")
    return _Refusal(blocker / "copy.db", "no_target_dir", blocker / "copy.db", tmp)


def _second_default_same_second(tmp: Path) -> _Refusal:
    _closed(tmp)
    first = _backups(tmp).take(None, NOW)
    return _Refusal(None, "target_exists", first.path, first.path.parent)


def _no_database(out: str | None):
    def given(tmp: Path) -> _Refusal:
        target = None if out is None else tmp / out
        return _Refusal(target, "no_database", _layout(tmp).db_path, tmp, (tmp / "data", tmp / "missing"))
    return given


@pytest.mark.parametrize("given", [
    pytest.param(_existing_target, id="existing-target"),
    pytest.param(_dangling_symlink, id="dangling-symlink"),
    pytest.param(_runs_db_itself, id="runs-db-itself"),
    pytest.param(_missing_target_dir, id="missing-target-dir"),
    pytest.param(_target_dir_is_a_file, id="target-dir-is-a-file"),
    pytest.param(_second_default_same_second, id="second-default-same-second"),
    pytest.param(_no_database("copy.db"), id="no-database-explicit"),
    pytest.param(_no_database(None), id="no-database-default"),
    pytest.param(_no_database("missing/copy.db"), id="no-database-missing-out-dir"),
])
def test_refusals(tmp_path: Path, given):
    refusal = given(tmp_path)
    before = _entries(refusal.watched)
    with pytest.raises(BackupRefusedError) as refused:
        _backups(tmp_path).take(refusal.out, NOW)
    error = refused.value
    assert (error.reason, error.path, str(error).endswith("; nothing has been written")) == (refusal.reason, refusal.path, True)
    assert (_entries(refusal.watched), [path for path in refusal.absent if os.path.lexists(path)]) == (before, [])


def test_a_target_created_while_copying_is_refused(tmp_path: Path):
    store = _closed(tmp_path)
    out = _out_dir(tmp_path) / "copy.db"
    with pytest.raises(BackupRefusedError) as refused:
        _backups(tmp_path, _IntrudingDatabase(store.path, out)).take(out, NOW)
    assert (refused.value.reason, refused.value.path, out.read_bytes(), _listing(out.parent)) == (
        "target_exists", out, b"intruder", ["copy.db"]
    )


def _set_aside(database: Path, aside: Path) -> None:
    """Move `database` and whichever of its `-wal` and `-shm` exist into the folder `aside`."""
    aside.mkdir()
    for name in (database.name, database.name + "-wal", database.name + "-shm"):
        if database.with_name(name).exists():
            database.with_name(name).rename(aside / name)


def test_the_documented_restore_keeps_store_id_and_rolls_head_back(tmp_path: Path):
    store = _store(tmp_path, events=3)
    with store.client.connect() as connection:
        original_id = RunsDatabase.store_id(connection)
    backed_up_head = _head(store.path)
    copy = _backups(tmp_path).take(_out_dir(tmp_path) / "unlit-backup.db", NOW)
    store.append(2)
    grown_head = _head(store.path)
    store.client.close()
    _set_aside(store.path, tmp_path / "aside")
    shutil.copyfile(copy.path, store.path)
    with closing(RunsDatabase(store.path, RandomIds()).open_db()) as restored:
        restored_id, restored_head = RunsDatabase.store_id(restored), DbEvents(store.client).head(connection=restored)
    reopened = _store_on(store.path, store.project_id)
    reopened.append(1)
    reopened.client.close()
    assert (original_id is not None, restored_id, grown_head, restored_head) == (True, original_id, backed_up_head + 2, backed_up_head)
    assert (_rows(store.path)[-1].seq, backed_up_head + 1 in [row.seq for row in _rows(tmp_path / "aside" / "runs.db")]) == (
        backed_up_head + 1, True
    )


def _store_on(path: Path, project_id: int) -> _Store:
    return _Store(path, SqliteClient(path, ()), project_id)
```

Notes for the reader of this file:
- `_store` makes `runs.db` with `RunsDatabase.open_db()` and closes that connection, so the schema is checkpointed into the main file; rows are then written through a `SqliteClient` with no migrations (as `bootstrap/` builds it) and `DbEvents`, one `immediate` transaction per event. The client keeps one connection per thread, so the writer thread of `R` 3 has its own.
- `_closed` closes the client, so no connection holds the file and SQLite removes `-wal`/`-shm`: the refusal rows compare folder entries (bytes and mtime) that nothing else touches.
- `_OnePageThenFails` is an `sqlite3.Connection` subclass made through `sqlite3.connect(..., factory=...)`; its `backup` copies one page and its progress callback raises, which propagates out of `Connection.backup`. `_FailingDatabase` and `_IntrudingDatabase` replace `RunsDatabase.open_reader` (spec Finding 5); no product module is patched.

- [ ] **Step 7: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_sqlite_backups.py`
Expected: FAIL, a collection error: `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.sqlite_backups'`.

- [ ] **Step 8: Add the value `BackupCopy`**

Create `unlit/modules/runstore/domain/backup_copy.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BackupCopy:
    """The copy a backup wrote: its absolute path and its size in bytes."""

    path: Path
    size_bytes: int
```

- [ ] **Step 9: Add `LocalFiles.absolute`**

Append this method at the end of class `LocalFiles` in `unlit/infra/files.py` (after `expand_user`):

```python

    def absolute(self, path: Path) -> Path:
        """`path` made absolute against the current folder, its symlinks not followed and its `..` kept; an absolute
        path is returned as it is. Nothing is read or created."""
        return path.absolute()
```

- [ ] **Step 10: Add `copy_database`**

Create `unlit/infra/sql/backup.py`:

```python
import os
import sqlite3
import tempfile
from collections.abc import Callable
from pathlib import Path

_SIDECARS = ("-wal", "-shm", "-journal")


def copy_database(open_source: Callable[[], sqlite3.Connection], target: Path) -> None:
    """Copy the database `open_source()` connects to into the new file `target`, through SQLite's online-backup API.

    The copy is built in a fresh temporary file `.<target name>.*.tmp` beside `target`, in one backup step with no page
    limit, then linked into place with `os.link`, which never overwrites: a `target` that exists by then raises
    `FileExistsError` as it is. The source connection is closed whatever happens. On every path, success or failure,
    the temporary file and its `-wal`, `-shm` and `-journal` sidecars are removed. `target` and its folder are not
    checked: the caller does that.
    """
    handle, name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    os.close(handle)
    temporary = Path(name)
    try:
        source = open_source()
        try:
            writer = sqlite3.connect(temporary)
            try:
                source.backup(writer)
            finally:
                writer.close()
        finally:
            source.close()
        os.link(temporary, target)
    finally:
        for leftover in (temporary, *(temporary.with_name(temporary.name + suffix) for suffix in _SIDECARS)):
            leftover.unlink(missing_ok=True)
```

- [ ] **Step 11: Add the port `Backups`**

Create `unlit/modules/runstore/application/ports/backups.py`:

```python
from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.backup_copy import BackupCopy


class Backups(Protocol):
    def take(self, out: Path | None, now: datetime) -> BackupCopy:
        """Copy the run database to the new file `out`, or with `out` `None` to the default backup file stamped from
        `now`; the copy as written, its path made absolute against the current folder with no symlink followed.

        Refused as `BackupRefusedError`, in this order: `no_database` when there is no run database, before any folder
        is created; `target_exists` when anything is at the target, a dangling symlink or the run database itself
        included, or when something appears there while the copy runs; `no_target_dir` when the target's folder is
        missing or is no folder, and nothing is created. Only the default target's `backups` folder is created, after the
        first check. An existing file is never written, and nothing but the new file is left behind. Any other failure
        raises as it is.
        """
        ...
```

- [ ] **Step 12: Add the adapter `SqliteBackups`**

Create `unlit/modules/runstore/adapters/sqlite_backups.py`:

```python
import os
from datetime import datetime
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.infra.sql.backup import copy_database
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.backup_copy import BackupCopy
from unlit.modules.runstore.domain.errors import BackupRefusedError
from unlit.modules.runstore.domain.store_layout import StoreLayout


class SqliteBackups:
    """`Backups` over the layout's `runs.db`, copied page by page through `RunsDatabase.open_reader`: a live snapshot
    that holds no write lock, never opened through `open_db`, so a database of any schema is copied as it is."""

    def __init__(self, database: RunsDatabase, layout: StoreLayout, tree: LocalRunTree, files: LocalFiles) -> None:
        self._database = database
        self._layout = layout
        self._tree = tree
        self._files = files

    def take(self, out: Path | None, now: datetime) -> BackupCopy:
        source = self._layout.db_path
        if not source.exists():
            raise BackupRefusedError("no_database", source)
        target = self._files.absolute(out if out is not None else self._tree.default_backup_path(now))
        if os.path.lexists(target):
            raise BackupRefusedError("target_exists", target)
        if not target.parent.is_dir():
            raise BackupRefusedError("no_target_dir", target)
        try:
            copy_database(self._database.open_reader, target)
        except FileExistsError:
            raise BackupRefusedError("target_exists", target) from None
        return BackupCopy(target, target.stat().st_size)
```

- [ ] **Step 13: Run the adapter tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_sqlite_backups.py`
Expected: PASS, 22 tests (2, 3, 4, 5, 6, three rows of 7, 8, two rows of 9, nine rows of 10, 11, 12).

- [ ] **Step 14: Write the fake, the helper change and the failing use-case tests (`I` 13-15)**

Create `tests/fakes/fake_backups.py`:

```python
from datetime import datetime
from pathlib import Path

from unlit.modules.runstore.domain.backup_copy import BackupCopy


class FakeBackups:
    """`Backups`: every `take` call's `(out, now)` is kept in `calls`; then it raises `raises` when one is set, else
    answers `copy`. A call with neither raises `AssertionError`."""

    def __init__(self, copy: BackupCopy | None = None, raises: BaseException | None = None) -> None:
        self.copy = copy
        self.raises = raises
        self.calls: list[tuple[Path | None, datetime]] = []

    def take(self, out: Path | None, now: datetime) -> BackupCopy:
        self.calls.append((out, now))
        if self.raises is not None:
            raise self.raises
        if self.copy is None:
            raise AssertionError("FakeBackups was given no copy to answer")
        return self.copy
```

In `tests/modules/runstore/application/helpers.py`:

1. Add after `from tests.fakes.fake_attempt_files import FakeAttemptFiles`:
```python
from tests.fakes.fake_backups import FakeBackups
```
2. Add after `from unlit.modules.runstore.application.controller import RunstoreController`:
```python
from unlit.modules.runstore.application.services.backup_service import BackupService
```
3. Add a last parameter to `controller(...)`, after `watch_polls: FakePolls | None = None,`:
```python
    backups: FakeBackups | None = None,
```
4. Add a last argument to the `RunstoreController(...)` call, after the `watch=WatchService(...)` argument's closing `),`:
```python
        backup=BackupService(backups=FakeBackups() if backups is None else backups, clock=clock),
```
(`clock` is the `controller` function's local, already `FakeClock(NOW)` when none is given.)

Create `tests/modules/runstore/application/test_backup.py`:

```python
"""Use case: copy the run database to a new file."""
import sqlite3
from pathlib import Path

import pytest

from tests.fakes.fake_backups import FakeBackups
from tests.fakes.fake_clock import FakeClock
from tests.modules.runstore.application.helpers import NOW, controller
from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup
from unlit.modules.runstore.domain.backup_copy import BackupCopy
from unlit.modules.runstore.domain.errors import BackupRefusedError

EXPLICIT = BackupCopy(Path("/w/rel/copy.db"), 8192)
DEFAULT = BackupCopy(Path("/d/unlit/backups/unlit-20261007T120000Z.db"), 4096)
NO_DATABASE = BackupRefusedError("no_database", Path("/d/unlit/runs.db"))
TARGET_EXISTS = BackupRefusedError("target_exists", Path("/w/copy.db"))
NO_TARGET_DIR = BackupRefusedError("no_target_dir", Path("/w/missing/copy.db"))


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(
        {"copy": EXPLICIT}, TakeBackup(Path("rel/copy.db")),
        BackupTaken({"path": "/w/rel/copy.db", "size_bytes": 8192}), [(Path("rel/copy.db"), NOW)], id="taken-explicit",
    ),
    pytest.param(
        {"copy": DEFAULT}, TakeBackup(None),
        BackupTaken({"path": "/d/unlit/backups/unlit-20261007T120000Z.db", "size_bytes": 4096}), [(None, NOW)],
        id="taken-default",
    ),
    pytest.param(
        {"raises": NO_DATABASE}, TakeBackup(None), BackupRefused("BackupRefusedError", str(NO_DATABASE)), [(None, NOW)],
        id="refused-no-database",
    ),
    pytest.param(
        {"raises": TARGET_EXISTS}, TakeBackup(Path("/w/copy.db")), BackupRefused("BackupRefusedError", str(TARGET_EXISTS)),
        [(Path("/w/copy.db"), NOW)], id="refused-target-exists",
    ),
    pytest.param(
        {"raises": NO_TARGET_DIR}, TakeBackup(Path("/w/missing/copy.db")),
        BackupRefused("BackupRefusedError", str(NO_TARGET_DIR)), [(Path("/w/missing/copy.db"), NOW)],
        id="refused-no-target-dir",
    ),
])
def test_backup(given, when, then, calls):
    backups, clock = FakeBackups(**given), FakeClock(NOW)
    result = controller(backups=backups, clock=clock).backup(when)
    assert (result, backups.calls, clock.reads) == (then, calls, 1)


def test_an_error_the_controller_does_not_handle_propagates():
    backups = FakeBackups(raises=sqlite3.OperationalError("disk I/O error"))
    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        controller(backups=backups).backup(TakeBackup(None))
```

- [ ] **Step 15: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py`
Expected: FAIL, a collection error: `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.services.backup_service'` (from `helpers.py`).

- [ ] **Step 16: Add the service**

Create `unlit/modules/runstore/application/services/backup_service.py`:

```python
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runstore.application.ports.backups import Backups


class BackupService:
    def __init__(self, backups: Backups, clock: Clock) -> None:
        self._backups = backups
        self._clock = clock

    def backup(self, out: Path | None) -> dict[str, object]:
        """The `backup` payload, `{"path": ..., "size_bytes": ...}`: the copy's absolute path as text and its size.

        The clock is read once, whether or not `out` is given, and `out` is handed to `Backups.take` as typed. Its
        `BackupRefusedError`, and any other error, raises as it is.
        """
        copy = self._backups.take(out, self._clock.now())
        return {"path": str(copy.path), "size_bytes": copy.size_bytes}
```

- [ ] **Step 17: Add the contract types**

Append to `unlit/modules/runstore/contract/commands.py`:

```python


@dataclass(frozen=True)
class TakeBackup:
    """Copy the run database to the new file `out`, as typed; `None` means "not given": the default backup file."""

    out: Path | None
```

Append to `unlit/modules/runstore/contract/results.py`:

```python


@dataclass(frozen=True)
class BackupTaken:
    """The `backup` payload: `path`, the copy's absolute path as text, and `size_bytes`, its size; nothing else."""

    data: dict[str, object]


@dataclass(frozen=True)
class BackupRefused:
    """`backup` refused and wrote nothing: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


BackupResult = BackupTaken | BackupRefused
```

In `unlit/modules/runstore/contract/__init__.py`:

1. Replace the first line with:
```python
from unlit.modules.runstore.contract.commands import ListRuns, ShowEvents, ShowLogs, ShowStatus, TakeBackup, WatchEvents
```
2. Make the first three names of the `from unlit.modules.runstore.contract.results import (` block:
```python
    BackupRefused,
    BackupResult,
    BackupTaken,
```
3. Append to `__all__`, after `"WatchResult",`:
```python
    "TakeBackup",
    "BackupTaken",
    "BackupRefused",
    "BackupResult",
```

- [ ] **Step 18: Add the controller method**

In `unlit/modules/runstore/application/controller.py`:

1. Add before `from unlit.modules.runstore.application.services.events_service import EventsService`:
```python
from unlit.modules.runstore.application.services.backup_service import BackupService
```
2. In the `from unlit.modules.runstore.contract import (` block, add `BackupRefused`, `BackupResult`, `BackupTaken` as its first three names and `TakeBackup` between `StatusShown` and `WatchBroken`.
3. In the `from unlit.modules.runstore.domain.errors import (` block, add `BackupRefusedError` as its first name.
4. Replace the `_REFUSED = (...)` line with:
```python
_REFUSED = (
    CliError,
    UnknownRunError,
    RepoDirError,
    StoreSchemaError,
    StoreBusyError,
    CorruptJournalError,
    BackupRefusedError,
    ValueError,
)
```
5. Replace `__init__`'s signature and add the field:
```python
    def __init__(
        self,
        status: StatusService,
        runs: RunsService,
        events: EventsService,
        logs: LogsService,
        watch: WatchService,
        backup: BackupService,
    ) -> None:
        self._status = status
        self._runs = runs
        self._events = events
        self._logs = logs
        self._watch = watch
        self._backup = backup
```
6. Add this method after `watch` (before the module-level `_until_refused`):
```python

    def backup(self, cmd: TakeBackup) -> BackupResult:
        try:
            data = self._backup.backup(cmd.out)
        except _REFUSED as error:
            return BackupRefused(kind=type(error).__name__, message=str(error))
        return BackupTaken(data)
```

- [ ] **Step 19: Wire the service in `bootstrap/` (deviation 1)**

In `unlit/bootstrap/app.py`:

1. Add after `from unlit.modules.runstore.adapters.sleeping_polls import SleepingPolls`:
```python
from unlit.modules.runstore.adapters.sqlite_backups import SqliteBackups
```
2. Add before `from unlit.modules.runstore.application.services.events_service import EventsService`:
```python
from unlit.modules.runstore.application.services.backup_service import BackupService
```
3. In `_runstore`, after the `watch_service = WatchService(...)` statement, add:
```python
    backup_service = BackupService(
        backups=SqliteBackups(database=database, layout=layout, tree=LocalRunTree(layout, files), files=files),
        clock=clock,
    )
```
4. Replace the `return (...)` of `_runstore` with:
```python
    return (
        RunstoreController(
            status=status_service,
            runs=runs_service,
            events=events_service,
            logs=logs_service,
            watch=watch_service,
            backup=backup_service,
        ),
        run_store,
    )
```

Building the app still opens and creates no file: `SqliteBackups` only stores its collaborators.

- [ ] **Step 20: Run the use-case tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py tests/modules/runstore/adapters/test_sqlite_backups.py tests/modules/runstore/domain/test_errors.py`
Expected: PASS.

- [ ] **Step 21: Run the three gates**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all tests pass (about 6394), `All checks passed!`, `OK: no violations`. If ruff reports import order (`I001`), run `uv run ruff check --fix` and re-run. If `xarch check` reports a violation, follow its `fix:` line; if it refuses a placement this plan argues for (see Global Constraints), stop and report it.

- [ ] **Step 22: Commit**

```bash
git add unlit/modules/runstore/domain/errors.py unlit/modules/runstore/domain/backup_copy.py unlit/infra/files.py unlit/infra/sql/backup.py unlit/modules/runstore/application/ports/backups.py unlit/modules/runstore/adapters/sqlite_backups.py unlit/modules/runstore/application/services/backup_service.py unlit/modules/runstore/contract/commands.py unlit/modules/runstore/contract/results.py unlit/modules/runstore/contract/__init__.py unlit/modules/runstore/application/controller.py unlit/bootstrap/app.py tests/modules/runstore/domain/test_errors.py tests/modules/runstore/adapters/test_sqlite_backups.py tests/fakes/fake_backups.py tests/modules/runstore/application/helpers.py tests/modules/runstore/application/test_backup.py
git commit -m "runstore: the backup use case: BackupRefusedError, BackupCopy, copy_database, Backups and SqliteBackups, BackupService, RunstoreController.backup, contract and wiring (c9e05028)"
```

---

### Task 2: The `backup` command and the acceptance proof (B7, B8)

**Files:**
- Create: `unlit/cli/commands/backup.py`
- Modify: `tests/cli/conftest.py`
- Modify: `unlit/bootstrap/app.py` (`_cli` and its imports)
- Create: `tests/cli/commands/test_backup.py`
- Create: `tests/acceptance/test_backup.py`

**Interfaces:**
- Consumes: `runstore_controller(ctx)` (`unlit/cli/dependencies.py`); `engine_show(data, *, pretty)`, `engine_fail(kind, message, *, pretty)` (`unlit/cli/terminal.py`; `engine_fail` exits 3); `TakeBackup`, `BackupTaken`, `BackupRefused` from Task 1; `RunstoreController.backup` and its wiring from Task 1; the `client` fixtures of `tests/cli/conftest.py` and `tests/acceptance/conftest.py` (`settings.data_dir` is `<tmp>/data/unlit`).
- Produces: `unlit/cli/commands/backup.py` with the command function `backup(ctx, out, pretty)` and `register(cli: typer.Typer) -> None`; `unlit backup` in the built app.

- [ ] **Step 1: Check the new paths' placement**

Run:
```bash
for p in unlit/cli/commands/backup.py tests/cli/commands/test_backup.py tests/acceptance/test_backup.py; do uv run xarch where "$p" | head -3; done
```
Expected: `part: cli/`; `kind: test, rendering tier`; `kind: test, acceptance tier`.

- [ ] **Step 2: Register the command in the rendering client and write the failing rendering tests (`C` 16-17)**

In `tests/cli/conftest.py`, add after `from unlit.cli import root`:

```python
from unlit.cli.commands import backup as backup_commands
```

and after `        watch_commands.register(cli)`:

```python
        backup_commands.register(cli)
```

Create `tests/cli/commands/test_backup.py`:

```python
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup

REFUSED = "unlit backup refused (target_exists): /w/copy.db; nothing has been written"


def _taken(cmd: TakeBackup) -> BackupTaken:
    return BackupTaken({"path": "/w/copy.db", "size_bytes": 8192})


def _refused(cmd: TakeBackup) -> BackupRefused:
    return BackupRefused("BackupRefusedError", REFUSED)


def _echo(cmd: TakeBackup) -> BackupTaken:
    return BackupTaken({"out": cmd.out, "is_path": isinstance(cmd.out, Path)})


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _taken, ["backup", "--out", "/w/copy.db"], 0, '{"data":{"path":"/w/copy.db","size_bytes":8192},"ok":true}\n',
        id="taken",
    ),
    pytest.param(
        _taken, ["backup", "--out", "/w/copy.db", "--pretty"], 0,
        '{\n  "data": {\n    "path": "/w/copy.db",\n    "size_bytes": 8192\n  },\n  "ok": true\n}\n',
        id="taken-pretty",
    ),
    pytest.param(
        _refused, ["backup", "--out", "/w/copy.db"], 3,
        '{"error":{"message":"' + REFUSED + '","type":"BackupRefusedError"},"ok":false}\n', id="refused",
    ),
    pytest.param(
        _refused, ["backup", "--out", "/w/copy.db", "--pretty"], 3,
        '{\n  "error": {\n    "message": "' + REFUSED + '",\n    "type": "BackupRefusedError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo, ["backup", "--out", "rel/x.db"], 0, '{"data":{"is_path":true,"out":"rel/x.db"},"ok":true}\n',
        id="arguments-reach-the-controller",
    ),
    pytest.param(_echo, ["backup"], 0, '{"data":{"is_path":false,"out":null},"ok":true}\n', id="arguments-no-out"),
])
def test_backup_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(backup=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


def test_a_usage_error_never_reaches_the_controller(client):
    runstore = Mock()
    result = client(runstore=runstore)(["backup", "--nope"])
    assert (result.exit_code, runstore.backup.called, '"ok"' in result.stdout) == (2, False, False)
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_backup.py`
Expected: FAIL, a collection error: `ImportError: cannot import name 'backup' from 'unlit.cli.commands'`.

- [ ] **Step 4: Add the command**

Create `unlit/cli/commands/backup.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup


def backup(
    ctx: typer.Context,
    out: Path | None = typer.Option(
        None,
        "--out",
        help="The file to create; default <data dir>/backups/unlit-<UTC stamp>.db.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Copy `runs.db` to a new file through SQLite's online-backup API: safe
    while runs are live, never overwriting an existing file."""
    match runstore_controller(ctx).backup(TakeBackup(out)):
        case BackupTaken(data):
            engine_show(data, pretty=pretty)
        case BackupRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `backup` to `cli` as a top-level command."""
    cli.command()(backup)
```

- [ ] **Step 5: Run the rendering tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_backup.py`
Expected: PASS, 7 tests.

- [ ] **Step 6: Write the failing acceptance tests (`X` 18-19)**

Create `tests/acceptance/test_backup.py`:

```python
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

SEEDED = {"data": "folder", "data/unlit": "folder", "data/unlit/runs.db": "sqlite"}

HELP = (
    "Copy `runs.db` to a new file through SQLite's online-backup API: safe while runs are live, never overwriting an"
    " existing file.",
    "The file to create; default <data dir>/backups/unlit-<UTC stamp>.db.",
    "Indent the JSON envelope.",
    "--out",
    "--pretty",
)


def _data(tmp: Path) -> Path:
    return tmp / "data" / "unlit"


def _seed(tmp: Path) -> None:
    """A `runs.db` in the data folder, made with `sqlite3`: one table `kept` holding one row."""
    path = _data(tmp) / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE kept (value TEXT)")
        connection.execute("INSERT INTO kept VALUES ('before')")
        connection.commit()


def _explicit(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    return ["--out", str(tmp / "copy.db")]


def _relative_out(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    (tmp / "here").mkdir()
    monkeypatch.chdir(tmp / "here")
    return ["--out", "rel.db"]


def _default(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    return []


def _existing_target(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    (tmp / "copy.db").write_bytes(b"precious")
    return ["--out", str(tmp / "copy.db")]


def _no_target_dir(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    return ["--out", str(tmp / "missing" / "copy.db")]


def _no_database(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return ["--out", str(tmp / "copy.db")]


def _pretty(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return [*_explicit(tmp, monkeypatch), "--pretty"]


def _taken(path: Path) -> dict[str, object]:
    return {"ok": True, "data": {"path": str(path), "size_bytes": path.stat().st_size}}


def _the_default(tmp: Path) -> dict[str, object]:
    """`_taken` of the one file in the data folder's `backups` named `unlit-<YYYYMMDDTHHMMSSZ>.db`; else what is there."""
    folder = _data(tmp) / "backups"
    found = sorted(folder.iterdir())
    named = [path for path in found if re.fullmatch(re.escape(str(folder)) + r"/unlit-\d{8}T\d{6}Z\.db", str(path))]
    return _taken(named[0]) if len(named) == len(found) == 1 else {"found": [str(path) for path in found]}


def _refused(reason: str, path: Path) -> dict[str, object]:
    return {
        "ok": False,
        "error": {"type": "BackupRefusedError", "message": f"unlit backup refused ({reason}): {path}; nothing has been written"},
    }


def _printed(document: dict[str, object], pretty: bool) -> str:
    """`document` as `engine_show`/`engine_fail` print it, with its newline."""
    indent, separators = (2, None) if pretty else (None, (",", ":"))
    return json.dumps(document, indent=indent, separators=separators, sort_keys=True) + "\n"


def _left(tmp: Path) -> dict[str, object]:
    """Every path under `tmp`, relative and with a backup stamp written `<stamp>`: a folder as `"folder"`, an SQLite
    file as `"sqlite"`, any other file as its bytes."""
    return {
        re.sub(r"\d{8}T\d{6}Z", "<stamp>", str(path.relative_to(tmp))): _kind(path) for path in sorted(tmp.rglob("*"))
    }


def _kind(path: Path) -> object:
    if path.is_dir():
        return "folder"
    content = path.read_bytes()
    return "sqlite" if content.startswith(b"SQLite format 3\x00") else content


@pytest.mark.parametrize("prepare, code, expected, left, pretty", [
    pytest.param(_explicit, 0, lambda t: _taken(t / "copy.db"), {**SEEDED, "copy.db": "sqlite"}, False, id="explicit"),
    pytest.param(
        _relative_out, 0, lambda t: _taken(t / "here" / "rel.db"), {**SEEDED, "here": "folder", "here/rel.db": "sqlite"},
        False, id="relative-out",
    ),
    pytest.param(
        _default, 0, _the_default,
        {**SEEDED, "data/unlit/backups": "folder", "data/unlit/backups/unlit-<stamp>.db": "sqlite"}, False, id="default",
    ),
    pytest.param(
        _existing_target, 3, lambda t: _refused("target_exists", t / "copy.db"), {**SEEDED, "copy.db": b"precious"}, False,
        id="existing-target",
    ),
    pytest.param(
        _no_target_dir, 3, lambda t: _refused("no_target_dir", t / "missing" / "copy.db"), SEEDED, False, id="no-target-dir",
    ),
    pytest.param(_no_database, 3, lambda t: _refused("no_database", _data(t) / "runs.db"), {}, False, id="no-database"),
    pytest.param(_pretty, 0, lambda t: _taken(t / "copy.db"), {**SEEDED, "copy.db": "sqlite"}, True, id="pretty"),
])
def test_backup(client, tmp_path, monkeypatch, prepare, code, expected, left, pretty):
    args = prepare(tmp_path, monkeypatch)
    result = client(["backup", *args])
    assert (result.exit_code, result.stdout, result.stderr) == (code, _printed(expected(tmp_path), pretty), "")
    assert _left(tmp_path) == left


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_backup_help_speaks_as_unlit(client):
    own, root = _flat(client(["backup", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bbackup\b", root) is not None, re.search(r"\bam\b|am\.db|agent-manager", own + " " + root)) == (True, None)
```

Notes: `_seed` makes `runs.db` with plain `sqlite3` (a rollback-journal file), so the copy has no `-wal` either and `_left` is exact. `pytest`'s `tmp_path` is already resolved, so after `monkeypatch.chdir(tmp / "here")` the absolute path of `rel.db` is `tmp / "here" / "rel.db"`. `_the_default` returns a document that cannot match when the `backups` folder holds anything but one `unlit-<YYYYMMDDTHHMMSSZ>.db`, so the row fails without a branch in the test body.

- [ ] **Step 7: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_backup.py`
Expected: FAIL: every `test_backup` row exits 2 (`No such command 'backup'`), and `test_backup_help_speaks_as_unlit` finds none of the phrases.

- [ ] **Step 8: Register the command in the app**

In `unlit/bootstrap/app.py`, add after `from unlit.cli import root`:

```python
from unlit.cli.commands import backup as backup_commands
```

and in `_cli()`, after `    watch_commands.register(cli)`:

```python
    backup_commands.register(cli)
```

- [ ] **Step 9: Run the acceptance tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_backup.py tests/cli/commands/test_backup.py`
Expected: PASS, 15 tests.

- [ ] **Step 10: Run the three gates**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all tests pass (about 6409), `All checks passed!`, `OK: no violations`.

- [ ] **Step 11: Commit**

```bash
git add unlit/cli/commands/backup.py tests/cli/conftest.py unlit/bootstrap/app.py tests/cli/commands/test_backup.py tests/acceptance/test_backup.py
git commit -m "backup: the command, registered after watch (c9e05028)"
```

---

### Task 3: The test maps and the README

**Files:**
- Create: `docs/project/engine-test-map/test_backup.md`
- Create: `docs/project/engine-test-map/test_cli_backup.md`
- Modify: `docs/project/engine-test-map/README.md` (the milestone 2 table, "Milestone 2 findings", "Not yet brought over")

**Interfaces:**
- Consumes: the test names of Tasks 1 and 2 (`E`, `R`, `I`, `C`, `X`), exactly as written there.
- Produces: the two maps and their README rows; findings 152-158.

- [ ] **Step 1: Write `test_backup.md`**

Create `docs/project/engine-test-map/test_backup.md`:

````markdown
# Test map: `am` `tests/store/test_backup.py`

Source: `am` at `74cc2a0`, `tests/store/test_backup.py`. Card `c9e05028`.

## Findings

1. The text speaks as `unlit` and names the file it copies. Three places differ from `am`: the refusal message starts
   `unlit backup refused`; the `--out` help names `unlit-<UTC stamp>.db`; the command's docstring and the error's
   docstring name `runs.db` where `am` names `am.db`. A word-for-word `am` → `unlit` swap would name `unlit.db`, the
   board's database, which is not the file copied (design l. 144). `contract_backup.json` keeps `am`'s text, and story
   S6's outside proof maps it. Flagged for the maintainer.
2. The default file is `backups/unlit-<stamp>.db` ([test_paths.md](test_paths.md#findings) Finding 3). None, by design.
3. `:213`'s unmigrated machine has no `unlit` counterpart: no legacy database is brought over (design l. 100-101). The
   property it proves, that a backup never opens through `open_db` and so never refuses a schema, is
   `R::test_a_database_of_any_schema_is_copied_as_it_is` on a foreign table and on a newer `user_version`. None, by
   design.
4. `:359` proves `am`'s README procedure "Backing up and restoring `am.db`". `R::test_the_documented_restore_keeps_store_id_and_rolls_head_back`
   proves the same property on `runs.db`, but `unlit` has no written restore procedure yet, and none is in this card.
   Flagged for the maintainer.
5. `am` monkeypatched `store_db.open_reader` (`:159`, `:280`). Here a test-local `RunsDatabase` subclass, whose
   `open_reader` fails after one page or writes at the target first, is handed to the adapter. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `backup` | the checks and refusals: `unlit/modules/runstore/adapters/sqlite_backups.py`: `SqliteBackups.take`, behind the port `Backups` |
| `_copy`, `_sidecars`, `_SIDECARS`, the temporary-file and link steps | `unlit/infra/sql/backup.py`: `copy_database` |
| `.absolute()` | `unlit/infra/files.py`: `LocalFiles.absolute` |
| `BackupResult` | `unlit/modules/runstore/domain/backup_copy.py`: `BackupCopy` (the contract's union is `BackupResult`) |
| `BackupRefusedError`, `BackupRefusal` | `unlit/modules/runstore/domain/errors.py` |
| `paths.db_path` | `StoreLayout.db_path` |
| `paths.default_backup_path` | `LocalRunTree.default_backup_path` (already mapped in [test_paths.md](test_paths.md)) |
| `store_db.open_reader` | `RunsDatabase.open_reader` |

## Tests

Abbreviations: `E` is `tests/modules/runstore/domain/test_errors.py`; `R` is
`tests/modules/runstore/adapters/test_sqlite_backups.py`; `X` is `tests/acceptance/test_backup.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_backup_copies_every_event_and_reports_path_and_size:69` | reshaped | `R::test_the_copy_holds_every_event_and_reports_path_and_size` | rows written with `DbEvents` |
| `test_backup_under_a_concurrent_writer_is_a_consistent_prefix:83` | reshaped | `R::test_under_a_concurrent_writer_the_copy_is_a_consistent_prefix` | the writer thread uses its own connection of the client |
| `test_backup_contains_rows_still_in_the_wal:124` | reshaped | `R::test_the_copy_holds_rows_still_in_the_wal` | |
| `test_backup_of_a_settled_database:141` | reshaped | `R::test_a_settled_database_is_copied` | |
| `test_backup_that_fails_while_copying_leaves_no_temporary_file:159` | reshaped | `R::test_a_copy_that_fails_leaves_no_temporary_file` | Finding 5 |
| `test_backup_resolves_a_relative_target_against_the_current_directory:192` | reshaped | `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` | row `relative`: the path is built with `os.path.relpath`, never by changing folder |
| `test_default_target_is_stamped_under_backups:204` | reshaped | `R::test_the_default_target_is_stamped_under_backups` | `unlit-<stamp>.db` (Finding 2) |
| `test_backup_does_not_refuse_an_unmigrated_machine:213` | reshaped | `R::test_a_database_of_any_schema_is_copied_as_it_is` | row `foreign-table` (Finding 3) |
| `test_backup_refuses_an_existing_target_and_leaves_it_untouched:235` | reshaped | `R::test_refusals` | row `existing-target` |
| `test_backup_refuses_a_dangling_symlink_as_target:254` | reshaped | `R::test_refusals` | row `dangling-symlink` |
| `test_backup_refuses_am_db_itself_as_target:266` | reshaped | `R::test_refusals` | row `runs-db-itself` |
| `test_backup_refuses_a_target_created_while_copying:280` | reshaped | `R::test_a_target_created_while_copying_is_refused` | Finding 5 |
| `test_backup_refuses_when_there_is_no_database_and_creates_nothing:300` | reshaped | `R::test_refusals`, `X::test_backup` | rows `no-database-explicit`, `no-database-default`, `no-database-missing-out-dir`; row `no-database` |
| `test_backup_refuses_a_missing_target_directory:324` | reshaped | `R::test_refusals` | row `missing-target-dir` |
| `test_backup_refuses_a_target_directory_that_is_a_file:335` | reshaped | `R::test_refusals` | row `target-dir-is-a-file` |
| `test_a_second_default_backup_in_the_same_second_is_refused:346` | reshaped | `R::test_refusals` | row `second-default-same-second` |
| `test_documented_restore_keeps_store_id_and_rolls_head_back:359` | reshaped | `R::test_the_documented_restore_keeps_store_id_and_rolls_head_back` | on `runs.db` (Finding 4) |
| — | added | `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` | row `dotdot-kept`: a `..` is kept in the reported path |
| — | added | `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` | row `through-a-symlinked-folder`: the reported path keeps the link's name |
| — | added | `R::test_a_database_of_any_schema_is_copied_as_it_is` | row `newer-schema`: a `user_version` above `SCHEMA_VERSION` is copied, not refused |
| — | added | `E::test_backup_refused_names_its_reason_and_path` | the message, `reason` and `path` of each refusal |
````

- [ ] **Step 2: Write `test_cli_backup.md`**

Create `docs/project/engine-test-map/test_cli_backup.md`:

````markdown
# Test map: `am` `tests/test_cli_backup.py`

Source: `am` at `74cc2a0`, `tests/test_cli_backup.py`. Card `c9e05028`.

## Findings

1. `:49` patched `cli._utcnow` to a fixed time. Here three tests share that proof: `I::test_backup` proves the clock's
   `now` reaches the port, `R::test_the_default_target_is_stamped_under_backups` the exact stamp, and `X::test_backup`
   the name's shape through the real wiring, with no time assertion. None, by design.
2. The help text differs from `am`'s as [test_backup.md](test_backup.md#findings) Finding 1 says. Flagged for the
   maintainer there.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `backup_command` | `unlit/cli/commands/backup.py`: `backup`, registered by `register(cli)` |
| `BackupRefusedError` in `HANDLED` (`cli.py:1579`) | `unlit/modules/runstore/application/controller.py`: `_REFUSED` |
| `_utcnow()` | the `Clock` port, read once by `BackupService.backup` |

## Tests

Abbreviations: `R` is `tests/modules/runstore/adapters/test_sqlite_backups.py`; `I` is
`tests/modules/runstore/application/test_backup.py`; `C` is `tests/cli/commands/test_backup.py`; `X` is
`tests/acceptance/test_backup.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_backup_prints_path_and_size_envelope:35` | reshaped | `X::test_backup`, `I::test_backup`, `C::test_backup_renders_the_controllers_answer` | row `explicit`; row `taken-explicit`; row `taken` |
| `test_backup_without_out_writes_the_stamped_default:49` | reshaped | `X::test_backup`, `I::test_backup`, `R::test_the_default_target_is_stamped_under_backups` | row `default`; row `taken-default` (Finding 1) |
| `test_backup_over_an_existing_file_is_a_refusal_envelope_at_exit_3:63` | reshaped | `X::test_backup`, `I::test_backup`, `C::test_backup_renders_the_controllers_answer` | row `existing-target`; row `refused-target-exists`; row `refused` |
| `test_backup_without_a_database_is_a_refusal_envelope_at_exit_3:79` | reshaped | `X::test_backup`, `I::test_backup` | row `no-database`; row `refused-no-database` |
| `test_backup_pretty_indents_the_envelope:90` | reshaped | `X::test_backup`, `C::test_backup_renders_the_controllers_answer` | row `pretty`; row `taken-pretty` |
````

- [ ] **Step 3: Check that every map row names a test that exists**

Run:
```bash
timeout 300 uv run pytest -q --collect-only tests/modules/runstore/domain/test_errors.py tests/modules/runstore/adapters/test_sqlite_backups.py tests/modules/runstore/application/test_backup.py tests/cli/commands/test_backup.py tests/acceptance/test_backup.py | grep -E "backup|refused" | sed 's/\[.*//' | sort -u
grep -c "| reshaped |" docs/project/engine-test-map/test_backup.md docs/project/engine-test-map/test_cli_backup.md
grep -c "| added |" docs/project/engine-test-map/test_backup.md docs/project/engine-test-map/test_cli_backup.md
```
Expected: every `R::`, `E::`, `I::`, `C::`, `X::` name in the two maps is in the collected list (and every row id named in a note is an id of that test); `test_backup.md:17` and `test_cli_backup.md:5` reshaped; `test_backup.md:4` and `test_cli_backup.md:0` added.

- [ ] **Step 4: Update `README.md`**

Run this script from the repository root (each edit must match exactly once, or it stops):

```bash
python3 - <<'EOF'
from pathlib import Path

path = Path("docs/project/engine-test-map/README.md")
text = path.read_text()
edits = [
    (
        "| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 32 | 26 | 6 | 0 |\n",
        "| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 32 | 26 | 6 | 0 |\n"
        "| [test_backup.md](test_backup.md) | `tests/store/test_backup.py` | `c9e05028` | 17 | 17 | 0 | 4 |\n"
        "| [test_cli_backup.md](test_cli_backup.md) | `tests/test_cli_backup.py` | `c9e05028` | 5 | 5 | 0 | 0 |\n",
    ),
    (
        "151. As item 149. [test_cli_read_only.md, Finding 6](test_cli_read_only.md#findings)\n",
        "151. As item 149. [test_cli_read_only.md, Finding 6](test_cli_read_only.md#findings)\n"
        "\n"
        "**test_backup.md (card `c9e05028`)**\n"
        "\n"
        "152. The text names `runs.db` and starts `unlit backup refused`, not a word-for-word `unlit.db`. Flagged for the\n"
        "    maintainer. [test_backup.md, Finding 1](test_backup.md#findings)\n"
        "153. The default file is `backups/unlit-<stamp>.db`. None, by design. [test_backup.md, Finding 2](test_backup.md#findings)\n"
        "154. The unmigrated machine has no counterpart; a foreign table and a newer `user_version` prove no schema is\n"
        "    refused. None, by design. [test_backup.md, Finding 3](test_backup.md#findings)\n"
        "155. The restore property is proved on `runs.db`, but `unlit` has no written restore procedure. Flagged for the\n"
        "    maintainer. [test_backup.md, Finding 4](test_backup.md#findings)\n"
        "156. A test-local `RunsDatabase` subclass replaces the patched `store_db.open_reader`. None, by design.\n"
        "    [test_backup.md, Finding 5](test_backup.md#findings)\n"
        "\n"
        "**test_cli_backup.md (card `c9e05028`)**\n"
        "\n"
        "157. The patched `cli._utcnow` is the `Clock` port; three tests share the stamp's proof. None, by design.\n"
        "    [test_cli_backup.md, Finding 1](test_cli_backup.md#findings)\n"
        "158. As item 152. [test_cli_backup.md, Finding 2](test_cli_backup.md#findings)\n",
    ),
    (
        "| 2, `runstore` | `store/backup.py`, the read side of `cli.py` (`watch`, `logs`, `backup`) |\n",
        "| 2, `runstore` | the read side of `cli.py` (`watch`, `logs`) |\n",
    ),
    (
        "| 2 | `tests/store/test_{backup,writer}.py`, ",
        "| 2 | `tests/store/test_writer.py`, ",
    ),
    (
        "`tests/test_store.py`, `tests/test_cli_backup.py`, `tests/test_cli_read_only.py`,",
        "`tests/test_store.py`, `tests/test_cli_read_only.py`,",
    ),
    (
        "`store/queries.py` in full, ",
        "`store/queries.py` in full, `store/backup.py` in full (the page copy as `infra/`'s `copy_database`), ",
    ),
    (
        "`EXIT_ERROR`), `runs.py`'s",
        "`EXIT_ERROR`), `cli.py`'s `backup`, `runs.py`'s",
    ),
]
for old, new in edits:
    if text.count(old) != 1:
        raise SystemExit(f"expected exactly one occurrence of: {old!r}")
    text = text.replace(old, new)
path.write_text(text)
EOF
git diff --stat docs/project/engine-test-map/README.md
```
Expected: `README.md | 28 ++++++++++++++++++++++++----` (24 insertions, 4 deletions). What it does: adds the rows `test_backup.md` (`c9e05028`, 17, 17, 0, 4) and `test_cli_backup.md` (`c9e05028`, 5, 5, 0, 0) to the milestone 2 table; adds findings 152-158 under "Milestone 2 findings"; removes `store/backup.py` and `backup` from the `2, runstore` source row, and `test_backup` and `tests/test_cli_backup.py` from the milestone-2 test row; adds `store/backup.py` in full and `cli.py`'s `backup` to the prose list of what milestone 2 brought over.

- [ ] **Step 5: Run the three gates**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: as at the end of Task 2.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_backup.md docs/project/engine-test-map/test_cli_backup.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_backup.md and test_cli_backup.md mapped; findings 152-158 (c9e05028)"
```

---

## Self-review against the spec

**Coverage.** B1 → Task 1 Steps 2-5 (`E` 1) and Step 8. B2 → Step 9, proved through `R` 7. B3 → Step 10, proved through `R` 2-6, 11 (order of steps, one backup step, close order, link, clean-up on success, failure and race). B4 → Steps 11-12 (`R` 2-12: the refusal order and what each creates, `lexists`, the default path, the link race, `from None`, other errors propagating, any schema). B5 → Step 16 (`I` 13: one clock read, `out` as typed, the two keys). B6 → Steps 17-18 (`I` 13-14: `_REFUSED` gains the class, other errors propagate; the four contract names in `__all__`). B7 → Task 2 (`C` 16-17; the `--help` texts in `X` 19; wiring in Task 1 Step 19 and Task 2 Step 8; building the app creates nothing, proved by `X` 18 `no-database`'s empty `_left`). B8 → `X` 18's seven rows, and `R` 10's `second-default-same-second` for "twice in the same second". The test maps and README → Task 3, with the counts and findings the spec gives (17/17/0/4, 5/5/0/0, 152-158).

**Placeholders.** None: every step shows its code, its exact edit, or the script that makes it.

**Types.** `BackupRefusedError(reason, path)` is raised by `SqliteBackups` and built by `E`, `I` and `FakeBackups` callers with the same order. `Backups.take(out, now)`, `SqliteBackups.take(out, now)` and `FakeBackups.take(out, now)` agree, and `FakeBackups.calls` holds `(out, now)` tuples as `I` compares them. `BackupService(backups=, clock=)` is built with the same keywords in `helpers.py` and `bootstrap/app.py`. `RunstoreController(..., backup=)` changes in both builders in Task 1. `TakeBackup(out)`, `BackupTaken(data)`, `BackupRefused(kind, message)` are matched positionally in the command and built the same way in `I` and `C`.

**Review Focus.** Each of the five lines names the tests that pin it, in the task that owns the code.

**Deviations.** Listed once, above the File Structure: `_runstore`'s wiring in Task 1; `R` 7's `<cwd>` proof without naming the current folder; `I`'s `calls` column; `C`'s split argument rows; `X`'s whole-folder `_left`.

**Dry run.** Tasks 1-3's code and script were applied in order to a throwaway checkout of this branch: after Task 1, `uv run pytest -q` gave 6394 passed, after Tasks 2 and 3 6409 passed, with `uv run ruff check` and `uv run xarch check --strict` clean after each.
<!-- task-pipeline: validated -->
