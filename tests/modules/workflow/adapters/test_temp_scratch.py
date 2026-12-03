import tempfile
from pathlib import Path

import pytest

from unlit.modules.workflow.adapters.temp_scratch import TempScratch


def test_the_file_holds_exactly_the_content(tmp_path):
    content = b"tree x\r\nparent y\n\n\xff message\n"

    with TempScratch(tmp_path).holding(content) as path:
        read = path.read_bytes()

    assert read == content


def test_the_file_is_alone_in_a_folder_named_for_unlit(tmp_path):
    with TempScratch(tmp_path).holding(b"x") as path:
        seen = (path.is_absolute(), path.parent.parent, path.parent.name.startswith("unlit-docs-commit-"), path.name,
                sorted(entry.name for entry in path.parent.iterdir()))

    assert seen == (True, tmp_path, True, "commit", ["commit"])


def test_the_folder_is_removed_after_the_block(tmp_path):
    with TempScratch(tmp_path).holding(b"x") as path:
        folder = path.parent

    assert (folder.exists(), list(tmp_path.iterdir())) == (False, [])


def raise_inside(scratch: TempScratch, error: Exception, held: list[Path]) -> None:
    with scratch.holding(b"x") as path:
        held.append(path)
        raise error


def test_the_folder_is_removed_when_the_block_raises(tmp_path):
    failure = ValueError("the block failed")
    held: list[Path] = []

    with pytest.raises(ValueError, match="the block failed") as raised:
        raise_inside(TempScratch(tmp_path), failure, held)

    assert raised.value is failure
    assert (held[0].parent.exists(), list(tmp_path.iterdir())) == (False, [])


def test_two_holdings_never_share_a_folder(tmp_path):
    scratch = TempScratch(tmp_path)

    with scratch.holding(b"first") as first, scratch.holding(b"second") as second:
        seen = (first.parent != second.parent, first.read_bytes(), second.read_bytes())

    assert seen == (True, b"first", b"second")
    assert list(tmp_path.iterdir()) == []


def test_without_a_parent_the_folder_is_in_the_system_temporary_folder():
    with TempScratch().holding(b"x") as path:
        seen = (path.parent.parent, path.parent.name.startswith("unlit-docs-commit-"))
        folder = path.parent

    assert seen == (Path(tempfile.gettempdir()), True)
    assert not folder.exists()
