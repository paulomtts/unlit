"""The scripted agent: a launch reads the brief its argv names and writes a result that fits the brief's schema."""
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import (
    EXPLORE_SUMMARY,
    Acts,
    AgentLaunch,
    Answers,
    Ends,
    Exits,
    Garbles,
    Passes,
    ScriptedAgent,
    Stops,
    TimesOut,
    both_sides,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.harness.application.logic.claude import PROMPT_INSTRUCTION
from unlit.modules.harness.contract import LaunchHandle, Outcome
from unlit.modules.harness.domain.errors import UnsupportedLauncherError

CWD = SANDBOX / "worktree"
LOG = SANDBOX / "logs" / "stdout.log"
PASSING = {"ok": True, "feedback": ""}
RED = {"ok": False, "feedback": "red"}
BRANCH = "m09/task-rc-10-the-card-fc90cfd0"
HASH = "ab12cd34"
SUBJECT = "feat: implement this card"
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Scripted Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Scripted Committer",
    "GIT_COMMITTER_EMAIL": "committer@example.invalid",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00",
}
SCHEMA = {
    "properties": {"ok": {"title": "Ok", "type": "boolean"}, "feedback": {"title": "Feedback", "type": "string"}},
    "required": ["ok", "feedback"],
    "title": "StepResult",
    "type": "object",
}
REFS_SCHEMA = {
    "$defs": {
        "Verification": {
            "properties": {
                "full_suite": {"items": {"type": "string"}, "title": "Full Suite", "type": "array"},
                "typecheck": {"title": "Typecheck", "type": "string"},
            },
            "required": ["full_suite", "typecheck"],
            "title": "Verification",
            "type": "object",
        }
    },
    "properties": {
        "refused": {"title": "Refused", "type": "boolean"},
        "reason": {"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Reason"},
        "items": {"items": {"type": "string"}, "title": "Items", "type": "array"},
        "n": {"title": "N", "type": "integer"},
        "verification": {"$ref": "#/$defs/Verification"},
    },
    "required": ["refused", "reason", "items", "n", "verification"],
    "title": "ExploreLike",
    "type": "object",
}


def _brief(phase: str = "review", role: str = "reviewer", *, name: str = "review", schema: dict[str, Any] = SCHEMA,
           head: bool = True, contract: bool = True, sections: dict[str, str] | None = None) -> tuple[list[str], Path, Path]:
    brief = SANDBOX / "briefs" / f"{name}.txt"
    result = SANDBOX / "results" / name / "result.json"
    parts = ["# Reviewer\n\nYou review one change.", "## Process safety\n\nSignal only a process you started."]
    if head:
        inputs = "".join(f"\n## {key}\n{body}\n" for key, body in (sections or {}).items())
        parts.append(f"# phase: {phase}\n# role: {role}\n\n## spec_path\ndocs/spec.md\n{inputs}")
    if contract:
        parts.append(
            "## Result contract\n"
            "When you are done, write your result as valid JSON to exactly this path:\n\n"
            f"{result}\n\n"
            "That path is deliberately outside the worktree you are working in.\n\n"
            "The JSON must validate against this schema:\n\n"
            f"```json\n{json.dumps(schema, indent=2)}\n```"
        )
    brief.parent.mkdir(parents=True, exist_ok=True)
    brief.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    argv = ["claude", "--model", "opus", "--dangerously-skip-permissions", "-p", PROMPT_INSTRUCTION.format(path=brief)]
    return argv, brief, result


def _read(result: Path) -> Any:
    return json.loads(result.read_text(encoding="utf-8"))


def test_a_launch_writes_a_result_that_fits_the_briefs_schema() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent().play(argv, CWD, LOG)

    assert _read(result) == PASSING
    assert outcome == Outcome(argv, 0, False, 0.0, LOG)
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review passes\n"


def test_an_answer_replaces_the_fields_it_names() -> None:
    argv, _, result = _brief()

    ScriptedAgent({"review": [Answers(RED)]}).play(argv, CWD, LOG)

    assert _read(result) == RED
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review answers\n"


def test_the_last_play_of_a_phase_repeats_and_another_phase_passes() -> None:
    argv, _, result = _brief()
    spec_argv, _, spec_result = _brief("spec", "author", name="spec")
    agent = ScriptedAgent({"review": [Answers(RED), Passes()]})

    written = []
    for _ in range(3):
        agent.play(argv, CWD, LOG)
        written.append(_read(result))
    agent.play(spec_argv, CWD, LOG)

    assert written == [RED, PASSING, PASSING]
    assert _read(spec_result) == PASSING


def test_a_garbled_play_writes_the_text_as_it_is() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [Garbles("not json {")]}).play(argv, CWD, LOG)

    assert result.read_text(encoding="utf-8") == "not json {"
    assert outcome == Outcome(argv, 0, False, 0.0, LOG)


def test_an_ended_play_writes_nothing_and_answers_its_outcome() -> None:
    argv, _, result = _brief()
    ended = Outcome(argv, 3, False, 4.0, LOG)

    outcome = ScriptedAgent({"review": [Ends(ended)]}).play(argv, CWD, LOG)

    assert outcome is ended
    assert not result.exists()
    assert not LOG.exists()


def test_an_exiting_launch_prints_its_output_and_writes_no_result() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [Exits(1, "You've hit your session limit\n")]}).play(argv, CWD, LOG)

    assert (outcome, result.exists()) == (Outcome(argv, 1, False, 0.0, LOG), False)
    assert LOG.read_text(encoding="utf-8").splitlines()[-1] == "You've hit your session limit"


def test_an_exiting_launch_answers_its_duration() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [Exits(0, "", 1500.0)]}).play(argv, CWD, LOG)

    assert (outcome, result.exists()) == (Outcome(argv, 0, False, 1500.0, LOG), False)


def test_a_timing_out_launch_prints_its_output_writes_no_result_and_answers_a_timeout() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [TimesOut(1.25, "partial output\n")]}).play(argv, CWD, LOG)

    assert (outcome, result.exists(), LOG.read_text(encoding="utf-8")) == (
        Outcome(argv, None, True, 1.25, LOG), False, "partial output\n")


def test_a_play_that_writes_no_result_plays_a_brief_without_a_result_contract() -> None:
    argv, brief, result = _brief(contract=False)
    ended = Outcome(argv, 0, False, 2.0, LOG)
    seen: list[str] = []
    agent = ScriptedAgent({"review": [Exits(2, ""), TimesOut(), Acts(lambda: seen.append("acted"), Ends(ended))]})

    outcomes = [agent.play(argv, CWD, LOG) for _ in range(3)]

    assert outcomes == [Outcome(argv, 2, False, 0.0, LOG), Outcome(argv, None, True, 0.0, LOG), ended]
    assert (agent.launches, seen, result.exists(), LOG.read_text(encoding="utf-8")) == (
        [AgentLaunch("review", "reviewer", CWD, brief)] * 3, ["acted"], False, "")
    refusing = ScriptedAgent({"review": [Acts(lambda: seen.append("refused"), Garbles("{}"))]})
    with pytest.raises(LookupError, match="Result contract"):
        refusing.play(argv, CWD, LOG)
    assert (refusing.launches, seen) == ([], ["acted"])


class Died(BaseException):
    """A process death an effect raises; nothing may catch it."""


def _dies() -> None:
    raise Died()


def test_an_acting_launch_runs_its_effect_then_plays_its_then() -> None:
    argv, _, result = _brief()
    seen: list[int] = []
    agent = ScriptedAgent({"review": [Acts(lambda: seen.append(len(agent.launches)), Answers(RED))]})

    outcome = agent.play(argv, CWD, LOG)

    assert (seen, _read(result), outcome) == ([1], RED, Outcome(argv, 0, False, 0.0, LOG))
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review answers\n"


def test_an_effect_that_raises_propagates_and_writes_nothing() -> None:
    argv, brief, result = _brief()
    agent = ScriptedAgent({"review": [Acts(_dies)]})

    with pytest.raises(Died):
        agent.play(argv, CWD, LOG)

    assert agent.launches == [AgentLaunch("review", "reviewer", CWD, brief)]
    assert (result.exists(), LOG.exists()) == (False, False)


def test_an_acting_launch_whose_then_ends_answers_that_outcome() -> None:
    argv, _, result = _brief()
    ended = Outcome(argv, 3, False, 4.0, LOG)
    seen: list[str] = []

    outcome = ScriptedAgent({"review": [Acts(lambda: seen.append("acted"), Ends(ended))]}).play(argv, CWD, LOG)

    assert (seen, outcome, result.exists(), LOG.exists()) == (["acted"], ended, False, False)


def test_a_stopping_play_triggers_the_stop_then_passes() -> None:
    argv, _, result = _brief()
    stop = StopSignal()

    outcome = ScriptedAgent({"review": [Stops(stop, "s7")]}).play(argv, CWD, LOG)

    assert (stop.triggered, stop.primary) == (True, "s7")
    assert _read(result) == PASSING
    assert outcome == Outcome(argv, 0, False, 0.0, LOG)
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review passes\n"


def test_every_launch_is_recorded_with_its_phase_role_folder_and_brief() -> None:
    argv, brief, _ = _brief()
    spec_argv, spec_brief, _ = _brief("spec", "author", name="spec")
    agent = ScriptedAgent({"review": [Passes(), Ends(Outcome(argv, 1, False, 0.0, LOG))]})

    agent.play(argv, CWD, LOG)
    agent.play(argv, CWD, LOG)
    agent.play(spec_argv, SANDBOX, LOG)

    assert agent.launches == [
        AgentLaunch("review", "reviewer", CWD, brief),
        AgentLaunch("review", "reviewer", CWD, brief),
        AgentLaunch("spec", "author", SANDBOX, spec_brief),
    ]


def test_a_brief_without_a_result_contract_is_a_bug_of_the_test() -> None:
    argv, _, _ = _brief(contract=False)
    agent = ScriptedAgent()

    with pytest.raises(LookupError, match="Result contract"):
        agent.play(argv, CWD, LOG)
    with pytest.raises(LookupError, match="-p sentence"):
        agent.play(["claude", "-p", "hello"], CWD, LOG)

    assert agent.launches == []
    assert not LOG.exists()


def test_a_brief_whose_head_is_not_on_top_is_still_read() -> None:
    argv, brief, _ = _brief()
    headless_argv, _, _ = _brief(name="headless", head=False)
    agent = ScriptedAgent()

    agent.play(argv, CWD, LOG)

    assert not brief.read_text(encoding="utf-8").startswith("# phase:")
    assert agent.launches == [AgentLaunch("review", "reviewer", CWD, brief)]
    with pytest.raises(LookupError, match="# phase:"):
        agent.play(headless_argv, CWD, LOG)


def test_an_answer_naming_a_field_the_schema_lacks_is_a_bug_of_the_test() -> None:
    argv, _, result = _brief()

    with pytest.raises(KeyError, match="okk"):
        ScriptedAgent({"review": [Answers({"okk": True})]}).play(argv, CWD, LOG)

    assert not result.exists()


def test_a_schema_with_refs_and_nullables_is_filled() -> None:
    argv, _, result = _brief("explore", "explorer", schema=REFS_SCHEMA)

    ScriptedAgent().play(argv, CWD, LOG)

    assert _read(result) == {
        "refused": False,
        "reason": None,
        "items": [],
        "n": 0,
        "verification": {"full_suite": [], "typecheck": ""},
    }


def test_a_launcher_with_no_answer_left_plays_its_agent() -> None:
    argv, _, result = _brief()
    answered = Outcome(argv, 0, False, 1.0, LOG)
    agent = ScriptedAgent()
    launcher = FakeProcessLauncher([answered], agent=agent)
    handle = LaunchHandle()

    first = launcher.launch("direct", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=handle)
    assert (first, agent.launches, result.exists()) == (answered, [], False)

    second = launcher.launch("direct", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=handle)

    assert second == Outcome(argv, 0, False, 0.0, LOG)
    assert _read(result) == PASSING
    assert launcher.calls == [("direct", argv, CWD, 30.0, LOG, handle)] * 2


def test_a_launcher_with_neither_answer_nor_agent_raises_index_error() -> None:
    argv, _, _ = _brief()

    with pytest.raises(IndexError):
        FakeProcessLauncher().launch("direct", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=LaunchHandle())


def test_a_launcher_refuses_a_container_launch_before_its_agent_plays() -> None:
    argv, _, result = _brief()
    agent = ScriptedAgent()

    with pytest.raises(UnsupportedLauncherError):
        FakeProcessLauncher(agent=agent).launch(
            "container", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=LaunchHandle()
        )

    assert agent.launches == []
    assert not result.exists()


def test_a_contract_without_a_path_or_a_fence_or_a_fillable_schema_is_a_bug_of_the_test() -> None:
    argv, brief, result = _brief()
    whole = brief.read_text(encoding="utf-8")
    agent = ScriptedAgent()

    brief.write_text(whole.replace("write your result as valid JSON to exactly this path:", "write it."), encoding="utf-8")
    with pytest.raises(LookupError, match="names no result path"):
        agent.play(argv, CWD, LOG)
    brief.write_text(whole.replace("```json", "```"), encoding="utf-8")
    with pytest.raises(LookupError, match="no closed json fence"):
        agent.play(argv, CWD, LOG)
    odd_argv, _, odd_result = _brief(name="odd", schema={"properties": {"labels": {"type": "object"}}})
    with pytest.raises(ValueError, match="labels"):
        agent.play(odd_argv, CWD, LOG)

    assert agent.launches[-1].brief.name == "odd.txt"
    assert (agent.launches[:-1], result.exists(), odd_result.exists()) == ([], False, False)


def _git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=check)


def _repo(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    REPO.mkdir()
    _git("init", "-q", "-b", "main")
    (REPO / "a.txt").write_text("base\n", encoding="utf-8")
    _git("add", "--all")
    _git("commit", "-q", "-m", "first")


def _implement(name: str = "implement", **sections: str) -> tuple[list[str], Path, Path]:
    return _brief("implement", "coder", name=name, sections=sections)


def test_a_passing_implement_commits_its_work_with_the_plan_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    (REPO / "stray.txt").write_text("left by the agent\n", encoding="utf-8")
    argv, _, result = _implement(branch=BRANCH, plan_hash=HASH)

    outcome = ScriptedAgent().play(argv, REPO, LOG)

    message = _git("log", "-1", "--format=%B").stdout.strip().splitlines()
    assert (message[0], message[-1]) == (SUBJECT, f"Plan-Hash: {HASH}")
    assert _git("status", "--porcelain", "--untracked-files=all").stdout == ""
    assert _git("ls-files").stdout.split() == ["IMPLEMENTATION.md", "a.txt", "stray.txt"]
    assert BRANCH in (REPO / "IMPLEMENTATION.md").read_text(encoding="utf-8")
    assert _git("log", "-1", "--format=%an <%ae> %at").stdout.strip() == (
        "Scripted Author <author@example.invalid> 1767225600"
    )
    assert _git("rev-list", "--count", "HEAD").stdout.strip() == "2"
    assert (_read(result), outcome) == (PASSING, Outcome(argv, 0, False, 0.0, LOG))


def test_a_passing_implement_outside_a_repository_writes_only_its_result() -> None:
    CWD.mkdir()
    (CWD / "notes.txt").write_text("kept\n", encoding="utf-8")
    argv, _, result = _implement(branch=BRANCH, plan_hash=HASH)
    agent = ScriptedAgent()

    agent.play(argv, CWD, LOG)
    agent.play(argv, SANDBOX / "missing", LOG)

    assert sorted(path.name for path in CWD.iterdir()) == ["notes.txt"]
    assert not (SANDBOX / "missing").exists()
    assert _read(result) == PASSING
    assert LOG.read_text(encoding="utf-8") == "scripted agent: implement passes\n" * 2


def test_a_second_implement_commits_again(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    argv, _, _ = _implement(branch=BRANCH, plan_hash=HASH)
    agent = ScriptedAgent()

    agent.play(argv, REPO, LOG)
    agent.play(argv, REPO, LOG)

    bodies = _git("log", "-2", "--format=%B%x00").stdout.split("\0")[:2]
    assert [body.strip().splitlines()[-1] for body in bodies] == [f"Plan-Hash: {HASH}"] * 2
    assert _git("rev-list", "--count", "HEAD").stdout.strip() == "3"
    assert _git("status", "--porcelain").stdout == ""


def test_an_implement_that_garbles_or_ends_leaves_the_repository_untouched(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    argv, _, _ = _implement(branch=BRANCH, plan_hash=HASH)
    head = _git("rev-parse", "HEAD").stdout
    agent = ScriptedAgent({"implement": [Garbles("not json {"), Ends(Outcome(argv, 1, False, 0.0, LOG))]})

    agent.play(argv, REPO, LOG)
    agent.play(argv, REPO, LOG)

    assert _git("rev-parse", "HEAD").stdout == head
    assert _git("status", "--porcelain", "--untracked-files=all").stdout == ""
    assert not (REPO / "IMPLEMENTATION.md").exists()


def test_an_implement_without_a_plan_hash_commits_without_a_trailer(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    argv, _, result = _implement()

    ScriptedAgent({"implement": [Answers({"feedback": "done"})]}).play(argv, REPO, LOG)

    assert _git("log", "-1", "--format=%B").stdout.strip() == SUBJECT
    assert "this card" in (REPO / "IMPLEMENTATION.md").read_text(encoding="utf-8")
    assert _read(result) == {"ok": True, "feedback": "done"}


def _conflict(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    _git("switch", "-q", "-c", "side")
    (REPO / "a.txt").write_text("theirs\n", encoding="utf-8")
    _git("commit", "-q", "-am", "theirs")
    _git("switch", "-q", "main")
    (REPO / "a.txt").write_text("ours\n", encoding="utf-8")
    _git("commit", "-q", "-am", "ours")
    assert _git("merge", "-q", "side", check=False).returncode == 1


def _resolve_brief(files: list[str]) -> tuple[list[str], Path, Path]:
    return _brief("resolve", "resolver", name="resolve",
                  sections={"branch": BRANCH, "conflict_files": json.dumps(files, indent=2)})


def test_a_passing_resolve_keeps_both_sides_and_commits_the_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    _conflict(monkeypatch)
    argv, _, result = _resolve_brief(["a.txt"])

    ScriptedAgent().play(argv, REPO, LOG)

    assert (REPO / "a.txt").read_text(encoding="utf-8") == "ours\ntheirs\n"
    assert _git("rev-parse", "--verify", "--quiet", "MERGE_HEAD", check=False).returncode == 1
    assert _git("status", "--porcelain", "--untracked-files=all").stdout == ""
    assert len(_git("log", "-1", "--format=%P").stdout.split()) == 2
    assert _read(result) == PASSING


def test_a_resolve_with_no_merge_in_progress_commits_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    head = _git("rev-parse", "HEAD").stdout
    argv, _, result = _resolve_brief([])

    ScriptedAgent().play(argv, REPO, LOG)

    assert _git("rev-parse", "HEAD").stdout == head
    assert _read(result) == PASSING


def test_a_resolve_naming_a_missing_file_raises_before_any_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    _conflict(monkeypatch)
    argv, _, result = _resolve_brief(["gone.txt"])

    with pytest.raises(FileNotFoundError):
        ScriptedAgent().play(argv, REPO, LOG)

    assert _git("rev-parse", "--verify", "--quiet", "MERGE_HEAD", check=False).returncode == 0
    assert (result.exists(), LOG.exists()) == (False, False)


@pytest.mark.parametrize("content, kept", [
    pytest.param("a\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> side\nz\n", "a\nours\ntheirs\nz\n", id="merge style"),
    pytest.param("<<<<<<< HEAD\nours\n||||||| base\nold\n=======\ntheirs\n>>>>>>> side\n", "ours\ntheirs\n", id="diff3 base dropped"),
    pytest.param("<<<<<<< HEAD\r\nours\r\n=======\r\ntheirs\r\n>>>>>>> side\r\n", "ours\r\ntheirs\r\n", id="crlf kept"),
    pytest.param("plain\n======= not a marker\n", "plain\n======= not a marker\n", id="no block"),
])
def test_both_sides_keeps_ours_then_theirs(content: str, kept: str) -> None:
    assert both_sides(content) == kept


def test_an_implement_whose_commit_fails_raises_and_writes_no_result(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    hook = REPO / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    head = _git("rev-parse", "HEAD").stdout
    argv, _, result = _implement(branch=BRANCH, plan_hash=HASH)

    with pytest.raises(subprocess.CalledProcessError):
        ScriptedAgent().play(argv, REPO, LOG)

    assert _git("rev-parse", "HEAD").stdout == head
    assert (result.exists(), LOG.exists()) == (False, False)


EXPLORE_SCHEMA = {
    "$defs": REFS_SCHEMA["$defs"],
    "properties": {
        "refused": {"title": "Refused", "type": "boolean"},
        "reason": {"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Reason"},
        "summary": {"title": "Summary", "type": "string"},
        "verification": {"$ref": "#/$defs/Verification"},
    },
    "required": ["refused", "reason", "summary", "verification"],
    "title": "ExploreResult",
    "type": "object",
}


def _explore(name: str = "explore", **sections: str) -> tuple[list[str], Path, Path]:
    return _brief("explore", "explorer", name=name, schema=EXPLORE_SCHEMA, sections=sections)


def test_a_passing_explore_answers_the_summary_and_the_briefs_suite() -> None:
    argv, _, result = _explore(verification=json.dumps(["true"], indent=2))
    bare_argv, _, bare_result = _explore("bare")
    agent = ScriptedAgent()

    agent.play(argv, CWD, LOG)
    agent.play(bare_argv, CWD, LOG)

    written = _read(result)
    assert (written["summary"], written["verification"]["full_suite"]) == (EXPLORE_SUMMARY, ["true"])
    assert (written["refused"], written["reason"]) == (False, None)
    assert _read(bare_result)["verification"]["full_suite"] == []


def test_an_explore_answer_overrides_the_computed_summary_and_suite() -> None:
    argv, _, result = _explore(verification=json.dumps(["true"], indent=2))
    suite = {"full_suite": ["make check"], "typecheck": ""}

    ScriptedAgent({"explore": [Answers({"summary": "short", "verification": suite})]}).play(argv, CWD, LOG)

    assert (_read(result)["summary"], _read(result)["verification"]) == ("short", suite)


DOCUMENT_SCHEMA = {
    "properties": {
        "path": {"title": "Path", "type": "string"},
        "note": {"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Note"},
    },
    "required": ["path", "note"],
    "title": "SpecResult",
    "type": "object",
}


def test_a_passing_spec_or_plan_writes_its_document_in_cwd() -> None:
    spec_argv, _, spec_result = _brief("spec", "author", name="spec", schema=DOCUMENT_SCHEMA)
    plan_argv, _, plan_result = _brief("plan", "planner", name="plan", schema=DOCUMENT_SCHEMA,
                                       sections={"plan_path": "docs/plans/the-plan.md"})
    agent = ScriptedAgent()

    agent.play(spec_argv, CWD, LOG)
    agent.play(plan_argv, CWD, LOG)

    assert ((CWD / "docs/spec.md").is_file(), _read(spec_result)["path"]) == (True, "docs/spec.md")
    assert ((CWD / "docs/plans/the-plan.md").is_file(), _read(plan_result)["path"]) == (True, "docs/plans/the-plan.md")


def test_a_plan_without_a_plan_path_writes_no_document() -> None:
    argv, _, result = _brief("plan", "planner", name="plan", schema=DOCUMENT_SCHEMA, sections={"plan_path": ""})

    ScriptedAgent().play(argv, CWD, LOG)

    assert (_read(result)["path"], (CWD / "docs/plans").exists()) == ("", False)


REVIEW_SCHEMA = {
    "properties": {
        "findings": {"items": {"type": "string"}, "title": "Findings", "type": "array"},
        "unresolved_blockers": {"items": {"type": "string"}, "title": "Unresolved Blockers", "type": "array"},
        "fix_summary": {"title": "Fix Summary", "type": "string"},
        "porcelain": {"title": "Porcelain", "type": "string"},
        "commit_count": {"title": "Commit Count", "type": "integer"},
        "tagged_count": {"title": "Tagged Count", "type": "integer"},
        "plan_hash": {"title": "Plan Hash", "type": "string"},
    },
    "required": ["findings", "unresolved_blockers", "fix_summary", "porcelain", "commit_count", "tagged_count",
                 "plan_hash"],
    "title": "ReviewResult",
    "type": "object",
}


def _review(name: str = "review", **sections: str) -> tuple[list[str], Path, Path]:
    return _brief("review", "reviewer", name=name, schema=REVIEW_SCHEMA, sections=sections)


def _branch_with_an_implement(monkeypatch: pytest.MonkeyPatch, **sections: str) -> None:
    _repo(monkeypatch)
    _git("switch", "-q", "-c", BRANCH)
    argv, _, _ = _implement(branch=BRANCH, **sections)
    ScriptedAgent().play(argv, REPO, LOG)


def test_a_passing_review_counts_the_commits_and_trailers_on_the_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch, plan_hash=HASH)
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent().play(argv, REPO, LOG)

    written = _read(result)
    assert (written["commit_count"], written["tagged_count"], written["porcelain"], written["plan_hash"]) == (
        1, 1, "", HASH
    )


def test_a_review_counts_only_the_commits_that_carry_the_plan_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch)
    (REPO / "left.txt").write_text("not staged\n", encoding="utf-8")
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent().play(argv, REPO, LOG)

    written = _read(result)
    assert (written["commit_count"], written["tagged_count"], written["porcelain"]) == (1, 0, "?? left.txt")


def test_a_review_answer_overrides_the_computed_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch, plan_hash=HASH)
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent({"review": [Answers({"tagged_count": 0})]}).play(argv, REPO, LOG)

    assert (_read(result)["commit_count"], _read(result)["tagged_count"]) == (1, 0)


def test_a_review_outside_a_repository_keeps_the_generic_counts() -> None:
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent().play(argv, CWD, LOG)

    written = _read(result)
    assert (written["commit_count"], written["tagged_count"], written["porcelain"], written["plan_hash"]) == (
        0, 0, "", ""
    )


def test_a_review_whose_git_fails_raises_and_writes_no_result(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch, plan_hash=HASH)
    LOG.unlink()
    argv, _, result = _review(base_branch="no-such-branch", plan_hash=HASH)

    with pytest.raises(subprocess.CalledProcessError):
        ScriptedAgent().play(argv, REPO, LOG)

    assert (result.exists(), LOG.exists()) == (False, False)
