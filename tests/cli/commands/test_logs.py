from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import LogsBroken, LogsFollowing, LogsRefused, LogsShown, ShowLogs

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"


def _echo(cmd: ShowLogs) -> LogsShown:
    return LogsShown({
        "run_id": cmd.run_id, "card": cmd.card, "phase": cmd.phase, "attempt": cmd.attempt, "follow": cmd.follow,
        "since_offset": cmd.since_offset, "repo_dir": cmd.repo_dir, "text": "line\n",
    })


def _refused(cmd: ShowLogs) -> LogsRefused:
    return LogsRefused("CliError", SINCE_NEEDS_FOLLOW)


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _echo, ["logs", "run-a", "card-1"], 0,
        '{"data":{"attempt":null,"card":"card-1","follow":false,"phase":null,"repo_dir":".","run_id":"run-a",'
        '"since_offset":null,"text":"line\\n"},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _echo, ["logs", "run-a", "card-1", "--pretty"], 0,
        '{\n  "data": {\n    "attempt": null,\n    "card": "card-1",\n    "follow": false,\n    "phase": null,\n'
        '    "repo_dir": ".",\n    "run_id": "run-a",\n    "since_offset": null,\n    "text": "line\\n"\n  },\n'
        '  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["logs", "run-a", "card-1", "--since-offset", "0"], 3,
        '{"error":{"message":"' + SINCE_NEEDS_FOLLOW + '","type":"CliError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["logs", "run-a", "card-1", "--since-offset", "0", "--pretty"], 3,
        '{\n  "error": {\n    "message": "' + SINCE_NEEDS_FOLLOW + '",\n    "type": "CliError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo,
        ["logs", "run-a", "card-1", "--phase", "implement", "--attempt", "2", "--follow", "--since-offset", "0", "--repo-dir", "~/x"],
        0,
        '{"data":{"attempt":2,"card":"card-1","follow":true,"phase":"implement","repo_dir":"~/x","run_id":"run-a",'
        '"since_offset":0,"text":"line\\n"},"ok":true}\n',
        id="arguments-reach-the-controller",
    ),
])
def test_logs_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(logs=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


@pytest.mark.parametrize("args", [
    pytest.param(["logs", "run-a"], id="missing-card"),
    pytest.param(["logs", "run-a", "card-1", "--attempt", "x"], id="attempt-not-an-integer"),
    pytest.param(["logs", "run-a", "card-1", "--since-offset", "x"], id="since-offset-not-an-integer"),
    pytest.param(["logs", "run-a", "card-1", "--nope"], id="unknown-option"),
])
def test_a_usage_error_never_reaches_the_controller(client, args):
    runstore = Mock()
    result = client(runstore=runstore)(args)
    assert (result.exit_code, runstore.logs.called) == (2, False)


HELLO = {"event": "logs", "schema": 1, "path": "/r/stdout.log", "offset": 0}
HELLO_LINE = '{"event":"logs","offset":0,"path":"/r/stdout.log","schema":1}\n'
CHUNK = {"offset": 0, "text": "café\n"}
CHUNK_LINE = '{"offset":0,"text":"caf\\u00e9\\n"}\n'
MORE = {"offset": 6, "text": "more\n"}
MORE_LINE = '{"offset":6,"text":"more\\n"}\n'
END = {"event": "end", "status": "ok"}
END_LINE = '{"event":"end","status":"ok"}\n'
GONE = "run 'run-a' is not in the projection for /w any more"


def _lines(*items: object, then: BaseException | None = None):
    def answer(cmd: ShowLogs) -> LogsFollowing:
        def lines():
            yield from items
            if then is not None:
                raise then
        return LogsFollowing(HELLO, lines())
    return answer


@pytest.mark.parametrize("answer, extra, code, out, err", [
    pytest.param(_lines(CHUNK, MORE, END), [], 0, HELLO_LINE + CHUNK_LINE + MORE_LINE + END_LINE, "", id="hello-chunks-end"),
    pytest.param(
        _lines(CHUNK, MORE, END), ["--pretty"], 0, HELLO_LINE + CHUNK_LINE + MORE_LINE + END_LINE, "",
        id="pretty-changes-no-stream-byte",
    ),
    pytest.param(
        _lines(CHUNK, LogsBroken("UnknownRunError", GONE), MORE), [], 3, HELLO_LINE + CHUNK_LINE, f"unlit logs: {GONE}\n",
        id="broken",
    ),
    pytest.param(_lines(CHUNK, then=KeyboardInterrupt()), [], 0, HELLO_LINE + CHUNK_LINE, "", id="ctrl-c"),
    pytest.param(_lines(then=BrokenPipeError()), [], 0, HELLO_LINE, "", id="closed-pipe-after-hello"),
    pytest.param(_lines(CHUNK, END, then=BrokenPipeError()), [], 0, HELLO_LINE + CHUNK_LINE + END_LINE, "", id="closed-pipe-on-end"),
])
def test_logs_streams(client, answer, extra, code, out, err):
    result = client(runstore=Mock(logs=answer))(["logs", "run-a", "card-1", "--follow", *extra])
    assert (result.exit_code, result.stdout, result.stderr) == (code, out, err)


@pytest.mark.parametrize("option", ["--attempt", "--since-offset"])
def test_a_non_integer_is_a_usage_error_in_ams_words(client, option):
    runstore = Mock()

    result = client(runstore=runstore)(["logs", "r1", "c1", option, "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.logs.called, "Input should be" in shown,
        f"Invalid value for '{option}': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)
