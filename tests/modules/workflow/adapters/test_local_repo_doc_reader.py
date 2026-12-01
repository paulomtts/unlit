from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.local_repo_doc_reader import LocalRepoDocReader
from unlit.modules.workflow.domain.prompt import RepoDocument, RepoDocuments


def reader() -> LocalRepoDocReader:
    return LocalRepoDocReader(LocalFiles())


def a_repo(folder: Path, **documents: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in documents.items():
        (folder / f"{name}.md").write_text(text, encoding="utf-8")
    return folder


def test_both_documents_are_read_claude_first(tmp_path):
    repo = a_repo(tmp_path, AGENTS="the agents doc\n", CLAUDE="the claude doc\n")

    assert reader().read(None, repo) == RepoDocuments(
        repo, (RepoDocument(repo / "CLAUDE.md", "the claude doc\n"), RepoDocument(repo / "AGENTS.md", "the agents doc\n"))
    )


@pytest.mark.parametrize("worktree", [
    pytest.param(lambda root: root / "worktrees" / "not-made-yet", id="a worktree not made yet falls back to the repository"),
    pytest.param(lambda root: None, id="no worktree reads the repository"),
])
def test_the_repository_is_read_while_the_subtask_has_no_worktree_yet(tmp_path, worktree):
    repo = a_repo(tmp_path / "repo", CLAUDE="from the repo\n")

    found = reader().read(worktree(tmp_path), repo)

    assert found == RepoDocuments(repo, (RepoDocument(repo / "CLAUDE.md", "from the repo\n"),))


def test_the_worktree_is_read_once_it_exists(tmp_path):
    repo = a_repo(tmp_path / "repo", CLAUDE="from the repo\n")
    worktree = a_repo(tmp_path / "wt", CLAUDE="from the worktree\n")

    assert reader().read(worktree, repo) == RepoDocuments(worktree, (RepoDocument(worktree / "CLAUDE.md", "from the worktree\n"),))


def test_a_folder_with_neither_document_gives_none(tmp_path):
    assert reader().read(None, tmp_path) == RepoDocuments(tmp_path, ())


def test_a_folder_named_like_a_document_is_absent(tmp_path):
    (tmp_path / "CLAUDE.md").mkdir()
    (tmp_path / "AGENTS.md").write_text("the agents doc\n", encoding="utf-8")

    assert reader().read(None, tmp_path) == RepoDocuments(tmp_path, (RepoDocument(tmp_path / "AGENTS.md", "the agents doc\n"),))


def test_a_document_that_cannot_be_read_comes_back_with_its_error(tmp_path):
    (tmp_path / "CLAUDE.md").write_bytes(b"\xff\xfe not utf-8 \xff")

    [document] = reader().read(None, tmp_path).documents

    assert (document.path, document.text) == (tmp_path / "CLAUDE.md", None)
    assert document.error is not None
    assert document.error.startswith("UnicodeDecodeError: ")


def test_a_document_is_read_whole_with_its_line_endings(tmp_path):
    (tmp_path / "CLAUDE.md").write_bytes(b"line 1\r\nline 2\r\n")

    assert reader().read(None, tmp_path).documents == (RepoDocument(tmp_path / "CLAUDE.md", "line 1\r\nline 2\r\n"),)
