"""A repository states its flow in `unlit.toml`: a card run walks the steps the flow names, with the repository's own
prompts and commands, loops back where a blocking step says no, puts advice in the done comment, says so when it has no
verification, keeps the flow and the prompts it started with across a resume, and refuses a prompt that names no file
or a flow the profile does not hold before any git call. With no `[workflow]` table it walks the fourteen phases."""

import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"
"""The scripted stand-in for `claude`, copied verbatim beside the flow stand-in."""

FLOW_STAND_IN = Path(__file__).with_name("fake_flow_agent.py")
"""The flow stand-in, installed as `claude`."""

PREFIX = "t"

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
"""The digest of the built-in `task` workflow."""

FOURTEEN = [
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done",
]
"""The phases of a card run over a repository with no `[workflow]` table."""

SECURITY_PROMPT = "You are the security reviewer of this repository; read the diff and say whether it is safe.\n"
"""The text of `.unlit/prompts/security.md`."""

OWNERS_FLOW = (
    'version = 1\n\n[workflow.task]\nsteps = ["explore", "implement", "security_review"]\n\n'
    '[workflow.task.step.security_review]\nprompt = "{prompt}"\nblocks = true\non_fail = "implement"\n'
)
"""Section 1's flow, the security step's prompt left to fill."""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Trial:
    app: App
    repo: Path
    card: str
    gate: Path

    def invoke(self, *args: str) -> tuple[int, dict]:
        result = CliRunner().invoke(self.app.cli, list(args), obj=self.app)
        return result.exit_code, json.loads(result.stdout)

    def seed(self, profile: str, files: dict[str, str] | None = None) -> None:
        """Write `unlit.toml` and each `{path: text}` into the repository and commit them on `main`."""
        (self.repo / "unlit.toml").write_text(profile, encoding="utf-8")
        for relative, text in (files or {}).items():
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "seed the profile")

    def run_args(self, *extra: str, verify: bool = True) -> list[str]:
        suite = ["--verify", f"test -f {shlex.quote(str(self.gate))}"] if verify else []
        return [
            "run", "--card", self.card, "--branch-prefix", PREFIX, "--base-branch", "main", "--isolation", "none",
            *suite, "--repo-dir", str(self.repo), *extra,
        ]

    def run_card(self, *extra: str, verify: bool = True) -> tuple[int, dict]:
        return self.invoke(*self.run_args(*extra, verify=verify))

    def resume(self, run_id: str) -> tuple[int, dict]:
        return self.invoke("resume", run_id, "--repo-dir", str(self.repo))

    def status(self, run_id: str) -> list[str]:
        """The card's phase names, as `unlit status` shows them."""
        data = self.invoke("status", run_id, "--repo-dir", str(self.repo))[1]["data"]
        return [phase["name"] for story in data["stories"] for each in story["subtasks"] for phase in each["phases"]]

    def folder(self, run_id: str) -> Path:
        return self.app.settings.data_dir / "runs" / run_id / self.card

    def attempts(self, run_id: str) -> set[str]:
        return {entry.name for entry in self.folder(run_id).iterdir() if entry.is_dir()}

    def brief(self, run_id: str, attempt: str) -> str:
        return (self.folder(run_id) / attempt / "prompt.txt").read_text(encoding="utf-8")

    def comments(self) -> list[str]:
        return [each["body"] for each in self.invoke("show", self.card)[1]["data"]["comments"]]

    def refs(self) -> str:
        return git(self.repo, "for-each-ref", "--format=%(refname) %(objectname)")

    def run_rows(self) -> list[tuple[str, str]]:
        database = self.app.settings.data_dir / "runs.db"
        if not database.exists():
            return []
        with sqlite3.connect(database) as db:
            return db.execute("SELECT id, config FROM runs").fetchall()

    def config(self, run_id: str) -> dict:
        return json.loads(dict(self.run_rows())[run_id])

    def checkpoints(self, run_id: str, workflow: str) -> list[str]:
        with sqlite3.connect(self.app.settings.data_dir / "runs.db") as db:
            rows = db.execute("SELECT digest FROM checkpoints WHERE run_id = ? AND workflow = ?", (run_id, workflow))
            return [digest for (digest,) in rows.fetchall()]

    def answers(self, table: dict[str, list[dict[str, object]]]) -> None:
        (self.repo / ".git" / "fake-flow-answers").write_text(json.dumps(table), encoding="utf-8")

    def fail_review(self, branch: str) -> None:
        (self.repo / ".git" / "fake-claude-review-fail").write_text(branch + "\n", encoding="utf-8")

    def pass_review(self) -> None:
        (self.repo / ".git" / "fake-claude-review-fail").unlink()


@pytest.fixture
def trial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Trial:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    claude = bin_dir / "claude"
    claude.write_text(f"#!{sys.executable}\n" + FLOW_STAND_IN.read_text(encoding="utf-8"), encoding="utf-8")
    claude.chmod(0o755)
    shutil.copyfile(STAND_IN, bin_dir / "fake_claude.py")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    monkeypatch.chdir(repo)
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    trial = Trial(app, repo, "", tmp_path / "gate-ok")
    milestone = trial.invoke("add", "--title", "Milestone")[1]["data"]["id"]
    story = trial.invoke("add", "--title", "Story", "--parent", milestone)[1]["data"]["id"]
    trial.card = trial.invoke("add", "--title", "A", "--parent", story)[1]["data"]["id"]
    trial.gate.touch()
    return trial


def done(code: int, envelope: dict) -> str:
    """The run id of a card run that is done; an `AssertionError` naming the envelope when it is not."""
    assert (code, envelope.get("data", {}).get("status")) == (0, "done"), envelope
    return envelope["data"]["run_id"]


def escalated_at(code: int, envelope: dict, phase: str) -> str:
    """The run id of a card run escalated at `phase`; an `AssertionError` naming the envelope when it is not."""
    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", phase), envelope
    return envelope["data"]["run_id"]


def owners_flow(trial: Trial, prompt: str = ".unlit/prompts/security.md") -> None:
    """Seed section 1's flow, its security step's prompt `prompt`, with `.unlit/prompts/security.md` committed."""
    trial.seed(OWNERS_FLOW.format(prompt=prompt), {".unlit/prompts/security.md": SECURITY_PROMPT})


def branch_of(trial: Trial) -> str:
    """The branch a card run of the bench's card works on."""
    return f"{PREFIX}/task-a-{trial.card[:8]}"


def test_the_owners_flow_runs_to_done(trial: Trial) -> None:
    owners_flow(trial)
    trial.answers({"security_review": [{"ok": True, "feedback": "consider a timeout"}]})

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    assert trial.status(run_id) == [
        "worktree", "explore", "mark_in_progress", "implement", "security_review", "verify", "mark_done",
    ]
    brief = trial.brief(run_id, "security_review.1")
    assert (brief.startswith(SECURITY_PROMPT), "\n## Engine notes\n" in brief) == (True, True), brief
    assert "advice (security_review): consider a timeout" in trial.comments()[-1]
    assert git(Path(envelope["data"]["worktree"]), "status", "--porcelain") == ""


def test_a_repository_with_no_workflow_table_runs_the_fourteen_phases(trial: Trial) -> None:
    trial.seed("version = 1\n")

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    assert trial.status(run_id) == FOURTEEN
    assert trial.invoke("workflow", "show", "--path", str(trial.repo))[1]["data"]["digest"] == TASK_DIGEST
    assert trial.checkpoints(run_id, "task") and set(trial.checkpoints(run_id, "task")) == {TASK_DIGEST}
    assert "task_edits" not in trial.config(run_id)


FEEDBACK = "the diff logs the token; log only its last four characters"
"""What a blocking own step asks the coder to change."""


def test_a_blocking_step_sends_the_coder_back(trial: Trial) -> None:
    owners_flow(trial)
    trial.answers({"security_review": [{"ok": False, "feedback": FEEDBACK}]})

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    attempts = trial.attempts(run_id)
    assert {"implement.1", "implement.2", "security_review.1", "security_review.2"} <= attempts, attempts
    assert ("implement.3" in attempts, "security_review.3" in attempts) == (False, False), attempts
    assert (FEEDBACK in trial.brief(run_id, "implement.1"), FEEDBACK in trial.brief(run_id, "implement.2")) == (
        False, True,
    )


def test_a_blocking_step_that_keeps_saying_no_escalates_with_its_feedback(trial: Trial) -> None:
    owners_flow(trial)
    trial.answers({"security_review": [{"ok": False, "feedback": FEEDBACK}, {"ok": False, "feedback": FEEDBACK}]})

    code, envelope = trial.run_card()

    escalated_at(code, envelope, "security_review")
    assert FEEDBACK in envelope["data"]["detail"], envelope


QUICK_FLOW = 'version = 1\n\n[workflow.quick]\nremove = ["spec", "validate_spec", "plan", "validate_plan"]\n'
"""A profile whose one flow, `quick`, leaves out the documents."""

QUICK = ["worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done"]
"""The phases of a card run of the flow `quick`."""


def test_the_quick_flow_is_chosen_by_the_flag(trial: Trial) -> None:
    trial.seed(QUICK_FLOW)

    code, envelope = trial.run_card("--workflow", "quick")

    run_id = done(code, envelope)
    assert trial.status(run_id) == QUICK
    brief = trial.brief(run_id, "implement.1")
    assert ("\n## card\n" in brief, "\n## plan_path\n" in brief) == (True, False), brief
    assert trial.config(run_id)["task_edits"]["name"] == "quick"


def test_a_resumed_quick_flow_run_keeps_its_flow(trial: Trial) -> None:
    trial.seed(QUICK_FLOW)
    trial.fail_review(branch_of(trial))
    code, envelope = trial.run_card("--workflow", "quick")
    run_id = escalated_at(code, envelope, "review")
    assert f"next: `unlit resume {run_id}`" in trial.comments()[-1]
    trial.pass_review()

    code, envelope = trial.resume(run_id)

    assert done(code, envelope) == run_id
    assert trial.status(run_id) == QUICK
    assert {"review.1", "review.2"} <= trial.attempts(run_id)
    assert trial.config(run_id)["task_edits"]["name"] == "quick"


ORDERED_FLOW = (
    'version = 1\n\n[workflow.task.step.zed]\nafter = "implement"\nrun = ["true"]\n\n'
    '[workflow.task.step.alpha]\nafter = "implement"\nrun = ["true"]\n\n'
    '[workflow.task.step.lint]\nafter = "alpha"\nrun = ["true"]\n\n'
    '[workflow.task.step.build]\nafter = "lint"\nrun = ["true"]\n'
)
"""A flow whose own steps are written out of their names' order: two on one anchor, and a chain whose later step sorts
first."""

ORDERED = [
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "zed", "alpha", "lint", "build", "review", "verify", "mark_done",
]
"""The phases of a card run of `ORDERED_FLOW`, its own steps in the file's order."""


def test_a_resumed_run_keeps_the_order_of_its_own_steps(trial: Trial) -> None:
    trial.seed(ORDERED_FLOW)
    trial.fail_review(branch_of(trial))
    code, envelope = trial.run_card()
    run_id = escalated_at(code, envelope, "review")
    assert trial.status(run_id) == ORDERED[: ORDERED.index("review") + 1]
    trial.pass_review()

    code, envelope = trial.resume(run_id)

    assert done(code, envelope) == run_id
    assert trial.status(run_id) == ORDERED
    assert len(set(trial.checkpoints(run_id, "task"))) == 1


BUILD_FAILED = "build: the first build always fails"
"""The line `build.py` prints when it fails."""

BUILD_SCRIPT = (
    "import pathlib\n"
    "import sys\n"
    "marker = pathlib.Path(sys.argv[1])\n"
    "if not marker.exists():\n"
    "    marker.touch()\n"
    f"    print({BUILD_FAILED!r})\n"
    "    sys.exit(1)\n"
    "print('build ok')\n"
)
"""A build that fails the first time it runs and passes every time after: its argument is the file it leaves behind."""


def test_a_command_step_fails_once_and_loops_back(trial: Trial, tmp_path: Path) -> None:
    command = f"{sys.executable} build.py {tmp_path / 'built-once'}"
    trial.seed(
        'version = 1\n\n[workflow.task.step.build]\nafter = "implement"\n'
        f'run = [{json.dumps(command)}]\non_fail = "implement"\n',
        {"build.py": BUILD_SCRIPT},
    )

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    phases = trial.status(run_id)
    assert phases[phases.index("implement") + 1] == "build", phases
    attempts = trial.attempts(run_id)
    assert {"implement.1", "implement.2", "build.1", "build.2"} <= attempts, attempts
    assert BUILD_FAILED in (trial.folder(run_id) / "build.1" / "stdout.log").read_text(encoding="utf-8")
    assert (BUILD_FAILED in trial.brief(run_id, "implement.1"), BUILD_FAILED in trial.brief(run_id, "implement.2")) == (
        False, True,
    )


def test_a_spec_without_a_plan_lands_on_the_branch(trial: Trial) -> None:
    trial.seed('version = 1\n\n[workflow.task]\nsteps = ["explore", "spec", "implement", "review"]\n')

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    assert trial.status(run_id) == [
        "worktree", "explore", "mark_in_progress", "spec", "docs_commit", "implement", "review", "verify", "mark_done",
    ]
    messages = [
        git(trial.repo, "show", "-s", "--format=%B", commit)
        for commit in git(trial.repo, "rev-list", f"main..{envelope['data']['branch']}").split()
    ]
    specs = [message for message in messages if message.startswith("docs: add spec for ")]
    assert len(specs) == 1, messages
    hashes = {line for message in messages for line in message.splitlines() if line.startswith("Plan-Hash: ")}
    assert len(hashes) == 1 and all(next(iter(hashes)) in message.splitlines() for message in messages), messages
    assert git(Path(envelope["data"]["worktree"]), "status", "--porcelain") == ""


def test_advice_reaches_the_card(trial: Trial) -> None:
    trial.seed(
        'version = 1\n\n[workflow.task.step.changelog]\nafter = "review"\nprompt = ".unlit/prompts/changelog.md"\n'
        "blocks = false\n",
        {".unlit/prompts/changelog.md": "Say whether CHANGELOG.md names this change.\n"},
    )
    trial.answers({"changelog": [{"ok": False, "feedback": "add a line to CHANGELOG.md"}]})

    code, envelope = trial.run_card()

    done(code, envelope)
    assert "advice (changelog): add a line to CHANGELOG.md" in trial.comments()[-1]


def test_a_flow_without_verify_says_so(trial: Trial) -> None:
    trial.seed("version = 1\n\n[workflow.task]\nverify = false\n")

    code, envelope = trial.run_card(verify=False)

    run_id = done(code, envelope)
    assert "verify" not in trial.status(run_id)
    warning = f"no verification: this flow has no verify step, so no suite ran on {envelope['data']['branch']}"
    assert warning in envelope["data"]["warnings"], envelope
    assert "verified: nothing (this flow has no verify step)" in trial.comments()[-1]


FIRST_REVIEW = "Review this card's branch: first edition of the repository's review prompt.\n"
"""The review prompt the run starts with."""

SECOND_REVIEW = "Review this card's branch: second edition, written after the run started.\n"
"""The review prompt written into the checkout after the run escalated."""


def test_a_prompt_edited_after_the_run_started_does_not_change_its_resume(trial: Trial) -> None:
    trial.seed(
        'version = 1\n\n[workflow.task.step.review]\nprompt = ".unlit/prompts/review.md"\n',
        {".unlit/prompts/review.md": FIRST_REVIEW},
    )
    trial.fail_review(branch_of(trial))
    code, envelope = trial.run_card()
    run_id = escalated_at(code, envelope, "review")
    before = trial.attempts(run_id)
    trial.pass_review()
    (trial.repo / ".unlit" / "prompts" / "review.md").write_text(SECOND_REVIEW, encoding="utf-8")

    code, envelope = trial.resume(run_id)

    assert done(code, envelope) == run_id
    made = sorted(name for name in trial.attempts(run_id) - before if name.startswith("review."))
    assert made, trial.attempts(run_id)
    brief = trial.brief(run_id, made[-1])
    assert (brief.startswith(FIRST_REVIEW), SECOND_REVIEW.strip() in brief) == (True, False), brief


MISSING_KEY = "workflow.task.step.security_review.prompt"
"""The key of a security step whose prompt names no file."""

MISSING_MESSAGE = "names no file: .unlit/prompts/missing.md"
"""The problem of a security step whose prompt names no file."""


def test_a_missing_prompt_refuses_the_run_and_the_check_alike(trial: Trial) -> None:
    owners_flow(trial, ".unlit/prompts/missing.md")
    before = trial.refs()

    code, envelope = trial.run_card()
    checked, report = trial.invoke("profile", "check", str(trial.repo))

    assert (code, envelope["error"]["type"]) == (3, "InvalidProfileError"), envelope
    assert f"{MISSING_KEY}: {MISSING_MESSAGE}" in envelope["error"]["message"], envelope
    assert (checked, report["error"]["type"]) == (1, "ProfileInvalid"), report
    assert {"key": MISSING_KEY, "message": MISSING_MESSAGE} in report["error"]["problems"], report
    assert (trial.run_rows(), trial.refs()) == ([], before)


def test_an_unknown_workflow_is_refused(trial: Trial) -> None:
    trial.seed(QUICK_FLOW)
    before = trial.refs()

    result = CliRunner(env={"COLUMNS": "1000"}).invoke(
        trial.app.cli, trial.run_args("--workflow", "nope"), obj=trial.app,
    )

    said = " ".join(result.output.replace("│", " ").split())
    assert result.exit_code == 2, result.output
    assert f"'--workflow': names no workflow of {trial.repo / 'unlit.toml'}; it has: quick" in said, said
    assert (trial.run_rows(), trial.refs()) == ([], before)
