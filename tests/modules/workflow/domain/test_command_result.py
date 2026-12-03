"""Unit: `CommandResult`, the record of a finished command."""

import dataclasses

import pytest

from unlit.modules.workflow.domain.command_result import TIMED_OUT_EXIT_CODE, CommandResult


def test_a_command_result_is_a_frozen_value():
    result = CommandResult(2, "out\n", "err\n")
    assert [field.name for field in dataclasses.fields(CommandResult)] == ["exit_code", "stdout", "stderr"]
    assert (result.exit_code, result.stdout, result.stderr) == (2, "out\n", "err\n")
    assert result == CommandResult(exit_code=2, stdout="out\n", stderr="err\n")
    assert result != CommandResult(exit_code=0, stdout="out\n", stderr="err\n")
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.exit_code = 0


NOTICE = "unlit: timed out after {}; the command and what it started were killed\n"


@pytest.mark.parametrize("seconds, stderr, expected", [
    pytest.param(2.0, "", NOTICE.format("2s"), id="empty stderr"),
    pytest.param(2.0, "half\n", "half\n" + NOTICE.format("2s"), id="stderr ending in a newline"),
    pytest.param(2.0, "half", "half\n" + NOTICE.format("2s"), id="stderr without a newline"),
    pytest.param(0.5, "", NOTICE.format("0.5s"), id="a fraction of a second"),
    pytest.param(3600.0, "", NOTICE.format("3600s"), id="an hour"),
])
def test_a_timed_out_result_is_red_and_says_so(seconds, stderr, expected):
    result = CommandResult.timed_out(seconds, "partial\n", stderr)
    assert result == CommandResult(-9, "partial\n", expected)
    assert TIMED_OUT_EXIT_CODE == -9
