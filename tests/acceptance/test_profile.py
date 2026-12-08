import json
from pathlib import Path

import pytest

VALID = 'version = 1\n\n[run]\nmax_concurrent = 2\n'
UNKNOWN = 'version = 1\n\n[run]\ncolour = "red"\n'
BROKEN = 'version = = 1\n'
CHECKED = 'version = 1\n\n[check]\ncommands = ["c --findings"]\nmax_fixes = 3\nprotected = ["architecture/"]\n'
OUT_OF_RANGE = 'version = 1\n\n[check]\nmax_fixes = 0\n'
REMOVED = 'version = 1\n\n[workflow.task]\nremove = ["validate_plan"]\n'
BAD_REMOVAL = 'version = 1\n\n[workflow.task]\nremove = "x"\n'
EDITED = (
    'version = 1\n\n[workflow.task]\nremove = ["validate_plan"]\n\n'
    '[[workflow.task.add]]\nname = "second_review"\nafter = "review"\nstep = "run_suite"\n'
)
INLINE_ADD = 'version = 1\n\n[workflow.task]\nadd = { name = "x" }\n'


def _filled(value: object, tmp: Path) -> object:
    if isinstance(value, str):
        return value.replace("{tmp}", str(tmp))
    if isinstance(value, dict):
        return {k: _filled(v, tmp) for k, v in value.items()}
    if isinstance(value, list):
        return [_filled(v, tmp) for v in value]
    return value


def _holds(actual: object, expected: object) -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(k in actual and _holds(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(map(_holds, actual, expected))
    return actual == expected


@pytest.mark.parametrize("text, args, code, expected", [
    pytest.param(VALID, ["profile", "explain", "run.isolation"], 0,
                 {"ok": True, "data": {"keys": [{"name": "run.isolation"}]}},
                 id="explaining one key lists only that key"),
    pytest.param(VALID, ["profile", "explain", "colour"], 1,
                 {"ok": False, "error": {"type": "UnknownKey"}},
                 id="explaining an unknown key fails"),
    pytest.param(VALID, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"path": "{tmp}/unlit.toml", "found": True, "profile": {"run": {"max_concurrent": 2}}}},
                 id="a valid file is checked and found"),
    pytest.param(VALID, ["profile", "check", "{tmp}"], 0,
                 {"ok": True, "data": {"path": "{tmp}/unlit.toml", "found": True}},
                 id="a folder is read as its profile file"),
    pytest.param(VALID, ["profile", "check", "{tmp}/absent.toml"], 0,
                 {"ok": True, "data": {"path": "{tmp}/absent.toml", "found": False}},
                 id="a missing file is checked as the defaults"),
    pytest.param(UNKNOWN, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [{"key": "run.colour"}]}},
                 id="an unknown key in the file fails the check"),
    pytest.param(BROKEN, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileUnreadable"}},
                 id="a file that is not TOML fails the check"),
    pytest.param(VALID, ["profile", "new", "{tmp}/nope"], 1,
                 {"ok": False, "error": {"type": "ProfileUnwritable"}},
                 id="a new profile into a missing folder fails"),
    pytest.param(VALID, ["profile", "explain", "check"], 0,
                 {"ok": True, "data": {"keys": [
                     {"name": "check.commands", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty strings", "meaning": "the checker commands; none means no checker"},
                     {"name": "check.max_fixes", "type": "integer", "default": "2",
                      "accepts": "an integer from 1 to 5", "meaning": "how many times the fixer may run for one subtask"},
                     {"name": "check.protected", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty relative paths with no `..` part",
                      "meaning": "what the fixer may not change"},
                 ]}},
                 id="explaining check lists and explains its three keys"),
    pytest.param(CHECKED, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"check": {
                     "commands": ["c --findings"], "max_fixes": 3, "protected": ["architecture/"]}}}},
                 id="a checked file shows its check table"),
    pytest.param(VALID, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"check": {"commands": [], "max_fixes": 2, "protected": []}}}},
                 id="a file without a check table shows its defaults"),
    pytest.param(OUT_OF_RANGE, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "check.max_fixes", "message": "must be an integer from 1 to 5"}]}},
                 id="a check table out of range fails the check"),
    pytest.param(REMOVED, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {"task": {"remove": ["validate_plan"], "add": []}}}}},
                 id="a removal is printed under the workflow table"),
    pytest.param(BAD_REMOVAL, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.remove", "message": "must be a list of non-empty strings"}]}},
                 id="a removal not in a list fails the check"),
    pytest.param(EDITED, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {"task": {
                     "remove": ["validate_plan"],
                     "add": [{"name": "second_review", "after": "review", "step": "run_suite"}]}}}}},
                 id="an array of tables is printed as written"),
    pytest.param(INLINE_ADD, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.add", "message": "must be a list of tables"}]}},
                 id="one inline add table is refused"),
    pytest.param(VALID, ["profile", "explain", "workflow"], 0,
                 {"ok": True, "data": {"keys": [
                     {"name": "workflow.task.remove", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty strings", "meaning": "the phases of task this repository does not run"},
                     {"name": "workflow.task.add", "type": "list of tables", "default": "[]",
                      "accepts": "a list of tables", "meaning": "the phases this repository adds to task"},
                 ]}},
                 id="explaining workflow lists and explains its two keys"),
])
def test_profile(client, tmp_path: Path, text, args, code, expected):
    (tmp_path / "unlit.toml").write_text(text, encoding="utf-8")
    result = client(_filled(args, tmp_path))
    assert (result.exit_code, _holds(json.loads(result.stdout), _filled(expected, tmp_path))) == (code, True)


def test_explaining_every_key_lists_the_keys(client):
    result = client(["profile", "explain"])
    document = json.loads(result.stdout)
    assert (result.exit_code, document["ok"]) == (0, True)
    assert document["data"]["keys"] and all(key["name"] for key in document["data"]["keys"])
    assert [key["name"] for key in document["data"]["keys"]][-5:] == [
        "check.commands", "check.max_fixes", "check.protected", "workflow.task.remove", "workflow.task.add",
    ]


def test_a_profile_without_a_workflow_table_prints_none(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(VALID, encoding="utf-8")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    document = json.loads(result.stdout)
    assert (result.exit_code, "workflow" in document["data"]["profile"]) == (0, False)


def test_a_new_profile_is_written(client, tmp_path: Path):
    result = client(["profile", "new", str(tmp_path)])
    written = tmp_path / "unlit.toml"
    assert (result.exit_code, json.loads(result.stdout)) == (0, {"ok": True, "data": {"path": str(written)}})
    assert written.read_text(encoding="utf-8").startswith("version = 1\n")


def test_a_second_new_profile_keeps_the_first(client, tmp_path: Path):
    client(["profile", "new", str(tmp_path)])
    written = tmp_path / "unlit.toml"
    written.write_text(VALID, encoding="utf-8")
    result = client(["profile", "new", str(tmp_path)])
    document = json.loads(result.stdout)
    assert (result.exit_code, document["ok"], document["error"]["type"]) == (1, False, "ProfileExists")
    assert written.read_text(encoding="utf-8") == VALID


def test_pretty_output_is_the_same_envelope_indented(client, tmp_path: Path):
    plain = client(["profile", "check", str(tmp_path / "absent.toml")])
    pretty = client(["profile", "check", str(tmp_path / "absent.toml"), "--pretty"])
    assert (pretty.exit_code, pretty.stdout.count("\n") > 1) == (0, True)
    assert json.loads(pretty.stdout) == json.loads(plain.stdout)
    assert json.loads(pretty.stdout)["ok"] is True
