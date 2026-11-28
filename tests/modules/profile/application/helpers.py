from collections.abc import Mapping
from pathlib import Path

from tests.fakes.fake_profile_file import FakeProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService


def controller(files: Mapping[Path, Mapping[str, object] | str] | None = None) -> ProfileController:
    return ProfileController(ProfileService(FakeProfileFile(files)))
