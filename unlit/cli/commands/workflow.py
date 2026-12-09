from pathlib import Path

import typer

from unlit.cli.commands.profile import fix_cap, flow_problems, invalid_profile, profile_file
from unlit.cli.dependencies import profile_controller, workflow_controller
from unlit.cli.terminal import fail, show
from unlit.modules.profile.contract import CheckProfile, Invalid, Unreadable
from unlit.modules.workflow.contract import ExplainTask, FlowLine, TaskEditsRefused, TaskExplained

app = typer.Typer(help="The flows of the repository profile, phase by phase.")

_BUILT_IN = "task"
_Name = typer.Argument(_BUILT_IN, help="The flow to show.")
_Path = typer.Option(Path("."), "--path", readable=False, help="The profile file, or the folder holding it.")
_Step = typer.Option(None, "--step", help="Show only this phase, with the text its brief holds.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def _line(line: FlowLine) -> dict[str, object]:
    return {
        "name": line.name,
        "kind": line.kind,
        "does": line.does,
        "prompt": line.prompt,
        "model": line.model,
        "minutes": line.minutes,
        "inputs": list(line.inputs),
        "blocks": line.blocks,
        "on_fail": line.on_fail,
        "notes": list(line.notes),
    }


def _flow(name: str, explained: TaskExplained) -> dict[str, object]:
    return {
        "workflow": name,
        "digest": explained.digest,
        "flow": [_line(line) for line in explained.flow],
        "left_out": [{"step": each.step, "needs": each.needs} for each in explained.left_out],
        "warnings": list(explained.warnings),
    }


def _explained(ctx: typer.Context, name: str, path: Path, pretty: bool) -> TaskExplained:
    checked = profile_controller(ctx).check(CheckProfile(path))
    if isinstance(checked, Invalid):
        invalid_profile(path, [(p.key, p.message) for p in checked.problems], pretty)
    if isinstance(checked, Unreadable):
        fail("ProfileUnreadable", checked.reason, pretty=pretty)
    documents = checked.profile.flow_documents
    if name not in documents and name != _BUILT_IN:
        known = ", ".join(sorted(documents)) or "none"
        fail("UnknownWorkflow", f"'{name}' names no workflow of {path}; it has: {known}", pretty=pretty)
    explained = workflow_controller(ctx).explain_task(
        ExplainTask(max_fixes=fix_cap(checked.profile), task_edits=documents.get(name)),
    )
    if isinstance(explained, TaskEditsRefused):
        invalid_profile(path, flow_problems(name, explained.problems), pretty)
    return explained


@app.command("show")
def show_flow(ctx: typer.Context, name: str = _Name, path: Path = _Path, step: str | None = _Step,
              pretty: bool = _Pretty) -> None:
    """Show the phases a run of the flow NAME goes through, or one phase's text with --step."""
    explained = _explained(ctx, name, profile_file(path), pretty)
    if step is None:
        show(_flow(name, explained), pretty=pretty)
        return
    line = next((each for each in explained.flow if each.name == step), None)
    if line is None:
        names = ", ".join(each.name for each in explained.flow)
        fail("UnknownStep", f"'{step}' names no step of the workflow {name}; it has: {names}", pretty=pretty)
    show({**_line(line), "text": line.text}, pretty=pretty)
