"""Integration: measuring the merge in a worktree, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import step_parts
from tests.modules.workflow.application.services.integrate_answers import MARKED, PLAIN, finished, held, in_progress
from tests.modules.workflow.application.services.integrate_answers import status as merge_status
from tests.modules.workflow.application.services.worktree_answers import WT
from unlit.modules.workflow.contract import GitFailed, MeasureMerge, MergeMeasured
from unlit.modules.workflow.domain.errors import GitError

STATUS_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(merge_status()),
                        exit_code=128)

MEASURES = [
    pytest.param((in_progress(), {"a.js": MARKED}), MeasureMerge(Path(WT)), MergeMeasured(True, "UU a.js\n", ("a.js",)),
                 id="a merge in progress is measured with its marked file"),
    pytest.param((finished(), {"a.js": PLAIN}), MeasureMerge(Path(WT)), MergeMeasured(False, "", ()),
                 id="a finished merge leaves nothing to report"),
    pytest.param(({**finished(), merge_status(): STATUS_BROKE}, {"a.js": PLAIN}), MeasureMerge(Path(WT)),
                 GitFailed(str(STATUS_BROKE), 128),
                 id="a failing status is a git failure"),
]


@pytest.mark.parametrize("given, when, then", MEASURES)
def test_measure_merge(given, when, then):
    answers, touched = given
    assert step_parts(answers, held(touched)).controller.measure_merge(when) == then


def test_measure_merge_lets_an_unreadable_touched_file_propagate():
    unreadable = Path(WT) / "a.js"
    files = FakeFiles(files={unreadable: MARKED}, refused={unreadable: PermissionError(13, "Permission denied", str(unreadable))})

    with pytest.raises(PermissionError):
        step_parts(in_progress(), files).controller.measure_merge(MeasureMerge(Path(WT)))
