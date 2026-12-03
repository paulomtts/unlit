from pathlib import Path

import pytest

from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs

LOGS = Path("/case/logs")


def test_the_fake():
    fake = FakeSuiteLogs([LOGS])
    fake.files[LOGS / "stdout.log"] = "stale\n"
    port: SuiteLogs = fake
    port.start(LOGS)
    started = dict(fake.files)
    port.append(LOGS, "==> a (exit 0)\none\n", "==> a (exit 0)\n")
    port.append(LOGS, "==> b (exit 1)\n", "==> b (exit 1)\nboom\n")
    assert started == {LOGS / "stdout.log": "", LOGS / "stderr.log": ""}
    assert fake.files == {
        LOGS / "stdout.log": "==> a (exit 0)\none\n==> b (exit 1)\n",
        LOGS / "stderr.log": "==> a (exit 0)\n==> b (exit 1)\nboom\n",
    }


@pytest.mark.parametrize("call", [
    pytest.param(lambda port: port.start(Path("/case/absent")), id="start"),
    pytest.param(lambda port: port.append(Path("/case/absent"), "a", "b"), id="append"),
])
def test_the_fake_refuses_a_missing_folder_naming_the_stdout_log(call):
    port: SuiteLogs = FakeSuiteLogs([LOGS])
    with pytest.raises(FileNotFoundError) as raised:
        call(port)
    assert str(raised.value) == "[Errno 2] No such file or directory: '/case/absent/stdout.log'"
