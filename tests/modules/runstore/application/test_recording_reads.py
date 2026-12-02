"""Use case: each read command prints what `am` printed, given the view `am` printed it from."""
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader, ListedRun
from tests.fakes.fake_status_reader import FakeStatusReader, StoredRun
from tests.modules.runstore import recordings
from tests.modules.runstore.application.helpers import controller
from tests.modules.runstore.recordings import Question, Read, Substitution, as_unlit, printed
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    EventsShown,
    ListRuns,
    LogsShown,
    RunsShown,
    ShowEvents,
    ShowLogs,
    ShowStatus,
    StatusShown,
)

TMP = Path("/recorded/tmp")
"""What `<tmp>` stands for: the fakes read no file, so any absolute folder does."""

SHOWN = (StatusShown, RunsShown, EventsShown, LogsShown)
"""The variant each read command returns when it shows its data."""

ASKED: dict[type, Callable[[RunstoreController, object], object]] = {
    ShowStatus: RunstoreController.status,
    ListRuns: RunstoreController.runs,
    ShowEvents: RunstoreController.events,
    ShowLogs: RunstoreController.logs,
}
"""The controller method each command is asked through."""


def _folders(asked: Question) -> FakeRepoFolders:
    repos = {} if asked.repo_dir is None else {asked.repo_dir: asked.repo_dir}
    return FakeRepoFolders(repos, set(repos))


def _status(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    view = recordings.status_view(data)
    reader = FakeStatusReader(
        [StoredRun(view.run_id, asked.repo_dir, view.tree, events=view.events)], as_of_seq=view.as_of_seq, store_id=view.store_id
    )
    return {"reader": reader, "folders": _folders(asked)}, ShowStatus(asked.run, asked.repo_dir), StatusShown(as_unlit(read.data))


def _runs(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    view = recordings.runs_view(data)
    project = None if asked.all_projects else asked.repo_dir
    reader = FakeRunsReader(
        [ListedRun(entry.summary, project) for entry in view.entries], as_of_seq=view.as_of_seq, store_id=view.store_id
    )
    when = ListRuns(asked.repo_dir or Path("."), asked.all_projects, None, None)
    return {"runs_reader": reader, "folders": _folders(asked)}, when, RunsShown(as_unlit(read.data))


def _events(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    given = {"events_reader": FakeEventsReader(recordings.events_view(data)), "folders": _folders(asked)}
    return given, ShowEvents(asked.run, False, None, None, None, None, None), EventsShown(as_unlit(read.data))


def _logs(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    view = recordings.logs_view(masks.undone(recordings.status_of(read).data), data)
    given = {
        "logs_reader": FakeLogsReader(view.tree),
        "attempt_files": FakeAttemptFiles(texts=view.texts, steps=view.steps),
        "folders": _folders(asked),
    }
    when = ShowLogs(asked.run, asked.card, asked.phase, asked.attempt, False, None, asked.repo_dir)
    return given, when, LogsShown(as_unlit(read.data))


_ROWS = {"status": _status, "runs": _runs, "events": _events, "logs": _logs}
"""For each read command: the fakes holding the recorded view, the command its `argv` asks, and the variant holding
`as_unlit` of what `am` printed."""


def _row(read: Read) -> object:
    masks = Substitution.of(recordings.recording(read.scenario), TMP)
    asked = recordings.question(masks.undone(read.entry["argv"]))
    given, when, then = _ROWS[read.command](read, asked, masks.undone(read.data), masks)
    return pytest.param(given, when, then, masks, id=read.id)


def _masked(result: object, masks: Substitution) -> object:
    return type(result)(masks.redone(printed(result.data))) if isinstance(result, SHOWN) else result


@pytest.mark.parametrize("given, when, then, masks", [_row(read) for read in recordings.driven_reads()])
def test_a_driven_read_prints_what_am_printed(given: dict, when: object, then: object, masks: Substitution) -> None:
    assert _masked(ASKED[type(when)](controller(**given), when), masks) == then


def test_every_driven_read_was_printed_ok_with_exit_code_0() -> None:
    printed_otherwise = [
        read.id for read in recordings.driven_reads() if (read.entry["envelope"]["ok"], read.entry["exit_code"]) != (True, 0)
    ]
    assert printed_otherwise == []
