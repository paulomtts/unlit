from collections.abc import Mapping

from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.domain.errors import UnknownFlowError
from unlit.modules.runs.domain.settings import (
    DEFAULT_ISOLATION,
    DEFAULT_MAX_CONCURRENT,
    DEFAULT_MAX_LIMIT_WAIT_HOURS,
    DEFAULT_PLANS_DIR,
    DEFAULT_SPECS_DIR,
    ProfileValues,
    RecordedSettings,
    SettingFlags,
)


def first_given[T](*values: T | None) -> T | None:
    """The first of `values` that is not `None`, or `None` when every one is."""
    return next((value for value in values if value is not None), None)


def given_suite(verify: tuple[str, ...] | None) -> tuple[str, ...] | None:
    """`verify` when it names at least one command; `None` when it is `None` or empty, which both mean not given."""
    return verify or None


def given_timeouts(seconds: float | None, per_phase: Mapping[str, float] | None) -> HarnessOverride | None:
    """The harness timeouts as one pair, `(seconds, a copy of per_phase)`, when `seconds` is not `None` or `per_phase`
    is non-empty; `None` when neither is given. A missing `per_phase` is an empty map in the pair."""
    if seconds is None and not per_phase:
        return None
    return seconds, dict(per_phase or {})


def _chosen_flow(name: str | None, profile: ProfileValues) -> dict[str, object] | None:
    if name is None:
        return None if profile.task_edits is None else dict(profile.task_edits)
    flows = profile.flows or {}
    if name in flows:
        return dict(flows[name])
    if name == "task":
        return None
    raise UnknownFlowError(name, tuple(sorted(flows)))


def new_run_settings(flags: SettingFlags, profile: ProfileValues) -> RecordedSettings:
    """The settings a new run starts with: for each value the flag when given, else the profile's when it sets it,
    else the built-in default.

    `None` is not given, an empty `verify` is not given, and the two harness timeouts are one pair, given when either
    half is and taken whole from one source, never merged. The docs folders and the checker have no flag; the limit
    wait has no profile key. The task edits are chosen first, before any other value: with no `flags.workflow` the
    profile's `task_edits`; with a name `profile.flows` holds, that flow's document; with `"task"` otherwise, `None`
    (the bundled `task`); any other name raises `UnknownFlowError` with the names `profile.flows` holds, sorted. The
    per-phase map and the task edits are copied, the edits as a `dict`. Raises `ValueError` when a chosen value breaks
    a `RecordedSettings` rule.
    """
    task_edits = _chosen_flow(flags.workflow, profile)
    seconds, per_phase = first_given(
        given_timeouts(flags.harness_timeout, flags.harness_timeouts),
        given_timeouts(profile.harness_timeout, profile.harness_timeouts),
    ) or (None, {})
    return RecordedSettings(
        base_branch=first_given(flags.base_branch, profile.base_branch),
        max_concurrent=first_given(flags.max_concurrent, profile.max_concurrent, DEFAULT_MAX_CONCURRENT),
        isolation=first_given(flags.isolation, profile.isolation, DEFAULT_ISOLATION),
        verify=first_given(given_suite(flags.verify), given_suite(profile.verify), ()),
        harness_timeout=seconds,
        harness_timeouts=dict(per_phase),
        specs_dir=first_given(profile.specs_dir, DEFAULT_SPECS_DIR),
        plans_dir=first_given(profile.plans_dir, DEFAULT_PLANS_DIR),
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, DEFAULT_MAX_LIMIT_WAIT_HOURS),
        check=profile.check,
        task_edits=task_edits,
    )
