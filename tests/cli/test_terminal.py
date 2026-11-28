import json

import pytest
import typer

from unlit.cli.terminal import fail, render, show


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
