from pathlib import Path

import pytest

from tests.fakes.fake_repo_doc_reader import FakeRepoDocReader
from unlit.modules.workflow.application.ports.repo_doc_reader import RepoDocReader
from unlit.modules.workflow.domain.prompt import RepoDocument, RepoDocuments

REPO = Path("/repo")
WORKTREE = Path("/worktrees/task")
BOTH = {"CLAUDE.md": "the claude doc\n", "AGENTS.md": "the agents doc\n"}


@pytest.mark.parametrize("given, worktree, then", [
    pytest.param(dict(folders={REPO: {"CLAUDE.md": "from the repo\n"}, WORKTREE: {"CLAUDE.md": "from the worktree\n"}}),
                 WORKTREE, RepoDocuments(WORKTREE, (RepoDocument(WORKTREE / "CLAUDE.md", "from the worktree\n"),)),
                 id="an existing worktree's documents come back"),
    pytest.param(dict(folders={REPO: {"CLAUDE.md": "from the repo\n"}}),
                 WORKTREE, RepoDocuments(REPO, (RepoDocument(REPO / "CLAUDE.md", "from the repo\n"),)),
                 id="a worktree not made yet falls back to the repository"),
    pytest.param(dict(folders={REPO: {"CLAUDE.md": "from the repo\n"}}),
                 None, RepoDocuments(REPO, (RepoDocument(REPO / "CLAUDE.md", "from the repo\n"),)),
                 id="no worktree reads the repository"),
    pytest.param(dict(folders={REPO: {"AGENTS.md": "the agents doc\n", "CLAUDE.md": "the claude doc\n"}}),
                 None, RepoDocuments(REPO, (RepoDocument(REPO / "CLAUDE.md", "the claude doc\n"),
                                            RepoDocument(REPO / "AGENTS.md", "the agents doc\n"))),
                 id="both documents come back claude first"),
    pytest.param(dict(folders={REPO: {}}), None, RepoDocuments(REPO, ()),
                 id="a folder with no documents gives none"),
    pytest.param(dict(folders={REPO: BOTH}, unreadable={REPO / "CLAUDE.md": "UnicodeDecodeError: bad byte"}),
                 None, RepoDocuments(REPO, (RepoDocument(REPO / "CLAUDE.md", None, "UnicodeDecodeError: bad byte"),
                                            RepoDocument(REPO / "AGENTS.md", "the agents doc\n"))),
                 id="an unreadable document comes back with its error"),
])
def test_the_fake(given, worktree, then):
    port: RepoDocReader = FakeRepoDocReader(**given)
    assert port.read(worktree, REPO) == then
