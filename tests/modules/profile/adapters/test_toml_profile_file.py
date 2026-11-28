from pathlib import Path

import pytest

from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable
from unlit.platform.files import LocalFiles


def adapter() -> TomlProfileFile:
    return TomlProfileFile(LocalFiles())


def test_toml_is_read_as_a_document(tmp_path: Path):
    (tmp_path / "unlit.toml").write_text('version = 1\n[run]\nisolation = "none"\n', encoding="utf-8")
    assert adapter().read(tmp_path / "unlit.toml") == {"version": 1, "run": {"isolation": "none"}}


def test_a_file_that_is_not_there_is_none(tmp_path: Path):
    assert adapter().read(tmp_path / "unlit.toml") is None


@pytest.mark.parametrize("content", [
    pytest.param(b"version = ", id="broken TOML is unreadable"),
    pytest.param(b"\xff\xfe\x00", id="bytes that are not UTF-8 are unreadable"),
])
def test_read_refuses(tmp_path: Path, content: bytes):
    (tmp_path / "unlit.toml").write_bytes(content)
    with pytest.raises(ProfileUnreadable):
        adapter().read(tmp_path / "unlit.toml")


def test_a_file_without_read_permission_is_unreadable_and_says_why(tmp_path: Path):
    path = tmp_path / "unlit.toml"
    path.write_text("version = 1\n", encoding="utf-8")
    path.chmod(0o000)
    try:
        with pytest.raises(ProfileUnreadable) as caught:
            adapter().read(path)
    finally:
        path.chmod(0o600)
    assert "Permission" in caught.value.reason


def test_a_folder_in_place_of_the_file_is_unreadable(tmp_path: Path):
    with pytest.raises(ProfileUnreadable):
        adapter().read(tmp_path)


def test_a_new_file_holds_the_text(tmp_path: Path):
    adapter().create(tmp_path / "unlit.toml", "version = 1\n")
    assert (tmp_path / "unlit.toml").read_text(encoding="utf-8") == "version = 1\n"


def test_an_existing_file_is_never_overwritten(tmp_path: Path):
    (tmp_path / "unlit.toml").write_text("mine", encoding="utf-8")
    with pytest.raises(ProfileExists):
        adapter().create(tmp_path / "unlit.toml", "version = 1\n")
    assert (tmp_path / "unlit.toml").read_text(encoding="utf-8") == "mine"


def test_a_folder_that_is_not_there_is_unwritable(tmp_path: Path):
    with pytest.raises(ProfileUnwritable):
        adapter().create(tmp_path / "missing" / "unlit.toml", "version = 1\n")


def test_text_that_cannot_be_encoded_is_unwritable_and_leaves_no_file(tmp_path: Path):
    with pytest.raises(ProfileUnwritable):
        adapter().create(tmp_path / "unlit.toml", "\udcff")
    assert not (tmp_path / "unlit.toml").exists()
