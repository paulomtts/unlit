"""Guard: a test session leaves no `unlit-sandbox-*` folder in the `TMPDIR` it was given, and a session keeps at most one
earlier sandbox while it runs."""
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).parents[2]

PROBE = '''from tests.fakes.edges import SANDBOX, fresh_sandbox


def test_fresh_sandboxes_keep_one_earlier():
    fresh_sandbox()
    (SANDBOX / "file").write_text("x")
    fresh_sandbox()
    fresh_sandbox()
    assert sorted(path.name for path in SANDBOX.parent.iterdir()) == ["now", "now-2"]
'''


def test_a_session_removes_its_sandbox_from_the_tmpdir_it_was_given(tmp_path: Path) -> None:
    given = tmp_path / "tmpdir"
    given.mkdir()
    probe = tmp_path / "probe"
    probe.mkdir()
    (probe / "test_probe.py").write_text(PROBE)
    env = {**os.environ, "TMPDIR": str(given), "PYTEST_ADDOPTS": ""}

    session = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(probe), str(probe)],
        cwd=PROJECT, env=env, capture_output=True, text=True, check=False,
    )

    assert (session.returncode, sorted(path.name for path in given.iterdir())) == (0, []), session.stdout
