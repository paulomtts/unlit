from operator import methodcaller

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner, a_result
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.domain.command_result import CommandResult

GREEN = CommandResult(0, "fine\n", "")
RED = CommandResult(1, "", "boom\n")
SCRIPT = [(["red"], RED), ([], GREEN)]


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"directories": ["/wt"]}, methodcaller("is_directory", "/wt"), True, id="a known folder is a directory"),
    pytest.param({"directories": ["/wt"]}, methodcaller("is_directory", "/elsewhere"), False, id="an unknown path is not"),
    pytest.param({}, methodcaller("resolves", "ruff", "/wt"), True, id="a program resolves by default"),
    pytest.param({"unresolvable": ["no"]}, methodcaller("resolves", "no", "/wt"), False, id="an unresolvable program does not"),
    pytest.param({"answers": SCRIPT}, methodcaller("run", ["uv", "run", "red"], "/wt", None), RED, id="the first matching answer"),
    pytest.param({"answers": SCRIPT}, methodcaller("run", ["uv", "run"], "/wt", None), GREEN, id="an empty when matches any argv"),
])
def test_the_fake(given, when, then):
    port: CommandRunner = FakeCommandRunner(**given)
    assert when(port) == then


def test_the_fake_records_its_calls_and_copies_them():
    runner = FakeCommandRunner([([], GREEN)])
    port: CommandRunner = runner
    argv, overlay = ["a"], {"UNLIT_RUN_ID": "r-1"}
    port.run(argv, "/wt", overlay)
    port.run(["b"], "/wt", None)
    port.resolves("ruff", "/wt")
    argv.append("changed")
    overlay["UNLIT_CARD_ID"] = "changed"
    assert runner.calls == [(["a"], "/wt", {"UNLIT_RUN_ID": "r-1"}), (["b"], "/wt", None)]
    assert runner.resolved == [("ruff", "/wt")]


def test_the_fake_raises_a_scripted_error_and_refuses_an_unscripted_argv():
    missing = FileNotFoundError(2, "No such file or directory", "missing-cmd")
    port: CommandRunner = FakeCommandRunner([(["missing-cmd"], missing)])
    with pytest.raises(FileNotFoundError) as raised:
        port.run(["missing-cmd"], "/wt", None)
    with pytest.raises(AssertionError, match=r"^no scripted answer for \['other'\]$"):
        port.run(["other"], "/wt", None)
    assert raised.value is missing


@pytest.mark.parametrize("given, then", [
    pytest.param({}, CommandResult(0, "", ""), id="a silent pass by default"),
    pytest.param({"stdout": '{"findings": []}'}, CommandResult(0, '{"findings": []}', ""), id="printed text"),
    pytest.param({"returncode": 2}, CommandResult(2, "", ""), id="an exit code"),
])
def test_a_result_is_the_command_result_it_names(given, then):
    assert a_result(**given) == then


def test_a_list_answer_is_played_one_element_per_call_its_last_repeating():
    missing = FileNotFoundError(2, "No such file or directory", "suite")
    port: CommandRunner = FakeCommandRunner([(["suite"], [GREEN, missing, RED]), (["other"], GREEN)])
    first = port.run(["uv", "suite"], "/wt", None)
    other = port.run(["other"], "/wt", None)
    with pytest.raises(FileNotFoundError) as raised:
        port.run(["suite"], "/wt", None)
    rest = [port.run(["suite"], "/wt", None) for _ in range(2)]
    assert (first, other, raised.value, rest) == (GREEN, GREEN, missing, [RED, RED])
