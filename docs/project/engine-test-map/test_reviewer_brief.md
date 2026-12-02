# Test map: `am` `tests/roles/test_reviewer_brief.py`

Source: `am` at `74cc2a0`, `tests/roles/test_reviewer_brief.py`, which tests the shipped `reviewer` bundle
(`src/agent_manager/roles/bundles/`) as a golden brief, what it runs, what it reports and its policy, and one sentence
of the `coder` bundle (never edit the plan file). Card `999747c8`.

## Findings

1. **No needle names a tool.** Nothing in this file expects `unlit`: no needle contains `am`, `brd`, `AM_`, `am-key` or
   `agent-manager`, and the bundles name no tool (`test_loader.md` Finding 1). None, by design: the bundles are
   unchanged.
2. **A renamed test.** `am`'s `test_reviewer_brief_uses_agent_managers_inputs_and_result_fields` names the tool; it is
   `test_the_reviewer_brief_uses_the_engines_inputs_and_result_fields`. None, by design.
3. **The policy test overlaps** `A::test_every_shipped_bundle_pins_its_claude_model`, which pins only the model. This one
   also pins the tools, the attempts and the capabilities, so it is carried, not left. None, by design.
4. **Needle loops are list comprehensions that must be empty** (`CONTRACT`, `THREE_COMMANDS`, `INPUTS`, `LEFTOVERS`), so a
   failure lists every needle that drifted, not only the first. None, by design.

## Tests

`R` is `tests/modules/workflow/adapters/test_reviewer_brief.py`; `A` is
`tests/modules/workflow/adapters/test_packaged_role_files.py`. No row is `left`: every `am` test has a proof.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_reviewer_brief_carries_the_task_js_contract:12` | reshaped | `R::test_the_reviewer_brief_carries_the_review_contract` | the nine needles are `CONTRACT` (Finding 4) |
| `test_reviewer_brief_uses_agent_managers_inputs_and_result_fields:48` | reshaped | `R::test_the_reviewer_brief_uses_the_engines_inputs_and_result_fields` | renamed (Finding 2); needles in `INPUTS` and `LEFTOVERS` (Finding 4) |
| `test_reviewer_system_text_cannot_be_mistaken_for_brief_structure:76` | carried | `R::test_the_reviewer_system_text_cannot_be_mistaken_for_brief_structure` | the system text opens every review brief, and these literals are how a brief's own result contract and phase header are found |
| `test_reviewer_policy_adds_edit_and_write_and_changes_nothing_else:89` | carried | `R::test_the_reviewer_policy_adds_edit_and_write_and_changes_nothing_else` | Finding 3 |
| `test_reviewer_is_never_told_to_hash_the_live_plan_file:97` | carried | `R::test_the_reviewer_is_never_told_to_hash_the_live_plan_file` | |
| `test_coder_is_told_never_to_edit_the_plan_file:101` | carried | `R::test_the_coder_is_told_never_to_edit_the_plan_file` | |
