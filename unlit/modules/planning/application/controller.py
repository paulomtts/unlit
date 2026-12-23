from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    CheckProposalResult,
    Invalid,
    Malformed,
    Unreadable,
)
from unlit.modules.planning.domain.errors import ProposalMalformed, ProposalRejected, ProposalUnreadable


class PlanningController:
    def __init__(self, checks: CheckService) -> None:
        self._checks = checks

    def check(self, cmd: CheckProposal) -> CheckProposalResult:
        try:
            metrics = self._checks.check(cmd.path)
        except ProposalUnreadable as e:
            return Unreadable(e.reason)
        except ProposalMalformed as e:
            return Malformed(e.problems)
        except ProposalRejected as e:
            return Invalid(e.verdict.findings, e.verdict.metrics)
        return Checked(metrics)
