"""Unit: `RunstoreRunRecords` sends the store root of the last answered `locate` with every command that needs a
repository, raises a store refusal as `RecordsRefusedError` with the store's kind and message, and refuses a call that
needs a repository before any answered `locate` with nothing sent. A hold or an adoption sends its command when its
block is entered, raises the store's answer as `LeaseHeldError`, `ClaimHeldError` or `RecordsRefusedError` with nothing
released, and otherwise releases the run when the block is left, as failed when it is left by an exception; the
hand-on and control calls send one command each and hand back the store's answer. The run records of `runs` and of
`runstore` have the same schema and a full run survives the store and back. The four record writes need no repository,
send the record's JSON dump and raise a store refusal as `RecordsRefusedError`; a notice is sent with its payload as a
plain `dict` and its refusal is dropped. The reads answer the stored run, the checkpoint with its floor or none, the
holder of a claim or a lease, or the card pairs as a list, or `None` when nothing is stored, and raise a store refusal as
`RecordsRefusedError`; a control request sends the repository as given, answers what the store recorded and raises its
refusal as `ControlRefusedError`."""
import asyncio
import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

import unlit.modules.runs.contract as runs
import unlit.modules.runstore.contract as store
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    CheckpointCardsShown,
    CheckpointEntry,
    CheckpointShown,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    ControlRecord,
    ControlRecorded,
    ControlRequestRefused,
    ControlsApplied,
    FindLiveClaim,
    FloorEntry,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseNotHeld,
    LeaseShown,
    ListCheckpointCards,
    LoadRun,
    LocateRepo,
    ReadRefused,
    RecordAttempt,
    Recorded,
    RecordNotice,
    RecordRefused,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseHandedOff,
    ReleaseRun,
    RepoLocated,
    RequestControl,
    RunAdopted,
    RunHeld,
    RunLoaded,
    SavedEntry,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowLiveLease,
    ShowOpenCheckpoint,
    ShowRunCheckpoint,
    ShowTakeover,
    TakeoverShown,
)

REPO_DIR = Path("checkout/sub")
ROOT = Path("/home/dev/checkout")
NOT_LOCATED = "no repository was located before the run's records were used"


class _Answering:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.asked: list[object] = []

    def locate_repo(self, cmd: LocateRepo) -> Any:
        self.asked.append(cmd)
        return self.result

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Any:
        self.asked.append(cmd)
        return self.result

    def hold_run(self, cmd: HoldRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def adopt_run(self, cmd: AdoptRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def release_run(self, cmd: ReleaseRun) -> Applied:
        self.asked.append(cmd)
        return Applied()

    def hand_off_run(self, cmd: HandOffRun) -> Applied:
        self.asked.append(cmd)
        return Applied()

    def release_handed_off(self, cmd: ReleaseHandedOff) -> Applied:
        self.asked.append(cmd)
        return Applied()

    def show_takeover(self, cmd: ShowTakeover) -> Any:
        self.asked.append(cmd)
        return self.result

    def apply_controls(self, cmd: ApplyControls) -> ControlsApplied:
        self.asked.append(cmd)
        return ControlsApplied(cmd.work())

    async def apply_controls_async(self, cmd: ApplyControlsAsync) -> ControlsApplied:
        self.asked.append(cmd)
        return ControlsApplied(await cmd.work)

    def record_run(self, cmd: RecordRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_story(self, cmd: RecordStory) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_attempt(self, cmd: RecordAttempt) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_notice(self, cmd: RecordNotice) -> Any:
        self.asked.append(cmd)
        return self.result

    def load_run(self, cmd: LoadRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_checkpoint(self, cmd: ShowCheckpoint) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_run_checkpoint(self, cmd: ShowRunCheckpoint) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_open_checkpoint(self, cmd: ShowOpenCheckpoint) -> Any:
        self.asked.append(cmd)
        return self.result

    def find_live_claim(self, cmd: FindLiveClaim) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_live_lease(self, cmd: ShowLiveLease) -> Any:
        self.asked.append(cmd)
        return self.result

    def list_checkpoint_cards(self, cmd: ListCheckpointCards) -> Any:
        self.asked.append(cmd)
        return self.result

    def request_control(self, cmd: RequestControl) -> Any:
        self.asked.append(cmd)
        return self.result


def test_a_located_repository_is_the_store_root():
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)

    answer = records.locate(REPO_DIR)
    records.set_holder("run-1", "token", 42)

    assert (answer, runstore.asked) == (ROOT, [LocateRepo(REPO_DIR), SetLeaseHolder(ROOT, "run-1", "token", 42)])


def test_a_later_locate_replaces_the_root():
    other = Path("/home/dev/other")
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)
    records.locate(REPO_DIR)
    runstore.result = RepoLocated(other)

    answer = records.locate(Path("other"))
    records.set_holder("run-1", "token", 42)

    assert (answer, runstore.asked[-1]) == (other, SetLeaseHolder(other, "run-1", "token", 42))


def test_a_refused_locate_raises_the_store_refusal():
    runstore = _Answering(ReadRefused("RepoDirError", "not a repository"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreRunRecords(runstore).locate(REPO_DIR)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", "not a repository", [LocateRepo(REPO_DIR)])


def test_a_refused_locate_leaves_no_repository_located():
    runstore = _Answering(ReadRefused("RepoDirError", "not a repository"))
    records = RunstoreRunRecords(runstore)
    with pytest.raises(RecordsRefusedError):
        records.locate(REPO_DIR)

    with pytest.raises(RecordsRefusedError) as raised:
        records.set_holder("run-1", "token", 42)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", NOT_LOCATED, [LocateRepo(REPO_DIR)])


def test_a_call_before_any_locate_is_refused_with_nothing_sent():
    runstore = _Answering(RepoLocated(ROOT))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreRunRecords(runstore).set_holder("run-1", "token", 42)

    assert (raised.value.kind, raised.value.message, runstore.asked) == ("RepoDirError", NOT_LOCATED, [])


RECORDS = {
    "Attempt": (runs.Attempt, store.Attempt),
    "CheckConfig": (runs.CheckConfig, store.CheckConfig),
    "Dispatch": (runs.Dispatch, store.Dispatch),
    "HarnessAssignment": (runs.HarnessAssignment, store.HarnessAssignment),
    "PhaseRun": (runs.PhaseRun, store.PhaseRun),
    "Run": (runs.Run, store.Run),
    "RunConfig": (runs.RunConfig, store.RunConfig),
    "StoryRun": (runs.StoryRun, store.StoryRun),
    "SubtaskRun": (runs.SubtaskRun, store.SubtaskRun),
}
STARTED = datetime(2026, 12, 27, 14, 0, tzinfo=UTC)
ENDED = datetime(2026, 12, 27, 14, 30, tzinfo=UTC)
WORKTREE = Path("/worktrees/card-7")
FOLDER = Path("/runs/run-1/explore.2")

FULL_RUN = runs.Run(
    id="run-1", workflow="task", repo_dir=ROOT, base_branch="dev", branch_prefix="m1", status="started",
    started_at=STARTED, milestone_id="milestone-9",
    config=runs.RunConfig(
        max_concurrent_stories=2, dry_run=True, launcher="bwrap",
        harness_map={"planner": runs.HarnessAssignment(harness="claude", model="opus")},
        story_id="story-3", verify=["uv run pytest -q"], allow_no_verification=True,
        isolation_warning="bwrap is missing", harness_timeout=900.0, harness_timeouts={"explore": 600.0},
        max_limit_wait_hours=1.5,
        check=runs.CheckConfig(commands=["uv run ruff check"], max_fixes=3, protected=["tests/recordings"]),
        task_edits={"step": {"verify": {"kind": "deterministic"}, "explore": {"kind": "agent"}}},
    ),
    stories=[runs.StoryRun(
        card_id="story-3", title="A story", level=1, status="started", tip_branch="m1/story-3",
        subtasks=[runs.SubtaskRun(
            card_id="card-7", branch="m1/card-7", base_branch="dev", status="started", worktree_path=WORKTREE,
            phases=[runs.PhaseRun(
                name="explore", kind="agent", status="failed", started_at=STARTED, ended_at=ENDED,
                detail="the gate failed",
                attempts=[runs.Attempt(
                    n=2,
                    dispatch=runs.Dispatch(harness="claude", model="opus", role="explorer", cwd=WORKTREE,
                                           prompt_path=FOLDER / "prompt.txt", result_path=FOLDER / "result.json",
                                           timeout=45.0),
                    status="gate_failed", exit_code=1, duration=1.25, prompt_path=FOLDER / "prompt.txt",
                    result_path=FOLDER / "result.json", stdout_path=FOLDER / "stdout.txt",
                )],
            )],
        )],
    )],
)


def _without_descriptions(node: Any) -> Any:
    if isinstance(node, dict):
        return {key: _without_descriptions(value) for key, value in node.items() if key != "description"}
    if isinstance(node, list):
        return [_without_descriptions(value) for value in node]
    return node


def _sorted_json(dump: dict[str, Any]) -> Any:
    return json.loads(json.dumps(dump, sort_keys=True))


def test_only_description_keys_are_dropped_at_every_depth():
    schema = {"description": "top", "properties": {"name": {"type": "string", "description": "a field"}},
              "anyOf": [{"description": "first", "type": "integer"}, 3]}

    assert _without_descriptions(schema) == {"properties": {"name": {"type": "string"}},
                                             "anyOf": [{"type": "integer"}, 3]}


@pytest.mark.parametrize("ours_and_theirs", RECORDS.values(), ids=RECORDS.keys())
def test_each_record_has_the_schema_the_store_validates(ours_and_theirs: tuple[type[BaseModel], type[BaseModel]]):
    ours, theirs = (_without_descriptions(record.model_json_schema()) for record in ours_and_theirs)

    assert ours == theirs


def test_a_full_run_survives_the_store_and_back():
    stored = store.Run.model_validate(_sorted_json(FULL_RUN.model_dump(mode="json")))
    back = runs.Run.model_validate(_sorted_json(stored.model_dump(mode="json")))

    assert back.config.task_edits is not None
    assert (back, list(back.config.task_edits["step"])) == (FULL_RUN, ["verify", "explore"])


HOLDER = HolderEntry("run-0", 7, "host-a", STARTED)
LEASE = LeaseHolder("run-0", 7, "host-a", STARTED)
CLAIMS = ["card:c1", "branch:b"]
HOLD = HoldRun(ROOT, "run-1", ("card:c1", "branch:b"))


class _Boom(Exception):
    pass


def _located(result: Any) -> tuple[_Answering, RunstoreRunRecords]:
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)
    records.locate(REPO_DIR)
    runstore.result = result
    return runstore, records


def test_hold_yields_the_token_and_sends_the_claims_as_a_tuple():
    runstore, records = _located(RunHeld("tok"))

    with records.hold("run-1", CLAIMS) as token:
        pass

    assert (token, runstore.asked) == ("tok", [LocateRepo(REPO_DIR), HOLD, ReleaseRun("tok", False)])


def test_hold_sends_claims_given_as_a_generator_as_a_tuple():
    runstore, records = _located(RunHeld("tok"))

    with records.hold("run-1", (key for key in CLAIMS)):
        pass

    assert runstore.asked == [LocateRepo(REPO_DIR), HOLD, ReleaseRun("tok", False)]


def test_hold_sends_nothing_until_the_block_is_entered():
    runstore, records = _located(RunHeld("tok"))

    records.hold("run-1", CLAIMS)

    assert runstore.asked == [LocateRepo(REPO_DIR)]


def test_leaving_a_hold_by_an_exception_releases_it_as_failed():
    runstore, records = _located(RunHeld("tok"))
    boom = _Boom()

    with pytest.raises(_Boom) as raised, records.hold("run-1", CLAIMS):
        raise boom

    assert raised.value is boom
    assert runstore.asked == [LocateRepo(REPO_DIR), HOLD, ReleaseRun("tok", True)]


def test_a_lease_held_elsewhere_raises_lease_held_error():
    runstore, records = _located(LeaseHeld(HOLDER))
    ran: list[str] = []

    with pytest.raises(LeaseHeldError) as raised, records.hold("run-1", CLAIMS):
        ran.append("body")

    assert (raised.value.holder, ran, runstore.asked) == (LEASE, [], [LocateRepo(REPO_DIR), HOLD])


def test_a_claim_held_elsewhere_raises_claim_held_error():
    runstore, records = _located(ClaimHeld(ClaimEntry("card:c1", HOLDER)))
    ran: list[str] = []

    with pytest.raises(ClaimHeldError) as raised, records.hold("run-1", CLAIMS):
        ran.append("body")

    assert (raised.value.holder, ran, runstore.asked) == (
        ClaimHolder("card:c1", "run-0", 7, "host-a", STARTED), [], [LocateRepo(REPO_DIR), HOLD])


def test_a_refused_hold_raises_the_store_refusal():
    runstore, records = _located(HoldRefused("StoreBusyError", "busy"))
    ran: list[str] = []

    with pytest.raises(RecordsRefusedError) as raised, records.hold("run-1", CLAIMS):
        ran.append("body")

    assert (raised.value.kind, raised.value.message, ran, runstore.asked) == (
        "StoreBusyError", "busy", [], [LocateRepo(REPO_DIR), HOLD])


ADOPT = AdoptRun(ROOT, "run-1", "tok")


def test_adopt_opens_the_block_and_releases_it():
    runstore, records = _located(RunAdopted())

    with records.adopt("run-1", "tok") as opened:
        pass

    assert (opened, runstore.asked) == (None, [LocateRepo(REPO_DIR), ADOPT, ReleaseRun("tok", False)])


def test_adopt_sends_nothing_until_the_block_is_entered():
    runstore, records = _located(RunAdopted())

    records.adopt("run-1", "tok")

    assert runstore.asked == [LocateRepo(REPO_DIR)]


def test_leaving_an_adoption_by_an_exception_releases_it_as_failed():
    runstore, records = _located(RunAdopted())
    boom = _Boom()

    with pytest.raises(_Boom) as raised, records.adopt("run-1", "tok"):
        raise boom

    assert raised.value is boom
    assert runstore.asked == [LocateRepo(REPO_DIR), ADOPT, ReleaseRun("tok", True)]


@pytest.mark.parametrize(
    "refusal",
    [LeaseNotHeld("LeaseLostError", "gone"), HoldRefused("StoreBusyError", "busy")],
    ids=["lease-not-held", "hold-refused"],
)
def test_a_refused_adoption_raises_the_store_refusal(refusal: LeaseNotHeld | HoldRefused):
    runstore, records = _located(refusal)
    ran: list[str] = []

    with pytest.raises(RecordsRefusedError) as raised, records.adopt("run-1", "tok"):
        ran.append("body")

    assert (raised.value.kind, raised.value.message, ran, runstore.asked) == (
        refusal.kind, refusal.message, [], [LocateRepo(REPO_DIR), ADOPT])


def test_hand_off_sends_the_token():
    runstore = _Answering(RepoLocated(ROOT))

    answer = RunstoreRunRecords(runstore).hand_off("tok")

    assert (answer, runstore.asked) == (None, [HandOffRun("tok")])


def test_set_holder_sends_the_root_run_token_and_pid():
    runstore, records = _located(Applied())

    answer = records.set_holder("run-1", "tok", 42)

    assert (answer, runstore.asked) == (None, [LocateRepo(REPO_DIR), SetLeaseHolder(ROOT, "run-1", "tok", 42)])


def test_release_handed_off_sends_the_root_run_and_token():
    runstore, records = _located(Applied())

    answer = records.release_handed_off("run-1", "tok")

    assert (answer, runstore.asked) == (None, [LocateRepo(REPO_DIR), ReleaseHandedOff(ROOT, "run-1", "tok")])


@pytest.mark.parametrize("shown, expected", [(HOLDER, LEASE), (None, None)], ids=["displaced", "free"])
def test_took_over_answers_the_displaced_holder(shown: HolderEntry | None, expected: LeaseHolder | None):
    runstore = _Answering(TakeoverShown(shown))

    answer = RunstoreRunRecords(runstore).took_over("tok")

    assert (answer, runstore.asked) == (expected, [ShowTakeover("tok")])


def test_controlled_hands_back_the_value_of_the_work():
    runstore = _Answering(None)
    stop = StopSignal()

    def work() -> str:
        return "done"

    answer = RunstoreRunRecords(runstore).controlled(work, token="tok", stop=stop)

    assert (answer, runstore.asked) == ("done", [ApplyControls("tok", work, stop)])


def test_controlled_async_hands_back_the_value_of_the_work():
    runstore = _Answering(None)
    stop = StopSignal()

    async def work() -> str:
        return "done"

    coro = work()
    answer = asyncio.run(RunstoreRunRecords(runstore).controlled_async(coro, token="tok", stop=stop))

    assert (answer, runstore.asked) == ("done", [ApplyControlsAsync("tok", coro, stop)])


STORY = FULL_RUN.stories[0]
SUBTASK = STORY.subtasks[0]
ATTEMPT = SUBTASK.phases[0].attempts[0]
WRITES = [
    (lambda records: records.record_run(FULL_RUN), RecordRun(FULL_RUN.model_dump(mode="json"))),
    (lambda records: records.record_story(STORY), RecordStory(STORY.model_dump(mode="json"))),
    (lambda records: records.record_subtask("story-3", SUBTASK), RecordSubtaskRow("story-3", SUBTASK.model_dump(mode="json"))),
    (lambda records: records.record_attempt("story-3", "card-7", "explore", ATTEMPT),
     RecordAttempt("story-3", "card-7", "explore", ATTEMPT.model_dump(mode="json"))),
]
WRITE_IDS = ["run", "story", "subtask", "attempt"]


@pytest.mark.parametrize("write, sent", WRITES, ids=WRITE_IDS)
def test_each_write_sends_the_records_json_dump(write: Callable[[RunstoreRunRecords], None], sent: object):
    runstore = _Answering(Recorded())

    answer = write(RunstoreRunRecords(runstore))

    assert (answer, runstore.asked) == (None, [sent])


@pytest.mark.parametrize("write, sent", WRITES, ids=WRITE_IDS)
def test_a_refused_write_raises_records_refused_error(write: Callable[[RunstoreRunRecords], None], sent: object):
    runstore = _Answering(RecordRefused("StoreBusyError", "busy"))

    with pytest.raises(RecordsRefusedError) as raised:
        write(RunstoreRunRecords(runstore))

    assert (raised.value.kind, raised.value.message, runstore.asked) == ("StoreBusyError", "busy", [sent])


@pytest.mark.parametrize("result", [Recorded(), RecordRefused("StoreBusyError", "busy")], ids=["recorded", "refused"])
def test_record_notice_sends_the_payload_as_a_plain_dict_and_drops_a_refusal(result: Recorded | RecordRefused):
    runstore = _Answering(result)

    answer = RunstoreRunRecords(runstore).record_notice(
        "limit", MappingProxyType({"wait": 5}), story_id="story-3", card_id="card-7")

    assert (answer, runstore.asked, [type(cmd.payload) for cmd in runstore.asked]) == (
        None, [RecordNotice("limit", {"wait": 5}, "story-3", "card-7")], [dict])


def test_a_notice_without_coordinates_sends_none_for_each():
    runstore = _Answering(Recorded())

    RunstoreRunRecords(runstore).record_notice("warning", {"text": "bwrap is missing"})

    assert runstore.asked == [RecordNotice("warning", {"text": "bwrap is missing"}, None, None, None, None)]


FIND = FindLiveClaim(ROOT, ("card:c1", "branch:b"), "run-1")
LOCATED_READS = {
    "load-run": (lambda records: records.load_run("run-1"), LoadRun(ROOT, "run-1")),
    "live-claim": (lambda records: records.live_claim(CLAIMS, excluding="run-1"), FIND),
    "live-lease": (lambda records: records.live_lease("run-1"), ShowLiveLease(ROOT, "run-1")),
}


@pytest.mark.parametrize(
    "read, result, expected",
    [
        ("load-run", RunLoaded(FULL_RUN.model_dump(mode="json")), FULL_RUN),
        ("load-run", RunLoaded(None), None),
        ("live-claim", ClaimFound(ClaimEntry("card:c1", HOLDER)), ClaimHolder("card:c1", "run-0", 7, "host-a", STARTED)),
        ("live-claim", ClaimFound(None), None),
        ("live-lease", LeaseShown(HOLDER), LEASE),
        ("live-lease", LeaseShown(None), None),
    ],
    ids=["run-stored", "run-unknown", "claim-held", "claim-free", "lease-live", "lease-none"],
)
def test_a_located_read_answers_what_the_store_holds(read: str, result: object, expected: object):
    call, sent = LOCATED_READS[read]
    runstore, records = _located(result)

    answer = call(records)

    assert (answer, runstore.asked) == (expected, [LocateRepo(REPO_DIR), sent])


@pytest.mark.parametrize("read", list(LOCATED_READS))
def test_a_refused_located_read_raises_records_refused_error(read: str):
    call, sent = LOCATED_READS[read]
    runstore, records = _located(ReadRefused("StoreReadError", "unreadable"))

    with pytest.raises(RecordsRefusedError) as raised:
        call(records)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "StoreReadError", "unreadable", [LocateRepo(REPO_DIR), sent])


def test_live_claim_sends_keys_given_as_a_generator_as_a_tuple():
    runstore, records = _located(ClaimFound(None))

    records.live_claim((key for key in CLAIMS), excluding=None)

    assert runstore.asked == [LocateRepo(REPO_DIR), FindLiveClaim(ROOT, ("card:c1", "branch:b"), None)]


SAVED = SavedEntry("run-1", "card-7", 3, CheckpointEntry("task", "d1", "turn", {"turn": 2}, STARTED,
                                                         FloorEntry("explore", 1, "run-0", 2)))
CHECKPOINT = RunCheckpoint(run_id="run-1", card_id="card-7", seq=3, workflow="task", digest="d1", reason="turn",
                           agent={"turn": 2}, saved_at=STARTED, floor=CheckpointFloor("explore", 1, "run-0", 2))
UNLOCATED_READS = {
    "latest": (lambda records: records.latest_checkpoint("card-7"), ShowCheckpoint("card-7", False)),
    "run-all": (lambda records: records.run_checkpoint("run-1", "card-7"), ShowRunCheckpoint("run-1", "card-7", False)),
    "run-turn": (lambda records: records.run_checkpoint("run-1", "card-7", turn_only=True),
                 ShowRunCheckpoint("run-1", "card-7", True)),
    "open": (lambda records: records.latest_open_checkpoint("card-7", "task"), ShowOpenCheckpoint("card-7", "task")),
    "checkpoint-cards": (lambda records: records.checkpoint_cards("run-1"), ListCheckpointCards("run-1")),
}
CHECKPOINT_READS = ["latest", "run-all", "run-turn", "open"]


@pytest.mark.parametrize(
    "saved, expected",
    [
        (SAVED, CHECKPOINT),
        (replace(SAVED, checkpoint=replace(SAVED.checkpoint, floor=None)), replace(CHECKPOINT, floor=None)),
        (None, None),
    ],
    ids=["with-floor", "without-floor", "nothing-saved"],
)
@pytest.mark.parametrize("read", CHECKPOINT_READS)
def test_a_checkpoint_read_answers_the_saved_checkpoint(read: str, saved: SavedEntry | None, expected: RunCheckpoint | None):
    call, sent = UNLOCATED_READS[read]
    runstore = _Answering(CheckpointShown(saved))

    answer = call(RunstoreRunRecords(runstore))

    assert (answer, runstore.asked) == (expected, [sent])


@pytest.mark.parametrize(
    "pairs, expected", [((("c1", "task"), ("c2", "step")), [("c1", "task"), ("c2", "step")]), ((), [])], ids=["two", "none"])
def test_checkpoint_cards_answers_the_pairs_as_a_list(pairs: tuple[tuple[str, str], ...], expected: list[tuple[str, str]]):
    runstore = _Answering(CheckpointCardsShown(pairs))

    answer = RunstoreRunRecords(runstore).checkpoint_cards("run-1")

    assert (answer, type(answer), runstore.asked) == (expected, list, [ListCheckpointCards("run-1")])


@pytest.mark.parametrize(
    "read, refusal",
    [
        ("latest", RecordRefused("StoreBusyError", "busy")),
        ("run-all", ReadRefused("StoreReadError", "unreadable")),
        ("run-turn", ReadRefused("StoreReadError", "unreadable")),
        ("open", ReadRefused("StoreReadError", "unreadable")),
        ("checkpoint-cards", ReadRefused("StoreReadError", "unreadable")),
    ],
    ids=["latest", "run-all", "run-turn", "open", "checkpoint-cards"],
)
def test_a_refused_read_raises_records_refused_error(read: str, refusal: RecordRefused | ReadRefused):
    call, sent = UNLOCATED_READS[read]
    runstore = _Answering(refusal)

    with pytest.raises(RecordsRefusedError) as raised:
        call(RunstoreRunRecords(runstore))

    assert (raised.value.kind, raised.value.message, runstore.asked) == (refusal.kind, refusal.message, [sent])


@pytest.mark.parametrize("requested_at, already", [(STARTED, True), (ENDED, False)], ids=["already", "new"])
def test_request_control_answers_what_the_store_recorded(requested_at: datetime, already: bool):
    runstore = _Answering(ControlRecorded(ControlRecord(SimpleNamespace(requested_at=requested_at), already, "cancel")))

    answer = RunstoreRunRecords(runstore).request_control("run-1", "pause", REPO_DIR)

    assert (answer, runstore.asked) == (
        ControlRequest(command="pause", effective="cancel", requested_at=requested_at, already_requested=already),
        [RequestControl("run-1", "pause", REPO_DIR)])


def test_a_refused_control_request_raises_control_refused_error():
    runstore = _Answering(ControlRequestRefused("LeaseLostError", "no live lease"))

    with pytest.raises(ControlRefusedError) as raised:
        RunstoreRunRecords(runstore).request_control("run-1", "pause", REPO_DIR)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "LeaseLostError", "no live lease", [RequestControl("run-1", "pause", REPO_DIR)])


def test_request_control_sends_the_repository_as_given_after_a_locate():
    runstore, records = _located(ControlRecorded(ControlRecord(SimpleNamespace(requested_at=STARTED), False, "pause")))

    records.request_control("run-1", "pause", REPO_DIR)

    assert runstore.asked == [LocateRepo(REPO_DIR), RequestControl("run-1", "pause", REPO_DIR)]
