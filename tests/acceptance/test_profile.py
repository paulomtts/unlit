import json
from pathlib import Path

import pytest

VALID = 'version = 1\n\n[run]\nmax_concurrent = 2\n'
UNKNOWN = 'version = 1\n\n[run]\ncolour = "red"\n'
BROKEN = 'version = = 1\n'
CHECKED = 'version = 1\n\n[check]\ncommands = ["c --findings"]\nmax_fixes = 3\nprotected = ["architecture/"]\n'
OUT_OF_RANGE = 'version = 1\n\n[check]\nmax_fixes = 0\n'
FLOWS = (
    'version = 1\n\n[workflow.quick]\nremove = ["spec", "validate_spec", "plan", "validate_plan"]\n\n'
    '[workflow.task]\nverify = false\n\n'
    '[workflow.task.step.changelog]\nafter = "review"\nprompt = ".unlit/prompts/changelog.md"\nblocks = false\n'
)
ENGINE_FLOW = 'version = 1\n\n[workflow.integrate]\nverify = false\n'
BAD_FLOW_NAME = 'version = 1\n\n[workflow.quick-fix]\nverify = false\n'
BAD_PROMPT = 'version = 1\n\n[workflow.task.step.changelog]\nafter = "review"\nprompt = "../x.md"\n'
EMPTY_TASK = 'version = 1\n\n[workflow.task]\n'
FIX_TABLE = 'version = 1\n\n[workflow.task.step.fix]\nmodel = "claude-opus-5-5"\n'
CHECKED_FIX_TABLE = 'version = 1\n\n[check]\ncommands = ["c --findings"]\n\n[workflow.task.step.fix]\nmodel = "claude-opus-5-5"\n'
STEPS_AND_REMOVE = 'version = 1\n\n[workflow.quick]\nsteps = ["plan"]\nremove = ["spec"]\n'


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
    pytest.param(FLOWS, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.step.changelog.prompt",
                      "message": "names no file: .unlit/prompts/changelog.md"}]}},
                 id="a missing prompt names no file"),
    pytest.param(ENGINE_FLOW, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.integrate", "message": "is the engine's own workflow"}]}},
                 id="the engine's own workflow is refused"),
    pytest.param(BAD_FLOW_NAME, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.quick-fix",
                      "message": "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"}]}},
                 id="a flow name with a hyphen is refused"),
    pytest.param(BAD_PROMPT, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.step.changelog.prompt",
                      "message": "must be a relative path with no '..' part"}]}},
                 id="a prompt out of the repository is refused"),
    pytest.param(STEPS_AND_REMOVE, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.quick.steps", "message": "cannot be combined with remove"}]}},
                 id="steps and remove together are refused"),
    pytest.param(FIX_TABLE, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "message": "1 problem in {tmp}/unlit.toml",
                                         "problems": [{"key": "workflow.task.step.fix",
                                                       "message": "is not a step of this flow"}]}},
                 id="a flow the workflow refuses fails the check"),
    pytest.param(CHECKED_FIX_TABLE, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {"task": {"step": {"fix": {"model": "claude-opus-5-5"}}}}}}},
                 id="a flow is judged with the profile's checker"),
    pytest.param(VALID, ["profile", "explain", "workflow"], 0,
                 {"ok": True, "data": {"keys": [
                     {"name": "workflow.<flow>.steps", "type": "list of strings",
                      "default": "[explore, spec, validate_spec, plan, validate_plan, implement, review]",
                      "accepts": "a list of non-empty strings", "meaning": "the steps that do the work of a flow, in order"},
                     {"name": "workflow.<flow>.remove", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty strings", "meaning": "the built-in steps a flow does not run"},
                     {"name": "workflow.<flow>.verify", "type": "boolean", "default": "true",
                      "accepts": "a boolean", "meaning": "whether the verification suite runs on a flow's subtasks"},
                     {"name": "workflow.<flow>.step", "type": "table of tables", "default": "{}",
                      "accepts": "a table of tables",
                      "meaning": "what a flow's own steps are, and what changes of its built-in ones"},
                 ]}},
                 id="explaining workflow lists and explains its four keys"),
])
def test_profile(client, tmp_path: Path, text, args, code, expected):
    (tmp_path / "unlit.toml").write_text(text, encoding="utf-8")
    result = client(_filled(args, tmp_path))
    assert (result.exit_code, _holds(json.loads(result.stdout), _filled(expected, tmp_path))) == (code, True)


def test_two_flows_are_printed_with_the_prompt_hash(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(FLOWS, encoding="utf-8")
    (tmp_path / ".unlit" / "prompts").mkdir(parents=True)
    (tmp_path / ".unlit" / "prompts" / "changelog.md").write_bytes(b"Add a line to CHANGELOG.md.\n")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    assert (result.exit_code, json.loads(result.stdout)["data"]["profile"]["workflow"]) == (0, {
        "quick": {"remove": ["spec", "validate_spec", "plan", "validate_plan"]},
        "task": {"verify": False, "step": {"changelog": {
            "after": "review",
            "prompt": {
                "path": ".unlit/prompts/changelog.md",
                "sha256": "dbe9232747f587ca5c4bcb10196d11307b00b8bc7982832a12144bdab570c1cc",
                "bytes": 28,
            },
            "blocks": False,
        }}},
    })


def test_explaining_every_key_lists_the_keys(client):
    result = client(["profile", "explain"])
    document = json.loads(result.stdout)
    assert (result.exit_code, document["ok"]) == (0, True)
    assert document["data"]["keys"] and all(key["name"] for key in document["data"]["keys"])
    assert [key["name"] for key in document["data"]["keys"]][-5:] == [
        "check.protected", "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify",
        "workflow.<flow>.step",
    ]


def test_a_profile_without_a_workflow_table_prints_none(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(VALID, encoding="utf-8")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    document = json.loads(result.stdout)
    assert (result.exit_code, "workflow" in document["data"]["profile"]) == (0, False)


def test_a_flow_with_no_key_prints_no_workflow(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(EMPTY_TASK, encoding="utf-8")
    (tmp_path / "plain.toml").write_text("version = 1\n", encoding="utf-8")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    plain = client(["profile", "check", str(tmp_path / "plain.toml")])
    assert (result.exit_code, json.loads(result.stdout)["data"]["profile"]) == (0, json.loads(plain.stdout)["data"]["profile"])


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
