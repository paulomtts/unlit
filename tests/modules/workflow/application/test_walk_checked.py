"""Use case: walk one subtask with a checker, through the checked `task` workflow or `repair`, on the real engine over a
scripted launcher and a scripted checker."""

from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from tests.modules.workflow.application.services.integrate_answers import status
from tests.modules.workflow.walk_rig import (
    CARD_ID,
    CHECKER,
    CHECKER_TOKEN,
    CLEAN_END,
    COMMANDS,
    GATE_CONTEXT,
    RUN,
    WT,
    Crash,
    Rig,
    declared_over,
    found,
)
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.contract import CheckpointMismatched, CheckSettings, WalkRefused
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.command_result import CommandResult

SETTINGS = CheckSettings(CHECKER)
MESSAGE = "the shim is untested"
FINDINGS = CommandResult(1, found(MESSAGE), "")
CLEAN_CHECK = CommandResult(0, '{"findings": []}\n', "")
ATTEMPTS = f"{RUN.folder}/{CARD_ID}"
CAPPED = (f"phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:\n"
          f"- {MESSAGE}\nAll of them: {ATTEMPTS}/recheck.2/findings.json")
PROTECTED_CHANGED = ("phase 'fix' gate 'protected_untouched_gate' failed: blocked=protected, detail=the fixer changed "
                     "protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then "
                     "resume.")
UNCOMMITTED = ("phase 'fix' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so the branch "
               "would not hold it: M a.py")
REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
REPORT = {
    "clean": False,
    "count": 1,
    "findings": [{"command": CHECKER[0], "message": MESSAGE, "file": None, "line": None, "rule": None, "fix": None,
                  "hint": None}],
    "detail": f"1 finding(s) from the check:\n- {MESSAGE}",
    "protected": {},
}


def fixer_prompts(rig: Rig) -> list[str]:
    """Every prompt the fix phase dispatched, in order."""
    return [text for _, text in rig.dispatch_files.writes if "# phase: fix\n" in text]


def test_the_checker_shares_no_token_with_the_suite():
    checker_tokens = {token for command in CHECKER for token in command.split()}
    suite_tokens = {token for command in COMMANDS for token in command.split()}

    assert (checker_tokens & suite_tokens, CHECKER_TOKEN in checker_tokens, CHECKER_TOKEN in suite_tokens) == (
        set(), True, False)


def test_a_clean_check_skips_the_fixer():
    rig = Rig()

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.skipped) == ("done", None, ["fix", "recheck"])
    assert (rig.launcher.count("fixer"), walked.step_names()[-3:]) == (0, ["check", "verify", "mark_done"])


def test_one_fix_then_the_subtask_is_done():
    rig = Rig(checker=[FINDINGS, CLEAN_CHECK])

    walked = rig.walk(checks=SETTINGS)

    assert (walked.summary.status, walked.summary.failed_phase) == ("done", None)
    assert (rig.launcher.count("fixer"), walked.step_names()[-4:]) == (1, ["check", "recheck", "verify", "mark_done"])


def test_the_fixer_reads_the_findings_and_then_the_feedback():
    rig = Rig(checker=[FINDINGS, FINDINGS, CLEAN_CHECK])

    walked = rig.walk(checks=SETTINGS)

    first, second = fixer_prompts(rig)
    assert (walked.summary.status, rig.launcher.count("fixer")) == ("done", 2)
    assert (MESSAGE in first, "## feedback" in first, "recheck.1" in first) == (True, False, False)
    assert ("## feedback" in second, f"{ATTEMPTS}/recheck.1/findings.json" in second) == (True, True)


def test_the_cap_escalates_at_recheck_with_the_findings():
    rig = Rig(checker=[FINDINGS])

    walked = rig.walk(checks=CheckSettings(CHECKER, max_fixes=2))

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "recheck", CAPPED)
    assert (rig.launcher.count("fixer"), "verify" in walked.step_names()) == (2, False)


def test_a_changed_protected_path_escalates_at_fix():
    rig = Rig(checker=[FINDINGS], worktree_files={"unlit.toml": "max_fixes = 2\n"})
    rig.launcher.on_launch["fixer"] = lambda: rig.files.write(Path(WT) / "unlit.toml", "max_fixes = 5\n")

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "fix", PROTECTED_CHANGED)
    assert ("recheck" in walked.step_names(), "verify" in walked.step_names()) == (False, False)


def test_a_fix_left_uncommitted_escalates_at_fix():
    rig = Rig(checker=[FINDINGS])
    rig.launcher.on_launch["fixer"] = lambda: rig.git.answers.__setitem__(status(WT), " M a.py\n")

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "fix", UNCOMMITTED)
    assert "recheck" not in walked.step_names()


def test_a_broken_checker_escalates_at_check():
    rig = Rig(checker=[CommandResult(1, "not json\n", "")])

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail.startswith("CheckError: ")) == ("escalated", "check", True)
    assert "printed no findings document" in summary.detail
    assert rig.launcher.count("fixer") == 0


def test_a_resume_keeps_the_loop_count():
    rig = Rig(checker=[FINDINGS], ends={"fixer": [CLEAN_END, Crash(), CLEAN_END]})
    with pytest.raises(Crash):
        rig.walk(checks=SETTINGS)
    killed = rig.last

    resumed = rig.walk(checks=SETTINGS, resume_from=killed.latest())

    assert NextTurn.of(killed.latest().checkpoint.agent) == NextTurn("fix", 1)
    assert (resumed.summary.status, resumed.summary.failed_phase, resumed.summary.resumed_at) == (
        "escalated", "recheck", "fix")
    assert rig.launcher.count("fixer") == 3


def test_a_resume_under_another_cap_is_mismatched():
    rig = Rig(checker=[FINDINGS], ends={"fixer": [Crash()]})
    with pytest.raises(Crash):
        rig.walk(checks=CheckSettings(CHECKER, max_fixes=2))
    saved = rig.last.latest()
    other_cap = declared_over(FakeGitPort(), FakeFiles(), FakeBoardPort(), FakeCommandRunner(), FakeSuiteLogs()).task(3)

    resumed = rig.walk(checks=CheckSettings(CHECKER, max_fixes=3), resume_from=saved)

    assert resumed.result == CheckpointMismatched(mismatch_message(saved, "task", other_cap.digest()))
    assert (rig.launcher.count("fixer"), resumed.steps, resumed.checkpoints) == (1, [], [])


def test_repair_walks_from_a_seeded_report():
    rig = Rig(checker=[CLEAN_CHECK])

    walked = rig.walk(workflow="repair", checks=SETTINGS, extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (walked.summary.status, walked.summary.failed_phase) == ("done", None)
    assert (rig.launcher.launched(), walked.step_names()) == (["fixer"], ["recheck"])
    assert MESSAGE in fixer_prompts(rig)[0]


def test_repair_without_a_checker_is_refused():
    rig = Rig()

    walked = rig.walk(workflow="repair")

    assert walked.result == WalkRefused(None, REPAIR_REFUSED)
    assert (rig.launcher.launched(), walked.steps, walked.checkpoints, rig.runner.calls) == ([], [], [], [])
