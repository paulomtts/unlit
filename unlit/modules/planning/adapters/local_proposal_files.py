from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.planning.application.ports.proposal_files import ProposalFiles
from unlit.modules.planning.domain.errors import ProposalUnreadable


class LocalProposalFiles(ProposalFiles):
    """Proposal files on the local disk, read through `LocalFiles`; a missing file's reason names its path."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def read(self, path: Path) -> str:
        try:
            text = self._files.read_text(path)
        except (OSError, UnicodeDecodeError) as error:
            raise ProposalUnreadable(str(error)) from error
        if text is None:
            raise ProposalUnreadable(f"no such file: {path}")
        return text
