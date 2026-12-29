from unlit.modules.runs.domain.errors import ClaimedError


def refusal_text(error: Exception) -> str:
    """The text of the refused read `error`, the same for two reads that met the same refusal.

    For a `ClaimedError`, or a subclass, with `kind` and `name` its `key` split on the first `:`, it is
    `<error type name>: <kind> <name> is being driven by run <run_id>; wait for it, or `unlit pause <run_id>``,
    built from `key` and `run_id` alone: it never holds the holder's pid, host or heartbeat age. For any other error
    it is `<error type name>: <str(error)>`. Reads and writes nothing.
    """
    if isinstance(error, ClaimedError):
        kind, _, name = error.key.partition(":")
        return (
            f"{type(error).__name__}: {kind} {name} is being driven by run {error.run_id}; wait for it, or"
            f" `unlit pause {error.run_id}`"
        )
    return f"{type(error).__name__}: {error}"
