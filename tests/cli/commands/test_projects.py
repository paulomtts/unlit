import json
import re
from dataclasses import asdict
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.contract import (
    Counted,
    ForgetProject,
    Forgotten,
    InitProject,
    Listed,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Project,
    Purged,
    Registered,
    Relinked,
    RelinkProject,
    RootTaken,
)

P1 = Project(id="9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a", name="myrepo", root_path="/r/myrepo",
             created_at="2026-01-02T03:04:05.000006+00:00")
P2 = Project(id="5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", name="other", root_path="/r/other",
             created_at="2026-03-04T05:06:07+00:00")
ACCENTED = Project(id="11111111-2222-4333-8444-555555555555", name="café d'été", root_path="/r/café",
                   created_at="2026-03-04T05:06:07+00:00")


def _json(data: object) -> str:
    return json.dumps({"ok": True, "data": data}) + "\n"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", output)


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Registered(P1), ["init"], _json(asdict(P1)), id="a registration is one line of JSON, keys in order"),
    pytest.param(Registered(P1), ["init", "--pretty"], f"{asdict(P1)}\n", id="pretty shows the Python text of the project"),
    pytest.param(Registered(P1), ["init", "--human"], f"{asdict(P1)}\n", id="human is pretty"),
    pytest.param(Registered(ACCENTED), ["init"], _json(asdict(ACCENTED)), id="a non-ASCII name is escaped in JSON"),
    pytest.param(Registered(ACCENTED), ["init", "--pretty"], f"{asdict(ACCENTED)}\n",
                 id="a non-ASCII name with a quote is shown by repr rules when pretty"),
])
def test_init(client, result, args, shown):
    assert client(projects=Mock(init=lambda cmd: result))(args).output == shown


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Listed((P1, P2)), ["projects"], _json([asdict(P1), asdict(P2)]), id="projects are a JSON list in order"),
    pytest.param(Listed(()), ["projects"], '{"ok": true, "data": []}\n', id="no projects is an empty JSON list"),
    pytest.param(Listed((P1, P2)), ["projects", "--pretty"], f"{[asdict(P1), asdict(P2)]}\n",
                 id="pretty shows the Python text of the list"),
    pytest.param(Listed(()), ["projects", "--human"], "\n", id="pretty shows no projects as an empty line"),
])
def test_projects(client, result, args, shown):
    assert client(projects=Mock(list_projects=lambda cmd: result))(args).output == shown


@pytest.mark.parametrize("args, name", [
    pytest.param(["init"], None, id="without a name the controller gets none"),
    pytest.param(["init", "--name", "custom-name"], "custom-name", id="a name is passed on"),
    pytest.param(["init", "--name", ""], "", id="an empty name is passed on as given"),
])
def test_init_asks_for_the_working_directory_and_the_name(client, tmp_path: Path, monkeypatch, args, name):
    monkeypatch.chdir(tmp_path)
    answer = Mock(init=lambda cmd: Registered(Project("i", repr(cmd.name), str(cmd.root), "t")))
    shown = client(projects=answer)(args).output
    assert shown == _json({"id": "i", "name": repr(name), "root_path": str(tmp_path), "created_at": "t"})


@pytest.mark.parametrize("args, text", [
    pytest.param(["init", "--help"], "Register the current directory as an unlit project.", id="init says what it does"),
    pytest.param(["projects", "--help"], "List all registered projects.", id="projects says what it does"),
])
def test_help(client, args, text):
    shown = _plain(client()(args).output)
    assert (text in shown, "--pretty" in shown, "--human" in shown, "Human-readable output." in shown) == (True, True, True, True)


NOT_FOUND = "no project with id or root path abc; see `unlit projects`"
TAKEN = f"/r/b is already the root of project other ({P2.id})"


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Relinked(P1), ["init", "--relink", "X"], _json(asdict(P1)), id="a relink is the one JSON line of init"),
    pytest.param(Relinked(P1), ["init", "--relink", "X", "--pretty"], f"{asdict(P1)}\n", id="a relink pretty is the Python text"),
    pytest.param(Relinked(P1), ["init", "--relink", "X", "--human"], f"{asdict(P1)}\n", id="a relink human is pretty"),
    pytest.param(NotFound("abc"), ["init", "--relink", "abc"], _error("ProjectNotFoundError", NOT_FOUND),
                 id="a reference not found is the error envelope"),
    pytest.param(NotFound("abc"), ["init", "--relink", "abc", "--pretty"], f"Error (ProjectNotFoundError): {NOT_FOUND}\n",
                 id="a reference not found pretty is the error line"),
    pytest.param(RootTaken("/r/b", P2), ["init", "--relink", "abc"], _error("ProjectAlreadyExistsError", TAKEN),
                 id="a root held by another project is the error envelope"),
    pytest.param(RootTaken("/r/b", P2), ["init", "--relink", "abc", "--human"], f"Error (ProjectAlreadyExistsError): {TAKEN}\n",
                 id="a root held by another project pretty is the error line"),
    pytest.param(RootTaken("/r/café", ACCENTED), ["init", "--relink", "abc"],
                 _error("ProjectAlreadyExistsError", f"/r/café is already the root of project café d'été ({ACCENTED.id})"),
                 id="a non-ASCII root and name in the refusal are escaped in JSON"),
])
def test_init_relink(client, result, args, shown):
    assert client(projects=Mock(relink=lambda cmd: result))(args).output == shown


def _echo(cmd: object) -> Relinked | Registered:
    project = Project(type(cmd).__name__, repr(getattr(cmd, "ref", None)), str(cmd.root), repr(cmd.name))
    return Relinked(project) if isinstance(cmd, RelinkProject) else Registered(project)


@pytest.mark.parametrize("args, sent, ref, name", [
    pytest.param(["init", "--relink", "X"], RelinkProject, "X", None, id="a reference is sent with no name"),
    pytest.param(["init", "--relink", "X", "--name", "n"], RelinkProject, "X", "n", id="a reference is sent with the name"),
    pytest.param(["init", "--relink", ""], RelinkProject, "", None, id="an empty reference still relinks"),
    pytest.param(["init"], InitProject, None, None, id="without a reference init registers"),
])
def test_init_sends_a_relink_only_with_a_reference(client, tmp_path: Path, monkeypatch, args, sent, ref, name):
    monkeypatch.chdir(tmp_path)
    shown = client(projects=Mock(init=_echo, relink=_echo))(args).output
    assert shown == _json({"id": sent.__name__, "name": repr(ref), "root_path": str(tmp_path), "created_at": repr(name)})


def test_init_help_explains_relink(client):
    shown = " ".join(_plain(client()(["init", "--help"]).output).replace("│", " ").split())
    text = ("Point an existing project (by id or old root path) at the current directory instead of registering a new one, "
            "e.g. after moving the repo.")
    assert ("--relink" in shown, "OLD-ROOT-OR-ID" in shown, text in shown) == (True, True, True)


GONE = "no project with id abc; see `unlit projects`"
NOT_AT = "no registered project at /r/x"
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
BOTH = "give either a path or --project, not both"
ESCAPED = '{"ok": false, "error": {"type": "ProjectNotFoundError", "message": "no registered project at /r/caf\\u00e9"}}\n'


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Forgotten(P1), ["forget"], _json(asdict(P1)), id="a forgotten project is the one JSON line of init"),
    pytest.param(Forgotten(P1), ["forget", "--pretty"], f"{asdict(P1)}\n", id="a forgotten project pretty is the Python text"),
    pytest.param(Forgotten(P1), ["forget", "--human"], f"{asdict(P1)}\n", id="a forgotten project human is pretty"),
    pytest.param(NotFound("abc"), ["forget"], _error("ProjectNotFoundError", GONE), id="an unknown id is the error envelope"),
    pytest.param(NotFound("abc"), ["forget", "--pretty"], f"Error (ProjectNotFoundError): {GONE}\n",
                 id="an unknown id pretty is the error line"),
    pytest.param(NotRegisteredAt("/r/x"), ["forget"], _error("ProjectNotFoundError", NOT_AT),
                 id="an unregistered path is the error envelope"),
    pytest.param(NotRegisteredAt("/r/x"), ["forget", "--pretty"], f"Error (ProjectNotFoundError): {NOT_AT}\n",
                 id="an unregistered path pretty is the error line"),
    pytest.param(NothingAbove("/r/x"), ["forget"], _error("ProjectNotFoundError", NOT_ABOVE),
                 id="no project above the working directory is the error envelope"),
    pytest.param(NothingAbove("/r/x"), ["forget", "--pretty"], f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="no project above the working directory pretty is the error line"),
    pytest.param(NotRegisteredAt("/r/café"), ["forget"], ESCAPED,
                 id="a non-ASCII path in the refusal is escaped in JSON"),
])
def test_forget(client, result, args, shown):
    assert client(projects=Mock(forget=lambda cmd: result))(args).output == shown


@pytest.mark.parametrize("args, shown", [
    pytest.param(["forget", "/r/a", "--project", "X"], _error("UsageError", BOTH), id="a path and an id is the usage error envelope"),
    pytest.param(["forget", "/r/a", "--project", "X", "--pretty"], f"Error (UsageError): {BOTH}\n",
                 id="a path and an id pretty is the usage error line"),
])
def test_forget_refuses_a_path_and_an_id_without_asking_the_controller(client, args, shown):
    answer = Mock(spec=ProjectsController)
    assert client(projects=answer)(args).output == shown
    answer.forget.assert_not_called()


def _forgotten(cmd: ForgetProject) -> Forgotten:
    return Forgotten(Project(repr(cmd.path), repr(cmd.project_id), str(cmd.cwd), type(cmd).__name__))


@pytest.mark.parametrize("args, path, project_id", [
    pytest.param(["forget"], None, None, id="no argument sends neither a path nor an id"),
    pytest.param(["forget", "/r/a"], Path("/r/a"), None, id="a path is sent as a path"),
    pytest.param(["forget", "--project", "X"], None, "X", id="an id is sent as an id"),
    pytest.param(["forget", "--project", ""], None, "", id="an empty id is sent as given"),
])
def test_forget_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, path, project_id):
    monkeypatch.chdir(tmp_path)
    shown = client(projects=Mock(forget=_forgotten))(args).output
    assert shown == _json({"id": repr(path), "name": repr(project_id), "root_path": str(tmp_path.resolve()), "created_at": "ForgetProject"})


def test_forget_help_explains_the_path_and_the_id(client):
    shown = " ".join(_plain(client()(["forget", "--help"]).output).replace("│", " ").split())
    texts = (
        "Un-register a project and delete its stored data. Forgets the current project unless a path or --project is given.",
        "Root path of the project to forget, matched exactly (defaults to the project the current directory belongs to).",
        "Id of the project to forget (see `unlit projects`), e.g. one whose directory is gone.",
    )
    assert ("--project" in shown, [text in shown for text in texts]) == (True, [True, True, True])


QUESTION = "Delete all unlit data for 3 project(s)? This cannot be undone. [y/N]: "
CANCELLED = "Purge cancelled."


def _purging() -> Mock:
    return Mock(spec=ProjectsController, count_projects=lambda cmd: Counted(3), purge=lambda cmd: Purged(3))


@pytest.mark.parametrize("args, typed, shown", [
    pytest.param(["purge", "--yes"], None, _json({"projects_removed": 3}), id="with --yes the purge is one JSON line and no question"),
    pytest.param(["purge", "--yes", "--pretty"], None, "{'projects_removed': 3}\n", id="with --yes pretty is the Python text"),
    pytest.param(["purge"], "y\n", QUESTION + "y\n" + _json({"projects_removed": 3}), id="a yes at the question purges"),
])
def test_purge(client, args, typed, shown):
    assert client(projects=_purging())(args, input=typed).output == shown


@pytest.mark.parametrize("args, typed, shown", [
    pytest.param(["purge"], "n\n", QUESTION + "n\n" + _error("Aborted", CANCELLED), id="a no at the question is the abort envelope"),
    pytest.param(["purge"], "\n", QUESTION + "\n" + _error("Aborted", CANCELLED), id="an empty answer is a no"),
    pytest.param(["purge", "--pretty"], "n\n", QUESTION + "n\n" + f"Error (Aborted): {CANCELLED}\n", id="a no pretty is the error line"),
])
def test_purge_declined_does_not_purge(client, args, typed, shown):
    answer = _purging()
    answer.purge = Mock()
    assert client(projects=answer)(args, input=typed).output == shown
    answer.purge.assert_not_called()


def test_purge_help_explains_yes(client):
    shown = " ".join(_plain(client()(["purge", "--help"]).output).replace("│", " ").split())
    texts = ("Delete ALL unlit data for every project. Cannot be undone.", "Skip the confirmation prompt.")
    assert ("--yes" in shown, [text in shown for text in texts]) == (True, [True, True])
