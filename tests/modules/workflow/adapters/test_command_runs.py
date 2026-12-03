import sys

from unlit.infra.command_runs import CommandRuns


def test_the_output_names_the_argv_the_program_was_started_with():
    argv = [sys.executable, "-c", "import sys; sys.stdout.write('out'); sys.stderr.write('err'); sys.exit(3)"]

    output = CommandRuns().run(argv)

    assert (output.returncode, output.stdout, output.stderr, output.argv) == (3, "out", "err", tuple(argv))
