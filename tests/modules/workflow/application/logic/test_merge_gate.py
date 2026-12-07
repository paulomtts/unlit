import pytest

from unlit.modules.workflow.application.logic.merge_gate import (
    dirty_paths,
    has_conflict_markers,
    merge_verdict,
    nul_separated,
    touched,
)

MARKED = b"<<<<<<< ours\nkept\n=======\ntheirs\n>>>>>>> m5/story-b\n"


@pytest.mark.parametrize("content, marked", [
    pytest.param(MARKED, True, id="both markers"),
    pytest.param(b"<<<<<<< ours\r\nkept\r\n>>>>>>> theirs\r\n", True, id="both markers crlf"),
    pytest.param(b"Title\n=======\n\nBody text.\n", False, id="markdown underline only"),
    pytest.param(b"<<<<<<< only the opening marker\n", False, id="opening only"),
    pytest.param(b">>>>>>> only the closing marker\n", False, id="closing only"),
    pytest.param(b"text <<<<<<< mid-line\ntext >>>>>>> mid-line\n", False, id="markers mid line"),
    pytest.param(b"<<<<<<<no-space\n>>>>>>>no-space\n", False, id="markers without the space"),
    pytest.param(b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n", True, id="binary bytes around both markers"),
])
def test_has_conflict_markers(content, marked):
    assert has_conflict_markers(content) is marked


@pytest.mark.parametrize("output, names", [
    pytest.param('my notes.md\0café.md\0say "hi".md\0', ["my notes.md", "café.md", 'say "hi".md'], id="names kept unquoted"),
    pytest.param("a.js\0\0b.js", ["a.js", "b.js"], id="empty fields dropped"),
    pytest.param("", [], id="empty"),
])
def test_nul_separated(output, names):
    assert nul_separated(output) == names


@pytest.mark.parametrize("diffed, unmerged, names", [
    pytest.param(["a.js", "b.js"], ["b.js", "a.js"], ["a.js", "b.js"], id="unmerged names already diffed are not repeated"),
    pytest.param(["a.js"], ["c.js", "a.js", "b.js"], ["a.js", "c.js", "b.js"], id="new unmerged names follow in order"),
    pytest.param([], [], [], id="nothing"),
])
def test_touched(diffed, unmerged, names):
    assert touched(diffed, unmerged) == names


def test_dirty_paths():
    assert dirty_paths("?? scratch.txt\n M b.js\n\nUU a.js\n") == ["?? scratch.txt", "M b.js", "UU a.js"]
    assert dirty_paths("") == []


@pytest.mark.parametrize("in_progress, marked, dirty, verdict", [
    pytest.param(False, [], [], None, id="nothing wrong passes"),
    pytest.param(True, [], [], {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it."},
                 id="in progress alone"),
    pytest.param(False, ["a.js", "b.js"], [], {"detail": "The merge is not complete. Conflict markers remain in: a.js, b.js."},
                 id="markers alone"),
    pytest.param(False, [], ["?? scratch.txt", "M b.js"],
                 {"detail": "The merge is not complete. The working tree is not clean: ?? scratch.txt; M b.js."}, id="dirty alone"),
    pytest.param(True, ["a.js"], ["UU a.js", "?? scratch.txt"],
                 {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict "
                            "markers remain in: a.js. The working tree is not clean: UU a.js; ?? scratch.txt."},
                 id="every failure in order"),
])
def test_merge_verdict(in_progress, marked, dirty, verdict):
    assert merge_verdict(in_progress=in_progress, marked=marked, dirty=dirty) == verdict


def test_dirty_paths_say_which_changes_are_only_staged():
    status = "M  b.js\n M b.js\nA  new.js\nR  old.js -> moved.js\nD  gone.js\nMM both.js\nAU theirs.js\n?? scratch.txt\n"

    assert dirty_paths(status) == [
        "M b.js (staged)", "M b.js", "A new.js (staged)", "R old.js -> moved.js (staged)", "D gone.js (staged)",
        "MM both.js", "AU theirs.js", "?? scratch.txt",
    ]
