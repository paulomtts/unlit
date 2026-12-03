from pathlib import Path

from unlit.modules.workflow.application.logic.gates import verification_gate, verification_passed_gate
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.contract import SuiteFailed, SuiteMissing, SuiteVerified


class SuiteVerdictService:
    """Judges a verification suite in a worktree."""

    def __init__(self, verify: VerifyService) -> None:
        self._verify = verify

    def judge(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool
    ) -> SuiteVerified | SuiteMissing | SuiteFailed:
        """The suite's verdict.

        An empty suite is judged by the verification gate, with the caller-provided wording, before anything runs:
        `SuiteMissing` with the gate's detail unless `allow_no_verification`, else `SuiteVerified`. Otherwise the
        commands run in `worktree` in order, stopping at the first that fails: `SuiteVerified` when all pass, else
        `SuiteFailed` with the suite's detail. A `worktree` that is not an existing absolute folder, or malformed
        commands, raise `ValueError` before anything runs; a command that cannot start raises `VerifyError`.
        """
        missing = verification_gate(list(commands), bool(allow_no_verification), True)
        if missing is not None:
            return SuiteMissing(missing["detail"])
        if not commands:
            return SuiteVerified()
        verdict = verification_passed_gate(self._verify.run_suite(list(commands), worktree))
        if verdict is None:
            return SuiteVerified()
        return SuiteFailed(verdict["detail"])
