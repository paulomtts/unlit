from pathlib import Path

import typer

from unlit.cli.dependencies import planning_controller
from unlit.cli.terminal import fail, show
from unlit.modules.planning.contract import CheckProposal, Invalid, Malformed, PlanMetrics, Unreadable

app = typer.Typer(help="Check a milestone proposal file and apply it to the board.")

_Proposal = typer.Argument(..., metavar="PROPOSAL", readable=False, help="The proposal JSON file.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def _metrics(metrics: PlanMetrics) -> dict[str, object]:
    return {
        "critical_path": list(metrics.critical_path),
        "critical_cards": len(metrics.critical_path),
        "lanes": list(metrics.lanes),
        "lane_count": len(metrics.lanes),
    }


@app.command("check")
def check_proposal(ctx: typer.Context, proposal: Path = _Proposal, pretty: bool = _Pretty) -> None:
    """Judge a milestone proposal file by the planning rules, and write nothing."""
    answer = planning_controller(ctx).check(CheckProposal(proposal))
    if isinstance(answer, Invalid):
        fail("ProposalInvalid", f"{len(answer.findings)} finding(s) in {proposal}", pretty=pretty,
             findings=[{"rule": f.rule, "path": f.path, "message": f.message} for f in answer.findings],
             metrics=None if answer.metrics is None else _metrics(answer.metrics))
    if isinstance(answer, Malformed):
        fail("ProposalMalformed", f"{len(answer.problems)} problem(s) in {proposal}", pretty=pretty,
             problems=[{"path": p.path, "message": p.message} for p in answer.problems])
    if isinstance(answer, Unreadable):
        fail("ProposalUnreadable", answer.reason, pretty=pretty)
    show({"proposal": str(proposal), "findings": [], "metrics": _metrics(answer.metrics)}, pretty=pretty)
