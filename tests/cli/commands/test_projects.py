import json
import re
from dataclasses import asdict
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.projects.contract import InitProject, Listed, NotFound, Project, Registered, Relinked, RelinkProject, RootTaken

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
