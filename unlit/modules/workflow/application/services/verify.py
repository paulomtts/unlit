from pathlib import Path, PurePath

from unlit.modules.workflow.application.logic.command_plan import id_overlay, plan_commands, plan_explore_commands
from unlit.modules.workflow.application.logic.suite_report import display, failure_detail, green_row, log_section, red_row
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.domain.errors import VerifyError


class VerifyService:
    def __init__(self, runner: CommandRunner, logs: SuiteLogs) -> None:
        self._runner = runner
        self._logs = logs

    def _worktree(self, worktree: object) -> str:
        if not isinstance(worktree, (str, PurePath)):
            raise ValueError(f"verify.run_suite needs an absolute worktree path, got {worktree!r}")
        text = str(worktree).strip()
        if text == "" or not PurePath(text).is_absolute() or not self._runner.is_directory(text):
            raise ValueError(f"verify.run_suite needs an existing absolute worktree directory, got {worktree!r}")
        return text

    def run_suite(
        self,
        commands: object,
        worktree: object,
        explore: object = None,
        *,
        log_dir: Path | None = None,
        run_id: str | None = None,
        card: str | None = None,
    ) -> dict[str, object]:
        """Run the card's `commands`, then the Explore phase's commands, in `worktree`, in order, stopping at the first
        that exits non-zero, and report `{"passed", "verified", "detail"}` (exactly those keys, in that order).

        Before anything runs: a `worktree` that is not a string or path, or that is not an existing absolute folder
        once stripped, raises `ValueError`; a malformed `commands`, Explore entry or id raises the planner's
        `ValueError`. An Explore command whose program does not resolve from the worktree is skipped, as a blank one
        is; the card's own commands are never checked. Every command gets `UNLIT_RUN_ID` and `UNLIT_CARD_ID` for the
        ids that are present, and no overlay when none is.

        With `log_dir`, both logs are started before the first command (their `OSError` propagates) and each command
        that ran appends its section to each. `verified` holds a green row per command that exited 0 and, when one
        did not, its red row last, with `passed` `False` and `detail` saying why; else `passed` is `True` and `detail`
        is `""`. A command that cannot be started raises `VerifyError` naming it and its argv, the sections already
        appended kept.
        """
        text = self._worktree(worktree)
        planned = plan_commands(commands)
        planned.extend(
            (entry, argv) for entry, argv in plan_explore_commands(explore) if self._runner.resolves(argv[0], text)
        )
        overlay = id_overlay(run_id, card)
        if log_dir is not None:
            self._logs.start(log_dir)
        verified: list[dict[str, object]] = []
        for command, argv in planned:
            shown = display(command, argv)
            try:
                result = self._runner.run(argv, text, overlay or None)
            except (FileNotFoundError, PermissionError, NotADirectoryError) as error:
                raise VerifyError(f"could not run {shown}: {error}", argv=argv) from error
            if log_dir is not None:
                self._logs.append(
                    log_dir,
                    log_section(shown, result.exit_code, result.stdout),
                    log_section(shown, result.exit_code, result.stderr),
                )
            if result.exit_code != 0:
                verified.append(red_row(command, result))
                return {"passed": False, "verified": verified, "detail": failure_detail(shown, result)}
            verified.append(green_row(command, result))
        return {"passed": True, "verified": verified, "detail": ""}
