from collections.abc import Mapping
from pathlib import Path

from tests.fakes.fake_profile_file import FakeProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService


def wired(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> tuple[ProfileController, FakeProfileFile]:
    file = FakeProfileFile(files, prompts)
    return ProfileController(ProfileService(file)), file


def controller(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> ProfileController:
    return wired(files, prompts)[0]
