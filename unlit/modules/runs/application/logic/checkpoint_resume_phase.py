from unlit.modules.runs.application.logic.continuable_checkpoint import pending_phase
from unlit.modules.runs.domain.errors import CheckpointMismatchError, NotResumableError
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint


def checkpoint_resume_phase(checkpoint: RunCheckpoint | None, *, card_id: str, run_id: str, task_digest: str) -> str:
    """The phase a resume continues the card `card_id` of the run `run_id` at, from the card's newest checkpoint
    `checkpoint`: its turn in flight when set, else its queue head.

    Refused, the first that applies: no checkpoint (`NotResumableError`); a checkpoint saved `done`, its digest not read
    (`NotResumableError`); a digest other than `task_digest` (`CheckpointMismatchError`, naming the seq and both
    digests); a checkpoint that holds no turn (`NotResumableError`). Each message names the card and the run (as its
    `repr`) and points at `unlit run --card`.
    """
    if checkpoint is None:
        raise NotResumableError(
            f"card {card_id} in run {run_id!r} has no checkpoint to resume from: the run died before its first turn, or"
            " it predates checkpoints; start a fresh run with `unlit run --card`"
        )
    if checkpoint.reason == "done":
        raise NotResumableError(
            f"the newest checkpoint of card {card_id} in run {run_id!r} is 'done', so there is no turn to continue --"
            " only the final status write was lost; start a fresh run with `unlit run --card` if the card still needs"
            " work"
        )
    if checkpoint.digest != task_digest:
        raise CheckpointMismatchError(
            f"workflow changed since checkpoint: checkpoint #{checkpoint.seq} of card {card_id} in run {run_id!r} was"
            f" saved under digest {checkpoint.digest}, but workflow {CARD_WORKFLOW!r} now has digest {task_digest};"
            " start a fresh run with `unlit run --card`"
        )
    phase = pending_phase(checkpoint.agent)
    if phase is None:
        raise NotResumableError(
            f"the newest checkpoint of card {card_id} in run {run_id!r} is {checkpoint.reason!r} with no turn left to"
            " run: a phase escalated and ended the walk; start a fresh run with `unlit run --card`"
        )
    return phase
