import copy
import io
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
import typer

from unlit.cli.terminal import (
    EXIT_ERROR,
    EXIT_ESCALATED,
    engine_fail,
    engine_report,
    engine_show,
    fail,
    one_of,
    refuse,
    render,
    show,
    silence_stdout,
    stream_fail,
    stream_line,
    whole_number,
    with_warnings,
)


def test_fail_exits_with_1_and_prints_the_error_as_one_line(capsys):
    with pytest.raises(typer.Exit) as caught:
        fail("ProfileInvalid", "2 problems", pretty=False, problems=[{"key": "a"}])
    lines = capsys.readouterr().out.splitlines()
    assert caught.value.exit_code == 1 and len(lines) == 1 and json.loads(lines[0]) == {
        "ok": False,
        "error": {"type": "ProfileInvalid", "message": "2 problems", "problems": [{"key": "a"}]},
    }


def test_show_prints_the_data_as_one_line_and_raises_nothing(capsys):
    show({"path": "unlit.toml"}, pretty=False)
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and json.loads(lines[0]) == {"ok": True, "data": {"path": "unlit.toml"}}


def test_pretty_output_still_parses_and_spans_several_lines(capsys):
    show({"path": "unlit.toml"}, pretty=True)
    out = capsys.readouterr().out
    assert out.count("\n") > 1 and json.loads(out) == {"ok": True, "data": {"path": "unlit.toml"}}


def test_render_prints_the_envelope_as_one_line_of_default_json(capsys):
    render({"name": "café d'été"}, pretty=False)
    assert capsys.readouterr().out == '{"ok": true, "data": {"name": "caf\\u00e9 d\'\\u00e9t\\u00e9"}}\n'


def test_render_pretty_prints_the_python_text_of_the_data(capsys):
    render([{"id": "i", "name": "n"}], pretty=True)
    assert capsys.readouterr().out == "[{'id': 'i', 'name': 'n'}]\n"


def test_render_pretty_prints_an_empty_list_as_an_empty_line(capsys):
    render([], pretty=True)
    assert capsys.readouterr().out == "\n"


def test_refuse_prints_the_error_envelope_as_one_line_and_exits_with_1(capsys):
    with pytest.raises(typer.Exit) as caught:
        refuse("T", "m", pretty=False)
    assert (capsys.readouterr().out, caught.value.exit_code) == ('{"ok": false, "error": {"type": "T", "message": "m"}}\n', 1)


def test_refuse_escapes_non_ascii_in_the_message(capsys):
    with pytest.raises(typer.Exit):
        refuse("T", "café", pretty=False)
    assert capsys.readouterr().out == '{"ok": false, "error": {"type": "T", "message": "caf\\u00e9"}}\n'


def test_refuse_pretty_prints_the_type_and_the_message_and_exits_with_1(capsys):
    with pytest.raises(typer.Exit) as caught:
        refuse("CardNotFoundError", "no card", pretty=True)
    assert (capsys.readouterr().out, caught.value.exit_code) == ("Error (CardNotFoundError): no card\n", 1)


WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize("pretty, printed", [
    pytest.param(False, '{"data":{"a":"caf\\u00e9","b":"/r","t":"2026-10-07T12:00:00+00:00"},"ok":true}\n', id="compact"),
    pytest.param(
        True,
        '{\n  "data": {\n    "a": "caf\\u00e9",\n    "b": "/r",\n    "t": "2026-10-07T12:00:00+00:00"\n  },\n  "ok": true\n}\n',
        id="indented",
    ),
])
def test_engine_show_prints_am_s_envelope(capsys, pretty, printed):
    engine_show({"t": WHEN, "b": Path("/r"), "a": "café"}, pretty=pretty)
    assert capsys.readouterr().out == printed


@pytest.mark.parametrize("pretty, printed", [
    pytest.param(False, '{"error":{"message":"caf\\u00e9","type":"T"},"ok":false}\n', id="compact"),
    pytest.param(True, '{\n  "error": {\n    "message": "caf\\u00e9",\n    "type": "T"\n  },\n  "ok": false\n}\n', id="indented"),
])
def test_engine_fail_prints_the_error_envelope_and_exits_with_3(capsys, pretty, printed):
    with pytest.raises(typer.Exit) as caught:
        engine_fail("T", "café", pretty=pretty)
    assert (capsys.readouterr().out, caught.value.exit_code, EXIT_ERROR) == (printed, 3, 3)


def test_stream_line(capsys):
    stream_line({"text": "café\n", "path": Path("/x/stdout.log"), "offset": 3})
    assert capsys.readouterr().out == '{"offset":3,"path":"/x/stdout.log","text":"caf\\u00e9\\n"}\n'


def test_stream_fail(capsys):
    with pytest.raises(typer.Exit) as caught:
        stream_fail("logs", "m")
    captured = capsys.readouterr()
    assert (captured.out, captured.err, caught.value.exit_code) == ("", "unlit logs: m\n", 3)


def _no_descriptor(monkeypatch: pytest.MonkeyPatch) -> object:
    stream = io.StringIO()
    monkeypatch.setattr(sys, "stdout", stream)
    silence_stdout()
    stream.write("kept\n")
    return stream.getvalue()


def _a_pipe(monkeypatch: pytest.MonkeyPatch) -> object:
    read_end, write_end = os.pipe()
    stream = os.fdopen(write_end, "w")
    monkeypatch.setattr(sys, "stdout", stream)
    silence_stdout()
    stream.write("lost\n")
    stream.flush()
    stream.close()
    with os.fdopen(read_end, "rb") as reader:
        return reader.read()


@pytest.mark.parametrize("case, observed", [
    pytest.param(_no_descriptor, "kept\n", id="no-descriptor"),
    pytest.param(_a_pipe, b"", id="a-pipe"),
])
def test_silence_stdout(monkeypatch, case, observed):
    assert case(monkeypatch) == observed


def _exit_of(data: dict[str, object], pretty: bool) -> int:
    try:
        engine_report(data, pretty=pretty)
    except typer.Exit as stopped:
        return stopped.exit_code
    return 0


@pytest.mark.parametrize("data, pretty, printed, code", [
    pytest.param({"status": "done"}, False, '{"data":{"status":"done"},"ok":true}\n', 0, id="done"),
    pytest.param({"status": "stopped"}, False, '{"data":{"status":"stopped"},"ok":true}\n', 0, id="stopped"),
    pytest.param({"status": "escalated"}, False, '{"data":{"status":"escalated"},"ok":true}\n', 1, id="escalated"),
    pytest.param({"escalated": True}, False, '{"data":{"escalated":true},"ok":true}\n', 1, id="escalated-flag"),
    pytest.param({"escalated": False}, False, '{"data":{"escalated":false},"ok":true}\n', 0, id="escalated-false"),
    pytest.param({"escalated": "yes"}, False, '{"data":{"escalated":"yes"},"ok":true}\n', 0,
                 id="escalated-truthy-string"),
    pytest.param({"status": "escalated"}, True, '{\n  "data": {\n    "status": "escalated"\n  },\n  "ok": true\n}\n', 1,
                 id="pretty"),
])
def test_engine_report_prints_and_exits_by_the_report(capsys, data, pretty, printed, code):
    assert (_exit_of(data, pretty), capsys.readouterr().out, EXIT_ESCALATED) == (code, printed, 1)


@pytest.mark.parametrize("data, warnings, expected", [
    pytest.param({"status": "done", "warnings": ["a"]}, (), {"status": "done", "warnings": ["a"]}, id="no-warning"),
    pytest.param({"warnings": ["a"], "status": "done"}, ("b", "c"), {"warnings": ["a", "b", "c"], "status": "done"},
                 id="extended-in-order"),
    pytest.param({"status": "done"}, ("b",), {"status": "done", "warnings": ["b"]}, id="created-last"),
])
def test_with_warnings_appends_to_a_copy(data, warnings, expected):
    before = copy.deepcopy(data)

    answer = with_warnings(data, warnings)

    assert (answer, list(answer), answer is data, data) == (expected, list(expected), False, before)


def test_with_warnings_makes_a_new_list():
    data = {"warnings": ["a"]}

    answer = with_warnings(data, ("b",))

    assert (answer["warnings"] is data["warnings"], data["warnings"]) == (False, ["a"])


@pytest.mark.parametrize("value", ["auto", "none"])
def test_one_of_hands_back_a_choice_unchanged(value):
    assert one_of("auto", "bwrap", "unshare", "none")(value) == value


@pytest.mark.parametrize("value, message", [
    pytest.param("bogus", "'bogus' is not one of 'auto', 'bwrap', 'unshare', 'none'.", id="unknown"),
    pytest.param("AUTO", "'AUTO' is not one of 'auto', 'bwrap', 'unshare', 'none'.", id="case-matters"),
    pytest.param("", "'' is not one of 'auto', 'bwrap', 'unshare', 'none'.", id="empty"),
])
def test_one_of_refuses_another_value_naming_the_choices_in_order(value, message):
    with pytest.raises(typer.BadParameter) as caught:
        one_of("auto", "bwrap", "unshare", "none")(value)

    assert str(caught.value) == message


@pytest.mark.parametrize("value, number", [
    pytest.param("12", 12, id="positive"),
    pytest.param("0", 0, id="zero"),
    pytest.param("-1", -1, id="negative"),
])
def test_whole_number_reads_an_integer(value, number):
    assert whole_number(value) == number


@pytest.mark.parametrize("value", ["abc", "1.5", "", "two"])
def test_whole_number_refuses_anything_else_in_ams_words(value):
    with pytest.raises(typer.BadParameter) as caught:
        whole_number(value)

    assert str(caught.value) == f"{value!r} is not a valid int."
