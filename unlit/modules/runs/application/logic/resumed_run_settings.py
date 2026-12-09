from unlit.modules.runs.application.logic.new_run_settings import first_given, given_suite, given_timeouts
from unlit.modules.runs.domain.settings import RecordedSettings, SettingFlags


def resumed_run_settings(recorded: RecordedSettings, flags: SettingFlags) -> RecordedSettings:
    """The settings a resumed run runs with: for each value the flag when given, else the recorded one.

    `None` is not given, an empty `verify` is not given, and the two harness timeouts are one pair, given when either
    half is and then replacing both recorded ones, never merged; the per-phase map is copied. The docs folders, the
    checker and the task edits have no flag and are always the recorded ones. No profile is read. `recorded` is not
    changed. Raises `ValueError` when a flag breaks a `RecordedSettings` rule.
    """
    seconds, per_phase = given_timeouts(flags.harness_timeout, flags.harness_timeouts) or (
        recorded.harness_timeout,
        recorded.harness_timeouts,
    )
    return RecordedSettings(
        base_branch=first_given(flags.base_branch, recorded.base_branch),
        max_concurrent=first_given(flags.max_concurrent, recorded.max_concurrent),
        isolation=first_given(flags.isolation, recorded.isolation),
        verify=first_given(given_suite(flags.verify), recorded.verify),
        harness_timeout=seconds,
        harness_timeouts=dict(per_phase),
        specs_dir=recorded.specs_dir,
        plans_dir=recorded.plans_dir,
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, recorded.max_limit_wait_hours),
        check=recorded.check,
        task_edits=recorded.task_edits,
    )
