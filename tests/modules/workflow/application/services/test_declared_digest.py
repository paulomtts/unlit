"""Integration: the digest of the `task` a flow builds tells every key of a step apart, and only the flow's steps,
not how it is written or named, reach it."""

import copy

import pytest

from tests.modules.workflow.application.wired import declared_workflows, wired

BASE = {
    "step": {
        "implement": {"instructions": "Keep each commit small.", "model": "sonnet", "timeout_minutes": 60},
        "security_review": {
            "prompt": {"path": ".unlit/prompts/security_review.md", "text": "Look for secrets."},
            "after": "implement",
            "blocks": True,
            "on_fail": "implement",
            "inputs": ["card", "branch"],
        },
        "lint": {"run": ["ruff check"], "after": "security_review"},
    },
}


def changed(step: str, key: str, value: object) -> dict[str, object]:
    """A deep copy of `BASE` with `value` under `key` of the table of `step`; `key` `prompt` sets the prompt's text."""
    edits = copy.deepcopy(BASE)
    table = edits["step"][step]
    if key == "prompt":
        table["prompt"]["text"] = value
    else:
        table[key] = value
    return edits


def digest(edits: object) -> str:
    """The digest of the unchecked `task` that `edits` builds, by the declared workflows of a new wired program."""
    return declared_workflows(wired()).task(None, edits).digest()


KEY_CHANGES = {
    "prompt": changed("security_review", "prompt", "Look for leaked keys."),
    "instructions": changed("implement", "instructions", "Keep each commit tiny."),
    "model": changed("implement", "model", "opus"),
    "timeout_minutes": changed("implement", "timeout_minutes", 70),
    "blocks": changed("lint", "blocks", False),
    "on_fail": changed("security_review", "on_fail", "explore"),
    "inputs": changed("security_review", "inputs", ["card", "base_branch"]),
    "run": changed("lint", "run", ["ruff check", "ty check"]),
}
REMOVED = {**copy.deepcopy(BASE), "remove": ["review"]}
UNVERIFIED = {**copy.deepcopy(BASE), "verify": False}


@pytest.mark.parametrize("edits", [pytest.param(edits, id=key) for key, edits in KEY_CHANGES.items()])
def test_each_key_of_a_step_changes_the_digest(edits):
    assert digest(edits) != digest(BASE)


def test_a_removed_step_changes_the_digest():
    assert digest(REMOVED) != digest(BASE)


def test_verify_false_changes_the_digest():
    assert digest(UNVERIFIED) != digest(BASE)


def test_every_change_has_its_own_digest():
    flows = [BASE, *KEY_CHANGES.values(), REMOVED, UNVERIFIED]

    assert len({digest(edits) for edits in flows}) == 11


def test_one_flow_written_two_ways_has_one_digest():
    removed = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}
    listed = {"steps": ["explore", "implement", "review"]}

    assert digest(removed) == digest(listed)


def test_the_flows_name_is_not_in_the_digest():
    assert len({digest({**BASE, "name": "quick"}), digest({**BASE, "name": "careful"}), digest(BASE)}) == 1
