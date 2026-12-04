import json
import os
import sys

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.main import main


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


def test_the_run_store_is_closed_even_when_closing_the_board_store_raises(settings, monkeypatch):
    app = build_app(settings)
    closed: list[str] = []
    real_close = app.run_store.close

    def failing_close() -> None:
        raise RuntimeError("cannot close the board store")

    def recording_close() -> None:
        closed.append("run_store")
        real_close()

    monkeypatch.setattr(app.store, "close", failing_close)
    monkeypatch.setattr(app.run_store, "close", recording_close)
    monkeypatch.setattr("unlit.bootstrap.main.build_app", lambda given: app)
    monkeypatch.setattr(sys, "argv", ["unlit", "--version"])
    monkeypatch.setenv("XDG_DATA_HOME", str(settings.data_dir.parent))
    with pytest.raises(RuntimeError, match="cannot close the board store"):
        main()
    assert closed == ["run_store"]


def test_the_program_reads_the_verify_json_once_and_no_command_inherits_it(settings, monkeypatch):
    app = build_app(settings)
    built_from = []

    def recording_build(given):
        built_from.append(given)
        return app

    monkeypatch.setattr("unlit.bootstrap.main.build_app", recording_build)
    monkeypatch.setattr(sys, "argv", ["unlit", "--version"])
    monkeypatch.setenv("XDG_DATA_HOME", str(settings.data_dir.parent))
    monkeypatch.setenv("UNLIT_VERIFY_JSON", '["uv run pytest"]')
    with pytest.raises(SystemExit) as stopped:
        main()
    assert (stopped.value.code, [given.verify_json for given in built_from], "UNLIT_VERIFY_JSON" in os.environ) == (
        0, ['["uv run pytest"]'], False,
    )


ARGV_VISIBLE = "argv: verification commands visible in the process command line"


def _refusing_exec(execs: list[list[str]]):
    def refused(path, args, env):
        execs.append(list(args))
        raise OSError("exec refused")

    return refused


def test_a_failed_reexec_leaves_the_argv_warning_on_the_app(settings, monkeypatch):
    app = build_app(settings)
    execs: list[list[str]] = []
    monkeypatch.setattr("unlit.bootstrap.main.build_app", lambda given: app)
    monkeypatch.setattr(os, "execve", _refusing_exec(execs))
    monkeypatch.setattr(sys, "argv", ["unlit", "run", "--verify", "x", "--help"])
    monkeypatch.setenv("XDG_DATA_HOME", str(settings.data_dir.parent))

    with pytest.raises(SystemExit):
        main()

    assert (app.argv_warnings, [args[1:] for args in execs]) == (
        (ARGV_VISIBLE,), [["unlit", "run", "--verify-from-env", "--help"]],
    )


def test_a_command_with_no_verify_is_never_reexecuted(settings, monkeypatch):
    app = build_app(settings)
    execs: list[list[str]] = []
    monkeypatch.setattr("unlit.bootstrap.main.build_app", lambda given: app)
    monkeypatch.setattr(os, "execve", _refusing_exec(execs))
    monkeypatch.setattr(sys, "argv", ["unlit", "--version"])
    monkeypatch.setenv("XDG_DATA_HOME", str(settings.data_dir.parent))

    with pytest.raises(SystemExit) as stopped:
        main()

    assert (stopped.value.code, app.argv_warnings, execs) == (0, (), [])


def test_a_built_app_has_no_argv_warning(settings):
    assert build_app(settings).argv_warnings == ()
