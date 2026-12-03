# Test map: `am` `tests/harness/test_registry.py`

Source: `am` at `74cc2a0`, `tests/harness/test_registry.py`. Card `07d3f60d`.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/registry.py`: `DEFAULT_HARNESS`, `default_adapters` | `unlit/modules/harness/application/logic/registry.py`; the table maps `"claude"` to the module `unlit/modules/harness/application/logic/claude.py`, the `claude` adapter (see [test_claude.md](test_claude.md#where-each-name-went)) |

## Tests

Abbreviations: `R` is `tests/modules/harness/application/logic/test_registry.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_default_table_holds_the_claude_adapter_under_its_own_name:11` | moved | `R::test_the_default_table_holds_the_claude_adapter_under_its_own_name` | `adapters["claude"] is claude` replaces `isinstance(..., ClaudeAdapter)` |
| `test_the_default_harness_is_the_one_adapter_that_ships:19` | moved | `R::test_the_default_harness_is_the_one_adapter_that_ships` | |
| `test_each_call_returns_a_fresh_table_nobody_else_can_poison:23` | moved | `R::test_each_call_returns_a_fresh_table_nobody_else_can_poison` | |
