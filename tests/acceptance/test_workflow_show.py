import json
from pathlib import Path

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
TASK_NAMES = ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
              "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"]
QUICK_NAMES = "worktree, explore, mark_in_progress, spec, validate_spec, docs_commit, implement, review, verify, mark_done"
QUICK = 'version = 1\n\n[workflow.quick]\nremove = ["plan"]\n'
FIX_TABLE = 'version = 1\n\n[workflow.task.step.fix]\nmodel = "claude-opus-5-5"\n'
CHECKED_FIX_TABLE = 'version = 1\n\n[check]\ncommands = ["c --findings"]\n\n[workflow.task.step.fix]\nmodel = "claude-opus-5-5"\n'
BAD_TASK = 'version = 1\n\n[workflow.quick]\nremove = ["plan"]\n\n[workflow.task]\nremove = ["nope"]\n'


def _repo(tmp_path: Path, text: str | None) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    if text is not None:
        (repo / "unlit.toml").write_text(text, encoding="utf-8")
    return repo


def test_show_of_a_folder_with_no_profile_is_the_built_in_task(client, tmp_path: Path):
    repo = _repo(tmp_path, None)

    result = client(["workflow", "show", "--path", str(repo)])
    data = json.loads(result.stdout)["data"]

    assert (result.exit_code, data["workflow"], data["digest"], [line["name"] for line in data["flow"]],
            data["left_out"], data["warnings"]) == (0, "task", TASK_DIGEST, TASK_NAMES, [], [])


def test_show_of_a_named_flow_leaves_out_what_it_cannot_run(client, tmp_path: Path):
    repo = _repo(tmp_path, QUICK)

    shown = client(["workflow", "show", "quick", "--path", str(repo)])
    step = client(["workflow", "show", "quick", "--step", "implement", "--path", str(repo)])
    removed = client(["workflow", "show", "quick", "--step", "plan", "--path", str(repo)])
    data = json.loads(shown.stdout)["data"]
    text = json.loads(step.stdout)["data"]["text"]

    assert (shown.exit_code, data["workflow"], {"plan", "validate_plan"} & {line["name"] for line in data["flow"]},
            data["left_out"]) == (0, "quick", set(), [{"step": "validate_plan", "needs": "plan"}])
    assert (step.exit_code, isinstance(text, str) and text != "") == (0, True)
    assert (removed.exit_code, json.loads(removed.stdout)) == (1, {"ok": False, "error": {
        "type": "UnknownStep", "message": f"'plan' names no step of the workflow quick; it has: {QUICK_NAMES}",
    }})


def test_show_of_an_unknown_flow_is_refused(client, tmp_path: Path):
    repo = _repo(tmp_path, QUICK)

    result = client(["workflow", "show", "nope", "--path", str(repo)])

    assert (result.exit_code, json.loads(result.stdout)) == (1, {"ok": False, "error": {
        "type": "UnknownWorkflow", "message": f"'nope' names no workflow of {repo / 'unlit.toml'}; it has: quick",
    }})


def test_show_judges_only_the_flow_it_shows(client, tmp_path: Path):
    repo = _repo(tmp_path, BAD_TASK)

    quick = client(["workflow", "show", "quick", "--path", str(repo)])
    task = client(["workflow", "show", "--path", str(repo)])

    assert (quick.exit_code, json.loads(quick.stdout)["data"]["workflow"]) == (0, "quick")
    assert (task.exit_code, json.loads(task.stdout)) == (1, {"ok": False, "error": {
        "type": "ProfileInvalid", "message": f"1 problem in {repo / 'unlit.toml'}", "problems": [{
            "key": "workflow.task.remove[0]",
            "message": "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review",
        }],
    }})


def test_show_of_a_checked_profile_judges_its_flow_with_the_fix_cap(client, tmp_path: Path):
    repo = _repo(tmp_path, CHECKED_FIX_TABLE)

    result = client(["workflow", "show", "--path", str(repo)])
    fix = [line for line in json.loads(result.stdout)["data"]["flow"] if line["name"] == "fix"]

    assert (result.exit_code, [line["model"] for line in fix]) == (0, ["claude-opus-5-5"])


def test_show_of_a_fix_table_with_no_checker_is_refused(client, tmp_path: Path):
    repo = _repo(tmp_path, FIX_TABLE)

    result = client(["workflow", "show", "--path", str(repo)])

    assert (result.exit_code, json.loads(result.stdout)) == (1, {"ok": False, "error": {
        "type": "ProfileInvalid", "message": f"1 problem in {repo / 'unlit.toml'}",
        "problems": [{"key": "workflow.task.step.fix", "message": "is not a step of this flow"}],
    }})
