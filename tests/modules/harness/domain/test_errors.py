import pytest

from unlit.modules.harness.domain.errors import IsolationUnavailableError, ProbeTimedOutError, UnsupportedLauncherError


def test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out():
    detail = "bwrap --bind / / --new-session true exited 1"
    error = IsolationUnavailableError("bwrap", detail)
    assert error.mode == "bwrap"
    assert error.detail == detail
    message = str(error)
    assert "bwrap" in message
    assert detail in message
    assert "--isolation none" in message
    assert isinstance(error, ValueError)
    assert message == (
        "isolation bwrap is unavailable: bwrap --bind / / --new-session true exited 1"
        " — pass --isolation none to run without it"
    )


def test_unsupported_launcher_names_the_mode_and_the_reason():
    error = UnsupportedLauncherError("container", reason="is a seam")

    assert (error.kind, error.reason, str(error)) == ("container", "is a seam", "launcher 'container': is a seam")
    assert isinstance(error, RuntimeError)


def test_unsupported_launcher_takes_the_reason_by_keyword_only():
    with pytest.raises(TypeError):
        UnsupportedLauncherError("container", "is a seam")


def test_probe_timed_out_names_the_seconds_and_is_a_timeout():
    error = ProbeTimedOutError(10.0)

    assert (error.seconds, str(error)) == (10.0, "probe timed out after 10s")
    assert (isinstance(error, TimeoutError), isinstance(error, OSError)) == (True, True)
