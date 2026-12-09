from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.dependencies import profile_controller, workflow_controller
from unlit.cli.terminal import fail, show
from unlit.modules.profile.contract import (
    Checked,
    CheckProfile,
    Exists,
    Explained,
    ExplainProfile,
    Invalid,
    NewProfile,
    Profile,
    Refused,
    Unknown,
    Unreadable,
    Written,
)
from unlit.modules.workflow.contract import DeclarationProblem, DescribeWorkflows, TaskEditsRefused

app = typer.Typer(help="The repository profile, unlit.toml.")

_FILE = "unlit.toml"
_Path = typer.Argument(Path(_FILE), readable=False, help="The profile file, or the folder holding it.")
_Folder = typer.Argument(Path("."), readable=False, help="The folder to write unlit.toml in.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def profile_file(path: Path) -> Path:
    """The profile file `path` names: `path/unlit.toml` when `path` is a folder, else `path` itself."""
    return path / _FILE if path.is_dir() else path


def invalid_profile(path: Path, problems: list[tuple[str, str]], pretty: bool) -> NoReturn:
    """Print the `ProfileInvalid` envelope, message `<n> problem(s) in <path>` and `problems` as `{key, message}` in the
    order given; then exit with 1."""
    fail(
        "ProfileInvalid",
        f"{len(problems)} problem{'s' if len(problems) != 1 else ''} in {path}",
        pretty=pretty,
        problems=[{"key": key, "message": message} for key, message in problems],
    )


def fix_cap(profile: Profile) -> int | None:
    """The fix cap a flow of `profile` is judged with: `check_max_fixes` when the profile names a checker, else `None`."""
    return profile.check_max_fixes if profile.check_commands else None


def flow_problems(name: str, problems: Iterable[DeclarationProblem]) -> list[tuple[str, str]]:
    """The problems of the refused flow `name` as `(key, message)`, in order, each keyed `workflow.<name>.<key>`, or
    `workflow.<name>` for the key `""`."""
    prefix = f"workflow.{name}"
    return [(f"{prefix}.{problem.key}" if problem.key else prefix, problem.message) for problem in problems]


def _refused(ctx: typer.Context, profile: Profile) -> list[tuple[str, str]]:
    documents = profile.flow_documents
    if not documents:
        return []
    cap = fix_cap(profile)
    workflows = workflow_controller(ctx)
    problems: list[tuple[str, str]] = []
    for name, document in documents.items():
        judged = workflows.describe_workflows(DescribeWorkflows(max_fixes=cap, task_edits=document))
        if isinstance(judged, TaskEditsRefused):
            problems.extend(flow_problems(name, judged.problems))
    return problems


@app.command()
def check(ctx: typer.Context, path: Path = _Path, pretty: bool = _Pretty) -> None:
    """Validate the profile and show the values in force."""
    path = profile_file(path)
    match profile_controller(ctx).check(CheckProfile(path)):
        case Checked(profile, found):
            refused = _refused(ctx, profile)
            if refused:
                invalid_profile(path, refused, pretty)
            show({"path": str(path), "found": found, "profile": profile.as_document()}, pretty=pretty)
        case Invalid(problems):
            invalid_profile(path, [(p.key, p.message) for p in problems], pretty)
        case Unreadable(reason):
            fail("ProfileUnreadable", reason, pretty=pretty)


@app.command()
def explain(ctx: typer.Context, key: str | None = typer.Argument(None, help="A key, or all keys."),
            pretty: bool = _Pretty) -> None:
    """Explain one key of the profile, or all of them."""
    match profile_controller(ctx).explain(ExplainProfile(key)):
        case Explained(keys):
            show({"keys": [asdict(k) for k in keys]}, pretty=pretty)
        case Unknown(name, known):
            fail("UnknownKey", f"{name} is not a key of the profile; known keys: {', '.join(known)}", pretty=pretty)


@app.command()
def new(ctx: typer.Context, folder: Path = _Folder, pretty: bool = _Pretty) -> None:
    """Write unlit.toml, holding the defaults, in FOLDER, never replacing one."""
    match profile_controller(ctx).new(NewProfile(folder / _FILE)):
        case Written(written):
            show({"path": str(written)}, pretty=pretty)
        case Exists(existing):
            fail("ProfileExists", f"{existing} already exists and was kept", pretty=pretty)
        case Refused(reason):
            fail("ProfileUnwritable", reason, pretty=pretty)
