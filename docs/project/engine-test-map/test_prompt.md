# Test map: `am` `tests/test_prompt.py`

Source: `am` at `74cc2a0`, `tests/test_prompt.py`, which tests `src/agent_manager/prompt.py`: `render_prompt` and its
fixed table of thirteen input resolvers, `compose_brief`, `expand_writes` and `RenderedPrompt`. Card `d461183c`.

## Findings

1. **The repository documents are read through a port.** `RepoDocReader` (`LocalRepoDocReader`) chooses the folder
   and reads the files; `render_prompt` formats the `RepoDocuments` it finds under the context key `repo_documents`.
   No caller fills that key: no code of milestone 4 reads through `RepoDocReader`, and the walk takes
   `repo_documents` from the context it is given (the walk tests hand it in). Whoever builds a real walk's context must
   call the port, and only for a phase that declares `repo_docs` (`am` read lazily). Until then no `unlit` test proves
   the read and the formatting together, and the port's integration test proves the fake only. A context that lacks
   `repo_documents` now fails naming that key, where `am` failed naming `repo_dir` when there was no worktree.
   Milestone 5: the code that builds a real walk's context fills it.
2. **An unreadable document's `EngineError` has no `__cause__`**: the adapter turns the exception into text, the
   renderer raises; the message is unchanged. No `am` test looked at the cause. None, by design.
3. **`RenderedPrompt.write` is `AttemptService.write_prompt`** (rows 40-42): a domain value does no I/O, so the service
   writes `rendered.text` through the `DispatchFiles` port, and the rows name its tests and the disk adapter's. Closed
   by card `d0d50a8e` (03.4.4.2).
4. **`expand_writes` takes the stem.** `expand_writes` is handed the stem, so its own tests cannot prove the stem a
   caller passes is `task_stem(card)` (`am:dag.py`); that function is `task_stem` in `unlit/kernel/logic/task_stem.py`,
   and its caller is `document_paths`. Closed by card `c4d3cf88`:
   `tests/modules/workflow/application/logic/test_document_paths.py::test_document_paths_are_expanded_from_the_writes_templates`
   proves the stem is `task_stem(card)`.
5. **`dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback`** (rows 43, 78) are proved by
   `append_feedback`'s tests, which import the heading from `brief.py`. Closed by card `d0d50a8e` (03.4.4.2).
6. **The real `review` phase declares `plan_hash`** (row 87): `DeclaredWorkflowsService.task()`'s `review` phase is
   rendered by `tests/modules/workflow/application/services/test_task_declared.py`. Closed by card `6eaf7a21`.
7. **"Composing a contract creates no file"** (row 72) is not a test: a unit test may touch no file. `brief.py` is in
   `application/logic/`, whose `uses.never` list bars `open`, `shutil` and the rest by name; it does not bar
   `Path.write_text`, so the proof is weaker than `am`'s: a reviewer reads `brief.py` for any write. None, by design.
8. **No `pygents` import** (row 86) is held by `xarch check --strict`, not by a test. None, by design.
9. **`compose_brief`'s `result_model` is `type[ResultSchema]`**, a `Protocol` in `domain/prompt.py`, because
   `application/logic/` may use no library; every model of `domain/results.py` satisfies it. None, by design.
10. **No text an agent sees changed**: no string literal of `am:prompt.py` names a tool, and every one is copied
    byte-for-byte; the sample result paths in the tests say `/var/unlit/runs/...` instead of `/var/agent-manager/runs/...`.
    None, by design.
11. **The resolvers take `(phase, name, context)`**, not a `_Request` record: `application/logic/` holds functions,
    records and exceptions, and `xarch` reads a class as a record only when a top-level function returns it. Each
    table entry is a private frozen `_Entry(resolve, producer)`, and `INPUT_PRODUCERS` is a comprehension over the
    table, so it still cannot disagree with it; `am`'s `produced_by` attribute and its `# type: ignore` are gone.
    None, by design.
12. **Needle loops became rows or columns**: the nine process-safety literals, the coder's eight resume needles and
    three trailer needles, the feedback contexts and the `for context in ({}, {"feedback": None})` loop of row 81.
    None, by design.

`INPUT_NAMES` now exists in `unlit/modules/workflow/application/logic/prompt.py`, which `test_phases.md` Finding 2 and
`test_loader.md` Finding 5 waited for, and the result schemas are embedded by `compose_brief` (row 63), which
`test_results.md` Finding 2 waited for.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `PromptPhase`, `RenderedPrompt` (no `write`), `REPO_DOC_NAMES`, `REPO_DOC_LINES` | `unlit/modules/workflow/domain/prompt.py` |
| `render_prompt`, `INPUT_NAMES`, `INPUT_PRODUCERS`, `FEEDBACK_TITLE`, the resolvers, `_TABLE`, `_assemble` (inlined in `render_prompt`) | `unlit/modules/workflow/application/logic/prompt.py`; `_Request` and `Resolver` are gone (Finding 11) |
| the reading half of `_repo_docs`, `_repo_docs_root`, `_repo_doc` | `unlit/modules/workflow/adapters/local_repo_doc_reader.py` (`LocalRepoDocReader`), behind `unlit/modules/workflow/application/ports/repo_doc_reader.py` (`RepoDocReader`) |
| the formatting half of `_repo_docs`, `_repo_doc` | `unlit/modules/workflow/application/logic/prompt.py` |
| `compose_brief`, `_join_sections` (inlined in `compose_brief`), `_result_contract`, `FEEDBACK_HEADING`, `METHODOLOGY_HEADING_PREFIX`, `RESULT_HEADING`, `PROCESS_SAFETY_BLOCK` | `unlit/modules/workflow/application/logic/brief.py` |
| `expand_writes`, `_PLACEHOLDER` | `unlit/modules/workflow/application/logic/writes_path.py` |
| `RenderedPrompt.write` | `AttemptService.write_prompt` in `unlit/modules/workflow/application/services/attempt_service.py` (Finding 3) |
| new: `ResultSchema`, `RepoDocument`, `RepoDocuments` | `unlit/modules/workflow/domain/prompt.py` |
| new: `FakeRepoDocReader` | `tests/fakes/fake_repo_doc_reader.py` |

## Tests

`D` is `tests/modules/workflow/domain/test_prompt.py`, `L` `tests/modules/workflow/application/logic/test_prompt.py`,
`B` `tests/modules/workflow/application/logic/test_brief.py`, `W` `tests/modules/workflow/application/logic/test_writes_path.py`,
`A` `tests/modules/workflow/adapters/test_local_repo_doc_reader.py`, `S` `tests/modules/workflow/adapters/test_shipped_brief_parts.py`,
`P` `tests/modules/workflow/application/ports/test_repo_doc_reader.py`, `AS` `tests/modules/workflow/application/services/test_attempt_service.py`,
`AD` `tests/modules/workflow/adapters/test_local_dispatch_files.py`, `LD` `tests/modules/workflow/application/logic/test_dispatch.py`.
One row is `left` (72).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_sections_follow_the_declared_inputs_order_under_a_header_each:65` | carried | `L::test_sections_follow_the_declared_inputs_order_under_a_header_each` | |
| `test_the_same_phase_and_context_render_byte_identical_text:82` | carried | `L::test_the_same_phase_and_context_render_byte_identical_text` | |
| `test_a_phase_with_no_inputs_renders_the_header_alone:92` | carried | `L::test_a_phase_with_no_inputs_renders_the_header_alone` | |
| `test_an_input_named_twice_renders_one_section:99` | carried | `L::test_an_input_named_twice_renders_one_section` | |
| `test_an_unknown_input_name_names_the_phase_the_input_and_the_table:107` | carried | `L::test_an_unknown_input_name_names_the_phase_the_input_and_the_table` | the whole reason, with the thirteen names sorted |
| `test_card_inlines_the_full_card_as_json:123` | reshaped | `L::test_card_inlines_the_full_card_as_json` | a stand-in card whose `model_dump(mode)` returns its fields; the whole payload is compared |
| `test_parent_story_inlines_the_parent_card_as_json:132` | reshaped | `L::test_parent_story_inlines_the_parent_card_as_json` | the same stand-in |
| `test_a_subtask_with_no_parent_renders_parent_story_as_null:140` | carried | `L::test_a_subtask_with_no_parent_renders_parent_story_as_null` | the body is exactly `null` |
| `test_explore_inlines_the_validated_result_of_the_explore_phase:148` | carried | `L::test_explore_inlines_the_validated_result_of_the_explore_phase` | |
| `test_verification_inlines_the_runs_commands_as_json:157` | carried | `L::test_verification_inlines_the_runs_commands_as_json[the run's commands inline as a json list]` | |
| `test_an_empty_command_list_inlines_as_an_empty_json_array:163` | carried | `L::test_verification_inlines_the_runs_commands_as_json[an empty command list inlines as an empty json array]` | |
| `test_a_value_json_cannot_encode_is_inlined_as_its_string_form:172` | carried | `L::test_verification_inlines_the_runs_commands_as_json[a path json cannot encode inlines as its string]` | a `Path` object, no file |
| `test_an_input_the_context_never_populated_is_named_as_such:182` | carried | `L::test_a_context_that_cannot_supply_a_declared_input_is_refused[an input the context lacks is named as nothing in the context supplying it]` | the whole reason |
| `test_a_card_input_on_a_context_with_no_card_details_is_named_as_such:194` | carried | `L::test_a_context_that_cannot_supply_a_declared_input_is_refused[a card input over unpopulated card details is named as never populated]` | |
| `test_spec_path_and_plan_path_render_as_the_path_alone:203` | reshaped | `L::test_spec_path_and_plan_path_render_as_the_path_alone` | no file is written; the whole text is asserted, so nothing else is inlined |
| `test_expand_writes_substitutes_the_dag_task_stem:218` | reshaped | `W::test_expand_writes[the stem fills its placeholder]` | the stem is given (Finding 4) |
| `test_expand_writes_refuses_a_placeholder_it_does_not_know:227` | reshaped | `W::test_expand_writes_refuses[an unknown placeholder is refused naming it]` | the stem is given; the whole reason |
| `test_expand_writes_refuses_a_template_that_leaves_the_worktree[3]:239` | reshaped | `W::test_expand_writes_refuses[a template climbing out of the worktree is refused, an absolute template is refused, a template climbing out through a subfolder is refused]` | the whole reason |
| `test_repo_docs_renders_the_path_and_the_whole_file_when_it_is_short:254` | reshaped | `L::test_repo_docs_renders_the_path_and_the_whole_file_when_it_is_short` | over a hand-built `RepoDocuments` of 40 lines (Finding 1) |
| `test_repo_docs_truncates_a_long_file_and_says_so:270` | reshaped | `L::test_repo_docs_truncates_a_long_file_and_says_so` | 100 lines; the whole body |
| `test_repo_docs_includes_both_files_in_a_fixed_order:284` | reshaped | `L::test_repo_docs_shows_the_documents_in_the_order_they_were_found` and `A::test_both_documents_are_read_claude_first` | the formatting keeps the tuple's order; the adapter reads `CLAUDE.md` first |
| `test_repo_docs_reads_repo_dir_while_the_subtask_has_no_worktree_yet:295` | reshaped | `A::test_the_repository_is_read_while_the_subtask_has_no_worktree_yet[a worktree not made yet falls back to the repository, no worktree reads the repository]` | |
| `test_repo_docs_reads_the_worktree_root_once_it_exists:312` | reshaped | `A::test_the_worktree_is_read_once_it_exists` | |
| `test_repo_docs_with_neither_file_states_the_absence:331` | reshaped | `L::test_repo_docs_with_neither_file_states_the_absence` and `A::test_a_folder_with_neither_document_gives_none` | |
| `test_an_unreadable_repo_doc_is_an_engine_error_naming_the_phase:339` | reshaped | `A::test_a_document_that_cannot_be_read_comes_back_with_its_error` and `L::test_an_unreadable_repo_doc_is_an_engine_error_naming_the_phase` | no `__cause__` (Finding 2) |
| `test_plan_hash_renders_the_digest_the_docs_commit_step_returned:350` | carried | `L::test_plan_hash_renders_the_digest_the_docs_commit_step_returned` | |
| `test_a_phase_that_does_not_declare_plan_hash_needs_no_docs_commit_key:358` | carried | `L::test_a_phase_that_does_not_declare_plan_hash_needs_no_docs_commit_key` | |
| `test_plan_hash_without_a_docs_commit_result_names_the_context_key:373` | carried | `L::test_a_docs_commit_result_that_cannot_supply_the_plan_hash_is_refused[no docs commit result names the context key]` | |
| `test_a_docs_commit_result_without_the_digest_is_a_step_contract_breach[3]:386` | carried | `L::test_a_docs_commit_result_that_cannot_supply_the_plan_hash_is_refused[an empty docs commit result supplied no plan hash, a plan hash of None is supplied no plan hash, a result carrying another key supplied no plan hash]` | the whole reason, so it is never the "nothing in the context supplies it" one |
| `test_a_docs_commit_result_that_is_not_a_mapping_is_an_engine_error:399` | carried | `L::test_a_docs_commit_result_that_cannot_supply_the_plan_hash_is_refused[a docs commit result that is not a mapping is refused as not a mapping]` | |
| `test_a_blank_plan_hash_from_docs_commit_is_refused[3]:409` | carried | `L::test_a_docs_commit_result_that_cannot_supply_the_plan_hash_is_refused[an empty plan hash is refused, a plan hash of spaces is refused, a plan hash of a newline is refused]` | |
| `test_the_table_carries_exactly_the_thirteen_names_section_7_integrate_and_feedback:443` | reshaped | `L::test_the_table_carries_exactly_the_thirteen_names` | compared with `INPUT_NAMES`, not `_TABLE` |
| `test_merge_tip_renders_the_tip_ref_verbatim:470` | carried | `L::test_merge_tip_renders_the_tip_ref_verbatim` | |
| `test_conflict_files_inlines_the_list_as_json:480` | carried | `L::test_conflict_files_inlines_the_list_as_json` | |
| `test_conflict_file_names_with_spaces_quotes_and_non_ascii_round_trip_exactly:491` | carried | `L::test_conflict_file_names_with_spaces_quotes_and_non_ascii_round_trip_exactly` | |
| `test_a_conflict_files_key_that_was_never_populated_is_named_as_such:505` | carried | `L::test_a_context_that_cannot_supply_a_declared_input_is_refused[a conflict files key that was never populated is named as such]` | |
| `test_a_context_without_merge_tip_names_the_key_it_reads:518` | carried | `L::test_a_context_that_cannot_supply_a_declared_input_is_refused[a context without merge tip names the key it reads]` | |
| `test_a_context_without_conflict_files_names_the_key_it_reads:531` | carried | `L::test_a_context_that_cannot_supply_a_declared_input_is_refused[a context without conflict files names the key it reads]` | |
| `test_the_producer_map_is_derived_from_the_table_it_describes:544` | reshaped | `L::test_the_producer_map_is_derived_from_the_table_it_describes` | `<= INPUT_NAMES`, not `_TABLE` (Finding 11) |
| `test_write_puts_utf8_prompt_text_in_the_attempt_directory:552` | reshaped | `AS::test_write_prompt[the prompt lands in the attempt folder as utf-8]`, `AD::test_write_text_writes_the_exact_utf8_bytes` | `RenderedPrompt.write` is `AttemptService.write_prompt` (Finding 3) |
| `test_write_overwrites_a_prompt_left_by_an_earlier_attempt:562` | reshaped | `AS::test_write_prompt[an earlier prompt is replaced]`, `AD::test_write_text_replaces_an_existing_file` | |
| `test_write_does_not_create_the_directory_and_says_which_one_was_missing:572` | reshaped | `AS::test_write_prompt_refuses[a missing folder is named and not created]`, `AD::test_write_text_into_a_missing_folder_raises_and_creates_nothing` | the phase, the path and the folder still missing |
| `test_the_feedback_heading_lives_in_prompt_and_dispatch_reuses_it:584` | reshaped | `B::test_the_headings_are_fixed`, `LD::test_append_feedback[blocks keep their order, one heading each]` | the value, and its reuse by `append_feedback` (Finding 5) |
| `test_the_brief_orders_system_then_methodology_then_the_rendered_prompt:620` | carried | `B::test_the_brief_orders_system_then_methodology_then_the_rendered_prompt` | |
| `test_each_methodology_file_gets_its_own_heading_and_a_verbatim_body:641` | carried | `B::test_each_methodology_file_gets_its_own_heading_and_a_verbatim_body` | heading and body asserted together |
| `test_a_role_with_no_methodology_puts_the_rendered_prompt_after_system_and_the_process_safety_block:657` | carried | `B::test_a_role_with_no_methodology_puts_the_rendered_prompt_after_system_and_the_process_safety_block` | |
| `test_the_brief_carries_the_rendered_text_verbatim_and_ends_in_one_newline:670` | carried | `B::test_the_brief_carries_the_rendered_text_verbatim_and_ends_in_one_newline` | |
| `test_two_roles_produce_different_briefs_from_the_same_rendered_prompt:680` | carried | `B::test_two_roles_produce_different_briefs_from_the_same_rendered_prompt` | |
| `test_composing_twice_is_byte_identical:693` | carried | `B::test_composing_twice_is_byte_identical` | |
| `test_trailing_blank_lines_in_system_text_collapse_to_one_separator:703` | carried | `B::test_the_system_text_is_followed_by_one_blank_line[trailing blank lines in the system text collapse to one separator]` | |
| `test_system_text_with_no_trailing_newline_still_gets_one_blank_line:711` | carried | `B::test_the_system_text_is_followed_by_one_blank_line[a system text with no trailing newline still gets one blank line]` | |
| `test_a_methodology_body_keeps_its_own_headings_and_interior_blank_lines:719` | carried | `B::test_a_methodology_body_keeps_its_own_headings_and_interior_blank_lines` | |
| `test_the_process_safety_block_names_every_forbidden_kill_and_the_safe_alternatives:737` | reshaped | `B::test_the_process_safety_block_names_every_forbidden_kill_and_the_safe_alternatives` (9 rows) and `B::test_the_process_safety_block_starts_with_its_heading_and_has_no_edge_newlines` | Finding 12 |
| `test_the_process_safety_block_cannot_be_mistaken_for_brief_structure:756` | carried | `B::test_the_process_safety_block_cannot_be_mistaken_for_brief_structure` (5 rows) and `B::test_no_line_of_the_process_safety_block_is_a_phase_or_role_header` | |
| `test_every_shipped_role_brief_carries_the_process_safety_block_once[8]:770` | reshaped | `B::test_a_brief_carries_the_process_safety_block_once_in_its_place` (3 rows) and `S::test_a_shipped_role_text_cannot_break_the_brief_structure` (8 rows) | the rule over hand-built bundles, one of which mentions its methodology heading inline; the facts of the shipped text that make it hold for real bundles |
| `test_the_process_safety_block_sits_between_system_and_methodology:791` | carried | `B::test_the_process_safety_block_sits_between_system_and_methodology` | |
| `test_the_process_safety_block_is_present_without_methodology_contract_or_feedback:811` | carried | `B::test_the_process_safety_block_is_present_without_methodology_contract_or_feedback` | |
| `test_an_empty_system_text_brief_starts_with_the_process_safety_block[2]:824` | carried | `B::test_an_empty_system_text_brief_starts_with_the_process_safety_block` (2 rows) | |
| `test_the_coder_brief_states_the_trailer_rule_beside_the_hash_it_must_use:846` | reshaped | `S::test_the_coder_text_states_the_trailer_rule` (3 rows) and `B::test_the_plan_hash_section_survives_composition` | a test of `adapters/` may not import `application/logic/` |
| `test_the_coder_brief_states_the_resume_rule_and_who_commits_the_documents:855` | reshaped | `S::test_the_coder_text_states_the_resume_rule_and_who_commits_the_documents` (8 rows) | the shipped system text, which is the brief's first part verbatim |
| `test_the_contract_states_the_absolute_path_and_embeds_the_real_schema:883` | reshaped | `B::test_the_contract_states_the_absolute_path_and_embeds_the_real_schema` and `B::test_the_contract_is_the_exact_text` | `StandInResult` is a plain class with `model_json_schema` |
| `test_the_spec_authors_contract_names_its_path_and_embeds_the_real_schema:898` | carried | `B::test_the_spec_authors_contract_names_its_path_and_embeds_the_real_schema` | `SpecResult` from `domain/results.py` |
| `test_every_shipped_result_model_embeds_its_own_schema_in_the_contract[7]:913` | carried | `B::test_every_shipped_result_model_embeds_its_own_schema_in_the_contract` (7 rows) and `B::test_the_rows_cover_every_shipped_result_model` | |
| `test_the_contract_says_write_valid_json_and_stay_out_of_the_worktree:925` | carried | `B::test_the_contract_says_write_valid_json_and_stay_out_of_the_worktree` | |
| `test_the_contract_lands_after_the_rendered_prompt:938` | carried | `B::test_the_contract_lands_after_the_rendered_prompt` | |
| `test_a_phase_with_no_result_gets_no_contract_section:949` | carried | `B::test_a_phase_with_no_result_gets_no_contract_section` | |
| `test_a_result_path_given_as_a_string_is_accepted_and_rendered:956` | carried | `B::test_a_result_path_given_as_a_string_is_accepted_and_rendered` | |
| `test_a_schema_with_non_ascii_prose_is_embedded_unescaped:967` | reshaped | `B::test_a_schema_with_non_ascii_prose_is_embedded_unescaped` | `UnicodeResult` is a plain class |
| `test_a_result_path_without_a_model_is_refused:983` | carried | `B::test_half_a_contract_or_a_relative_path_is_refused[a result path without a model is refused]` | the whole reason |
| `test_a_result_model_without_a_path_is_refused:994` | carried | `B::test_half_a_contract_or_a_relative_path_is_refused[a result model without a path is refused]` | |
| `test_a_relative_result_path_is_refused:1002` | carried | `B::test_half_a_contract_or_a_relative_path_is_refused[a relative result path is refused]` | |
| `test_composing_a_contract_creates_no_file:1015` | left | — | Finding 7 |
| `test_feedback_is_the_last_section_and_comes_after_the_contract:1029` | carried | `B::test_feedback_is_the_last_section_and_comes_after_the_contract` | |
| `test_without_feedback_the_heading_is_absent:1042` | carried | `B::test_without_feedback_the_heading_is_absent` | |
| `test_the_brief_without_feedback_is_a_prefix_of_the_brief_with_it:1053` | carried | `B::test_the_brief_without_feedback_is_a_prefix_of_the_brief_with_it` | |
| `test_blank_feedback_produces_no_feedback_section[4]:1069` | carried | `B::test_blank_feedback_produces_no_feedback_section` (4 rows) | the brief equals the brief without feedback, so the heading is absent |
| `test_feedback_that_already_ends_in_newlines_does_not_accumulate_blank_lines:1076` | carried | `B::test_feedback_that_already_ends_in_newlines_does_not_accumulate_blank_lines` | |
| `test_feedback_still_appends_after_the_process_safety_block:1087` | reshaped | `B::test_feedback_still_appends_after_the_process_safety_block`, `LD::test_append_feedback_follows_the_process_safety_block` | the `compose_brief` half, and the `_append_feedback` half (Finding 5) |
| `test_input_names_are_exactly_the_resolver_table:1104` | reshaped | `L::test_input_names_are_exactly_the_thirteen_names_of_the_table` | compared with the thirteen names, not `_TABLE` |
| `test_prompt_reads_phases_through_a_protocol_not_the_yaml_type:1110` | reshaped | `L::test_render_prompt_reads_an_agent_phase_and_a_namespace_alike` | the signature introspection is not carried: it tests an annotation, not a behaviour |
| `test_feedback_renders_each_item_and_nothing_when_empty:1126` | reshaped | `L::test_feedback_renders_each_item_and_nothing_when_empty` (5 rows) | one row per context: `[]`, `{}`, `None`, one item, two items (Finding 12) |
| `test_feedback_renders_under_its_own_section_heading_and_omits_the_for_key:1158` | carried | `L::test_feedback_renders_each_item_and_nothing_when_empty[one item renders under the title without its for key]` and `L::test_the_feedback_title_is_feedback_from_review` | |
| `test_feedback_keeps_a_multi_line_detail_verbatim:1172` | carried | `L::test_feedback_keeps_a_multi_line_detail_verbatim` | |
| `test_an_omitted_feedback_section_leaves_its_neighbours_untouched:1185` | carried | `L::test_an_omitted_feedback_section_leaves_its_neighbours_untouched` | |
| `test_a_feedback_item_without_from_or_detail_is_refused[3]:1202` | carried | `L::test_a_feedback_item_without_from_or_detail_is_refused` (3 rows) | the whole reason |
| `test_feedback_is_not_a_producer_input_and_prompt_imports_no_pygents:1212` | reshaped | `L::test_feedback_is_an_input_name_but_not_a_producer_input` | the import half is held by `xarch check --strict` (Finding 8) |
| `test_the_real_review_brief_carries_the_hash_docs_commit_recorded:1223` | moved | `tests/modules/workflow/application/services/test_task_declared.py::test_the_real_review_brief_carries_the_hash_docs_commit_recorded` | `TASK` is `DeclaredWorkflowsService.task()` over fakes (Finding 6) |

## New tests that carry no `am` row

- `D::test_rendered_prompt_inputs_are_the_section_names_in_order`, `D::test_a_rendered_prompt_without_sections_has_no_inputs`,
  `D::test_the_repo_document_names_and_line_limit`.
- `L::test_a_real_result_model_in_the_context_is_inlined_as_its_json_dump`: an `ExploreResult` renders its
  `model_dump(mode="json")`, the `model_dump` path on a real `pydantic` value.
- `L::test_repo_docs_without_repo_documents_in_the_context_names_the_key` (2 rows),
  `L::test_a_context_that_cannot_supply_a_declared_input_is_refused[an empty context says it has nothing]`.
- `W::test_expand_writes[every stem placeholder is filled, a template without a placeholder is kept as it is]`,
  `W::test_expand_writes_refuses[unknown placeholders are named once each sorted]`.
- `A::test_a_folder_named_like_a_document_is_absent`, `A::test_a_document_is_read_whole_with_its_line_endings`.
- `P::test_the_fake` (6 rows): no use case calls `RepoDocReader` yet, so this is the port's whole integration proof.
- `S::test_the_roles_a_card_dispatches_are_shipped` (`am`'s module-level assert at `:731`).
