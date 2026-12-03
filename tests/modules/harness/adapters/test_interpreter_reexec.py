"""Unit: `InterpreterReexec` hands its `replace_process` the interpreter, the script and argv, and a plain environment."""
import io
import sys
from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import NoReturn

import pytest

from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec


class Execed(Exception):
    """Stands in for `replace_process` not returning: the stub raises it after recording its call."""


def test_exec_runs_the_interpreter_on_the_script_and_argv():
    seen: list[tuple[str, Sequence[str], Mapping[str, str]]] = []

    def stub(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
        seen.append((path, args, env))
        raise Execed

    environ = MappingProxyType({"UNLIT_VERIFY_JSON": '["x"]', "UNLIT_TEST_KEPT": "yes"})
    with pytest.raises(Execed):
        InterpreterReexec("/py", stub).exec(("/usr/bin/unlit", "run", "--verify-from-env", "--card", "c"), environ)
    ((path, args, env),) = seen
    assert (path, args, type(args), env, type(env)) == (
        "/py",
        ["/py", "/usr/bin/unlit", "run", "--verify-from-env", "--card", "c"],
        list,
        {"UNLIT_VERIFY_JSON": '["x"]', "UNLIT_TEST_KEPT": "yes"},
        dict,
    )


def test_an_exec_failure_propagates_as_os_error():
    def stub(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
        raise OSError("exec format error")

    with pytest.raises(OSError, match="exec format error"):
        InterpreterReexec("/py", stub).exec(["/usr/bin/unlit", "run", "--verify-from-env"], {"UNLIT_VERIFY_JSON": '["x"]'})


class FlushRecorder(io.StringIO):
    def __init__(self, events: list[str], name: str) -> None:
        super().__init__()
        self._events = events
        self._name = name

    def flush(self) -> None:
        self._events.append(f"flush {self._name}")


def test_the_output_buffered_so_far_is_flushed_before_the_process_is_replaced(monkeypatch: pytest.MonkeyPatch):
    events: list[str] = []
    monkeypatch.setattr(sys, "stdout", FlushRecorder(events, "stdout"))
    monkeypatch.setattr(sys, "stderr", FlushRecorder(events, "stderr"))

    def stub(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
        events.append("exec")
        raise Execed

    with pytest.raises(Execed):
        InterpreterReexec("/py", stub).exec(["/usr/bin/unlit"], {})
    assert events == ["flush stdout", "flush stderr", "exec"]


@pytest.mark.parametrize("error", [OSError("broken pipe"), ValueError("I/O operation on closed file")])
def test_a_stream_that_cannot_be_flushed_does_not_stop_the_exec(monkeypatch: pytest.MonkeyPatch, error: Exception):
    events: list[str] = []

    class Broken(io.StringIO):
        def flush(self) -> None:
            raise error

    monkeypatch.setattr(sys, "stdout", Broken())
    monkeypatch.setattr(sys, "stderr", FlushRecorder(events, "stderr"))

    def stub(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
        events.append("exec")
        raise Execed

    with pytest.raises(Execed):
        InterpreterReexec("/py", stub).exec(["/usr/bin/unlit"], {})
    assert events == ["flush stderr", "exec"]
