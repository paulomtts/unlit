"""`wired` records each seed through the real runstore, so a later test reads it back as the program would."""
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX, fresh_sandbox
from tests.fakes.fake_polls import FakePolls
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, newer_store, wired
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    ListCheckpointCards,
    LoadRun,
    ReadRecordedRun,
    ReadRefused,
    RunRecorded,
    SavedEntry,
    ShowRunCheckpoint,
)

STORY = {"card_id": "s1", "title": "Story one", "level": 0}
SUBTASK = {"card_id": "c1", "branch": "t/c1", "base_branch": "main"}
ENTRY = CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None)


def test_a_seeded_run_reads_back_through_the_real_store():
    runstore = wired(runs=[RecordedRunSeed("r1", status="done", stories=(STORY,), subtasks=(("s1", SUBTASK),))]).runstore
    answer = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(answer, RunRecorded)
    assert (answer.run["status"], [story["card_id"] for story in answer.run["stories"]]) == ("done", ["s1"])
    assert [subtask["card_id"] for subtask in answer.run["stories"][0]["subtasks"]] == ["c1"]


def test_a_seeded_checkpoint_shows_for_its_card():
    runstore = wired(runs=[RecordedRunSeed("r1", checkpoints=(("c1", ENTRY),))]).runstore
    assert runstore.show_run_checkpoint(ShowRunCheckpoint("r1", "c1")) == CheckpointShown(SavedEntry("r1", "c1", 0, ENTRY))


def test_a_seed_without_a_status_is_a_started_run_of_its_repository():
    runstore = wired(runs=[RecordedRunSeed("r1"), RecordedRunSeed("r2", repository=SANDBOX / "other")]).runstore
    first = runstore.load_run(LoadRun(REPO, "r1"))
    second = runstore.load_run(LoadRun(SANDBOX / "other", "r2"))
    assert (first.run["status"], second.run["repo_dir"]) == ("started", str(SANDBOX / "other"))


def test_a_seed_with_a_subtask_under_a_story_it_does_not_have_fails_naming_the_seed():
    with pytest.raises(AssertionError, match="seed 'r1' has subtasks under stories it does not have: \\['s9'\\]"):
        wired(runs=[RecordedRunSeed("r1", stories=(STORY,), subtasks=(("s9", SUBTASK),))])


def test_a_seed_whose_status_the_run_model_refuses_raises_its_validation_error():
    with pytest.raises(ValidationError, match="status"):
        wired(runs=[RecordedRunSeed("r1", status="running")])


def test_wired_writes_each_log_and_builds_the_processes_of_its_host():
    log = SANDBOX / "logs" / "deep" / "run.log"
    done = wired(host="elsewhere", alive={7: False}, logs={log: b"line\n"}, now=datetime(2026, 3, 4, tzinfo=UTC))
    assert (log.read_bytes(), done.fakes.processes.host(), done.fakes.processes.alive(7)) == (b"line\n", "elsewhere", False)
    assert (done.fakes.clock.now(), wired().fakes.processes.host()) == (datetime(2026, 3, 4, tzinfo=UTC), HERE)


def test_wired_runs_over_the_polls_it_is_given():
    logs_polls, watch_polls = FakePolls(), FakePolls()
    done = wired(logs_polls=logs_polls, watch_polls=watch_polls)
    assert (done.fakes.logs_polls, done.fakes.watch_polls) == (logs_polls, watch_polls)


def test_a_newer_store_is_refused_whether_made_before_or_after_wired():
    newer_store()
    before = wired().runstore.list_checkpoint_cards(ListCheckpointCards("r1"))
    fresh_sandbox()
    runstore = wired(runs=[RecordedRunSeed("r1", checkpoints=(("c1", ENTRY),))]).runstore
    newer_store()
    after = runstore.show_run_checkpoint(ShowRunCheckpoint("r1", "c1"))
    assert (before, after) == (ReadRefused("StoreSchemaError", NEWER_REFUSAL),) * 2
