from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.logic.harness_timeouts import parse_harness_timeouts
from unlit.modules.runs.application.logic.run_targets import check_run_targets
from unlit.modules.runs.application.logic.verify_commands import verify_commands
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.contract import SettleRun
from unlit.modules.runs.domain.settings import AgentPhases, RecordedSettings, SettingFlags


class RunFlagsService:
    """Checks the flags `run` and `resume` are given before any run is touched, and settles the settings a new run
    starts with from `run`'s. Construction does nothing."""

    def __init__(self, records: RunRecords, settings: RunSettingsService, phases: AgentPhases) -> None:
        self._records = records
        self._settings = settings
        self._phases = phases

    def resume_flags(
        self, verify: Sequence[str], *, from_env: bool, verify_json: str | None, harness_timeouts: Sequence[str],
    ) -> tuple[tuple[str, ...], HarnessOverride | None]:
        """A resume's suite and harness override from its raw flags: the suite `verify_commands` gives, then the
        `--harness-timeout` values parsed against the milestone phases; the override is `None` when no value is
        given, else `(run default, per-phase map)`. Reads no record and no profile; `RunFlagError` propagates."""
        commands = verify_commands(verify, from_env=from_env, raw=verify_json)
        default, per_phase = parse_harness_timeouts(harness_timeouts, phases=self._phases.milestone)
        if not harness_timeouts:
            return commands, None
        return commands, (default, per_phase)

    def settle(self, cmd: SettleRun) -> tuple[Path, RecordedSettings]:
        """The located repository and the settings a new run of `cmd`'s target starts with.

        In this order, an earlier refusal winning and nothing after it running: the suite (`verify_commands`), the
        target combination (`check_run_targets`), the timeouts (against the task phases for a card or story target,
        the milestone phases otherwise), all three reading nothing and refusing with `RunFlagError`; then
        `cmd.repo_dir` located (`RecordsRefusedError` propagates, no profile read); then the settings resolved at the
        located root with one profile read, each the flag's when given, else the profile's, else the default; an empty
        suite is not given. `InvalidProfileError`, `UnreadableProfileError` and `ValueError` propagate.
        """
        commands = verify_commands(cmd.verify, from_env=cmd.verify_from_env, raw=cmd.verify_json)
        check_run_targets(
            card=cmd.card, milestone=cmd.milestone, story=cmd.story, board=cmd.board, branch_prefix=cmd.branch_prefix,
            dry_run=cmd.dry_run, detach=cmd.detach, max_concurrent=cmd.max_concurrent,
        )
        scoped = self._phases.task if cmd.card is not None or cmd.story is not None else self._phases.milestone
        default, per_phase = parse_harness_timeouts(cmd.harness_timeouts, phases=scoped)
        root = self._records.locate(cmd.repo_dir)
        resolved = self._settings.resolve(root, SettingFlags(
            base_branch=cmd.base_branch,
            max_concurrent=cmd.max_concurrent,
            isolation=cmd.isolation,
            verify=commands,
            harness_timeout=default,
            harness_timeouts=per_phase or None,
            max_limit_wait_hours=cmd.max_limit_wait_hours,
        ))
        return root, resolved
