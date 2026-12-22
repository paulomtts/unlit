"""The stand-in `claude`'s own tests: its brief parsing, its payloads, each phase's git work and each switch.

Most call the stand-in's functions in this process; the rest run it as a child process, as `claude` would be run.
"""

import ast
import json
import os
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest

from tests.acceptance import fake_claude

HANG_GUARD = 30.0
"""Seconds a wait in these tests may block before it is taken as a hang; it ends a hang, it measures nothing."""


def _appears(path):
    """`True` as soon as `path` exists; `False` if it still does not after `HANG_GUARD` seconds.

    No thread it starts is left running when it returns.
    """
    seen, stop = threading.Event(), threading.Event()

    def watch():
        while not stop.is_set():
            if path.exists():
                seen.set()
                return
            stop.wait(0.01)

    watcher = threading.Thread(target=watch)
    watcher.start()
    try:
        return seen.wait(HANG_GUARD)
    finally:
        stop.set()
        watcher.join()


def test_the_stand_in_imports_only_the_standard_library():
    """The stand-in runs as a copy under a bare `#!<python>` line, so it imports nothing but the standard library."""
    tree = ast.parse(Path(fake_claude.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add("." if node.level else node.module.split(".")[0])

    assert imported, "the stand-in imports at least one module"
    assert imported <= sys.stdlib_module_names, sorted(imported - sys.stdlib_module_names)


def test_the_prompt_path_is_parsed_out_of_the_adapters_p_sentence():
    argv = [
        "--model",
        "sonnet",
        "--dangerously-skip-permissions",
        "-p",
        "Read /tmp/run/explore.1/prompt.txt and follow the instructions in it "
        "exactly. It is your complete brief for this task.",
    ]

    assert fake_claude.prompt_path_from_argv(argv) == Path(
        "/tmp/run/explore.1/prompt.txt"
    )


def test_an_unrecognised_p_sentence_is_refused_rather_than_guessed():
    """The adapter's sentence is a contract: a changed sentence stops the fake
    rather than having it read some other word as a path."""
    argv = ["-p", "do the thing described in /tmp/run/prompt.txt"]

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.prompt_path_from_argv(argv)

    assert "-p" in str(caught.value)


def test_argv_without_a_p_flag_is_refused():
    with pytest.raises(fake_claude.FakeClaudeError):
        fake_claude.prompt_path_from_argv(["--model", "sonnet"])


def test_the_phase_is_read_from_the_rendered_prompt_header():
    text = "# Reviewer\n\nstanding instructions\n\n# phase: review\n# role: reviewer\n\n## branch\nm1/task-x\n"

    assert fake_claude.phase_of(text) == "review"


CONTRACT = """# Explorer

standing instructions

## methodology: exploring.md

```json
{"not": "the schema"}
```

# phase: explore
# role: explorer

## repo_docs
path: /w/CLAUDE.md
2 line(s), shown in full:
## Verification
uv run pytest

## verification
[
  "uv run pytest"
]

## Result contract
When you are done, write your result as valid JSON to exactly this path:

/xdg/agent-manager/runs/r1/card/explore.1/result.json

That path is deliberately outside the worktree you are working in.

The JSON must validate against this schema:

```json
{
  "$defs": {
    "Verification": {
      "properties": {
        "full_suite": {"items": {"type": "string"}, "type": "array"},
        "typecheck": {"type": "string"},
        "lint": {"items": {"type": "string"}, "type": "array"}
      },
      "type": "object"
    }
  },
  "properties": {
    "refused": {"type": "boolean"},
    "reason": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "summary": {"type": "string"},
    "verification": {"$ref": "#/$defs/Verification"}
  },
  "type": "object"
}
```
"""


def test_the_result_path_comes_out_of_the_contract_section():
    assert fake_claude.result_path_of(CONTRACT) == Path(
        "/xdg/agent-manager/runs/r1/card/explore.1/result.json"
    )


def test_the_schema_is_the_fence_inside_the_contract_not_an_earlier_one():
    """A methodology section may carry its own ```json fence; only the fence
    after `## Result contract` is the schema the engine will validate against."""
    schema = fake_claude.schema_of(CONTRACT)

    assert sorted(schema["properties"]) == [
        "reason",
        "refused",
        "summary",
        "verification",
    ]


def test_a_brief_with_no_result_contract_is_refused():
    """No contract means no result path, and the fake says so rather than
    invent one."""
    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.result_path_of("# phase: explore\n# role: explorer\n\n## branch\nx\n")

    assert "Result contract" in str(caught.value)


def test_sections_are_read_case_sensitively_from_below_the_phase_header():
    """`repo_docs` inlines an excerpt of a repo CLAUDE.md, which may carry its
    own `## Verification` heading -- that must not shadow the `## verification`
    input the gate compares against."""
    found = fake_claude.sections(CONTRACT)

    assert json.loads(found["verification"]) == ["uv run pytest"]
    assert "Verification" in found
    assert found["Verification"] != found["verification"]


def test_a_payload_is_generated_from_the_schema_alone():
    payload = fake_claude.payload_from_schema(fake_claude.schema_of(CONTRACT))

    assert payload == {
        "refused": False,
        "reason": None,
        "summary": "",
        "verification": {"full_suite": [], "typecheck": "", "lint": []},
    }


def test_a_schema_node_with_no_default_is_refused_rather_than_nulled():
    """A schema node with no zero value stops the fake instead of being
    written as null."""
    with pytest.raises(fake_claude.FakeClaudeError):
        fake_claude.payload_from_schema(
            {"properties": {"weird": {"type": "tuple"}}, "type": "object"}
        )


def test_overriding_a_field_the_schema_does_not_have_is_refused():
    """A field the schema does not have stops the fake, which names the field
    and the fields there are."""
    payload = {"summary": "", "blockers": False}

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.override(payload, findings=[])

    assert "findings" in str(caught.value)
    assert "blockers" in str(caught.value)


def _brief(tmp_path, phase, role, body, schema, result_path):
    """A brief with a phase header, `body` and a result contract, written to disk."""
    text = (
        f"# {role}\n\nstanding instructions\n\n"
        f"# phase: {phase}\n# role: {role}\n"
        f"{body}\n"
        f"{fake_claude.RESULT_HEADING}\n"
        "When you are done, write your result as valid JSON to exactly this path:\n"
        "\n"
        f"{result_path}\n"
        "\n"
        "That path is deliberately outside the worktree you are working in.\n"
        "\n"
        "The JSON must validate against this schema:\n"
        "\n"
        "```json\n"
        f"{json.dumps(schema, indent=2)}\n"
        "```\n"
    )
    prompt_path = tmp_path / "prompt.txt"
    prompt_path.write_text(text, encoding="utf-8")
    return prompt_path


CRITIC_SCHEMA = {
    "properties": {
        "blockers": {"type": "boolean"},
        "reason": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "summary": {"type": "string"},
    },
    "type": "object",
}


def _run_fake(prompt_path, cwd):
    return subprocess.run(
        [
            sys.executable,
            str(Path(fake_claude.__file__)),
            "--model",
            "sonnet",
            "--dangerously-skip-permissions",
            "-p",
            f"Read {prompt_path} and follow the instructions in it exactly. "
            "It is your complete brief for this task.",
        ],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


def test_the_fake_writes_a_gate_passing_critic_result_where_the_brief_says(tmp_path):
    """The script end to end, driven only by a brief on disk."""
    attempt = tmp_path / "runs" / "r1" / "card" / "validate_spec.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(
        tmp_path,
        "validate_spec",
        "spec_critic",
        "\n## spec_path\ndocs/superpowers/specs/x-00000001.md\n",
        CRITIC_SCHEMA,
        result_path,
    )

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 0, completed.stderr
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    assert payload["blockers"] is False
    assert payload["reason"] is None
    assert len(payload["summary"]) > 60


def test_the_fake_logs_its_phase_and_cwd_beside_the_run_directory(tmp_path):
    attempt = tmp_path / "runs" / "r1" / "card" / "validate_spec.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(
        tmp_path, "validate_spec", "spec_critic", "\n## spec_path\nx.md\n",
        CRITIC_SCHEMA, result_path,
    )
    workdir = tmp_path / "workdir"
    workdir.mkdir()

    completed = _run_fake(prompt_path, workdir)

    assert completed.returncode == 0, completed.stderr
    log = tmp_path / "runs" / "r1" / fake_claude.LOG_NAME
    entry = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
    assert entry["phase"] == "validate_spec"
    assert Path(entry["cwd"]).resolve() == workdir.resolve()
    assert entry["result_path"] == str(result_path)


def test_a_brief_without_a_result_contract_makes_the_fake_exit_non_zero(tmp_path):
    """No contract, no run: the process exits 1 and names the missing section."""
    prompt_path = tmp_path / "prompt.txt"
    prompt_path.write_text(
        "# Spec critic\n\n# phase: validate_spec\n# role: spec_critic\n\n## spec_path\nx.md\n",
        encoding="utf-8",
    )

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 1
    assert "Result contract" in completed.stderr


def test_a_feedback_block_after_the_contract_does_not_hide_the_contract(tmp_path):
    """A retry's `## feedback on the previous attempt` comes after the contract
    and does not hide it."""
    attempt = tmp_path / "runs" / "r1" / "card" / "validate_spec.2"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(
        tmp_path, "validate_spec", "spec_critic", "\n## spec_path\nx.md\n",
        CRITIC_SCHEMA, result_path,
    )
    prompt_path.write_text(
        prompt_path.read_text(encoding="utf-8")
        + "\n## feedback on the previous attempt\nthe result file was missing\n",
        encoding="utf-8",
    )

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 0, completed.stderr
    assert json.loads(result_path.read_text(encoding="utf-8"))["blockers"] is False


IMPLEMENT_SCHEMA = {
    "properties": {
        "blocked": {"type": "boolean"},
        "blocked_reason": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "resumed": {"type": "boolean"},
        "plan_hash": {"type": "string"},
        "report": {"type": "string"},
    },
    "type": "object",
}
"""The implement result's shape, written out: the fake is a standalone script
and learns a schema only from a brief."""

PLAN_RELATIVE = "docs/superpowers/plans/x-00000001.md"
BRIEF_HASH = "0badcafe"
"""Deliberately NOT the sha256 of the plan file the fixture writes. The
disagreement is what proves the fake reads the brief rather than hashing."""


def _implement_repo(tmp_path):
    """A real git repo with a committed plan file, as `implement` finds one."""
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(
        ["git", "init", "-b", "main", str(root)], check=True, capture_output=True
    )
    for key, value in (
        ("user.email", "tests@example.com"),
        ("user.name", "agent-manager tests"),
        ("commit.gpgsign", "false"),
    ):
        subprocess.run(
            ["git", "-C", str(root), "config", key, value],
            check=True,
            capture_output=True,
        )
    plan = root / PLAN_RELATIVE
    plan.parent.mkdir(parents=True)
    plan.write_text("# plan\n\nvalidated: yes\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "-m", "docs: the spec and the plan"],
        check=True,
        capture_output=True,
    )
    return root


def _implement_brief_text(digest=None, plan=PLAN_RELATIVE):
    """An `implement` brief, optionally without its `## plan_hash` section."""
    section = "" if digest is None else f"\n## plan_hash\n{digest}\n"
    return (
        "# Coder\n\nstanding instructions\n\n"
        "# phase: implement\n# role: coder\n"
        f"\n## plan_path\n{plan}\n"
        f"{section}"
    )


def _head_message(repo):
    return subprocess.run(
        ["git", "-C", str(repo), "show", "-s", "--format=%B", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def test_the_fake_coder_takes_its_trailer_hash_from_the_brief_not_the_plan_file(
    tmp_path,
):
    """The fake knows only what the brief says: it never hashes the plan."""
    repo = _implement_repo(tmp_path)
    on_disk = fake_claude.plan_hash_of(repo / PLAN_RELATIVE)
    assert on_disk != BRIEF_HASH, "the plan's own hash and the brief's must disagree"

    payload = fake_claude.build_result(
        "implement",
        fake_claude.payload_from_schema(IMPLEMENT_SCHEMA),
        _implement_brief_text(BRIEF_HASH),
        repo,
    )

    assert payload["plan_hash"] == BRIEF_HASH
    message = _head_message(repo)
    assert message.rstrip("\n").endswith(f"Plan-Hash: {BRIEF_HASH}")
    assert on_disk not in message


def test_an_implement_brief_with_no_plan_hash_section_stops_the_fake(tmp_path):
    """An implement brief without `## plan_hash` stops the fake, which names the
    section and the phase."""
    repo = _implement_repo(tmp_path)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.build_result(
            "implement",
            fake_claude.payload_from_schema(IMPLEMENT_SCHEMA),
            _implement_brief_text(),
            repo,
        )

    assert "plan_hash" in str(caught.value)
    assert "implement" in str(caught.value)


def test_a_padded_plan_hash_section_still_produces_a_single_line_trailer(tmp_path):
    """A section padded with blank lines still ends the commit message in one
    `Plan-Hash:` line, never a blank one."""
    repo = _implement_repo(tmp_path)
    text = _implement_brief_text(BRIEF_HASH).replace(
        f"\n## plan_hash\n{BRIEF_HASH}\n", f"\n## plan_hash\n\n{BRIEF_HASH}\n\n"
    )

    payload = fake_claude.build_result(
        "implement", fake_claude.payload_from_schema(IMPLEMENT_SCHEMA), text, repo
    )

    assert payload["plan_hash"] == BRIEF_HASH
    assert _head_message(repo).rstrip("\n").splitlines()[-1] == (
        f"Plan-Hash: {BRIEF_HASH}"
    )


def _head(repo):
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _porcelain(repo):
    return subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _implement(repo, plan=PLAN_RELATIVE):
    return fake_claude.build_result(
        "implement",
        fake_claude.payload_from_schema(IMPLEMENT_SCHEMA),
        _implement_brief_text(BRIEF_HASH, plan),
        repo,
    )


def test_a_stacked_subtask_with_its_own_plan_commits_its_own_implementation(tmp_path):
    """A milestone stacks a2 on a1's branch, so a2's worktree already
    holds a1's implementation file. The file's content names the brief's plan
    path, so a2's coder still has something to commit."""
    repo = _implement_repo(tmp_path)
    first = _implement(repo)
    after_first = _head(repo)

    second = _implement(repo, plan="docs/superpowers/plans/y-00000002.md")

    assert first["resumed"] is False
    assert second["resumed"] is False
    assert _head(repo) != after_first
    assert _head_message(repo).rstrip("\n").endswith(f"Plan-Hash: {BRIEF_HASH}")
    assert _porcelain(repo) == ""


def test_a_second_implement_on_the_same_plan_resumes_instead_of_failing(tmp_path):
    """A relaunched subtask's implementation is already committed. The fake reports `resumed` rather than dying on
    "nothing to commit", and it still takes its hash from the brief."""
    repo = _implement_repo(tmp_path)
    _implement(repo)
    committed = _head(repo)

    again = _implement(repo)

    assert again["resumed"] is True
    assert again["plan_hash"] == BRIEF_HASH
    assert _head(repo) == committed
    assert _porcelain(repo) == ""


REVIEW_SCHEMA = {
    "properties": {
        "findings": {"items": {"type": "string"}, "type": "array"},
        "unresolved_blockers": {"items": {"type": "string"}, "type": "array"},
        "fix_summary": {"type": "string"},
        "porcelain": {"type": "string"},
        "commit_count": {"type": "integer"},
        "tagged_count": {"type": "integer"},
        "plan_hash": {"type": "string"},
    },
    "type": "object",
}
"""The review result's shape, written out for the same reason as
`IMPLEMENT_SCHEMA`."""

REVIEW_BRANCH = "m3/task-b1-00000003"


def _review_worktree(tmp_path):
    """A linked worktree on `REVIEW_BRANCH` with one tagged commit, as review finds it.

    Linked, not the main checkout, because a subtask's agents run in
    `<repo>/.claude/worktrees/<branch>`, where `.git` is a file and not the
    directory the marker lives in.
    """
    repo = _implement_repo(tmp_path)
    worktree = tmp_path / "worktree"
    subprocess.run(
        ["git", "-C", str(repo), "worktree", "add", str(worktree), "-b", REVIEW_BRANCH],
        check=True,
        capture_output=True,
    )
    _implement(worktree)
    return repo, worktree


def _review(worktree, branch=REVIEW_BRANCH):
    text = (
        "# Reviewer\n\nstanding instructions\n\n"
        "# phase: review\n# role: reviewer\n"
        f"\n## branch\n{branch}\n"
        "\n## base_branch\nmain\n"
        f"\n## plan_path\n{PLAN_RELATIVE}\n"
        f"\n## plan_hash\n{BRIEF_HASH}\n"
    )
    return fake_claude.build_result(
        "review", fake_claude.payload_from_schema(REVIEW_SCHEMA), text, worktree
    )


def test_the_review_fail_marker_name_is_the_one_the_e2e_fixtures_write():
    """The marker name is pinned: a test and the script meet across a process
    boundary, like `LOG_NAME`."""
    assert fake_claude.REVIEW_FAIL_MARKER == "fake-claude-review-fail"


def test_without_a_marker_the_review_reports_a_clean_fully_tagged_branch(tmp_path):
    _, worktree = _review_worktree(tmp_path)

    payload = _review(worktree)

    assert payload["findings"] == []
    assert payload["unresolved_blockers"] == []
    assert payload["porcelain"] == ""
    assert payload["commit_count"] == payload["tagged_count"] == 1
    assert payload["commit_count"] > 0


def test_a_marker_naming_the_briefs_branch_makes_the_review_report_a_dirty_tree(tmp_path):
    """The trigger is the brief's `## branch` matched against a marker in the
    repo's git common dir. The failing result is schema-shaped (every field went
    through `override`) and reports a dirty tree in `porcelain`."""
    repo, worktree = _review_worktree(tmp_path)
    marker = repo / ".git" / fake_claude.REVIEW_FAIL_MARKER
    marker.write_text(f"m3/task-other-00000009\n{REVIEW_BRANCH}\n", encoding="utf-8")

    payload = _review(worktree)

    assert sorted(payload) == sorted(REVIEW_SCHEMA["properties"])
    assert payload["porcelain"] == fake_claude.REVIEW_FAIL_PORCELAIN
    assert "review-fail marker" in payload["porcelain"]
    assert payload["unresolved_blockers"]
    assert payload["porcelain"].strip()
    assert _porcelain(worktree) == ""
    assert _porcelain(repo) == ""


def test_a_marker_naming_only_other_branches_does_not_fail_this_review(tmp_path):
    """Whole-line equality, never a prefix test: a branch that merely starts with
    this one's name must not fail it."""
    repo, worktree = _review_worktree(tmp_path)
    (repo / ".git" / fake_claude.REVIEW_FAIL_MARKER).write_text(
        f"{REVIEW_BRANCH}-later\n", encoding="utf-8"
    )

    payload = _review(worktree)

    assert payload["porcelain"] == ""


def test_the_rendezvous_env_var_names_are_the_ones_the_e2e_fixtures_set():
    """The rendezvous names are pinned: a test and the script meet across a
    process boundary, like `LOG_NAME` and `REVIEW_FAIL_MARKER`."""
    assert fake_claude.RENDEZVOUS_DIR_ENV == "FAKE_CLAUDE_RENDEZVOUS_DIR"
    assert fake_claude.RENDEZVOUS_COUNT_ENV == "FAKE_CLAUDE_RENDEZVOUS_COUNT"
    assert fake_claude.RENDEZVOUS_TIMEOUT == 20


def test_a_rendezvous_marker_name_is_stable_per_cwd_and_filesystem_safe(tmp_path):
    first = tmp_path / "worktrees" / "m3" / "task-a1-00000001"
    second = tmp_path / "worktrees" / "m3" / "task-b1-00000002"

    name = fake_claude.rendezvous_marker_name(first)

    assert name == fake_claude.rendezvous_marker_name(first)
    assert name != fake_claude.rendezvous_marker_name(second)
    assert name.endswith(fake_claude.RENDEZVOUS_SUFFIX)
    stem = name[: -len(fake_claude.RENDEZVOUS_SUFFIX)]
    assert len(stem) == 16 and set(stem) <= set("0123456789abcdef")


def test_without_a_rendezvous_dir_implement_neither_waits_nor_writes_a_marker(
    tmp_path, monkeypatch
):
    """Unset means no rendezvous at all. The count is set to something
    unmeetable and the timeout is short, so any wait would raise."""
    monkeypatch.delenv(fake_claude.RENDEZVOUS_DIR_ENV, raising=False)
    monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, "99")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)
    repo = _implement_repo(tmp_path)
    before = sorted(path.name for path in tmp_path.iterdir())

    payload = _implement(repo)

    assert payload["resumed"] is False
    assert sorted(path.name for path in tmp_path.iterdir()) == before


def test_a_met_rendezvous_writes_a_marker_named_for_the_cwd_and_implements(
    tmp_path, monkeypatch
):
    """The dir does not exist yet, and the fake creates it."""
    folder = tmp_path / "rendezvous" / "created-by-the-fake"
    monkeypatch.setenv(fake_claude.RENDEZVOUS_DIR_ENV, str(folder))
    monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, "1")
    repo = _implement_repo(tmp_path)
    before = _head(repo)

    payload = _implement(repo)

    marker = folder / fake_claude.rendezvous_marker_name(repo)
    assert marker.is_file()
    assert marker.read_text(encoding="utf-8").strip() == str(repo)
    assert payload["resumed"] is False
    assert payload["plan_hash"] == BRIEF_HASH
    assert _head(repo) != before


def test_a_rendezvous_counts_markers_other_lanes_left(tmp_path, monkeypatch):
    """Count 2 with one peer marker already present: the second arrival passes
    straight through, which is how two lanes release each other."""
    folder = tmp_path / "rendezvous"
    folder.mkdir()
    (folder / ("0" * 16 + fake_claude.RENDEZVOUS_SUFFIX)).write_text(
        "peer\n", encoding="utf-8"
    )
    monkeypatch.setenv(fake_claude.RENDEZVOUS_DIR_ENV, str(folder))
    monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, "2")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 5.0)
    repo = _implement_repo(tmp_path)

    payload = _implement(repo)

    assert payload["resumed"] is False
    assert len(list(folder.glob(f"*{fake_claude.RENDEZVOUS_SUFFIX}"))) == 2


def test_an_unmet_rendezvous_fails_the_fake_before_it_commits(tmp_path, monkeypatch):
    folder = tmp_path / "rendezvous"
    monkeypatch.setenv(fake_claude.RENDEZVOUS_DIR_ENV, str(folder))
    monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, "2")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)
    repo = _implement_repo(tmp_path)
    before = _head(repo)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _implement(repo)

    message = str(caught.value)
    assert str(folder) in message
    assert "saw 1 of 2" in message
    assert _head(repo) == before


def test_the_same_cwd_arriving_twice_counts_once(tmp_path, monkeypatch):
    """A retried implement in one worktree must not satisfy a
    count of 2 on its own, or a single lane would fake an overlap."""
    folder = tmp_path / "rendezvous"
    monkeypatch.setenv(fake_claude.RENDEZVOUS_DIR_ENV, str(folder))
    monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, "2")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)
    repo = _implement_repo(tmp_path)

    for _ in range(2):
        with pytest.raises(fake_claude.FakeClaudeError):
            fake_claude.rendezvous(repo)

    assert len(list(folder.glob(f"*{fake_claude.RENDEZVOUS_SUFFIX}"))) == 1


@pytest.mark.parametrize("raw", [None, "", "two", "1.5", "0", "-1"])
def test_a_missing_or_bad_rendezvous_count_is_refused(tmp_path, monkeypatch, raw):
    """A count below 1 would pass silently, and a non-number
    would be a guess; both are refusals naming the env var."""
    monkeypatch.setenv(fake_claude.RENDEZVOUS_DIR_ENV, str(tmp_path / "rendezvous"))
    if raw is None:
        monkeypatch.delenv(fake_claude.RENDEZVOUS_COUNT_ENV, raising=False)
    else:
        monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, raw)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.rendezvous(tmp_path)

    assert fake_claude.RENDEZVOUS_COUNT_ENV in str(caught.value)


def test_a_rendezvous_failure_makes_the_fake_process_exit_1(tmp_path, monkeypatch):
    """The `__main__` mapping, end to end: the child inherits the env, refuses
    the count, writes no result."""
    monkeypatch.setenv(fake_claude.RENDEZVOUS_DIR_ENV, str(tmp_path / "rendezvous"))
    monkeypatch.setenv(fake_claude.RENDEZVOUS_COUNT_ENV, "two")
    attempt = tmp_path / "runs" / "r1" / "card" / "implement.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(
        tmp_path,
        "implement",
        "coder",
        f"\n## plan_path\n{PLAN_RELATIVE}\n\n## plan_hash\n{BRIEF_HASH}\n",
        IMPLEMENT_SCHEMA,
        result_path,
    )

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 1
    assert "FAKE_CLAUDE_RENDEZVOUS_COUNT" in completed.stderr
    assert not result_path.exists()


HOLD_CARD = "0123abcd-4567-89ef-0123-456789abcdef"
"""A card id shaped like brd's, so the fake's `short_id` accepts it."""

HOLD_SHORT = "0123abcd"
"""`HOLD_CARD`'s short id, written out."""


def _hold_result_path(tmp_path, phase="implement"):
    """`<run dir>/<card id>/<phase>.<n>/result.json`, the shape of an attempt's result path."""
    return tmp_path / "runs" / "r1" / HOLD_CARD / f"{phase}.1" / "result.json"


def _arm_hold(monkeypatch, tmp_path, phase=None):
    """Point the hold at `<tmp>/hold`; `phase=None` leaves the default phase."""
    folder = tmp_path / "hold"
    monkeypatch.setenv(fake_claude.HOLD_DIR_ENV, str(folder))
    if phase is None:
        monkeypatch.delenv(fake_claude.HOLD_PHASE_ENV, raising=False)
    else:
        monkeypatch.setenv(fake_claude.HOLD_PHASE_ENV, phase)
    return folder


def test_the_hold_names_are_pinned():
    """A test and the script meet across a process boundary, like the
    rendezvous names above."""
    assert fake_claude.HOLD_DIR_ENV == "FAKE_CLAUDE_HOLD_DIR"
    assert fake_claude.HOLD_PHASE_ENV == "FAKE_CLAUDE_HOLD_PHASE"
    assert fake_claude.HOLD_DEFAULT_PHASE == "implement"
    assert fake_claude.HOLD_SUFFIX == ".held"
    assert fake_claude.RELEASE_SUFFIX == ".release"


def test_the_fakes_short_id_is_the_first_eight_hex():
    """However the card id is spelled, its short id is its first eight hex digits, lower-cased."""
    for card in (HOLD_CARD, HOLD_CARD.upper(), HOLD_CARD.replace("-", "")):
        assert fake_claude.short_id(card) == HOLD_SHORT


def test_a_result_path_that_names_no_card_is_refused_by_the_hold(tmp_path, monkeypatch):
    _arm_hold(monkeypatch, tmp_path)
    result_path = tmp_path / "runs" / "r1" / "not-a-card" / "implement.1" / "result.json"

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.hold("implement", result_path)

    assert "not-a-card" in str(caught.value)


def test_without_a_hold_dir_nothing_is_held(tmp_path, monkeypatch):
    """Unset means no hold at all; a wait would raise at 0.2s."""
    monkeypatch.delenv(fake_claude.HOLD_DIR_ENV, raising=False)
    monkeypatch.setenv(fake_claude.HOLD_PHASE_ENV, "implement")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    fake_claude.hold("implement", _hold_result_path(tmp_path))

    assert not (tmp_path / "hold").exists()


def test_a_hold_for_another_phase_passes_straight_through(tmp_path, monkeypatch):
    folder = _arm_hold(monkeypatch, tmp_path, phase="plan")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    fake_claude.hold("implement", _hold_result_path(tmp_path))

    assert not folder.exists()


def test_an_unknown_hold_phase_is_refused_on_any_phase(tmp_path, monkeypatch):
    """A typo stops the fake rather than reading as "never hold"."""
    _arm_hold(monkeypatch, tmp_path, phase="implemnt")

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.hold("explore", _hold_result_path(tmp_path, "explore"))

    assert fake_claude.HOLD_PHASE_ENV in str(caught.value)
    assert "implemnt" in str(caught.value)


def test_a_released_hold_writes_its_pid_marker_and_returns(tmp_path, monkeypatch):
    """The marker holds this process's whole pid, and the
    atomic write leaves no temp file behind."""
    folder = _arm_hold(monkeypatch, tmp_path)
    folder.mkdir()
    (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    fake_claude.hold("implement", _hold_result_path(tmp_path))

    marker = folder / f"{HOLD_SHORT}.held"
    assert marker.read_text(encoding="utf-8").strip() == str(os.getpid())
    assert sorted(path.name for path in folder.iterdir()) == [
        f"{HOLD_SHORT}.held",
        f"{HOLD_SHORT}.release",
    ]


def test_a_hold_waits_until_its_release_appears(tmp_path, monkeypatch):
    """The `.held` marker is written before the wait, and the wait ends only
    when the release is written by someone else."""
    folder = _arm_hold(monkeypatch, tmp_path)
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 30.0)
    marker = folder / f"{HOLD_SHORT}.held"
    saw_marker = threading.Event()

    def release_once_held():
        if _appears(marker):
            saw_marker.set()
        (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")

    releaser = threading.Thread(target=release_once_held)
    releaser.start()
    try:
        fake_claude.hold("implement", _hold_result_path(tmp_path))
        released_on_return = (folder / f"{HOLD_SHORT}.release").exists()
    finally:
        releaser.join(timeout=30.0)

    assert saw_marker.is_set()
    assert released_on_return


def test_a_named_hold_phase_holds_that_phase(tmp_path, monkeypatch):
    folder = _arm_hold(monkeypatch, tmp_path, phase="plan")
    folder.mkdir()
    (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    fake_claude.hold("plan", _hold_result_path(tmp_path, "plan"))

    assert (folder / f"{HOLD_SHORT}.held").is_file()


def test_an_unreleased_hold_times_out_naming_the_release_file(tmp_path, monkeypatch):
    folder = _arm_hold(monkeypatch, tmp_path)
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.hold("implement", _hold_result_path(tmp_path))

    message = str(caught.value)
    assert "timed out" in message
    assert str(folder / f"{HOLD_SHORT}.release") in message
    assert (folder / f"{HOLD_SHORT}.held").is_file()


def test_the_fake_process_holds_before_it_implements(tmp_path, monkeypatch):
    """`main` wires the hold in: the child writes its marker, finds the
    release, then implements and writes its result."""
    folder = _arm_hold(monkeypatch, tmp_path)
    folder.mkdir()
    (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
    repo = _implement_repo(tmp_path)
    before = _head(repo)
    result_path = _hold_result_path(tmp_path)
    result_path.parent.mkdir(parents=True)
    prompt_path = _brief(
        tmp_path,
        "implement",
        "coder",
        f"\n## plan_path\n{PLAN_RELATIVE}\n\n## plan_hash\n{BRIEF_HASH}\n",
        IMPLEMENT_SCHEMA,
        result_path,
    )

    completed = _run_fake(prompt_path, repo)

    assert completed.returncode == 0, completed.stderr
    assert int((folder / f"{HOLD_SHORT}.held").read_text(encoding="utf-8")) > 0
    assert json.loads(result_path.read_text(encoding="utf-8"))["plan_hash"] == BRIEF_HASH
    assert _head(repo) != before


IMPLEMENT_BRANCH = "m3/task-a1-00000001"
OTHER_BRANCH = "m3/task-b1-00000002"


def _implement_on_branch(repo, branch=IMPLEMENT_BRANCH):
    """An implement brief that carries `## branch`."""
    text = _implement_brief_text(BRIEF_HASH) + f"\n## branch\n{branch}\n"
    return fake_claude.build_result(
        "implement", fake_claude.payload_from_schema(IMPLEMENT_SCHEMA), text, repo
    )


def _write_edits(repo, table):
    (repo / ".git" / fake_claude.IMPLEMENT_EDITS_MARKER).write_text(
        json.dumps(table), encoding="utf-8"
    )


def _show(repo, spec):
    return subprocess.run(
        ["git", "-C", str(repo), "show", spec],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def test_the_implement_edits_marker_name_is_pinned():
    """A test writes the marker the script reads: they meet across a process boundary."""
    assert fake_claude.IMPLEMENT_EDITS_MARKER == "fake-claude-implement-edits"


def test_the_marker_entry_for_the_briefs_branch_is_written_and_committed(tmp_path):
    repo = _implement_repo(tmp_path)
    _write_edits(
        repo,
        {
            IMPLEMENT_BRANCH: {"shared.txt": "story A\n", "pkg/nested.txt": "deep\n"},
            OTHER_BRANCH: {"shared.txt": "story B\n"},
        },
    )

    payload = _implement_on_branch(repo)

    assert payload["resumed"] is False
    assert _show(repo, "HEAD:shared.txt") == "story A\n"
    assert _show(repo, "HEAD:pkg/nested.txt") == "deep\n"
    assert _show(repo, f"HEAD:{fake_claude.IMPLEMENTATION_NAME}")
    assert _porcelain(repo) == ""


def test_a_marker_entry_for_another_branch_writes_nothing_extra(tmp_path):
    repo = _implement_repo(tmp_path)
    _write_edits(repo, {OTHER_BRANCH: {"shared.txt": "story B\n"}})

    payload = _implement_on_branch(repo)

    assert payload["resumed"] is False
    assert not (repo / "shared.txt").exists()
    assert _porcelain(repo) == ""


def test_a_marker_with_no_branch_section_in_the_brief_stops_the_fake(tmp_path):
    """The edits are keyed by the brief's `## branch`. A brief
    without it must fail loudly, never quietly skip the edits."""
    repo = _implement_repo(tmp_path)
    _write_edits(repo, {IMPLEMENT_BRANCH: {"shared.txt": "story A\n"}})
    before = _head(repo)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _implement(repo)

    assert "branch" in str(caught.value)
    assert _head(repo) == before
    assert _porcelain(repo) == ""


@pytest.mark.parametrize("relative", ["../outside.txt", "/tmp/absolute.txt", ""])
def test_a_marker_path_outside_the_worktree_is_refused_before_any_write(
    tmp_path, relative
):
    """A typo in a test must not write outside the worktree."""
    repo = _implement_repo(tmp_path)
    _write_edits(repo, {IMPLEMENT_BRANCH: {relative: "nope\n"}})
    before = _head(repo)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _implement_on_branch(repo)

    assert "not a path inside the worktree" in str(caught.value)
    assert _head(repo) == before
    assert _porcelain(repo) == ""
    assert not (tmp_path / "outside.txt").exists()


def test_a_marker_that_is_not_json_is_refused(tmp_path):
    repo = _implement_repo(tmp_path)
    (repo / ".git" / fake_claude.IMPLEMENT_EDITS_MARKER).write_text(
        "{not json", encoding="utf-8"
    )

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _implement_on_branch(repo)

    assert "not valid JSON" in str(caught.value)


@pytest.mark.parametrize("table", [[], "a string", 1])
def test_a_marker_that_is_not_an_object_of_branches_is_refused(tmp_path, table):
    repo = _implement_repo(tmp_path)
    _write_edits(repo, table)
    before = _head(repo)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _implement_on_branch(repo)

    assert "not a JSON object of branches" in str(caught.value)
    assert _head(repo) == before
    assert _porcelain(repo) == ""


@pytest.mark.parametrize(
    "entry", [["shared.txt"], "shared.txt", {"shared.txt": 1}, {"shared.txt": None}]
)
def test_a_marker_entry_that_is_not_path_to_content_strings_is_refused(
    tmp_path, entry
):
    repo = _implement_repo(tmp_path)
    _write_edits(repo, {IMPLEMENT_BRANCH: entry})
    before = _head(repo)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _implement_on_branch(repo)

    assert "is not an object of path -> content strings" in str(caught.value)
    assert _head(repo) == before
    assert _porcelain(repo) == ""
    assert not (repo / "shared.txt").exists()


def test_both_sides_of_a_hunk_are_kept_ours_then_theirs():
    text = "top\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> side\nbottom\n"

    assert fake_claude.keep_both_sides(text) == "top\nours\ntheirs\nbottom\n"


def test_a_diff3_base_section_is_dropped():
    text = (
        "<<<<<<< HEAD\nours\n||||||| merged common ancestors\nbase\n"
        "=======\ntheirs\n>>>>>>> side\n"
    )

    assert fake_claude.keep_both_sides(text) == "ours\ntheirs\n"


def test_every_hunk_in_a_file_is_rewritten():
    text = (
        "<<<<<<< HEAD\none\n=======\nuno\n>>>>>>> side\n"
        "middle\n"
        "<<<<<<< HEAD\ntwo\n=======\ndos\n>>>>>>> side\n"
    )

    assert fake_claude.keep_both_sides(text) == "one\nuno\nmiddle\ntwo\ndos\n"


def test_an_underline_outside_a_hunk_is_kept():
    """`=======` is a markdown/rst underline as often as a marker;
    it only counts inside a hunk."""
    text = "Title\n=======\n\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> side\n"

    assert fake_claude.keep_both_sides(text) == "Title\n=======\n\nours\ntheirs\n"


def test_crlf_lines_keep_their_endings():
    text = "<<<<<<< HEAD\r\nours\r\n=======\r\ntheirs\r\n>>>>>>> side\r\n"

    assert fake_claude.keep_both_sides(text) == "ours\r\ntheirs\r\n"


def test_a_file_with_no_hunk_is_unchanged():
    assert fake_claude.keep_both_sides("plain\ntext\n") == "plain\ntext\n"


def test_an_unclosed_hunk_is_refused_rather_than_truncated():
    """Half a rewrite would commit a file missing its tail."""
    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.keep_both_sides("<<<<<<< HEAD\nours\n=======\ntheirs\n")

    assert "never closed" in str(caught.value)


RESOLVE_SCHEMA = {
    "properties": {
        "resolved": {"type": "boolean"},
        "summary": {"type": "string"},
    },
    "type": "object",
}
"""The resolve result's shape, written out for the same reason as
`IMPLEMENT_SCHEMA`."""

SIDE_BRANCH = "m3/task-b1-00000002"
CONFLICT_FILES = '[\n  "shared.txt"\n]'
"""`["shared.txt"]` as a brief renders a JSON list: indented, over several lines."""


def _git_ok(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def _merge_head_exists(repo):
    return (
        subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", "MERGE_HEAD"],
            capture_output=True,
            text=True,
        ).returncode
        == 0
    )


def _conflicted_repo(tmp_path, style="merge"):
    """A real repo stopped mid-merge: `main` says `ours`, `SIDE_BRANCH` says `theirs`.

    The conflict style is set in the repo's own config, so a developer's global
    `merge.conflictStyle` cannot change which markers the test sees.
    """
    repo = _implement_repo(tmp_path)
    _git_ok(repo, "config", "merge.conflictStyle", style)
    (repo / "shared.txt").write_text("base\n", encoding="utf-8")
    _git_ok(repo, "add", "shared.txt")
    _git_ok(repo, "commit", "-m", "base line")
    _git_ok(repo, "checkout", "-b", SIDE_BRANCH)
    (repo / "shared.txt").write_text("theirs\n", encoding="utf-8")
    _git_ok(repo, "commit", "-am", "theirs")
    _git_ok(repo, "checkout", "main")
    (repo / "shared.txt").write_text("ours\n", encoding="utf-8")
    _git_ok(repo, "commit", "-am", "ours")
    merge = subprocess.run(
        ["git", "-C", str(repo), "merge", "--no-ff", "--no-edit", SIDE_BRANCH],
        capture_output=True,
        text=True,
    )
    assert merge.returncode != 0, merge.stdout
    assert _merge_head_exists(repo)
    return repo


def _resolve_brief_text(tip=SIDE_BRANCH, files=CONFLICT_FILES):
    """A `resolve` brief; `None` leaves out its `## merge_tip` or `## conflict_files`."""
    text = (
        "# Resolver\n\nstanding instructions\n\n"
        "# phase: resolve\n# role: resolver\n"
        "\n## branch\nm3-integrate\n"
        "\n## base_branch\nmain\n"
    )
    if tip is not None:
        text += f"\n## merge_tip\n{tip}\n"
    if files is not None:
        text += f"\n## conflict_files\n{files}\n"
    return text


def _resolve(repo, **brief):
    return fake_claude.build_result(
        "resolve",
        fake_claude.payload_from_schema(RESOLVE_SCHEMA),
        _resolve_brief_text(**brief),
        repo,
    )


def test_the_resolver_env_var_name_is_pinned():
    assert fake_claude.RESOLVER_ENV == "FAKE_CLAUDE_RESOLVER"
    assert fake_claude.RESOLVER_REFUSE == "refuse"


@pytest.mark.parametrize("style", ["merge", "diff3", "zdiff3"])
def test_the_resolver_keeps_both_sides_and_commits_a_finished_merge(
    tmp_path, monkeypatch, style
):
    monkeypatch.delenv(fake_claude.RESOLVER_ENV, raising=False)
    repo = _conflicted_repo(tmp_path, style)

    payload = _resolve(repo)

    assert payload == {"resolved": True, "summary": fake_claude.SUMMARY}
    assert (repo / "shared.txt").read_text(encoding="utf-8") == "ours\ntheirs\n"
    assert not _merge_head_exists(repo)
    assert _porcelain(repo) == ""
    parents = _git_ok(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()
    assert len(parents) == 3, "a merge commit lists itself and its two parents"
    shared = (repo / "shared.txt").read_text(encoding="utf-8")
    assert "<<<<<<< " not in shared
    assert ">>>>>>> " not in shared


def test_an_empty_resolver_env_value_means_resolve(tmp_path, monkeypatch):
    monkeypatch.setenv(fake_claude.RESOLVER_ENV, "")
    repo = _conflicted_repo(tmp_path)

    _resolve(repo)

    assert not _merge_head_exists(repo)


def test_a_refusing_resolver_claims_resolved_but_git_still_says_no(
    tmp_path, monkeypatch
):
    """`resolved` is advisory. Refuse mode lies, and git still holds the merge
    in progress."""
    monkeypatch.setenv(fake_claude.RESOLVER_ENV, fake_claude.RESOLVER_REFUSE)
    repo = _conflicted_repo(tmp_path)
    before = (repo / "shared.txt").read_bytes()
    head = _head(repo)

    payload = _resolve(repo)

    assert payload == {"resolved": True, "summary": fake_claude.REFUSE_SUMMARY}
    assert _merge_head_exists(repo)
    assert (repo / "shared.txt").read_bytes() == before
    assert b"<<<<<<< " in before
    assert _head(repo) == head


def test_an_unknown_resolver_env_value_fails_the_fake_and_touches_nothing(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(fake_claude.RESOLVER_ENV, "refused")
    repo = _conflicted_repo(tmp_path)
    before = (repo / "shared.txt").read_bytes()

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _resolve(repo)

    assert fake_claude.RESOLVER_ENV in str(caught.value)
    assert "refused" in str(caught.value)
    assert _merge_head_exists(repo)
    assert (repo / "shared.txt").read_bytes() == before


@pytest.mark.parametrize(
    "missing,brief",
    [("merge_tip", {"tip": None}), ("conflict_files", {"files": None})],
)
def test_a_resolve_brief_missing_a_section_fails_the_fake(
    tmp_path, monkeypatch, missing, brief
):
    monkeypatch.delenv(fake_claude.RESOLVER_ENV, raising=False)
    repo = _conflicted_repo(tmp_path)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _resolve(repo, **brief)

    assert missing in str(caught.value)
    assert _merge_head_exists(repo)


@pytest.mark.parametrize(
    "files", ["not json", '{"shared.txt": 1}', "[1]", '[""]', '"shared.txt"']
)
def test_a_malformed_conflict_files_section_fails_the_fake(
    tmp_path, monkeypatch, files
):
    monkeypatch.delenv(fake_claude.RESOLVER_ENV, raising=False)
    repo = _conflicted_repo(tmp_path)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _resolve(repo, files=files)

    assert "conflict_files" in str(caught.value)
    assert _merge_head_exists(repo)


def test_a_merge_tip_that_is_not_merge_head_fails_the_fake(tmp_path, monkeypatch):
    monkeypatch.delenv(fake_claude.RESOLVER_ENV, raising=False)
    repo = _conflicted_repo(tmp_path)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _resolve(repo, tip="main")

    assert "MERGE_HEAD" in str(caught.value)
    assert _merge_head_exists(repo)


def test_a_resolve_with_no_merge_in_progress_fails_the_fake(tmp_path, monkeypatch):
    monkeypatch.delenv(fake_claude.RESOLVER_ENV, raising=False)
    repo = _implement_repo(tmp_path)
    _git_ok(repo, "branch", SIDE_BRANCH)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _resolve(repo)

    assert "MERGE_HEAD" in str(caught.value)


def test_a_listed_conflict_file_that_is_not_there_fails_before_any_write(
    tmp_path, monkeypatch
):
    """Nothing is rewritten or committed if one path is wrong."""
    monkeypatch.delenv(fake_claude.RESOLVER_ENV, raising=False)
    repo = _conflicted_repo(tmp_path)
    before = (repo / "shared.txt").read_bytes()

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _resolve(repo, files='["shared.txt", "missing.txt"]')

    assert "missing.txt" in str(caught.value)
    assert (repo / "shared.txt").read_bytes() == before
    assert _merge_head_exists(repo)


def test_the_resolver_env_var_is_pinned_with_its_mode(monkeypatch):
    """A test sets the literal variable the script reads, and `refuse` selects refuse mode."""
    monkeypatch.setenv("FAKE_CLAUDE_RESOLVER", "refuse")

    assert fake_claude.resolver_mode() == "refuse"


def _critic_text(phase):
    """A critic brief, without its contract."""
    return (
        "# Critic\n\nstanding instructions\n\n"
        f"# phase: {phase}\n# role: critic\n"
        "\n## spec_path\ndocs/superpowers/specs/x-00000001.md\n"
    )


def _critic(phase, cwd):
    return fake_claude.build_result(
        phase, fake_claude.payload_from_schema(CRITIC_SCHEMA), _critic_text(phase), cwd
    )


def _arm_critic_blocks(tmp_path, monkeypatch, table):
    """Write the budget file and point the env var at it."""
    budget = tmp_path / "critic-blocks.json"
    budget.write_text(json.dumps(table), encoding="utf-8")
    monkeypatch.setenv(fake_claude.CRITIC_BLOCKS_ENV, str(budget))
    return budget


def test_the_critic_blocks_names_are_pinned():
    """A test and the script meet across a process boundary, like `RESOLVER_ENV`."""
    assert fake_claude.CRITIC_BLOCKS_ENV == "FAKE_CLAUDE_CRITIC_BLOCKS"
    assert fake_claude.CRITIC_BLOCK_REASON == (
        "fake-claude critic: the critic-blocks budget told this critic to block"
    )
    assert fake_claude.CRITIC_PHASES == ("validate_spec", "validate_plan")
    assert fake_claude.MAX_CRITIC_BLOCKS == 2


@pytest.mark.parametrize("value", [None, ""])
@pytest.mark.parametrize("phase", ["validate_spec", "validate_plan"])
def test_without_a_critic_blocks_budget_every_critic_passes(
    tmp_path, monkeypatch, phase, value
):
    """Unset or empty means no critic ever blocks."""
    if value is None:
        monkeypatch.delenv(fake_claude.CRITIC_BLOCKS_ENV, raising=False)
    else:
        monkeypatch.setenv(fake_claude.CRITIC_BLOCKS_ENV, value)

    payload = _critic(phase, tmp_path)

    assert payload == {"blockers": False, "reason": None, "summary": fake_claude.SUMMARY}


def test_a_budget_of_one_blocks_once_with_the_fixed_reason_then_passes(
    tmp_path, monkeypatch
):
    budget = _arm_critic_blocks(tmp_path, monkeypatch, {"validate_spec": 1})

    first = _critic("validate_spec", tmp_path)

    assert first == {
        "blockers": True,
        "reason": fake_claude.CRITIC_BLOCK_REASON,
        "summary": fake_claude.SUMMARY,
    }
    assert json.loads(budget.read_text(encoding="utf-8")) == {"validate_spec": 0}

    second = _critic("validate_spec", tmp_path)

    assert second["blockers"] is False
    assert second["reason"] is None


def test_a_budget_of_two_blocks_twice_then_passes(tmp_path, monkeypatch):
    budget = _arm_critic_blocks(tmp_path, monkeypatch, {"validate_plan": 2})

    verdicts = [_critic("validate_plan", tmp_path)["blockers"] for _ in range(3)]

    assert verdicts == [True, True, False]
    assert json.loads(budget.read_text(encoding="utf-8")) == {"validate_plan": 0}


def test_a_budget_for_one_critic_leaves_the_other_passing_and_the_file_untouched(
    tmp_path, monkeypatch
):
    budget = _arm_critic_blocks(tmp_path, monkeypatch, {"validate_plan": 1})
    before = budget.read_text(encoding="utf-8")

    payload = _critic("validate_spec", tmp_path)

    assert payload["blockers"] is False
    assert budget.read_text(encoding="utf-8") == before


@pytest.mark.parametrize(
    "raw",
    [
        "{not json",
        "[]",
        '"validate_spec"',
        '{"review": 1}',
        '{"validate_spec": 3}',
        '{"validate_spec": -1}',
        '{"validate_spec": "1"}',
        '{"validate_spec": true}',
        '{"validate_spec": 1.0}',
        '{"validate_spec": 1, "spec": 1}',
    ],
)
def test_a_malformed_critic_blocks_budget_stops_the_fake(tmp_path, monkeypatch, raw):
    """A typo in a test must never read as "no block"."""
    budget = tmp_path / "critic-blocks.json"
    budget.write_text(raw, encoding="utf-8")
    monkeypatch.setenv(fake_claude.CRITIC_BLOCKS_ENV, str(budget))

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _critic("validate_spec", tmp_path)

    assert fake_claude.CRITIC_BLOCKS_ENV in str(caught.value)
    assert budget.read_text(encoding="utf-8") == raw


def test_a_critic_blocks_env_naming_a_missing_file_stops_the_fake(tmp_path, monkeypatch):
    missing = tmp_path / "nowhere.json"
    monkeypatch.setenv(fake_claude.CRITIC_BLOCKS_ENV, str(missing))

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        _critic("validate_spec", tmp_path)

    assert fake_claude.CRITIC_BLOCKS_ENV in str(caught.value)
    assert str(missing) in str(caught.value)


def test_a_bad_critic_blocks_budget_makes_the_fake_process_exit_1(tmp_path, monkeypatch):
    """The `__main__` mapping, end to end: the child inherits the env, refuses
    the budget, writes no result."""
    budget = tmp_path / "critic-blocks.json"
    budget.write_text('{"validate_spec": 9}', encoding="utf-8")
    monkeypatch.setenv(fake_claude.CRITIC_BLOCKS_ENV, str(budget))
    attempt = tmp_path / "runs" / "r1" / "card" / "validate_spec.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(
        tmp_path, "validate_spec", "spec_critic", "\n## spec_path\nx.md\n",
        CRITIC_SCHEMA, result_path,
    )

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 1
    assert "FAKE_CLAUDE_CRITIC_BLOCKS" in completed.stderr
    assert not result_path.exists()


def test_a_blocking_critic_process_writes_the_blocked_result(tmp_path, monkeypatch):
    """The whole script, driven by a brief plus the env switch: the brief says
    nothing about blocking, the budget alone decides."""
    budget = _arm_critic_blocks(tmp_path, monkeypatch, {"validate_spec": 1})
    attempt = tmp_path / "runs" / "r1" / "card" / "validate_spec.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(
        tmp_path, "validate_spec", "spec_critic", "\n## spec_path\nx.md\n",
        CRITIC_SCHEMA, result_path,
    )

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 0, completed.stderr
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    assert payload["blockers"] is True
    assert payload["reason"] == fake_claude.CRITIC_BLOCK_REASON
    assert json.loads(budget.read_text(encoding="utf-8")) == {"validate_spec": 0}


BWRAP_INIT = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc",
    "--unshare-pid", "--die-with-parent", "--new-session", "claude",
]
"""`/proc/1/cmdline` as the fake sees it inside a bwrap PID namespace."""


def _never_read_init():
    raise AssertionError("/proc/1 must not be read for a list with no empty pattern")


def test_the_pkill_marker_name_is_pinned():
    """A test writes the marker the script reads: they meet across a process boundary."""
    assert fake_claude.PKILL_MARKER == "fake-claude-pkill"


def test_a_pkill_marker_is_a_json_list_of_patterns_the_empty_one_included():
    marker = Path("/repo/.git/fake-claude-pkill")

    assert fake_claude.parse_pkill_marker('["test -n x", ""]', marker) == ["test -n x", ""]
    assert fake_claude.parse_pkill_marker("[]", marker) == []


@pytest.mark.parametrize(
    "text",
    ["not json", '{"pattern": "x"}', '"x"', '["x", 1]', "[null]", '[["x"]]'],
    ids=["invalid-json", "object", "string", "int-element", "null-element", "list-element"],
)
def test_a_malformed_pkill_marker_is_refused_naming_its_path(text):
    marker = Path("/repo/.git/fake-claude-pkill")

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.parse_pkill_marker(text, marker)

    assert str(marker) in str(caught.value)


def test_the_pkill_runner_runs_each_pattern_in_order_and_records_its_exit():
    calls = []
    codes = iter([1, 0])

    def runner(argv):
        calls.append(argv)
        return next(codes)

    results = fake_claude.run_pkills(
        ["test -n am-a6-x", ""], runner=runner, read_init=lambda: BWRAP_INIT
    )

    assert calls == [["pkill", "-f", "test -n am-a6-x"], ["pkill", "-f", ""]]
    assert results == [
        {"pattern": "test -n am-a6-x", "returncode": 1},
        {"pattern": "", "returncode": 0},
    ]


def test_sigterm_is_ignored_while_the_pkills_run_and_restored_after():
    def handler(signum, frame):
        pass

    seen = []
    previous = signal.signal(signal.SIGTERM, handler)
    try:
        fake_claude.run_pkills(
            ["a", "b"],
            runner=lambda argv: seen.append(signal.getsignal(signal.SIGTERM)) or 1,
            read_init=_never_read_init,
        )
        after = signal.getsignal(signal.SIGTERM)
    finally:
        signal.signal(signal.SIGTERM, previous)

    assert seen == [signal.SIG_IGN, signal.SIG_IGN]
    assert after is handler


def test_sigterm_is_restored_even_when_a_pkill_raises():
    """`pkill` missing must not leave the fake deaf to SIGTERM."""

    def handler(signum, frame):
        pass

    def runner(argv):
        raise FileNotFoundError("pkill")

    previous = signal.signal(signal.SIGTERM, handler)
    try:
        with pytest.raises(FileNotFoundError):
            fake_claude.run_pkills(["a"], runner=runner, read_init=_never_read_init)
        after = signal.getsignal(signal.SIGTERM)
    finally:
        signal.signal(signal.SIGTERM, previous)

    assert after is handler


@pytest.mark.parametrize(
    "init",
    [
        ["/usr/lib/systemd/systemd", "--switched-root"],
        ["/sbin/init"],
        [],
        ["/usr/bin/python3", "bwrap"],
        ["/opt/bwrapper"],
    ],
    ids=["systemd", "init", "unreadable", "bwrap-not-first", "bwrap-prefix-only"],
)
def test_an_empty_pattern_outside_bwrap_is_refused_before_any_pkill_runs(init):
    """Un-isolated, `pkill -f ''` signals every process of this user: the guard
    must stop the whole list, the safe patterns before it included."""
    calls = []

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.run_pkills(
            ["a-safe-pattern", ""],
            runner=lambda argv: calls.append(argv) or 0,
            read_init=lambda: init,
        )

    assert calls == []
    assert "refusing `pkill -f ''` outside a bwrap PID namespace" in str(caught.value)


@pytest.mark.parametrize("first", ["bwrap", "/usr/bin/bwrap"])
def test_bwrap_is_judged_by_proc_1s_first_argument_basename(first):
    assert fake_claude.in_bwrap_namespace([first, "--bind", "/", "/"]) is True
    assert fake_claude.in_bwrap_namespace([]) is False


def test_an_unreadable_proc_1_reads_as_no_argv(tmp_path):
    """hidepid or no /proc means "not bwrap", never a crash."""
    assert fake_claude.init_argv(tmp_path / "no-such-cmdline") == []


def test_init_argv_splits_a_cmdline_file_on_nul(tmp_path):
    cmdline = tmp_path / "cmdline"
    cmdline.write_bytes(b"bwrap\0--bind\0/\0/\0")

    assert fake_claude.init_argv(cmdline) == ["bwrap", "--bind", "/", "/"]


def test_an_empty_marker_list_runs_nothing_and_reads_no_proc():
    calls = []

    results = fake_claude.run_pkills(
        [], runner=lambda argv: calls.append(argv) or 0, read_init=_never_read_init
    )

    assert results == []
    assert calls == []


def _implement_brief(tmp_path):
    """An implement brief whose result path names a card."""
    result_path = _hold_result_path(tmp_path)
    result_path.parent.mkdir(parents=True)
    prompt_path = _brief(
        tmp_path,
        "implement",
        "coder",
        f"\n## plan_path\n{PLAN_RELATIVE}\n\n## plan_hash\n{BRIEF_HASH}\n",
        IMPLEMENT_SCHEMA,
        result_path,
    )
    return prompt_path, result_path


def _p_argv(prompt_path):
    return ["-p", f"Read {prompt_path} and follow the instructions in it exactly."]


def _log_entries(tmp_path):
    log = tmp_path / "runs" / "r1" / fake_claude.LOG_NAME
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def test_without_a_pkill_marker_there_are_no_patterns(tmp_path):
    repo = _implement_repo(tmp_path)

    assert fake_claude.pkill_patterns(repo) is None


def test_a_cwd_outside_any_repo_has_no_pkill_patterns(tmp_path):
    """No repo, no common dir, so no marker: the implement's other failures
    (a bad rendezvous count) must still surface as themselves."""
    _implement_repo(tmp_path)
    elsewhere = tmp_path / "not-a-repo"
    elsewhere.mkdir()

    assert fake_claude.pkill_patterns(elsewhere) is None


def test_a_pkill_marker_in_the_git_common_dir_is_found_from_the_repo(tmp_path):
    repo = _implement_repo(tmp_path)
    (repo / ".git" / fake_claude.PKILL_MARKER).write_text(
        json.dumps(["test -n x", ""]), encoding="utf-8"
    )

    assert fake_claude.pkill_patterns(repo) == ["test -n x", ""]


def test_without_a_pkill_marker_an_implement_logs_no_pkill_key(tmp_path, monkeypatch):
    monkeypatch.delenv(fake_claude.HOLD_DIR_ENV, raising=False)
    monkeypatch.delenv(fake_claude.RENDEZVOUS_DIR_ENV, raising=False)
    repo = _implement_repo(tmp_path)
    prompt_path, result_path = _implement_brief(tmp_path)
    monkeypatch.chdir(repo)

    assert fake_claude.main(_p_argv(prompt_path)) == 0

    (entry,) = _log_entries(tmp_path)
    assert set(entry) == {"phase", "cwd", "result_path"}
    assert result_path.is_file()


def test_an_empty_pattern_outside_bwrap_stops_main_before_any_pkill_or_write(
    tmp_path, monkeypatch
):
    """The guard, wired into `main`. `run_pkill` is replaced first, so even a
    broken guard could not spawn a real `pkill -f ''` from this test."""
    monkeypatch.delenv(fake_claude.HOLD_DIR_ENV, raising=False)
    monkeypatch.delenv(fake_claude.RENDEZVOUS_DIR_ENV, raising=False)
    calls = []
    monkeypatch.setattr(fake_claude, "run_pkill", lambda argv: calls.append(argv) or 0)
    monkeypatch.setattr(fake_claude, "init_argv", lambda path=None: ["/sbin/init"])
    repo = _implement_repo(tmp_path)
    (repo / ".git" / fake_claude.PKILL_MARKER).write_text(
        json.dumps(["a-safe-pattern", ""]), encoding="utf-8"
    )
    before = _head(repo)
    prompt_path, result_path = _implement_brief(tmp_path)
    monkeypatch.chdir(repo)

    with pytest.raises(fake_claude.FakeClaudeError):
        fake_claude.main(_p_argv(prompt_path))

    assert calls == []
    assert not result_path.exists()
    assert _head(repo) == before


def test_a_malformed_pkill_marker_stops_main_before_anything_is_written(
    tmp_path, monkeypatch
):
    monkeypatch.delenv(fake_claude.HOLD_DIR_ENV, raising=False)
    monkeypatch.delenv(fake_claude.RENDEZVOUS_DIR_ENV, raising=False)
    calls = []
    monkeypatch.setattr(fake_claude, "run_pkill", lambda argv: calls.append(argv) or 0)
    repo = _implement_repo(tmp_path)
    marker = repo / ".git" / fake_claude.PKILL_MARKER
    marker.write_text('{"not": "a list"}', encoding="utf-8")
    before = _head(repo)
    prompt_path, result_path = _implement_brief(tmp_path)
    monkeypatch.chdir(repo)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.main(_p_argv(prompt_path))

    assert str(marker) in str(caught.value)
    assert calls == []
    assert not result_path.exists()
    assert _head(repo) == before


def test_the_fake_process_runs_the_pkill_marker_and_logs_each_result(tmp_path):
    """`main` wires the marker in: a pattern that matches nothing exits 1, is
    recorded, and the implement still writes its normal result."""
    repo = _implement_repo(tmp_path)
    pattern = f"fake-claude-matches-nothing-{uuid.uuid4().hex}"
    (repo / ".git" / fake_claude.PKILL_MARKER).write_text(
        json.dumps([pattern]), encoding="utf-8"
    )
    prompt_path, result_path = _implement_brief(tmp_path)

    completed = _run_fake(prompt_path, repo)

    assert completed.returncode == 0, completed.stderr
    (entry,) = _log_entries(tmp_path)
    assert entry["phase"] == "implement"
    assert entry["pkill"] == [{"pattern": pattern, "returncode": 1}]
    assert json.loads(result_path.read_text(encoding="utf-8"))["plan_hash"] == BRIEF_HASH


OTHER_CARD = "89abcdef-0123-4567-89ab-cdef01234567"
"""A second card id, so a pair naming `HOLD_CARD` can be shown not to hold it."""

OTHER_SHORT = "89abcdef"
"""`OTHER_CARD`'s short id, written out."""

PLAN_SCHEMA = {
    "properties": {
        "path": {"type": "string"},
        "self_reviewed": {"type": "boolean"},
        "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "type": "object",
}
"""The plan result's shape, written out."""


def _arm_targeted(monkeypatch, tmp_path, value):
    """Point a targeted hold at `<tmp>/hold` with `FAKE_CLAUDE_HOLD_AT=value`; the untargeted phase is unset."""
    folder = tmp_path / "hold"
    monkeypatch.setenv(fake_claude.HOLD_DIR_ENV, str(folder))
    monkeypatch.delenv(fake_claude.HOLD_PHASE_ENV, raising=False)
    monkeypatch.setenv(fake_claude.HOLD_AT_ENV, value)
    return folder


def test_appears_is_true_for_a_path_that_exists(tmp_path):
    present = tmp_path / "present"
    present.write_text("", encoding="utf-8")

    assert _appears(present) is True


def test_appears_is_false_when_the_path_never_appears(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "HANG_GUARD", 0.05)

    assert _appears(tmp_path / "never") is False


def test_appears_is_true_once_another_thread_writes_the_path(tmp_path):
    first_check = threading.Event()
    answers = []

    class Late(type(tmp_path)):
        def exists(self, *args, **kwargs):
            answer = super().exists(*args, **kwargs)
            answers.append(answer)
            first_check.set()
            return answer

    late = Late(tmp_path / "late")

    def write_after_the_first_check():
        if first_check.wait(HANG_GUARD):
            Path(late).write_text("", encoding="utf-8")

    writer = threading.Thread(target=write_after_the_first_check)
    writer.start()
    try:
        assert _appears(late) is True
    finally:
        writer.join(HANG_GUARD)
    assert answers[0] is False


@pytest.mark.parametrize("exists", [True, False])
def test_appears_leaves_no_watcher_running(tmp_path, monkeypatch, exists):
    monkeypatch.setattr(sys.modules[__name__], "HANG_GUARD", 0.05)
    path = tmp_path / "watched"
    if exists:
        path.write_text("", encoding="utf-8")
    before = set(threading.enumerate())

    _appears(path)

    assert set(threading.enumerate()) - before == set()


def _start_fake(prompt_path, cwd):
    return subprocess.Popen(
        [
            sys.executable,
            str(Path(fake_claude.__file__)),
            "--model",
            "sonnet",
            "--dangerously-skip-permissions",
            "-p",
            f"Read {prompt_path} and follow the instructions in it exactly. It is your complete brief for this task.",
        ],
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def test_the_targeted_hold_names_are_pinned():
    assert fake_claude.HOLD_AT_ENV == "FAKE_CLAUDE_HOLD_AT"
    assert fake_claude.HOLD_AT_TIMEOUT == 120.0


def test_a_targeted_hold_waits_only_for_its_pair(tmp_path, monkeypatch):
    """The child holds on its own card's plan, with its pid in `<short>.plan.held`, until `.release` is written; an
    explore of that card and a plan of another card pass straight through."""
    folder = _arm_targeted(monkeypatch, tmp_path, f"{HOLD_SHORT}:plan")
    result_path = _hold_result_path(tmp_path, "plan")
    result_path.parent.mkdir(parents=True)
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    prompt_path = _brief(tmp_path, "plan", "planner", f"\n## plan_path\n{PLAN_RELATIVE}\n", PLAN_SCHEMA, result_path)
    process = _start_fake(prompt_path, workdir)
    try:
        reached = _appears(folder / f"{HOLD_SHORT}.plan.held")
        held_pid = int((folder / f"{HOLD_SHORT}.plan.held").read_text(encoding="utf-8")) if reached else None
        time.sleep(0.3)
        still_waiting = process.poll() is None and not result_path.exists()
        (folder / f"{HOLD_SHORT}.plan.release").write_text("", encoding="utf-8")
        _, stderr = process.communicate(timeout=30)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()

    assert held_pid == process.pid
    assert still_waiting
    assert process.returncode == 0, stderr
    assert json.loads(result_path.read_text(encoding="utf-8"))["path"] == PLAN_RELATIVE

    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 0.2)
    fake_claude.hold("explore", _hold_result_path(tmp_path, "explore"))
    fake_claude.hold("plan", tmp_path / "runs" / "r1" / OTHER_CARD / "plan.1" / "result.json")

    assert sorted(path.name for path in folder.iterdir()) == [f"{HOLD_SHORT}.plan.held", f"{HOLD_SHORT}.plan.release"]


def test_two_targeted_holds_in_two_phases(tmp_path, monkeypatch):
    """`<a>:plan,<b>:implement` holds each card at its own phase; releasing one lets only that one go."""
    folder = _arm_targeted(monkeypatch, tmp_path, f"{HOLD_SHORT}:plan,{OTHER_SHORT}:implement")
    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 30.0)
    plan = threading.Thread(target=fake_claude.hold, args=("plan", _hold_result_path(tmp_path, "plan")))
    implement = threading.Thread(
        target=fake_claude.hold, args=("implement", tmp_path / "runs" / "r1" / OTHER_CARD / "implement.1" / "result.json")
    )
    plan.start()
    implement.start()
    try:
        both_held = _appears(folder / f"{HOLD_SHORT}.plan.held") and _appears(folder / f"{OTHER_SHORT}.implement.held")
        (folder / f"{HOLD_SHORT}.plan.release").write_text("", encoding="utf-8")
        plan.join(timeout=30)
        after_first = (plan.is_alive(), implement.is_alive())
        (folder / f"{OTHER_SHORT}.implement.release").write_text("", encoding="utf-8")
        implement.join(timeout=30)
    finally:
        for name in (f"{HOLD_SHORT}.plan.release", f"{OTHER_SHORT}.implement.release"):
            (folder / name).write_text("", encoding="utf-8")
        plan.join(timeout=30)
        implement.join(timeout=30)

    assert both_held
    assert after_first == (False, True)
    assert not implement.is_alive()


@pytest.mark.parametrize(
    "hold_at, hold_dir, hold_phase",
    [
        pytest.param("0123abcd-plan", True, None, id="a pair without a colon is refused"),
        pytest.param("0123ABCD:plan", True, None, id="an upper-case short id is refused"),
        pytest.param("0123abcd:planning", True, None, id="an unknown phase is refused"),
        pytest.param("0123abcd:plan, 89abcdef:implement", True, None, id="a space after the comma is refused"),
        pytest.param("0123abcd:plan", False, None, id="a targeted hold without a hold folder is refused"),
        pytest.param("0123abcd:plan", True, "plan", id="a targeted hold beside the untargeted phase is refused"),
    ],
)
def test_targeted_hold_refusals(tmp_path, monkeypatch, hold_at, hold_dir, hold_phase):
    monkeypatch.setenv(fake_claude.HOLD_AT_ENV, hold_at)
    if hold_dir:
        monkeypatch.setenv(fake_claude.HOLD_DIR_ENV, str(tmp_path / "hold"))
    else:
        monkeypatch.delenv(fake_claude.HOLD_DIR_ENV, raising=False)
    if hold_phase:
        monkeypatch.setenv(fake_claude.HOLD_PHASE_ENV, hold_phase)
    else:
        monkeypatch.delenv(fake_claude.HOLD_PHASE_ENV, raising=False)
    attempt = tmp_path / "runs" / "r1" / HOLD_CARD / "validate_spec.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(tmp_path, "validate_spec", "spec_critic", "\n## spec_path\nx.md\n", CRITIC_SCHEMA, result_path)

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 1
    assert fake_claude.HOLD_AT_ENV in completed.stderr
    assert repr(hold_at) in completed.stderr
    assert not result_path.exists()


def test_an_unreleased_targeted_hold_times_out_naming_the_pair(tmp_path, monkeypatch):
    folder = _arm_targeted(monkeypatch, tmp_path, f"{HOLD_SHORT}:plan")
    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 0.2)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.hold("plan", _hold_result_path(tmp_path, "plan"))

    release = folder / f"{HOLD_SHORT}.plan.release"
    assert str(caught.value) == f"hold at {HOLD_SHORT}:plan timed out after 0.2s: {release} was never written"


def test_a_targeted_hold_turns_the_untargeted_one_off(tmp_path, monkeypatch):
    """With `FAKE_CLAUDE_HOLD_AT` naming another pair, an implement launch, the untargeted hold's default phase, passes
    straight through and writes no `<short>.held`."""
    folder = _arm_targeted(monkeypatch, tmp_path, f"{OTHER_SHORT}:plan")
    folder.mkdir()
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)
    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 0.2)

    fake_claude.hold("implement", _hold_result_path(tmp_path))

    assert list(folder.iterdir()) == []


def test_the_untargeted_hold_is_unchanged(tmp_path, monkeypatch):
    """With `FAKE_CLAUDE_HOLD_AT` empty the old hold runs, under its old names `<short>.held` and `<short>.release`."""
    folder = _arm_hold(monkeypatch, tmp_path)
    monkeypatch.setenv(fake_claude.HOLD_AT_ENV, "")
    folder.mkdir()
    (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    fake_claude.hold("implement", _hold_result_path(tmp_path))

    assert sorted(path.name for path in folder.iterdir()) == [f"{HOLD_SHORT}.held", f"{HOLD_SHORT}.release"]
