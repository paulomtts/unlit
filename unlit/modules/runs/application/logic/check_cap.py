from unlit.modules.runs.domain.models import RunConfig


def check_cap(config: RunConfig) -> int | None:
    """The cap of a run started with `config`: `None` when it has no checker, else its checker's `max_fixes`."""
    return None if config.check is None else config.check.max_fixes
