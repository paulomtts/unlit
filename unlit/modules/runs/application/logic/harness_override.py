from collections.abc import Mapping

from unlit.modules.runs.domain.models import Run

HarnessOverride = tuple[float | None, Mapping[str, float]]
"""A resume's harness timeouts: `(run default, per-phase map)`. Applied, it replaces both of a run's recorded timeouts."""


def with_harness_override(run: Run, override: HarnessOverride | None) -> Run:
    """`run` itself when `override` is `None`; else a copy whose `config.harness_timeout` is the override's default
    (`None` included) and whose `config.harness_timeouts` is a copy of its map, both replaced, never merged. Every other
    field is kept, and `run` is not changed."""
    if override is None:
        return run
    default, per_phase = override
    config = run.config.model_copy(update={"harness_timeout": default, "harness_timeouts": dict(per_phase)})
    return run.model_copy(update={"config": config})
