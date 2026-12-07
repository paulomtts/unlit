from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.builders import a_checkpoint, a_milestone_run, an_attempt
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

STORY = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-s9", branch="m7/base", base_branch="m7/a", status="started", worktree_path=Path("/w/wt"))


def test_both_writes_are_journalled_in_order_into_a_shared_journal():
    journal: list[tuple] = [("before",)]
    port: RunRecords = FakeRunRecords(journal)
    port.record_story(STORY)
    port.record_subtask("bases", SUBTASK)
    port.record_subtask("bases", SUBTASK)
    assert journal == [("before",), ("record_story", STORY), ("record_subtask", "bases", SUBTASK),
                       ("record_subtask", "bases", SUBTASK)]


def test_an_attempt_write_is_journalled_with_its_story_subtask_and_phase():
    attempt = an_attempt(1, "harness_error")
    fake = FakeRunRecords()
    port: RunRecords = fake

    port.record_attempt("story-a", "a2", "review", attempt)

    assert fake.journal == [("record_attempt", "story-a", "a2", "review", attempt)]


def test_a_run_is_loaded_by_id_and_an_unknown_id_is_none():
    run = a_milestone_run("20260924T120000Z-00000009")
    fake = FakeRunRecords(runs={run.id: run})
    port: RunRecords = fake

    assert (port.load_run(run.id) is run, port.load_run("no-such-run"), fake.journal) == (True, None, [])


def test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn():
    first_turn = a_checkpoint("c1", 1, "turn", phase="implement")
    second_turn = a_checkpoint("c1", 2, "turn", phase="review")
    escalated = a_checkpoint("c1", 3, "escalated")
    other_card = a_checkpoint("c2", 4, "turn", phase="plan")
    fake = FakeRunRecords(checkpoints=[escalated, first_turn, other_card, second_turn])
    port: RunRecords = fake

    assert (
        port.latest_checkpoint("c1"), port.latest_turn_checkpoint("c1"),
        port.latest_checkpoint("c3"), port.latest_turn_checkpoint("c3"), fake.journal,
    ) == (escalated, second_turn, None, None, [])


BEAT = datetime(2026, 9, 30, 8, 0, 0, tzinfo=UTC)


def test_live_claim_answers_the_first_held_key_in_the_order_asked():
    card = ClaimHolder(key="card:a", run_id="r2", pid=1, host="box", heartbeat_at=BEAT)
    branch = ClaimHolder(key="branch:m3-integrate", run_id="r3", pid=2, host="box", heartbeat_at=BEAT)
    fake = FakeRunRecords(claims=[branch, card])
    port: RunRecords = fake

    assert (
        port.live_claim(["card:z", "card:a", "branch:m3-integrate"], excluding=None),
        port.live_claim(["branch:m3-integrate", "card:a"], excluding=None),
        fake.journal,
    ) == (card, branch, [])


def test_live_claim_skips_the_excluded_runs_holders_and_is_none_with_no_claims():
    own = ClaimHolder(key="card:a", run_id="r1", pid=1, host="box", heartbeat_at=BEAT)
    other = ClaimHolder(key="card:b", run_id="r2", pid=2, host="box", heartbeat_at=BEAT)
    port: RunRecords = FakeRunRecords(claims=[own, other])
    bare: RunRecords = FakeRunRecords()

    assert (
        port.live_claim(["card:a", "card:b"], excluding="r1"),
        port.live_claim(["card:a"], excluding="r1"),
        bare.live_claim(["card:a"], excluding=None),
    ) == (other, None, None)


def test_the_open_checkpoint_is_answered_per_card_and_workflow():
    task = a_checkpoint("c1", 2, "parked", phase="review")
    integrate = a_checkpoint("c1", 5, "turn", phase="resolve", workflow="integrate")
    failure = RuntimeError("checkpoints table unreadable")
    fake = FakeRunRecords(open_checkpoints={("c1", "task"): task, ("c1", "integrate"): integrate, ("c2", "task"): failure})
    port: RunRecords = fake

    assert (
        port.latest_open_checkpoint("c1", "task"), port.latest_open_checkpoint("c1", "integrate"),
        port.latest_open_checkpoint("c1", "milestone"), port.latest_open_checkpoint("c3", "task"), fake.journal,
    ) == (task, integrate, None, None, [])
    with pytest.raises(RuntimeError) as caught:
        port.latest_open_checkpoint("c2", "task")
    assert caught.value is failure
