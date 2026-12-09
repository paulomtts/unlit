import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"

RECORDING_CLAUDE = """#!{python}
import json, os, sys
names = ("TMPDIR", "CLAUDE_CODE_TMPDIR")
seen = {{name: os.environ.get(name) for name in names}}
seen["isdir"] = os.path.isdir(seen["TMPDIR"] or "")
with open({record!r}, "a", encoding="utf-8") as record:
    record.write(json.dumps(seen) + "\\n")
os.execv({python!r}, [{python!r}, {stand_in!r}, *sys.argv[1:]])
"""


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def test_every_agent_of_a_run_works_in_a_temp_folder_under_the_data_folder_that_is_gone_afterwards(
    tmp_path, monkeypatch
):
    bin_dir, record = tmp_path / "bin", tmp_path / "environments.jsonl"
    bin_dir.mkdir()
    claude = bin_dir / "claude"
    claude.write_text(
        RECORDING_CLAUDE.format(python=sys.executable, record=str(record), stand_in=str(STAND_IN)), encoding="utf-8"
    )
    claude.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    monkeypatch.chdir(repo)
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))

    def invoke(*args: str) -> dict:
        result = CliRunner().invoke(app.cli, list(args), obj=app)
        assert result.exit_code == 0, result.output
        return json.loads(result.stdout)["data"] if result.stdout.startswith("{") else {}

    invoke("init")
    milestone = invoke("add", "--title", "Milestone")["id"]
    story = invoke("add", "--title", "Story", "--parent", milestone)["id"]
    card = invoke("add", "--title", "A", "--parent", story)["id"]
    invoke(
        "run", "--card", card, "--branch-prefix", "t", "--base-branch", "main", "--isolation", "none",
        "--verify", f"test -d {shlex.quote(str(repo))}", "--repo-dir", str(repo),
    )

    seen = [json.loads(line) for line in record.read_text().splitlines()]
    temps = tmp_path / "data" / "unlit" / "tmp"
    assert len(seen) > 1
    assert [(each["CLAUDE_CODE_TMPDIR"], each["isdir"], Path(each["TMPDIR"]).parent) for each in seen] == [
        (each["TMPDIR"], True, temps) for each in seen
    ]
    assert (len({each["TMPDIR"] for each in seen}), list(temps.iterdir())) == (len(seen), [])
