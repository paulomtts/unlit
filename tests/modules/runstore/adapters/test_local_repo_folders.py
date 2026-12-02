import os
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.adapters.local_repo_folders import LocalRepoFolders

Case = Callable[[Path, pytest.MonkeyPatch], tuple[Path, Path, bool]]


def _absolute(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    return tmp / "a", tmp / "a", True


def _relative(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    return Path(os.path.relpath(tmp / "a")), tmp / "a", True


def _home(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    monkeypatch.setenv("HOME", str(tmp))
    return Path("~/a"), tmp / "a", True


def _dotdot(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    return tmp / "a" / ".." / "a", tmp / "a", True


def _symlink(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    (tmp / "link").symlink_to(tmp / "a", target_is_directory=True)
    return tmp / "link", tmp / "a", True


def _missing(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    return tmp / "nope", tmp / "nope", False


def _file(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "f").write_text("x", encoding="utf-8")
    return tmp / "f", tmp / "f", False


def _unknown_user(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    monkeypatch.chdir(tmp)
    return Path("~no-such-user-unlit/x"), tmp / "~no-such-user-unlit" / "x", False


@pytest.mark.parametrize("case", [
    pytest.param(_absolute, id="absolute"),
    pytest.param(_relative, id="relative"),
    pytest.param(_home, id="home"),
    pytest.param(_dotdot, id="dotdot"),
    pytest.param(_symlink, id="symlink"),
    pytest.param(_missing, id="missing"),
    pytest.param(_file, id="file"),
    pytest.param(_unknown_user, id="unknown-user"),
])
def test_locate_names_the_real_folder_and_whether_it_is_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: Case):
    given, real, is_folder = case(tmp_path, monkeypatch)
    before = sorted(tmp_path.rglob("*"))
    found = LocalRepoFolders(LocalFiles()).locate(given)
    assert (found, sorted(tmp_path.rglob("*"))) == ((real, is_folder), before)
