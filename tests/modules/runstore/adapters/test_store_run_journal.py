"""Unit: `StoreRunJournal` hands each entry to the run store as the store's record."""
from dataclasses import fields
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, call

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_tree import PhaseRun, SubtaskRun

AT = datetime(2026, 9, 30, tzinfo=UTC)
PHASE = PhaseEntry("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "boom")
BRANCH = "m13/task-add-gateverdict-and-the-4957ac74"
AGENT = {"name": "subtask-921ed349", "queue": []}
CHECKPOINT = CheckpointEntry("floors", "d1", "parked", AGENT, AT, None)


def test_a_phase_is_handed_to_the_store_as_its_record():
    store = Mock(spec=DbRunStore)
    StoreRunJournal(store).record_phase("223f9973", "4957ac74", PHASE)
    assert store.record_phase.call_args_list == [call("223f9973", "4957ac74", PhaseRun(
        name="verify", kind="deterministic", status="failed", started_at=AT, ended_at=AT + timedelta(seconds=5),
        detail="boom",
    ))]


@pytest.mark.parametrize("worktree", [
    pytest.param(Path("/w"), id="with a worktree"),
    pytest.param(None, id="before there is a worktree"),
])
def test_a_subtask_is_handed_to_the_store_as_its_record(worktree):
    store = Mock(spec=DbRunStore)
    StoreRunJournal(store).record_subtask("223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "done", worktree))
    assert store.record_subtask.call_args_list == [call("223f9973", SubtaskRun(
        card_id="4957ac74", branch=BRANCH, base_branch="m13/story-base", status="done", worktree_path=worktree,
    ))]


@pytest.mark.parametrize("floor, turn_floor", [
    pytest.param(None, None, id="no floor"),
    pytest.param(
        FloorEntry("explore", 1, "run-2026-09-26-02", 2), TurnFloor("explore", 1, "run-2026-09-26-02", 2), id="a floor",
    ),
])
def test_a_checkpoint_is_handed_to_the_store(floor, turn_floor):
    store = Mock(spec=DbRunStore)
    StoreRunJournal(store).save_checkpoint("921ed349", CheckpointEntry("floors", "d1", "parked", AGENT, AT, floor))
    assert store.save_checkpoint.call_args_list == [call(
        "921ed349", workflow="floors", digest="d1", reason="parked", agent=AGENT, saved_at=AT, floor=turn_floor,
    )]


def test_a_floor_entry_has_the_turn_floors_fields():
    assert [(f.name, f.type) for f in fields(FloorEntry)] == [(f.name, f.type) for f in fields(TurnFloor)]


@pytest.mark.parametrize("method, write", [
    pytest.param("record_phase", lambda journal: journal.record_phase("223f9973", "4957ac74", PHASE), id="a phase"),
    pytest.param("record_subtask", lambda journal: journal.record_subtask(
        "223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "done", None)), id="a subtask"),
    pytest.param("save_checkpoint", lambda journal: journal.save_checkpoint("921ed349", CHECKPOINT), id="a checkpoint"),
])
def test_a_busy_store_error_propagates_as_the_same_object(method, write):
    store = Mock(spec=DbRunStore)
    busy = StoreBusyError(method, 5, 10.0)
    getattr(store, method).side_effect = busy
    with pytest.raises(StoreBusyError) as caught:
        write(StoreRunJournal(store))
    assert caught.value is busy


@pytest.mark.parametrize("method, write", [
    pytest.param("record_phase", lambda journal: journal.record_phase(
        "223f9973", "4957ac74", PhaseEntry("verify", "deterministic", "bogus", AT, None, None)), id="a phase"),
    pytest.param("record_subtask", lambda journal: journal.record_subtask(
        "223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "bogus", None)), id="a subtask"),
])
def test_a_status_the_record_refuses_raises_and_writes_nothing(method, write):
    store = Mock(spec=DbRunStore)
    with pytest.raises(ValidationError):
        write(StoreRunJournal(store))
    assert getattr(store, method).call_args_list == []
