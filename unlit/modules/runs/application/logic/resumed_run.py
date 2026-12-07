from collections.abc import Sequence

from unlit.modules.runs.application.logic.harness_override import HarnessOverride, with_harness_override
from unlit.modules.runs.domain.models import Launcher, Run


def resumed_run(
    run: Run,
    *,
    commands: Sequence[str],
    allow_no_verification: bool,
    launcher: Launcher,
    isolation_warning: str | None,
    harness_override: HarnessOverride | None,
) -> Run:
    """The record a resume of `run` runs with and writes: a copy of `run` with `harness_override` applied (both recorded
    timeouts replaced when it is given), whose config's `verify` is `list(commands)` when `commands` is not empty, else a
    new list of the recorded suite; whose `allow_no_verification` is the flag or the recorded value; and whose
    `launcher` and `isolation_warning` are the ones given. Every other field, the status included, is kept, and `run`
    is not changed."""
    overridden = with_harness_override(run, harness_override)
    config = overridden.config.model_copy(update={
        "verify": list(commands) if commands else list(overridden.config.verify),
        "allow_no_verification": allow_no_verification or overridden.config.allow_no_verification,
        "launcher": launcher,
        "isolation_warning": isolation_warning,
    })
    return overridden.model_copy(update={"config": config})
