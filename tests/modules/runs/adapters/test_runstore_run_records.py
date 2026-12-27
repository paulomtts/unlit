"""Unit: `RunstoreRunRecords` sends the store root of the last answered `locate` with every command that needs a
repository, raises a store refusal as `RecordsRefusedError` with the store's kind and message, and refuses a call that
needs a repository before any answered `locate` with nothing sent. A hold or an adoption sends its command when its
block is entered, raises the store's answer as `LeaseHeldError`, `ClaimHeldError` or `RecordsRefusedError` with nothing
released, and otherwise releases the run when the block is left, as failed when it is left by an exception; the
hand-on and control calls send one command each and hand back the store's answer. The run records of `runs` and of
`runstore` have the same schema and a full run survives the store and back."""
import asyncio
import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest
from pydantic import BaseModel

import unlit.modules.runs.contract as runs
import unlit.modules.runstore.contract as store
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    ClaimEntry,
    ClaimHeld,
    ControlsApplied,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseNotHeld,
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
    RunAdopted,
    RunHeld,
    SetLeaseHolder,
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
