from pathlib import Path

from unlit.modules.runs.application.logic.new_run_settings import new_run_settings
from unlit.modules.runs.application.ports.run_settings import RunSettings
from unlit.modules.runs.domain.settings import RecordedSettings, SettingFlags


class RunSettingsService:
    """Settles the settings a new run starts with, reading the repository's profile through `RunSettings`."""

    def __init__(self, settings: RunSettings) -> None:
        self._settings = settings

    def resolve(self, repo_dir: Path, flags: SettingFlags) -> RecordedSettings:
        """The settings of a new run in the repository at `repo_dir`, an absolute path: each value the flag's when
        given, else the profile's when it sets it, else the built-in default.

        The profile is read exactly once, even when every flag is given. `InvalidProfileError` and
        `UnreadableProfileError` from the read propagate unchanged; after the read, a `flags.workflow` the profile does
        not hold raises `UnknownFlowError`, and then a flag that breaks a `RecordedSettings` rule raises `ValueError`.
        A relative `repo_dir` raises `ValueError` and reads nothing.
        """
        if not repo_dir.is_absolute():
            raise ValueError(f"resolve needs an absolute repo_dir, got {repo_dir!r}")
        return new_run_settings(flags, self._settings.profile_values(repo_dir))
