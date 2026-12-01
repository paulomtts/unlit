import os

import pytest

from tests.scenario.sandbox import GIT_VARIABLE_PREFIX, Sandbox, build_sandbox, write_git_config


@pytest.fixture(autouse=True)
def isolated_git_config(tmp_path, monkeypatch):
    for name in [name for name in os.environ if name.startswith(GIT_VARIABLE_PREFIX)]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(write_git_config(tmp_path / "test-gitconfig")))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def sandbox(tmp_path) -> Sandbox:
    return build_sandbox(tmp_path / "sandbox")
