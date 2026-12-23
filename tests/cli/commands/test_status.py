import json
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown

WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


def _shown(cmd: ShowStatus) -> StatusShown:
    return StatusShown({"run_id": cmd.run_id, "repo_dir": cmd.repo_dir, "at": WHEN})


def _refused(cmd: ShowStatus) -> StatusRefused:
    return StatusRefused("UnknownRunError", f"run {cmd.run_id!r} is not in the projection for {cmd.repo_dir}")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _shown, ["status", "run-a", "--repo-dir", "rel/dir"], 0,
        '{"data":{"at":"2026-10-07T12:00:00+00:00","repo_dir":"rel/dir","run_id":"run-a"},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _shown, ["status"], 0, '{"data":{"at":"2026-10-07T12:00:00+00:00","repo_dir":null,"run_id":null},"ok":true}\n',
        id="shown-without-arguments",
    ),
    pytest.param(
        _shown, ["status", "--pretty"], 0,
        '{\n  "data": {\n    "at": "2026-10-07T12:00:00+00:00",\n    "repo_dir": null,\n    "run_id": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["status", "run-a", "--repo-dir", "~/x"], 3,
        '{"error":{"message":"run \'run-a\' is not in the projection for ~/x","type":"UnknownRunError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["status", "run-a", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run \'run-a\' is not in the projection for None",\n    "type": "UnknownRunError"\n  },'
        '\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
])
def test_status_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(status=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


def test_status_prints_a_tree_datetime_in_iso_8601_with_a_t(client):
    tree = {"stories": [{"subtasks": [{"phases": [{"started_at": WHEN, "ended_at": WHEN}]}]}]}
    result = client(runstore=Mock(status=lambda cmd: StatusShown(tree)))(["status"])
    phase = json.loads(result.stdout)["data"]["stories"][0]["subtasks"][0]["phases"][0]
    assert (result.exit_code, phase) == (0, {"started_at": "2026-10-07T12:00:00+00:00", "ended_at": "2026-10-07T12:00:00+00:00"})


def test_the_optional_run_id_is_bracketed_once_in_the_usage(client):
    shown = " ".join(client()(["status", "--help"]).stdout.split())

    assert ("status [OPTIONS] [RUN_ID]" in shown, "[[RUN_ID]]" in shown) == (True, False)


LIVE = {"control": {"lease": {"live": True}}}

FIXED_VIEW = {"mode": "fixed", "limits": {"agent": 3, "gate": 2}, "running": {"agent": 0, "gate": 0}}


def test_status_of_a_live_run_shows_the_governors_view(client):
    resources = Mock(show=Mock(return_value=ResourcesShown(FIXED_VIEW)))
    result = client(runstore=Mock(status=lambda cmd: StatusShown(LIVE)), resources=resources)(["status"])
    assert json.loads(result.stdout)["data"]["resources"] == FIXED_VIEW
    assert (result.exit_code, result.stdout) == (
        0,
        '{"data":{"control":{"lease":{"live":true}},"resources":{"limits":{"agent":3,"gate":2},"mode":"fixed",'
        '"running":{"agent":0,"gate":0}}},"ok":true}\n',
    )
    resources.show.assert_called_once_with(ShowResources())


@pytest.mark.parametrize("data", [
    pytest.param({"control": {"lease": None}}, id="lease-none"),
    pytest.param({"control": {"lease": {"live": False}}}, id="lease-dead"),
    pytest.param({"control": {"lease": {"live": "yes"}}}, id="live-truthy-text"),
    pytest.param({"control": {"lease": {"live": 1}}}, id="live-one"),
    pytest.param({"control": {"lease": "held"}}, id="lease-not-a-mapping"),
    pytest.param({"control": None}, id="control-none"),
    pytest.param({"control": {}}, id="control-without-lease"),
    pytest.param({"run_id": "run-a"}, id="no-control"),
])
def test_status_of_a_run_that_is_not_live_has_no_resources_and_asks_nothing(client, data):
    resources = Mock()
    result = client(runstore=Mock(status=lambda cmd: StatusShown(data)), resources=resources)(["status"])
    assert (result.exit_code, json.loads(result.stdout)) == (0, {"ok": True, "data": data})
    resources.show.assert_not_called()


def test_status_of_a_live_run_shows_a_refused_view_as_its_error(client):
    refused = ResourcesRefused("MachineConfigError", "x.toml: resources.gates_max must be an integer")
    resources = Mock(show=Mock(return_value=refused))
    result = client(runstore=Mock(status=lambda cmd: StatusShown(LIVE)), resources=resources)(["status"])
    envelope = json.loads(result.stdout)
    assert (result.exit_code, envelope["ok"], envelope["data"]["resources"]) == (
        0, True, {"error": "MachineConfigError: x.toml: resources.gates_max must be an integer"},
    )


def test_status_of_a_live_run_is_indented_whole_with_pretty(client):
    resources = Mock(show=Mock(return_value=ResourcesShown({"mode": "off"})))
    result = client(runstore=Mock(status=lambda cmd: StatusShown(LIVE)), resources=resources)(["status", "--pretty"])
    assert json.loads(result.stdout)["data"]["resources"] == {"mode": "off"}
    assert (result.exit_code, result.stdout) == (
        0,
        '{\n  "data": {\n    "control": {\n      "lease": {\n        "live": true\n      }\n    },\n'
        '    "resources": {\n      "mode": "off"\n    }\n  },\n  "ok": true\n}\n',
    )
