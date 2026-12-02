# Test map: `am` `tests/roles/test_document_briefs.py`

Source: `am` at `74cc2a0`, `tests/roles/test_document_briefs.py`, which tests the shipped `spec_author`, `planner`,
`spec_critic` and `plan_critic` bundles (`src/agent_manager/roles/bundles/`) as golden briefs: the roles that write or
edit the spec and the plan say they never run `git commit`, because the workflow's `docs_commit` step commits both.
Card `999747c8`.

## Findings

1. **No needle names a tool.** Nothing in this file expects `unlit`: no needle contains `am`, `brd`, `AM_`, `am-key` or
   `agent-manager`, and the bundles name no tool (`test_loader.md` Finding 1). None, by design: the bundles are
   unchanged.

## Tests

`D` is `tests/modules/workflow/adapters/test_document_briefs.py`. No row is `left`: every `am` test has a proof.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_document_roles_do_not_commit:41` | reshaped | `D::test_a_document_role_says_it_never_commits` (16 rows, `the <role> brief says '<needle>'`) | the needle loop is a column: 4 roles × 4 needles |
| `test_planner_keeps_the_commit_step_it_writes_for_the_engineer:47` | carried | `D::test_the_planner_keeps_the_commit_step_it_writes_for_the_engineer` | `planner/system.md` wraps the bullet as "a commit at the" / "end of each task", so the needle stops before the line break |
| `test_spec_author_leaves_the_commit_steps_to_the_engineer:55` | carried | `D::test_the_spec_author_leaves_the_commit_steps_to_the_engineer` | |
| `test_critic_do_not_commit_paragraph_is_one_line:61` | reshaped | `D::test_a_critic_says_it_never_commits_in_one_line` (2 rows, `the <role> says it never commits in one line`) | |
