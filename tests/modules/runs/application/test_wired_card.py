"""One card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness` and `board`
code, wired by `bootstrap/`, over the edge fakes, with real `git` in a sandbox repository."""
from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import VERIFIED_PROFILE, CardSeed, a_repository, wired
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun

WORKTREE = REPO / ".claude/worktrees/t/task-c-00000000"


def test_a_card_runs_to_done_through_the_real_workflow_store_and_board() -> None:
    w = wired(
        cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")],
        repository=a_repository(profile=VERIFIED_PROFILE),
        directories=[str(WORKTREE)],
    )

    settled = w.runs.settle(
        SettleRun(w.repository, card=w.ids["C"], branch_prefix="t", base_branch="main", isolation="none"),
    )
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunCard(w.ids["C"], "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))

    assert isinstance(result, RunReported), result
    assert (result.report["status"], w.statuses()["C"]) == ("done", "done"), f"{result.report}"
