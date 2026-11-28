import json

import pytest
import typer

from unlit.cli.terminal import fail, show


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
