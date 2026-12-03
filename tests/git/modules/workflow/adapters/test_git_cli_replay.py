"""The `run_git` cases of the steps' seam recording, replayed against `GitCli` on real git, each in a fresh folder that
stands for the recording's `<case>`. The recording is read from `tests/scenario/` and never written."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.git.modules.workflow.adapters.repos import init_repo
from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.domain.errors import GitError

RECORDING = Path(__file__).parents[4] / "scenario" / "recordings" / "seams" / "steps.json"
RUN_GIT = [case for case in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"]
           if any(step.get("call") == "run_git" for step in case["given"]["do"])]
FIRST_LINE_ONLY = "worktree.run_git_raises_git_error_carrying_argv_and_exit_code"
FIRST_LINE = "fatal: not a git repository"


def expand(value: Any, folder: Path) -> Any:
    if isinstance(value, str):
        return value.replace("<case>", str(folder))
    if isinstance(value, list):
        return [expand(each, folder) for each in value]
    if isinstance(value, dict):
        return {key: expand(each, folder) for key, each in value.items()}
    return value


def test_exactly_the_three_run_git_cases_are_replayed():
    assert [case["id"] for case in RUN_GIT] == [
        "worktree.run_git_returns_stdout",
        "worktree.run_git_raises_git_error_carrying_argv_and_exit_code",
        "worktree.a_missing_git_executable_becomes_a_git_error",
    ]
    assert {next(iter(step)) for case in RUN_GIT for step in case["given"]["do"] if "call" not in step} == {"repo", "mkdir"}


def answer(git: GitCli, argv: list[str]) -> dict[str, Any]:
    try:
        return {"returned": git.run(argv)}
    except GitError as error:
        return {"raised": {"attributes": {"argv": error.argv, "exit_code": error.exit_code, "message": error.message},
                           "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", [pytest.param(case, id=case["id"].removeprefix("worktree.")) for case in RUN_GIT])
def test_a_run_git_case_answers_what_am_recorded(tmp_path, case):
    folder = tmp_path / "case"
    folder.mkdir()
    git = GitCli()
    answers = []
    for step in case["given"]["do"]:
        if "repo" in step:
            init_repo(Path(expand(step["repo"], folder)))
        elif "mkdir" in step:
            Path(expand(step["mkdir"], folder)).mkdir(parents=True)
        else:
            if "env" in step:
                git = GitCli(executable=str(Path(expand(step["env"]["PATH"], folder)) / "git"))
            answers.append(answer(git, expand(step["args"]["argv"], folder)))

    recorded = expand(case["returned"], folder)
    if case["id"] == FIRST_LINE_ONLY:
        wanted, got = recorded[0]["raised"], answers[0]["raised"]
        assert wanted["attributes"]["message"].startswith(FIRST_LINE)
        assert got["attributes"]["message"].startswith(FIRST_LINE)
        assert (got["type"], got["attributes"]["argv"], got["attributes"]["exit_code"]) == (
            wanted["type"], wanted["attributes"]["argv"], wanted["attributes"]["exit_code"])
        assert got["message"] == f"{got['attributes']['message']} (argv={got['attributes']['argv']!r}, exit_code=128)"
    else:
        assert answers == recorded
