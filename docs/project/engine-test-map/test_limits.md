# Test map: `am` `tests/harness/test_limits.py`

Source: `am` at `74cc2a0`, `tests/harness/test_limits.py`. Card `2ce44800`.

## Findings

- `read_tail` (the last 16384 bytes of a log, `None` when unreadable) has no `unlit` test until milestone 3 brings it
  over. Milestone 3.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `harness/limits.py`: `LimitKind`, `LimitHit` | `unlit/kernel/limits.py` |
| `harness/limits.py`: `TAIL_BYTES`, `read_tail` | left for milestone 3 (`harness`, usage limits): `read_tail` opens a file, which `kernel/` may not do, and its only caller is the Claude adapter |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_generic_modules_neither_import_nor_quote_the_claude_limit_parser:12` | left | — | it guards the Claude adapter seam, which does not exist until milestone 3; it also reads the source tree and `README.md`, which is not a unit test |
| `test_read_tail_returns_only_the_end_and_none_for_a_missing_file:25` | left | — | `read_tail` reads a file; it comes over with the Claude adapter in milestone 3 (`harness`) |
| `test_a_limit_hit_is_plain_data:36` | moved | `tests/kernel/test_limits.py::test_a_limit_hit_is_plain_data` | |
| — | added | `tests/kernel/test_limits.py::test_a_limit_hit_is_frozen_and_compares_by_value` | the frozen dataclass's value semantics and a `None` reset time, untested in `am` |
