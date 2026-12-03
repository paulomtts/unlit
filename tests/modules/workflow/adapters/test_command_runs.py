import sys

from unlit.infra.command_runs import CommandRuns


def test_the_output_is_the_exit_code_stdout_and_stderr():
    argv = [sys.executable, "-c", "import sys; sys.stdout.write('out'); sys.stderr.write('err'); sys.exit(3)"]

    assert CommandRuns().run(argv) == (3, "out", "err")
