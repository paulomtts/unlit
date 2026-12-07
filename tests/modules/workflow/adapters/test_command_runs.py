import subprocess
import sys

import pytest

from unlit.infra.command_runs import CommandRuns


def test_the_output_is_the_exit_code_stdout_and_stderr():
    argv = [sys.executable, "-c", "import sys; sys.stdout.write('out'); sys.stderr.write('err'); sys.exit(3)"]

    assert CommandRuns().run(argv) == (3, "out", "err")


def test_output_that_is_not_utf8_is_decoded_byte_for_byte_with_surrogate_escapes():
    code = "import sys; sys.stdout.buffer.write(b'a\\xffb'); sys.stderr.buffer.write(b'\\xfe')"

    code_, out, err = CommandRuns().run([sys.executable, "-c", code])

    assert (code_, out.encode("utf-8", errors="surrogateescape"), err.encode("utf-8", errors="surrogateescape")) == (
        0, b"a\xffb", b"\xfe")


def test_a_program_that_outlives_its_timeout_is_killed_and_raises():
    with pytest.raises(subprocess.TimeoutExpired):
        CommandRuns().run([sys.executable, "-c", "import time; time.sleep(600)"], timeout=0.2)

