"""What rendering reads from a phase and hands back, and the repository's conventions documents as read."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

REPO_DOC_NAMES = ("CLAUDE.md", "AGENTS.md")
"""The repository's conventions documents, in the order they are shown."""

REPO_DOC_LINES = 40
"""How many lines of a conventions document a prompt shows."""


class PromptPhase(Protocol):
    """The three things rendering reads from an agent phase."""

    @property
    def name(self) -> str: ...

    @property
    def role(self) -> str: ...

    @property
    def inputs(self) -> Sequence[str]: ...


class ResultSchema(Protocol):
    """A result model, as far as a brief needs it: it describes itself as a JSON schema."""

    @classmethod
    def model_json_schema(cls) -> dict[str, Any]: ...


@dataclass(frozen=True)
class RenderedPrompt:
    """One phase's prompt text, and the sections it was assembled from, as `(input name, body)` pairs in order."""

    phase: str
    text: str
    sections: tuple[tuple[str, str], ...] = ()

    @property
    def inputs(self) -> tuple[str, ...]:
        """The input names that produced sections, in the order they appear."""
        return tuple(name for name, _body in self.sections)


@dataclass(frozen=True)
class RepoDocument:
    """One conventions document that exists: its whole `text` as read, or the `error` reading it raised, never both."""

    path: Path
    text: str | None
    error: str | None = None


@dataclass(frozen=True)
class RepoDocuments:
    """The conventions documents found in the folder `root`, in `REPO_DOC_NAMES` order; `()` when there is none."""

    root: Path
    documents: tuple[RepoDocument, ...] = ()
