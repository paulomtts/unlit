import pytest

from unlit.modules.projects.application.logic.old_root import old_root


@pytest.mark.parametrize("root, ref, then", [
    pytest.param("/a/new", "", None, id="an empty reference names no root"),
    pytest.param("/a/new", "/a/old", "/a/old", id="an absolute root is kept"),
    pytest.param("/a/new", "/a/old/", "/a/old", id="a trailing slash is dropped"),
    pytest.param("/a/new", "/a/old/./", "/a/old", id="a dot segment is dropped"),
    pytest.param("/a/new", "/a/old/../old", "/a/old", id="a parent segment is folded"),
    pytest.param("/a/new", "../old", "/a/old", id="a relative reference is taken from the root"),
    pytest.param("/a/new", ".", "/a/new", id="a dot is the root itself"),
])
def test_old_root(root, ref, then):
    assert old_root(root, ref) == then
