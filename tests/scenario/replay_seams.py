"""What the replay changes in the frozen scenario modules while one scenario runs, and the form a check written for `am`
reads.

A `Seam` names one attribute of a frozen module, class or dict and how to wrap its current value; the replay test sets
it for one replay and the test framework restores it. `as_am_read` renames a value back to `am`'s texts for a check;
`check_form` says which renaming a scenario's check is given.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from tests.scenario import (
    contract_control,
    contract_reads,
    contract_run,
    detached_board_pause_resume,
    detached_pause_resume,
    detached_run,
    store_contention,
)
from tests.scenario.contract_setup import DATA_FOLDER, refusal
from tests.scenario.feed_contract import Feed
from tests.scenario.replay_subject import RUN_TREE_LINK, UNLIT_DATA, as_am
from tests.scenario.sandbox import Sandbox


@dataclass(frozen=True)
class Seam:
    """One attribute `name` of `owner` (a module, a class, or a dict and its key), replaced while a replay runs by `wrap`
    of its current value."""

    owner: object
    name: str
    wrap: Callable[[object], object]


READ_RENAMES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\(`unlit runs"), "(`agent-manager runs"),
    (re.compile(r"\(`unlit status "), "(`agent-manager status "),
    (re.compile(r"`unlit status ([^`]*)` shows the run as it stands"), r"`agent-manager status \1` shows the run as it stands"),
    (re.compile(r"/backups/unlit-"), "/backups/am-"),
)
"""Each `(unlit text, am text)` a check written for `am` reads in `am`'s form, applied in order before `as_am`: each is
the inverse of one decided difference (`refusals-name-unlit`, `backup-name`) and nothing else."""

CONTRACT_NAMES = frozenset({
    "contract_am", "contract_run", "contract_status", "contract_runs", "contract_events", "contract_logs",
    "contract_watch", "contract_backup", "contract_resume", "contract_pause", "contract_cancel", "contract_reset",
})
"""The scenarios whose checks hold `am`'s literal texts and so read `as_am_read`."""

UNLIT_STORE = "runs.db"
"""`unlit`'s run store, in its data folder."""

UNLIT_STORE_FILES = (UNLIT_STORE, f"{UNLIT_STORE}-wal", f"{UNLIT_STORE}-shm")
"""The store and the two files SQLite keeps beside it."""

UNLIT_BACKUP_PREFIX = "/backups/unlit-"
"""How `unlit`'s default backup's path starts its file name."""

AM_BACKUP_PREFIX = "/backups/am-"
"""How `am`'s default backup's path starts its file name."""

UNLIT_STORE_NAME = Seam(store_contention, "STORE_NAME", lambda _: UNLIT_STORE)
"""`store_contention.STORE_NAME`, which names `am.db`, made to name `unlit`'s `runs.db`."""


def _read_text(text: str) -> str:
    for pattern, am_text in READ_RENAMES:
        text = pattern.sub(am_text, text)
    return text


def _renamed(value: object) -> object:
    if isinstance(value, str):
        return _read_text(value)
    if isinstance(value, list):
        return [_renamed(item) for item in value]
    if isinstance(value, dict):
        return {_read_text(key): _renamed(item) for key, item in value.items()}
    return value


def as_am_read(value: object) -> object:
    """`value` with each of `READ_RENAMES` applied to every string and key, then `as_am`: lists and dicts are rebuilt,
    other values returned as they are, `value` unchanged."""
    return as_am(_renamed(value))


def check_form(name: str) -> Callable[[object], object]:
    """The renaming the scenario `name`'s check is given: `as_am_read` for `CONTRACT_NAMES`, `as_am` for any other."""
    return as_am_read if name in CONTRACT_NAMES else as_am


def reads_as_am(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]:
    """`check` run over its body renamed with `as_am_read`."""
    return lambda body: check(as_am_read(body))


def stamp_read_as_am(stamp_near: Callable[[object, datetime, datetime], bool]) -> Callable[[object, datetime, datetime], bool]:
    """`stamp_near` asked about a path whose `/backups/unlit-` is read as `/backups/am-`; a non-string path is passed on
    as it is."""

    def near(path: object, started: datetime, ended: datetime) -> bool:
        read = path.replace(UNLIT_BACKUP_PREFIX, AM_BACKUP_PREFIX) if isinstance(path, str) else path
        return stamp_near(read, started, ended)

    return near


def replace_unlit_database(feed: Feed) -> None:
    """Remove `runs.db` and its `-wal` and `-shm` siblings from the sandbox's run-tree link, so the next write opens a new
    store; a missing file is skipped and every other file is left."""
    folder = feed.sandbox.data_home / RUN_TREE_LINK
    for name in UNLIT_STORE_FILES:
        (folder / name).unlink(missing_ok=True)


REPLACED_DATABASE = Seam(Feed, "replace_database", lambda _: replace_unlit_database)
"""`feed_contract.Feed.replace_database`, which removes `am.db`, made to remove `unlit`'s store."""

def unlit_boards_folder(sandbox: Sandbox) -> Path:
    """The folder `unlit` writes a detached board's log and report to, under the sandbox's data folder."""
    return sandbox.data_home / UNLIT_DATA / "boards"


UNLIT_BOARDS = Seam(detached_run, "boards_folder", lambda _: unlit_boards_folder)
"""`detached_run.boards_folder`, which names `am`'s boards folder, made to name `unlit`'s."""

def unlit_runs_folder(sandbox: Sandbox) -> Path:
    """The folder `unlit` keeps every run's folder in, under the sandbox's data folder."""
    return sandbox.data_home / UNLIT_DATA / "runs"


UNLIT_RUNS = Seam(detached_board_pause_resume, "runs_folder", lambda _: unlit_runs_folder)
"""`detached_board_pause_resume.runs_folder`, which names `am`'s runs folder, made to name `unlit`'s."""


def unlit_run_dir(sandbox: Sandbox, run_id: str) -> Path:
    """The folder `unlit` keeps the run `run_id`'s files in, under the sandbox's data folder."""
    return unlit_runs_folder(sandbox) / run_id


UNLIT_RUN_DIR = Seam(detached_run, "run_dir", lambda _: unlit_run_dir)
"""`detached_run.run_dir`, which names a run's folder in `am`'s runs folder, made to name it in `unlit`'s."""

UNLIT_PAUSE_RUNS = Seam(detached_pause_resume, "runs_folder", lambda _: unlit_runs_folder)
"""`detached_pause_resume.runs_folder`, which names `am`'s runs folder, made to name `unlit`'s."""

CARD_SHAPE_REFUSED = refusal("CardShapeError", "card shape: milestone", "has 3 problem(s)", "{s2}", "{s3}", "{s4}")
"""What `contract_run`'s milestone dry run must show: the contract board's four subtasks have no edge between them, so
it is refused as `CardShapeError` at exit 3, naming the three later subtasks."""

SEAMS: dict[str, tuple[Seam, ...]] = {
    "feed_replaced_larger": (REPLACED_DATABASE,),
    "feed_replaced_smaller": (REPLACED_DATABASE,),
    "detached_board": (UNLIT_BOARDS,),
    "detached_board_pause_resume": (UNLIT_RUNS,),
    "detached_milestone": (UNLIT_RUN_DIR,),
    "detached_milestone_pause_resume": (UNLIT_PAUSE_RUNS,),
    "contract_am": (Seam(contract_run.CHECKS, "contract_am", reads_as_am),),
    "contract_run": (
        Seam(contract_run, "contract_run_failures", reads_as_am),
        Seam(contract_run.RUN_EXPECTS, "dry-run-creates-nothing", lambda _: CARD_SHAPE_REFUSED),
    ),
    "contract_status": (
        Seam(contract_reads, "contract_status_failures", reads_as_am),
        Seam(contract_reads, "STORE_ENTRY", lambda _: f"{DATA_FOLDER}/{UNLIT_STORE}"),
        UNLIT_STORE_NAME,
    ),
    "contract_runs": (Seam(contract_reads, "contract_runs_failures", reads_as_am),),
    "contract_events": (Seam(contract_reads, "contract_events_failures", reads_as_am),),
    "contract_logs": (Seam(contract_reads.CHECKS, "contract_logs", reads_as_am),),
    "contract_watch": (Seam(contract_reads.CHECKS, "contract_watch", reads_as_am),),
    "contract_backup": (
        Seam(contract_reads, "contract_backup_failures", reads_as_am),
        Seam(contract_reads, "stamp_near", stamp_read_as_am),
        Seam(contract_reads, "DATA_FOLDER", lambda _: UNLIT_DATA),
    ),
    "contract_resume": (Seam(contract_control.CHECKS, "contract_resume", reads_as_am),),
    "contract_pause": (Seam(contract_control, "contract_pause_failures", reads_as_am),),
    "contract_cancel": (Seam(contract_control, "contract_cancel_failures", reads_as_am),),
    "contract_reset": (Seam(contract_control, "contract_reset_failures", reads_as_am),),
    "store_busy_exit_3": (UNLIT_STORE_NAME,),
}
"""Each scenario that needs one, to the seams the replay sets while it runs: every contract scenario's inline check
reads `as_am_read`; `contract_run`'s check expects its milestone dry run refused as `CARD_SHAPE_REFUSED` and still
checks it created nothing (deviation "A misshapen milestone is refused before anything starts"); `contract_status`'s
store entry and locked file, and `store_busy_exit_3`'s locked file, are `runs.db` (deviation "The run database is
`runs.db`"); `contract_backup`'s stamp reads `unlit`'s default backup name and its backups folder is `unlit`'s
(deviations "The default backup is named for `unlit`" and "The run tree lies in `unlit`'s data folder"); the two
replaced-database feeds remove `runs.db`; `detached_board`'s check looks for the board's log and report in `unlit`'s
boards folder, `detached_board_pause_resume`'s for the watch's runs folder in `unlit`'s runs folder,
`detached_milestone`'s compares the detach's log with `unlit`'s run folder, and `detached_milestone_pause_resume`'s the
watch's runs folder with `unlit`'s runs folder (deviation "The run tree lies in `unlit`'s data folder")."""
