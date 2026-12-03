from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.harness.adapters.local_log_tail import TAIL_BYTES, LocalLogTail


def _tail(path: Path) -> str | None:
    return LocalLogTail(LocalFiles()).tail(path)


def _missing(root: Path) -> Path:
    return root / "absent.log"


def _a_folder(root: Path) -> Path:
    (root / "logs").mkdir()
    return root / "logs"


def test_the_tail_is_only_the_end(tmp_path):
    log = tmp_path / "stdout.log"
    log.write_text("head\n" + "x" * 40000 + "\ntail\n", encoding="utf-8")

    text = _tail(log)

    assert text is not None
    assert (text.endswith("tail\n"), "head" in text, len(text.encode("utf-8"))) == (True, False, TAIL_BYTES)


@pytest.mark.parametrize("content", [
    pytest.param("You've hit your session limit · resets 10pm (UTC)\nall done\n", id="shorter-than-the-window"),
    pytest.param("", id="empty"),
])
def test_a_file_within_the_window_comes_back_whole(tmp_path, content):
    log = tmp_path / "stdout.log"
    log.write_text(content, encoding="utf-8")

    assert _tail(log) == content


@pytest.mark.parametrize("prepare", [
    pytest.param(_missing, id="missing"),
    pytest.param(_a_folder, id="a-folder"),
])
def test_a_log_that_cannot_be_read_is_none(tmp_path, prepare: Callable[[Path], Path]):
    assert _tail(prepare(tmp_path)) is None


def test_a_character_cut_at_the_window_start_is_replaced_not_raised(tmp_path):
    log = tmp_path / "stdout.log"
    log.write_bytes("é".encode() * 9000 + b"x")

    text = _tail(log)

    assert text is not None and (text[0], text[-2:]) == ("�", "éx")


def test_reading_the_tail_creates_and_changes_nothing(tmp_path):
    log = tmp_path / "stdout.log"
    log.write_text("line\n", encoding="utf-8")
    before = (sorted(tmp_path.rglob("*")), log.read_bytes())

    _tail(log)
    _tail(tmp_path / "absent.log")

    assert (sorted(tmp_path.rglob("*")), log.read_bytes()) == before
