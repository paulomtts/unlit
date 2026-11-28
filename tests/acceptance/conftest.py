import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app


@pytest.fixture
def client():
    app = build_app()

    def run(args: list[str]):
        return CliRunner().invoke(app.cli, args, obj=app)
    return run
