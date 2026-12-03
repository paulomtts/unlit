# Test map: `am` `tests/harness/test_claude.py`

Source: `am` at `74cc2a0`, `tests/harness/test_claude.py`. Card `07d3f60d`.

## Findings

None. Every behaviour of `ClaudeAdapter` has an `unlit` test; the four tests left test `am`'s own import guard, which the
profile's rules for `application/logic/` replace.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/claude.py`: `COMMAND`, `PROMPT_INSTRUCTION` | `unlit/modules/harness/application/logic/claude.py` |
| `harness/claude.py`: `ClaudeAdapter` | the module `unlit/modules/harness/application/logic/claude.py` itself: `ClaudeAdapter.name`, `.capabilities`, `.build_command` and `.limit_hit` are its top-level `name`, `capabilities`, `build_command` and `limit_hit`. The profile lets `application/logic/` hold functions, records and exceptions, not a class with methods (`parts.logic.holds`), and `domain/` may not import `parse_limit`; a module satisfies `HarnessAdapter` and `LimitReporting` by shape as a class does. A layout change: the answers are `am`'s |
| `harness/claude.py`: `ClaudeAdapter.limit_hit(stdout_path, now)` | `limit_hit(text, now)` in the same module: it takes the log's end as text; the file read is the port `LogTail` and `LimitService.read_limit`, and a missing or unreadable log never reaches the adapter (`HarnessController.read_limit` answers `NoLimitReached()`) |
| `models.py`: `Dispatch`, as `build_command` reads it | `HarnessDispatch` in `unlit/modules/harness/domain/adapter.py`, which `runs`' `Dispatch` satisfies |
| `tests/harness/test_claude.py`: `_dispatch` | `StubDispatch` in `tests/modules/harness/stub_dispatch.py`, without `role` and `timeout` |
| `tests/harness/test_claude.py`: `_imported_names`, `_launch_imports` | none: the tests that used them are left |

## Tests

Abbreviations: `C` is `tests/modules/harness/application/logic/test_claude.py`; `R` is
`tests/modules/harness/application/logic/test_registry.py`; `W` is
`tests/modules/workflow/adapters/test_packaged_role_files.py`.

`C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one` is mapped in
[test_claude_limits.md](test_claude_limits.md#tests), against the `am` test of that file it proves.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_adapter_satisfies_the_protocol_structurally:42` | reshaped | `C::test_the_adapter_satisfies_both_protocols_structurally` | the adapter is the module `claude`: it has every member of `HarnessAdapter` and of `LimitReporting` (`typing.get_protocol_members`), and its `build_command` and `limit_hit` take the Protocols' parameters with the Protocols' types; as a module it inherits from no class |
| `test_the_name_is_the_one_key_routing_and_policy_both_use:54` | reshaped | `C::test_the_name_is_the_one_key_routing_and_policy_both_use`, `R::test_the_default_table_holds_the_claude_adapter_under_its_own_name`, `W::test_every_shipped_bundle_pins_its_claude_model` | the name is `"claude"` and is the registry's key; that the `coder` bundle pins `default_model.claude == "sonnet"` is `workflow`'s test, since `harness` cannot read `workflow`'s role files |
| `test_capabilities_is_a_frozenset_of_non_empty_strings:65` | moved | `C::test_capabilities_is_a_frozenset_of_non_empty_strings` | |
| `test_build_command_returns_the_whole_expected_argv:87` | moved | `C::test_build_command_returns_the_whole_expected_argv` | |
| `test_the_argv_is_a_list_of_plain_strings:101` | moved | `C::test_the_argv_is_a_list_of_plain_strings` | |
| `test_the_model_is_passed_through_verbatim:111` | moved | `C::test_the_model_is_passed_through_verbatim` | a second row, an empty model; each row with an id |
| `test_the_prompt_is_referenced_by_absolute_path_and_never_inlined:118` | reshaped | `C::test_the_prompt_is_referenced_by_path_and_never_opened` | the unit tier writes no file: a prompt path that does not exist still builds, and the last word is the instruction formatted with that path |
| `test_the_argv_carries_no_cwd_and_no_timeout:132` | reshaped | `C::test_the_argv_carries_no_cwd_and_no_timeout` | `HarnessDispatch` has no timeout, so "`60` is not in the argv" becomes "no `--timeout` flag"; cwd and result path are absent as in `am` |
| `test_build_command_is_pure:146` | moved | `C::test_build_command_is_pure` | `StubDispatch` is frozen: equality with a copy taken before replaces `model_dump()`; the two argvs are also distinct lists |
| `test_build_command_refuses_a_dispatch_for_another_harness:157` | moved | `C::test_build_command_refuses_a_dispatch_for_another_harness` | matches the whole message; two more rows, the name in another case and with a trailing space; each row with an id |
| `test_build_command_refuses_a_relative_path:170` | moved | `C::test_build_command_refuses_a_relative_path` | the same 3 rows, each with an id; matches the whole message |
| `test_a_prompt_path_with_spaces_and_quotes_is_not_escaped:177` | moved | `C::test_a_prompt_path_with_spaces_and_quotes_is_not_escaped` | |
| `test_a_model_that_looks_like_a_flag_stays_its_own_argv_element:187` | moved | `C::test_a_model_that_looks_like_a_flag_stays_its_own_argv_element` | |
| `test_the_import_guard_catches_every_spelling_of_launching:244` | left | — | it tests `am`'s own AST helper; in `unlit` the profile's `uses.never` and `imports.libraries: none` for `application/logic/`, run by `uv run xarch check --strict`, forbid launching from the adapter |
| `test_the_import_guard_clears_imports_that_cannot_launch_anything:254` | left | — | the same reason |
| `test_the_adapter_launches_nothing_itself:261` | left | — | the same reason; reading the module's source is file I/O, which the unit tier forbids |
| `test_the_adapter_imports_neither_re_nor_math_nor_pydantic:275` | left | — | the same reason: `imports.libraries: none` forbids `pydantic`; `re` and `math` are not banned by the profile, and banning them was `am`'s history (the removed log scanner), not a behaviour |

## Added

- `C::test_the_first_failed_check_is_the_one_reported`: the wrong-harness check wins over a relative path, and among
  relative paths the first in the order `cwd`, `prompt_path`, `result_path` is named; untested in `am`.
- `C::test_an_absolute_path_with_dot_dot_is_accepted_as_it_is`: an absolute path holding `..` is accepted and passed as
  written, never resolved; untested in `am`.
