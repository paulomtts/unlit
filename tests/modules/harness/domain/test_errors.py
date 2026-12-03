from pathlib import Path

from unlit.modules.harness.domain.errors import (
    IsolationUnavailableError,
    LockOrderError,
    LockTimeoutError,
    RunFolderUnavailableError,
)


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


def test_run_folder_unavailable_names_the_kind_and_the_message():
    error = RunFolderUnavailableError("FileExistsError", "x")
    assert (error.kind, error.message, str(error), isinstance(error, OSError)) == ("FileExistsError", "x", "FileExistsError: x", False)


def test_lock_timeout_names_the_path_and_the_wait():
    error = LockTimeoutError(Path("/x.lock"), 1.5)
    assert isinstance(error, RuntimeError)
    assert (error.path, error.timeout) == (Path("/x.lock"), 1.5)
    assert str(error) == "timed out after 1.5s waiting for the lock /x.lock"


def test_lock_order_is_a_runtime_error():
    assert issubclass(LockOrderError, RuntimeError)
    assert str(LockOrderError("/b.lock: this thread already holds ['/a.lock']")) == (
        "/b.lock: this thread already holds ['/a.lock']"
    )
