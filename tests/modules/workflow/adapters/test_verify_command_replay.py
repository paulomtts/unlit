"""Unit: the adapter half of verify's seam replay. The `run_command` cases run through `SubprocessCommandRunner`, and
every real command the `run_suite` replay answers from `RUNS` is run for real, to prove `RUNS` says what it gives."""

import dataclasses
import os
import shlex
import sys
from pathlib import Path

import pytest

from tests.modules.workflow.verify_recording import RUNS, Case, Run, build, command_cases, expand
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.subprocess_command_runner import SubprocessCommandRunner
from unlit.modules.workflow.domain.command_result import CommandResult

STALE_PARENT = {"PATH": os.defpath, "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}


def _masks(tmp_path: Path) -> dict[str, str]:
    return {"<case>": str(LocalFiles().real_path(tmp_path)), "<python>": sys.executable}


@pytest.mark.parametrize("case", command_cases())
def test_each_run_command_case_answers_what_am_recorded(case: Case, tmp_path):
    masks = _masks(tmp_path)
    parent: dict[str, str] = {}
    answers = []
    for step in case.given["do"]:
        if "env" in step:
            parent = {name: value for name, value in step["env"].items() if value is not None}
        if step.get("call") == "run_command":
            args = build(expand(step["args"], masks))
            result = SubprocessCommandRunner(ChildProcesses(), parent, LocalFiles()).run(args["argv"], args["cwd"], args.get("env"))
            answers.append({"returned": {"exit_code": result.exit_code, "stderr": result.stderr, "stdout": result.stdout}})
    seen = {"environ": {name: parent.get(name) for name in case.observed["environ"]}} if "environ" in case.observed else {}
    assert (answers, case.raised, seen) == (expand(case.returned, masks), None, expand(case.observed, masks))


@pytest.mark.parametrize("command, run", [pytest.param(command, run, id=command) for command, run in RUNS.items()])
def test_each_recorded_command_runs_as_the_suite_replay_says(command: str, run: Run, tmp_path):
    masks = _masks(tmp_path)
    folder = Path(masks["<case>"])
    cwd = Path(expand(run.cwd, masks))
    cwd.mkdir(parents=True, exist_ok=True)
    runner = SubprocessCommandRunner(ChildProcesses(), STALE_PARENT, LocalFiles())
    result = runner.run([expand(word, masks) for word in shlex.split(command)], str(cwd), run.overlay)
    written = {str(path): path.read_text(encoding="utf-8") for path in folder.rglob("*") if path.is_file()}
    assert dataclasses.replace(result, usage=None) == CommandResult(
        run.exit_code, expand(run.stdout, masks), expand(run.stderr, masks)
    )
    assert written == expand(run.writes, masks)
