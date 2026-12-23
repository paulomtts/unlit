from unlit.modules.planning.application.services.apply_service import ApplyService
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import (
    ApplyProposal,
    ApplyProposalResult,
    Checked,
    CheckProposal,
    CheckProposalResult,
    Invalid,
    Malformed,
    PreviewApply,
    PreviewApplyResult,
    Previewed,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.errors import (
    ApplyStopped,
    PlanBoardRefused,
    ProposalMalformed,
    ProposalRejected,
    ProposalUnreadable,
)

_NOT_ACCEPTED = (ProposalUnreadable, ProposalMalformed, ProposalRejected)


class PlanningController:
    def __init__(self, checks: CheckService, applies: ApplyService) -> None:
        self._checks = checks
        self._applies = applies

    def check(self, cmd: CheckProposal) -> CheckProposalResult:
        try:
            metrics = self._checks.check(cmd.path)
        except _NOT_ACCEPTED as e:
            return _not_accepted(e)
        return Checked(metrics)

    def preview(self, cmd: PreviewApply) -> PreviewApplyResult:
        try:
            plan = self._applies.preview(cmd.repo_dir, cmd.path)
        except _NOT_ACCEPTED as e:
            return _not_accepted(e)
        except PlanBoardRefused as e:
            return Refused(e.message)
        return Previewed(plan)

    def apply(self, cmd: ApplyProposal) -> ApplyProposalResult:
        try:
            applied = self._applies.apply(cmd.repo_dir, cmd.path)
        except _NOT_ACCEPTED as e:
            return _not_accepted(e)
        except ApplyStopped as e:
            return Refused(e.message, e.created)
        except PlanBoardRefused as e:
            return Refused(e.message)
        return applied


def _not_accepted(error: ProposalUnreadable | ProposalMalformed | ProposalRejected) -> Unreadable | Malformed | Invalid:
    match error:
        case ProposalUnreadable():
            return Unreadable(error.reason)
        case ProposalMalformed():
            return Malformed(error.problems)
        case ProposalRejected():
            return Invalid(error.verdict.findings, error.verdict.metrics)
