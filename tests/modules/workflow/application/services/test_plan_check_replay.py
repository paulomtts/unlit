"""The `plan_check` cases of the steps' seam recording, replayed against the step's pure rules and `PlanCheckService`
over `FakeFiles`: one fake and one service per case, its steps in order."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan, matches_card, pick_plan
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService

STEPS = frozenset({"write", "write_bytes", "mkdir", "capture", "call"})
CALLS = frozenset({"matches_card", "pick_plan", "has_validated_plan", "find_validated_plan", "mark_validated"})
OBSERVED = frozenset({"files", "dirs", "captured"})
REFUSALS: dict[str, Callable[[int, str], OSError]] = {"PermissionError": PermissionError}


def kind(step: dict[str, Any]) -> str:
    return "call" if "call" in step else next(iter(step))


def test_every_recorded_plan_check_case_is_replayed():
    recorded = [case for case in CASES if case.call == "plan_check"]
    steps = [step for case in recorded for step in case.given["do"]]

    assert (len(recorded), len({case.id for case in recorded})) == (41, 41)
    assert {kind(step) for step in steps} == STEPS
    assert {step["call"] for step in steps if "call" in step} == CALLS
    assert {key for case in recorded for key in case.observed} <= OBSERVED


def argument(value: Any, answers: list[dict[str, Any]], folder: Path) -> Any:
    if isinstance(value, dict) and set(value) == {"$path"}:
        return Path(expand(value["$path"], folder))
    if isinstance(value, dict) and set(value) == {"$join"}:
        return "".join(value["$join"])
    if isinstance(value, dict) and set(value) == {"$returned"}:
        return answers[value["$returned"]]["returned"]
    if isinstance(value, dict):
        return {key: argument(each, answers, folder) for key, each in value.items()}
    if isinstance(value, list):
        return [argument(each, answers, folder) for each in value]
    return expand(value, folder)


def refusals(runner: dict[str, Any] | None, files: FakeFiles) -> dict[Path, OSError]:
    if runner is None:
        return {}
    assert runner["inner"] == "read_file"
    return {
        path: REFUSALS[answer["raise"]["type"]](answer["raise"]["errno"], answer["raise"]["message"])
        for answer in runner["answers"]
        for path in files.files
        if str(path).endswith(answer["when_suffix"])
    }


def outcome(act: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"returned": act()}
    except (ValueError, OSError) as error:
        return {"raised": {"type": type(error).__name__, "message": str(error)}}


def called(step: dict[str, Any], files: FakeFiles, service: PlanCheckService, answers: list[dict[str, Any]],
           folder: Path) -> dict[str, Any]:
    targets: dict[str, Callable[..., Any]] = {
        "matches_card": matches_card,
        "pick_plan": pick_plan,
        "has_validated_plan": has_validated_plan,
        "find_validated_plan": service.find_validated_plan,
        "mark_validated": service.mark_validated,
    }
    arguments = {name: argument(value, answers, folder) for name, value in step["args"].items()}
    before = dict(files.refused)
    files.refused.update(refusals(step.get("runner"), files))
    answer = outcome(lambda: targets[step["call"]](**arguments))
    files.refused = before
    return answer


def arrange(step: dict[str, Any], files: FakeFiles, captured: dict[str, bytes], folder: Path) -> None:
    if "write" in step:
        files.write(Path(expand(step["write"]["path"], folder)), step["write"]["text"])
    elif "write_bytes" in step:
        files.write(Path(expand(step["write_bytes"]["path"], folder)), bytes.fromhex(step["write_bytes"]["hex"]))
    elif "mkdir" in step:
        files.mkdir(Path(expand(step["mkdir"], folder)))
    else:
        captured[step["capture"]["name"]] = files.files[Path(expand(step["capture"]["git"][-1], folder))]


def recorded(answer: dict[str, Any]) -> dict[str, Any]:
    if "raised" in answer:
        return {"raised": {"type": answer["raised"]["type"], "message": answer["raised"]["message"]}}
    return answer


@pytest.mark.parametrize("case", cases("plan_check"))
def test_a_plan_check_case_answers_what_am_recorded(case: Case):
    folder = Path("/replay") / case.id
    files = FakeFiles(folders=[folder])
    service = PlanCheckService(files)
    answers: list[dict[str, Any]] = []
    captured: dict[str, bytes] = {}

    for step in case.given["do"]:
        if "call" in step:
            answers.append(called(step, files, service, answers, folder))
        else:
            arrange(step, files, captured, folder)

    observed = expand(case.observed, folder)
    tokens = observed.get("captured", {})
    assert answers == [recorded(answer) for answer in expand(case.returned, folder)]
    assert {path: files.files[Path(path)].decode("utf-8") for path in observed.get("files", {})} == observed.get("files", {})
    assert {path: sorted(files.list_names(Path(path))) for path in observed.get("dirs", {})} == observed.get("dirs", {})
    assert set(captured) == set(tokens)
    assert {(a, b): captured[a] == captured[b] for a in captured for b in captured} == {
        (a, b): tokens[a] == tokens[b] for a in tokens for b in tokens
    }
