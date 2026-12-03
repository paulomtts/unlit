"""Unit: how a finished command's output is read: its last line, its flattened text, its diagnostic, its exit label."""

import pytest

from unlit.modules.workflow.application.logic.command_output import (
    ELLIPSIS,
    NO_OUTPUT,
    command_diagnostic,
    exit_label,
    last_line,
    plain_text,
)


def test_last_line_is_the_last_non_empty_trimmed_line():
    assert last_line("mise tools: python@3.12\n  42 passed  \n\n") == "42 passed"


@pytest.mark.parametrize("text, line", [
    pytest.param("", "", id="the empty string has no line"),
    pytest.param("   \n\t\n", "", id="whitespace lines have no line"),
    pytest.param(None, "", id="none has no line"),
])
def test_last_line_is_empty_for_empty_whitespace_and_none(text, line):
    assert last_line(text) == line


def test_last_line_drops_the_carriage_return_of_crlf_output():
    assert last_line("first\r\nsecond\r\n") == "second"


def test_plain_text_strips_ansi_sequences_and_control_characters():
    assert plain_text("\x1b[31mred\x1b[0m\tfail\x07") == "red fail"
    assert plain_text("a\r\n\t\x00b") == "a b"


@pytest.mark.parametrize("text, cap, flat", [
    pytest.param("x" * 301, {"max_chars": 300}, "x" * 300 + ELLIPSIS, id="one past the cap is cut with one ellipsis"),
    pytest.param("x" * 300, {"max_chars": 300}, "x" * 300, id="exactly at the cap is kept whole"),
    pytest.param("y" * 400, {}, "y" * 300 + ELLIPSIS, id="the default cap is three hundred"),
])
def test_plain_text_truncates_past_the_cap_with_one_ellipsis(text, cap, flat):
    assert plain_text(text, **cap) == flat


def test_plain_text_is_the_empty_string_for_none():
    assert plain_text(None) == ""


def test_command_diagnostic_prefers_the_last_stderr_line():
    assert command_diagnostic("out line", "boom: failed\n", "fallback") == "boom: failed"


def test_command_diagnostic_falls_back_to_stdout_when_stderr_is_blank():
    assert command_diagnostic("banner\nERROR: 3 lint problems\n", "  \n", "fallback") == "ERROR: 3 lint problems"


def test_command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank():
    assert command_diagnostic("", "", "./gate.sh exited with code 2") == "./gate.sh exited with code 2"


@pytest.mark.parametrize("stdout, stderr, fallback, diagnostic", [
    pytest.param("", "", "   ", NO_OUTPUT, id="a blank fallback gives no output"),
    pytest.param(None, None, None, NO_OUTPUT, id="all none gives no output"),
])
def test_command_diagnostic_never_returns_an_empty_string(stdout, stderr, fallback, diagnostic):
    assert command_diagnostic(stdout, stderr, fallback) == diagnostic


@pytest.mark.parametrize("exit_code, label", [
    pytest.param(0, "exit 0", id="zero is a plain exit not a signal"),
    pytest.param(1, "exit 1", id="one"),
    pytest.param(2, "exit 2", id="two"),
    pytest.param(300, "exit 300", id="an out of range code is shown as given"),
])
def test_exit_label_formats_codes_verbatim(exit_code, label):
    assert exit_label(exit_code) == label


@pytest.mark.parametrize("exit_code, label", [
    pytest.param(-9, "exit -9 (signal SIGKILL)", id="sigkill"),
    pytest.param(-15, "exit -15 (signal SIGTERM)", id="sigterm"),
    pytest.param(-11, "exit -11 (signal SIGSEGV)", id="sigsegv"),
])
def test_exit_label_names_the_signal_of_a_negative_code(exit_code, label):
    assert exit_label(exit_code) == label


def test_exit_label_falls_back_to_the_bare_number_for_an_unknown_signal():
    assert exit_label(-200) == "exit -200 (signal 200)"
