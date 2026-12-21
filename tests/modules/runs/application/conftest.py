"""Every test of `runs`' integration tier starts in an empty sandbox, with `git` reading no global or system
configuration (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`)."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    fresh_sandbox()
