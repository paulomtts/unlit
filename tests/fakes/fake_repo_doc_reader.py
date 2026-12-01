from collections.abc import Mapping
from pathlib import Path

from unlit.modules.workflow.domain.prompt import REPO_DOC_NAMES, RepoDocument, RepoDocuments


class FakeRepoDocReader:
    def __init__(
        self, folders: Mapping[Path, Mapping[str, str]] | None = None, unreadable: Mapping[Path, str] | None = None
    ) -> None:
        self.folders = {folder: dict(documents) for folder, documents in (folders or {}).items()}
        self.unreadable = dict(unreadable or {})

    def read(self, worktree: Path | None, repo_dir: Path) -> RepoDocuments:
        root = worktree if worktree is not None and worktree in self.folders else repo_dir
        held = self.folders.get(root, {})
        documents = []
        for name in REPO_DOC_NAMES:
            path = root / name
            if path in self.unreadable:
                documents.append(RepoDocument(path, None, self.unreadable[path]))
            elif name in held:
                documents.append(RepoDocument(path, held[name]))
        return RepoDocuments(root, tuple(documents))
