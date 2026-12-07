import dataclasses
import json
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.logs import (
    agent_selection,
    artifact_paths,
    attempt_end_status,
    find_subtask,
    log_chunk,
    logs_hello,
    logs_payload,
    select_attempt,
    select_step_attempt,
    step_end_status,
    step_selection,
    utf8_complete_length,
)
from unlit.modules.runstore.domain.errors import UnknownAttemptError, UnknownPhaseError
from unlit.modules.runstore.domain.logs_selection import LogsSelection

EXIT_CODES = {"ok": 0, "started": None}


def _attempt(n: int, status: str = "ok", *, stdout: bool = True) -> dict[str, object]:
    folder = Path(f"/a/{n}")
    return {
        "n": n, "status": status, "exit_code": EXIT_CODES.get(status, 1), "prompt_path": folder / "prompt.txt",
        "result_path": folder / "result.json", "stdout_path": folder / "stdout.log" if stdout else None,
    }


def _phase(name: str, *attempts: dict[str, object], status: str = "done", kind: str = "agent") -> dict[str, object]:
    return {"name": name, "kind": kind, "status": status, "attempts": list(attempts)}


def _subtask(card_id: str, *phases: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "phases": list(phases)}


def _story(card_id: str, *subtasks: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "subtasks": list(subtasks)}


SHUFFLED = _subtask(
    "card-1", _phase("spec", _attempt(1)), _phase("implement", _attempt(1), _attempt(3), _attempt(2)), _phase("review"),
)
LINEAR = _subtask("card-1", _phase("spec", _attempt(1)), _phase("implement", _attempt(1), _attempt(2)), _phase("review"))
VERIFY = _phase("verify", status="started", kind="deterministic")
STORY = _story("story-1")
STEP_FOLDER = Path("/d/runs/run-a/card-1/verify.2")

TREE = {"stories": [
    _story("story-a", _subtask("card-0"), _subtask("card-x")),
    _story("story-b", _subtask("card-1")),
    _story("story-c", _subtask("card-1", _phase("spec"))),
]}


@pytest.mark.parametrize("card, expected", [
    pytest.param("card-x", (TREE["stories"][0], TREE["stories"][0]["subtasks"][1]), id="owning-story"),
    pytest.param("card-1", (TREE["stories"][1], TREE["stories"][1]["subtasks"][0]), id="first-match"),
    pytest.param("card-9", None, id="absent"),
])
def test_find_subtask(card, expected):
    assert find_subtask(TREE, card) == expected


def _chosen(subtask, phase, attempt):
    try:
        chosen_phase, chosen_attempt = select_attempt(subtask, phase, attempt)
    except (UnknownAttemptError, UnknownPhaseError) as error:
        return type(error).__name__, str(error)
    return chosen_phase["name"], chosen_attempt["n"]


@pytest.mark.parametrize("subtask, phase, attempt, expected", [
    pytest.param(LINEAR, None, None, ("implement", 2), id="latest-of-last-phase-with-attempts"),
    pytest.param(SHUFFLED, "implement", None, ("implement", 3), id="highest-n-not-last-in-list"),
    pytest.param(SHUFFLED, "spec", 1, ("spec", 1), id="phase-and-attempt"),
    pytest.param(SHUFFLED, "spec", None, ("spec", 1), id="explicit-phase-over-a-later-one"),
    pytest.param(
        _subtask("card-1", _phase("implement", _attempt(2), _attempt(1, "gate_failed"))), None, None, ("implement", 2),
        id="default-is-the-highest-n",
    ),
    pytest.param(
        SHUFFLED, "spec", 0, ("UnknownAttemptError", "phase 'spec' of card 'card-1' has no attempt 0; recorded attempts: 1"),
        id="attempt-zero",
    ),
    pytest.param(
        SHUFFLED, "spec", -1,
        ("UnknownAttemptError", "phase 'spec' of card 'card-1' has no attempt -1; recorded attempts: 1"),
        id="attempt-negative",
    ),
    pytest.param(
        _subtask("card-1", _phase("review")), None, None,
        ("UnknownAttemptError", "no attempt has been recorded for card 'card-1' yet (`unlit status` shows which phases exist)"),
        id="no-attempt-at-all",
    ),
    pytest.param(
        SHUFFLED, "deploy", None,
        ("UnknownPhaseError", "card 'card-1' has no phase 'deploy'; recorded phases: spec, implement, review"), id="unknown-phase",
    ),
    pytest.param(
        _subtask("card-1"), "deploy", None, ("UnknownPhaseError", "card 'card-1' has no phase 'deploy'; recorded phases: none"),
        id="unknown-phase-no-phases",
    ),
    pytest.param(
        SHUFFLED, "review", None, ("UnknownAttemptError", "phase 'review' of card 'card-1' has no recorded attempt yet"),
        id="phase-without-attempts",
    ),
    pytest.param(
        SHUFFLED, "implement", 7,
        ("UnknownAttemptError", "phase 'implement' of card 'card-1' has no attempt 7; recorded attempts: 1, 3, 2"),
        id="unknown-attempt",
    ),
    pytest.param(
        SHUFFLED, "review", 1, ("UnknownAttemptError", "phase 'review' of card 'card-1' has no attempt 1; recorded attempts: none"),
        id="unknown-attempt-none-recorded",
    ),
])
def test_select_attempt(subtask, phase, attempt, expected):
    assert _chosen(subtask, phase, attempt) == expected


def _step(recorded, attempt):
    try:
        return select_step_attempt(LINEAR, VERIFY, recorded, attempt)
    except UnknownAttemptError as error:
        return str(error)


@pytest.mark.parametrize("recorded, attempt, expected", [
    pytest.param([1, 2, 3], None, 3, id="highest"),
    pytest.param([1, 2, 3], 2, 2, id="given"),
    pytest.param([], None, "phase 'verify' of card 'card-1' has no recorded attempt yet", id="none-recorded"),
    pytest.param([1, 2], 7, "phase 'verify' of card 'card-1' has no attempt 7; recorded attempts: 1, 2", id="not-recorded-7"),
    pytest.param([1, 2], 0, "phase 'verify' of card 'card-1' has no attempt 0; recorded attempts: 1, 2", id="not-recorded-0"),
    pytest.param([], 1, "phase 'verify' of card 'card-1' has no attempt 1; recorded attempts: none", id="numbered-none"),
])
def test_select_step_attempt(recorded, attempt, expected):
    assert _step(recorded, attempt) == expected


@pytest.mark.parametrize("status, recorded, n, expected", [
    pytest.param("done", [1, 2], 2, "ok", id="latest-done"),
    pytest.param("failed", [1, 2], 2, "gate_failed", id="latest-failed"),
    pytest.param("escalated", [1], 1, "gate_failed", id="latest-escalated"),
    pytest.param("stopped", [1], 1, "gate_failed", id="latest-stopped"),
    pytest.param("cancelled", [1], 1, "gate_failed", id="latest-cancelled"),
    pytest.param("started", [1, 2], 1, "gate_failed", id="superseded-while-started"),
    pytest.param("done", [1, 2], 1, "gate_failed", id="superseded-while-done"),
    pytest.param("pending", [1], 1, None, id="latest-pending"),
    pytest.param("started", [1], 1, None, id="latest-started"),
])
def test_step_end_status(status, recorded, n, expected):
    assert step_end_status(LINEAR, _phase("verify", status=status, kind="deterministic"), n, recorded) == expected


@pytest.mark.parametrize("n, recorded, message", [
    pytest.param(3, [1, 2], "phase 'verify' of card 'card-1' has no attempt 3 any more; recorded attempts: 1, 2", id="past-the-last"),
    pytest.param(1, [], "phase 'verify' of card 'card-1' has no attempt 1 any more; recorded attempts: none", id="none-left"),
])
def test_step_end_status_refuses_an_attempt_no_longer_on_disk(n, recorded, message):
    with pytest.raises(UnknownAttemptError) as caught:
        step_end_status(LINEAR, _phase("verify", status="done", kind="deterministic"), n, recorded)
    assert str(caught.value) == message


def _ended(phase, n):
    try:
        return attempt_end_status(phase, "card-1", n)
    except UnknownAttemptError as error:
        return str(error)


@pytest.mark.parametrize("phase, n, expected", [
    pytest.param(_phase("implement", _attempt(1, "started")), 1, None, id="started-is-none"),
    pytest.param(_phase("implement", _attempt(1, "ok")), 1, "ok", id="ok"),
    pytest.param(_phase("implement", _attempt(1, "schema_invalid")), 1, "schema_invalid", id="schema_invalid"),
    pytest.param(_phase("implement", _attempt(1, "gate_failed")), 1, "gate_failed", id="gate_failed"),
    pytest.param(_phase("implement", _attempt(1, "harness_error")), 1, "harness_error", id="harness_error"),
    pytest.param(
        _phase("implement", _attempt(1, "gate_failed"), _attempt(2, "started")), 1, "gate_failed", id="keyed-by-n-not-latest",
    ),
    pytest.param(
        _phase("implement", _attempt(1, "ok")), 2, "phase 'implement' of card 'card-1' has no attempt 2 any more", id="gone",
    ),
])
def test_attempt_end_status(phase, n, expected):
    assert _ended(phase, n) == expected


AGENT_ATTEMPT = _attempt(2, "gate_failed")
AGENT = agent_selection("run-a", STORY, LINEAR, _phase("implement", AGENT_ATTEMPT), AGENT_ATTEMPT)
STEP = step_selection("run-a", STORY, LINEAR, VERIFY, 2, STEP_FOLDER)


def test_a_selection():
    assert AGENT == LogsSelection(
        run_id="run-a", story_id="story-1", card="card-1", phase="implement", deterministic=False, attempt=2,
        status="gate_failed", exit_code=1, prompt_path=Path("/a/2/prompt.txt"), result_path=Path("/a/2/result.json"),
        stdout_path=Path("/a/2/stdout.log"), stderr_path=None,
    )
    assert STEP == LogsSelection(
        run_id="run-a", story_id="story-1", card="card-1", phase="verify", deterministic=True, attempt=2, status=None,
        exit_code=None, prompt_path=None, result_path=None, stdout_path=STEP_FOLDER / "stdout.log",
        stderr_path=STEP_FOLDER / "stderr.log",
    )
    assert (AGENT.stdout_path, STEP.stdout_path) == (Path("/a/2/stdout.log"), STEP_FOLDER / "stdout.log")


def test_artifact_paths():
    assert list(artifact_paths(STEP).items()) == [
        ("prompt", None), ("result", None), ("stdout", STEP_FOLDER / "stdout.log"), ("stderr", STEP_FOLDER / "stderr.log"),
    ]


def _artifact(path: Path | None, text: str | None) -> dict[str, object]:
    return {"path": path, "present": text is not None, "text": text}


def _payload(selection: LogsSelection, **artifacts: dict[str, object]) -> dict[str, object]:
    return {
        "run_id": "run-a", "story_id": "story-1", "card": "card-1", "phase": selection.phase, "attempt": 2,
        "status": selection.status, "exit_code": selection.exit_code, "artifacts": artifacts,
    }


@pytest.mark.parametrize("selection, texts, expected", [
    pytest.param(
        AGENT, {"prompt": "p", "result": "r", "stdout": "o"},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(Path("/a/2/result.json"), "r"),
            stdout=_artifact(Path("/a/2/stdout.log"), "o"), stderr=_artifact(None, None),
        ),
        id="agent",
    ),
    pytest.param(
        AGENT, {"prompt": "p", "result": "r", "stdout": None},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(Path("/a/2/result.json"), "r"),
            stdout=_artifact(Path("/a/2/stdout.log"), None), stderr=_artifact(None, None),
        ),
        id="agent-stdout-absent",
    ),
    pytest.param(
        dataclasses.replace(AGENT, result_path=None), {"prompt": "p", "result": "never read", "stdout": "o"},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(None, None),
            stdout=_artifact(Path("/a/2/stdout.log"), "o"), stderr=_artifact(None, None),
        ),
        id="null-path-is-absent",
    ),
    pytest.param(
        AGENT, {"prompt": "p", "result": "r", "stdout": ""},
        _payload(
            AGENT, prompt=_artifact(Path("/a/2/prompt.txt"), "p"), result=_artifact(Path("/a/2/result.json"), "r"),
            stdout=_artifact(Path("/a/2/stdout.log"), ""), stderr=_artifact(None, None),
        ),
        id="empty-text-is-present",
    ),
    pytest.param(
        STEP, {"stdout": "s", "stderr": "e"},
        _payload(
            STEP, prompt=_artifact(None, None), result=_artifact(None, None),
            stdout=_artifact(STEP_FOLDER / "stdout.log", "s"), stderr=_artifact(STEP_FOLDER / "stderr.log", "e"),
        ),
        id="step",
    ),
    pytest.param(
        STEP, {"stdout": "s"},
        _payload(
            STEP, prompt=_artifact(None, None), result=_artifact(None, None),
            stdout=_artifact(STEP_FOLDER / "stdout.log", "s"), stderr=_artifact(STEP_FOLDER / "stderr.log", None),
        ),
        id="step-stderr-absent",
    ),
])
def test_logs_payload(selection, texts, expected):
    assert logs_payload(selection, texts) == expected


def test_the_logs_payload_survives_the_engine_text():
    payload = logs_payload(AGENT, {"prompt": "line one\nline two\n", "result": "{not json", "stdout": None})
    printed = json.loads(json.dumps(payload, default=str))
    assert printed["artifacts"] == {
        "prompt": {"path": "/a/2/prompt.txt", "present": True, "text": "line one\nline two\n"},
        "result": {"path": "/a/2/result.json", "present": True, "text": "{not json"},
        "stdout": {"path": "/a/2/stdout.log", "present": False, "text": None},
        "stderr": {"path": None, "present": False, "text": None},
    }


@pytest.mark.parametrize("data, expected", [
    pytest.param(b"", 0, id="empty"),
    pytest.param(b"abc", 3, id="ascii"),
    pytest.param("é".encode(), 2, id="whole-two-byte"),
    pytest.param("é".encode()[:1], 0, id="lead-only"),
    pytest.param(b"caf\xc3", 3, id="trailing-lead"),
    pytest.param(b"x" + "€".encode()[:2], 1, id="three-byte-cut"),
    pytest.param(b"x" + "€".encode(), 4, id="three-byte-whole"),
    pytest.param(b"ab" + "😀".encode()[:3], 2, id="four-byte-cut"),
    pytest.param(b"ab" + "😀".encode(), 6, id="four-byte-whole"),
    pytest.param(b"ok\xff", 3, id="invalid-ff"),
    pytest.param(b"ok\xc0", 3, id="invalid-c0"),
    pytest.param(b"\x80\x80\x80\x80", 4, id="stray-continuations"),
    pytest.param(b"ok\x80", 3, id="one-stray-continuation"),
])
def test_utf8_complete_length(data, expected):
    assert utf8_complete_length(data) == expected


def test_logs_hello_stays_schema_1():
    assert logs_hello(Path("/x/stdout.log"), 7) == {"event": "logs", "schema": 1, "path": "/x/stdout.log", "offset": 7}


@pytest.mark.parametrize("offset, data, expected", [
    pytest.param(3, b"caf", {"offset": 3, "text": "caf"}, id="plain"),
    pytest.param(40, b"ok\xff\n", {"offset": 40, "text": "ok�\n"}, id="replaced-offset-kept"),
])
def test_log_chunk(offset, data, expected):
    assert log_chunk(offset, data) == expected
