from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.repo_doc_reader import RepoDocReader
from unlit.modules.workflow.domain.prompt import REPO_DOC_NAMES, RepoDocument, RepoDocuments


class LocalRepoDocReader(RepoDocReader):
    """The conventions documents in a folder of the file system."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def read(self, worktree: Path | None, repo_dir: Path) -> RepoDocuments:
        """Each regular file of `REPO_DOC_NAMES` in the chosen folder, in order: its text, or the error reading it raised."""
        root = worktree if worktree is not None and self._files.is_folder(worktree) else repo_dir
        documents = []
        for name in REPO_DOC_NAMES:
            document = self._document(root / name)
            if document is not None:
                documents.append(document)
        return RepoDocuments(root, tuple(documents))

    def _document(self, path: Path) -> RepoDocument | None:
        try:
            data = self._files.read_bytes(path)
            if data is None:
                return None
            return RepoDocument(path, data.decode("utf-8"))
        except (OSError, UnicodeDecodeError) as error:
            return RepoDocument(path, None, f"{type(error).__name__}: {error}")
