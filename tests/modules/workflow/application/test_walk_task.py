"""Use case: walk one subtask through the whole `task` workflow, on the real engine over a scripted launcher."""

from datetime import timedelta

import pytest

from tests.fakes.fake_sleeper import FakeSleeper
from tests.modules.workflow.application.services.worktree_answers import PROBE, REFS, rev_list
from tests.modules.workflow.walk_rig import (
    CARD_ID,
    COMMANDS,
    NOW,
    STORY,
    SUMMARY,
    TASK_AGENT_PHASES,
    TASK_AGENT_ROLES,
    TASK_STEPS,
    Faults,
    Rig,
    criticised,
    implemented,
    reviewed,
)
from unlit.kernel.limits import LimitHit
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import AgentSettings, WalkBusy
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.dispatch import ProcessEnd
from unlit.modules.workflow.domain.errors import GitError, JournalBusy
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN
from unlit.modules.workflow.domain.results import ExploreResult, Verification

LIMITED = ProcessEnd(1, False, 1.0, LimitHit("session", None, "usage limit reached"))
BROKEN_REFS = GitError("fatal: not a git repository", argv=list(REFS), exit_code=128)
LINTED = ExploreResult(
    refused=False,
    reason=None,
    summary=SUMMARY,
    verification=Verification(full_suite=list(COMMANDS), typecheck="uv run mypy", lint=["uv run ruff check"]),
).model_dump_json()


class StoppingSleeper(FakeSleeper):
    """A sleeper that triggers `stop` for the story on its first sleep."""

    def __init__(self, stop: StopSignal) -> None:
        super().__init__()
        self.stop = stop

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.stop.trigger(STORY)


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


def paused() -> StopSignal:
    stop = StopSignal()
    stop.request("pause")
    return stop


def a_minute_passes(rig: Rig):
    def advance() -> None:
        rig.clock.advance(60)

    return advance


def saved_turn(state: dict) -> dict:
    return state.get("current_turn") or state["queue"][0]


def test_a_task_walk_runs_every_phase_in_order_and_ends_done():
    rig = Rig()

    walked = rig.walk()

    assert (walked.summary.status, walked.summary.warnings, walked.summary.failed_phase) == ("done", [], None)
    assert rig.launcher.launched() == list(TASK_AGENT_ROLES)
    assert walked.steps == [(name, status) for name in TASK_STEPS for status in ("started", "done")]
    assert walked.statuses == ["done"]
    assert walked.reasons() == ["turn"] * 14 + ["done"]
    assert rig.board.cards[CARD_ID].status == "done"


def named_base(prompt: str) -> str:
    return prompt.split("\n## base_branch\n", 1)[1].split("\n", 1)[0]


@pytest.mark.parametrize("git, named", [
    pytest.param({}, "main", id="with no origin the briefs name the base"),
    pytest.param({PROBE: f"{'a' * 40}\n", rev_list("origin/main"): "1\n"}, "origin/main",
                 id="the briefs name the ref the card was cut from"),
])
def test_the_coder_and_the_reviewer_measure_the_card_against_the_ref_it_was_cut_from(git, named):
    rig = Rig(git=git)

    walked = rig.walk()

    prompts = [text for _, text in rig.dispatch_files.writes if "\n## base_branch\n" in text]
    assert (walked.summary.status, [named_base(text) for text in prompts]) == ("done", [named, named])


def test_verify_runs_the_cards_commands_then_the_explore_phases_own():
    rig = Rig(results={"explorer": [LINTED]})

    walked = rig.walk()

    assert (walked.summary.status, [argv for argv, _, _ in rig.runner.calls]) == (
        "done", [["uv", "run", "pytest", "-q"], ["uv", "run", "mypy"], ["uv", "run", "ruff", "check"]])


def test_every_step_is_stamped_by_the_walks_clock():
    rig = Rig()
    rig.launcher.on_launch = {role: a_minute_passes(rig) for role in TASK_AGENT_ROLES}

    walked = rig.walk()

    start = NOW
    expected = [start, start + timedelta(seconds=60), start + timedelta(seconds=60), start + timedelta(seconds=300),
                start + timedelta(seconds=300), start + timedelta(seconds=420), start + timedelta(seconds=420)]
    started = [record.started_at for record in walked.step_records if record.status == "started"]
    ended = [record.ended_at for record in walked.step_records if record.status == "done"]
    assert (walked.summary.status, started, ended) == ("done", expected, expected)


def test_every_agent_turn_outlives_the_launcher_timeout():
    rig = Rig()

    walked = rig.walk(agents=AgentSettings("direct", harness_timeout=3600.0))

    agent_turns = [saved_turn(record.agent) for record in walked.checkpoints
                   if record.reason == "turn" and NextTurn.of(record.agent).phase in TASK_AGENT_PHASES]
    assert walked.summary.status == "done"
    assert len(agent_turns) == 7
    assert min(turn["timeout"] for turn in agent_turns) >= 3600.0 + LAUNCHER_MARGIN.total_seconds()


BEFORE_IMPLEMENT = ["explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder"]
STEPS_BEFORE_IMPLEMENT = ["worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit"]


@pytest.mark.parametrize("given, when, then, wrote", [
    pytest.param({"results": {"coder": [implemented(blocked=True)]}}, {"stop": StopSignal()},
                 ("escalated", "implement", "phase 'implement' gate 'implement_blocked_gate' failed: blocked=implement, "
                  "detail=the baseline suite was already red"),
                 (BEFORE_IMPLEMENT, STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False),
                 id="a blocked coder escalates at implement and review never runs"),
    pytest.param({"results": {"reviewer": [reviewed(blockers=["the shim is untested"])]}}, {"stop": StopSignal()},
                 ("escalated", "review", "phase 'review' gate 'review_blockers_gate' failed: blocked=review, "
                  "detail=review left 1 unresolved blocker(s): the shim is untested"),
                 (list(TASK_AGENT_ROLES), STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False),
                 id="a reviewer blocker escalates at review and verify never runs"),
    pytest.param({"git": {REFS: BROKEN_REFS}}, {"stop": StopSignal()},
                 ("escalated", "worktree", f"GitError: {BROKEN_REFS}"),
                 ([], ["worktree"], "escalated", None, ["escalated"], False),
                 id="an ordinary step error escalates and never triggers the stop"),
])
def test_walk_task_escalates(given, when, then, wrote):
    rig = Rig(**given)

    walked = rig.walk(**when)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == then
    assert (rig.launcher.launched(), walked.step_names(), walked.reasons()[-1],
            NextTurn.of(walked.latest().checkpoint.agent), walked.statuses, when["stop"].stop_requested()) == wrote


def stop_on_launch(stop: StopSignal):
    def trigger() -> None:
        stop.trigger(STORY)

    return trigger


EXPLORE_STOP = StopSignal()
LIMIT_STOP = StopSignal()


@pytest.mark.parametrize("given, when, then, wrote", [
    pytest.param({"on_launch": {"explorer": stop_on_launch(EXPLORE_STOP)}}, {"stop": EXPLORE_STOP},
                 ("stopped", "mark_in_progress", "stopped before mark_in_progress"),
                 (["explorer"], ["worktree"], ["turn", "turn", "parked"], "mark_in_progress", ["stopped"]),
                 id="a stop during explore's dispatch parks before mark_in_progress"),
    pytest.param({}, {"stop": triggered()},
                 ("stopped", "worktree", "stopped before worktree"),
                 ([], [], ["parked"], "worktree", ["stopped"]),
                 id="a stop already triggered runs no phase"),
    pytest.param({"ends": {"explorer": [LIMITED, ProcessEnd(0, False, 1.0, None)]},
                  "sleeper": StoppingSleeper(LIMIT_STOP)},
                 {"stop": LIMIT_STOP, "agents": AgentSettings("direct", max_limit_wait_hours=1.0)},
                 ("stopped", "explore", "stopped before explore"),
                 (["explorer"], ["worktree"], ["turn", "turn", "parked"], "explore", ["stopped"]),
                 id="a stop during a usage-limit wait parks before the same phase"),
])
def test_walk_task_stops(given, when, then, wrote):
    rig = Rig(**given)

    walked = rig.walk(**when)

    summary = walked.summary
    assert (summary.status, summary.before_phase, summary.detail) == then
    assert (rig.launcher.launched(), walked.step_names(), walked.reasons(),
            NextTurn.of(walked.latest().checkpoint.agent).phase, walked.statuses) == wrote


@pytest.mark.parametrize("given, when, then, wrote", [
    pytest.param({}, {"faults": Faults(agent={("spec", "started"): JournalBusy("busy")})}, WalkBusy("busy"),
                 (["explorer"], ["worktree", "mark_in_progress", "plan_check"], ["turn"] * 5, []),
                 id="a busy agent phase record stops the walk without writing"),
    pytest.param({"results": {"spec_critic": [criticised(blockers=True)]}},
                 {"faults": Faults(agent={("validate_spec", "failed"): JournalBusy("busy")})}, WalkBusy("busy"),
                 (["explorer", "spec_author", "spec_critic"], ["worktree", "mark_in_progress", "plan_check"],
                  ["turn"] * 6, []),
                 id="a busy critic record never loops back"),
    pytest.param({}, {"faults": Faults(step={("plan_check", "done"): JournalBusy("busy")})}, WalkBusy("busy"),
                 (["explorer"], ["worktree", "mark_in_progress", "plan_check"], ["turn"] * 4, []),
                 id="a busy step done record stops the walk"),
    pytest.param({}, {"faults": Faults(checkpoint={2: JournalBusy("busy")})}, WalkBusy("busy"),
                 ([], ["worktree"], ["turn"], []),
                 id="a busy turn checkpoint stops the walk"),
    pytest.param({}, {"stop": paused(), "faults": Faults(checkpoint_reason={"parked": JournalBusy("busy")})},
                 WalkBusy("busy"), ([], [], [], []),
                 id="a busy parked checkpoint stops the walk"),
    pytest.param({}, {"faults": Faults(subtask={"done": JournalBusy("busy")})}, WalkBusy("busy"),
                 (list(TASK_AGENT_ROLES), list(TASK_STEPS), ["turn"] * 14 + ["done"], []),
                 id="a busy status record after a clean run triggers the stop"),
])
def test_walk_task_is_busy(given, when, then, wrote):
    rig = Rig(**given)
    stop = when.get("stop", StopSignal())

    walked = rig.walk(**(when | {"stop": stop}))

    assert (walked.result, stop.primary) == (then, STORY)
    assert (rig.launcher.launched(), walked.step_names(), walked.reasons(), walked.statuses) == wrote
