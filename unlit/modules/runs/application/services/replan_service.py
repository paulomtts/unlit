import asyncio
import dataclasses
from collections.abc import Awaitable, Callable, Collection, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.pending_work import plan_changes
from unlit.modules.runs.application.logic.refusal_text import refusal_text
from unlit.modules.runs.application.logic.replan_comments import compose_board_refused
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import BLOCKER_POLL_SECONDS, Pause
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.errors import (
    BoardError,
    BoardLockError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    ClaimHeldError,
    DependencyCycleError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused
from unlit.modules.runs.domain.published import CardNode

WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]
"""Builds the watch of one run over the board given, at the repository root given, holding the milestone node given as
its measure and the card ids given as built, from `(board, root, milestone, built)`; `PlanWatchService` itself is one."""

Waited = Callable[[Callable[[], Any]], Awaitable[Any]]
"""Given a call with no arguments, runs it on a worker thread with the caller's context copied and awaits it to its end,
even when the awaiting task is cancelled; after the call has ended, the cancellation propagates. Its result is the
call's result; an exception of the call propagates."""

BOARD_WAIT_POLLS = 30
"""The refused reads in a row with one text after which a replan gives up."""

BOARD_WAIT_LIMIT = 240
"""The refused reads of one replan, whatever their texts, after which it gives up."""

_REFUSED = (
    CensusOrderError, DependencyCycleError, CardShapeError, StoryBlockedError, ClaimedError, NotResumableError,
    BoardError, WorkflowStepError, RecordsRefusedError, BoardLockError,
)


class ReplanService:
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its writes are the
    one claim swap, the preparation and the one `board_replan` notice of each replan that plans again, and the
    `board_change_refused` notice and the milestone card's comment of each told refusal, all made by the `waited`
    given: the swap and the notices through `records`, the preparation by the `prepare` given, under the board's write
    lock, and the comment through the poster's outbox. Besides the preparation, nothing is written to the board, and
    nothing to git. Time is read from `clock`.
    """

    def __init__(
        self, preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, pause: Pause,
        watches: WatchFactory, clock: Clock,
    ) -> None:
        self._preflight = preflight
        self._board = board
        self._records = records
        self._pause = pause
        self._watches = watches
        self._clock = clock

    def watch(self, pre: MilestonePreflight) -> PlanWatchService:
        """A new watch of the run of `pre`, built by `watches` over the board at `pre.root`, holding
        `pre.milestone_card`, with built every subtask id of `missed_marks(pre.milestone_card, pre.plan)` in the order
        it gives. Reads and writes nothing and raises nothing of its own."""
        return self._watches(self._board, pre.root, pre.milestone_card, _built(pre))

    async def replan(
        self,
        pre: MilestonePreflight,
        watch: PlanWatchService,
        stop: StopSignal,
        poster: RunCommentService,
        *,
        accepted: CardNode | None,
        prepare: Callable[[MilestonePreflight], None],
        waited: Waited,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight | PlanRefused | None:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's
        watch; `PlanRefused` when the board stays misshapen; `None` when a stop was requested on `stop`. `poster` posts
        the run's comments, and its `token` is the token of the run's hold. `prepare` makes the board and the run's
        rows ready for the plan it is handed.

        Before every read, the first included, `stop.stop_requested()` is asked; when it answers true the answer is
        `None` and nothing more is read, written, prepared or paused.

        One read: when `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True`
        the answer is `pre` itself, nothing is swapped, prepared or recorded and `waited` is not called. Otherwise,
        with no pick when `watch.asked` is true, the resume preflight of the run `pre.run_id` at `pre.root` is made on
        a worker thread with `accepted`, `commands` and `allow_no_verification`, as `unlit resume` makes it. Then the
        run's claims are swapped in one `waited` call, `records.reclaim(poster.token, keys)`: `keys` are the new
        preflight's `keys` in their order, then `card_claim` of each id of `watch.taken`, read after the preflight
        answered, in sorted order, each key once, a key already listed keeping its first place; so a card the run took
        keeps its claim when it is finished. Then the answer is built: `pre` with `milestone_card`, `plan`, `levels`,
        `tips`, `warnings` and `rebuilt` of the new preflight, `keys` the swapped `keys`, every other field `pre`'s. Then, in
        exactly one `waited` call, `board.write_lock(pre.root)` is entered and `prepare(answer)` is called inside it,
        so the lock is taken and every write of `prepare` is made on one worker thread. Only once that call returned
        is exactly one notice recorded through `waited`, by `record_notice("warning", payload)` with no story id and no
        card id, in the run the calling context holds: the payload is exactly `code` `board_replan`, `text` (one plain
        sentence naming how many cards joined and how many left), and `added` and `removed`, the two sorted lists of
        `plan_changes(pre.plan, new plan, watch.taken)`. No comment is written. Only after the notice is
        `watch.replanned` given the new milestone node, the subtask ids of its `missed_marks` and the id of every
        remaining subtask of the new plan, in census order; and the answer, the very object `prepare` was handed, is
        returned.

        A read is refused when its pick or its preflight raises `CensusOrderError`, `DependencyCycleError`,
        `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `BoardError` (the board refused a
        read), `WorkflowStepError` or any of its subclasses (git failed in a lookup of finished cards),
        `RecordsRefusedError` (the store refused a read) or `BoardLockError` (the board's write lock was not taken);
        when its swap raises `RecordsRefusedError` (the store refused the swap, a token no open hold has included) or
        `ClaimHeldError` (another run's live lease took a key since the preflight), which is raised as
        `ClaimedError(error.holder, clock.now())`, the clock read once; or when its preparation is refused: the board's
        write lock raises `BoardLockError` on entry, or `prepare` raises `BoardLockError`, `BoardError`,
        `RecordsRefusedError` or `WorkflowStepError`, or a subclass of one of them. Its text is `refusal_text(error)`,
        that is `<error type name>: <message>`, and for a `ClaimedError` the message without the holder's pid, host
        and heartbeat age. A refused swap changes no claim and records no `board_replan` notice. A refused preparation
        records no `board_replan` notice and does not call `watch.replanned`; the claims its read swapped stay swapped
        until the next read swaps them to its own plan's keys, and the rows `prepare` wrote stay. A refused preflight,
        swap or preparation leaves `watch` asked, so the next read makes the preflight, the swap and the preparation
        again from the board as it is then. A refused pick leaves `watch` not asked, so the next read makes the pick
        again, and when that pick answers `True` the answer is `pre` itself with nothing more recorded. A refused read
        whose text is not yet told in this call tells it first, in one `waited` call: `record_notice("warning",
        payload)` with no story id and no card id, the payload exactly `code` `board_change_refused` and `text`, then
        `poster.post` of `compose_board_refused` for `pre.run_id`, `poster.token`, the id of `pre.milestone_card`, the
        text, `BOARD_WAIT_POLLS` and `BLOCKER_POLL_SECONDS`, at `pre.root`. The text is told once `post` returned; the
        warnings `post` answers are dropped, so a comment the board refused stays queued in the outbox and is not tried
        again by this call. When `post` raises `RecordsRefusedError` (the store did not queue the comment) the text
        stays untold, the read stays a refused read and the wait goes on, and the next read with that text tells it
        again, notice included; a notice alone never makes a text told. A told text that comes back after another text
        is not told again in this call. Then, when it is the `BOARD_WAIT_POLLS`-th refused read in a row with one text,
        or the `BOARD_WAIT_LIMIT`-th refused read of this call whatever the texts, the answer is `PlanRefused` of its
        text, with no pause after it; otherwise `pause(BLOCKER_POLL_SECONDS)` is awaited and the next read is made. The
        counts and the told texts belong to the call: a second call starts from zero and tells again.

        Any other exception, of the pick, the preflight, `reclaim` (`LeaseLostError`), `prepare` (`LeaseLostError`,
        `ValueError`, a lock lost in the middle), `record_notice` (`LeaseLostError`, `ValueError`), `post`
        (`LeaseLostError`, any error of the flush that is not a board refusal), `watch.replanned` or the pause,
        propagates unchanged and ends the call, with no notice written and `watch.replanned` not called when it came
        before them; a store refusal `record_notice` swallows lets the replan go on. `asyncio.CancelledError` is never
        caught. When the awaiting task is cancelled while `prepare` runs or a notice or a comment is written, the
        `waited` call ends first, then the cancellation propagates and `watch.replanned` is not called. The event loop
        stays free during both reads, the preparation and the writes.
        """
        refused, in_a_row, last = 0, 0, ""
        told: set[str] = set()
        while not stop.stop_requested():
            try:
                read = await self._reread(
                    pre, watch, poster.token, waited=waited, accepted=accepted, commands=commands,
                    allow_no_verification=allow_no_verification,
                )
                if read is None:
                    return pre
                answer = _answer(pre, *read)
                await waited(partial(self._prepared, pre.root, prepare, answer))
            except _REFUSED as error:
                text = refusal_text(error)
            else:
                return await self._adopt(pre, watch, answer, waited)
            if text not in told and await self._tell(pre, poster, text, waited):
                told.add(text)
            refused += 1
            in_a_row = in_a_row + 1 if text == last else 1
            last = text
            if in_a_row >= BOARD_WAIT_POLLS or refused >= BOARD_WAIT_LIMIT:
                return PlanRefused(text)
            await self._pause(BLOCKER_POLL_SECONDS)
        return None

    async def _reread(
        self, pre: MilestonePreflight, watch: PlanWatchService, token: str, *, waited: Waited,
        accepted: CardNode | None, commands: Sequence[str], allow_no_verification: bool,
    ) -> tuple[MilestonePreflight, list[str]] | None:
        if not watch.asked and await asyncio.to_thread(watch.pick, None):
            return None
        new = await asyncio.to_thread(
            self._preflight.preflight,
            None,
            root=pre.root,
            resume_run_id=pre.run_id,
            accepted=accepted,
            branches={
                each.id: subtask_branch(pre.branch_prefix, each)
                for story in pre.plan.stories for each in story.subtasks if is_finished(each.status)
            },
            commands=commands,
            allow_no_verification=allow_no_verification,
        )
        keys = _swapped_keys(new.keys, watch.taken)
        try:
            await waited(partial(self._records.reclaim, token, keys))
        except ClaimHeldError as error:
            raise ClaimedError(error.holder, self._clock.now()) from error
        return new, keys

    def _prepared(
        self, root: Path, prepare: Callable[[MilestonePreflight], None], answer: MilestonePreflight,
    ) -> None:
        with self._board.write_lock(root):
            prepare(answer)

    async def _tell(self, pre: MilestonePreflight, poster: RunCommentService, text: str, waited: Waited) -> bool:
        comment = compose_board_refused(
            run_id=pre.run_id,
            token=poster.token,
            milestone_id=pre.milestone_card.id,
            detail=text,
            polls=BOARD_WAIT_POLLS,
            seconds=BLOCKER_POLL_SECONDS,
        )

        def both() -> bool:
            self._records.record_notice("warning", {"code": "board_change_refused", "text": text})
            try:
                poster.post(comment, pre.root)
            except RecordsRefusedError:
                return False
            return True

        return await waited(both)

    async def _adopt(
        self, pre: MilestonePreflight, watch: PlanWatchService, answer: MilestonePreflight, waited: Waited,
    ) -> MilestonePreflight:
        changes = plan_changes(pre.plan, answer.plan, watch.taken)
        await waited(partial(self._records.record_notice, "warning", _notice(changes)))
        remaining = [subtask.id for story in answer.plan.stories for subtask in remaining_subtasks(story)]
        watch.replanned(answer.milestone_card, _built(answer), remaining)
        return answer


def _answer(pre: MilestonePreflight, new: MilestonePreflight, keys: list[str]) -> MilestonePreflight:
    return dataclasses.replace(
        pre, milestone_card=new.milestone_card, plan=new.plan, levels=new.levels, tips=new.tips, keys=keys,
        warnings=new.warnings, rebuilt=new.rebuilt,
    )


def _built(pre: MilestonePreflight) -> list[str]:
    return [card for _story, cards in missed_marks(pre.milestone_card, pre.plan) for card in cards]


def _swapped_keys(keys: Sequence[str], taken: Collection[str]) -> list[str]:
    return list(dict.fromkeys([*keys, *(card_claim(card) for card in sorted(taken))]))


def _notice(changes: dict[str, list[str]]) -> dict[str, object]:
    joined, left = changes["added"], changes["removed"]
    text = (
        "The board changed while the run was driven, so it planned again: "
        f"{_cards(len(joined))} joined, {_cards(len(left))} left."
    )
    return {"code": "board_replan", "text": text, "added": joined, "removed": left}


def _cards(count: int) -> str:
    return "1 card" if count == 1 else f"{count} cards"
