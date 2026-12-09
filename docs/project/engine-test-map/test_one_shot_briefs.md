# Test map: `am` `tests/roles/test_one_shot_briefs.py`

Source: `am` at `74cc2a0`, `tests/roles/test_one_shot_briefs.py`, which tests the shipped `coder` and `resolver`
bundles (`src/agent_manager/roles/bundles/`) as golden briefs: both carry the one-shot rule (run every command in the
foreground, never background one and wait for a notification), as one list item in the right place. Card `999747c8`.

## Findings

1. **No needle names a tool.** Nothing in this file expects `unlit`: no needle contains `am`, `brd`, `AM_`, `am-key` or
   `agent-manager`, and the bundles name no tool (`test_loader.md` Finding 1). None, by design: the bundles are
   unchanged.
2. **A split and a dropped duplicate.** `am`'s `test_one_shot_rule_sits_in_the_opening_list` branched on the role, so it
   is two tests, one per role. `am`'s `test_one_shot_rule_is_harness_neutral` also repeated, per role, the assertion of
   `test_one_shot_rule_is_in_the_brief`; that half is already proved by `O::test_the_one_shot_rule_is_in_the_brief` and
   is not duplicated. The other half (the rule names no harness tool) needs no role, so its rows are the tool names.
   None, by design.
3. **The helpers are public.** `am`'s `_normalised` and `_rule_span` are the module-level `normalised` and `rule_span`
   of `O`, with `rule_span`'s assertion messages unchanged. None, by design.

## Tests

`O` is `tests/modules/workflow/adapters/test_one_shot_briefs.py`. No row is `left`: every `am` test has a proof.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_one_shot_rule_constant_is_ascii:46` | carried | `O::test_the_one_shot_rule_is_ascii` | |
| `test_one_shot_rule_is_in_the_brief:51` | reshaped | `O::test_the_one_shot_rule_is_in_the_brief` (3 rows, `the <role> brief carries the one-shot rule`) | |
| `test_one_shot_rule_names_the_forbidden_pattern_and_its_cost:56` | reshaped | `O::test_the_one_shot_rule_names_the_forbidden_pattern_and_its_cost` (18 rows, `the <role> brief says '<phrase>'`) | the phrase loop is a column: 3 roles (`unlit` adds `fixer`) × 6 phrases |
| `test_one_shot_rule_is_harness_neutral:70` | reshaped | `O::test_the_one_shot_rule_names_no_harness_tool` (3 rows, `the rule does not name <name>`) | a role's text is the same whatever harness runs it; the per-role half is a duplicate (Finding 2) |
| `test_one_shot_rule_sits_in_the_opening_list:79` | reshaped | `O::test_the_coders_one_shot_rule_follows_its_list_and_precedes_the_plan_hash_section` and `O::test_the_resolvers_one_shot_rule_is_its_last_bullet` | split on the role (Finding 2) |
| `test_one_shot_rule_is_one_unbroken_list_item:91` | reshaped | `O::test_the_one_shot_rule_is_one_unbroken_list_item` (3 rows, `the <role> rule is one unbroken list item`) | the per-line loop is one `all(...)`; the failing line is not named |

## New tests, no `am` row

`unlit` ships a third role with the one-shot rule, `fixer`, which `am` does not have; each table above has a row for it.

| `unlit` test | what it pins |
|---|---|
| `O::test_the_fixers_one_shot_rule_closes_its_list` | the fixer's rule follows its list's last item and is its last bullet |
