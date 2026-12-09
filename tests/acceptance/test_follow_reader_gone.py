import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

HANG_GUARD = 30

MAIN = "from unlit.bootstrap.main import main; main()"


SEED = textwrap.dedent(
    """
    import sys
    from datetime import UTC, datetime
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    from unlit.modules.runstore.contract import (
        HoldRun, PhaseEntry, RecordAttempt, RecordPhase, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun,
    )

    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    repo, log = Path(sys.argv[2]), sys.argv[3]
    held = app.runstore.hold_run(HoldRun(repo, "run-1"))
    app.runstore.record_run(RecordRun({
        "id": "run-1", "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
        "status": "started", "started_at": "2026-12-04T09:00:00Z",
    }))
    app.runstore.record_story(RecordStory({"card_id": "story-1", "title": "Story", "level": 0, "status": "started"}))
    app.runstore.record_subtask_row(RecordSubtaskRow("story-1", {
        "card_id": "card-1", "branch": "m5/card-1", "base_branch": "main", "status": "started",
    }))
    started = datetime(2026, 12, 4, 9, tzinfo=UTC)
    app.runstore.record_phase(RecordPhase(
        "story-1", "card-1", PhaseEntry("implement", "agent", "started", started, None, None)
    ))
    app.runstore.record_attempt(RecordAttempt("story-1", "card-1", "implement", {
        "n": 1, "status": "started", "stdout_path": log,
        "dispatch": {
            "harness": "claude", "model": "m", "role": "implementer", "cwd": str(repo),
            "prompt_path": log, "result_path": log,
        },
    }))
    app.runstore.release_run(ReleaseRun(held.token))
    """
)


def _watch(tmp: Path, environment: dict[str, str]) -> list[str]:
    return ["watch", "--all", "--follow", "--from-now"]


def _logs(tmp: Path, environment: dict[str, str]) -> list[str]:
    repo, log = tmp / "repo", tmp / "stdout.log"
    repo.mkdir()
    log.write_bytes(b"")
    subprocess.run(
        [sys.executable, "-c", SEED, environment["XDG_DATA_HOME"], str(repo), str(log)],
        env=environment, cwd=tmp, check=True, timeout=HANG_GUARD,
    )
    return ["logs", "run-1", "card-1", "--follow", "--repo-dir", str(repo)]


@pytest.mark.parametrize("command, greeting", [
    pytest.param(_watch, "watch", id="watch"),
    pytest.param(_logs, "logs", id="logs"),
])
def test_an_idle_follow_ends_quietly_once_its_reader_is_gone(tmp_path, command, greeting):
    environment = {**os.environ, "XDG_DATA_HOME": str(tmp_path / "data")}
    arguments = command(tmp_path, environment)
    read, write = os.pipe()
    process = subprocess.Popen(
        [sys.executable, "-c", MAIN, *arguments],
        stdout=write,
        stderr=subprocess.PIPE,
        env=environment,
        cwd=tmp_path,
    )
    os.close(write)
    try:
        with os.fdopen(read, "rb") as reader:
            hello = reader.readline()
        _, errors = process.communicate(timeout=HANG_GUARD)
    finally:
        process.kill()
        process.wait()

    assert (json.loads(hello)["event"], process.returncode, errors) == (greeting, 0, b"")
