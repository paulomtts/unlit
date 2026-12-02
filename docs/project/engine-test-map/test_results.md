# Test map: `am` `tests/test_results.py`

Source: `am` at `74cc2a0`, `tests/test_results.py`, which tests `src/agent_manager/results.py`. Card `c21cfc5c`.

## Findings

1. That a `ReviewResult` dump (by alias or plain) passes or blocks the real
   `review_gate`, and that an `ExploreResult` dump passes `exploration_output_gate` while an empty summary is stopped by
   it, is proved by
   `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_review_result_is_judged_by_the_review_gate`
   and `::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate`, the five rows below that this map
   once left (`test_reducers.md`, `## Carried from test_results.py`). The dumped keys themselves are proved
   (`tests/modules/workflow/domain/test_results.py::test_a_plain_dump_names_every_field_in_snake_case`,
   `::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case`,
   `::test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case`). Closed by card `c386b8bf` (03.1.4.3).
2. The class docstrings are rewritten to the contract, so each model's JSON Schema `description` differs from `am`'s.
   The schema is embedded in an agent's prompt by `compose_brief`
   (`unlit/modules/workflow/application/logic/brief.py`, card `d461183c`; `test_prompt.md` row 63). The field names,
   types, `required` and the two `Verification` field descriptions are unchanged and tested; the class descriptions are
   not pinned by a test. None, by design.
3. `resolve_result_model` lives in `unlit/modules/workflow/application/logic/result_model.py`, not beside the models.
   The profile's `domain/` part holds classes only, and `uv run xarch check --strict` fails on a top-level function
   there (`parts.domain.holds`). `application/logic/` may use no library, so the function is typed with a type
   parameter, `resolve_result_model[M](name: str, table: Mapping[str, M], *, phase: str) -> M`, instead of
   `type[BaseModel]`. What it returns and raises, and its message, are unchanged. None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `_Result`, `Verification`, `ExploreResult`, `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`, `ResolveResult`, `RESULT_MODELS` | `unlit/modules/workflow/domain/results.py` |
| `resolve_result_model` | `unlit/modules/workflow/application/logic/result_model.py` (Finding 3) |

## Tests

`R` is `tests/modules/workflow/domain/test_results.py`; `L` is
`tests/modules/workflow/application/logic/test_result_model.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_named_model_resolves_to_the_class:20` | moved | `L::test_a_name_in_any_table_resolves_to_that_class` | `Canned` is a plain class: `application/logic/` tests may not import `pydantic` |
| `test_an_unknown_result_name_is_a_named_engine_error:26` | reshaped | `L::test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names[a name outside a canned table lists the canned name]` | asserts the whole message, not substrings |
| `test_the_shipped_table_holds_exactly_the_seven_declared_names:36` | moved | `R::test_the_table_holds_exactly_the_seven_declared_names` | |
| `test_every_entry_is_the_class_its_key_names:50` | reshaped | `L::test_each_registered_name_resolves_to_its_own_class[explore resolves to its class, critic resolves to its class, spec resolves to its class, plan resolves to its class, implement resolves to its class, review resolves to its class, resolve resolves to its class]` | the loop is a table |
| `test_verification_is_not_registered:60` | reshaped | `R::test_the_table_holds_exactly_the_seven_declared_names` | folded into the table test |
| `test_an_unknown_name_now_lists_the_seven_registered_names:66` | reshaped | `L::test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names[a name outside the shipped table lists the seven names sorted]` | asserts the whole message; the `registered: nothing` case is its own row |
| `test_explore_result_accepts_a_full_payload:87` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[an explore result is accepted]` | |
| `test_explore_result_rejects_a_missing_summary:103` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an explore result without a summary is refused]` | asserts the error's `loc`, not a substring |
| `test_explore_result_does_not_coerce_one_into_refused:114` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[one is not read as refused]` | |
| `test_explore_result_rejects_none_for_the_non_nullable_summary:128` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[none is not a summary]` | |
| `test_explore_result_rejects_an_unknown_key:141` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an explore result refuses an unknown key]` | |
| `test_verification_rejects_a_missing_full_suite_by_its_nested_path:154` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a verification without a full suite is refused at its nested path]` | |
| `test_verification_rejects_a_non_list_full_suite:168` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a string is not a full suite]` | |
| `test_verification_rejects_a_non_string_inside_full_suite:182` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a number inside the full suite is refused at its index]` | |
| `test_critic_result_accepts_a_full_payload:194` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a critic result with blockers and its reason is accepted]` | |
| `test_critic_result_rejects_a_missing_reason:206` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a critic result without its nullable reason is refused]` | |
| `test_critic_result_does_not_coerce_a_string_into_blockers:214` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[the string true is not read as blockers]` | |
| `test_critic_result_rejects_an_unknown_key:221` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a critic result refuses an unknown key]` | |
| `test_spec_result_accepts_a_full_payload:230` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a spec result is accepted]` | |
| `test_spec_result_dumps_snake_case_keys_and_round_trips:240` | moved | `R::test_a_spec_result_dumps_snake_case_and_round_trips` | |
| `test_spec_result_rejects_a_missing_note:256` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a spec result without its nullable note is refused]` | |
| `test_spec_result_rejects_a_missing_path:265` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a spec result without a path is refused]` | |
| `test_spec_result_does_not_coerce_a_non_string_path:272` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a list is not a spec path]` | |
| `test_spec_result_rejects_an_unknown_key:279` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a spec result refuses self_reviewed]` and `R::test_a_model_has_no_field_for_a_retired_key[a spec result has no self_reviewed field]` | its two assertions are two tests |
| `test_the_spec_phases_result_name_resolves_to_the_spec_result_class:291` | reshaped | `L::test_each_registered_name_resolves_to_its_own_class[spec resolves to its class]` | |
| `test_plan_result_accepts_a_full_payload:299` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a self-reviewed plan is accepted]` | |
| `test_plan_result_rejects_a_missing_path:311` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a plan result without a path is refused]` | |
| `test_plan_result_does_not_coerce_a_path_object_into_str:318` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a list is not a plan path]` | |
| `test_plan_result_has_no_skill_invoked_field:325` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a plan result refuses skill_invoked]` and `R::test_a_model_has_no_field_for_a_retired_key[a plan result has no skill_invoked field]` | its two assertions are two tests |
| `test_implement_result_accepts_a_full_payload:340` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[an implement result is accepted]` | |
| `test_implement_result_rejects_a_missing_plan_hash:356` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an implement result without a plan hash is refused]` | |
| `test_implement_result_does_not_coerce_a_number_into_plan_hash:365` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a number is not a plan hash]` | |
| `test_implement_result_rejects_an_unknown_key:378` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an implement result refuses an unknown key]` | |
| `test_implement_result_keeps_plan_hash_an_unconstrained_string:392` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a malformed plan hash is left for the gate to judge]` | |
| `test_review_result_accepts_a_full_payload:407` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a review with findings is accepted]` | |
| `test_review_result_rejects_a_missing_tagged_count:427` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a review result without a tagged count is refused]` | |
| `test_review_result_does_not_coerce_a_numeric_string_into_commit_count:441` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a numeric string is not a commit count]` | |
| `test_review_result_does_not_read_true_as_the_commit_count_one:456` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[true is not the commit count one]` | |
| `test_review_result_rejects_a_non_string_inside_findings:472` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[none inside the findings is refused at its index]` | |
| `test_review_result_rejects_an_unknown_key:487` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[the camel case alias is not an input name]` | |
| `test_review_result_dumps_the_two_counts_in_camel_case_only_under_by_alias:503` | reshaped | `R::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` and `R::test_a_plain_dump_names_every_field_in_snake_case` | the by-alias dump is compared whole |
| `test_resolve_result_accepts_a_full_payload:525` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a resolve result is accepted]` | |
| `test_resolve_result_rejects_a_missing_resolved:534` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a resolve result without resolved is refused]` | |
| `test_resolve_result_rejects_a_missing_summary:541` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a resolve result without a summary is refused]` | |
| `test_resolve_result_does_not_coerce_a_non_bool_into_resolved:549` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[the string yes is not read as resolved, the string true is not read as resolved, one is not read as resolved, none is not read as resolved]` | its four values are four rows |
| `test_resolve_result_rejects_an_unknown_key:558` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a resolve result refuses an unknown key]` | |
| `test_resolve_result_schema_requires_both_fields_and_forbids_extras:567` | reshaped | `R::test_the_schema_requires_every_field_and_forbids_extras[resolve]` | |
| `test_the_resolve_result_name_resolves_to_its_class:575` | reshaped | `L::test_each_registered_name_resolves_to_its_own_class[resolve resolves to its class]` | |
| `test_a_dumped_clean_review_passes_the_real_review_gate:599` | reshaped | `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped by alias passes]` | carried by 03.1.4.3 (`c386b8bf`) |
| `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too:605` | reshaped | `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped plain passes]` | carried by 03.1.4.3 (`c386b8bf`) |
| `test_a_dumped_review_with_no_commits_blocks_on_implement:615` | reshaped | `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_review_result_is_judged_by_the_review_gate[a dumped review with no commits stops at implement]` | carried by 03.1.4.3 (`c386b8bf`) |
| `test_a_dumped_explore_result_passes_the_real_exploration_output_gate:632` | reshaped | `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[a real explore result dumped by alias passes]` | carried by 03.1.4.3 (`c386b8bf`) |
| `test_the_models_leave_an_empty_summary_for_the_gate_to_judge:645` | reshaped | `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[an empty summary the model allowed is stopped by the gate]` | carried by 03.1.4.3 (`c386b8bf`) |
| `test_the_embedded_json_schema_names_snake_case_only:659` | reshaped | `R::test_the_schema_requires_every_field_and_forbids_extras[verification, explore, critic, spec, plan, implement, review with its counts in snake case, resolve]` and `R::test_the_explore_schema_holds_verification_under_its_defs` | every model now also has `properties` and `additionalProperties` checked |
| `test_the_verification_schema_tells_explore_to_use_an_empty_string_when_there_is_none:710` | reshaped | `R::test_the_verification_schema_keeps_its_two_descriptions` | byte for byte instead of substrings |
| — | added | `R::test_a_valid_payload_is_accepted_as_given[a verification is accepted, an empty summary is left for the gate to judge, a refusal with its reason is accepted, a plan result is accepted, a critic result is accepted, a review result is accepted]` | the dump equals the payload: no hidden default, no transformation |
| — | added | `R::test_a_bad_payload_is_refused_at_the_field[a float is not a commit count, none is not a lint list, a verification refuses an unknown key at its nested path]` | Review Focus of the plan |
| — | added | `R::test_a_result_file_read_as_json_text_is_held_to_the_same_rules` | a result file arrives as JSON text; strict mode holds there too |
| — | added | `L::test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names[a name against an empty table says nothing is registered, a lower-case name is unknown because names match with their case]` | |
