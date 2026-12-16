"""Use case: walk one subtask with a checker, through the checked `task` workflow or `repair`, on the real controller
over the edge fakes: a scripted agent, a scripted checker and the fix gates' git answers, in a held run."""

import json

import pytest

from tests.fakes.scripted_agent import Acts, Garbles, Passes
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    CHECKER,
    FIX_STATUS,
    GATE_CONTEXT,
    GREEN,
    PROTECTED_COMMITTED,
    PROTECTED_IGNORED,
    PROTECTED_LISTED,
    Crash,
    briefs,
    crash,
    events_after,
    head_seq,
    roles,
    saved,
    steps_after,
    summary,
    task_git,
    tasking,
    walk,
)
from tests.modules.workflow.application.wired import WT, Wired, declared_workflows
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.contract import CheckpointMismatched, RunPlace
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.command_result import CommandResult

MESSAGE = "the shim is untested"
FINDINGS = CommandResult(1, json.dumps({"findings": [{"message": MESSAGE}]}) + "\n", "")
CLEAN_CHECK = CommandResult(0, '{"findings": []}\n', "")
PROTECTED_CHANGED = ("phase 'fix' gate 'protected_untouched_gate' failed: blocked=protected, detail=the fixer changed "
                     "protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then "
                     "resume.")
UNCOMMITTED = ("phase 'fix' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so the branch "
               "would not hold it: M a.py")
RECHECK_UNCOMMITTED = ("phase 'recheck' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so "
                       "the branch would not hold it: ?? checked-ok")
OWN_FIX_PROTECTED = ("unlit.toml", ".unlit/prompts/fix.md", ".gitignore", ".unlit/.gitignore", ".unlit/prompts/.gitignore")
REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
REPORT = {
    "clean": False,
    "count": 1,
    "findings": [{"command": CHECKER[0], "message": MESSAGE, "file": None, "line": None, "rule": None, "fix": None,
                  "hint": None}],
    "detail": f"1 finding(s) from the check:\n- {MESSAGE}",
    "protected": {"unlit.toml": "missing | uncommitted"},
}


def attempts(run: RunPlace) -> str:
    """The folder of the card's attempts in `run`."""
    return f"{run.folder}/{CARD_ID}"


def capped(run: RunPlace) -> str:
    """The escalation of a recheck that still finds `MESSAGE` at the cap of 2 fixes."""
    return (f"phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:\n"
            f"- {MESSAGE}\nAll of them: {attempts(run)}/recheck.2/findings.json")


def checked(first: CommandResult, **given: object) -> Wired:
    """`tasking` whose checker answers `first` and whose suite is green, each keyword replaced by `given`'s."""
    return tasking(commands=[(["chk"], first), (["uv"], GREEN)], **given)


def cleans(w: Wired) -> Acts:
    """A launch after which every run of the checker prints `CLEAN_CHECK`."""
    return Acts(lambda: w.fakes.commands.answers.insert(0, (["chk"], CLEAN_CHECK)))


def test_a_clean_check_skips_the_fixer():
    w = checked(CLEAN_CHECK)
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.skipped) == ("done", None, ["fix", "recheck"])
    assert (roles(w).count("fixer"), steps_after(w, mark)[-3:]) == (0, ["check", "verify", "mark_done"])


def test_one_fix_then_the_subtask_is_done():
    w = checked(FINDINGS)
    w.agent.plays["fix"] = [cleans(w)]
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    assert (summary(result).status, summary(result).failed_phase) == ("done", None)
    assert (roles(w).count("fixer"), steps_after(w, mark)[-4:]) == (1, ["check", "recheck", "verify", "mark_done"])


def test_the_fixer_reads_the_findings_and_then_the_feedback():
    w = checked(FINDINGS)
    w.agent.plays["fix"] = [Passes(), cleans(w)]

    result, run = walk(w, check_commands=CHECKER)

    first, second = briefs(w, "fix")
    assert (summary(result).status, roles(w).count("fixer")) == ("done", 2)
    assert (MESSAGE in first, "## feedback" in first, "recheck.1" in first) == (True, False, False)
    assert ("## feedback" in second, f"{attempts(run)}/recheck.1/findings.json" in second) == (True, True)


def test_the_cap_escalates_at_recheck_with_the_findings():
    w = checked(FINDINGS)
    mark = head_seq(w)

    result, run = walk(w, check_commands=CHECKER, max_fixes=2)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "recheck", capped(run))
    assert (roles(w).count("fixer"), "verify" in steps_after(w, mark)) == (2, False)


def test_a_changed_protected_path_escalates_at_fix():
    toml = WT / "unlit.toml"
    w = checked(FINDINGS, files={toml: "max_fixes = 2\n"},
                plays={"fix": [Acts(lambda: toml.write_text("max_fixes = 5\n", encoding="utf-8"))]})
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "fix", PROTECTED_CHANGED)
    assert ("recheck" in steps_after(w, mark), "verify" in steps_after(w, mark)) == (False, False)


def test_a_fix_left_uncommitted_escalates_at_fix():
    w = checked(FINDINGS)
    w.agent.plays["fix"] = [Acts(lambda: w.fakes.git.answers.__setitem__(FIX_STATUS, " M a.py\n"))]
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "fix", UNCOMMITTED)
    assert "recheck" not in steps_after(w, mark)


def test_a_broken_checker_escalates_at_check():
    w = checked(CommandResult(1, "not json\n", ""))

    result, _ = walk(w, check_commands=CHECKER)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail.startswith("CheckError: ")) == ("escalated", "check", True)
    assert "printed no findings document" in found.detail
    assert roles(w).count("fixer") == 0


def test_a_resume_keeps_the_loop_count():
    w = checked(FINDINGS, plays={"fix": [Passes(), Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w, check_commands=CHECKER)
    killed = saved(w)

    result, _ = walk(w, check_commands=CHECKER, resume_from=killed)

    assert NextTurn.of(killed.checkpoint.agent) == NextTurn("fix", 1)
    assert (summary(result).status, summary(result).failed_phase, summary(result).resumed_at) == (
        "escalated", "recheck", "fix")
    assert roles(w).count("fixer") == 3


def test_a_resume_under_another_cap_is_mismatched():
    w = checked(FINDINGS, plays={"fix": [Acts(crash)]})
    with pytest.raises(Crash):
        walk(w, check_commands=CHECKER, max_fixes=2)
    kept = saved(w)
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER, max_fixes=3, resume_from=kept)

    assert result == CheckpointMismatched(mismatch_message(kept, "task", declared_workflows(w).task(3).digest()))
    assert (roles(w).count("fixer"), events_after(w, mark), saved(w).seq) == (1, [], kept.seq)


def test_repair_walks_from_a_seeded_report():
    w = checked(CLEAN_CHECK)
    mark = head_seq(w)

    result, _ = walk(w, workflow="repair", check_commands=CHECKER, extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (summary(result).status, summary(result).failed_phase) == ("done", None)
    assert (roles(w), steps_after(w, mark)) == (["fixer"], ["recheck"])
    assert MESSAGE in briefs(w, "fix")[0]


def test_a_repair_fix_with_its_own_prompt_runs_to_the_launcher_with_no_card():
    own_fix = {"step": {"fix": {"prompt": {"path": ".unlit/prompts/fix.md", "text": "Fix what the check found."}}}}
    listings = {(*listing[:-2], *OWN_FIX_PROTECTED): answer
                for listing, answer in ((PROTECTED_LISTED, "unlit.toml\0"), (PROTECTED_IGNORED, ""),
                                        (PROTECTED_COMMITTED, ""))}
    w = checked(CLEAN_CHECK, git={**task_git(), **listings})
    mark = head_seq(w)

    result, _ = walk(w, workflow="repair", check_commands=CHECKER, task_edits=own_fix, card=None,
                     extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (summary(result).status, summary(result).failed_phase) == ("done", None)
    assert (roles(w), steps_after(w, mark)) == (["fixer"], ["recheck"])
    assert "Fix what the check found." in briefs(w, "fix")[0]
    assert "## plan_hash" not in briefs(w, "fix")[0]


def test_a_repair_fix_whose_on_fail_names_a_task_step_escalates_at_fix():
    w = checked(CLEAN_CHECK, plays={"fix": [Garbles("not json")]})

    result, run = walk(w, workflow="repair", check_commands=CHECKER,
                       task_edits={"step": {"fix": {"on_fail": "review"}}},
                       extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (summary(result).status, summary(result).failed_phase, roles(w)) == ("escalated", "fix", ["fixer", "fixer"])
    assert summary(result).detail == (
        f"{attempts(run)}/fix.2/result.json is not valid JSON: Expecting value: line 1 column 1 (char 0)")
    assert saved(w).checkpoint.reason == "escalated"


def test_a_recheck_over_work_no_commit_holds_escalates_at_recheck_at_the_cap():
    w = checked(FINDINGS, git={**task_git(), FIX_STATUS: ["", "?? checked-ok\n"]})
    w.agent.plays["fix"] = [cleans(w)]
    mark = head_seq(w)

    result, _ = walk(w, check_commands=CHECKER, max_fixes=1)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == ("escalated", "recheck", RECHECK_UNCOMMITTED)
    assert "verify" not in steps_after(w, mark)


def test_a_recheck_over_work_no_commit_holds_sends_the_fixer_back_below_the_cap():
    w = checked(FINDINGS, git={**task_git(), FIX_STATUS: ["", "?? checked-ok\n", "", ""]})
    w.agent.plays["fix"] = [cleans(w)]

    result, _ = walk(w, check_commands=CHECKER, max_fixes=2)

    assert (summary(result).status, roles(w).count("fixer")) == ("done", 2)
    assert "the fix is not committed" in briefs(w, "fix")[1]
