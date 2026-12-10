"""Integration: measuring the merge in a worktree, answered as a result through the controller."""

import pytest

from tests.modules.workflow.application.services.integrate_answers import MARKED, PLAIN, finished, in_progress
from tests.modules.workflow.application.services.integrate_answers import status as merge_status
from tests.modules.workflow.application.wired import WT, wired
from unlit.modules.workflow.contract import GitFailed, MeasureMerge, MergeMeasured
from unlit.modules.workflow.domain.errors import GitError

STATUS_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git",
                        argv=list(merge_status(str(WT))), exit_code=128)

MEASURES = [
    pytest.param((in_progress(str(WT)), {"a.js": MARKED}), MeasureMerge(WT), MergeMeasured(True, "UU a.js\n", ("a.js",)),
                 id="a merge in progress is measured with its marked file"),
    pytest.param((finished(str(WT)), {"a.js": PLAIN}), MeasureMerge(WT), MergeMeasured(False, "", ()),
                 id="a finished merge leaves nothing to report"),
    pytest.param(({**finished(str(WT)), merge_status(str(WT)): STATUS_BROKE}, {"a.js": PLAIN}), MeasureMerge(WT),
                 GitFailed(str(STATUS_BROKE), 128),
                 id="a failing status is a git failure"),
]


@pytest.mark.parametrize("given, when, then", MEASURES)
def test_measure_merge(given, when, then):
    answers, touched = given
    w = wired(git=answers, files={WT / name: body for name, body in touched.items()})

    assert w.workflow.measure_merge(when) == then


def test_measure_merge_lets_an_unreadable_touched_file_propagate():
    unreadable = WT / "a.js"
    w = wired(git=in_progress(str(WT)), files={unreadable: MARKED})
    unreadable.chmod(0o000)
    try:
        with pytest.raises(PermissionError):
            w.workflow.measure_merge(MeasureMerge(WT))
    finally:
        unreadable.chmod(0o644)
