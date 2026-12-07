from collections.abc import Mapping
from pathlib import Path

from unlit.modules.runs.domain.settings import ProfileValues


class FakeRunSettings:
    """`RunSettings` answering from a script keyed by repository.

    A scripted `ProfileValues` is returned, a scripted exception raised, on every call for that repository. A relative
    `repo_dir` raises `ValueError` and is not recorded. An unscripted repository raises `LookupError`, a bug of the
    test and never a profile refusal. `calls` holds every absolute `repo_dir` asked for, in order, an unscripted one
    included.
    """

    def __init__(self, answers: Mapping[Path, ProfileValues | Exception] | None = None) -> None:
        self.answers: dict[Path, ProfileValues | Exception] = dict(answers or {})
        self.calls: list[Path] = []

    def profile_values(self, repo_dir: Path) -> ProfileValues:
        if not repo_dir.is_absolute():
            raise ValueError(f"profile_values needs an absolute repo_dir, got {repo_dir!r}")
        self.calls.append(repo_dir)
        if repo_dir not in self.answers:
            raise LookupError(f"no profile scripted for {repo_dir!r}")
        answer = self.answers[repo_dir]
        if isinstance(answer, Exception):
            raise answer
        return answer
