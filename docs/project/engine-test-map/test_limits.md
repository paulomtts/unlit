# Test map: `am` `tests/harness/test_limits.py`

Source: `am` at `74cc2a0`, `tests/harness/test_limits.py`. Card `2ce44800`.

## Findings

- `read_tail` (the last 16384 bytes of a log, `None` when unreadable) is now `LocalLogTail.tail`, proved by
  `tests/modules/harness/adapters/test_local_log_tail.py`. Closed by card `54029bf4`.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `harness/limits.py`: `LimitKind`, `LimitHit` | `unlit/kernel/limits.py` |
| `harness/limits.py`: `TAIL_BYTES`, `read_tail` | `unlit/modules/harness/adapters/local_log_tail.py`: `TAIL_BYTES` and `LocalLogTail.tail`, behind the port `LogTail`; the byte read is `LocalFiles.read_end` in `unlit/infra/files.py` (card `54029bf4`) |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_generic_modules_neither_import_nor_quote_the_claude_limit_parser:12` | left | — | it guards the Claude adapter seam, which does not exist until milestone 3; it also reads the source tree and `README.md`, which is not a unit test |
| `test_read_tail_returns_only_the_end_and_none_for_a_missing_file:25` | reshaped | `tests/modules/harness/adapters/test_local_log_tail.py::test_the_tail_is_only_the_end`, `tests/modules/harness/adapters/test_local_log_tail.py::test_a_log_that_cannot_be_read_is_none` | two tests: only the end, and a missing log (with a folder) is `None`; card `54029bf4` |
| `test_a_limit_hit_is_plain_data:36` | moved | `tests/kernel/test_limits.py::test_a_limit_hit_is_plain_data` | |
| — | added | `tests/kernel/test_limits.py::test_a_limit_hit_is_frozen_and_compares_by_value` | the frozen dataclass's value semantics and a `None` reset time, untested in `am` |
