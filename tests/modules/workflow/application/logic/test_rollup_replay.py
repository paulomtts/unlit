"""The pure `rollup` cases of the steps seam recording, replayed against the rollup rule: every call with its recorded
arguments, every answer the recorded one, in order."""

from typing import Any

import pytest

from tests.modules.workflow.steps_recording import Case, cases
from unlit.modules.workflow.application.logic.rollup import rollup_status, stored_status

RULES = {"stored_status": stored_status, "rollup_status": rollup_status}


def argument(value: Any) -> Any:
    """A recorded argument as the rule is handed it: `{"$iter": [...]}` is an iterator over the list."""
    return iter(value["$iter"]) if isinstance(value, dict) else value


@pytest.mark.parametrize("case", cases("rollup", board=False))
def test_each_pure_rollup_call_answers_what_am_recorded(case: Case):
    answers = [
        RULES[step["call"]](**{name: argument(value) for name, value in step["args"].items()})
        for step in case.given["do"]
    ]
    assert answers == [entry["returned"] for entry in case.returned]
