from contextlib import ExitStack
from pathlib import Path

from unlit.kernel.logic.canceled import CANCELED, is_canceled
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.reset_payload import reset_payload
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.errors import (
    LeaseHeldError,
    NotResettableError,
    ResetOfLiveRunError,
    RunIsLiveError,
    UnknownRunError,
)


class ResetService:
    """Closes a run nobody is driving by recording it `canceled` under the run's own lease, through the run records,
    with time from `Clock`."""

    def __init__(self, records: RunRecords, clock: Clock) -> None:
        self._records = records
        self._clock = clock

    def reset(self, run_id: str, repo_dir: Path) -> dict[str, object]:
        """Close the run `run_id` of the repository `repo_dir` (as typed) and answer its `reset_payload`.

        Refused before anything is held or written, in this order: the records' refusal to locate `repo_dir`
        (`RecordsRefusedError`, raised as it is); a run the records do not hold (`UnknownRunError`, naming the located
        repository); a run whose lease is live (`ResetOfLiveRunError`); a `done` run (`NotResettableError`). Then the
        run's lease is held with no claim: a live holder met on entry is `RunIsLiveError`, chained from the records'
        `LeaseHeldError`, and any other refusal on entry is raised as it is. Under the hold the run is read again (the
        first read when the records no longer answer it): a `done` run is `NotResettableError` and nothing is written;
        a run already canceled, in either spelling, is not written; any other run is recorded once with the status
        `canceled`. After the hold is released, each `(card_id, workflow)` the run checkpointed is reported with the
        records' newest open checkpoint of that pair. The clock is read only to word a live refusal. No checkpoint,
        story, subtask, attempt or control row is written and no claim is taken; any other exception propagates
        unchanged, and the hold is released on every exit.
        """
        root = self._records.locate(repo_dir)
        run = self._records.load_run(run_id)
        if run is None:
            raise UnknownRunError(run_id, root)
        holder = self._records.live_lease(run_id)
        if holder is not None:
            raise ResetOfLiveRunError(holder, self._clock.now())
        if run.status == "done":
            raise NotResettableError(run_id)
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(run_id, ()))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            displaced = self._records.took_over(token)
            current = self._records.load_run(run_id) or run
            if current.status == "done":
                raise NotResettableError(run_id)
            already = is_canceled(current.status)
            if not already:
                self._records.record_run(current.model_copy(update={"status": CANCELED}))
        cards = [
            (card_id, workflow, self._records.latest_open_checkpoint(card_id, workflow))
            for card_id, workflow in self._records.checkpoint_cards(run_id)
        ]
        return reset_payload(run_id, previous_status=current.status, already=already, cards=cards, took_over=displaced)
