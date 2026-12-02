# Test map: `am` `tests/steps/test_reducers.py`

Source: `am` at `74cc2a0`, `tests/steps/test_reducers.py`, which tests `src/agent_manager/steps/reducers.py`. Card `c386b8bf`.

## Findings

1. **The placeholder words are not reachable at the shipped floor.** Every word of `PLACEHOLDER_SUMMARIES` is shorter
   than `MIN_SUMMARY_LENGTH` (60), so the length half of the check rejects each before the placeholder half is asked.
   `am`'s `test_the_placeholder_set_is_what_rejects_a_placeholder_once_the_floor_is_lowered` proved the placeholder half
   by lowering the floor to 0 with `monkeypatch`; `unlit` does not rewrite the module's constants in a test. The
   reshaped tests (`G::test_a_placeholder_word_is_refused_in_any_case_and_padding`,
   `G::test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor`) prove each word is refused in any case
   and padding, and pin the set and the floor; deleting the placeholder half of the condition would not fail them.
   None, by design (`unlit` does not rewrite a module's constants in a test).
2. **An infinite count renders as `inf`, not JavaScript's `Infinity`**, in the unusable-counts warning (`(inf/3)`).
   Carried as is and pinned by `G::test_review_gate[an infinite count warns as inf]`; `am` has no test of it.
   None, by design.
3. **`review_blockers_gate` renders non-string blockers with Python `str`** (`{'a': 1}`), unlike
   `critic_blockers_gate`, which renders them JSON-style. Closed by `8e5f470`: it renders them as `critic_blockers_gate` does, pinned by
   `G::test_review_blockers_gate[non-string blockers are rendered as json, like the critic's reason]`, a deviation
   from `am`; see [engine-deviations.md](../engine-deviations.md).
4. **The five tests 03.1.4.2's map left for this card** are carried (`## Carried from test_results.py` below).
   `docs/project/engine-test-map/test_results.md`'s five rows name the same tests and its Finding 1 is closed (card
   `bc54c9b2`); the five count once, as tests of `test_results.py`. None, by design.
5. **`review_blockers_gate` raises `TypeError` on a truthy `unresolved_blockers` with no iteration** (`5`, `True`),
   unlike every other gate on content. Closed by `31d6921`: such a value is one blocker and the gate blocks, pinned by
   `G::test_an_unresolved_blockers_value_with_no_iteration_is_judged_as_one_blocker`; `am` has no test of it, a
   deviation from `am`; see [engine-deviations.md](../engine-deviations.md).

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `verification_gate`, `MIN_SUMMARY_LENGTH`, `PLACEHOLDER_SUMMARIES`, `count_of`, `review_gate`, `is_plan_hash`, `plan_hash_mismatch`, `plan_hash_gate`, `stale_branch_gate`, `exploration_output_gate`, `verification_passed_gate`, `implement_blocked_gate`, `critic_blockers_gate`, `review_blockers_gate`, `plan_hash_gate_adapter` | `unlit/modules/workflow/application/logic/gates.py` |
| `_json`, `_field`, `_either_field`, `_JS_DECIMAL`, `_js_number`, `_is_integer`, `_js_text`, `_PLAN_HASH`, `_plan_hash_of` | `unlit/modules/workflow/application/logic/gates.py` (private; proved through the public gates) |

## Tests

`G` is `tests/modules/workflow/application/logic/test_gates.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_discovered_suite_proceeds:30` | reshaped | `G::test_verification_gate[a discovered suite proceeds]` | |
| `test_an_empty_suite_is_a_hard_stop_not_a_warning:34` | reshaped | `G::test_verification_gate[an empty suite from exploration is a hard stop]` | the whole verdict, not substrings |
| `test_the_empty_suite_stop_names_the_caller_when_the_caller_supplied_the_empty_list:40` | reshaped | `G::test_verification_gate[an empty suite from the caller names the caller, an empty suite from exploration is a hard stop]` | |
| `test_allow_no_verification_true_is_the_only_way_past_an_empty_suite:49` | reshaped | `G::test_verification_gate[the opt-out exactly true lets an empty suite through]` | |
| `test_a_truthy_stand_in_does_not_open_the_gate:54` | reshaped | `G::test_verification_gate[the text true does not open the gate, one does not open the gate, an empty dict does not open the gate, the text yes does not open the gate]` | |
| `test_a_discovered_suite_proceeds_whatever_the_other_two_arguments_say:59` | reshaped | `G::test_verification_gate[a suite proceeds though the opt-out is false and the caller provided, a suite proceeds though the other two are none]` | |
| `test_the_blocked_detail_always_offers_the_three_remedies:65` | reshaped | `G::test_verification_gate[an empty suite from exploration is a hard stop, an empty suite from the caller names the caller]` | both whole verdicts end with the three remedies |
| `test_a_real_summary_and_plausible_verification_pass_the_gate:87` | reshaped | `G::test_exploration_output_gate[a real summary and a plausible suite pass]` | |
| `test_the_1296_placeholder_output_is_caught_as_a_short_summary:92` | reshaped | `G::test_exploration_output_gate[the placeholder output is caught as a short summary]` | the whole verdict, which has no `blocked` key |
| `test_a_summary_that_is_exactly_a_placeholder_word_is_caught:99` | reshaped | `G::test_exploration_output_gate[todo is caught, TBD is caught, n/a is caught, the word None is caught, placeholder is caught]` | |
| `test_the_placeholder_set_is_what_rejects_a_placeholder_once_the_floor_is_lowered:106` | reshaped | `G::test_a_placeholder_word_is_refused_in_any_case_and_padding` and `G::test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor` | no `monkeypatch`; the placeholder half is not reached at the floor (Finding 1) |
| `test_the_summary_floor_is_exactly_sixty_characters:127` | reshaped | `G::test_exploration_output_gate[a summary of sixty characters passes, a summary of fifty-nine characters is short]` and `G::test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor` | |
| `test_a_padded_placeholder_word_is_stripped_before_the_lookup:142` | reshaped | `G::test_exploration_output_gate[a padded word is stripped before it is quoted]` | |
| `test_a_long_whitespace_only_summary_is_short_once_stripped:149` | reshaped | `G::test_exploration_output_gate[a long blank summary is short once stripped]` | |
| `test_a_missing_or_non_string_summary_returns_a_verdict_instead_of_raising:155` | reshaped | `G::test_exploration_output_gate[no explore result is a short summary, an empty explore result is a short summary, a none summary is a short summary, a number summary is rendered as text]` | |
| `test_a_verification_mapping_without_full_suite_is_caught_not_raised:160` | reshaped | `G::test_exploration_output_gate[a verification without a suite is not an array]` | |
| `test_caller_provided_verification_must_come_back_exactly_unchanged:165` | reshaped | `G::test_exploration_output_gate[the caller's suite returned unchanged passes]` | |
| `test_any_deviation_from_caller_provided_verification_fails:171` | reshaped | `G::test_exploration_output_gate[any change to the caller's suite is caught]` | |
| `test_an_implausible_but_exactly_matching_full_suite_passes:180` | reshaped | `G::test_exploration_output_gate[an implausible suite that matches the caller's exactly passes]` | |
| `test_a_caller_provided_mapping_without_full_suite_expects_an_empty_list:188` | reshaped | `G::test_exploration_output_gate[a caller mapping without a suite expects an empty list, a caller mapping without a suite refuses a returned suite]` | |
| `test_a_python_equal_but_json_different_list_is_still_a_deviation:201` | reshaped | `G::test_exploration_output_gate[true and one differ as json text]` | |
| `test_an_explore_with_no_verification_key_at_all_is_caught_not_raised:210` | reshaped | `G::test_exploration_output_gate[no verification at all is not an array]` | |
| `test_a_non_array_full_suite_is_caught:216` | reshaped | `G::test_exploration_output_gate[a string suite is not an array, a dict suite is not an array, a number suite is not an array, a none suite is not an array]` | |
| `test_a_single_letter_full_suite_command_is_caught:225` | reshaped | `G::test_exploration_output_gate[a single letter command is implausible]` | |
| `test_a_non_string_or_too_short_entry_is_caught_not_raised:234` | reshaped | `G::test_exploration_output_gate[a number entry is implausible, a none entry is implausible, a list entry is implausible, a padded single letter entry is implausible, an empty entry is implausible]` | |
| `test_an_entry_json_cannot_serialise_still_produces_a_verdict:241` | moved | `G::test_an_entry_json_cannot_encode_still_gets_a_verdict` | the rendered object holds an address, so the detail's start and the keys are compared |
| `test_an_empty_full_suite_is_not_an_implausible_command:248` | reshaped | `G::test_exploration_output_gate[an empty suite is not an implausible command]` | |
| `test_an_empty_caller_provided_mapping_takes_the_plausibility_branch:256` | reshaped | `G::test_exploration_output_gate[an empty caller mapping takes the plausibility branch and passes a real suite, an empty caller mapping takes the plausibility branch and refuses a single letter]` | |
| `test_a_real_number_is_returned_as_is:273` | reshaped | `G::test_count_of[three is three, zero is zero, a negative number is itself, a fraction is itself]` | |
| `test_a_numeric_string_is_parsed:278` | reshaped | `G::test_count_of[the text three is three, padded text is stripped, a decimal text is parsed, a signed text is parsed, an exponent is parsed, tabs and newlines are stripped]` | the value itself, not `_is_integer` of it |
| `test_a_numeric_string_parses_to_its_value:282` | reshaped | `G::test_count_of[the text three is three, padded text is stripped, an exponent is parsed]` | |
| `test_an_unusable_value_is_not_a_number_and_not_zero:291` | reshaped | `G::test_an_unusable_count_is_nan_never_zero[none is not a count, empty text is not a count, blank text is not a count, a word is not a count, a list is not a count, a dict is not a count, an object is not a count, bytes are not a count, a complex number is not a count]` | `nan` is never zero and never whole, so `math.isnan` carries all three asserts |
| `test_a_bool_is_not_a_count:299` | reshaped | `G::test_an_unusable_count_is_nan_never_zero[true is not a count, false is not a count]` | |
| `test_a_python_only_numeric_spelling_is_unusable:307` | reshaped | `G::test_an_unusable_count_is_nan_never_zero[an underscore number is not a count, an arabic-indic digit is not a count, the text inf is not a count, the text Infinity is not a count, the text nan is not a count, a hex number is not a count, a comma number is not a count]` | |
| `test_is_integer_matches_number_is_integer:313` | left | — | calls the private `_is_integer`; each case is proved through `review_gate`: `3`, `3.0` by `G::test_review_gate[a clean tree with tagged commits proceeds, a whole float count is usable and renders without a tail]`, `-0.0` by `[negative zero is zero commits]`, `1.5` by `[a fractional commit count warns]`, `nan` by `[a nan tagged count warns]`, `inf` by `[an infinite count warns as inf]`, `True` by `[a true commit count warns]`, `"3"` and `None` by `[numeric text counts proceed, a none commit count warns]` |
| `test_js_text_renders_values_the_way_a_template_literal_does:325` | left | — | calls the private `_js_text`; each case is proved through a public verdict: `None` by `G::test_review_gate[a none commit count warns]`, `True` by `[a true commit count warns]`, `False` by `[a false commit count warns as false]`, `"three"` by `[a word commit count warns]`, `""` by `[an empty commit count warns]`, `3` and `3.0` by `[an untagged commit stops at implement, a whole float count is usable and renders without a tail]`, `1.5` by `[a fractional commit count warns]`, `nan` by `[a nan tagged count warns]`; a list by `G::test_implement_blocked_gate[a list result blocks]` and `G::test_verification_passed_gate[a list result blocks rendered as json]` |
| `test_a_clean_tree_with_tagged_commits_proceeds_to_ship:352` | reshaped | `G::test_review_gate[a clean tree with tagged commits proceeds]` | |
| `test_a_dirty_worktree_stops_the_run_before_anything_is_pushed:356` | reshaped | `G::test_review_gate[a dirty tree stops with its evidence]` | |
| `test_whitespace_only_porcelain_is_a_clean_tree:365` | reshaped | `G::test_review_gate[a lone newline is a clean tree, spaces are a clean tree, mixed whitespace is a clean tree, empty porcelain is a clean tree]` | |
| `test_the_dirty_tree_check_runs_before_the_commit_counts:371` | reshaped | `G::test_review_gate[the dirty tree is judged before the counts]` | |
| `test_a_non_string_porcelain_is_coerced_not_raised_on:380` | reshaped | `G::test_review_gate[a zero porcelain is a clean tree, a false porcelain is a clean tree, a none porcelain is a clean tree, a number porcelain is dirt rendered as text, a list porcelain is dirt rendered as json]` | |
| `test_zero_commits_stops_the_run_as_an_implement_failure:389` | reshaped | `G::test_review_gate[zero commits stop at implement]` | |
| `test_an_untagged_commit_stops_the_run_because_a_later_run_would_hard_reset_it:395` | reshaped | `G::test_review_gate[an untagged commit stops at implement]` | |
| `test_more_trailers_than_commits_is_not_a_failure:403` | reshaped | `G::test_review_gate[more trailers than commits proceeds]` | |
| `test_unusable_counts_warn_and_skip_rather_than_blocking_or_passing:424` | reshaped | `G::test_review_gate[a none commit count warns, an empty commit count warns, a word commit count warns, a fractional commit count warns, a none tagged count warns, a nan tagged count warns, a true tagged count warns, a true commit count warns, an underscore commit count warns, a list tagged count warns]` | the whole warning, naming both raw values |
| `test_the_warn_names_both_raw_reported_values_js_style:434` | reshaped | `G::test_review_gate[the warning names both raw values js style]` | |
| `test_a_missing_or_non_mapping_review_warns_instead_of_raising:440` | reshaped | `G::test_review_gate[no review warns, an empty review warns, a review with neither spelling warns, a text review warns, a list review warns, a number review warns]` | |
| `test_a_numeric_string_count_is_still_usable:448` | reshaped | `G::test_review_gate[numeric text counts proceed, numeric text counts render without a float tail]` | |
| `test_numeric_string_counts_are_rendered_without_a_python_float_tail:456` | reshaped | `G::test_review_gate[numeric text counts render without a float tail]` | |
| `test_a_zero_count_from_a_numeric_string_still_blocks_as_implement:463` | reshaped | `G::test_review_gate[a zero from numeric text stops at implement]` | |
| `test_a_plan_hash_is_exactly_eight_lowercase_hex_characters:476` | reshaped | `G::test_is_plan_hash[mixed hex is a plan hash, zeros are a plan hash, fs are a plan hash, digits are a plan hash]` | |
| `test_anything_else_is_not_a_plan_hash:496` | reshaped | `G::test_is_plan_hash[upper case is not a plan hash, seven characters are not a plan hash, nine characters are not a plan hash, a non hex letter is not a plan hash, empty text is not a plan hash, leading spaces are not a plan hash, a trailing space is not a plan hash, none is not a plan hash, a number is not a plan hash, bytes are not a plan hash, a list is not a plan hash]` | |
| `test_a_trailing_newline_does_not_sneak_a_hash_through:500` | reshaped | `G::test_is_plan_hash[a trailing newline is not a plan hash]` | |
| `test_matching_hashes_report_no_drift:507` | reshaped | `G::test_plan_hash_mismatch[matching hashes report no drift]` | |
| `test_a_reported_hash_that_differs_from_the_recorded_one_is_a_warning_text:511` | reshaped | `G::test_plan_hash_mismatch[a differing reported hash is a warning text]` | the whole text |
| `test_drift_is_not_claimed_when_either_hash_is_unusable:530` | reshaped | `G::test_plan_hash_mismatch[no recorded hash claims no drift, no reported hash claims no drift, an empty reported hash claims no drift, a malformed recorded hash claims no drift, an upper case reported hash claims no drift, two missing hashes claim no drift, a number recorded hash claims no drift]` | |
| `test_the_wrapper_returns_none_or_a_warn_verdict:536` | reshaped | `G::test_plan_hash_gate[matching hashes pass, a missing recorded hash passes, a drift is a warning never a block]` | |
| `test_verification_passed_gate_passes_a_green_suite:543` | reshaped | `G::test_verification_passed_gate[a green suite passes]` | |
| `test_verification_passed_gate_blocks_a_red_suite_and_carries_its_detail:547` | reshaped | `G::test_verification_passed_gate[a red suite blocks with its detail]` | |
| `test_verification_passed_gate_blocks_a_truthy_stand_in_for_passed:555` | reshaped | `G::test_verification_passed_gate[a truthy stand-in for passed blocks with the result as json]` | |
| `test_verification_passed_gate_blocks_anything_that_is_not_a_result_mapping:563` | reshaped | `G::test_verification_passed_gate[no result blocks]` | |
| `test_a_critic_that_found_no_blockers_lets_the_run_continue:580` | reshaped | `G::test_critic_blockers_gate[no blockers lets the run continue]` | |
| `test_blockers_stop_the_run_at_validation_and_carry_the_critics_reason:585` | reshaped | `G::test_critic_blockers_gate[blockers stop with the critic's reason]` | |
| `test_blockers_with_no_usable_reason_fall_back_to_the_js_wording:598` | reshaped | `G::test_critic_blockers_gate[a none reason falls back, an empty reason falls back, a blank reason falls back, a whitespace reason falls back, a false reason falls back, a zero reason falls back]` | |
| `test_a_result_with_no_reason_key_at_all_still_blocks:607` | reshaped | `G::test_critic_blockers_gate[an absent reason falls back]` | |
| `test_a_dead_validator_is_itself_a_block:612` | reshaped | `G::test_critic_blockers_gate[a dead validator blocks]` | |
| `test_a_non_mapping_result_is_the_dead_validator_verdict:623` | reshaped | `G::test_critic_blockers_gate[a text result is a dead validator, a list result is a dead validator, a number result is a dead validator, a zero result is a dead validator, a true result is a dead validator, an object result is a dead validator]` | |
| `test_any_truthy_blockers_value_blocks_without_raising:631` | reshaped | `G::test_critic_blockers_gate[one as blockers blocks, the text yes as blockers blocks, a list as blockers blocks, a dict as blockers blocks, a fraction as blockers blocks, a negative as blockers blocks]` | |
| `test_any_falsy_blockers_value_passes:637` | reshaped | `G::test_critic_blockers_gate[false blockers pass, zero blockers pass, empty text blockers pass, none blockers pass, an empty list of blockers passes, an empty dict of blockers passes]` | |
| `test_a_missing_blockers_key_passes_rather_than_blocking:641` | reshaped | `G::test_critic_blockers_gate[a missing blockers key passes]` | |
| `test_a_non_string_reason_is_rendered_js_style_not_as_a_python_repr:647` | reshaped | `G::test_critic_blockers_gate[a dict reason is rendered as json]` | |
| `test_a_boolean_reason_renders_as_json_not_as_python:652` | reshaped | `G::test_critic_blockers_gate[a true reason is rendered as json]` | |
| `test_review_gate_reads_the_snake_case_counts_a_dumped_result_carries:664` | reshaped | `G::test_review_gate[snake case counts proceed]` | |
| `test_a_snake_case_zero_commit_count_blocks_instead_of_warning:671` | reshaped | `G::test_review_gate[snake case zero commits stop at implement]` | |
| `test_snake_case_untagged_commits_still_block:679` | reshaped | `G::test_review_gate[snake case untagged commits stop]` | |
| `test_a_review_that_reports_neither_spelling_still_warns:685` | reshaped | `G::test_review_gate[a review with neither spelling warns]` | |
| `test_exploration_output_gate_accepts_the_snake_case_suite_a_model_dumps:691` | reshaped | `G::test_exploration_output_gate[a snake case suite passes]` | |
| `test_a_snake_case_suite_that_is_not_a_list_still_returns_the_array_verdict:700` | reshaped | `G::test_exploration_output_gate[a snake case string suite is not an array, a snake case dict suite is not an array, a snake case number suite is not an array, a snake case none suite is not an array]` | |
| `test_an_implausible_snake_case_command_is_still_caught:707` | reshaped | `G::test_exploration_output_gate[a snake case single letter command is implausible]` | |
| `test_implement_blocked_gate_passes_a_coder_that_was_not_blocked:733` | reshaped | `G::test_implement_blocked_gate[a coder that was not blocked passes]` | |
| `test_implement_blocked_gate_blocks_at_implement_with_the_coders_reason:737` | reshaped | `G::test_implement_blocked_gate[a blocked coder stops with its reason]` | |
| `test_implement_blocked_gate_strips_the_reason_it_carries:747` | reshaped | `G::test_implement_blocked_gate[the reason is stripped]` | |
| `test_implement_blocked_gate_still_blocks_when_the_coder_gave_no_reason:753` | reshaped | `G::test_implement_blocked_gate[a none reason still blocks, an empty reason still blocks, a blank reason still blocks, a whitespace reason still blocks]` | |
| `test_implement_blocked_gate_still_blocks_when_the_reason_key_is_absent:759` | reshaped | `G::test_implement_blocked_gate[an absent reason still blocks]` | |
| `test_implement_blocked_gate_passes_a_truthy_stand_in_for_blocked:766` | reshaped | `G::test_implement_blocked_gate[the text true is not blocked, one is not blocked, the text yes is not blocked, a list is not blocked]` | |
| `test_implement_blocked_gate_ignores_a_reason_when_not_blocked:772` | reshaped | `G::test_implement_blocked_gate[a reason without blocked is ignored]` | |
| `test_implement_blocked_gate_blocks_anything_that_is_not_a_result_mapping:777` | reshaped | `G::test_implement_blocked_gate[no result blocks, a text result blocks, a list result blocks, a number result blocks, a true result blocks]` | the whole verdict, each value rendered |
| `test_plan_hash_gate_adapter_compares_the_recorded_hash_to_the_review_result:783` | reshaped | `G::test_plan_hash_gate_adapter[the review agrees with the record, the review differs from the record, two missing results pass]` and `G::test_the_plan_hash_adapter_is_named_by_its_module_and_qualname` | the module is now `unlit.modules.workflow.application.logic.gates`; the qualname is pinned too |
| `test_a_review_hash_that_differs_from_the_recorded_one_warns_and_never_blocks:793` | reshaped | `G::test_plan_hash_gate_adapter[a differing review hash warns and never blocks]` | |
| `test_the_plan_hash_adapter_passes_when_either_result_is_missing:802` | reshaped | `G::test_plan_hash_gate_adapter[a none docs commit passes, an empty docs commit passes, a text docs commit passes, a number docs commit passes, a list docs commit passes, a none review passes, an empty review passes, a text review passes, a number review passes, a list review passes]` | its two asserts per value are two rows |
| `test_the_plan_hash_adapter_binds_with_no_arguments_at_all:807` | moved | `G::test_the_plan_hash_adapter_passes_with_no_arguments` | |
| `test_a4_regression_trailers_counted_by_the_recorded_hash_proceed_though_the_live_file_changed:813` | moved | `G::test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed` | the run id and the `recorded != live` assert on two literals are dropped |
| `test_a4_numbers_with_a_live_file_hash_reported_still_proceed_with_a_warning:832` | reshaped | `G::test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed` and `G::test_plan_hash_gate_adapter[a live file hash reported by the review warns]` | the whole warning |
| `test_no_unresolved_blockers_passes:843` | reshaped | `G::test_review_blockers_gate[no unresolved blockers passes]` | |
| `test_unresolved_blockers_block_review:847` | reshaped | `G::test_review_blockers_gate[unresolved blockers block and are named]` | |
| `test_a_dead_reviewer_blocks:857` | reshaped | `G::test_review_blockers_gate[a dead reviewer blocks]` | |
| `test_any_non_mapping_review_result_is_the_dead_reviewer_verdict:865` | reshaped | `G::test_review_blockers_gate[a list result is a dead reviewer, a text result is a dead reviewer, a number result is a dead reviewer, a true result is a dead reviewer]` | |
| `test_a_review_with_no_blockers_key_or_a_null_one_passes:873` | reshaped | `G::test_review_blockers_gate[a review without the key passes, a none list passes, findings never gate]` | |
| `test_a_single_blocker_is_counted_and_named:879` | reshaped | `G::test_review_blockers_gate[a single blocker is counted and named]` | |
| `test_non_string_blockers_are_rendered_not_raised_on:886` | reshaped | `G::test_review_blockers_gate[non-string blockers are rendered as json, like the critic's reason]` | Finding 3, closed by `8e5f470`; `am` renders with Python `str` |

## Carried from test_results.py

The five tests `docs/project/engine-test-map/test_results.md` left for this card (its Finding 1; Finding 4 here).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_dumped_clean_review_passes_the_real_review_gate:599` | reshaped | `G::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped by alias passes]` | |
| `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too:605` | reshaped | `G::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped plain passes]` | that the plain dump has `commit_count` and not `commitCount` is `tests/modules/workflow/domain/test_results.py::test_a_plain_dump_names_every_field_in_snake_case` |
| `test_a_dumped_review_with_no_commits_blocks_on_implement:615` | reshaped | `G::test_a_dumped_review_result_is_judged_by_the_review_gate[a dumped review with no commits stops at implement]` | the whole verdict |
| `test_a_dumped_explore_result_passes_the_real_exploration_output_gate:632` | reshaped | `G::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[a real explore result dumped by alias passes]` | the summary is this file's `REAL_SUMMARY`, over 60 characters |
| `test_the_models_leave_an_empty_summary_for_the_gate_to_judge:645` | reshaped | `G::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[an empty summary the model allowed is stopped by the gate]` | the whole verdict |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `G::test_a_suite_with_no_length_is_a_type_error` | `verification_gate(None, ...)` raises `TypeError`, carried as is |
| added | `G::test_exploration_output_gate[the snake case suite wins when both spellings are present]` | both spellings at once |
| added | `G::test_count_of[infinity is itself, a leading point is parsed]` | |
| added | `G::test_review_gate[a whole float count is usable and renders without a tail, negative zero is zero commits, an infinite count warns as inf, a false commit count warns as false]` | the cases of `_is_integer` and `_js_text` through the public gate; Finding 2 |
| added | `G::test_review_gate[the snake case count wins when both spellings are present]` | both spellings at once |
| added | `G::test_verification_passed_gate[the detail is stripped, a list result blocks rendered as json]` | |
| added | `G::test_stale_branch_gate` | `am` has no test of `stale_branch_gate` |
| added | `G::test_an_unresolved_blockers_value_with_no_iteration_is_judged_as_one_blocker` | Finding 5, closed by `31d6921` |
| added | `G::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[a real explore result dumped plain passes]` | the snake_case `full_suite` of a plain dump is read too |
