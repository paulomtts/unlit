# Test map: `am` `tests/harness/test_base.py`

Source: `am` at `74cc2a0`, `tests/harness/test_base.py`. Card `07d3f60d`.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing, but the one that proves the absence of
a type `unlit` never had.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/base.py`: `HarnessAdapter` | `unlit/modules/harness/domain/adapter.py` |
| `harness/base.py`: `LimitReporting` | not carried: no caller names it, and `LimitService.read_limit` reads a limit with `claude`'s parser directly (item 8 of `phase-03-review.md` (removed from the tree; `git show e8bf4cad:docs/project/phase-03-review.md`)) |
| `harness/base.py`: `Outcome` | `unlit/modules/harness/domain/outcome.py` |
| `models.py`: `Dispatch`, as `build_command` reads it | `HarnessDispatch` in `unlit/modules/harness/domain/adapter.py`: a read-only `Protocol` of the five fields an adapter reads (`harness`, `model`, `cwd`, `prompt_path`, `result_path`), which `runs`' `Dispatch` satisfies as it is |
| `tests/harness/test_base.py`: `StubAdapter` | `StubAdapter` in `tests/modules/harness/domain/test_adapter.py` |
| `tests/harness/test_base.py`: `_dispatch` | `StubDispatch` in `tests/modules/harness/stub_dispatch.py`, a frozen dataclass without `role` and `timeout` |

## Tests

Abbreviations: `D` is `tests/modules/harness/domain/test_adapter.py`; `O` is
`tests/modules/harness/domain/test_outcome.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_protocol_declares_exactly_the_three_members_the_spec_prints:46` | reshaped | `D::test_the_adapter_protocol_declares_exactly_three_members` | `typing.get_protocol_members` instead of the private `__protocol_attrs__` |
| `test_the_protocol_methods_have_the_signatures_the_spec_prints:58` | reshaped | `D::test_build_command_takes_a_harness_dispatch_and_returns_a_list_of_strings` | parameter names `["self", "d"]` by `inspect.signature`; `d` is `HarnessDispatch` and the return `list[str]` by `typing.get_type_hints` |
| `test_a_structural_stub_satisfies_the_adapter_interface:68` | moved | `D::test_a_structural_stub_satisfies_the_adapter_interface` | a test-local `StubAdapter` built from a `StubDispatch`; members by `typing.get_protocol_members` |
| `test_the_protocol_is_not_runtime_checkable:89` | moved | `D::test_the_protocols_are_not_runtime_checkable` | one row per Protocol, each with an id |
| `test_usage_is_gone_from_the_adapter_layer:97` | left | — | `Usage` was removed from `am` before the pin and never existed in `unlit`; nothing to prove |
| `test_outcome_carries_what_the_engine_classifies_on:104` | moved | `O::test_outcome_carries_what_the_engine_classifies_on` | |
| `test_a_timed_out_outcome_has_no_exit_code:119` | moved | `O::test_a_timed_out_outcome_has_no_exit_code` | |
| `test_outcome_is_frozen:133` | moved | `O::test_outcome_is_frozen` | |
| `test_outcome_carries_no_result_payload_and_no_log_contents:146` | moved | `O::test_outcome_carries_no_result_payload_and_no_log_contents` | field names in order by `dataclasses.fields`, and their types |

## Added

- `D::test_the_dispatch_declares_exactly_its_five_fields`: `HarnessDispatch`'s five fields; untested in `am`.
