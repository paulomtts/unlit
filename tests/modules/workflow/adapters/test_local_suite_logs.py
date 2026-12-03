import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.local_suite_logs import STDERR_LOG, STDOUT_LOG, LocalSuiteLogs


def test_start_creates_or_empties_both_logs(tmp_path):
    (tmp_path / "stdout.log").write_text("stale\n", encoding="utf-8")
    LocalSuiteLogs(LocalFiles()).start(tmp_path)
    logs = sorted((path.name, path.read_text(encoding="utf-8")) for path in tmp_path.iterdir())
    assert logs == [("stderr.log", ""), ("stdout.log", "")]
    assert (STDOUT_LOG, STDERR_LOG) == ("stdout.log", "stderr.log")


def test_start_in_a_missing_folder_raises_naming_the_stdout_log(tmp_path):
    with pytest.raises(FileNotFoundError) as raised:
        LocalSuiteLogs(LocalFiles()).start(tmp_path / "absent")
    assert str(raised.value) == f"[Errno 2] No such file or directory: '{tmp_path / 'absent' / 'stdout.log'}'"
    assert list(tmp_path.iterdir()) == []


def test_append_adds_to_each_log_in_order(tmp_path):
    logs = LocalSuiteLogs(LocalFiles())
    logs.start(tmp_path)
    logs.append(tmp_path, "==> a (exit 0)\none\n", "==> a (exit 0)\n")
    first = ((tmp_path / "stdout.log").read_text(encoding="utf-8"), (tmp_path / "stderr.log").read_text(encoding="utf-8"))
    logs.append(tmp_path, "==> b (exit 1)\n", "==> b (exit 1)\nboom\n")
    second = ((tmp_path / "stdout.log").read_text(encoding="utf-8"), (tmp_path / "stderr.log").read_text(encoding="utf-8"))
    assert first == ("==> a (exit 0)\none\n", "==> a (exit 0)\n")
    assert second == ("==> a (exit 0)\none\n==> b (exit 1)\n", "==> a (exit 0)\n==> b (exit 1)\nboom\n")


def test_a_replacement_character_is_written_back_out(tmp_path):
    logs = LocalSuiteLogs(LocalFiles())
    logs.start(tmp_path)
    logs.append(tmp_path, "ok � done\n", "lone \ud800 surrogate\n")
    assert (tmp_path / "stdout.log").read_bytes() == "ok � done\n".encode()
    assert (tmp_path / "stderr.log").read_bytes() == b"lone ? surrogate\n"
