from collections.abc import Sequence
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.fakes.scripted_agent import Garbles, Passes
from tests.modules.runs.application.services.milestone_program import (
    INTEGRATED_BRANCH,
    PREFIX,
    a_board,
    a_story,
    board_lock,
    board_lock_refused,
    branch,
    finished,
    joined,
    playing,
    written,
)
from tests.modules.runs.application.wired import CardSeed, Wired, git, marked, moved
from unlit.modules.runs.application.services.left_out_service import LeftOutService
from unlit.modules.runs.contract import ResumeRun, RunResumed
from unlit.modules.runs.domain.integration import LeftOut
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun

RUN = "r1"


def judging(w: Wired) -> LeftOutService:
    ports = w.app.ports.runs
    return LeftOutService(ports.steps, ports.records, ports.board, RUN, w.ids["M"])


def with_a1_built() -> Wired:
    """The board of `A` (`a1`), whose run `RUN` records `a1` `done` on its branch, one commit ahead of `main`."""
    w = a_board(a_story("A", "a1"))
    finished(w, "a1")
    records = w.app.ports.runs.records
    with records.hold(RUN, ()):
        records.record_run(Run(
            id=RUN, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX, milestone_id=w.ids["M"],
        ))
        records.record_story(StoryRun(card_id=w.ids["A"], title="A", level=0))
        records.record_subtask(
            w.ids["A"], SubtaskRun(card_id=w.ids["a1"], branch=branch(w, "a1"), base_branch="main", status="done"),
        )
    return w


def test_a_branch_that_holds_the_finished_card_leaves_nothing_out():
    w = with_a1_built()
    marked(w, "a1", "done")
    git(REPO, "branch", INTEGRATED_BRANCH, branch(w, "a1"))

    assert judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: branch(w, "a1")}) == LeftOut()


def test_with_no_story_integrated_and_no_integration_branch_every_finished_card_is_left_out():
    w = with_a1_built()

    judged = judging(w).judge(REPO, INTEGRATED_BRANCH, {})

    assert ([branch(w, "a1") in text for text in judged.missing], judged.warnings) == ([True], ())


def test_a_deleted_branch_is_not_judged():
    w = with_a1_built()
    joined(w, CardSeed("a2", parent="A"))
    finished(w, "a2")
    for title in ("a1", "a2"):
        marked(w, title, "done")
    git(REPO, "branch", INTEGRATED_BRANCH, branch(w, "a2"))
    before = judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: branch(w, "a2")})
    git(REPO, "branch", "-D", branch(w, "a1"))

    after = judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: branch(w, "a2")})

    assert ([branch(w, "a1") in text for text in before.missing], after) == ([True], LeftOut())


def test_a_git_that_cannot_answer_is_missing_work():
    w = with_a1_built()

    judged = judging(w).judge(REPO, "no-such-branch", {w.ids["A"]: branch(w, "a1")})

    assert judged == LeftOut(("git could not list the branches no-such-branch does not hold; resume the run to ask again",))


def test_finished_work_the_tip_never_held_is_missing():
    w = with_a1_built()
    git(REPO, "branch", INTEGRATED_BRANCH, "main")

    judged = judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: "main"})

    assert ([branch(w, "a1") in text for text in judged.missing], judged.warnings) == ([True], ())
    assert written(w, "warning") == []


def relaunched_after_the_marks_were_lost(w: Wired) -> dict[str, Any]:
    """The report of the second run of `M`, which builds again every card of a first run whose marks the board refused."""
    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    board_lock_refused(w)
    w.milestone_runs().run(w.ids["M"], **given)
    board_lock().rmdir()
    w.fakes.clock.advance(60)
    return w.milestone_runs().run(w.ids["M"], **given)


def test_a_relaunch_that_is_resumed_escalates_for_a_card_built_again_under_its_stack():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w)
    agent = w.fakes.launcher.agent
    reviews = [Passes(), Passes(), Passes(), Passes(), Passes(), Garbles("not json")]
    agent.plays = {"review": reviews}
    stopped = relaunched_after_the_marks_were_lost(w)
    agent.plays = {}

    answer = w.runs.resume(ResumeRun(stopped["run_id"], REPO))

    assert (stopped["failed_phase"], isinstance(answer, RunResumed)) == ("review", True)
    assert (answer.data["escalated"], answer.data["phase"]) == (True, "integrate")
    assert answer.data["detail"].startswith(
        f"card {w.ids['a1']} is finished and {INTEGRATED_BRANCH} does not hold its branch {branch(w, 'a1')}",
    )


def test_a_relaunch_never_resumed_escalates_for_a_card_built_again_under_its_stack():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w)

    report = relaunched_after_the_marks_were_lost(w)

    assert (report.get("done"), report["escalated"], report["phase"]) == (None, True, "integrate")
    assert report["detail"].startswith(
        f"card {w.ids['a1']} is finished and {INTEGRATED_BRANCH} does not hold its branch {branch(w, 'a1')}",
    )


def asked(w: Wired, tips: tuple[str, ...] = ()) -> str | None:
    return judging(w).taken_out(REPO, INTEGRATED_BRANCH, tips, set())


def joined_and_canceled() -> Wired:
    """`with_a1_built`, the integration branch at `a1`'s, and `a1` canceled."""
    w = with_a1_built()
    git(REPO, "branch", INTEGRATED_BRANCH, branch(w, "a1"))
    marked(w, "a1", "canceled")
    return w


def test_a_canceled_card_is_told_until_the_base_on_origin_holds_it():
    w = joined_and_canceled()

    told = asked(w)
    git(REPO, "update-ref", "refs/remotes/origin/main", branch(w, "a1"))

    assert (told is not None and branch(w, "a1") in told, asked(w)) == (True, None)


def test_a_git_that_cannot_read_the_branch_is_a_reason():
    assert asked(joined_and_canceled(), ("no-such-tip",)) == (
        f"git could not read what {INTEGRATED_BRANCH} holds; resume the run to ask again"
    )


@pytest.mark.parametrize("title, told", [
    pytest.param("a1", True, id="one the run built"), pytest.param("a2", False, id="one it has no row for"),
])
def test_a_card_moved_to_another_milestone_is_told_only_when_the_run_has_a_row_for_it(title, told):
    w = with_a1_built()
    joined(w, CardSeed("a2", parent="A"), CardSeed("N"), CardSeed("NS", parent="N"))
    if title == "a2":
        finished(w, "a2")
    git(REPO, "branch", INTEGRATED_BRANCH, branch(w, title))
    moved(w, title, "NS")

    assert (asked(w) is not None) is told


def test_work_under_a_card_in_play_that_the_base_holds_too_is_not_told_as_still_joined():
    w = with_a1_built()
    joined(w, CardSeed("a2", parent="A"))
    git(REPO, "branch", branch(w, "a2"), branch(w, "a1"))
    git(REPO, "checkout", "-q", branch(w, "a2"))
    git(REPO, "commit", "-q", "--allow-empty", "-m", "a2")
    git(REPO, "checkout", "-q", "main")
    git(REPO, "branch", INTEGRATED_BRANCH, branch(w, "a2"))
    marked(w, "a1", "canceled")
    marked(w, "a2", "done")

    told = judging(w).judge(REPO, INTEGRATED_BRANCH, {}).warnings
    git(REPO, "merge", "-q", "--ff-only", branch(w, "a1"))

    assert ([w.ids["a2"] in text for text in told], judging(w).judge(REPO, INTEGRATED_BRANCH, {}).warnings) == ([True], ())


def committed(on: str, *plans: str, removed: Sequence[str] = (), start: str | None = None) -> str:
    """The commit, on the branch `on` (cut from `start` when one is given), that adds the plan file of each card id of `plans`
    and removes those of `removed`; `REPO` is left on `main`."""
    git(REPO, "checkout", "-q", *(["-b", on, start] if start is not None else [on]))
    folder = REPO / "docs" / "superpowers" / "plans"
    folder.mkdir(parents=True, exist_ok=True)
    for card in plans:
        (folder / f"a-plan-{card[:8]}.md").write_text(f"{on}\n", encoding="utf-8")
    for card in removed:
        (folder / f"a-plan-{card[:8]}.md").unlink()
    git(REPO, "add", "--all")
    git(REPO, "commit", "-q", "--allow-empty", "-m", f"on {on}")
    sha = git(REPO, "rev-parse", "HEAD").strip()
    git(REPO, "checkout", "-q", "main")
    return sha


@pytest.mark.parametrize("removed_later", [pytest.param(False, id="kept"), pytest.param(True, id="removed later")])
def test_a_first_build_only_its_plan_commit_tells_of_is_told_whether_or_not_the_plan_is_still_there(removed_later):
    w = with_a1_built()
    marked(w, "a1", "done")
    a1 = w.ids["a1"]
    first = committed("first", a1, start="main")
    if removed_later:
        committed("first", removed=[a1])
    git(REPO, "checkout", "-q", "-b", INTEGRATED_BRANCH, "main")
    git(REPO, "merge", "-q", "--no-edit", "--no-ff", "first")
    git(REPO, "merge", "-q", "--no-edit", "--no-ff", branch(w, "a1"))
    git(REPO, "checkout", "-q", "main")

    judged = judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: branch(w, "a1")})

    assert judged == LeftOut(warnings=(
        f"card {a1} was built again after commit {first[:8]}, but {INTEGRATED_BRANCH} still holds its work of then; set that branch"
        " aside and run the milestone again to drop it",
    ))


def test_a_squashed_commit_with_the_plans_of_several_cards_tells_of_none_of_them():
    w = with_a1_built()
    joined(w, CardSeed("a2", parent="A"))
    for title in ("a1", "a2"):
        marked(w, title, "done")
    finished(w, "a2")
    committed("squashed", w.ids["a1"], w.ids["a2"], start="main")
    git(REPO, "checkout", "-q", "-b", INTEGRATED_BRANCH, "squashed")
    git(REPO, "merge", "-q", "--no-edit", "--no-ff", branch(w, "a1"))
    git(REPO, "merge", "-q", "--no-edit", "--no-ff", branch(w, "a2"))
    git(REPO, "checkout", "-q", "main")

    assert (judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: branch(w, "a2")}), asked(w, (branch(w, "a2"),))) == (LeftOut(), None)


def test_the_plan_of_a_card_written_again_in_the_branch_of_another_card_is_no_build_of_it():
    w = with_a1_built()
    joined(w, CardSeed("B", parent="M"), CardSeed("b1", parent="B"))
    committed(branch(w, "a1"), w.ids["a1"])
    committed(branch(w, "b1"), w.ids["b1"], start="main")
    committed(branch(w, "b1"), w.ids["a1"])
    committed(branch(w, "b1"))
    for title in ("a1", "b1"):
        marked(w, title, "done")
    git(REPO, "checkout", "-q", "-b", INTEGRATED_BRANCH, "main")
    for title in ("a1", "b1"):
        git(REPO, "merge", "-q", "--no-edit", "--no-ff", "-X", "ours", branch(w, title))
    git(REPO, "checkout", "-q", "main")
    tips = {w.ids["A"]: branch(w, "a1"), w.ids["B"]: branch(w, "b1")}

    assert (judging(w).judge(REPO, INTEGRATED_BRANCH, tips), asked(w, tuple(tips.values()))) == (LeftOut(), None)
