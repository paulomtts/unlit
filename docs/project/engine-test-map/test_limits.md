# Test map: `am` `tests/harness/test_limits.py`

Source: `am` at `74cc2a0`, `tests/harness/test_limits.py`. Card `2ce44800`.

## Findings

- `read_tail` (the last 16384 bytes of a log, `None` when unreadable) is now `LocalLogTail.tail`, proved by
  `tests/modules/harness/adapters/test_local_log_tail.py`. Closed by card `54029bf4`.
- No gate test or guard checks what this file's `left` test checks: that only the `claude` adapter's files
  (`application/logic/claude.py`, `claude_limits.py`) name `claude_limits` or quote `hit your`. Today
  `application/logic/claude.py` and `application/services/limit_service.py` (`LimitService.read_limit`, `am`'s
  `claude_limits.read_limit`) both import `parse_limit` from `claude_limits`, so `am`'s test run on `unlit`'s tree
  would name `limit_service.py`. The profile keeps the other modules from importing it (another module reaches
  `harness` only through its `contract/`); nothing keeps another `harness` file or `README.md` from naming the parser
  or quoting the wording, and either would pass every gate. Milestone 3, the maintainer's call.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `harness/limits.py`: `LimitKind`, `LimitHit` | `unlit/kernel/limits.py` |
| `harness/limits.py`: `TAIL_BYTES`, `read_tail` | `unlit/modules/harness/adapters/local_log_tail.py`: `TAIL_BYTES` and `LocalLogTail.tail`, behind the port `LogTail`; the byte read is `LocalFiles.read_end` in `unlit/infra/files.py` (card `54029bf4`) |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_generic_modules_neither_import_nor_quote_the_claude_limit_parser:12` | left | — | it scans the source tree and `README.md` for the parser's name and wording, which is not a unit test; the profile's module rules (`xarch check --strict`) keep the other modules from importing the parser, and nothing checks the files of `harness` or the wording: Finding 2 |
| `test_read_tail_returns_only_the_end_and_none_for_a_missing_file:25` | reshaped | `tests/modules/harness/adapters/test_local_log_tail.py::test_the_tail_is_only_the_end`, `tests/modules/harness/adapters/test_local_log_tail.py::test_a_log_that_cannot_be_read_is_none` | two tests: only the end, and a missing log (with a folder) is `None`; card `54029bf4` |
| `test_a_limit_hit_is_plain_data:36` | moved | `tests/kernel/test_limits.py::test_a_limit_hit_is_plain_data` | |
| — | added | `tests/kernel/test_limits.py::test_a_limit_hit_is_frozen_and_compares_by_value` | the frozen dataclass's value semantics and a `None` reset time, untested in `am` |
