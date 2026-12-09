import json
import re

import pytest

from unlit.modules.workflow.application.logic.findings import (
    FINDINGS_SHOWN,
    check_report,
    finding_rows,
    findings_brief,
    read_findings,
)

COMMAND = "uv run lint --json"
PROTECTED = {"unlit.toml": "ab"}
REPORT_KEYS = ["clean", "count", "findings", "detail", "protected"]


def document(*entries):
    return json.dumps({"findings": list(entries)})


def expected_row(message, **values):
    return {"message": message, "file": None, "line": None, "rule": None, "fix": None, "hint": None} | values


def brief_row(message, **values):
    return {"command": COMMAND} | expected_row(message, **values)


def numbered_rows(count):
    return [brief_row(f"finding {number}") for number in range(1, count + 1)]


@pytest.mark.parametrize("stdout, rows", [
    pytest.param(document({"message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": "remove it",
                           "hint": "see the docs"}),
                 [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": "remove it",
                   "hint": "see the docs"}],
                 id="every key given is read into the row"),
    pytest.param(document({"message": "unused import"}), [expected_row("unused import")],
                 id="a message alone leaves the other five none"),
    pytest.param(document({"message": "unused import", "file": None, "line": None, "rule": None, "fix": None, "hint": None}),
                 [expected_row("unused import")], id="null for each optional key is none"),
    pytest.param(json.dumps({"tool": "lint", "findings": [{"message": "unused import", "severity": "high"}]}),
                 [expected_row("unused import")], id="unknown keys at the top and in an entry are ignored"),
    pytest.param('{"findings": []}', [], id="an empty findings list reads as no rows"),
    pytest.param(' \n{"findings": [{"message": "unused import"}]}\n\t', [expected_row("unused import")],
                 id="whitespace around the object is allowed"),
    pytest.param(document({"message": "first"}, {"message": "second"}), [expected_row("first"), expected_row("second")],
                 id="two entries are two rows in document order"),
    pytest.param(document({"message": "  unused import  "}), [expected_row("  unused import  ")],
                 id="a message with surrounding spaces is kept unchanged"),
    pytest.param(document({"message": "unused import", "file": ""}), [expected_row("unused import", file="")],
                 id="an empty file is kept as the empty string"),
    pytest.param(document({"message": "unused import", "line": 1}), [expected_row("unused import", line=1)],
                 id="line one is the lowest line read"),
])
def test_a_document_is_read(stdout, rows):
    assert read_findings(stdout) == rows


def test_a_row_has_the_keys_in_order():
    rows = read_findings(document({"hint": "h", "line": 2, "message": "unused import", "file": "a.py"}))
    assert list(rows[0]) == ["message", "file", "line", "rule", "fix", "hint"]


@pytest.mark.parametrize("stdout, reason", [
    pytest.param("", "the output is empty", id="empty output is refused as empty"),
    pytest.param(" \n\t", "the output is empty", id="whitespace only is refused as empty"),
    pytest.param("{", "the output is not JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)",
                 id="output that is not JSON is refused with the parser's message"),
    pytest.param("[]", "the output is an array, not an object", id="a top-level array is refused"),
    pytest.param('"text"', "the output is a string, not an object", id="a top-level string is refused"),
    pytest.param("3", "the output is a number, not an object", id="a top-level number is refused"),
    pytest.param("true", "the output is a boolean, not an object", id="a top-level boolean is refused"),
    pytest.param("null", "the output is null, not an object", id="a top-level null is refused without an article"),
    pytest.param('{"result": []}', 'it has no "findings" key', id="an object without findings is refused"),
    pytest.param('{"findings": null}', '"findings" is null, not a list', id="null findings are refused"),
    pytest.param('{"findings": {}}', '"findings" is an object, not a list', id="findings that are an object are refused"),
    pytest.param('{"findings": "none"}', '"findings" is a string, not a list', id="findings that are a string are refused"),
    pytest.param(document("unused import"), "finding 1 is a string, not an object", id="an entry that is a string is refused"),
    pytest.param(document(["unused import"]), "finding 1 is an array, not an object", id="an entry that is an array is refused"),
    pytest.param(document({}), 'finding 1 has no "message"', id="an entry without a message is refused"),
    pytest.param(document({"message": None}), 'finding 1 has no "message"', id="a null message is refused as missing"),
    pytest.param(document({"message": 3}), 'finding 1: "message" is a number, not a string',
                 id="a message that is a number is refused"),
    pytest.param(document({"message": ""}), 'finding 1: "message" is blank', id="an empty message is refused as blank"),
    pytest.param(document({"message": "  "}), 'finding 1: "message" is blank', id="a message of spaces is refused as blank"),
    pytest.param(document({"message": "m", "file": 3}), 'finding 1: "file" is a number, not a string',
                 id="a file that is a number is refused"),
    pytest.param(document({"message": "m", "rule": []}), 'finding 1: "rule" is an array, not a string',
                 id="a rule that is an array is refused"),
    pytest.param(document({"message": "m", "fix": {}}), 'finding 1: "fix" is an object, not a string',
                 id="a fix that is an object is refused"),
    pytest.param(document({"message": "m", "hint": 1}), 'finding 1: "hint" is a number, not a string',
                 id="a hint that is a number is refused"),
    pytest.param(document({"message": "m", "hint": False}), 'finding 1: "hint" is a boolean, not a string',
                 id="a hint that is a boolean is refused"),
    pytest.param(document({"message": "m", "line": True}), 'finding 1: "line" is a boolean, not an integer',
                 id="a line of true is refused, not read as one"),
    pytest.param(document({"message": "m", "line": False}), 'finding 1: "line" is a boolean, not an integer',
                 id="a line of false is refused, not read as zero"),
    pytest.param(document({"message": "m", "line": 1.5}), 'finding 1: "line" is a number, not an integer',
                 id="a fractional line is refused"),
    pytest.param(document({"message": "m", "line": 12.0}), 'finding 1: "line" is a number, not an integer',
                 id="a line written with a decimal point is refused"),
    pytest.param('{"findings": [{"message": "m", "line": NaN}]}', 'finding 1: "line" is a number, not an integer',
                 id="a line of NaN is refused"),
    pytest.param(document({"message": "m", "line": "3"}), 'finding 1: "line" is a string, not an integer',
                 id="a line that is a string is refused"),
    pytest.param(document({"message": "m", "line": 0}), 'finding 1: "line" is 0, not 1 or more', id="line zero is refused"),
    pytest.param(document({"message": "m", "line": -2}), 'finding 1: "line" is -2, not 1 or more',
                 id="a negative line is refused"),
    pytest.param(document({}, {"message": 3}), 'finding 1 has no "message"', id="the first bad entry decides"),
    pytest.param(document({"message": "m"}, {"message": "m", "line": 0}), 'finding 2: "line" is 0, not 1 or more',
                 id="a bad second entry is named by its position"),
    pytest.param(document({"message": "m", "hint": 1, "line": 0, "file": 2}), 'finding 1: "file" is a number, not a string',
                 id="within an entry the file is checked before the line and the hint"),
    pytest.param(document({"line": 0}), 'finding 1 has no "message"', id="within an entry the message is checked first"),
])
def test_what_is_not_a_document_is_refused(stdout, reason):
    with pytest.raises(ValueError, match=rf"\A{re.escape(reason)}\Z"):
        read_findings(stdout)


@pytest.mark.parametrize("stdout", [
    pytest.param("[" * 100_000, id="nesting too deep to parse is refused as not JSON"),
    pytest.param('{"findings": [{"message": "m", "line": ' + "1" * 5000 + "}]}",
                 id="an integer too long to parse is refused as not JSON"),
])
def test_what_the_parser_cannot_read_is_refused_as_not_json(stdout):
    with pytest.raises(ValueError, match=r"\Athe output is not JSON: \S"):
        read_findings(stdout)


def test_finding_rows_puts_the_command_first():
    findings = [expected_row("first", file="a.py", line=3), {"message": "second", "rule": "F401"}]
    rows = finding_rows(COMMAND, findings)
    assert rows == [
        {"command": COMMAND, "message": "first", "file": "a.py", "line": 3, "rule": None, "fix": None, "hint": None},
        {"command": COMMAND, "message": "second", "file": None, "line": None, "rule": "F401", "fix": None, "hint": None},
    ]
    assert list(rows[1]) == ["command", "message", "file", "line", "rule", "fix", "hint"]
    assert findings == [expected_row("first", file="a.py", line=3), {"message": "second", "rule": "F401"}]
    assert finding_rows(COMMAND, []) == []


@pytest.mark.parametrize("row, line", [
    pytest.param(brief_row("unused import", file="a.py", line=3), "- a.py:3: unused import", id="a file and a line lead the line"),
    pytest.param(brief_row("unused import", file="a.py"), "- a.py: unused import", id="a file alone leads the line"),
    pytest.param(brief_row("unused import", line=3), "- unused import", id="a line without a file prints no location"),
    pytest.param(brief_row("unused import"), "- unused import", id="neither file nor line prints the message alone"),
    pytest.param(brief_row("unused import", file="a.py", line=3, rule="F401"), "- a.py:3: unused import [F401]",
                 id="a rule follows the message in brackets"),
    pytest.param(brief_row("unused import", fix="remove it"), "- unused import Fix: remove it", id="a fix follows the message"),
    pytest.param(brief_row("unused import", file="a.py", line=3, rule="F401", fix="remove it"),
                 "- a.py:3: unused import [F401] Fix: remove it", id="a rule comes before a fix"),
    pytest.param(brief_row("unused import", file="  ", line=3, rule="", fix=" "), "- unused import",
                 id="a blank file, rule and fix are not given"),
    pytest.param(brief_row("unused import", rule=" F401 "), "- unused import [ F401 ]", id="a given value is printed unchanged"),
    pytest.param(brief_row("unused import", hint="see the docs"), "- unused import", id="the hint is not printed"),
])
def test_a_brief_line(row, line):
    assert findings_brief([row]).split("\n")[1] == line


def test_the_brief_shows_twenty():
    lines = findings_brief(numbered_rows(20)).split("\n")
    assert FINDINGS_SHOWN == 20
    assert (len(lines), lines[1], lines[-1]) == (21, "- finding 1", "- finding 20")


@pytest.mark.parametrize("count, more", [
    pytest.param(21, "... and 1 more.", id="one row past twenty is one more"),
    pytest.param(45, "... and 25 more.", id="forty-five rows are twenty-five more"),
])
def test_the_brief_says_how_many_more(count, more):
    lines = findings_brief(numbered_rows(count)).split("\n")
    assert (len(lines), lines[-2], lines[-1]) == (22, "- finding 20", more)


@pytest.mark.parametrize("where, last", [
    pytest.param(None, "- finding 1", id="no folder prints no last line"),
    pytest.param("", "- finding 1", id="an empty folder prints no last line"),
    pytest.param("  ", "- finding 1", id="a blank folder prints no last line"),
    pytest.param("a/b", "All of them: a/b/findings.json", id="a folder is named as the last line"),
    pytest.param("a/b/", "All of them: a/b/findings.json", id="a trailing slash is not doubled"),
])
def test_the_brief_names_the_folder_only_when_given(where, last):
    assert findings_brief(numbered_rows(1), where).split("\n")[-1] == last


def test_the_folder_comes_after_how_many_more():
    lines = findings_brief(numbered_rows(21), "a/b").split("\n")
    assert lines[-2:] == ["... and 1 more.", "All of them: a/b/findings.json"]


@pytest.mark.parametrize("count, head", [
    pytest.param(1, "1 finding(s) from the check:", id="one row is counted"),
    pytest.param(21, "21 finding(s) from the check:", id="rows past twenty are counted too"),
])
def test_the_brief_head_counts_every_row(count, head):
    assert findings_brief(numbered_rows(count)).split("\n")[0] == head


def test_a_clean_report():
    report = check_report([], PROTECTED, "d")
    assert report == {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": "ab"}}
    assert list(report) == REPORT_KEYS


def test_a_report_with_findings():
    rows = (brief_row("unused import", file="a.py", line=3, rule="F401"), brief_row("line too long"))
    report = check_report(rows, PROTECTED, "runs/x/check.1")
    assert list(report) == REPORT_KEYS
    assert report == {
        "clean": False,
        "count": 2,
        "findings": list(rows),
        "detail": findings_brief(rows, "runs/x/check.1"),
        "protected": {"unlit.toml": "ab"},
    }
    assert report["detail"] == (
        "2 finding(s) from the check:\n- a.py:3: unused import [F401]\n- line too long\nAll of them: runs/x/check.1/findings.json"
    )
