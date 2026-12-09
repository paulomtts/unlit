from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_canceled,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.application.logic.relaunch_command import relaunch_with_a_suite, with_run_flags
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive


def card_outcome_comment(
    *,
    run_id: str,
    card: Card,
    drive: SubtaskDrive,
    stop: StopSignal,
    branch: str,
    token: str,
    branch_prefix: str | None = None,
    base_branch: str | None = None,
    gated: bool = True,
    workflow: str | None = None,
) -> Comment | None:
    """The one comment a card run leaves on `card`, chosen by `drive.status` first.

    `done`: the done comment from `drive.results` on `branch`, naming `drive.resumed_at` when set. `escalated`: the
    escalation comment keyed by the lease `token`, its phase `drive.failed_phase` (`""` when `None`), its detail and
    the agent's reason; at `explore` when not `gated` (the walk has neither suite nor opt-out), its next command is the
    card's `relaunch_with_a_suite` instead of a resume. `stopped` under a cancel request on `stop`: the cancel comment
    naming the phase it stopped before, `branch` and the relaunch `unlit run --card <card id>` followed by
    `--branch-prefix`, `--base-branch` and `--workflow` as given (`with_run_flags`). `stopped` otherwise: `None`.
    """
    if drive.status == "done":
        return compose_done(run_id=run_id, card_id=card.id, results=drive.results, branch=branch, resumed_at=drive.resumed_at)
    if drive.status == "escalated":
        failed_phase = drive.failed_phase or ""
        suiteless = not gated and failed_phase == "explore"
        return compose_escalated(
            run_id=run_id,
            card_id=card.id,
            token=token,
            failed_phase=failed_phase,
            detail=drive.detail,
            reason=agent_reason(drive.results, failed_phase),
            following=relaunch_with_a_suite(card.id, branch_prefix, base_branch, workflow) if suiteless else None,
        )
    if stop.requested == "cancel":
        return compose_canceled(
            run_id=run_id,
            card_id=card.id,
            before_phase=drive.before_phase,
            branch=branch,
            relaunch=with_run_flags(f"unlit run --card {card.id}", branch_prefix, base_branch, workflow),
        )
    return None
