from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.domain.roles import RoleBundle

CONTRACT = (
    "git status --porcelain",
    "git rev-list --count",
    'grep -c "^Plan-Hash: $PLAN_HASH"',
    "Co-Authored-By:",
    "Plan-Hash: $PLAN_HASH",
    "## plan_hash",
    "unresolved_blockers",
    "Never weaken, skip, xfail, or delete a test",
    "report their output verbatim",
)

THREE_COMMANDS = (
    "git status --porcelain",
    "git rev-list --count <base>..HEAD",
    'PLAN_HASH=<hash>; git log <base>..HEAD --format=%B | grep -c "^Plan-Hash: $PLAN_HASH"',
)

RESULT_FIELDS = (
    "findings",
    "unresolved_blockers",
    "fix_summary",
    "porcelain",
    "commit_count",
    "tagged_count",
    "plan_hash",
)

INPUTS = (
    "base_branch",
    "plan_path",
    "git diff <base>...HEAD",
    "PLAN_HASH=<hash>",
    "Never hash the plan file yourself",
    "Co-Authored-By: Claude <noreply@anthropic.com>",
    *(f"`{field}`" for field in RESULT_FIELDS),
)

LEFTOVERS = (
    "git -C",
    "${",
    "unresolvedBlockers",
    "fixSummary",
    "commitCount",
    "taggedCount",
    "planHash",
)


def shipped(role: str) -> RoleBundle:
    return PackagedRoleFiles(LocalFiles()).load(role)


def test_the_reviewer_brief_carries_the_review_contract():
    bundle = shipped("reviewer")
    assert [needle for needle in CONTRACT if needle not in bundle.system] == []
    assert {"Edit", "Write"} <= set(bundle.policy.allowed_tools)


def test_the_reviewer_brief_uses_the_engines_inputs_and_result_fields():
    text = shipped("reviewer").system
    lines = [line.strip() for line in text.splitlines()]
    assert [command for command in THREE_COMMANDS if command not in lines] == []
    assert [needle for needle in INPUTS if needle not in text] == []
    assert [leftover for leftover in LEFTOVERS if leftover in text] == []


def test_the_reviewer_system_text_cannot_be_mistaken_for_brief_structure():
    text = shipped("reviewer").system
    assert "## Result contract" not in text
    assert "```json" not in text
    assert not any(line.startswith(("# phase:", "# role:")) for line in text.splitlines())


def test_the_reviewer_policy_adds_edit_and_write_and_changes_nothing_else():
    policy = shipped("reviewer").policy
    assert policy.allowed_tools == ["Read", "Grep", "Glob", "Bash", "Edit", "Write"]
    assert policy.max_attempts == 1
    assert policy.required_capabilities == []
    assert policy.default_model == {"claude": "opus"}


def test_the_reviewer_is_never_told_to_hash_the_live_plan_file():
    assert "sha256sum" not in shipped("reviewer").system


def test_the_coder_is_told_never_to_edit_the_plan_file():
    text = shipped("coder").system
    assert "## Never edit the plan file" in text
    assert "result JSON" in text
