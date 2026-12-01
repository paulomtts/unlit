"""The seam recording format on hand-built values: a good value, and each way one departs from the format."""

import copy

import pytest

from tests.scenario.recording import RECORDINGS_DIR
from tests.scenario.seam_recording import SEAMS_DIR, problems

SHA = "74cc2a0" + "0" * 33
"""A well-formed pin commit."""


def _seam():
    """A well-formed seam recording of the seam `x`: one case that returned, one that raised."""
    returned = {"id": "a", "call": "get_launcher", "given": {"kind": "direct"}, "returned": "run_direct", "raised": None, "observed": {}}
    raised = {
        "id": "b",
        "call": "get_launcher",
        "given": {"kind": "docker"},
        "returned": None,
        "raised": {"type": "UnsupportedLauncherError", "message": "launcher 'docker': not a launcher mode"},
        "observed": {},
    }
    return copy.deepcopy({"format": 1, "seam": "x", "am": {"commit": SHA}, "cases": [returned, raised]})


def test_a_good_seam_recording_has_no_problems():
    assert problems(_seam(), "x") == []


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(lambda r: r.pop("cases"), "seam recording: keys", id="a missing top-level key is named"),
        pytest.param(lambda r: r.update(extra=1), "seam recording: keys", id="an extra top-level key is named"),
        pytest.param(lambda r: r.update(format=2), "format: 2", id="another format version is named"),
        pytest.param(lambda r: r.update(seam="y"), "seam: 'y'", id="a seam that differs from the name is named"),
        pytest.param(lambda r: r["am"].update(commit="74cc2a0"), "am.commit", id="a short am commit is named"),
        pytest.param(lambda r: r.update(am={"commit": SHA, "x": 1}), "am:", id="an am with another key is named"),
        pytest.param(lambda r: r.update(cases=[]), "cases: not a non-empty list", id="an empty case list is named"),
        pytest.param(lambda r: r.update(cases="none"), "cases: not a non-empty list", id="cases that are not a list are named"),
        pytest.param(lambda r: r["cases"].append(3), "cases[2]: not an object", id="a case that is not an object is named by index"),
        pytest.param(
            lambda r: r["cases"][1].pop("observed"), "cases[1] (b): keys", id="a case with a missing key is named by index and id"
        ),
        pytest.param(lambda r: r["cases"][1].update(extra=1), "cases[1] (b): keys", id="a case with an extra key is named"),
        pytest.param(lambda r: r["cases"][1].update(id=""), "cases[1]: id ''", id="an empty id is named by index"),
        pytest.param(lambda r: r["cases"][1].update(id="a"), "cases[1] (a): id 'a' is repeated", id="a repeated id is named"),
        pytest.param(lambda r: r["cases"][0].update(call=""), "cases[0] (a): call ''", id="an empty call is named"),
        pytest.param(
            lambda r: r["cases"][0].update(given=[]), "cases[0] (a): given is not an object", id="a given that is not an object is named"
        ),
        pytest.param(
            lambda r: r["cases"][0].update(observed=None),
            "cases[0] (a): observed is not an object",
            id="an observed that is not an object is named",
        ),
        pytest.param(
            lambda r: r["cases"][1].update(raised="boom"), "cases[1] (b): raised 'boom'", id="a raised that is not an object is named"
        ),
        pytest.param(
            lambda r: r["cases"][1].update(raised={"type": "E"}), "cases[1] (b): raised", id="a raised without a message is named"
        ),
        pytest.param(
            lambda r: r["cases"][1].update(raised={"type": "E", "message": 3}),
            "cases[1] (b): raised",
            id="a raised with a message that is not a string is named",
        ),
        pytest.param(
            lambda r: r["cases"][1].update(returned="run_direct"),
            "cases[1] (b): both returned and raised",
            id="a case both returned and raised is named",
        ),
    ],
)
def test_each_defect_is_named(change, start):
    value = _seam()
    change(value)

    found = problems(value, "x")

    assert len(found) == 1, found
    assert found[0].startswith(start), found


def test_a_value_that_is_not_an_object_is_named():
    assert problems([], "x") == ["seam recording: a list, not an object"]


def test_the_seams_folder_is_under_the_recordings():
    assert SEAMS_DIR == RECORDINGS_DIR / "seams"
