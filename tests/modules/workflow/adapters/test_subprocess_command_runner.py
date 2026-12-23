import asyncio
import dataclasses
import inspect
import json
import os
import select
import shutil
import signal
import sys
import threading

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.adapters.subprocess_command_runner import VERIFY_TIMEOUT, SubprocessCommandRunner
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.command_result import CommandResult

PARENT = {"PATH": os.defpath}

STDIN_AT_EOF = "import sys\nraise SystemExit(0 if sys.stdin.read() == '' else 4)\n"

IN_A_SESSION_OF_ITS_OWN = "import os\nraise SystemExit(0 if os.getsid(0) == os.getpid() else 5)\n"

SHOWS_THE_IDS = (
    "import json, os\n"
    "print(json.dumps({k: os.environ.get(k) for k in ('UNLIT_RUN_ID', 'UNLIT_CARD_ID', 'UNLIT_TEST_SENTINEL', 'PATH')}))\n"
)

NICED = PARENT

SHOWS_THE_NICENESS = "import os\nprint(os.nice(0))\n"

OWN = f"{os.nice(0)}\n"

RAISED = f"{min(19, os.nice(0) + 10)}\n"

GRANDCHILD = "import os, sys, time\nos.write(os.open(sys.argv[1], os.O_WRONLY), b'r')\ntime.sleep(30)\n"

HANGING_WITH_A_GRANDCHILD = (
    "import subprocess, sys, time\n"
    "print('ready', flush=True)\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
    "time.sleep(30)\n"
)

EXITING_UNDER_A_GRANDCHILD = (
    "import subprocess, sys\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
)

TOUCH_64_MIB_THEN_SPIN = (
    "import time\n"
    "block = bytearray(64 * 1024 * 1024)\n"
    "for at in range(0, len(block), 4096):\n"
    "    block[at] = 1\n"
    "while time.process_time() < 0.2:\n"
    "    pass\n"
)

BURNING = TOUCH_64_MIB_THEN_SPIN + "print(len(block))\n"

BURNING_THEN_HANGING = TOUCH_64_MIB_THEN_SPIN + "print('ready', flush=True)\ntime.sleep(30)\n"


def _python(code: str, *args: str) -> list[str]:
    return [sys.executable, "-c", code, *args]


def _runner(parent: dict[str, str] = PARENT, timeout: float = VERIFY_TIMEOUT) -> SubprocessCommandRunner:
    return SubprocessCommandRunner(ChildProcesses(), parent, LocalFiles(), timeout)


def _without_usage(result: CommandResult) -> CommandResult:
    return dataclasses.replace(result, usage=None)


def test_the_exit_code_and_both_streams_are_returned(tmp_path):
    code = "import sys\nprint('out')\nsys.stderr.write('err\\n')\nraise SystemExit(3)\n"
    assert _without_usage(_runner().run(_python(code), str(tmp_path), None)) == CommandResult(3, "out\n", "err\n")


def test_a_command_reports_its_resource_use(tmp_path):
    runner = SubprocessCommandRunner(ChildProcesses(), PARENT, LocalFiles(), monotonic=iter([10.0, 12.5]).__next__)
    result = runner.run(_python(BURNING), str(tmp_path), None)
    assert _without_usage(result) == CommandResult(0, f"{64 * 1024 * 1024}\n", "")
    assert isinstance(result.usage, ResourceUse)
    assert result.usage.wall_seconds == 2.5
    assert result.usage.cpu_seconds >= 0.1
    assert result.usage.peak_rss_kb >= 60000


def test_a_timed_out_command_keeps_no_usage_it_does_not_have(tmp_path):
    runner = SubprocessCommandRunner(
        ChildProcesses(), PARENT, LocalFiles(), timeout=3.0, monotonic=iter([10.0, 11.5]).__next__
    )
    result = runner.run(_python(BURNING_THEN_HANGING), str(tmp_path), None)
    assert _without_usage(result) == CommandResult.timed_out(3.0, "ready\n", "")
    assert isinstance(result.usage, ResourceUse)
    assert result.usage.wall_seconds == 1.5
    assert result.usage.cpu_seconds >= 0.1
    assert result.usage.peak_rss_kb >= 60000
    assert CommandResult.timed_out(3.0, "ready\n", "").usage is None


def test_the_command_runs_in_its_cwd(tmp_path):
    result = _runner().run(_python("import os\nprint(os.getcwd())\n"), str(tmp_path), None)
    assert _without_usage(result) == CommandResult(0, f"{LocalFiles().real_path(tmp_path)}\n", "")


def test_stdin_is_at_eof(tmp_path):
    assert _runner().run(_python(STDIN_AT_EOF), str(tmp_path), None).exit_code == 0


def test_the_command_runs_in_a_session_of_its_own(tmp_path):
    assert _runner().run(_python(IN_A_SESSION_OF_ITS_OWN), str(tmp_path), None).exit_code == 0


def test_undecodable_output_is_replaced(tmp_path):
    result = _runner().run(_python("import sys\nsys.stdout.buffer.write(b'ok \\xff done\\n')\n"), str(tmp_path), None)
    assert _without_usage(result) == CommandResult(0, "ok � done\n", "")


def test_crlf_output_reads_as_newlines(tmp_path):
    result = _runner().run(_python("import sys\nsys.stdout.buffer.write(b'one\\r\\ntwo\\rthree\\n')\n"), str(tmp_path), None)
    assert _without_usage(result) == CommandResult(0, "one\ntwo\nthree\n", "")


def test_a_signal_kill_is_a_negative_code(tmp_path):
    result = _runner().run(_python("import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n"), str(tmp_path), None)
    assert _without_usage(result) == CommandResult(-signal.SIGKILL, "", "")


def test_shell_metacharacters_are_argv_words(tmp_path):
    marker = tmp_path / "shell-ran.txt"
    argv = _python("import sys\nprint(sys.argv[1:])\n", ";", "touch", str(marker))
    result = _runner().run(argv, str(tmp_path), None)
    assert _without_usage(result) == CommandResult(0, f"[';', 'touch', '{marker}']\n", "")
    assert not marker.exists()


@pytest.mark.parametrize("nice", [0, 10])
@pytest.mark.parametrize("make, error", [
    pytest.param(lambda folder: ([str(folder / "no-such-tool")], str(folder)), FileNotFoundError, id="a missing executable"),
    pytest.param(lambda folder: ([str(folder / "plain.sh")], str(folder)), PermissionError, id="a file without the execute bit"),
    pytest.param(lambda folder: ([sys.executable, "-c", "pass"], str(folder / "absent")), FileNotFoundError, id="a missing cwd"),
])
def test_a_command_that_cannot_start_raises(tmp_path, make, error, nice):
    (tmp_path / "plain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    argv, cwd = make(tmp_path)
    with pytest.raises(error):
        _runner().run(argv, cwd, None, nice=nice)


def test_a_missing_bare_program_still_raises_under_nice(tmp_path):
    with pytest.raises(FileNotFoundError):
        _runner(NICED).run(["no-such-tool-for-unlit"], str(tmp_path), None, nice=10)


def test_a_command_runs_under_nice_and_is_reported_as_written(tmp_path):
    assert shutil.which("nice", path=NICED["PATH"]) is not None
    result = _runner(NICED).run(_python(SHOWS_THE_NICENESS), str(tmp_path), None, nice=10)
    assert _without_usage(result) == CommandResult(0, RAISED, "")


def test_without_nice_on_the_path_the_command_runs_as_it_is(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    result = _runner({"PATH": str(empty)}).run(_python(SHOWS_THE_NICENESS), str(tmp_path), None, nice=10)
    assert _without_usage(result) == CommandResult(0, OWN, "")


def test_a_niceness_of_zero_runs_the_command_as_it_is(tmp_path):
    result = _runner(NICED).run(_python(SHOWS_THE_NICENESS), str(tmp_path), None, nice=0)
    assert _without_usage(result) == CommandResult(0, OWN, "")


def test_an_overlay_path_without_nice_still_starts_the_command(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    result = _runner(NICED).run(_python(SHOWS_THE_NICENESS), str(tmp_path), {"PATH": str(empty)}, nice=10)
    assert _without_usage(result) == CommandResult(0, RAISED, "")


STALE = {"UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}


@pytest.mark.parametrize("parent, overlay, seen", [
    pytest.param({"UNLIT_TEST_SENTINEL": "kept", **PARENT}, {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"},
                 {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": "kept", "PATH": os.defpath},
                 id="both ids are overlaid and the rest is kept"),
    pytest.param({**STALE, "UNLIT_TEST_SENTINEL": "kept", **PARENT}, {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"},
                 {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": "kept", "PATH": os.defpath},
                 id="the overlay replaces stale inherited ids"),
    pytest.param({**STALE, "UNLIT_TEST_SENTINEL": "kept", **PARENT}, None,
                 {"UNLIT_RUN_ID": None, "UNLIT_CARD_ID": None, "UNLIT_TEST_SENTINEL": "kept", "PATH": os.defpath},
                 id="no overlay never leaks an inherited id"),
    pytest.param({**STALE, **PARENT}, {"UNLIT_CARD_ID": "c-1"},
                 {"UNLIT_RUN_ID": None, "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": None, "PATH": os.defpath},
                 id="one overlaid id still drops the other inherited one"),
])
def test_the_child_environment(tmp_path, parent, overlay, seen):
    result = _runner(parent).run(_python(SHOWS_THE_IDS), str(tmp_path), overlay)
    assert _without_usage(result) == CommandResult(0, json.dumps(seen) + "\n", "")


def test_the_parent_environment_is_never_changed(tmp_path):
    parent = {"UNLIT_RUN_ID": "outer", **PARENT}
    runner = _runner(parent)
    first = runner.run(_python(SHOWS_THE_IDS), str(tmp_path), {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"})
    parent["UNLIT_TEST_SENTINEL"] = "added after construction"
    second = runner.run(_python(SHOWS_THE_IDS), str(tmp_path), None)
    seen = [json.loads(result.stdout) for result in (first, second)]
    assert parent == {"UNLIT_RUN_ID": "outer", "PATH": os.defpath, "UNLIT_TEST_SENTINEL": "added after construction"}
    assert seen == [
        {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1", "UNLIT_TEST_SENTINEL": None, "PATH": os.defpath},
        {"UNLIT_RUN_ID": None, "UNLIT_CARD_ID": None, "UNLIT_TEST_SENTINEL": None, "PATH": os.defpath},
    ]


def _grandchild_fifo(tmp_path):
    fifo = tmp_path / "alive.fifo"
    os.mkfifo(fifo)
    return fifo, os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)


def _ready_then_closed(reader: int) -> tuple[bytes, bytes]:
    select.select([reader], [], [], 5.0)
    ready = os.read(reader, 1)
    select.select([reader], [], [], 5.0)
    return ready, os.read(reader, 1)


@pytest.mark.parametrize("code, stdout", [
    pytest.param(HANGING_WITH_A_GRANDCHILD, "ready\n", id="a hung command"),
    pytest.param(EXITING_UNDER_A_GRANDCHILD, "", id="a command that exits 0 but leaves a grandchild holding its streams"),
])
def test_a_timeout_kills_what_the_command_started(tmp_path, code, stdout):
    fifo, reader = _grandchild_fifo(tmp_path)
    try:
        result = _runner(timeout=2.0).run(_python(code, str(fifo)), str(tmp_path), None)
        seen = _ready_then_closed(reader)
    finally:
        os.close(reader)
    assert _without_usage(result) == CommandResult.timed_out(2.0, stdout, "")
    assert seen == (b"r", b"")


def test_the_default_timeout_is_an_hour():
    default = inspect.signature(SubprocessCommandRunner).parameters["timeout"].default
    assert (VERIFY_TIMEOUT, default) == (3600.0, VERIFY_TIMEOUT)


@pytest.mark.parametrize("name, directory", [
    pytest.param("folder", True, id="a folder"),
    pytest.param("file.txt", False, id="a file"),
    pytest.param("missing", False, id="a missing path"),
    pytest.param("link", True, id="a symlink to a folder"),
])
def test_is_directory(tmp_path, name, directory):
    (tmp_path / "folder").mkdir()
    (tmp_path / "file.txt").write_text("", encoding="utf-8")
    (tmp_path / "link").symlink_to(tmp_path / "folder")
    assert _runner().is_directory(str(tmp_path / name)) is directory


@pytest.mark.parametrize("program, resolves", [
    pytest.param("tool-on-path", True, id="a bare name in a folder on the given PATH"),
    pytest.param("tool-nowhere", False, id="a bare name nowhere"),
    pytest.param("tool-in-cwd", True, id="a bare name not on PATH but a file in cwd"),
    pytest.param("{root}/bin/tool-on-path", True, id="an absolute file"),
    pytest.param("{root}/bin/absent", False, id="an absolute missing path"),
    pytest.param("./tool-in-cwd", True, id="a relative path present in cwd"),
    pytest.param("./absent", False, id="a relative path absent from cwd"),
    pytest.param("sh", False, id="a bare name on this process's PATH but not on the given one"),
    pytest.param("./pyproject.toml", False, id="a relative path present in the repository root the gates run from, absent from cwd"),
])
def test_resolves(tmp_path, program, resolves):
    (tmp_path / "bin").mkdir()
    (tmp_path / "wt").mkdir()
    (tmp_path / "bin" / "tool-on-path").write_text("#!/bin/sh\n", encoding="utf-8")
    (tmp_path / "bin" / "tool-on-path").chmod(0o755)
    (tmp_path / "wt" / "tool-in-cwd").write_text("#!/bin/sh\n", encoding="utf-8")
    runner = _runner({"PATH": str(tmp_path / "bin")})
    assert runner.resolves(program.format(root=tmp_path), str(tmp_path / "wt")) is resolves


def test_cancelling_the_call_that_runs_a_command_kills_what_the_command_started(tmp_path):
    fifo, reader = _grandchild_fifo(tmp_path)
    finished = threading.Event()
    results: list[CommandResult] = []

    def run():
        results.append(_runner().run(_python(HANGING_WITH_A_GRANDCHILD, str(fifo)), str(tmp_path), None))
        finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_step(run, {}))
        ready = await asyncio.to_thread(select.select, [reader], [], [], 5.0)
        assert ready[0] and os.read(reader, 1) == b"r"
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(finished.wait, 5.0)

    try:
        asyncio.run(scenario())
        select.select([reader], [], [], 5.0)
        closed = os.read(reader, 1)
    finally:
        os.close(reader)

    assert (closed, results[0].exit_code) == (b"", -signal.SIGKILL)


ESCAPED_SLEEPER = (
    "import os, sys, time\n"
    "fd = os.open(sys.argv[1], os.O_WRONLY)\n"
    "os.write(fd, str(os.getpid()).encode())\n"
    "time.sleep(30)\n"
)

LEAVING_A_SLEEPER_IN_ANOTHER_SESSION = (
    "import subprocess, sys\n"
    "print('before', flush=True)\n"
    f"subprocess.Popen([sys.executable, '-c', {ESCAPED_SLEEPER!r}, sys.argv[1]], start_new_session=True)\n"
    "raise SystemExit(0)\n"
)


def test_a_descendant_that_left_the_group_and_holds_the_streams_does_not_block_the_timeout(tmp_path):
    fifo, reader = _grandchild_fifo(tmp_path)
    runner = SubprocessCommandRunner(ChildProcesses(drain_timeout=0.2), PARENT, LocalFiles(), 2.0)
    finished = threading.Event()
    results: list[CommandResult] = []

    def run():
        results.append(runner.run(_python(LEAVING_A_SLEEPER_IN_ANOTHER_SESSION, str(fifo)), str(tmp_path), None))
        finished.set()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    sleeper: int | None = None
    try:
        select.select([reader], [], [], 5.0)
        sleeper = int(os.read(reader, 32))
        assert finished.wait(10.0)
    finally:
        os.close(reader)
        if sleeper is not None:
            os.kill(sleeper, signal.SIGKILL)

    assert [_without_usage(result) for result in results] == [CommandResult.timed_out(2.0, "before\n", "")]
