import asyncio
import contextvars
import sqlite3
import threading
from collections.abc import Awaitable, Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import NoReturn

import pytest

from unlit.infra.clock import SystemClock
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_control_requests import DbControlRequests
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_holds import DbRunHolds
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.live_control import Lease, LiveControl
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import (
    ClaimHeldError,
    LeaseHeldError,
    LeaseLostError,
    NoRunOpenError,
    RefusedValueError,
)
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun

RUN = "20261204T000000Z-aaaaaaaa"
OTHER = "20261204T000001Z-bbbbbbbb"
NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
PHASE = PhaseEntry("explore", "agent", "done", NOW, NOW, None)
HANG_GUARD = 30.0


class World:
    """One run database under `tmp_path`, a repository folder `repo`, and the adapter under test over them."""

    def __init__(self, tmp_path: Path, lease: type[Lease] = Lease, control: type[LiveControl] = LiveControl) -> None:
        path = self.database_path = tmp_path / "data" / "unlit" / "runs.db"
        self.repo = tmp_path / "repo"
        self.repo.mkdir()
        self.client = SqliteClient(path, ())
        self.database = RunsDatabase(path, RandomIds())
        self.projects = DbProjects(self.client, LocalFiles())
        self.leases = DbLeases(self.client)
        self.queries = RunQueries(self.client)
        self.holds = DbRunHolds(
            client=self.client,
            database=self.database,
            projects=self.projects,
            leases=self.leases,
            events=DbEvents(self.client),
            rows=DbRunRows(self.client),
            checkpoints=DbCheckpoints(self.client),
            outbox=DbOutbox(self.client),
            queries=self.queries,
            clock=SystemClock(),
            ids=RandomIds(),
            processes=LocalProcesses(),
            replay=RunReplay(),
            retry=BusyRetry(),
            lease=lease,
            control=control,
            journal=StoreRunJournal,
        )

    def run(self, run_id: str = RUN, status: str = "started") -> dict:
        return Run(
            id=run_id, workflow="task", repo_dir=self.repo, base_branch="main", branch_prefix="m5", status=status,
            started_at=NOW,
        ).model_dump(mode="json")

    def tree(self) -> None:
        self.holds.record_run(self.run())
        self.holds.record_story(StoryRun(card_id="s1", title="Story", level=0, status="started").model_dump(mode="json"))
        self.holds.record_subtask_row(
            "s1", SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main", status="started").model_dump(mode="json")
        )


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_hold_opens_the_journal_of_its_run(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    world.holds.record_phase("s1", "c1", PHASE)
    world.holds.release(token, failed=False)
    loaded = world.queries.load_run(RUN)
    assert loaded is not None
    assert [phase.name for phase in loaded.stories[0].subtasks[0].phases] == ["explore"]


def test_the_journal_is_closed_again_after_the_hold_ends(world: World) -> None:
    with pytest.raises(NoRunOpenError):
        world.holds.record_phase("s1", "c1", PHASE)
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.release(token, failed=False)
    with pytest.raises(NoRunOpenError):
        world.holds.record_subtask("s1", SubtaskEntry("c1", "m5/c1", "main", "started", None))


def test_a_live_lease_refuses_a_second_hold_with_nothing_taken(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    with pytest.raises(LeaseHeldError):
        world.holds.hold(world.repo, RUN, ())
    lease = world.leases.read_lease(RUN)
    world.holds.release(token, failed=False)
    assert (lease is not None and lease.token == token, world.leases.read_lease(RUN)) == (True, None)


def test_a_live_claim_refuses_another_runs_hold(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ("card:c1",))
    with pytest.raises(ClaimHeldError) as refused:
        world.holds.hold(world.repo, OTHER, ("card:c1",))
    world.holds.release(token, failed=False)
    assert (refused.value.key, refused.value.holder.run_id, world.leases.read_lease(OTHER)) == ("card:c1", RUN, None)


def test_release_frees_the_claims_then_the_lease(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ("card:c1", "branch:m5/c1"))
    world.holds.release(token, failed=True)
    assert (world.leases.read_lease(RUN), world.leases.held_claims(RUN, token)) == (None, [])


def test_a_handed_off_hold_releases_nothing_until_release_handed_off(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ("card:c1",))
    world.holds.hand_off(token)
    world.holds.release(token, failed=False)
    kept, kept_claims = world.leases.read_lease(RUN), [row.key for row in world.leases.held_claims(RUN, token)]
    world.holds.release_handed_off(world.repo, RUN, token)
    assert (kept is not None and kept.token == token, kept_claims) == (True, ["card:c1"])
    assert (world.leases.read_lease(RUN), world.leases.held_claims(RUN, token)) == (None, [])


def test_an_adopted_lease_writes_under_its_token(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.hand_off(token)
    world.holds.release(token, failed=False)
    world.holds.adopt(world.repo, RUN, token)
    world.holds.record_run(world.run(status="done"))
    world.holds.release(token, failed=False)
    loaded = world.queries.load_run(RUN)
    assert (loaded is not None and loaded.status, world.leases.read_lease(RUN)) == ("done", None)


def test_adopting_a_lease_no_longer_held_raises_lease_lost(world: World) -> None:
    with pytest.raises(LeaseLostError):
        world.holds.adopt(world.repo, RUN, "not-the-token")
    with pytest.raises(NoRunOpenError):
        world.holds.record_phase("s1", "c1", PHASE)


def test_a_free_lease_was_taken_over_from_nobody(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    displaced = world.holds.took_over(token)
    world.holds.release(token, failed=False)
    assert displaced is None


def test_set_holder_records_the_pid_on_the_handed_off_lease(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.hand_off(token)
    world.holds.release(token, failed=False)
    world.holds.set_holder(world.repo, RUN, token, 4242)
    lease = world.leases.read_lease(RUN)
    world.holds.release_handed_off(world.repo, RUN, token)
    assert lease is not None and lease.pid == 4242


def keys_of(world: World, run_id: str, token: str) -> list[str]:
    return [row.key for row in world.leases.held_claims(run_id, token)]


def test_reclaim_goes_into_the_hold_the_token_names(world: World) -> None:
    first = world.holds.hold(world.repo, RUN, ("card:c1",))
    second = world.holds.hold(world.repo, OTHER, ("card:c2",))
    world.holds.reclaim(first, ("card:c1", "card:c3"))
    swapped = (keys_of(world, RUN, first), keys_of(world, OTHER, second), world.leases.read_lease(RUN))
    contextvars.Context().run(world.holds.reclaim, second, ("card:c4",))
    from_nowhere = (keys_of(world, RUN, first), keys_of(world, OTHER, second), world.leases.read_lease(OTHER))
    world.holds.release(second, failed=False)
    world.holds.release(first, failed=False)

    assert swapped[:2] == (["card:c1", "card:c3"], ["card:c2"])
    assert swapped[2] is not None and swapped[2].token == first
    assert from_nowhere[:2] == (["card:c1", "card:c3"], ["card:c4"])
    assert from_nowhere[2] is not None and from_nowhere[2].token == second
    assert (keys_of(world, RUN, first), keys_of(world, OTHER, second)) == ([], [])


def test_reclaim_of_a_token_no_hold_has_is_refused(world: World) -> None:
    mine = world.holds.hold(world.repo, RUN, ("card:c1",))
    gone = world.holds.hold(world.repo, OTHER, ("card:c2",))
    world.holds.release(gone, failed=False)
    with pytest.raises(NoRunOpenError):
        world.holds.reclaim("not-a-token", ("card:c1",))
    with pytest.raises(NoRunOpenError):
        world.holds.reclaim(gone, ("card:c9",))
    kept = (keys_of(world, RUN, mine), keys_of(world, OTHER, gone), world.leases.read_lease(OTHER))
    world.holds.release(mine, failed=False)

    assert kept == (["card:c1"], [], None)


def test_a_refused_reclaim_keeps_the_holds_claims(world: World) -> None:
    mine = world.holds.hold(world.repo, RUN, ("card:c1",))
    theirs = world.holds.hold(world.repo, OTHER, ("card:c2",))
    with pytest.raises(ClaimHeldError) as refused:
        world.holds.reclaim(mine, ("card:c1", "card:c2"))
    kept = (keys_of(world, RUN, mine), keys_of(world, OTHER, theirs))
    world.holds.reclaim(mine, ("card:c5",))
    followed = keys_of(world, RUN, mine)
    world.holds.release(mine, failed=False)
    after = (keys_of(world, RUN, mine), world.leases.read_lease(RUN))
    world.holds.release(theirs, failed=False)

    assert (refused.value.key, refused.value.holder.run_id) == ("card:c2", OTHER)
    assert kept == (["card:c1"], ["card:c2"])
    assert followed == ["card:c5"]
    assert after == ([], None)


def a_pause_for(world: World) -> None:
    DbControlRequests(
        client=world.client, database=world.database, projects=world.projects, queries=world.queries,
        leases=world.leases, events=DbEvents(world.client),
    ).request(RUN, "pause", world.repo, datetime.now(UTC), lambda row: True)


def test_controlled_applies_a_pending_request_and_answers_the_work(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    a_pause_for(world)
    stop = StopSignal()
    answer = world.holds.controlled(token, lambda: 7, stop)
    world.holds.release(token, failed=False)
    assert (answer, stop.requested) == (7, "pause")


def test_controlled_async_applies_a_pending_request_and_answers_the_work(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    a_pause_for(world)
    stop = StopSignal()

    async def work() -> int:
        return 8

    answer = asyncio.run(world.holds.controlled_async(token, work(), stop))
    world.holds.release(token, failed=False)
    assert (answer, stop.requested) == (8, "pause")


def test_the_latest_checkpoint_is_the_held_runs(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    entry = CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None)
    world.holds.save_checkpoint("c1", entry)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "parked", {"name": "a"}, NOW, None))
    latest = world.holds.latest_checkpoint("c1", turn_only=False)
    turn = world.holds.latest_checkpoint("c1", turn_only=True)
    world.holds.release(token, failed=False)
    assert (latest is not None and latest.seq, turn is not None and turn.seq) == (1, 0)


def test_spellings_of_one_repository_share_one_project_row(world: World, tmp_path: Path) -> None:
    link = tmp_path / "link"
    link.symlink_to(world.repo)
    token = world.holds.hold(link / ".." / "link", RUN, ())
    world.tree()
    world.holds.release(token, failed=False)
    assert world.queries.run_project_id(RUN) == world.projects.lookup(world.repo)


def test_an_outbox_write_outside_a_hold_is_refused_with_nothing_written(world: World) -> None:
    world.holds.release(world.holds.hold(world.repo, RUN, ()), failed=False)
    with pytest.raises(NoRunOpenError):
        world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="hello", now=NOW)
    assert DbOutbox(world.client).pending_comments() == []


def test_a_queued_comment_is_queued_once_then_posted(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="hello", now=NOW)
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="again", now=NOW)
    pending = DbOutbox(world.client).pending_comments()
    world.holds.mark_comment_posted("k1", "cm-1", NOW)
    world.holds.release(token, failed=False)
    assert ([row.body for row in pending], DbOutbox(world.client).pending_comments()) == (["hello"], [])


def test_failures_count_up_to_abandoned(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="hello", now=NOW)
    counts = [world.holds.record_comment_failure("k1") for _ in range(3)]
    unknown = world.holds.record_comment_failure("nope")
    world.holds.release(token, failed=False)
    assert (counts, unknown, DbOutbox(world.client).pending_comments()) == ([1, 2, 3], 0, [])


THIRD = "20261204T000002Z-cccccccc"


def tree_of(world: World, run_id: str, story_id: str, card_id: str) -> None:
    world.holds.record_run(world.run(run_id))
    world.holds.record_story(StoryRun(card_id=story_id, title="Story", level=0, status="started").model_dump(mode="json"))
    world.holds.record_subtask_row(
        story_id,
        SubtaskRun(card_id=card_id, branch=f"m5/{card_id}", base_branch="main", status="started").model_dump(mode="json"),
    )
    world.holds.record_phase(story_id, card_id, PHASE)


def stories_of(world: World, run_id: str) -> list[str]:
    loaded = world.queries.load_run(run_id)
    return [] if loaded is None else [story.card_id for story in loaded.stories]


def event_stories_of(world: World, run_id: str) -> set[str]:
    return {row.story_id for row in DbEvents(world.client).read_run(run_id) if row.story_id is not None}


async def holding(
    world: World,
    run_id: str,
    held: asyncio.Event,
    theirs_held: asyncio.Event,
    wrote: asyncio.Event,
    theirs_wrote: asyncio.Event,
    write: Callable[[], Awaitable[object]],
) -> object:
    token = world.holds.hold(world.repo, run_id, ())
    try:
        held.set()
        await theirs_held.wait()
        return await write()
    finally:
        wrote.set()
        await theirs_wrote.wait()
        world.holds.release(token, failed=False)


async def side_by_side(
    world: World, first: Callable[[], Awaitable[object]], second: Callable[[], Awaitable[object]],
) -> list[object]:
    a_held, b_held, a_wrote, b_wrote = asyncio.Event(), asyncio.Event(), asyncio.Event(), asyncio.Event()
    return await asyncio.gather(
        holding(world, RUN, a_held, b_held, a_wrote, b_wrote, first),
        holding(world, OTHER, b_held, a_held, b_wrote, a_wrote, second),
    )


async def taken(world: World, run_id: str) -> str:
    return world.holds.hold(world.repo, run_id, ())


def test_two_tasks_each_write_into_their_own_hold(world: World) -> None:
    async def first() -> None:
        tree_of(world, RUN, "s1", "c1")

    async def second() -> None:
        tree_of(world, OTHER, "s2", "c2")

    asyncio.run(side_by_side(world, first, second))
    assert (
        stories_of(world, RUN), stories_of(world, OTHER), event_stories_of(world, RUN), event_stories_of(world, OTHER),
    ) == (["s1"], ["s2"], {"s1"}, {"s2"})


def test_a_thread_started_from_a_holding_task_writes_into_its_hold(world: World) -> None:
    async def first() -> None:
        await asyncio.to_thread(tree_of, world, RUN, "s1", "c1")

    async def second() -> None:
        tree_of(world, OTHER, "s2", "c2")

    asyncio.run(side_by_side(world, first, second))
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == (["s1"], ["s2"])


def test_an_event_loop_run_on_a_holding_tasks_thread_writes_into_its_hold(world: World) -> None:
    async def walk() -> None:
        tree_of(world, RUN, "s1", "c1")

    async def first() -> None:
        await asyncio.to_thread(asyncio.run, walk())

    async def second() -> None:
        tree_of(world, OTHER, "s2", "c2")

    asyncio.run(side_by_side(world, first, second))
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == (["s1"], ["s2"])


def test_a_context_with_no_hold_writes_into_the_newest_open_hold(world: World) -> None:
    first = asyncio.run(taken(world, RUN))
    second = asyncio.run(taken(world, OTHER))
    tree_of(world, OTHER, "s2", "c2")
    world.holds.release(second, failed=False)
    world.holds.release(first, failed=False)
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == ([], ["s2"])


def test_a_context_whose_hold_was_released_writes_into_no_other_hold(world: World) -> None:
    async def main() -> None:
        token = world.holds.hold(world.repo, RUN, ())
        other = await asyncio.create_task(taken(world, OTHER))
        world.holds.release(token, failed=False)
        with pytest.raises(NoRunOpenError):
            world.holds.record_run(world.run(RUN))
        world.holds.release(other, failed=False)

    asyncio.run(main())
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == ([], [])


def test_an_abandoned_worker_of_a_released_run_writes_nothing_into_a_sibling_run(world: World) -> None:
    released, sibling_held, worker_ended = threading.Event(), asyncio.Event(), asyncio.Event()
    refused: list[type] = []

    def attempted(write: Callable[[], object]) -> None:
        try:
            write()
        except NoRunOpenError as error:
            refused.append(type(error))

    def lane() -> None:
        assert released.wait(HANG_GUARD)
        story = StoryRun(card_id="a-story", title="Story", level=0, status="started").model_dump(mode="json")
        attempted(lambda: world.holds.record_story(story))
        attempted(lambda: world.holds.save_checkpoint("a-card", CheckpointEntry("task", "d1", "turn", {}, NOW, None)))
        attempted(lambda: world.holds.latest_checkpoint("a-card", turn_only=False))
        attempted(lambda: world.holds.enqueue_comment(run_id=RUN, card_id="a-card", key="k1", body="late", now=NOW))

    async def abandoned() -> None:
        token = world.holds.hold(world.repo, RUN, ())
        worker = asyncio.ensure_future(asyncio.to_thread(lane))
        await sibling_held.wait()
        world.holds.release(token, failed=True)
        released.set()
        await worker
        worker_ended.set()

    async def sibling() -> None:
        token = world.holds.hold(world.repo, OTHER, ())
        world.holds.record_run(world.run(OTHER))
        sibling_held.set()
        await worker_ended.wait()
        world.holds.release(token, failed=False)

    async def board() -> None:
        await asyncio.gather(abandoned(), sibling())

    asyncio.run(board())
    assert (refused, stories_of(world, OTHER), DbOutbox(world.client).pending_comments()) == (
        [NoRunOpenError] * 4, [], [],
    )


def test_a_context_that_held_twice_writes_into_its_newest_open_hold(world: World) -> None:
    async def main() -> None:
        world.holds.release(world.holds.hold(world.repo, THIRD, ()), failed=False)
        token = world.holds.hold(world.repo, RUN, ())
        other = await asyncio.create_task(taken(world, OTHER))
        tree_of(world, RUN, "s1", "c1")
        world.holds.release(other, failed=False)
        world.holds.release(token, failed=False)

    asyncio.run(main())
    assert (stories_of(world, RUN), stories_of(world, OTHER), stories_of(world, THIRD)) == (["s1"], [], [])


def test_the_checkpoint_read_is_the_calling_contexts_run(world: World) -> None:
    async def mine() -> object:
        tree_of(world, RUN, "s1", "c1")
        world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None))
        return world.holds.latest_checkpoint("c1", turn_only=False)

    async def theirs() -> None:
        tree_of(world, OTHER, "s1", "c1")
        world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "b"}, NOW, None))
        world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "parked", {"name": "b"}, NOW, None))

    async def both() -> list[object]:
        a_held, b_held, a_wrote, b_wrote = asyncio.Event(), asyncio.Event(), asyncio.Event(), asyncio.Event()
        return await asyncio.gather(
            holding(world, OTHER, b_held, a_held, b_wrote, a_wrote, theirs),
            holding(world, RUN, a_held, b_held, a_wrote, b_wrote, mine),
        )

    _, latest = asyncio.run(both())
    assert isinstance(latest, Checkpoint) and (latest.run_id, latest.seq, latest.reason) == (RUN, 0, "turn")


def test_a_controlled_work_that_is_abandoned_is_aborted_and_waited_for(tmp_path: Path) -> None:
    started, release = threading.Event(), threading.Event()
    seen: list[str] = []
    kept: set[asyncio.Task[None]] = set()

    async def releasing() -> None:
        for _ in range(1000):
            await asyncio.sleep(0)
        release.set()

    class Crashing(LiveControl):
        async def watch(self, token: str) -> NoReturn:
            assert await asyncio.to_thread(started.wait, HANG_GUARD)
            kept.add(asyncio.create_task(releasing()))
            raise OSError("the watcher fell over")

    class Noting(Lease):
        def close_window(self) -> None:
            seen.append("window closed")
            release.set()
            super().close_window()

    world = World(tmp_path, lease=Noting, control=Crashing)
    token = world.holds.hold(world.repo, RUN, ())
    stop = StopSignal()

    def work() -> None:
        aborted = threading.Event()
        stop.on_abort(aborted.set)
        started.set()
        seen.append("aborted" if aborted.wait(HANG_GUARD) else "never aborted")
        assert release.wait(HANG_GUARD)
        seen.append("returned")

    with pytest.raises(OSError, match="the watcher fell over"):
        world.holds.controlled(token, work, stop)
    world.holds.release(token, failed=True)

    assert seen == ["aborted", "returned", "window closed"]


def test_a_controlled_work_that_ends_by_itself_is_not_aborted(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    stop = StopSignal()

    def work() -> None:
        raise ValueError("no such card")

    with pytest.raises(ValueError, match="no such card"):
        world.holds.controlled(token, work, stop)
    world.holds.release(token, failed=True)

    assert stop.aborted is False


def test_a_lease_that_does_not_read_back_refuses_a_hold_under_its_own_name(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    with closing(sqlite3.connect(world.database_path)) as connection, connection:
        connection.execute("UPDATE run_leases SET heartbeat_at = 'junk'")
    with pytest.raises(RefusedValueError) as refused:
        world.holds.hold(world.repo, RUN, ())
    world.holds.release(token, failed=False)
    assert (refused.value.kind, str(refused.value)) == ("ValueError", "Invalid isoformat string: 'junk'")


class _UnreadableLease(Lease):
    def __enter__(self) -> NoReturn:
        raise ValueError("Invalid isoformat string: 'junk'")


def test_a_value_error_while_adopting_a_lease_is_refused_under_its_own_name(tmp_path: Path) -> None:
    world = World(tmp_path, lease=_UnreadableLease)
    with pytest.raises(RefusedValueError) as refused:
        world.holds.adopt(world.repo, RUN, "a-token")
    assert (refused.value.kind, str(refused.value)) == ("ValueError", "Invalid isoformat string: 'junk'")
