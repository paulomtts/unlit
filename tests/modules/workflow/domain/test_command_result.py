"""Unit: `CommandResult`, the record of a finished command."""

import dataclasses

import pytest

from unlit.modules.workflow.domain.command_result import CommandResult


def test_a_command_result_is_a_frozen_value():
    result = CommandResult(2, "out\n", "err\n")
    assert [field.name for field in dataclasses.fields(CommandResult)] == ["exit_code", "stdout", "stderr"]
    assert (result.exit_code, result.stdout, result.stderr) == (2, "out\n", "err\n")
    assert result == CommandResult(exit_code=2, stdout="out\n", stderr="err\n")
    assert result != CommandResult(exit_code=0, stdout="out\n", stderr="err\n")
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.exit_code = 0
