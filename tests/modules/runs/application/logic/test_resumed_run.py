from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.builders import a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig

RECORDED = Run(
    id="r1",
    workflow="task",
    repo_dir=Path("/repo"),
    base_branch="main",
    branch_prefix="m3",
    status="stopped",
    config=RunConfig(
        max_concurrent_stories=2, launcher="bwrap", verify=["old"], harness_timeout=600.0,
        harness_timeouts={"plan": 900.0},
    ),
)
OPTED = RECORDED.model_copy(update={"config": RECORDED.config.model_copy(update={"allow_no_verification": True})})
WITH_STORIES = RECORDED.model_copy(update={"stories": [a_story_run("s1", [a_subtask_run("c1", "stopped")])]})


def recorded_with(run: Run = RECORDED, **config: Any) -> Run:
    return run.model_copy(update={"config": run.config.model_copy(update=config)})


def resumed(run: Run, **given: Any) -> Run:
    arguments: dict[str, Any] = {
        "commands": (), "allow_no_verification": False, "launcher": "bwrap", "isolation_warning": None,
        "harness_override": None,
    }
    arguments.update(given)
    return resumed_run(run, **arguments)


@pytest.mark.parametrize("run, given, answer", [
    pytest.param(RECORDED, {}, RECORDED, id="no-flags"),
    pytest.param(RECORDED, {"commands": ("new", "")}, recorded_with(verify=["new", ""]), id="verify-replaces"),
    pytest.param(RECORDED, {"allow_no_verification": True}, recorded_with(allow_no_verification=True),
                 id="opt-out-widens"),
    pytest.param(OPTED, {"allow_no_verification": False}, OPTED, id="opt-out-never-narrows"),
    pytest.param(RECORDED, {"launcher": "direct", "isolation_warning": "fallback"},
                 recorded_with(launcher="direct", isolation_warning="fallback"), id="launcher-and-warning-replaced"),
    pytest.param(RECORDED, {"harness_override": (None, {"review": 60.0})},
                 recorded_with(harness_timeout=None, harness_timeouts={"review": 60.0}),
                 id="override-replaces-both-timeouts"),
    pytest.param(WITH_STORIES, {"commands": ("new",)}, recorded_with(WITH_STORIES, verify=["new"]),
                 id="status-and-rest-kept"),
])
def test_resumed_run(run, given, answer):
    assert resumed(run, **given) == answer


def test_the_loaded_run_is_not_changed():
    before = RECORDED.model_copy(deep=True)

    plain = resumed(RECORDED)
    replaced = resumed(RECORDED, commands=("new",), harness_override=(1.0, {}))
    plain.config.verify.append("x")

    assert (RECORDED == before, plain.config.verify is RECORDED.config.verify, replaced.config.verify) == (
        True, False, ["new"],
    )


def test_a_resumed_card_run_keeps_its_checker():
    checker = CheckConfig(commands=["c"], max_fixes=4)
    run = recorded_with(check=checker)

    answer = resumed(
        run, commands=("new",), allow_no_verification=True, launcher="direct", isolation_warning="w",
        harness_override=(None, {"review": 60.0}),
    )

    assert answer.config.check == checker


def test_a_resumed_card_run_keeps_its_edits():
    edits = {"name": "task", "remove": ["validate_plan"]}
    run = recorded_with(task_edits=edits)

    answer = resumed(
        run, commands=("new",), allow_no_verification=True, launcher="direct", isolation_warning="w",
        harness_override=(None, {"review": 60.0}),
    )

    assert answer.config.task_edits == edits
