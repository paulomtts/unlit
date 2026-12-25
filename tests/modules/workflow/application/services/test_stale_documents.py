"""Integration: the `plan_check` and `docs_commit` steps of the `task` workflow of a program wired over the real `git`,
in a repository at `REPO` and a task worktree `WT` built in the sandbox; the spec and plan phases stand in as the files
they write."""

from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

from tests.fakes.edges import REPO, SANDBOX, fake_edges, wired_app
from tests.fakes.scripted_agent import ScriptedAgent
from tests.modules.workflow.application.wired import Wired, declared_parts
from unlit.modules.workflow.application.logic.plan_check import VALIDATED_MARKER
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.phases import Workflow

WT = SANDBOX / "task-worktree"
SHORT = "5a1ed0c5"
STEM = f"task-commit-the-deletions-{SHORT}"
SPEC = f"docs/superpowers/specs/{STEM}.md"
PLAN = f"docs/superpowers/plans/{STEM}.md"
OLD_SPEC = f"docs/superpowers/specs/old-{SHORT}.md"
CARD = SimpleNamespace(title="Commit the deletions of stale documents", description="the card text as it reads now")
STALE_PLAN = f"# plan\n\nthe old steps.\n{VALIDATED_MARKER}\n<!-- task-pipeline: card-text 00000000 -->\n"
OLD_SPEC_BODY = "# spec\n\nthe old design.\n"
NEW_SPEC = "# spec\n\nthe new design.\n"
NEW_PLAN = f"# plan\n\nthe new steps.\n{VALIDATED_MARKER}\n"


def committed(git: GitPort, folder: Path, files: Mapping[str, str], message: str) -> str:
    """Write `files` under `folder` (each relative path to its text, parents made), commit them there under `message`,
    and return the new `HEAD`."""
    for name, body in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    git.run(["-C", str(folder), "add", "--", *files])
    git.run(["-C", str(folder), "commit", "-q", "-m", message])
    return git.run(["-C", str(folder), "rev-parse", "HEAD"]).strip()


def built(edits: Mapping[str, object] | None = None) -> tuple[Workflow, GitPort]:
    """The `task` workflow, composed from the flow `edits` when given, of a program wired over the real git, and that
    git, once a repository on `main` with one commit holding `README.md` is at `REPO`, with a repository-local identity,
    and `WT` is added on a new branch `task` off `main`."""
    fakes = fake_edges(real_git=True)
    app = wired_app(fakes)
    git = fakes.git
    REPO.mkdir(parents=True)
    git.run(["init", "-q", "-b", "main", str(REPO)])
    for key, value in (("user.email", "tests@example.com"), ("user.name", "unlit tests"), ("commit.gpgsign", "false")):
        git.run(["-C", str(REPO), "config", key, value])
    committed(git, REPO, {"README.md": "base\n"}, "base")
    git.run(["-C", str(REPO), "worktree", "add", "-q", str(WT), "-b", "task", "main"])
    return declared_parts(Wired(app.workflow, app, fakes, ScriptedAgent())).service.task(edits=edits), git


def walked(task: Workflow) -> tuple[dict[str, object], dict[str, object]]:
    """What `plan_check` answers on a fresh walk of the card in `WT`, and what `docs_commit` answers, given that answer
    as `plan_check`, after the spec and plan phases wrote `NEW_SPEC` at `SPEC` and `NEW_PLAN` at `PLAN`."""
    found = task.phase("plan_check").run(card=SHORT, worktree=str(WT), card_details=CARD)
    for name, body in ((SPEC, NEW_SPEC), (PLAN, NEW_PLAN)):
        (WT / name).parent.mkdir(parents=True, exist_ok=True)
        (WT / name).write_text(body, encoding="utf-8")
    answer = task.phase("docs_commit").run(
        card_details=CARD, spec_path=SPEC, plan_path=PLAN, worktree=str(WT), base_branch="main", plan_check=found,
    )
    return found, answer


def head_tree(git: GitPort) -> list[str]:
    """Every file path of the tree at `HEAD` of `WT`, in git's order."""
    return git.run(["-C", str(WT), "ls-tree", "-r", "--name-only", "HEAD"]).splitlines()


def test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review():
    task, git = built()
    base = git.run(["-C", str(REPO), "rev-parse", "main"]).strip()
    earlier = committed(git, WT, {PLAN: STALE_PLAN, OLD_SPEC: OLD_SPEC_BODY}, "earlier attempt\n\nPlan-Hash: 0123abcd")

    found, answer = walked(task)

    preserved = str(answer["preserved_ref"])
    assert found["discarded"] == [PLAN, OLD_SPEC]
    assert preserved.startswith("refs/unlit/stale/task/")
    assert git.run(["-C", str(WT), "rev-parse", preserved]).strip() == earlier
    assert git.run(["-C", str(WT), "status", "--porcelain"]) == ""
    assert git.run(["-C", str(WT), "rev-parse", "HEAD^"]).strip() == base
    assert head_tree(git) == ["README.md", PLAN, SPEC]
    assert git.run(["-C", str(WT), "show", f"HEAD:{PLAN}"]) == NEW_PLAN


def test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit():
    task, git = built()
    base = git.run(["-C", str(REPO), "rev-parse", "main"]).strip()
    earlier = committed(git, WT, {OLD_SPEC: OLD_SPEC_BODY, "work.txt": "work\n"}, "earlier attempt")

    found, answer = walked(task)

    assert found["discarded"] == [OLD_SPEC]
    assert "preserved_ref" not in answer
    assert answer["backfilled"] == [earlier]
    assert git.run(["-C", str(WT), "for-each-ref", "refs/unlit/stale/"]) == ""
    assert git.run(["-C", str(WT), "status", "--porcelain"]) == ""
    assert git.run(["-C", str(WT), "rev-list", "--count", f"{base}..HEAD"]).strip() == "2"
    assert head_tree(git) == ["README.md", PLAN, SPEC, "work.txt"]
    assert f"Plan-Hash: {answer['plan_hash']}" in git.run(["-C", str(WT), "log", "-1", "--format=%B"]).splitlines()


def test_a_deletion_an_earlier_plan_check_made_is_committed_after_a_second_plan_check():
    task, git = built()
    committed(git, WT, {OLD_SPEC: OLD_SPEC_BODY, "work.txt": "work\n"}, "earlier attempt")
    first = task.phase("plan_check").run(card=SHORT, worktree=str(WT), card_details=CARD)
    again = task.phase("plan_check").run(card=SHORT, worktree=str(WT), card_details=CARD)
    for name, body in ((SPEC, NEW_SPEC), (PLAN, NEW_PLAN)):
        (WT / name).parent.mkdir(parents=True, exist_ok=True)
        (WT / name).write_text(body, encoding="utf-8")

    task.phase("docs_commit").run(
        card=SHORT, card_details=CARD, spec_path=SPEC, plan_path=PLAN, worktree=str(WT), base_branch="main",
        plan_check=again,
    )

    assert (first["discarded"], again["discarded"]) == ([OLD_SPEC], [])
    assert git.run(["-C", str(WT), "status", "--porcelain"]) == ""
    assert head_tree(git) == ["README.md", PLAN, SPEC, "work.txt"]


def test_a_flow_without_a_spec_commits_the_deletions_with_the_plan():
    task, git = built({"remove": ["spec"]})
    committed(git, WT, {OLD_SPEC: OLD_SPEC_BODY, "work.txt": "work\n"}, "earlier attempt")
    found = task.phase("plan_check").run(card=SHORT, worktree=str(WT), card_details=CARD)
    (WT / PLAN).parent.mkdir(parents=True, exist_ok=True)
    (WT / PLAN).write_text(NEW_PLAN, encoding="utf-8")

    task.phase("docs_commit").run(
        card_details=CARD, plan_path=PLAN, worktree=str(WT), base_branch="main", plan_check=found,
    )

    assert found["discarded"] == [OLD_SPEC]
    assert git.run(["-C", str(WT), "status", "--porcelain"]) == ""
    assert head_tree(git) == ["README.md", PLAN, "work.txt"]
    assert git.run(["-C", str(WT), "log", "-1", "--format=%s"]).strip() == f"docs: add plan for {CARD.title}"
