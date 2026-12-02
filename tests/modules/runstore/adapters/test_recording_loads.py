import json
from pathlib import Path

import pytest

from tests.modules.runstore import recordings
from tests.modules.runstore.recordings import FINDINGS, NOT_PROVED, PLACEHOLDER, Substitution, as_unlit

TMP = Path("/recorded/tmp")
"""What `<tmp>` stands for where no file is written."""


@pytest.mark.parametrize("scenario", [pytest.param(scenario, id=scenario) for scenario in recordings.driven_scenarios()])
def test_undoing_then_redoing_the_masks_gives_the_recording_back(scenario: str) -> None:
    body = recordings.recording(scenario)
    substitution = Substitution.of(body, TMP)
    undone = substitution.undone(body)
    assert (PLACEHOLDER.findall(json.dumps(undone)), substitution.redone(undone)) == ([], body)


@pytest.mark.parametrize("value, renamed", [
    pytest.param("am-key:abc", "unlit-key:abc", id="the key prefix am-key: becomes unlit-key:"),
    pytest.param("AM_HOME=1", "UNLIT_HOME=1", id="AM_ before a capital becomes UNLIT_"),
    pytest.param("run am status", "run unlit status", id="the word am becomes unlit"),
    pytest.param("amber game", "amber game", id="am inside a longer word stays"),
    pytest.param("AM and AM_x", "AM and AM_x", id="AM alone or before a small letter stays"),
    pytest.param("agent-manager am_x x-am", "agent-manager am_x x-am", id="am joined by _ or - stays"),
    pytest.param({"am": ["am"]}, {"unlit": ["unlit"]}, id="keys and nested strings are renamed too"),
    pytest.param({"n": 3, "ok": None}, {"n": 3, "ok": None}, id="a value that is no string stays"),
])
def test_as_unlit(value: object, renamed: object) -> None:
    assert as_unlit(value) == renamed


def test_every_answered_read_with_a_blocker_is_not_proved_for_one_of_its_blockers() -> None:
    misfiled = [
        (read.id, recordings.not_proved(read), recordings.blockers(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if recordings.blockers(read) and recordings.not_proved(read) not in recordings.blockers(read)
    ]
    assert misfiled == []


def test_a_not_proved_read_with_no_blocker_is_not_proved_for_a_finding() -> None:
    unexplained = [
        (read.id, recordings.not_proved(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if not recordings.blockers(read) and recordings.not_proved(read) is not None
        and recordings.not_proved(read) not in FINDINGS
    ]
    assert unexplained == []


def test_every_not_proved_key_names_a_recording_or_an_answered_read() -> None:
    known = {*recordings.scenarios(), *(read.id for scenario in recordings.scenarios() for read in recordings.answered(scenario))}
    assert sorted(set(NOT_PROVED) - known) == []


@pytest.mark.parametrize("value, undone", [
    pytest.param(
        {"run_id": "<run:1>", "prompt_path": "<tmp>/runs/<run:1>/p.txt"},
        {"run_id": "20260101T000000Z-d0000001", "prompt_path": "/recorded/tmp/runs/20260101T000000Z-d0000001/p.txt"},
        id="a run id alone and inside a path is one value",
    ),
    pytest.param(
        ["<time:2:iso-z>", "<time:2:space-offset>", "<lane-time:iso-offset>"],
        ["2026-01-01T00:00:02Z", "2026-01-01 00:00:02+00:00", "2026-01-01T00:00:00+00:00"],
        id="one time in two forms is one instant written twice",
    ),
    pytest.param(
        {"pid": "<pid:3>", "detail": "pid <pid:3> died", "duration": "<duration>"},
        {"pid": 900003, "detail": "pid 900003 died", "duration": 1.5},
        id="a pid field is an int and a duration field a number",
    ),
    pytest.param(
        ["<uuid:4>", "branch-<uuid8:4>", "<hex32:1>", "<sha:2>"],
        ["a0000004-0000-4000-8000-000000000004", "branch-a0000004", "b" + "0" * 30 + "1", "c" + "0" * 38 + "2"],
        id="a short uuid is the first 8 characters of its uuid",
    ),
    pytest.param(
        "<board:1> resets <day> <seconds>", "<board:1> resets <day> <seconds>", id="a placeholder it does not name stays",
    ),
])
def test_a_substitution_undoes_and_redoes_each_placeholder(value: object, undone: object) -> None:
    substitution = Substitution.of(value, TMP)
    assert (substitution.undone(value), substitution.redone(undone)) == (undone, value)
