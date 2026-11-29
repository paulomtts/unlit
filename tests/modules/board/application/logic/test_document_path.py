from pathlib import Path

import pytest

from unlit.modules.board.application.logic.document_path import document_path
from unlit.modules.board.domain.errors import NotMarkdown, PathOutsideProject

ROOT = Path("/r/home")


@pytest.mark.parametrize("typed, candidate, then", [
    pytest.param(Path("docs/a.md"), ROOT / "docs" / "a.md", ("docs/a.md", "a"), id="a file inside"),
    pytest.param(Path("docs/deep/er/b.md"), ROOT / "docs" / "deep" / "er" / "b.md", ("docs/deep/er/b.md", "b"),
                 id="a nested path, in posix form"),
    pytest.param(Path("a.MD"), ROOT / "a.MD", ("a.MD", "a"), id="an upper-case suffix is accepted"),
    pytest.param(Path("x.y.md"), ROOT / "x.y.md", ("x.y.md", "x.y"), id="the stem keeps its inner dots"),
    pytest.param(Path("link.md"), ROOT / "docs" / "real.md", ("docs/real.md", "real"), id="the real path decides, not the typed one"),
])
def test_a_markdown_file_inside_the_root_is_its_source_path_and_stem(typed, candidate, then):
    assert document_path(typed, candidate, ROOT) == then


@pytest.mark.parametrize("typed, candidate", [
    pytest.param(Path("/elsewhere/outside.md"), Path("/elsewhere/outside.md"), id="an absolute path elsewhere (brd test_documents.py:46)"),
    pytest.param(Path("docs/../../x.md"), Path("/r/x.md"), id="dot-dot out of the root, the typed text kept"),
    pytest.param(Path("/elsewhere/notes.txt"), Path("/elsewhere/notes.txt"), id="outside and not markdown: outside first"),
])
def test_outside_the_root_is_refused_first(typed, candidate):
    with pytest.raises(PathOutsideProject) as raised:
        document_path(typed, candidate, ROOT)
    assert (raised.value.path, raised.value.root) == (str(typed), "/r/home")


@pytest.mark.parametrize("typed, candidate", [
    pytest.param(Path("notes.txt"), ROOT / "notes.txt", id="a .txt file (brd test_cli_docs.py:27)"),
    pytest.param(Path("README"), ROOT / "README", id="no suffix"),
    pytest.param(Path("."), ROOT, id="the root itself is inside but has no suffix"),
])
def test_a_file_that_is_not_markdown_is_refused(typed, candidate):
    with pytest.raises(NotMarkdown) as raised:
        document_path(typed, candidate, ROOT)
    assert raised.value.path == str(typed)
