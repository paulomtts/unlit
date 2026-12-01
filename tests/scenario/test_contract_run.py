"""The `contract_am` and `contract_run` checks without `am`: a hand-built passing value passes raw and masked, and
each label's clause, broken alone, fails naming the label."""

import copy
from pathlib import Path

import pytest

from tests.scenario.contract_run import (
    AM_EXPECTS,
    CASES,
    CHECKS,
    RUN_CREATED,
    RUN_EXPECTS,
    SCENARIOS,
    UNKNOWN_CARD,
)
from tests.scenario.contract_setup import example_value
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-contract_run-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

NAMES = ("M", "S", "s1", "s2", "s3", "s4", "loose")
CARDS = {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}
HELD_RUN = "20261130T120001Z-0a0a0a0a"
ESCALATED_RUN = "20261130T120002Z-0b0b0b0b"
RUN_NAMES = {"unknown": UNKNOWN_CARD, "L": HELD_RUN, "N": ESCALATED_RUN}
ESCALATED = {"run_id": ESCALATED_RUN, "status": "escalated", "failed_phase": "explore", "detail": "blocked=verification: no suite"}


def _am():
    return example_value(CARDS, {}, AM_EXPECTS)


def _run():
    return example_value(CARDS, RUN_NAMES, RUN_EXPECTS, created=RUN_CREATED, data={"no-verify": ESCALATED})


VALUES = {"contract_am": _am, "contract_run": _run}


def _index(value, label):
    return value["observed"]["labels"].index(label)


def test_the_cases_are_named_in_order_and_registered():
    assert [case.name for case in CASES] == ["contract_am", "contract_run"]
    assert list(SCENARIOS) == list(CHECKS) == ["contract_am", "contract_run"]


@pytest.mark.parametrize("name", list(VALUES))
def test_a_passing_value_passes_raw_and_masked(name):
    value = VALUES[name]()

    assert CHECKS[name](value) == []
    assert CHECKS[name](mask(value, ROOT)) == []


@pytest.mark.parametrize(
    "name, label",
    [pytest.param("contract_am", label, id=f"am-{label}") for label in AM_EXPECTS]
    + [pytest.param("contract_run", label, id=f"run-{label}") for label in RUN_EXPECTS],
)
def test_each_label_s_clause_names_its_label(name, label):
    value = VALUES[name]()
    value["commands"][_index(value, label)]["exit_code"] = 99

    failures = CHECKS[name](value)

    assert [failure for failure in failures if failure.startswith(f"{label}:")] != []


def _help_with(value, word):
    entry = value["commands"][_index(value, "help")]
    entry["stdout"] += f"│ {word} │\n"


def _drop_fragment(value):
    entry = value["commands"][_index(value, "unknown-card")]
    entry["envelope"]["error"]["message"] = "brd refused the card"


def _wrong_type(value):
    value["commands"][_index(value, "parentless")]["envelope"]["error"]["type"] = "BoardError"


def _detach_differs(value):
    value["commands"][_index(value, "claimed-detach")]["envelope"]["error"]["message"] += " (detached)"


def _created(value):
    value["observed"]["created"]["dry-run-creates-nothing"] = ["agent-manager", "agent-manager/am.db"]


def _not_escalated(value):
    value["commands"][_index(value, "no-verify")]["envelope"]["data"]["status"] = "done"


def _no_gate(value):
    value["commands"][_index(value, "no-verify")]["envelope"]["data"]["detail"] = "a critic blocked"


def _secret_echoed(value):
    value["commands"][_index(value, "verify-env-bad-2")]["stderr"] += "Error: bad value SECRET\n"


def _journal_check_listed(value):
    _help_with(value, "journal-check")


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("contract_run", lambda value: _help_with(value, "--engine"), "help:", id="run help offers --engine"),
        pytest.param("contract_run", lambda value: _help_with(value, "--verify-from-env"), "help:", id="run help shows the hidden flag"),
        pytest.param("contract_am", _journal_check_listed, "help:", id="am help lists journal-check"),
        pytest.param("contract_run", _drop_fragment, "unknown-card:", id="a refusal without the card id"),
        pytest.param("contract_run", _wrong_type, "parentless:", id="a refusal of another type"),
        pytest.param("contract_run", _detach_differs, "claimed-detach:", id="detach refused differently"),
        pytest.param("contract_run", _created, "dry-run-creates-nothing:", id="a dry run that created the store"),
        pytest.param("contract_run", _not_escalated, "no-verify:", id="a missing verify that did not escalate"),
        pytest.param("contract_run", _no_gate, "no-verify:", id="an escalation not at the verification gate"),
        pytest.param("contract_run", _secret_echoed, "verify-env-bad-2:", id="a bad verify value echoed"),
    ],
)
def test_each_further_clause_names_its_failure(name, change, start):
    value = VALUES[name]()
    change(value)

    failures = CHECKS[name](copy.deepcopy(value))

    assert [failure for failure in failures if failure.startswith(start)] != [], failures
