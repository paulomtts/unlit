import sys

from unlit.infra.command_runs import CommandRuns


def test_the_output_is_the_exit_code_stdout_and_stderr():
    argv = [sys.executable, "-c", "import sys; sys.stdout.write('out'); sys.stderr.write('err'); sys.exit(3)"]

    assert CommandRuns().run(argv) == (3, "out", "err")


def test_output_that_is_not_utf8_is_decoded_byte_for_byte_with_surrogate_escapes():
    code = "import sys; sys.stdout.buffer.write(b'a\\xffb'); sys.stderr.buffer.write(b'\\xfe')"

    code_, out, err = CommandRuns().run([sys.executable, "-c", code])

    assert (code_, out.encode("utf-8", errors="surrogateescape"), err.encode("utf-8", errors="surrogateescape")) == (
        0, b"a\xffb", b"\xfe")
