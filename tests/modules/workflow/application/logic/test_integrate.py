import pytest

from unlit.modules.workflow.application.logic.integrate import (
    first_line,
    listed_lines,
    merge_result,
    required_tip,
    says_already_up_to_date,
)

SHA = "0123456789abcdef0123456789abcdef01234567"


@pytest.mark.parametrize("value, expected", [
    pytest.param("m5/story-a", "m5/story-a", id="a ref is returned as given"),
    pytest.param(SHA, SHA, id="a sha is returned as given"),
    pytest.param("", ValueError("merge_tip needs a non-empty tip ref, got ''"), id="empty"),
    pytest.param("   ", ValueError("merge_tip needs a non-empty tip ref, got '   '"), id="blank"),
    pytest.param(None, ValueError("merge_tip needs a non-empty tip ref, got None"), id="none"),
    pytest.param(7, ValueError("merge_tip needs a non-empty tip ref, got 7"), id="a number"),
])
def test_required_tip(value, expected):
    try:
        outcome: object = required_tip(value)
    except ValueError as error:
        outcome = error

    if isinstance(expected, ValueError):
        assert (type(outcome), str(outcome)) == (ValueError, str(expected))
    else:
        assert outcome is value


def test_merge_result_has_every_key_in_order_with_defaults():
    files = ("a.js", "b.js")

    plain = merge_result(created=True)
    full = merge_result(created=False, conflict=True, files=files, merged="m5/story-a", already_merged=True, detail="why")

    assert list(plain.items()) == [("created", True), ("conflict", False), ("files", []), ("merged", None),
                                   ("already_merged", False), ("detail", "")]
    assert list(full.items()) == [("created", False), ("conflict", True), ("files", ["a.js", "b.js"]),
                                  ("merged", "m5/story-a"), ("already_merged", True), ("detail", "why")]
    assert type(full["files"]) is list


@pytest.mark.parametrize("output, says", [
    pytest.param("Already up to date.\n", True, id="already up to date"),
    pytest.param("Already up-to-date.\n", True, id="already up-to-date"),
    pytest.param("ALREADY UP TO DATE\n", True, id="upper case"),
    pytest.param("Merge made by the 'ort' strategy.\n a.js | 2 +-\n", False, id="a real merge"),
    pytest.param("", False, id="empty"),
])
def test_says_already_up_to_date(output, says):
    assert says_already_up_to_date(output) is says


@pytest.mark.parametrize("output, lines", [
    pytest.param("a.js\nb.js\n", ["a.js", "b.js"], id="one name per line in order"),
    pytest.param("\n  b.js  \n\n a.js\n\n", ["b.js", "a.js"], id="blank lines and surrounding space are dropped"),
    pytest.param("", [], id="empty"),
])
def test_listed_lines(output, lines):
    assert listed_lines(output) == lines


@pytest.mark.parametrize("text, line", [
    pytest.param("Auto-merging a.js\nCONFLICT (content): Merge conflict in a.js\n", "Auto-merging a.js", id="the first line"),
    pytest.param("\n   \n  Auto-merging a.js  \nmore\n", "Auto-merging a.js", id="leading blank lines are skipped"),
    pytest.param("\n  \n", "", id="all blank"),
])
def test_first_line(text, line):
    assert first_line(text) == line
