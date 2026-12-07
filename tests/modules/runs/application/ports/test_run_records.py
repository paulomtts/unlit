import asyncio
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import NO_RUN, FakeRunRecords
from tests.modules.runs.builders import a_checkpoint, a_milestone_run, an_attempt
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

STORY = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-s9", branch="m7/base", base_branch="m7/a", status="started", worktree_path=Path("/w/wt"))


def test_both_writes_are_journalled_in_order_into_a_shared_journal():
    journal: list[tuple] = [("before",)]
    port: RunRecords = FakeRunRecords(journal, settled=True, caller_holds=True)
    port.record_story(STORY)
    port.record_subtask("bases", SUBTASK)
    port.record_subtask("bases", SUBTASK)
    assert journal == [("before",), ("record_story", STORY), ("record_subtask", "bases", SUBTASK),
                       ("record_subtask", "bases", SUBTASK)]


def test_an_attempt_write_is_journalled_with_its_story_subtask_and_phase():
    attempt = an_attempt(1, "harness_error")
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake

    port.record_attempt("story-a", "a2", "review", attempt)

    assert fake.journal == [("record_attempt", "story-a", "a2", "review", attempt)]


def test_a_run_is_loaded_by_id_and_an_unknown_id_is_none():
    run = a_milestone_run("20260924T120000Z-00000009")
    fake = FakeRunRecords(settled=True, caller_holds=True, runs={run.id: run})
    port: RunRecords = fake

    assert (port.load_run(run.id) is run, port.load_run("no-such-run"), fake.journal) == (True, None, [])


def test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn():
    first_turn = a_checkpoint("c1", 1, "turn", phase="implement")
    second_turn = a_checkpoint("c1", 2, "turn", phase="review")
    escalated = a_checkpoint("c1", 3, "escalated")
    other_card = a_checkpoint("c2", 4, "turn", phase="plan")
    fake = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[escalated, first_turn, other_card, second_turn])
    port: RunRecords = fake

    with port.hold("r1", ()):
        held = (port.latest_checkpoint("c1"), port.latest_checkpoint("c3"))

    assert (
        held,
        port.run_checkpoint("r1", "c1"), port.run_checkpoint("r1", "c1", turn_only=True),
        port.run_checkpoint("r1", "c3"), port.run_checkpoint("r1", "c3", turn_only=True), fake.journal,
    ) == ((escalated, None), escalated, second_turn, None, None, [("hold", "r1", ()), ("release", "lease-token")])


def test_a_run_checkpoint_is_the_named_runs_highest_seq_holding_or_not():
    own_turn = a_checkpoint("c1", 1, "turn", phase="implement", run_id="r1")
    own_escalated = a_checkpoint("c1", 3, "escalated", run_id="r1")
    other_run = a_checkpoint("c1", 5, "done", run_id="r2")
    fake = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[other_run, own_escalated, own_turn])
    port: RunRecords = fake

    outside = (
        port.run_checkpoint("r1", "c1"), port.run_checkpoint("r1", "c1", turn_only=True),
        port.run_checkpoint("r2", "c1"), port.run_checkpoint("r2", "c1", turn_only=True), port.run_checkpoint("r9", "c1"),
    )
    with port.hold("r1", ()):
        inside = port.run_checkpoint("r1", "c1")

    assert (outside, inside) == ((own_escalated, own_turn, other_run, None, None), own_escalated)


BEAT = datetime(2026, 9, 30, 8, 0, 0, tzinfo=UTC)


def test_live_claim_answers_the_first_held_key_in_the_order_asked():
    card = ClaimHolder(key="card:a", run_id="r2", pid=1, host="box", heartbeat_at=BEAT)
    branch = ClaimHolder(key="branch:m3-integrate", run_id="r3", pid=2, host="box", heartbeat_at=BEAT)
    fake = FakeRunRecords(settled=True, caller_holds=True, claims=[branch, card])
    port: RunRecords = fake

    assert (
        port.live_claim(["card:z", "card:a", "branch:m3-integrate"], excluding=None),
        port.live_claim(["branch:m3-integrate", "card:a"], excluding=None),
        fake.journal,
    ) == (card, branch, [])


def test_live_claim_skips_the_excluded_runs_holders_and_is_none_with_no_claims():
    own = ClaimHolder(key="card:a", run_id="r1", pid=1, host="box", heartbeat_at=BEAT)
    other = ClaimHolder(key="card:b", run_id="r2", pid=2, host="box", heartbeat_at=BEAT)
    port: RunRecords = FakeRunRecords(settled=True, caller_holds=True, claims=[own, other])
    bare: RunRecords = FakeRunRecords(settled=True, caller_holds=True)

    assert (
        port.live_claim(["card:a", "card:b"], excluding="r1"),
        port.live_claim(["card:a"], excluding="r1"),
        bare.live_claim(["card:a"], excluding=None),
    ) == (other, None, None)


def test_the_open_checkpoint_is_answered_per_card_and_workflow():
    task = a_checkpoint("c1", 2, "parked", phase="review")
    integrate = a_checkpoint("c1", 5, "turn", phase="resolve", workflow="integrate")
    failure = RuntimeError("checkpoints table unreadable")
    fake = FakeRunRecords(
        settled=True, caller_holds=True, open_checkpoints={("c1", "task"): task, ("c1", "integrate"): integrate, ("c2", "task"): failure},
    )
    port: RunRecords = fake

    assert (
        port.latest_open_checkpoint("c1", "task"), port.latest_open_checkpoint("c1", "integrate"),
        port.latest_open_checkpoint("c1", "milestone"), port.latest_open_checkpoint("c3", "task"), fake.journal,
    ) == (task, integrate, None, None, [])
    with pytest.raises(RuntimeError) as caught:
        port.latest_open_checkpoint("c2", "task")
    assert caught.value is failure


def test_a_run_write_is_journalled():
    run = a_milestone_run("20260924T120000Z-00000009")
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake

    port.record_run(run)

    assert fake.journal == [("record_run", run)]


def test_hold_yields_the_token_and_releases_it_on_leaving():
    fake = FakeRunRecords(settled=True, caller_holds=True, token="t-7")
    port: RunRecords = fake

    with port.hold("r1", ["card:a", "branch:m3"]) as token:
        inside = list(fake.journal)

    assert (token, inside, fake.journal) == (
        "t-7",
        [("hold", "r1", ("card:a", "branch:m3"))],
        [("hold", "r1", ("card:a", "branch:m3")), ("release", "t-7")],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the drive failed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_hold_releases_on_an_exception_and_lets_it_through(raised):
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake

    with pytest.raises(type(raised)) as caught, port.hold("r1", ["card:a"]):
        raise raised

    assert (caught.value, fake.journal) == (raised, [("hold", "r1", ("card:a",)), ("release", "lease-token")])


@pytest.mark.parametrize("refusal, error", [
    pytest.param(LeaseHolder(run_id="r1", pid=7, host="box", heartbeat_at=BEAT), LeaseHeldError, id="lease-held"),
    pytest.param(ClaimHolder(key="card:a", run_id="r2", pid=8, host="box", heartbeat_at=BEAT), ClaimHeldError,
                 id="claim-held"),
])
def test_a_refused_hold_raises_before_yielding_and_releases_nothing(refusal, error):
    fake = FakeRunRecords(settled=True, caller_holds=True, refusal=refusal)
    port: RunRecords = fake
    entered: list[str] = []

    with pytest.raises(error) as caught, port.hold("r1", ["card:a"]) as token:
        entered.append(token)

    assert (caught.value.holder, entered, fake.journal) == (refusal, [], [("hold", "r1", ("card:a",))])


class RecordingStop(StopSignal):
    def __init__(self) -> None:
        super().__init__()
        self.commands: list[str] = []

    def request(self, command):
        self.commands.append(command)
        return super().request(command)


def test_controlled_applies_its_controls_in_order_then_runs_the_work():
    fake = FakeRunRecords(settled=True, caller_holds=True, controls=("pause", "cancel"))
    port: RunRecords = fake
    stop = RecordingStop()
    seen: list[tuple] = []

    def work() -> str:
        seen.append((list(stop.commands), list(fake.journal)))
        return "answer"

    answer = port.controlled(work, token="t-7", stop=stop)

    assert (answer, seen, stop.requested, fake.journal) == (
        "answer", [(["pause", "cancel"], [("controlled", "t-7")])], "cancel",
        [("controlled", "t-7"), ("closed", "t-7")],
    )


def test_controlled_lets_an_exception_of_the_work_through():
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake
    failure = RuntimeError("the walk crashed")

    def work() -> str:
        raise failure

    with pytest.raises(RuntimeError) as caught:
        port.controlled(work, token="t-7", stop=StopSignal())

    assert (caught.value, fake.journal) == (failure, [("controlled", "t-7")])


def test_controlled_async_applies_its_controls_in_order_then_awaits_the_work():
    fake = FakeRunRecords(settled=True, caller_holds=True, controls=("pause", "cancel"))
    port: RunRecords = fake
    stop = RecordingStop()
    seen: list[tuple] = []

    async def work() -> str:
        seen.append((list(stop.commands), list(fake.journal)))
        return "answer"

    answer = asyncio.run(port.controlled_async(work(), token="t-7", stop=stop))

    assert (answer, seen, stop.requested, fake.journal) == (
        "answer", [(["pause", "cancel"], [("controlled", "t-7")])], "cancel",
        [("controlled", "t-7"), ("closed", "t-7")],
    )


def test_controlled_async_lets_an_exception_of_the_work_through():
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake
    failure = RuntimeError("the lanes crashed")

    async def work() -> str:
        raise failure

    with pytest.raises(RuntimeError) as caught:
        asyncio.run(port.controlled_async(work(), token="t-7", stop=StopSignal()))

    assert (caught.value, fake.journal) == (failure, [("controlled", "t-7")])


DISPLACED = LeaseHolder(run_id="r1", pid=4242, host="box", heartbeat_at=datetime(2026, 9, 30, 7, 59, tzinfo=UTC))


@pytest.mark.parametrize("given", [
    pytest.param({"took_over": DISPLACED}, id="a-dead-lease-taken-over"),
    pytest.param({}, id="a-free-lease"),
])
def test_took_over_answers_the_displaced_holder_and_journals_nothing(given):
    fake = FakeRunRecords(settled=True, caller_holds=True, **given)
    port: RunRecords = fake

    with port.hold("r1", ["card:c1"]) as token:
        found = port.took_over(token)

    assert (found, fake.journal) == (
        given.get("took_over"), [("hold", "r1", ("card:c1",)), ("release", "lease-token")],
    )


def test_a_handed_off_hold_closes_on_exit_and_releases_nothing():
    fake = FakeRunRecords(settled=True, caller_holds=True, token="t-7")
    port: RunRecords = fake

    with port.hold("r1", ["card:a"]) as token:
        port.hand_off(token)

    assert fake.journal == [("hold", "r1", ("card:a",)), ("hand_off", "t-7"), ("close", "t-7")]


@pytest.mark.parametrize("raised", [
    pytest.param(None, id="clean"),
    pytest.param(RuntimeError("the engine crashed"), id="exception"),
])
def test_an_adopted_lease_is_released_on_every_exit(raised):
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake
    seen: list[object] = []

    def body() -> None:
        with port.adopt("r1", "t-7") as adopted:
            seen.append(adopted)
            if raised is not None:
                raise raised

    if raised is None:
        body()
    else:
        with pytest.raises(RuntimeError) as caught:
            body()
        assert caught.value is raised
    assert (seen, fake.journal) == ([None], [("adopt", "r1", "t-7"), ("release", "t-7")])


def test_a_refused_adopt_raises_and_releases_nothing():
    refusal = RuntimeError("the lease is no longer under t-7")
    fake = FakeRunRecords(settled=True, caller_holds=True, adopt_refusal=refusal)
    port: RunRecords = fake
    entered: list[object] = []

    with pytest.raises(RuntimeError) as caught, port.adopt("r1", "t-7") as adopted:
        entered.append(adopted)

    assert (caught.value, entered, fake.journal) == (refusal, [], [("adopt", "r1", "t-7")])


def test_set_holder_is_journalled_and_raises_its_refusal():
    refusal = RuntimeError("database is locked")
    quiet = FakeRunRecords(settled=True, caller_holds=True)
    refusing = FakeRunRecords(settled=True, caller_holds=True, holder_refusal=refusal)

    quiet.set_holder("r1", "t-7", 4242)
    with pytest.raises(RuntimeError) as caught:
        refusing.set_holder("r1", "t-7", 4242)

    assert (quiet.journal, refusing.journal, caught.value) == (
        [("set_holder", "r1", "t-7", 4242)], [("set_holder", "r1", "t-7", 4242)], refusal,
    )


def test_release_handed_off_is_journalled():
    fake = FakeRunRecords(settled=True, caller_holds=True)
    port: RunRecords = fake

    port.release_handed_off("r1", "t-7")

    assert fake.journal == [("release_handed_off", "r1", "t-7")]


REQUESTED = ControlRequest("pause", "pause", BEAT, False)

REFUSAL = ControlRefusedError("NotRunningError", "run r1 is stopped")

UNSCRIPTED = ("UnknownRunError", "run 'r9' is not in the projection (`unlit runs` lists the ones that are)")


def _answer(port: RunRecords, run_id: str) -> object:
    try:
        return port.request_control(run_id, "pause", Path("rel/repo"))
    except ControlRefusedError as error:
        return error if error is REFUSAL else (error.kind, error.message)


@pytest.mark.parametrize("run_id, answer", [
    pytest.param("r1", REQUESTED, id="answered"),
    pytest.param("r2", REFUSAL, id="refused"),
    pytest.param("r9", UNSCRIPTED, id="unscripted"),
])
def test_a_control_request_answers_its_script_and_is_journalled(run_id, answer):
    fake = FakeRunRecords(settled=True, caller_holds=True, control_answers={"r1": REQUESTED, "r2": REFUSAL})

    assert (_answer(fake, run_id), fake.journal) == (answer, [("request_control", run_id, "pause", Path("rel/repo"))])


REPO_DIR_REFUSAL = RecordsRefusedError("RepoDirError", "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)")


def located_by(port: RunRecords, repo_dir: Path) -> Path | RecordsRefusedError:
    try:
        return port.locate(repo_dir)
    except RecordsRefusedError as error:
        return error


@pytest.mark.parametrize("located, answer", [
    pytest.param(Path("/work/rel/repo"), Path("/work/rel/repo"), id="located"),
    pytest.param(REPO_DIR_REFUSAL, REPO_DIR_REFUSAL, id="refused"),
])
def test_locate_answers_the_located_folder_or_raises_its_refusal(located, answer):
    fake = FakeRunRecords(settled=True, caller_holds=True, located=located)
    port: RunRecords = fake

    assert (located_by(port, Path("rel/repo")), fake.located_from, fake.journal) == (answer, [Path("rel/repo")], [])


OWN_LEASE = LeaseHolder(run_id="r1", pid=41, host="h", heartbeat_at=BEAT)
OTHER_LEASE = LeaseHolder(run_id="r2", pid=42, host="h", heartbeat_at=BEAT)


@pytest.mark.parametrize("leases, answer", [
    pytest.param([OTHER_LEASE, OWN_LEASE], OWN_LEASE, id="held"),
    pytest.param([OTHER_LEASE], None, id="another-run"),
    pytest.param([], None, id="none"),
])
def test_live_lease_answers_the_runs_holder_and_none_for_another_run(leases, answer):
    fake = FakeRunRecords(settled=True, caller_holds=True, leases=leases)
    port: RunRecords = fake

    assert (port.live_lease("r1"), fake.journal) == (answer, [])


def test_checkpoint_cards_lists_the_runs_pairs_once_in_order_and_is_journalled():
    fake = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[
        a_checkpoint("card-2", 1, "turn", run_id="r1"),
        a_checkpoint("card-1", 2, "turn", workflow="integrate", run_id="r1"),
        a_checkpoint("card-1", 3, "turn", run_id="r1"),
        a_checkpoint("card-1", 4, "done", run_id="r1"),
        a_checkpoint("card-0", 5, "turn", run_id="r2"),
    ])
    port: RunRecords = fake

    assert (port.checkpoint_cards("r1"), fake.journal) == (
        [("card-1", "integrate"), ("card-1", "task"), ("card-2", "task")], [("checkpoint_cards", "r1")],
    )


def test_load_run_answers_the_held_run_inside_a_hold():
    stopped = a_milestone_run("r1", status="stopped")
    done = a_milestone_run("r1", status="done")
    other = a_milestone_run("r2", status="stopped")
    port: RunRecords = FakeRunRecords(
        settled=True, caller_holds=True, runs={"r1": stopped, "r2": other}, held_runs={"r1": done, "r2": None},
    )
    seen = [port.load_run("r1")]

    with port.hold("r1", ()):
        seen += [port.load_run("r1"), port.load_run("r2")]
    seen.append(port.load_run("r1"))

    assert seen == [stopped, done, None, stopped]


def test_a_hold_refusal_is_raised_on_entry_after_the_hold_is_journalled():
    refusal = RecordsRefusedError("StoreBusyError", "the store stayed busy")
    fake = FakeRunRecords(settled=True, caller_holds=True, hold_refusal=refusal)
    port: RunRecords = fake
    entered: list[str] = []

    with pytest.raises(RecordsRefusedError) as caught, port.hold("r1", ()) as token:
        entered.append(token)

    assert (caught.value, entered, fake.journal) == (refusal, [], [("hold", "r1", ())])


UNLOCATED = "RepoDirError: no repository was located before the run's records were used"
UNHELD = f"NoRunOpenError: {NO_RUN}"


def refusal_of(call: Callable[[], object]) -> str | None:
    try:
        call()
    except RecordsRefusedError as error:
        return str(error)
    return None


def entered(block: AbstractContextManager[object]) -> None:
    with block:
        pass


@pytest.mark.parametrize("call", [
    pytest.param(lambda port: entered(port.hold("r1", ())), id="hold"),
    pytest.param(lambda port: entered(port.adopt("r1", "t-7")), id="adopt"),
    pytest.param(lambda port: port.set_holder("r1", "t-7", 4242), id="set-holder"),
    pytest.param(lambda port: port.release_handed_off("r1", "t-7"), id="release-handed-off"),
    pytest.param(lambda port: port.load_run("r1"), id="load-run"),
    pytest.param(lambda port: port.live_claim(["card:a"], excluding=None), id="live-claim"),
    pytest.param(lambda port: port.live_lease("r1"), id="live-lease"),
])
def test_a_call_that_needs_the_repository_is_refused_until_one_is_located(call):
    fake = FakeRunRecords()
    port: RunRecords = fake

    before = refusal_of(lambda: call(port))
    kept = list(fake.journal)
    port.locate(Path("/w/repo"))

    assert (before, kept, refusal_of(lambda: call(port))) == (UNLOCATED, [], None)


WRITES = [
    pytest.param(lambda port: port.record_run(a_milestone_run("r1")), id="run"),
    pytest.param(lambda port: port.record_story(STORY), id="story"),
    pytest.param(lambda port: port.record_subtask("bases", SUBTASK), id="subtask"),
    pytest.param(lambda port: port.record_attempt("s", "c", "review", an_attempt(1, "ok")), id="attempt"),
]


@pytest.mark.parametrize("write", WRITES)
def test_a_write_outside_every_hold_is_refused_with_nothing_written(write):
    fake = FakeRunRecords(settled=True)
    port: RunRecords = fake
    entered(port.hold("r1", ()))
    kept = list(fake.journal)

    assert (refusal_of(lambda: write(port)), fake.journal) == (UNHELD, kept)


@pytest.mark.parametrize("write", WRITES)
@pytest.mark.parametrize("open_block", [
    pytest.param(lambda port: port.hold("r1", ()), id="a hold"),
    pytest.param(lambda port: port.adopt("r1", "t-7"), id="an adopted lease"),
])
def test_a_write_inside_a_hold_or_an_adopted_lease_is_taken(open_block, write):
    port: RunRecords = FakeRunRecords(settled=True)

    with open_block(port):
        assert refusal_of(lambda: write(port)) is None


def test_one_hold_ending_leaves_another_open():
    port: RunRecords = FakeRunRecords(settled=True)

    with port.hold("r1", ()):
        entered(port.hold("r2", ()))
        assert refusal_of(lambda: port.record_story(STORY)) is None
