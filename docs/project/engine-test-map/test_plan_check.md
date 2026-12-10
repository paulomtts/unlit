# Test map: `am` `tests/steps/test_plan_check.py`

Source: `am` at `74cc2a0`, `tests/steps/test_plan_check.py`, which tests `src/agent_manager/steps/plan_check.py`. Card
`b0619ec5`.

## Findings

1. **On disk.** `PlanCheckService` runs over the real files of a wired program in the sandbox since card `9cfa27b6`;
   `DiskFiles` keeps its own tests on real files under `tmp_path` (`tests/modules/workflow/adapters/test_disk_files.py`).
   Closed by card `9cfa27b6`.
2. **The port replaces the callables.** `am`'s `list=` and `read=` parameters and its `list_dir` and `read_file`
   defaults are replaced by the `Files` port; `am`'s `test_an_unreadable_plan_is_found_but_not_validated_and_says_why`
   and `test_the_gate_is_closed_for_an_unreadable_plan` injected `read=`, and their reshaped tests give the plan mode `000`,
   so the real read refuses it. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `VALIDATED_MARKER`, `matches_card`, `pick_plan`, `has_validated_plan` | `unlit/modules/workflow/application/logic/plan_check.py` |
| `_MD`, `_SHORT_ID` | private constants of `application/logic/plan_check.py` |
| `_card_short_id` | `card_short_id` in `application/logic/plan_check.py`, public so its tests need no private name |
| `_plans_dir` | `plans_directory` in `application/logic/plan_check.py` |
| `_resolved_plan_path` | `resolved_plan_path` in `application/logic/plan_check.py` |
| the append decision of `mark_validated` | `marker_suffix` in `application/logic/plan_check.py` |
| `DirLister`, `FileReader`, `list_dir`, `read_file` | the port `Files` (`unlit/modules/workflow/application/ports/files.py`) and its adapter `DiskFiles` (`unlit/modules/workflow/adapters/disk_files.py`), over `LocalFiles.folder_entries`, `LocalFiles.read_text` and `LocalFiles.append_bytes` in `unlit/infra/files.py` |
| `find_validated_plan`, `mark_validated` | `PlanCheckService(files).find_validated_plan` and `.mark_validated` in `unlit/modules/workflow/application/services/plan_check_service.py`; the `list=` and `read=` parameters are gone (Finding 2) |
| `dag.short_id` | `unlit/kernel/logic/short_id.py`, moved from `runs`, which needs it too |
| `tests/steps/test_plan_check.py`: `CARD_UUID` | `CARD_UUID` in `U` and in `S` |
| `tests/steps/test_plan_check.py`: `_plans`, `_plan_file` | `plans(...)` in `S`, the real files of a wired program with `<REPO>/.claude/plans` on disk; `service(...)` in `S` with the one plan on disk |

## Tests

Abbreviations: `U` is `tests/modules/workflow/application/logic/test_plan_check.py`; `S` is
`tests/modules/workflow/application/services/test_plan_check_service.py`; `P` is
`tests/modules/workflow/application/ports/test_files.py`; `D` is `tests/modules/workflow/adapters/test_disk_files.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_marker_is_the_exact_literal_validate_writes:18` | moved | `U::test_the_marker_is_the_exact_literal_validate_writes` |  |
| `test_a_plan_matches_when_the_short_id_is_its_final_segment:22` | moved | `U::test_a_plan_matches_when_the_short_id_is_its_final_segment` |  |
| `test_one_cards_plan_never_answers_for_another:27` | moved | `U::test_one_cards_plan_never_answers_for_another` | adds the bare `deadbeefa32af745.md` |
| `test_only_md_files_match:35` | moved | `U::test_only_md_files_match` |  |
| `test_a_missing_or_non_string_filename_matches_nothing:43` | moved | `U::test_a_missing_or_non_string_filename_matches_nothing` |  |
| `test_the_newest_matching_plan_wins:48` | moved | `U::test_the_newest_matching_plan_wins` |  |
| `test_pick_plan_is_none_when_nothing_matches:65` | moved | `U::test_pick_plan_is_none_when_nothing_matches` |  |
| `test_an_already_short_lowercase_id_passes_straight_through:74` | reshaped | `U::test_an_already_short_lowercase_id_passes_straight_through` | through the public `card_short_id`, not `_card_short_id` |
| `test_a_full_uuid_resolves_through_dag_short_id:78` | reshaped | `U::test_a_full_uuid_resolves_through_short_id` | renamed: `dag` is not a module of `unlit`; through `card_short_id` |
| `test_a_card_mapping_or_object_resolves_via_its_id_field:86` | reshaped | `U::test_a_card_mapping_or_object_resolves_via_its_id_field` | through `card_short_id` |
| `test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing:94` | reshaped | `U::test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | a table through `card_short_id`: one row per bad id, each with an id, the whole message asserted |
| `test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins:110` | reshaped | `U::test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins` | through `plans_directory`, not `_plans_dir` |
| `test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run:116` | reshaped | `U::test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | through `plans_directory`; the whole message asserted |
| `test_a_missing_plans_directory_is_a_normal_answer_not_a_failure:134` | reshaped | `S::test_a_missing_plans_directory_is_a_normal_answer_not_a_failure` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_listable_directory_with_no_matching_plan_finds_nothing:140` | reshaped | `S::test_a_listable_directory_with_no_matching_plan_finds_nothing` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_validated_only_when_the_marker_is_literally_present:146` | reshaped | `S::test_validated_only_when_the_marker_is_literally_present` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_plan_that_merely_discusses_the_marker_still_counts:167` | reshaped | `S::test_a_plan_that_merely_discusses_the_marker_still_counts` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_near_miss_marker_is_not_validated:183` | reshaped | `S::test_a_near_miss_marker_is_not_validated` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_the_newest_plan_on_disk_decides:197` | reshaped | `S::test_the_newest_plan_on_disk_decides` | over the wired program's real files in the sandbox instead of `tmp_path`; the whole result asserted |
| `test_the_card_may_arrive_as_a_uuid_or_a_mapping:210` | reshaped | `S::test_the_card_may_arrive_as_a_uuid_or_a_mapping` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_the_repo_dir_default_finds_the_plans_under_dot_claude:221` | reshaped | `S::test_the_repo_dir_default_finds_the_plans_under_dot_claude` | over the wired program's real files in the sandbox instead of `tmp_path`; the whole result asserted |
| `test_an_unreadable_plan_is_found_but_not_validated_and_says_why:228` | reshaped | `S::test_an_unreadable_plan_is_found_but_not_validated_and_says_why` | the plan's mode `000` stands for the `PermissionError` `am` injected through `read=`, the real refusal's text asserted; the whole result, `error` included, asserted |
| `test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash:245` | reshaped | `S::test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | over the wired program's real files in the sandbox instead of `tmp_path`; the exact `error` text asserted |
| `test_a_directory_named_like_a_plan_is_unreadable_not_a_crash:258` | reshaped | `S::test_a_directory_named_like_a_plan_is_unreadable_not_a_crash` | over the wired program's real files in the sandbox instead of `tmp_path`; the exact `[Errno 21]` text asserted |
| `test_a_plans_dir_that_is_a_file_reports_no_plan:268` | reshaped | `S::test_a_plans_dir_that_is_a_file_reports_no_plan` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_successful_read_carries_no_error_key:276` | reshaped | `S::test_a_successful_read_carries_no_error_key` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_the_gate_wants_both_found_and_validated:281` | reshaped | `S::test_the_gate_wants_both_found_and_validated` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_the_gate_is_closed_for_an_unreadable_plan:298` | reshaped | `S::test_the_gate_is_closed_for_an_unreadable_plan` | the plan's mode `000` stands for the `PermissionError` `am` injected through `read=`, the real refusal's text asserted |
| `test_the_gate_is_closed_for_anything_that_is_not_a_result_dict:308` | moved | `U::test_the_gate_is_closed_for_anything_that_is_not_a_result_dict` | adds an object that is no mapping |
| `test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line:329` | reshaped | `S::test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | over the wired program's real files in the sandbox instead of `tmp_path`; the whole bytes asserted |
| `test_marking_a_plan_twice_leaves_the_bytes_identical:342` | reshaped | `S::test_marking_a_plan_twice_leaves_the_bytes_identical` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_plan_with_no_trailing_newline_gains_one_before_the_marker:356` | reshaped | `S::test_a_plan_with_no_trailing_newline_gains_one_before_the_marker` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_marked_plan_reads_back_as_validated_through_find_validated_plan:368` | reshaped | `S::test_a_marked_plan_reads_back_as_validated_through_find_validated_plan` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_relative_plan_path_is_rooted_at_the_worktree:384` | reshaped | `S::test_a_relative_plan_path_is_rooted_at_the_worktree` | over the wired program's real files in the sandbox instead of `tmp_path`; the decoy's bytes asserted unchanged |
| `test_a_relative_plan_path_without_a_worktree_is_a_caller_bug:405` | reshaped | `S::test_a_relative_plan_path_without_a_worktree_is_a_caller_bug` | over the wired program's real files in the sandbox instead of `tmp_path`; one row per worktree, each with an id; the whole message asserted and nothing read |
| `test_a_missing_plan_file_is_not_swallowed:418` | reshaped | `S::test_a_missing_plan_file_is_not_swallowed` | over the wired program's real files in the sandbox instead of `tmp_path`; the whole message asserted |
| `test_a_plan_whose_prose_mentions_the_marker_is_left_untouched:425` | reshaped | `S::test_a_plan_whose_prose_mentions_the_marker_is_left_untouched` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_an_empty_plan_becomes_exactly_the_marker_line:441` | reshaped | `S::test_an_empty_plan_becomes_exactly_the_marker_line` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched:452` | reshaped | `S::test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | over the wired program's real files in the sandbox instead of `tmp_path`; the whole message asserted |
| `test_an_absolute_plan_path_ignores_the_worktree:466` | reshaped | `S::test_an_absolute_plan_path_ignores_the_worktree` | over the wired program's real files in the sandbox instead of `tmp_path` |
| `test_an_empty_plan_path_is_a_caller_bug:482` | reshaped | `S::test_an_empty_plan_path_is_a_caller_bug` | over the wired program's real files in the sandbox instead of `tmp_path`; one row per plan path, each with an id; nothing written |

## Added

- `U::test_the_plan_path_is_absolute_as_given_or_rooted_at_the_worktree`: `resolved_plan_path` as a table; an absolute
  path ignores the worktree, a relative one is rooted at it, and both are stripped first.
- `U::test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line`: `marker_suffix` for an
  empty plan, a plan with and without a trailing newline, and a plan whose prose quotes the marker.
- `S::test_a_bad_card_id_or_no_folder_raises_before_any_folder_is_listed`: the `ValueError` is raised while the plans
  folder refuses listing (a listing first would answer no plan instead), and nothing is written.
- `S::test_a_plan_gone_between_the_listing_and_the_read_is_unreadable_not_a_crash`: a plan listed and gone before the
  read (a dangling link on disk) is found, not validated, and its `error` says `[Errno 2]`.
- `S::test_a_plans_dir_with_a_trailing_slash_gives_a_path_with_one_slash`: the `path` is `os.path.join`'s.
- `S::test_a_plans_folder_that_refuses_listing_reports_no_plan`: a plans folder of mode `000` reads as no plan.
- `S::test_marking_a_folder_raises_and_writes_nothing`: `IsADirectoryError` reaches the caller.
- `S::test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line`: the plan's `\r\n` bytes are kept
  and the marker line ends with `\n`.
- `P::test_the_fake_answers`, `P::test_the_fake_refuses`, `P::test_the_fake_appends`: the fake's answers and error
  texts, pinned equal to the real file system's.
- `D::test_the_names_in_a_folder_are_listed`, `D::test_listing_a_missing_folder_or_a_file_raises`,
  `D::test_a_file_is_read_as_utf8`, `D::test_a_windows_or_old_mac_line_ending_is_read_as_a_newline`,
  `D::test_reading_raises_what_the_file_system_says`, `D::test_appending_keeps_every_byte_already_there`,
  `D::test_appending_to_a_missing_file_creates_it`: `DiskFiles` on real files.
