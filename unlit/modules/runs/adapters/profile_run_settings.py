from pathlib import Path
from typing import Protocol, cast

from unlit.modules.profile.contract import Checked, CheckProfile, CheckResult, Invalid, Profile
from unlit.modules.runs.application.ports.run_settings import RunSettings
from unlit.modules.runs.domain.errors import InvalidProfileError, UnreadableProfileError
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import IsolationRequest, ProfileValues


class _Profile(Protocol):
    def check(self, cmd: CheckProfile) -> CheckResult: ...


def _check(profile: Profile) -> CheckConfig | None:
    if not profile.check_commands:
        return None
    return CheckConfig(
        commands=list(profile.check_commands),
        max_fixes=profile.check_max_fixes,
        protected=list(profile.check_protected),
    )


def _values(profile: Profile) -> ProfileValues:
    return ProfileValues(
        base_branch=profile.base_branch,
        max_concurrent=profile.max_concurrent,
        isolation=cast(IsolationRequest, profile.isolation),
        verify=profile.verify_commands or None,
        harness_timeout=None if profile.harness_timeout is None else float(profile.harness_timeout),
        harness_timeouts={phase: float(seconds) for phase, seconds in profile.harness_timeouts} or None,
        specs_dir=profile.specs_dir,
        plans_dir=profile.plans_dir,
        check=_check(profile),
        task_edits=profile.task_edits,
        flows=profile.flow_documents or None,
    )


class ProfileRunSettings(RunSettings):
    """A repository's profile, read by the `profile` module from `unlit.toml` at the repository's root.

    A found profile reports every value the `profile` module answers for it, its own defaults included; an empty
    `verify.commands` and an empty `harness.timeouts` are reported as silent (`None`), and an empty `check.commands`
    as no checker (`None`), whatever `check.max_fixes` and `check.protected` say. Timeouts are reported as float
    seconds. The task edits are the document of the profile's flow `task` as the `profile` module answers it, `None`
    when the profile has no flow `task` or it wrote no key; the flows are every flow that wrote a key, its document by
    its name in the file's order, `None` when none did. A repository with no `unlit.toml` reports nothing
    (`ProfileValues()`).
    """

    def __init__(self, profile: _Profile) -> None:
        self._profile = profile

    def profile_values(self, repo_dir: Path) -> ProfileValues:
        """What the profile `<repo_dir>/unlit.toml` sets, asked of the `profile` module once.

        Raises `InvalidProfileError` with the module's `(key, message)` problems in order, or `UnreadableProfileError`
        with its reason, each carrying the file's path. A relative `repo_dir` raises `ValueError` and asks nothing.
        """
        if not repo_dir.is_absolute():
            raise ValueError(f"profile_values needs an absolute repo_dir, got {repo_dir!r}")
        path = repo_dir / "unlit.toml"
        answer = self._profile.check(CheckProfile(path))
        if isinstance(answer, Checked):
            return _values(answer.profile) if answer.found else ProfileValues()
        if isinstance(answer, Invalid):
            raise InvalidProfileError(path, [(problem.key, problem.message) for problem in answer.problems])
        raise UnreadableProfileError(path, answer.reason)
