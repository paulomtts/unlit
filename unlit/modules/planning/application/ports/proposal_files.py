from pathlib import Path
from typing import Protocol


class ProposalFiles(Protocol):
    def read(self, path: Path) -> str:
        """The full text of the file at `path`, its bytes decoded as UTF-8. Raises `ProposalUnreadable`, its reason
        naming the cause, when there is no such file, it cannot be read (a folder, no permission) or its bytes are not
        UTF-8. Reads only."""
        ...
