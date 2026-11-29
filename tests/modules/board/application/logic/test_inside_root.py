from pathlib import Path

import pytest

from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.domain.errors import PathOutsideProject

ROOT = Path("/r/home")


@pytest.mark.parametrize("shown, candidate", [
    pytest.param("docs/a.md", ROOT / "docs" / "a.md", id="a file under the root"),
    pytest.param(".", ROOT, id="the root itself is inside"),
])
def test_a_path_under_the_root_passes(shown, candidate):
    assert require_inside(shown, candidate, ROOT) is None


@pytest.mark.parametrize("shown, candidate", [
    pytest.param("../outside.md", Path("/r/outside.md"), id="a stored path one folder up (brd test_documents.py:236)"),
    pytest.param("docs/../../outside.md", Path("/r/outside.md"), id="a stored path climbing out through docs"),
    pytest.param("/r/homework/a.md", Path("/r/homework/a.md"), id="a sibling folder sharing the root's prefix"),
])
def test_a_path_outside_the_root_is_refused_naming_it_as_shown_and_the_root(shown, candidate):
    with pytest.raises(PathOutsideProject) as raised:
        require_inside(shown, candidate, ROOT)
    assert (raised.value.path, raised.value.root) == (shown, "/r/home")
