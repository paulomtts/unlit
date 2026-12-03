import inspect
import typing
from pathlib import Path

import pytest

from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.outcome import Outcome


def test_the_launcher_call_shape_is_argv_then_three_keyword_only_arguments():
    parameters = inspect.signature(LauncherFn.__call__).parameters

    assert typing.get_protocol_members(LauncherFn) == {"__call__"}
    assert [(name, each.kind) for name, each in parameters.items()] == [
        ("self", inspect.Parameter.POSITIONAL_OR_KEYWORD),
        ("argv", inspect.Parameter.POSITIONAL_OR_KEYWORD),
        ("cwd", inspect.Parameter.KEYWORD_ONLY),
        ("timeout", inspect.Parameter.KEYWORD_ONLY),
        ("stdout_path", inspect.Parameter.KEYWORD_ONLY),
    ]
    assert typing.get_type_hints(LauncherFn.__call__) == {
        "argv": list[str], "cwd": Path, "timeout": float, "stdout_path": Path, "return": Outcome,
    }


def test_the_launcher_call_shape_is_not_runtime_checkable():
    with pytest.raises(TypeError):
        isinstance(object(), LauncherFn)
