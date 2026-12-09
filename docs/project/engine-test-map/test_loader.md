# Test map: `am` `tests/roles/test_loader.py`

Source: `am` at `74cc2a0`, `tests/roles/test_loader.py`, which tests `src/agent_manager/roles/loader.py` and the bundle
files under `src/agent_manager/roles/bundles/`. Card `364e862b`.

## Findings

1. **27 data files, not 29, and no line changed.** `find -type f` under `am`'s `roles/bundles/` counts 27 (the design
   says 29). None of them contains `am`, `brd`, `AM_`, `am-key`, `agent-manager` or `agent_manager` as a word, so the
   copy of those 27 under `unlit/modules/workflow/adapters/bundles/` is byte-identical: this map lists zero changed
   lines. `unlit` adds three files that are not copies, the `fixer` bundle (`fixer/system.md`, `fixer/policy.toml`,
   `fixer/VENDORED.lock`), so the folder holds 30. The three
   methodology files are hash-locked in their `VENDORED.lock`, so an edit would make `load` raise the drift error.
   None, by design (see milestone-wide finding 1).
2. **The entry points are renamed**, because a file of `adapters/` holds classes, never a public top-level function
   (guard `holds`): `bundles_dir()` → `PackagedRoleFiles.BUNDLES`, `list_roles(root)` →
   `PackagedRoleFiles(files, root).names()`, `load_role(name, root=)` → `PackagedRoleFiles(files, root).load(name)`.
   None, by design.
3. **The port's test proves the fake, not the adapter.** Its integration-tier test
   (`tests/modules/workflow/application/ports/test_role_files.py`) proves that `FakeRoleFiles` answers as the port
   promises; the adapter's behaviour is proved by `A` below. `RoleFiles` has its first user,
   `DeclaredWorkflowsService.check`, whose tests read the roles through `FakeRoleFiles`. Closed by card `6eaf7a21`.
4. **Packaging and byte identity are proved by a command, not a test**: `uv build --wheel` lists the 30 files under
   `unlit/modules/workflow/adapters/bundles/`, and `diff -r` against `am`'s `roles/bundles/` reports only the folder
   `fixer`, which `unlit` adds (Finding 1). Building a
   wheel is no tier's subject, and no test may read the `am` checkout. `A::test_the_packaged_bundles_are_the_thirty_shipped_files`
   pins the file list inside the repository. None, by design.
5. **Callers left for other cards**: `am:prompt.py`, `am:dispatch.py`, `am:workflow/phases.py:103` and their tests
   (`am:tests/test_prompt.py`, `am:tests/roles/test_{critic,document,one_shot,reviewer}_briefs.py`,
   `am:tests/harness/test_claude.py:59`) use the loader but are not this card's; they are not rows of this map.
   `harness/claude.py` came over in milestone 3; `dispatch.py` reads the role files through `RoleFiles` in
   `AgentRunnerService`, and `workflow/phases.py`'s loading is `DeclaredWorkflowsService.check`. Closed by card
   `d0d50a8e`, with card `6eaf7a21`.
6. **A missing file's `RoleBundleError` has no `__cause__`.** `unlit.infra.files.LocalFiles.read_text` turns
   `FileNotFoundError` into `None`, so `file is missing` is raised without the original exception chained; in `am` it
   was chained. Reason, role and path are unchanged; no `am` test looked at the cause. None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `RoleBundleError` | `unlit/modules/workflow/domain/errors.py` |
| `HARNESS_KEY`, `Policy`, `VendoredFile`, `VendorLock`, `RoleBundle`, `_Model` | `unlit/modules/workflow/domain/roles.py` |
| the checks of `load_role`, `_read_system`, `_read_policy`, `_read_methodology`, `_resolve_methodology`, `_reject_orphan_files` that need no file system | `unlit/modules/workflow/domain/roles.py`: `RoleBundle.check_name`, `RoleBundle.check_system`, `Policy.parse`, `VendorLock.parse`, `VendoredFile.check_unique`, `VendoredFile.check_filename`, `VendoredFile.check_digest`, `VendorLock.check_no_orphans` |
| `bundles_dir`, `list_roles`, `load_role`, `_read_text`, `_load_toml`, and the reading half of the rest | `unlit/modules/workflow/adapters/packaged_role_files.py` (`PackagedRoleFiles`), behind `unlit/modules/workflow/application/ports/role_files.py` (`RoleFiles`) |
| `roles/bundles/` (27 files) | `unlit/modules/workflow/adapters/bundles/` |

## Tests

`D` is `tests/modules/workflow/domain/test_roles.py`; `A` is `tests/modules/workflow/adapters/test_packaged_role_files.py`.
No row is `left`: every `am` test has a proof.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_loading_a_bundle_returns_its_name_and_verbatim_system_text:77` | carried | `A::test_loading_a_bundle_returns_its_name_and_verbatim_system_text` | |
| `test_loading_a_bundle_exposes_every_policy_field:88` | carried | `A::test_loading_a_bundle_exposes_every_policy_field` and `D::test_a_policy_keeps_every_field` | |
| `test_required_capabilities_defaults_to_empty:110` | reshaped | `D::test_a_policy_without_required_capabilities_has_none` | built from a mapping, no file |
| `test_methodology_documents_are_keyed_by_filename_with_exact_text:125` | carried | `A::test_methodology_documents_are_keyed_by_filename_with_exact_text` | |
| `test_two_loads_of_the_same_role_are_equal:144` | carried | `A::test_two_loads_of_the_same_role_are_equal` | |
| `test_a_loaded_bundle_is_immutable:152` | reshaped | `D::test_a_loaded_bundle_is_immutable` | in the domain test: `adapters/` and its tests may not import `pydantic` |
| `test_list_roles_returns_sorted_directory_names:160` | reshaped | `A::test_names_are_the_sorted_folder_names` | `list_roles` is `names()` (Finding 2) |
| `test_list_roles_ignores_private_and_dotted_directories:168` | reshaped | `A::test_names_leave_out_private_and_dotted_folders_and_files` | |
| `test_bundles_dir_points_inside_the_installed_package:177` | reshaped | `A::test_the_packaged_bundles_sit_beside_the_adapter` | the parent is `adapters`, not `roles`; also loads `coder` without a root |
| `test_unknown_role_raises_naming_the_role:184` | carried | `A::test_an_unknown_role_raises_naming_the_role` | the path is asserted too |
| `test_a_file_where_a_bundle_should_be_is_an_unknown_role:195` | carried | `A::test_a_file_where_a_bundle_should_be_is_an_unknown_role` | |
| `test_a_role_name_that_is_a_path_fragment_is_rejected:205` | reshaped | `A::test_a_role_name_that_is_a_path_fragment_is_rejected[the parent folder is refused by name, the root itself is refused by name, a bundle above the root is refused by name, a nested path is refused by name, an empty name is refused by name]` and `D::test_check_name` (5 rows) | |
| `test_an_unreadable_bundle_file_raises_the_loader_error:224` | carried | `A::test_an_unreadable_bundle_file_raises` | the cause is asserted to be an `OSError` |
| `test_list_roles_of_a_directory_that_does_not_exist_is_empty:236` | reshaped | `A::test_names_of_a_folder_that_does_not_exist_are_empty` | |
| `test_a_missing_bundle_file_raises_naming_it:248` | reshaped | `A::test_a_missing_bundle_file_raises_naming_it[a missing system file is named, a missing policy file is named, a missing lock file is named]` | the whole reason, not a substring; no cause (Finding 6) |
| `test_an_empty_system_file_raises:259` | reshaped | `A::test_an_empty_system_file_raises[an empty system file raises, a blank system file raises]` and `D::test_check_system` (2 rows) | |
| `test_a_non_utf8_system_file_raises_the_loader_error:269` | carried | `A::test_a_non_utf8_system_file_raises` | |
| `test_malformed_policy_toml_raises_with_the_path:280` | carried | `A::test_malformed_policy_toml_raises_with_the_path` | |
| `test_policy_schema_violations_raise:321` | reshaped | `D::test_policy_parse` (the nine `am` rows, plus `a boolean max_attempts is refused` and `a blank required capability is refused`) and `A::test_a_policy_that_breaks_the_schema_raises_from_its_file` | the rows are mappings in the domain test; one row end to end through the adapter |
| `test_malformed_lock_toml_raises_with_the_path:331` | carried | `A::test_malformed_lock_toml_raises_with_the_path` | |
| `test_lock_schema_violations_raise:362` | reshaped | `D::test_vendor_lock_parse` (the six `am` rows) and `A::test_a_lock_that_breaks_the_schema_raises_from_its_file` | one row end to end through the adapter |
| `test_a_lock_entry_without_a_file_raises:372` | carried | `A::test_a_lock_entry_without_a_file_raises` | |
| `test_a_methodology_file_without_a_lock_entry_raises:382` | carried | `A::test_a_methodology_file_without_a_lock_entry_raises` and `D::test_methodology_names_with_no_lock_entry_are_orphans` | |
| `test_a_tampered_vendored_file_raises_the_drift_error:392` | carried | `A::test_a_tampered_vendored_file_raises_the_drift_error` and `D::test_a_file_whose_bytes_differ_from_the_lock_has_drifted` | the domain test pins the whole reason |
| `test_duplicate_lock_entries_raise:408` | carried | `A::test_duplicate_lock_entries_raise` and `D::test_a_name_already_seen_in_the_lock_is_a_duplicate` | |
| `test_a_lock_entry_pointing_outside_the_bundle_is_rejected:426` | reshaped | `A::test_a_lock_entry_pointing_outside_the_bundle_is_rejected[an entry that climbs out is refused, a nested entry is refused, the parent folder as an entry is refused]` and `D::test_check_filename` (3 rows) | |
| `test_a_symlinked_methodology_file_is_rejected:435` | carried | `A::test_a_symlinked_methodology_file_is_rejected` | |
| `test_list_roles_returns_exactly_the_eight_shipped_roles:479` | reshaped | `A::test_the_names_are_exactly_the_nine_shipped_roles` | |
| `test_every_shipped_bundle_loads:485` | reshaped | `A::test_every_shipped_bundle_loads` (9 rows, `<role> loads`) | |
| `test_every_shipped_bundle_pins_its_claude_model:495` | reshaped | `A::test_every_shipped_bundle_pins_its_claude_model` (9 rows, `<role> pins <model>`) | |
| `test_shipped_vendored_files_match_their_recorded_hashes:500` | reshaped | `A::test_shipped_vendored_files_match_their_recorded_hashes` (9 rows, `<role> matches its lock`) | one comparison of two mappings instead of a loop of asserts |
| `test_shipped_lock_and_methodology_directory_agree:513` | reshaped | `A::test_shipped_lock_and_methodology_folder_agree` (9 rows, `<role> lock and folder agree`) | |
| `test_writing_plans_and_tdd_reach_the_roles_that_need_them:522` | carried | `A::test_writing_plans_and_tdd_reach_the_roles_that_need_them` | |
| `test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names:530` | reshaped | `A::test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names` (9 rows, `<role> vendors only what its prompt names`) | |
| `test_the_resolver_policy_allows_editing_and_retries_once_on_opus:540` | carried | `A::test_the_resolver_policy_allows_editing_and_retries_once_on_opus` | |
| `test_the_resolver_vendors_no_methodology:549` | carried | `A::test_the_resolver_vendors_no_methodology` | |
| `test_the_resolver_prompt_states_the_merge_rules:572` | reshaped | `A::test_the_resolver_prompt_states_the_merge_rules` (10 rows, `the prompt ...`) | the `am` comment becomes the row ids |

## New tests, no `am` row

| `unlit` test | what it pins |
|---|---|
| `D::test_a_plain_role_name_passes`, `D::test_a_non_blank_system_text_comes_back_as_it_is`, `D::test_a_plain_filename_passes`, `D::test_a_name_not_seen_in_the_lock_is_unique`, `D::test_a_file_whose_bytes_match_the_lock_passes`, `D::test_no_orphans_passes`, `D::test_an_empty_list_is_a_valid_lock` | each domain check lets a good input through |
| `A::test_a_crlf_methodology_file_is_hashed_as_its_bytes_and_read_with_newlines_translated` | the digest is over the raw bytes, the text keeps Python's newline translation |
| `A::test_the_first_failing_lock_entry_wins_over_a_later_duplicate` | the order of the per-entry checks |
| `A::test_a_symlink_that_stays_inside_methodology_loads` | the escape check compares real paths, it does not refuse every symlink |
| `A::test_a_bundle_without_a_methodology_folder_loads_with_no_methodology` | no orphan check without the folder |
| `A::test_the_packaged_bundles_are_the_thirty_shipped_files` | no file lost in the copy |
| `tests/modules/workflow/domain/test_errors.py::test_a_role_bundle_error_names_the_role_the_reason_and_the_path` | the error's message shape |
| `tests/modules/workflow/application/ports/test_role_files.py::test_the_fake`, `::test_the_fake_refuses` | the fake answers as the port promises (Finding 3) |
