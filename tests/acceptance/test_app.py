import json
import sys

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app


def _explained(app) -> tuple[int, bool, list[str]]:
    result = CliRunner().invoke(app.cli, ["profile", "explain", "run.isolation"], obj=app)
    document = json.loads(result.stdout)
    return result.exit_code, document["ok"], [key["name"] for key in document["data"]["keys"]]


def test_each_build_has_its_own_command_tree(settings):
    first, second = build_app(settings), build_app(settings)
    assert first.cli is not second.cli
    assert _explained(first) == _explained(second) == (0, True, ["run.isolation"])


def test_the_version_flag_answers_through_the_built_app(settings):
    app = build_app(settings)
    result = CliRunner().invoke(app.cli, ["--version"], obj=app)
    assert (result.exit_code, result.stdout) == (0, f"{app.version}\n")


@pytest.mark.parametrize("args, usage, described", [
    pytest.param(["--help"], "Usage: unlit [OPTIONS] COMMAND [ARGS]...", True, id="the root help (brd test_cli.py:31)"),
    pytest.param([], "Usage: unlit [OPTIONS] COMMAND [ARGS]...", True, id="no arguments (brd test_cli.py:37)"),
    pytest.param(["list", "--help"], "Usage: unlit list [OPTIONS]", False, id="a command's help"),
    pytest.param(["doc", "--help"], "Usage: unlit doc [OPTIONS] COMMAND [ARGS]...", False, id="a group's help"),
])
def test_the_help_names_the_program_unlit(settings, args, usage, described):
    app = build_app(settings)
    result = CliRunner().invoke(app.cli, args, obj=app)
    assert (usage in result.output, "Usage: root" in result.output, "A dark software factory." in result.output) == (
        True, False, described)


def test_a_usage_error_names_the_program_unlit(settings):
    app = build_app(settings)
    result = CliRunner().invoke(app.cli, ["add"], obj=app)
    assert (result.exit_code, result.stdout, "Usage: unlit add [OPTIONS]" in result.stderr,
            "Try 'unlit add --help' for help." in result.stderr) == (2, "", True, True)


def test_an_installed_script_shows_the_name_it_was_started_by(settings, monkeypatch, capsys):
    app = build_app(settings)
    monkeypatch.setattr(sys, "argv", ["/home/someone/.local/bin/un", "--help"])
    with pytest.raises(SystemExit) as stopped:
        app.cli(obj=app)
    shown = capsys.readouterr().out
    assert (stopped.value.code, "Usage: un [OPTIONS] COMMAND [ARGS]..." in shown, "Usage: unlit" in shown) == (0, True, False)
