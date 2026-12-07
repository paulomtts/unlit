"""The replay's subject: `unlit` answering every `am` and `brd` command a scenario runs, and the names a check written
for `am` reads.

A scenario runs `uv run --project <pin> am <args>`; with `replay_pin` naming this repository, whose environment holds no
`am`, `uv` finds the `am` shim first on the sandbox's `PATH`, and the shim replaces itself with `unlit`. `unlit` is only
ever reached as a process.
"""

import os
import re
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from tests.scenario import detached_board_pause_resume, detached_pause_resume, live_control, masking, recorder, recording, story_run
from tests.scenario.drive import VERIFY_VARIABLE, Pin
from tests.scenario.sandbox import Sandbox, build_sandbox, git

UNLIT = Path(sys.executable).with_name("unlit")
"""The `unlit` entry point of this interpreter's environment."""

REPOSITORY = Path(__file__).parents[2]
"""This repository's root: the project `uv run --project` is given in place of the pinned `am`."""

SHIM_FOLDER = "subject"
"""The folder, beside the sandbox in the replay's temporary folder, holding the `am` and `brd` shims."""

RUN_TREE_LINK = "agent-manager"
"""The name under the sandbox's data folder that `drive.run_dir` reads, linked to `unlit`'s data folder."""

UNLIT_DATA = "unlit"
"""`unlit`'s folder under the sandbox's data folder."""

UNLIT_VERIFY_VARIABLE = "UNLIT_VERIFY_JSON"
"""The variable `unlit` reads the verification list from, which the `am` shim sets from `VERIFY_VARIABLE`."""

UNLIT_BACKUP_STAMP = re.compile(r"(?<![A-Za-z0-9])(?:unlit-\d{8}T\d{6}Z\.db)(?![A-Za-z0-9])")
"""`unlit backup`'s default file name, `unlit-` and a UTC stamp, with the boundaries of `masking.BACKUP_STAMP`."""

UNLIT_BACKUP_PLACEHOLDER = "unlit-<stamp>.db"
"""What `UNLIT_BACKUP_STAMP` is replaced by."""

REPLAYED: tuple[str, ...] = (
    "one_card_run",
    "wiring_card_run",
    "wiring_critic_spec_once",
    "wiring_critic_plan_once",
    "wiring_critic_spec_twice",
    "wiring_critic_both_once",
    "wiring_ignored_documents",
    "wiring_usage_limit_far",
    "wiring_usage_limit_waited",
    "story_blocked_refused",
    "story_two_in_sequence",
    "story_detached_pause_resume",
    "feed_snapshot_race",
    "feed_cursor_above_head",
    "feed_cursor_at_head",
    "feed_replaced_larger",
    "feed_replaced_smaller",
    "feed_from_now",
    "feed_refusals",
    "feed_since_seq_resume",
    "milestone_card_killed_in_plan",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "board_two_independent",
    "board_escalated_blocks_dependent",
    "board_one_slot",
    "board_claim_refused",
    "board_two_blockers_refused",
    "board_relaunch_stacks",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
    "detached_board_pause_resume",
    "live_pause_resume",
    "live_cancel_relaunch",
    "live_reset_relaunch",
    "signals_unisolated_detached",
    "signals_bwrap_foreground",
    "signals_bwrap_detached",
    "timeout_killed_and_resumed",
    "multi_repo_dir_refused",
    "multi_two_prefixes",
    "store_two_processes_in_order",
    "contract_am",
    "contract_run",
    "contract_status",
    "contract_runs",
    "contract_events",
    "contract_logs",
    "contract_watch",
    "contract_pause",
    "contract_cancel",
    "contract_reset",
)
"""The scenarios the replay runs and compares with their recordings."""

CHECKED_ONLY: tuple[str, ...] = (
    "contract_backup",
    "contract_resume",
    "milestone_review_fail_relaunch",
    "milestone_parked_continues",
    "parallel_one_lane",
    "parallel_relaunch_after_escalation",
    "board_blocked_pair",
    "board_stacks_on_blocker",
    "board_three_chain",
    "detached_board",
    "detached_milestone",
    "detached_milestone_pause_resume",
    "multi_claimed_card_refused",
    "multi_prefix_in_use_refused",
    "multi_resume_takes_over",
    "store_busy_exit_3",
)
"""The scenarios the replay runs against `unlit` and checks with their own checks, whose form a decided difference that
no rewrite expresses keeps from being compared with their recording."""

AM_SHIM = """import os
import sys

target = {target!r}
environment = dict(os.environ)
if {source!r} in environment:
    environment[{renamed!r}] = environment.pop({source!r})
os.execve(target, [target, *sys.argv[1:]], environment)
"""

BRD_SHIM = """import os
import sys

target = {target!r}
os.execve(target, [target, *sys.argv[1:]], dict(os.environ))
"""

KEY_PREFIX = re.compile(r"(?<![A-Za-z0-9_-])unlit-key:")
VARIABLE_PREFIX = re.compile(r"(?<![A-Za-z0-9_])UNLIT_(?=[A-Z])")
PROGRAM = re.compile(r"(?<![A-Za-z0-9_-])unlit(?![A-Za-z0-9_-])")


def _write_shim(path: Path, source: str) -> Path:
    path.write_text(f"#!{sys.executable}\n{source}", encoding="utf-8")
    path.chmod(0o755)
    return path


def install_shims(folder: Path, target: Path = UNLIT) -> tuple[Path, Path]:
    """Write the executables `folder / "am"` and `folder / "brd"`, making `folder` if missing, and return them.

    Each replaces itself with `target`, its own arguments after `target`, in the same working folder. `brd` keeps its
    environment; `am` moves a present `AM_VERIFY_JSON` to `UNLIT_VERIFY_JSON`, an empty value kept empty, and changes
    nothing else.
    """
    folder.mkdir(parents=True, exist_ok=True)
    am = _write_shim(
        folder / "am", AM_SHIM.format(target=str(target), source=VERIFY_VARIABLE, renamed=UNLIT_VERIFY_VARIABLE)
    )
    brd = _write_shim(folder / "brd", BRD_SHIM.format(target=str(target)))
    return am, brd


def replay_pin() -> Pin:
    """This repository and the full sha of its `HEAD`, standing where a scenario expects the pinned `am`."""
    return Pin(REPOSITORY, git(os.environ, REPOSITORY, "rev-parse", "HEAD").strip())


def build_replay_sandbox(folder: Path) -> Sandbox:
    """A sandbox under `folder / "sandbox"` whose `am` and `brd` are the shims of `folder / SHIM_FOLDER`.

    Its `PATH` is the stand-in's folder, then the shims, then the inherited `PATH`, so an installed `am` or `brd` is
    never reached. Its data folder holds `agent-manager`, a relative link to `unlit`, so a scenario reading `am`'s run
    tree reads `unlit`'s.
    """
    shims = folder / SHIM_FOLDER
    install_shims(shims)
    data = folder / "sandbox" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / RUN_TREE_LINK).symlink_to(UNLIT_DATA, target_is_directory=True)
    return build_sandbox(folder / "sandbox", search_path=f"{shims}{os.pathsep}{os.environ['PATH']}")


def _as_am_text(text: str) -> str:
    text = KEY_PREFIX.sub("am-key:", text)
    text = VARIABLE_PREFIX.sub("AM_", text)
    return PROGRAM.sub("am", text)


def as_am(value: object) -> object:
    """`value` with `masking.as_unlit`'s renaming undone in every string and key: `unlit-key:` to `am-key:`, `UNLIT_X` to
    `AM_X`, the word `unlit` to `am`, with `as_unlit`'s boundaries.

    Lists and dicts are rebuilt, other values returned as they are; `value` is not changed.
    """
    if isinstance(value, str):
        return _as_am_text(value)
    if isinstance(value, list):
        return [as_am(item) for item in value]
    if isinstance(value, dict):
        return {_as_am_text(key): as_am(item) for key, item in value.items()}
    return value


def in_am_form(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]:
    """`check` run over its body renamed back with `as_am`."""
    return lambda body: check(as_am(body))


CHECK_SEAMS: dict[str, tuple[ModuleType, str]] = {
    "one_card_run": (recorder, "one_card_run_failures"),
    "story_detached_pause_resume": (story_run, "story_detached_pause_resume_failures"),
    "detached_milestone_pause_resume": (detached_pause_resume, "detached_milestone_pause_resume_failures"),
    "detached_board_pause_resume": (detached_board_pause_resume, "detached_board_pause_resume_failures"),
    "live_pause_resume": (live_control, "live_pause_resume_failures"),
    "live_reset_relaunch": (live_control, "live_reset_relaunch_failures"),
}
"""Each scenario the replay runs whose function calls its own check through a module attribute and whose check reads
`am`'s names, to that `(module, attribute)`: the replay sets it to `in_am_form` of itself while the scenario runs."""


def _masked_backup_text(text: str) -> str:
    return UNLIT_BACKUP_STAMP.sub(UNLIT_BACKUP_PLACEHOLDER, text)


def mask_unlit_backups(value: object) -> object:
    """`value` with every `UNLIT_BACKUP_STAMP` in its strings and keys replaced by `UNLIT_BACKUP_PLACEHOLDER`: lists and
    dicts are rebuilt, other values returned as they are, `value` unchanged."""
    if isinstance(value, str):
        return _masked_backup_text(value)
    if isinstance(value, list):
        return [mask_unlit_backups(item) for item in value]
    if isinstance(value, dict):
        return {_masked_backup_text(key): mask_unlit_backups(item) for key, item in value.items()}
    return value


def replay(name: str, folder: Path) -> dict:
    """Run the scenario `name` in a replay sandbox under `folder` and return its body masked as a recording is, and with
    `unlit`'s default backup name masked by `mask_unlit_backups`, stamped with `format` and `scenario`, without `am`.

    `folder` is the temporary root the mask is given. A `RecordingError`, `SandboxError` or `MaskError` the scenario
    raises propagates.
    """
    body = recorder.SCENARIOS[name](build_replay_sandbox(folder), replay_pin())
    masked = mask_unlit_backups(masking.mask(body, folder))
    return {**masked, "format": recording.format_of(masked), "scenario": name}
