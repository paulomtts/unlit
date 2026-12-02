from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.adapters.local_attempt_files import LocalAttemptFiles
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.domain.store_layout import StoreLayout


def _files_of(data: Path) -> LocalAttemptFiles:
    layout = StoreLayout(data)
    return LocalAttemptFiles(LocalRunTree(layout, LocalFiles()), layout)


def _everything(root: Path) -> list[Path]:
    return sorted(root.rglob("*"))


def _written(text: str | bytes) -> Callable[[Path], Path]:
    def prepare(root: Path) -> Path:
        path = root / "artifact"
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
        return path
    return prepare


def _missing(root: Path) -> Path:
    return root / "missing.txt"


def _a_folder(root: Path) -> Path:
    (root / "folder").mkdir()
    return root / "folder"


def _unreadable(root: Path) -> Path:
    path = root / "stdout.log"
    path.write_text("secret\n", encoding="utf-8")
    path.chmod(0o000)
    return path


def _dead_link(root: Path) -> Path:
    (root / "link").symlink_to(root / "nowhere")
    return root / "link"


@pytest.mark.parametrize("prepare, expected", [
    pytest.param(_written("prompt text\n"), "prompt text\n", id="present"),
    pytest.param(_missing, None, id="missing"),
    pytest.param(_written(""), "", id="empty"),
    pytest.param(_a_folder, None, id="a-folder"),
    pytest.param(_unreadable, None, id="unreadable"),
    pytest.param(_dead_link, None, id="a-dead-link"),
    pytest.param(_written("{not json"), "{not json", id="bad-json-is-raw"),
    pytest.param(_written(b"caf\xff\n"), "caf�\n", id="bad-utf8-replaced"),
])
def test_read_text(tmp_path, prepare, expected):
    path = prepare(tmp_path)
    before = _everything(tmp_path)
    assert (_files_of(tmp_path / "data").read_text(path), _everything(tmp_path)) == (expected, before)


@pytest.mark.parametrize("prepare, offset, expected", [
    pytest.param(_written(b"0123456789"), 0, b"0123456789", id="from-0"),
    pytest.param(_written(b"0123456789"), 4, b"456789", id="from-4"),
    pytest.param(_written(b"0123456789"), 10, b"", id="at-the-end"),
    pytest.param(_written(b"0123456789"), 50, b"", id="past-the-end"),
    pytest.param(_missing, 0, b"", id="missing"),
    pytest.param(_a_folder, 0, b"", id="a-folder"),
])
def test_read_bytes(tmp_path, prepare, offset, expected):
    path = prepare(tmp_path)
    before = _everything(tmp_path)
    assert (_files_of(tmp_path / "data").read_bytes(path, offset), _everything(tmp_path)) == (expected, before)


def _card(data: Path) -> Path:
    return data / "runs" / "run-a" / "card-1"


def _folders(*names: str) -> Callable[[Path], None]:
    def prepare(data: Path) -> None:
        for name in names:
            (_card(data) / name).mkdir(parents=True)
    return prepare


def _file_between(data: Path) -> None:
    (_card(data) / "verify.1").mkdir(parents=True)
    (_card(data) / "verify.2").write_text("not an attempt", encoding="utf-8")
    (_card(data) / "verify.3").mkdir()


def _nothing(data: Path) -> None:
    return None


@pytest.mark.parametrize("prepare, expected", [
    pytest.param(_folders("verify.1", "verify.2", "implement.1"), [1, 2], id="contiguous"),
    pytest.param(_folders("verify.1", "verify.3"), [1], id="gap-stops"),
    pytest.param(_file_between, [1], id="plain-file-stops"),
    pytest.param(_nothing, [], id="no-runs-folder"),
])
def test_step_attempts(tmp_path, prepare, expected):
    data = tmp_path / "data"
    data.mkdir()
    prepare(data)
    before = _everything(tmp_path)
    found = _files_of(data).step_attempts("run-a", "card-1", "verify")
    assert (found, _everything(tmp_path)) == ({n: _card(data) / f"verify.{n}" for n in expected}, before)
    assert list(found) == expected
