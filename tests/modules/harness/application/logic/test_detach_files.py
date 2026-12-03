"""Unit: the names of a detached run's files and the text of its report."""
from pathlib import Path

import pytest

from unlit.modules.harness.application.logic.detach_files import (
    BOARD_LOG_SUFFIX,
    BOARD_REPORT_SUFFIX,
    REPORT_NAME,
    RUN_LOG_NAME,
    board_files,
    report_text,
    run_files,
)
from unlit.modules.harness.domain.errors import UnsafeNameError

STEM = "20261004T090000Z-" + "ab" * 32


def test_the_names_are_the_detach_ones():
    assert (RUN_LOG_NAME, REPORT_NAME, BOARD_LOG_SUFFIX, BOARD_REPORT_SUFFIX) == ("run.log", "report.json", ".log", ".report.json")


def test_run_files_are_the_log_and_report_in_the_run_folder():
    assert run_files(Path("/d/runs/R")) == (Path("/d/runs/R/run.log"), Path("/d/runs/R/report.json"))


def test_board_files_are_the_stem_with_each_suffix():
    assert board_files(Path("/d/boards"), STEM) == (Path(f"/d/boards/{STEM}.log"), Path(f"/d/boards/{STEM}.report.json"))


def test_report_text_ends_with_one_newline():
    assert (report_text('{"ok":true}'), report_text("")) == ('{"ok":true}\n', "\n")


@pytest.mark.parametrize("stem", ["../x", "a/b", "/etc/x", "", ".", ".."])
def test_a_stem_that_is_not_one_path_component_is_refused(stem):
    with pytest.raises(UnsafeNameError, match="is not a single path component"):
        board_files(Path("/d/boards"), stem)
