import json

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
