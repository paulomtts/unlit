import math

import pytest

from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    exploration_output_gate,
    verification_gate,
)

REAL_SUMMARY = (
    "graph_canvas.js renderEdges (lines 228-253) needs a transparent hit-path emitted "
    "before the visible path, per issue #1296; graph_shell.css needs the matching "
    "cursor rule."
)
REAL_VERIFICATION = {"fullSuite": ["uv run pytest tests/unit -q", "uv run ruff check ."]}

SHORT = "exploration summary is implausibly short/placeholder for real findings on a subtask: "
NOT_AN_ARRAY = {"detail": "exploration did not return an array for verification.fullSuite"}
IMPLAUSIBLE = "exploration's verification.fullSuite contains an implausible command: "

NO_SUITE_HEAD = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask "
    "— Ship would run zero commands and still report success. "
)
NO_SUITE_TAIL = (
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed unverified on purpose."
)
NO_SUITE_FROM_EXPLORATION = {
    "blocked": "verification",
    "detail": NO_SUITE_HEAD + "Exploration found none in CLAUDE.md, the CI workflows, or the manifest." + NO_SUITE_TAIL,
}
NO_SUITE_FROM_CALLER = {
    "blocked": "verification",
    "detail": NO_SUITE_HEAD
    + "The caller passed an empty verification.fullSuite; the orchestrator discovers these from origin/<baseBranch>, "
    "so check that the base branch actually documents its test commands."
    + NO_SUITE_TAIL,
}


@pytest.mark.parametrize("suite_cmds, allow, caller_provided, verdict", [
    pytest.param(["npm test"], None, False, None, id="a discovered suite proceeds"),
    pytest.param([], None, False, NO_SUITE_FROM_EXPLORATION, id="an empty suite from exploration is a hard stop"),
    pytest.param([], None, True, NO_SUITE_FROM_CALLER, id="an empty suite from the caller names the caller"),
    pytest.param([], True, False, None, id="the opt-out exactly true lets an empty suite through"),
    pytest.param([], "true", False, NO_SUITE_FROM_EXPLORATION, id="the text true does not open the gate"),
    pytest.param([], 1, False, NO_SUITE_FROM_EXPLORATION, id="one does not open the gate"),
    pytest.param([], {}, False, NO_SUITE_FROM_EXPLORATION, id="an empty dict does not open the gate"),
    pytest.param([], "yes", False, NO_SUITE_FROM_EXPLORATION, id="the text yes does not open the gate"),
    pytest.param(["uv run pytest"], False, True, None, id="a suite proceeds though the opt-out is false and the caller provided"),
    pytest.param(["uv run pytest"], None, None, None, id="a suite proceeds though the other two are none"),
])
def test_verification_gate(suite_cmds, allow, caller_provided, verdict):
    assert verification_gate(suite_cmds, allow, caller_provided) == verdict


def test_a_suite_with_no_length_is_a_type_error():
    with pytest.raises(TypeError):
        verification_gate(None, True, False)


@pytest.mark.parametrize("explore, provided, verdict", [
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, None, None,
                 id="a real summary and a plausible suite pass"),
    pytest.param({"summary": "test", "verification": {"fullSuite": ["a"]}}, None, {"detail": SHORT + '"test"'},
                 id="the placeholder output is caught as a short summary"),
    pytest.param({"summary": "todo", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"todo"'},
                 id="todo is caught"),
    pytest.param({"summary": "TBD", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"TBD"'},
                 id="TBD is caught"),
    pytest.param({"summary": "n/a", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"n/a"'},
                 id="n/a is caught"),
    pytest.param({"summary": "None", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"None"'},
                 id="the word None is caught"),
    pytest.param({"summary": "placeholder", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"placeholder"'},
                 id="placeholder is caught"),
    pytest.param({"summary": "x" * 60, "verification": REAL_VERIFICATION}, None, None,
                 id="a summary of sixty characters passes"),
    pytest.param({"summary": "x" * 59, "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"' + "x" * 59 + '"'},
                 id="a summary of fifty-nine characters is short"),
    pytest.param({"summary": "  todo  ", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"todo"'},
                 id="a padded word is stripped before it is quoted"),
    pytest.param({"summary": " " * 100, "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '""'},
                 id="a long blank summary is short once stripped"),
    pytest.param(None, None, {"detail": SHORT + '""'}, id="no explore result is a short summary"),
    pytest.param({}, None, {"detail": SHORT + '""'}, id="an empty explore result is a short summary"),
    pytest.param({"summary": None}, None, {"detail": SHORT + '""'}, id="a none summary is a short summary"),
    pytest.param({"summary": 7}, None, {"detail": SHORT + '"7"'}, id="a number summary is rendered as text"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {}}, None, NOT_AN_ARRAY,
                 id="a verification without a suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY}, None, NOT_AN_ARRAY, id="no verification at all is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": "uv run pytest"}}, None, NOT_AN_ARRAY,
                 id="a string suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": {"0": "uv run pytest"}}}, None, NOT_AN_ARRAY,
                 id="a dict suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": 3}}, None, NOT_AN_ARRAY,
                 id="a number suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": None}}, None, NOT_AN_ARRAY,
                 id="a none suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": "uv run pytest"}}, None, NOT_AN_ARRAY,
                 id="a snake case string suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": {"0": "uv run pytest"}}}, None, NOT_AN_ARRAY,
                 id="a snake case dict suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": 3}}, None, NOT_AN_ARRAY,
                 id="a snake case number suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": None}}, None, NOT_AN_ARRAY,
                 id="a snake case none suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["make test", "make lint"]}},
                 {"fullSuite": ["make test", "make lint"]}, None,
                 id="the caller's suite returned unchanged passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {"fullSuite": ["make test", "make lint"]},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected ["make test","make lint"], got ["a"])'},
                 id="any change to the caller's suite is caught"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {"fullSuite": ["a"]}, None,
                 id="an implausible suite that matches the caller's exactly passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": []}}, {"note": "none found"}, None,
                 id="a caller mapping without a suite expects an empty list"),
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, {"note": "none found"},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected [], got ["uv run pytest tests/unit -q","uv run ruff check ."])'},
                 id="a caller mapping without a suite refuses a returned suite"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": [True]}}, {"fullSuite": [1]},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected [1], got [true])'},
                 id="true and one differ as json text"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, None, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="a single letter command is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", 3]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",3]'}, id="a number entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", None]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",null]'}, id="a none entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", ["uv run pytest"]]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",["uv run pytest"]]'}, id="a list entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", "  x  "]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest","  x  "]'}, id="a padded single letter entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", ""]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",""]'}, id="an empty entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": []}}, None, None,
                 id="an empty suite is not an implausible command"),
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, {}, None,
                 id="an empty caller mapping takes the plausibility branch and passes a real suite"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {}, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="an empty caller mapping takes the plausibility branch and refuses a single letter"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["uv run pytest", "uv run ruff check ."]}}, None, None,
                 id="a snake case suite passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["a"]}}, None, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="a snake case single letter command is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["uv run pytest"], "fullSuite": ["a"]}}, None, None,
                 id="the snake case suite wins when both spellings are present"),
])
def test_exploration_output_gate(explore, provided, verdict):
    assert exploration_output_gate(explore, provided) == verdict


def test_an_entry_json_cannot_encode_still_gets_a_verdict():
    verdict = exploration_output_gate({"summary": REAL_SUMMARY, "verification": {"fullSuite": [object()]}}, None)
    assert list(verdict) == ["detail"]
    assert verdict["detail"].startswith(IMPLAUSIBLE)


@pytest.mark.parametrize("word", [
    pytest.param("test", id="test is refused"),
    pytest.param("todo", id="todo is refused"),
    pytest.param("tbd", id="tbd is refused"),
    pytest.param("n/a", id="n/a is refused"),
    pytest.param("na", id="na is refused"),
    pytest.param("none", id="none is refused"),
    pytest.param("placeholder", id="placeholder is refused"),
    pytest.param("unknown", id="unknown is refused"),
])
def test_a_placeholder_word_is_refused_in_any_case_and_padding(word):
    assert exploration_output_gate({"summary": word, "verification": REAL_VERIFICATION}, None) == {"detail": SHORT + f'"{word}"'}
    assert exploration_output_gate({"summary": word.upper(), "verification": REAL_VERIFICATION}, None) == {
        "detail": SHORT + f'"{word.upper()}"'
    }
    assert exploration_output_gate({"summary": f"  {word}  ", "verification": REAL_VERIFICATION}, None) == {
        "detail": SHORT + f'"{word}"'
    }


def test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor():
    assert PLACEHOLDER_SUMMARIES == frozenset({"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"})
    assert max(map(len, PLACEHOLDER_SUMMARIES)) < MIN_SUMMARY_LENGTH == 60


@pytest.mark.parametrize("value, count", [
    pytest.param(3, 3, id="three is three"),
    pytest.param(0, 0, id="zero is zero"),
    pytest.param(-2, -2, id="a negative number is itself"),
    pytest.param(1.5, 1.5, id="a fraction is itself"),
    pytest.param("3", 3, id="the text three is three"),
    pytest.param(" 3 ", 3, id="padded text is stripped"),
    pytest.param("3.0", 3, id="a decimal text is parsed"),
    pytest.param("+3", 3, id="a signed text is parsed"),
    pytest.param("\t3\n", 3, id="tabs and newlines are stripped"),
    pytest.param("1e3", 1000, id="an exponent is parsed"),
    pytest.param(math.inf, math.inf, id="infinity is itself"),
    pytest.param(".5", 0.5, id="a leading point is parsed"),
])
def test_count_of(value, count):
    assert count_of(value) == count


@pytest.mark.parametrize("value", [
    pytest.param(None, id="none is not a count"),
    pytest.param("", id="empty text is not a count"),
    pytest.param("   ", id="blank text is not a count"),
    pytest.param("three", id="a word is not a count"),
    pytest.param([], id="a list is not a count"),
    pytest.param({}, id="a dict is not a count"),
    pytest.param(object(), id="an object is not a count"),
    pytest.param(b"3", id="bytes are not a count"),
    pytest.param(3j, id="a complex number is not a count"),
    pytest.param(True, id="true is not a count"),
    pytest.param(False, id="false is not a count"),
    pytest.param("1_0", id="an underscore number is not a count"),
    pytest.param("٣", id="an arabic-indic digit is not a count"),
    pytest.param("inf", id="the text inf is not a count"),
    pytest.param("Infinity", id="the text Infinity is not a count"),
    pytest.param("nan", id="the text nan is not a count"),
    pytest.param("0x10", id="a hex number is not a count"),
    pytest.param("1,0", id="a comma number is not a count"),
])
def test_an_unusable_count_is_nan_never_zero(value):
    assert math.isnan(count_of(value))
