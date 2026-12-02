from unlit.modules.harness.application.logic.argv_guard import ARGV_VISIBLE_WARNING
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.harness.contract import ArgvLeftAlone, ArgvVisible, ReexecNeutral, ReexecNeutralResult


class HarnessController:
    def __init__(self, reexec_neutral: ReexecNeutralService) -> None:
        self._reexec_neutral = reexec_neutral

    def reexec_neutral(self, cmd: ReexecNeutral) -> ReexecNeutralResult:
        """Re-exec this process with no verification text in its argv; nothing comes back when the exec succeeds.

        `ArgvLeftAlone()` when there is nothing to move. `ArgvVisible(ARGV_VISIBLE_WARNING)` when the exec raised
        `OSError`: the process goes on with its argv and environment as they were. Any other exception propagates.
        """
        try:
            self._reexec_neutral.reexec_neutral(cmd.argv, cmd.environ)
        except OSError:
            return ArgvVisible(ARGV_VISIBLE_WARNING)
        return ArgvLeftAlone()
