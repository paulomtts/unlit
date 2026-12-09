"""Where one phase's role is dispatched, the dispatch record of one attempt, the verdict a process's end decides on its
own, and the texts a retried brief and a broken gate carry."""

from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.workflow.application.logic.brief import FEEDBACK_HEADING
from unlit.modules.workflow.domain.dispatch import (
    DEFAULT_TIMEOUT,
    RESULT_NAME,
    Dispatch,
    HarnessAssignment,
    ProcessEnd,
    Target,
    Verdict,
)
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.roles import RoleBundle


def resolve_target(
    role: RoleBundle,
    harness_map: Mapping[str, HarnessAssignment],
    harnesses: Collection[str],
    *,
    default_harness: str,
    phase: str,
) -> Target:
    """The harness and model `role` is dispatched to.

    An entry for the role in `harness_map` gives both; with none, the harness is `default_harness` and the model is the
    role's policy model for it. A harness not in `harnesses` (the names that have an adapter), or a policy with no
    model for the default harness, raises `EngineError` naming `phase`.
    """
    assignment = harness_map.get(role.name)
    harness = default_harness if assignment is None else assignment.harness
    if harness not in harnesses:
        raise EngineError(
            f"role {role.name!r} is routed to harness {harness!r}, which has no "
            f"adapter (adapters: {', '.join(sorted(harnesses)) or 'none'})",
            phase=phase,
        )
    if assignment is not None:
        return Target(harness=harness, model=assignment.model)
    model = role.policy.default_model.get(harness)
    if model is None:
        raise EngineError(
            f"role {role.name!r} has no default model for harness {harness!r} in its "
            f"policy.toml (it has: "
            f"{', '.join(sorted(role.policy.default_model)) or 'nothing'}) and the "
            "run's harness_map assigns none",
            phase=phase,
        )
    return Target(harness=harness, model=model)


def build_dispatch(
    *,
    target: Target,
    role: RoleBundle,
    cwd: Path,
    prompt_path: Path,
    attempt_dir: Path,
    timeout: float,
) -> Dispatch:
    """The dispatch record of one attempt: its result file is `RESULT_NAME` in `attempt_dir`. Nothing is read or made."""
    return Dispatch(
        harness=target.harness,
        model=target.model,
        role=role.name,
        cwd=cwd,
        prompt_path=prompt_path,
        result_path=attempt_dir / RESULT_NAME,
        timeout=timeout,
    )


def exit_verdict(end: ProcessEnd) -> Verdict | None:
    """The verdict how a process ended decides on its own, or `None` when the result file decides.

    A timeout is a `harness_error` marked `timed_out`, with no limit; then any exit code but `0` (`None` included) is a
    `harness_error` carrying `end.limit`; a clean exit is `None`, and its limit, if any, is dropped.
    """
    if end.timed_out:
        return Verdict(
            "harness_error",
            detail=f"the harness timed out and was killed after {end.duration:.1f}s",
            timed_out=True,
        )
    if end.exit_code != 0:
        return Verdict("harness_error", detail=f"the harness exited {end.exit_code}", limit=end.limit)
    return None


def append_feedback(brief: str, feedback: Sequence[str]) -> str:
    """`brief`, its surrounding newlines stripped, then one `FEEDBACK_HEADING` section per block of `feedback` in order.

    Each section is the heading, a newline and the block with its surrounding newlines stripped; parts are joined by one
    blank line, interior text is kept, and the whole ends in one newline.
    """
    parts = [brief.strip("\n")]
    for block in feedback:
        parts.append(FEEDBACK_HEADING + "\n" + block.strip("\n"))
    return "\n\n".join(parts) + "\n"


def broken_gate_message(phase_name: str, detail: Mapping[str, Any]) -> str:
    """The text recorded for a broken gate of the phase `phase_name`, from `detail`'s `gate` and `reason`, and its
    `error` when `reason` is `"raised"` or its `returned_type` otherwise."""
    gate = detail["gate"]
    if detail["reason"] == "raised":
        error = detail["error"]
        return (
            f"phase {phase_name!r} gate {gate!r} raised "
            f"{type(error).__name__}: {error}; a gate returns None to pass or "
            "a mapping verdict to fail, so this is a broken gate rather than a "
            "failed attempt"
        )
    return (
        f"phase {phase_name!r} gate {gate!r} returned "
        f"{detail['returned_type']}; a gate returns None to pass or a "
        "mapping verdict to fail, and anything else would be read as a "
        "pass by accident"
    )


def timeout_for(
    phase_name: str, overrides: Mapping[str, float], run_default: float | None, declared: float | None = None
) -> float:
    """The seconds an attempt of `phase_name` gets: its entry in `overrides`, else `declared` (the step's own limit)
    when it is not `None`, else `run_default` when it is not `None`, else `DEFAULT_TIMEOUT`. No bound is checked; an
    entry for another phase is never read."""
    if phase_name in overrides:
        return overrides[phase_name]
    if declared is not None:
        return declared
    if run_default is not None:
        return run_default
    return DEFAULT_TIMEOUT
