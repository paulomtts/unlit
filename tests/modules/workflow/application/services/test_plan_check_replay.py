"""The `plan_check` cases of the steps' seam recording, replayed against the step's pure rules and `PlanCheckService`
over the real files of a wired program, in a folder of the sandbox per case: its steps in order. A read the recording
refused is refused by the file's own permissions, for that step only."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import wired
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan, matches_card, pick_plan
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService

STEPS = frozenset({"write", "write_bytes", "mkdir", "capture", "call"})
CALLS = frozenset({"matches_card", "pick_plan", "has_validated_plan", "find_validated_plan", "mark_validated"})
OBSERVED = frozenset({"files", "dirs", "captured"})
REFUSALS: dict[str, int] = {"PermissionError": 0o000}
"""The mode a plan the recording refused to read is given, by the error the recording names."""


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


def files_under(folder: Path) -> list[Path]:
    return sorted(path for path in folder.rglob("*") if path.is_file())


@contextmanager
def refused(runner: dict[str, Any] | None, folder: Path) -> Iterator[dict[str, str]]:
    """For the block, every file of `folder` a `runner` answer names by suffix is unreadable: yields, per path, the
    real refusal's text; each file's mode is put back when the block ends."""
    if runner is None:
        yield {}
        return
    assert runner["inner"] == "read_file"
    modes = {
        path: REFUSALS[answer["raise"]["type"]]
        for answer in runner["answers"]
        for path in files_under(folder)
        if str(path).endswith(answer["when_suffix"])
    }
    kept = {path: path.stat().st_mode for path in modes}
    try:
        for path, mode in modes.items():
            path.chmod(mode)
        yield {str(path): f"Permission denied: {str(path)!r}" for path in modes}
    finally:
        for path, mode in kept.items():
            path.chmod(mode)


def real_refusal(answer: dict[str, Any], runner: dict[str, Any] | None, texts: dict[str, str]) -> dict[str, Any]:
    """The recorded `answer` with the refusal text the recording scripted read as the real one of the same file."""
    if runner is None or "error" not in answer.get("returned", {}):
        return answer
    returned = dict(answer["returned"])
    for each in runner["answers"]:
        returned["error"] = returned["error"].replace(each["raise"]["message"], texts[returned["path"]])
    return {"returned": returned}


def outcome(act: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"returned": act()}
    except (ValueError, OSError) as error:
        return {"raised": {"type": type(error).__name__, "message": str(error)}}


def called(step: dict[str, Any], service: PlanCheckService, answers: list[dict[str, Any]],
           folder: Path) -> tuple[dict[str, Any], dict[str, str]]:
    targets: dict[str, Callable[..., Any]] = {
        "matches_card": matches_card,
        "pick_plan": pick_plan,
        "has_validated_plan": has_validated_plan,
        "find_validated_plan": service.find_validated_plan,
        "mark_validated": service.mark_validated,
    }
    arguments = {name: argument(value, answers, folder) for name, value in step["args"].items()}
    with refused(step.get("runner"), folder) as texts:
        return outcome(lambda: targets[step["call"]](**arguments)), texts


def arrange(step: dict[str, Any], captured: dict[str, bytes], folder: Path) -> None:
    if "write" in step:
        path = Path(expand(step["write"]["path"], folder))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(step["write"]["text"].encode("utf-8"))
    elif "write_bytes" in step:
        path = Path(expand(step["write_bytes"]["path"], folder))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes.fromhex(step["write_bytes"]["hex"]))
    elif "mkdir" in step:
        Path(expand(step["mkdir"], folder)).mkdir(parents=True, exist_ok=True)
    else:
        captured[step["capture"]["name"]] = Path(expand(step["capture"]["git"][-1], folder)).read_bytes()


def recorded(answer: dict[str, Any]) -> dict[str, Any]:
    if "raised" in answer:
        return {"raised": {"type": answer["raised"]["type"], "message": answer["raised"]["message"]}}
    return answer


@pytest.mark.parametrize("case", cases("plan_check"))
def test_a_plan_check_case_answers_what_am_recorded(case: Case):
    folder = SANDBOX / "replay" / case.id
    folder.mkdir(parents=True)
    w = wired()
    service = PlanCheckService(w.app.ports.workflow.files, w.fakes.git)
    answers: list[dict[str, Any]] = []
    expected: list[dict[str, Any]] = []
    captured: dict[str, bytes] = {}
    returned = iter(expand(case.returned, folder))

    for step in case.given["do"]:
        if "call" in step:
            answer, texts = called(step, service, answers, folder)
            answers.append(answer)
            expected.append(real_refusal(recorded(next(returned)), step.get("runner"), texts))
        else:
            arrange(step, captured, folder)

    observed = expand(case.observed, folder)
    tokens = observed.get("captured", {})
    assert answers == expected
    assert next(returned, None) is None
    assert {path: Path(path).read_text(encoding="utf-8") for path in observed.get("files", {})} == observed.get("files", {})
    assert {path: sorted(each.name for each in Path(path).iterdir()) for path in observed.get("dirs", {})} == observed.get(
        "dirs", {})
    assert set(captured) == set(tokens)
    assert {(a, b): captured[a] == captured[b] for a in captured for b in captured} == {
        (a, b): tokens[a] == tokens[b] for a in tokens for b in tokens
    }
