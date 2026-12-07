from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.settings import ProfileValues


class RunSettings(Protocol):
    """What `runs` needs to know of a repository's profile to settle a run's settings."""

    def profile_values(self, repo_dir: Path) -> ProfileValues:
        """Read the profile `unlit.toml` of the repository at `repo_dir`, an absolute path, once, and return what it
        sets.

        A repository with no `unlit.toml` returns `ProfileValues()`. Raises `InvalidProfileError` when the file breaks
        the profile's rules, `UnreadableProfileError` when it cannot be read or parsed, and `ValueError` when `repo_dir`
        is relative, in which case nothing is read.
        """
        ...
