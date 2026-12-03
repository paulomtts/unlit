"""Unit: the pure `verify` cases of the steps seam recording, replayed against the output-reading rules."""

import json
from collections import Counter

import pytest

from tests.modules.workflow.verify_recording import CASES, TRANSLATED, Case, is_command, is_pure, is_suite, pure_cases
from unlit.modules.workflow.application.logic.command_output import command_diagnostic, exit_label, last_line, plain_text

FUNCTIONS = {"last_line": last_line, "plain_text": plain_text, "command_diagnostic": command_diagnostic, "exit_label": exit_label}


@pytest.mark.parametrize("case", pure_cases())
def test_a_pure_verify_call_answers_what_am_recorded(case: Case):
    answers = [{"returned": FUNCTIONS[step["call"]](**step["args"])} for step in case.given["do"]]
    assert (answers, case.raised, case.observed) == (case.returned, None, {})


def test_every_verify_case_is_accounted_for():
    pure = [case for case in CASES if is_pure(case)]
    others = [case for case in CASES if not is_pure(case)]
    first = Counter(case.given["do"][0]["call"] for case in pure)
    per_step = Counter(step["call"] for case in pure for step in case.given["do"])
    driven = [case.id for case in others if {step.get("call") for step in case.given["do"]} & {"run_suite", "run_command"}]
    assert (len(CASES), len({case.id for case in CASES}), len(pure), len(others)) == (119, 119, 17, 102)
    assert first == {"last_line": 3, "plain_text": 3, "command_diagnostic": 4, "exit_label": 7}
    assert per_step == {"last_line": 5, "plain_text": 5, "command_diagnostic": 5, "exit_label": 7}
    assert driven == [case.id for case in others]
    groups = [(is_pure(case), is_suite(case), is_command(case)) for case in CASES]
    assert Counter(groups) == {(True, False, False): 17, (False, True, False): 97, (False, False, True): 5}


def test_the_translation_renames_only_the_id_variables():
    recorded = json.dumps([[case.given, case.returned, case.observed] for case in CASES])
    translated = json.dumps([[case.given, case.returned, case.observed] for case in TRANSLATED])
    renamed = recorded.replace("AM_RUN_ID", "UNLIT_RUN_ID").replace("AM_CARD_ID", "UNLIT_CARD_ID")
    assert ("AM_RUN_ID" in recorded, "AM_CARD_ID" in recorded) == (True, True)
    assert ("AM_RUN_ID" in translated, "AM_CARD_ID" in translated) == (False, False)
    assert translated == renamed
    assert [(case.id, case.call, case.raised) for case in TRANSLATED] == [(case.id, case.call, case.raised) for case in CASES]
