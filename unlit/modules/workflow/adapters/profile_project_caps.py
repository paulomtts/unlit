from pathlib import Path
from typing import Protocol

from unlit.modules.profile.contract import Checked, CheckProfile, CheckResult, Invalid
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
from unlit.modules.workflow.domain.slots import StepCaps


class _Profile(Protocol):
    def check(self, cmd: CheckProfile) -> CheckResult: ...


class ProfileProjectCaps(ProjectCaps):
    """A folder's project ceilings, asked of the `profile` module's controller and kept per folder for this instance."""

    def __init__(self, profile: _Profile) -> None:
        self._profile = profile
        self._answers: dict[Path, tuple[StepCaps, str | None]] = {}

    def caps(self, folder: Path) -> tuple[StepCaps, str | None]:
        """Ask `check(CheckProfile(folder / "unlit.toml"))` the first time `folder` is given, and answer the same tuple
        for it every later time without asking. A found profile answers its `agents_max`, `gates_max` and
        `gate_nice` and no warning; a missing file `StepCaps()` and no warning; an `Invalid` or `Unreadable` answer
        `StepCaps()` and the warning `resources: <path> could not be read, no project ceiling applies: <reason>`, the
        reason being the `Unreadable` reason, or each problem as `<key>: <message>` in order joined by `"; "`. An error
        the controller raises propagates and nothing is kept."""
        if folder not in self._answers:
            self._answers[folder] = self._read(folder / "unlit.toml")
        return self._answers[folder]

    def _read(self, path: Path) -> tuple[StepCaps, str | None]:
        answer = self._profile.check(CheckProfile(path))
        if isinstance(answer, Checked):
            if not answer.found:
                return StepCaps(), None
            profile = answer.profile
            return StepCaps(profile.agents_max, profile.gates_max, profile.gate_nice), None
        if isinstance(answer, Invalid):
            reason = "; ".join(f"{problem.key}: {problem.message}" for problem in answer.problems)
        else:
            reason = answer.reason
        return StepCaps(), f"resources: {path} could not be read, no project ceiling applies: {reason}"
