"""Every committed recording, read without `am`: well formed, in canonical text, of a registered scenario, and passing."""

import copy

import pytest

from tests.scenario.recorder import SCENARIOS, one_card_run_failures
from tests.scenario.recording import RECORDINGS_DIR, dump, load, problems

RECORDINGS = sorted(RECORDINGS_DIR.glob("*.json"))
"""The committed recordings, by file name."""

NOT_RECORDED = RECORDINGS_DIR.parent / "NOT_RECORDED.md"
"""The list of scenarios that cannot be recorded, with the reason for each; absent when there is none."""


def test_at_least_one_recording_is_committed():
    assert RECORDINGS != []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_is_well_formed(path):
    found = problems(load(path), path.stem)

    assert found == [], "\n".join([f"{path.name}:", *found])


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_is_in_canonical_text(path):
    assert path.read_text(encoding="utf-8") == dump(load(path)), f"{path.name} is not in dump's canonical text"


def test_each_recording_names_a_registered_scenario():
    assert [path.stem for path in RECORDINGS if path.stem not in SCENARIOS] == []


def test_the_one_card_recording_shows_a_passing_run():
    assert one_card_run_failures(load(RECORDINGS_DIR / "one_card_run.json")) == []


def test_a_one_card_recording_with_an_escalated_run_fails_its_checks():
    escalated = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    escalated["commands"][0]["envelope"]["data"]["status"] = "escalated"

    assert one_card_run_failures(escalated) == ["run: data.status is 'escalated', expected 'done'"]


def test_no_scenario_is_both_recorded_and_listed_as_not_recorded():
    listed = NOT_RECORDED.read_text(encoding="utf-8").splitlines() if NOT_RECORDED.exists() else []

    assert [path.stem for path in RECORDINGS if f"## {path.stem}" in listed] == []


def test_a_one_card_recording_whose_agent_log_read_was_refused_fails_its_checks():
    refused = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    read = next(entry for entry in refused["reads"]["logs"] if "--attempt" in entry["argv"])
    read["exit_code"] = 3
    read["envelope"] = {"ok": False, "error": {"type": "UnknownAttemptError", "message": "no attempt"}}

    failures = one_card_run_failures(refused)

    assert len(failures) == 1
    assert failures[0].startswith(f"am {' '.join(read['argv'])}: exit 3")
    assert failures[0].endswith("expected ok")
