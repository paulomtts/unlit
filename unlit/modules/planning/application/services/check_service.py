from pathlib import Path

from unlit.modules.planning.application.logic.judge_proposal import judge_proposal
from unlit.modules.planning.application.logic.read_proposal import read_proposal
from unlit.modules.planning.application.ports.proposal_files import ProposalFiles
from unlit.modules.planning.domain.errors import ProposalRejected
from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import PlanMetrics


class CheckService:
    """Reads one proposal file through `ProposalFiles` and judges it; it reads no other file and writes nothing."""

    def __init__(self, files: ProposalFiles) -> None:
        self._files = files

    def accepted(self, path: Path) -> tuple[Proposal, PlanMetrics]:
        """The proposal in the file at `path` and its metrics, when it breaks no rule. Raises `ProposalUnreadable` when
        the file cannot be read as text, `ProposalMalformed` with every problem when the text is not a proposal, and
        `ProposalRejected` with the verdict when the proposal has at least one finding."""
        proposal = read_proposal(self._files.read(path))
        verdict = judge_proposal(proposal)
        if verdict.findings or verdict.metrics is None:
            raise ProposalRejected(verdict)
        return proposal, verdict.metrics

    def check(self, path: Path) -> PlanMetrics:
        """The metrics of the proposal in the file at `path`; raises as `accepted` does."""
        _, metrics = self.accepted(path)
        return metrics
