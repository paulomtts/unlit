# Test map: `am` `tests/roles/test_critic_briefs.py`

Source: `am` at `74cc2a0`, `tests/roles/test_critic_briefs.py`, which tests the shipped `spec_critic` and `plan_critic`
bundles (`src/agent_manager/roles/bundles/`) as golden briefs: what each critic judges, the validated marker it leaves
alone, its read-only policy, and that no generic `critic` bundle is left. Card `999747c8`.

## Findings

1. **No needle names a tool.** Nothing in this file expects `unlit`: no needle contains `am`, `brd`, `AM_`, `am-key` or
   `agent-manager`, and the bundles name no tool (`test_loader.md` Finding 1). None, by design: the bundles are
   unchanged.
2. **The validated marker is a literal.** `am` imports `VALIDATED_MARKER` from `am:steps/plan_check.py:21`, which comes
   over with milestone 4 (the plan check step). `C` holds `"<!-- task-pipeline: validated -->"` as a module constant:
   `plan_check` came over as `application/logic/plan_check.py`, but `C` is a unit test of `adapters/`, which may not
   import `application/logic/`, so it keeps the literal, and
   `tests/modules/workflow/application/logic/test_plan_check.py::test_the_marker_is_the_exact_literal_validate_writes`
   pins the same literal where it is defined. None, by design.
3. **The critics' read-only policy is an open point, pinned, not resolved.** The briefs say "fold every CONFIRMED fix"
   into the file, yet the policy grants no `Edit` or `Write`. `am` pinned the policy as the deleted generic critic's;
   `unlit` never had that bundle, so the test is named for what it proves (`test_a_critic_may_only_read`). Milestone
   1, the maintainer's call.
4. **The policy test overlaps** `A::test_every_shipped_bundle_pins_its_claude_model`, which pins only the model. This one
   also pins the tools, the attempts, the capabilities and the empty methodology, so it is carried, not left.
   None, by design.

## Tests

`C` is `tests/modules/workflow/adapters/test_critic_briefs.py`; `A` is
`tests/modules/workflow/adapters/test_packaged_role_files.py`. No row is `left`: every `am` test has a proof.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_critic_brief:39` | reshaped | `C::test_a_critic_brief_names_what_it_judges` (17 rows, `the <role> brief names '<needle>'`) | the needle loop is a column: one row per `(role, needle)`, 6 + 3 for `spec_critic`, 5 + 3 for `plan_critic` |
| `test_plan_critic_leaves_the_validated_marker_to_mark_validated:45` | reshaped | `C::test_the_plan_critic_leaves_the_validated_marker_to_the_engine` | the marker is a literal (Finding 2); `mark_validated` is not in `unlit` yet, so the name says the engine |
| `test_critic_system_text_cannot_be_mistaken_for_brief_structure:54` | reshaped | `C::test_a_critic_system_text_cannot_be_mistaken_for_brief_structure` (2 rows, `the <role> system text has no result contract or phase header`) | the system text opens every brief, and these literals are how a brief's own result contract and phase header are found |
| `test_critic_brief_has_no_unrendered_task_js_interpolation:67` | reshaped | `C::test_a_critic_brief_has_no_unrendered_interpolation` (2 rows, `the <role> brief has no unrendered interpolation`) | |
| `test_critic_policy_is_the_generic_critic_policy_unchanged:72` | reshaped | `C::test_a_critic_may_only_read` (2 rows, `the <role> may only read, once, on sonnet`) | renamed: `unlit` never had a generic critic (Findings 3, 4) |
| `test_the_generic_critic_is_gone:84` | reshaped | `C::test_there_is_no_generic_critic` | the role is asserted too, beside the reason |
