from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents


def _echo(cmd: ShowEvents) -> EventsShown:
    return EventsShown({
        "run_id": cmd.run_id, "escalations": cmd.escalations, "project": cmd.project, "after_seq": cmd.after_seq,
        "limit": cmd.limit, "tail": cmd.tail, "before_seq": cmd.before_seq,
    })


def _refused(cmd: ShowEvents) -> EventsRefused:
    return EventsRefused("CliError", "--tail cannot be combined with --limit")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _echo, ["events", "run-a"], 0,
        '{"data":{"after_seq":null,"before_seq":null,"escalations":false,"limit":null,"project":null,"run_id":"run-a",'
        '"tail":null},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _echo, ["events", "run-a", "--pretty"], 0,
        '{\n  "data": {\n    "after_seq": null,\n    "before_seq": null,\n    "escalations": false,\n    "limit": null,\n'
        '    "project": null,\n    "run_id": "run-a",\n    "tail": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["events", "run-a", "--tail", "5", "--limit", "2"], 3,
        '{"error":{"message":"--tail cannot be combined with --limit","type":"CliError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["events", "run-a", "--tail", "5", "--limit", "2", "--pretty"], 3,
        '{\n  "error": {\n    "message": "--tail cannot be combined with --limit",\n    "type": "CliError"\n  },\n'
        '  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo, ["events", "run-a", "--after-seq", "0", "--limit", "2", "--tail", "3", "--before-seq", "4"], 0,
        '{"data":{"after_seq":0,"before_seq":4,"escalations":false,"limit":2,"project":null,"run_id":"run-a","tail":3},'
        '"ok":true}\n',
        id="run-and-options-reach-the-controller",
    ),
    pytest.param(
        _echo, ["events", "--escalations", "--project", "~/x", "--after-seq", "5", "--limit", "1"], 0,
        '{"data":{"after_seq":5,"before_seq":null,"escalations":true,"limit":1,"project":"~/x","run_id":null,"tail":null},'
        '"ok":true}\n',
        id="escalations-and-project-reach-the-controller",
    ),
])
def test_events_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(events=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


@pytest.mark.parametrize("args", [
    pytest.param(["events", "run-a", "--limit", "many"], id="limit"),
    pytest.param(["events", "run-a", "--after-seq", "x"], id="after-seq"),
    pytest.param(["events", "run-a", "--repo-dir", "."], id="repo-dir-is-no-option"),
])
def test_a_usage_error_never_reaches_the_controller(client, args):
    runstore = Mock()
    result = client(runstore=runstore)(args)
    assert (result.exit_code, runstore.events.called) == (2, False)


@pytest.mark.parametrize("option", ["--after-seq", "--limit", "--tail", "--before-seq"])
def test_a_non_integer_is_a_usage_error_in_ams_words(client, option):
    runstore = Mock()

    result = client(runstore=runstore)(["events", "r1", option, "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.events.called, "Input should be" in shown,
        f"Invalid value for '{option}': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
