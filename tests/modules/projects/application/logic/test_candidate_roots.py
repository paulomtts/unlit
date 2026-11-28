import pytest

from unlit.modules.projects.application.logic.candidate_roots import candidate_roots


@pytest.mark.parametrize("start, then", [
    pytest.param("/a/b/c", ("/a/b/c", "/a/b", "/a", "/"), id="a folder and every ancestor, nearest first"),
    pytest.param("/", ("/",), id="the filesystem root alone"),
    pytest.param("/a", ("/a", "/"), id="one level below the root"),
    pytest.param("/r/a_%b/x", ("/r/a_%b/x", "/r/a_%b", "/r", "/"), id="a percent and an underscore are kept as they are"),
])
def test_candidate_roots(start, then):
    assert candidate_roots(start) == then
