# Test map: `am` `tests/test_argv_guard.py`

Source: `am` at `74cc2a0`, `tests/test_argv_guard.py`. Card `1270a6ee`.

Abbreviations: `U` is `tests/modules/harness/application/logic/test_argv_guard.py`, `A` is
`tests/modules/harness/adapters/test_interpreter_reexec.py`, `I` is
`tests/modules/harness/application/test_reexec_neutral.py`, `G` is `tests/architecture/test_one_exec_site.py`.

## Findings

1. Nothing yet reads `UNLIT_VERIFY_JSON` back under `--verify-from-env`, and no command calls the guard first, as
   `am`'s `cli.py` l. 698-704 and l. 1771-1798 do. `bootstrap/` builds `HarnessController.reexec_neutral` and nothing
   calls it. Milestone 5.
2. A `--` taken as another option's value (`unlit run --card -- --verify x`) is still read as the terminator, so the
   guard leaves that `--verify` in argv. This fails safe (the process goes on as it was started), it is `am`'s
   behaviour, and no `am` test or recording pins otherwise. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `argv_guard.py`: `VERIFY_ENV` (now `"UNLIT_VERIFY_JSON"`), `FROM_ENV_FLAG`, `VERIFY_FLAG`, `COMMANDS`, `ARGV_VISIBLE_WARNING`, `neutralize` | `unlit/modules/harness/application/logic/argv_guard.py` |
| `argv_guard.py`: `reexec_neutral` | `ReexecNeutralService.reexec_neutral` (`application/services/reexec_neutral_service.py`) runs `neutralize` and then the port; `HarnessController.reexec_neutral` (`application/controller.py`) turns an `OSError` into `ArgvVisible(ARGV_VISIBLE_WARNING)` and a return into `ArgvLeftAlone()`; the port `Reexec` (`application/ports/reexec.py`, fire-only, so annotated `-> None`); the adapter `InterpreterReexec` (`adapters/interpreter_reexec.py`) puts the interpreter in front of argv; `unlit/infra/process_exec.py`'s `replace_process` is the only caller of `os.execve` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_verify_pair_moves_to_the_environment:23` | moved | `U::test_a_verify_pair_moves_to_the_environment` | |
| `test_the_equals_spelling_moves_to_the_environment:33` | moved | `U::test_the_equals_spelling_moves_to_the_environment` | |
| `test_repeated_and_mixed_spellings_keep_command_line_order:43` | moved | `U::test_repeated_and_mixed_spellings_keep_command_line_order` | |
| `test_resume_keeps_the_run_id_positional:53` | moved | `U::test_resume_keeps_the_run_id_positional` | |
| `test_awkward_values_round_trip_through_json:72` | moved | `U::test_awkward_values_round_trip_through_json` | the two spellings are a second parameter, not a loop |
| `test_the_equals_spelling_splits_on_the_first_equals_only:84` | moved | `U::test_the_equals_spelling_splits_on_the_first_equals_only` | |
| `test_a_bare_verify_consumes_a_following_dash_token:91` | moved | `U::test_a_bare_verify_consumes_a_following_dash_token` | |
| `test_no_verify_returns_none:107` | moved | `U::test_no_verify_returns_none` | |
| `test_an_already_neutral_argv_returns_none:120` | moved | `U::test_an_already_neutral_argv_returns_none` | |
| `test_other_subcommands_and_short_argv_return_none:129` | moved | `U::test_other_subcommands_and_short_argv_return_none` | |
| `test_a_trailing_bare_verify_returns_none:141` | moved | `U::test_a_trailing_bare_verify_returns_none` | one case added: `--verify` whose next token is `--` |
| `test_tokens_after_a_terminator_are_copied_and_never_read:146` | moved | `U::test_tokens_after_a_terminator_are_copied_and_never_read` | |
| `test_only_a_terminator_after_it_returns_none:156` | moved | `U::test_only_a_terminator_after_it_returns_none` | |
| `test_an_existing_variable_is_overwritten_and_the_rest_kept:161` | moved | `U::test_an_existing_variable_is_overwritten_and_the_rest_kept` | |
| `test_neither_input_is_mutated:170` | moved | `U::test_neither_input_is_mutated` | |
| `test_the_module_imports_only_the_stdlib:182` | left | — | the profile gives `application/logic/` no libraries, and `xarch check --strict` (run by `tests/architecture/test_rules.py`) refuses any other import |
| `test_reexec_neutral_execs_the_interpreter_on_the_neutral_argv:198` | reshaped | `I::test_a_neutralizable_argv_reaches_the_port_neutral`, `A::test_exec_runs_the_interpreter_on_the_script_and_argv` | the neutral argv and environment reach the port; the adapter puts the interpreter and the script in front and keeps every variable |
| `test_reexec_neutral_leaves_a_neutral_argv_alone:220` | reshaped | `I::test_reexec_neutral_result[left-alone-no-verify]`, `I::test_reexec_neutral_result[left-alone-already-neutral]`, `I::test_reexec_neutral_result[left-alone-other-command]` | the port is never called |
| `test_reexec_neutral_returns_the_warning_when_the_exec_fails:231` | reshaped | `I::test_reexec_neutral_result[visible-exec-failed]`, `A::test_an_exec_failure_propagates_as_os_error`, `U::test_the_names_are_the_unlit_ones` | also rows `visible-interpreter-missing` and `visible-permission-denied` |
| `test_only_argv_guard_calls_os_execve:245` | reshaped | `G::test_only_the_infra_exec_client_names_an_exec_function`, `G::test_any_exec_family_name_is_reported` | the one site is `infra/process_exec.py`; every `exec*` and `posix_spawn*` name is refused elsewhere |
| — | added | `U::test_the_names_are_the_unlit_ones` | the five names a caller relies on, with their `unlit` values |
| — | added | `A::test_an_exec_failure_propagates_as_os_error` | the adapter lets an `OSError` through for the controller |
| — | added | `I::test_an_error_the_controller_does_not_handle_propagates` | only `OSError` becomes `ArgvVisible` |
| — | added | `I::test_the_callers_environment_is_not_mutated_when_the_exec_fails` | |
