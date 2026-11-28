from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")})


@pytest.fixture
def client(settings: Settings):
    app = build_app(settings)

    def run(args: list[str], input: str | None = None):
        return CliRunner().invoke(app.cli, args, obj=app, input=input)
    return run
