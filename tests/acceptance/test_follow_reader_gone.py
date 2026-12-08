import json
import os
import socket
import subprocess
import sys
from typing import IO

import pytest

HANG_GUARD = 30

MAIN = "from unlit.bootstrap.main import main; main()"


def _through_a_pipe() -> tuple[IO[bytes], int]:
    read, write = os.pipe()
    return os.fdopen(read, "rb"), write


def _through_a_socket() -> tuple[IO[bytes], int]:
    ours, theirs = socket.socketpair()
    reader = ours.makefile("rb")
    ours.close()
    return reader, theirs.detach()


@pytest.mark.parametrize("channel", [
    pytest.param(_through_a_pipe, id="pipe"),
    pytest.param(_through_a_socket, id="socket"),
])
def test_an_idle_follow_ends_quietly_once_its_reader_is_gone(tmp_path, channel):
    reader, write = channel()
    process = subprocess.Popen(
        [sys.executable, "-c", MAIN, "watch", "--all", "--follow", "--from-now"],
        stdout=write,
        stderr=subprocess.PIPE,
        env={**os.environ, "XDG_DATA_HOME": str(tmp_path / "data")},
        cwd=tmp_path,
    )
    os.close(write)
    try:
        with reader:
            hello = reader.readline()
        _, errors = process.communicate(timeout=HANG_GUARD)
    finally:
        process.kill()
        process.wait()

    assert (json.loads(hello)["event"], process.returncode, errors) == ("watch", 0, b"")
