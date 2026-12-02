import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
import typer

from unlit.cli.terminal import EXIT_ERROR, engine_fail, engine_show, fail, refuse, render, show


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
    pytest.param(False, '{"data":{"a":"caf\\u00e9","b":"/r","t":"2026-10-07 12:00:00+00:00"},"ok":true}\n', id="compact"),
    pytest.param(
        True,
        '{\n  "data": {\n    "a": "caf\\u00e9",\n    "b": "/r",\n    "t": "2026-10-07 12:00:00+00:00"\n  },\n  "ok": true\n}\n',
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
