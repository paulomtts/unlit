# Test map: `am` `tests/test_cli_backup.py`

Source: `am` at `74cc2a0`, `tests/test_cli_backup.py`. Card `c9e05028`.

## Findings

1. `:49` patched `cli._utcnow` to a fixed time. Here three tests share that proof: `I::test_backup` proves the clock's
   `now` reaches the port, `R::test_the_default_target_is_stamped_under_backups` the exact stamp, and `X::test_backup`
   the name's shape through the real wiring, with no time assertion. None, by design.
2. The help text differs from `am`'s as [test_backup.md](test_backup.md#findings) Finding 1 says. Milestone 2, the
   maintainer's call, as there.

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
