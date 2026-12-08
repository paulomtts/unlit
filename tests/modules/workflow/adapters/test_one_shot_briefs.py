import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.domain.roles import RoleBundle

ONE_SHOT_RULE = """\
- You run headless and one-shot: the process exits the moment your turn ends.
  Run every command to completion in the foreground, however long it takes. If
  a command outlasts your shell tool's default timeout, raise the timeout
  rather than backgrounding it. Never background a command and end your turn
  to wait for a notification. No notification ever comes: the process dies
  without writing the result file, and the dispatch is lost.
"""

ROLES = ("coder", "resolver", "fixer")

PRECEDING_LINE = {
    "coder": "  report its real output.",
    "resolver": "  merge is complete.",
    "fixer": "  work is fixed.",
}

PHRASES = (
    "headless and one-shot",
    "in the foreground",
    "raise the timeout",
    "Never background a command",
    "wait for a notification",
    "dispatch is lost",
)


def shipped(role: str) -> RoleBundle:
    return PackagedRoleFiles(LocalFiles()).load(role)


def normalised(text: str) -> str:
    return " ".join(text.split())


def rule_span(text: str) -> tuple[list[str], int, int]:
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("- You run headless")]
    assert len(starts) == 1, f"expected one rule bullet, found {len(starts)}"
    start = starts[0]
    ends = [i for i in range(start, len(lines)) if lines[i].endswith("dispatch is lost.")]
    assert ends, "the rule bullet never reaches 'dispatch is lost.'"
    return lines, start, ends[0]


def test_the_one_shot_rule_is_ascii():
    assert ONE_SHOT_RULE.isascii()


@pytest.mark.parametrize("role", [pytest.param(role, id=f"the {role} brief carries the one-shot rule") for role in ROLES])
def test_the_one_shot_rule_is_in_the_brief(role):
    assert normalised(ONE_SHOT_RULE) in normalised(shipped(role).system)


@pytest.mark.parametrize(
    "role, phrase",
    [pytest.param(role, phrase, id=f"the {role} brief says {phrase!r}") for role in ROLES for phrase in PHRASES],
)
def test_the_one_shot_rule_names_the_forbidden_pattern_and_its_cost(role, phrase):
    assert phrase in normalised(shipped(role).system)


@pytest.mark.parametrize(
    "name",
    [pytest.param(name, id=f"the rule does not name {name}") for name in ("run_in_background", "Monitor", "Bash")],
)
def test_the_one_shot_rule_names_no_harness_tool(name):
    assert name not in ONE_SHOT_RULE


def test_the_coders_one_shot_rule_follows_its_list_and_precedes_the_plan_hash_section():
    text = shipped("coder").system
    lines, start, _ = rule_span(text)
    assert lines[start - 1] == PRECEDING_LINE["coder"]
    assert text.index("- You run headless") < text.index("## The Plan-Hash trailer")


def test_the_resolvers_one_shot_rule_is_its_last_bullet():
    lines, start, end = rule_span(shipped("resolver").system)
    assert lines[start - 1] == PRECEDING_LINE["resolver"]
    assert end == len(lines) - 1, "the rule is not the resolver's last bullet"


def test_the_fixers_one_shot_rule_closes_its_list():
    lines, start, end = rule_span(shipped("fixer").system)
    assert lines[start - 1] == PRECEDING_LINE["fixer"]
    assert end == len(lines) - 1, "the rule is not the fixer's last bullet"


@pytest.mark.parametrize("role", [pytest.param(role, id=f"the {role} rule is one unbroken list item") for role in ROLES])
def test_the_one_shot_rule_is_one_unbroken_list_item(role):
    lines, start, end = rule_span(shipped(role).system)
    assert lines[start - 1].strip(), "a blank line separates the rule from the list"
    assert all(line.startswith("  ") and line.strip() for line in lines[start + 1 : end + 1])
