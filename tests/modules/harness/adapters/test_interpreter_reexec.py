"""Unit: `InterpreterReexec` hands its `replace_process` the interpreter, the script and argv, and a plain environment."""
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
