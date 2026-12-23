from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.dependencies import planning_controller, runs_controller
from unlit.cli.terminal import fail, show
from unlit.modules.planning.contract import (
    Applied,
    ApplyProposal,
    Checked,
    CheckProposal,
    Invalid,
    Malformed,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    PreviewApply,
    Previewed,
    Refused,
    Unreadable,
)
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked

app = typer.Typer(help="Check a milestone proposal file and apply it to the board.")

_Proposal = typer.Argument(..., metavar="PROPOSAL", readable=False, help="The proposal JSON file.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")
_RepoDir = typer.Option(None, "--repo-dir", help="The repository whose board gets the cards.")
_DryRun = typer.Option(False, "--dry-run", help="List what an apply would create and block, and write nothing.")


def _metrics(metrics: PlanMetrics) -> dict[str, object]:
    return {
        "critical_path": list(metrics.critical_path),
        "critical_cards": len(metrics.critical_path),
        "lanes": list(metrics.lanes),
        "lane_count": len(metrics.lanes),
    }


def _not_accepted(answer: Invalid | Malformed | Unreadable, proposal: Path, pretty: bool) -> NoReturn:
    if isinstance(answer, Invalid):
        fail("ProposalInvalid", f"{len(answer.findings)} finding(s) in {proposal}", pretty=pretty,
             findings=[{"rule": f.rule, "path": f.path, "message": f.message} for f in answer.findings],
             metrics=None if answer.metrics is None else _metrics(answer.metrics))
    if isinstance(answer, Malformed):
        fail("ProposalMalformed", f"{len(answer.problems)} problem(s) in {proposal}", pretty=pretty,
             problems=[{"path": p.path, "message": p.message} for p in answer.problems])
    fail("ProposalUnreadable", answer.reason, pretty=pretty)


@app.command("check")
def check_proposal(ctx: typer.Context, proposal: Path = _Proposal, pretty: bool = _Pretty) -> None:
    """Judge a milestone proposal file by the planning rules, and write nothing."""
    answer = planning_controller(ctx).check(CheckProposal(proposal))
    if not isinstance(answer, Checked):
        _not_accepted(answer, proposal, pretty)
    show({"proposal": str(proposal), "findings": [], "metrics": _metrics(answer.metrics)}, pretty=pretty)


def _preview(ctx: typer.Context, repo: Path, proposal: Path, pretty: bool) -> None:
    match planning_controller(ctx).preview(PreviewApply(repo, proposal)):
        case Previewed(plan):
            show({
                "would_create": [{"key": s.key, "title": s.title, "parent": s.parent, "blocked_by": list(s.blocked_by)}
                                 for s in plan.steps if isinstance(s, PlannedCard)],
                "would_block": [{"key": s.key, "by": s.by} for s in plan.steps if isinstance(s, PlannedEdge)],
                "kept": list(plan.kept),
                "unplanned": list(plan.unplanned),
            }, pretty=pretty)
        case Refused(message, created):
            fail("PlanBoardRefused", message, pretty=pretty, created=list(created))
        case Invalid() | Malformed() | Unreadable() as answer:
            _not_accepted(answer, proposal, pretty)


def _apply(ctx: typer.Context, repo: Path, proposal: Path, pretty: bool) -> None:
    match planning_controller(ctx).apply(ApplyProposal(repo, proposal)):
        case Applied(milestone_id, created, blocked, kept, unplanned):
            match runs_controller(ctx).check(CheckShape(repo, milestone_id)):
                case ShapeChecked():
                    show({"milestone_id": milestone_id, "created": list(created),
                          "blocked": [{"key": card, "by": blocker} for card, blocker in blocked],
                          "kept": list(kept), "unplanned": list(unplanned), "check": "passed"}, pretty=pretty)
                case CheckRefused(kind, message):
                    fail(kind, message, pretty=pretty, milestone_id=milestone_id, created=list(created))
        case Refused(message, created):
            fail("PlanBoardRefused", message, pretty=pretty, created=list(created))
        case Invalid() | Malformed() | Unreadable() as answer:
            _not_accepted(answer, proposal, pretty)


@app.command("apply")
def apply_proposal(ctx: typer.Context, proposal: Path = _Proposal, repo_dir: Path | None = _RepoDir,
                   dry_run: bool = _DryRun, pretty: bool = _Pretty) -> None:
    """Create the cards of a milestone proposal file on the board, then check the milestone's shape."""
    repo = (repo_dir or Path.cwd()).resolve()
    if dry_run:
        _preview(ctx, repo, proposal, pretty)
    else:
        _apply(ctx, repo, proposal, pretty)
