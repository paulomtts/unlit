from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader


def test_a_file_under_the_root_is_read(tmp_path: Path):
    (tmp_path / "proc").mkdir()
    (tmp_path / "proc" / "meminfo").write_text("MemTotal: 1024 kB\n", encoding="utf-8")

    assert FolderHostReader(LocalFiles(), tmp_path).read("/proc/meminfo") == "MemTotal: 1024 kB\n"


def test_a_missing_file_is_none(tmp_path: Path):
    (tmp_path / "proc").mkdir()
    reader = FolderHostReader(LocalFiles(), tmp_path)

    assert (reader.read("/proc/meminfo"), reader.read("/proc")) == (None, None)


def test_a_folder_lists_its_names(tmp_path: Path):
    folder = tmp_path / "sys" / "block"
    folder.mkdir(parents=True)
    for name in ("sdb", "nvme0n1", "sda"):
        (folder / name).write_text("", encoding="utf-8")
    reader = FolderHostReader(LocalFiles(), tmp_path)

    assert (reader.names("/sys/block"), reader.names("/sys/none")) == (("nvme0n1", "sda", "sdb"), ())
