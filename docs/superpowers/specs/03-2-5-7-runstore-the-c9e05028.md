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
