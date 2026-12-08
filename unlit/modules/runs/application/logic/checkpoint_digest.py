from unlit.modules.runs.domain.errors import CheckpointMismatchError
from unlit.modules.runs.domain.resume import RunCheckpoint


def refuse_changed_workflow(
    checkpoint: RunCheckpoint, workflow: str, digest: str, relaunch: str = "unlit run --milestone",
) -> None:
    """Return when `checkpoint` was saved under `digest`, the current digest of the workflow `workflow`.

    Otherwise raise `CheckpointMismatchError` naming the checkpoint's seq, card and run, both digests and the workflow,
    and pointing at `relaunch`.
    """
    if checkpoint.digest != digest:
        raise CheckpointMismatchError(
            f"workflow changed since checkpoint: checkpoint #{checkpoint.seq} of card {checkpoint.card_id} in run"
            f" {checkpoint.run_id!r} was saved under digest {checkpoint.digest}, but workflow {workflow!r} now has"
            f" digest {digest}; start new work with {relaunch}"
        )
