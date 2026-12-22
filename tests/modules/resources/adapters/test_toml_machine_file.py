from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.resources.adapters.toml_machine_file import TomlMachineFile
from unlit.modules.resources.domain.errors import MachineConfigError


def test_the_file_is_read_as_a_document(tmp_path: Path):
    (tmp_path / "config.toml").write_text("version = 1\n[resources]\ngates_max = 2\n", encoding="utf-8")
    machine_file = TomlMachineFile(LocalFiles(), tmp_path)

    assert machine_file.document() == {"version": 1, "resources": {"gates_max": 2}}
    assert machine_file.path == str(tmp_path / "config.toml")


def test_no_file_is_none(tmp_path: Path):
    assert TomlMachineFile(LocalFiles(), tmp_path).document() is None


def test_a_missing_folder_is_none(tmp_path: Path):
    assert TomlMachineFile(LocalFiles(), tmp_path / "unlit").document() is None


def test_no_folder_is_none():
    machine_file = TomlMachineFile(LocalFiles(), None)

    assert (machine_file.document(), machine_file.path) == (None, "")


def broken_toml(path: Path) -> None:
    path.write_bytes(b"version = ")


def not_utf8(path: Path) -> None:
    path.write_bytes(b"\xff\xfe\x00")


def a_folder(path: Path) -> None:
    path.mkdir()


@pytest.mark.parametrize("make, start", [
    pytest.param(broken_toml, "is not TOML: ", id="broken TOML"),
    pytest.param(not_utf8, "is not TOML: ", id="bytes that are not UTF-8"),
    pytest.param(a_folder, "cannot be read: ", id="a folder in its place"),
])
def test_refuses(tmp_path: Path, make, start):
    make(tmp_path / "config.toml")

    with pytest.raises(MachineConfigError) as caught:
        TomlMachineFile(LocalFiles(), tmp_path).document()

    [(key, message)] = caught.value.problems
    assert key == ""
    assert message.startswith(start)


def test_a_file_without_read_permission_cannot_be_read(tmp_path: Path):
    path = tmp_path / "config.toml"
    path.write_text("version = 1\n", encoding="utf-8")
    path.chmod(0o000)
    try:
        with pytest.raises(MachineConfigError) as caught:
            TomlMachineFile(LocalFiles(), tmp_path).document()
    finally:
        path.chmod(0o600)

    [(key, message)] = caught.value.problems
    assert key == ""
    assert message.startswith("cannot be read: ")
    assert "Permission" in message
