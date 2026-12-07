"""The whole help `unlit` prints, with the drive's terminal pins, for the `--help` commands of the recordings whose form
the replay does not compare: `contract_backup`'s and `contract_resume`'s."""

import os
import subprocess

import pytest

from tests.scenario.drive import AM_TIMEOUT, TERMINAL_PINS, TERMINAL_VARIABLES
from tests.scenario.replay_subject import UNLIT

HELP = {
    "backup": "\n".join((
        "                                                                                                    ",
        " Usage: unlit backup [OPTIONS]                                                                      ",
        "                                                                                                    ",
        " Copy `runs.db` to a new file through SQLite's online-backup API: safe while runs are live, never   ",
        " overwriting an existing file.                                                                      ",
        "                                                                                                    ",
        "╭─ Options ────────────────────────────────────────────────────────────────────────────────────────╮",
        "│ --out           <path>  The file to create; default <data dir>/backups/unlit-<UTC stamp>.db.     │",
        "│ --pretty        <bool>  Indent the JSON envelope.                                                │",
        "│ --help          <bool>  Show this message and exit.                                              │",
        "╰──────────────────────────────────────────────────────────────────────────────────────────────────╯",
        "",
        "",
    )),
    "resume": "\n".join((
        "                                                                                                    ",
        " Usage: unlit resume [OPTIONS] {RUN_ID}                                                             ",
        "                                                                                                    ",
        " Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.         ",
        "                                                                                                    ",
        " No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are        ",
        " recorded. A `task` run                                                                             ",
        " continues its one subtask; a `milestone` run continues the whole milestone under the same run id.  ",
        "                                                                                                    ",
        "╭─ Arguments ──────────────────────────────────────────────────────────────────────────────────────╮",
        "│ *    RUN_ID      <str>  The run to pick back up. [required]                                      │",
        "╰──────────────────────────────────────────────────────────────────────────────────────────────────╯",
        "╭─ Options ────────────────────────────────────────────────────────────────────────────────────────╮",
        "│ --repo-dir                     <path>           The repository and unlit board to work in.       │",
        "│                                                 [default: .]                                     │",
        "│ --allow-no-verification        <bool>           A run started with the opt-out keeps it. Passed, │",
        "│                                                 this adds the opt-out to a run that lacked it,   │",
        "│                                                 and the run records it.                          │",
        "│ --verify                       <list[str]>      Omitted, the run's recorded suite is used.       │",
        "│                                                 Passed, it replaces the recorded suite for what  │",
        "│                                                 starts afresh and is recorded. A walk continued  │",
        "│                                                 from a checkpoint still keeps the checkpoint's   │",
        "│                                                 suite, and says so in `warnings` when a passed   │",
        "│                                                 one differs.                                     │",
        "│ --isolation                    <none>           Omitted, the run's recorded launcher is restored │",
        "│                                                 and re-probed, and a run recorded isolated is    │",
        "│                                                 refused if this host can no longer start it.     │",
        "│                                                 `none` runs the rest of it without isolation, on │",
        "│                                                 purpose, and records that.                       │",
        "│ --harness-timeout              [PHASE=]SECONDS  The harness timeout in seconds (60 to 86400),    │",
        "│                                                 repeatable: a bare value is the run's default,   │",
        "│                                                 PHASE=SECONDS overrides one agent phase.         │",
        "│                                                 Replaces both recorded values and is recorded;   │",
        "│                                                 without it the run keeps the timeouts it was     │",
        "│                                                 started with.                                    │",
        "│ --pretty                       <bool>           Indent the JSON envelope.                        │",
        "│ --help                         <bool>           Show this message and exit.                      │",
        "╰──────────────────────────────────────────────────────────────────────────────────────────────────╯",
        "",
        "",
    )),
}


@pytest.mark.parametrize("command", list(HELP))
def test_the_help_of_a_command_a_checked_only_recording_asks_is_pinned(command: str) -> None:
    inherited = {name: value for name, value in os.environ.items() if name not in TERMINAL_VARIABLES}
    completed = subprocess.run(
        [str(UNLIT), command, "--help"], env={**inherited, **dict(TERMINAL_PINS)}, capture_output=True, text=True,
        stdin=subprocess.DEVNULL, timeout=AM_TIMEOUT,
    )

    assert (completed.returncode, completed.stdout, completed.stderr) == (0, HELP[command], "")
