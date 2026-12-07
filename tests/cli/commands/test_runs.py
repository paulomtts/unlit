import json
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsShown

WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


def _echo(cmd: ListRuns) -> RunsShown:
    return RunsShown({
        "repo_dir": cmd.repo_dir, "all_projects": cmd.all_projects, "limit": cmd.limit, "before": cmd.before, "at": WHEN,
    })


def _refused(cmd: ListRuns) -> RunsRefused:
    return RunsRefused("CliError", "--before requires --limit")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _echo, ["runs"], 0,
        '{"data":{"all_projects":false,"at":"2026-10-07T12:00:00+00:00","before":null,"limit":null,"repo_dir":"."},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _echo, ["runs", "--pretty"], 0,
        '{\n  "data": {\n    "all_projects": false,\n    "at": "2026-10-07T12:00:00+00:00",\n    "before": null,\n'
        '    "limit": null,\n    "repo_dir": "."\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["runs", "--before", "run-a"], 3,
        '{"error":{"message":"--before requires --limit","type":"CliError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["runs", "--before", "run-a", "--pretty"], 3,
        '{\n  "error": {\n    "message": "--before requires --limit",\n    "type": "CliError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo, ["runs", "--repo-dir", "~/x", "--all-projects", "--limit", "2", "--before", "run-a"], 0,
        '{"data":{"all_projects":true,"at":"2026-10-07T12:00:00+00:00","before":"run-a","limit":2,"repo_dir":"~/x"},"ok":true}\n',
        id="options-reach-the-controller",
    ),
])
def test_runs_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(runs=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


def test_a_limit_that_is_no_integer_is_a_usage_error(client):
    runstore = Mock()
    result = client(runstore=runstore)(["runs", "--limit", "many"])
    assert (result.exit_code, runstore.runs.called) == (2, False)


def test_runs_prints_a_started_at_in_iso_8601_with_a_t(client):
    shown = RunsShown({"runs": [{"id": "run-a", "status": "started", "started_at": WHEN}]})
    result = client(runstore=Mock(runs=lambda cmd: shown))(["runs"])
    assert (result.exit_code, json.loads(result.stdout)["data"]["runs"][0]["started_at"]) == (0, "2026-10-07T12:00:00+00:00")


def test_a_non_integer_limit_is_a_usage_error_in_ams_words(client):
    runstore = Mock()

    result = client(runstore=runstore)(["runs", "--limit", "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.runs.called, "Input should be" in shown,
        "Invalid value for '--limit': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
