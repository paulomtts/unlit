from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.planning.adapters.local_proposal_files import LocalProposalFiles
from unlit.modules.planning.domain.errors import ProposalUnreadable


def adapter() -> LocalProposalFiles:
    return LocalProposalFiles(LocalFiles())


def test_the_text_of_a_file_is_read(tmp_path: Path):
    path = tmp_path / "proposal.json"
    path.write_bytes('{"slug": "café-ü"}\n'.encode())

    assert adapter().read(path) == '{"slug": "café-ü"}\n'


def test_a_missing_file_is_unreadable(tmp_path: Path):
    path = tmp_path / "proposal.json"

    with pytest.raises(ProposalUnreadable) as caught:
        adapter().read(path)

    assert str(path) in caught.value.reason


def test_bytes_that_are_not_utf8_are_unreadable(tmp_path: Path):
    path = tmp_path / "proposal.json"
    path.write_bytes(b"\xff\xfe\x00")

    with pytest.raises(ProposalUnreadable) as caught:
        adapter().read(path)

    assert caught.value.reason


def test_a_folder_is_unreadable(tmp_path: Path):
    with pytest.raises(ProposalUnreadable) as caught:
        adapter().read(tmp_path)

    assert caught.value.reason
