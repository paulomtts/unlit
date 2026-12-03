"""Unit: how a verification suite reports a command."""

import pytest

from unlit.modules.workflow.application.logic.suite_report import (
    DETAIL_MAX,
    display,
    failure_detail,
    green_row,
    log_section,
    red_row,
)
from unlit.modules.workflow.domain.command_result import CommandResult

ANSI_ES = CommandResult(1, "", "\x1b[31m" + "E" * 400 + "\x1b[0m")
LONG_PS = CommandResult(2, "\x1b[32m" + "P" * 5000 + "\x1b[0m", "")


@pytest.mark.parametrize("command, argv, shown", [
    pytest.param("uv run pytest -k 'not slow'", ["uv", "run", "pytest", "-k", "not slow"], "uv run pytest -k 'not slow'",
                 id="a string is shown as given"),
    pytest.param(("fake", "suite"), ["fake", "suite"], "fake suite", id="a tuple is its argv joined"),
    pytest.param(["fake", "suite"], ["fake", "suite"], "fake suite", id="a list is its argv joined"),
])
def test_display(command, argv, shown):
    assert display(command, argv) == shown


def test_a_green_row_has_exactly_three_keys():
    row = green_row(("fake", "suite"), CommandResult(0, "banner\n\x1b[32m7 passed\x1b[0m\n", "warn\n"))
    assert row == {"command": ("fake", "suite"), "ok": True, "tail": "7 passed"}
    assert list(row) == ["command", "ok", "tail"]
    assert isinstance(row["command"], tuple)


@pytest.mark.parametrize("result, tail", [
    pytest.param(ANSI_ES, "exit 1 — " + "E" * 291 + "…", id="ansi and an over-long stderr line"),
    pytest.param(CommandResult(-11, "", "Segmentation fault\n"), "exit -11 (signal SIGSEGV) — Segmentation fault", id="a signal code"),
    pytest.param(CommandResult(-200, "", ""), "exit -200 (signal 200) — no output", id="an unknown signal, silent"),
    pytest.param(LONG_PS, "exit 2 — " + "P" * 291 + "…", id="an over-long stdout line"),
    pytest.param(CommandResult(1, "7 passed\n", "DeprecationWarning: old API\n"), "exit 1 — DeprecationWarning: old API",
                 id="stderr beats a green stdout"),
    pytest.param(CommandResult(1, "", "boom  \r\n\r\n"), "exit 1 — boom", id="crlf"),
    pytest.param(CommandResult(300, "", "weird\n"), "exit 300 — weird", id="an out of range code"),
])
def test_a_red_row_leads_with_the_exit_label(result, tail):
    row = red_row("fake-suite", result)
    assert row == {"command": "fake-suite", "ok": False, "exit_code": result.exit_code, "tail": tail}
    assert list(row) == ["command", "ok", "exit_code", "tail"]


def test_failure_detail_is_capped_at_six_hundred():
    whole = failure_detail("fake-linter", ANSI_ES)
    capped = failure_detail("fake-suite", LONG_PS)
    assert whole == "verification failed: fake-linter — exit 1 — " + "E" * 400
    assert capped == "verification failed: fake-suite — exit 2 — " + "P" * 557 + "…"
    assert (DETAIL_MAX, len(capped), "\x1b" in capped) == (600, 601, False)


@pytest.mark.parametrize("shown, exit_code, text, section", [
    pytest.param("first", 0, "no newline", "==> first (exit 0)\nno newline\n", id="text without a trailing newline gains one"),
    pytest.param("first", 0, "one\ntwo\n", "==> first (exit 0)\none\ntwo\n", id="text with a trailing newline is kept"),
    pytest.param("first", 0, "", "==> first (exit 0)\n", id="empty text is the header alone"),
    pytest.param("second", -9, "killed", "==> second (exit -9 (signal SIGKILL))\nkilled\n", id="a signal code in the header"),
])
def test_log_section(shown, exit_code, text, section):
    assert log_section(shown, exit_code, text) == section
