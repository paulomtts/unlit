"""The control commands' contract checks without `am`: each hand-built passing value passes raw and masked, each
label's clause broken alone fails naming the label, and each further clause names its failure."""

from pathlib import Path

import pytest

from tests.scenario.contract_control import (
    CANCEL_EXPECTS,
    CASES,
    CHECKS,
    PAUSE_EXPECTS,
    RESET_CREATED,
    RESET_EXPECTS,
    RESUME_CREATED,
    RESUME_EXPECTS,
    SCENARIOS,
)
from tests.scenario.contract_setup import example_value
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-contract_control-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

NAMES = ("M", "S", "s1", "s2", "s3", "s4", "loose", "MM", "MS", "ms1")
CARDS = {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}
RUNS = {
    name: f"20261130T12000{index}Z-0{index}0{index}0{index}0{index}" for index, name in enumerate(("D", "C", "K", "MD", "L", "Q"), start=1)
}


def _dead(value):
    index = value["observed"]["labels"].index("dead-run")
    run_id = RUNS["K"]
    value["commands"][index]["envelope"]["error"]["message"] = (
        f"run {run_id} is not running: its lease is held by pid 4242 on host-1, last heartbeat 12s ago;"
        f" `am resume {run_id}` picks it up, or `am reset {run_id}` closes it"
    )
    return value


def _resume_value():
    return example_value(CARDS, RUNS, RESUME_EXPECTS, created=RESUME_CREATED)


def _pause_value():
    return _dead(example_value(CARDS, RUNS, PAUSE_EXPECTS))


def _cancel_value():
    return _dead(example_value(CARDS, RUNS, CANCEL_EXPECTS))


def _reset_value():
    data = {"reset-dead": {"already_canceled": False}, "reset-again": {"already_canceled": True}}
    return example_value(CARDS, RUNS, RESET_EXPECTS, created=RESET_CREATED, data=data)


VALUES = {
    "contract_resume": (_resume_value, RESUME_EXPECTS),
    "contract_pause": (_pause_value, PAUSE_EXPECTS),
    "contract_cancel": (_cancel_value, CANCEL_EXPECTS),
    "contract_reset": (_reset_value, RESET_EXPECTS),
}


def _entry(value, label):
    return value["commands"][value["observed"]["labels"].index(label)]


def test_the_cases_are_named_in_order_and_registered():
    assert [case.name for case in CASES] == list(VALUES)
    assert list(SCENARIOS) == list(CHECKS) == list(VALUES)


@pytest.mark.parametrize("name", list(VALUES))
def test_a_passing_value_passes_raw_and_masked(name):
    value = VALUES[name][0]()

    assert CHECKS[name](value) == []
    assert CHECKS[name](mask(value, ROOT)) == []


@pytest.mark.parametrize(
    "name, label",
    [pytest.param(name, label, id=f"{name}-{label}") for name, (_, expects) in VALUES.items() for label in expects],
)
def test_each_label_s_clause_names_its_label(name, label):
    value = VALUES[name][0]()
    _entry(value, label)["exit_code"] = 99

    assert [failure for failure in CHECKS[name](value) if failure.startswith(f"{label}:")] != []


def _message(label, text):
    def change(value):
        _entry(value, label)["envelope"]["error"]["message"] = text

    return change


def _help_without_the_suite(value):
    _entry(value, "help")["stdout"] = _entry(value, "help")["stdout"].replace("recorded suite is used", "suite")


def _help_with_engine(value):
    _entry(value, "help")["stdout"] += "│ --engine │\n"


def _created(label):
    def change(value):
        value["observed"]["created"][label] = ["agent-manager/runs"]

    return change


def _already(label, flag):
    def change(value):
        _entry(value, label)["envelope"]["data"]["already_canceled"] = flag

    return change


def _wrong_type(label, error_type):
    def change(value):
        _entry(value, label)["envelope"]["error"]["type"] = error_type

    return change


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("contract_resume", _help_without_the_suite, "help:", id="resume-help-silent-on-the-suite"),
        pytest.param("contract_resume", _help_with_engine, "help:", id="resume-help-offers-engine"),
        pytest.param("contract_resume", _created("done-milestone-run"), "done-milestone-run:", id="resume-milestone-wrote"),
        pytest.param(
            "contract_resume",
            _message("claimed-by-live", f"card {CARDS['s3']} is being driven by run {RUNS['D']}"),
            "claimed-by-live:",
            id="resume-claim-of-another-run",
        ),
        pytest.param(
            "contract_resume", _message("canceled-run", f"run {RUNS['C']} has no subtask"), "canceled-run:", id="resume-canceled-not-named"
        ),
        pytest.param(
            "contract_pause",
            _message("dead-run", f"its lease is held by pid; `am resume {RUNS['K']}` picks it up, or `am reset {RUNS['K']}` closes it"),
            "dead-run:",
            id="pause-dead-holder-not-named",
        ),
        pytest.param(
            "contract_pause", _message("done-run", f"run {RUNS['D']} is stopped, not started"), "done-run:", id="pause-wrong-status-named"
        ),
        pytest.param(
            "contract_cancel",
            _message("dead-run", f"run {RUNS['K']} is not running: its lease is held by pid 1 on h, last heartbeat 3s ago;"),
            "dead-run:",
            id="cancel-dead-without-the-way-out",
        ),
        pytest.param(
            "contract_cancel", _wrong_type("canceled-pause", "DeadRunError"), "canceled-pause:", id="cancel-pause-of-canceled-wrong-type"
        ),
        pytest.param(
            "contract_cancel",
            _wrong_type("resumed-canceled-resume", "RunIsLiveError"),
            "resumed-canceled-resume:",
            id="cancel-resumed-run-still-live",
        ),
        pytest.param("contract_reset", _already("reset-dead", True), "reset-dead:", id="reset-first-already-canceled"),
        pytest.param("contract_reset", _already("reset-again", False), "reset-again:", id="reset-second-not-already-canceled"),
        pytest.param(
            "contract_reset", _message("live-run", f"run {RUNS['L']} is still running"), "live-run:", id="reset-live-without-am-cancel"
        ),
        pytest.param("contract_reset", _created("unknown-run"), "unknown-run:", id="reset-unknown-wrote"),
    ],
)
def test_each_further_clause_names_its_failure(name, change, start):
    value = VALUES[name][0]()
    change(value)

    failures = CHECKS[name](value)

    assert [failure for failure in failures if failure.startswith(start)] != [], failures
