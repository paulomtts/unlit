from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import WatchBroken, WatchEvents, WatchFollowing, WatchRefused, WatchShown

EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
    " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
    " project, `unlit watch --project PATH` one repository's runs"
)


def _echo(cmd: WatchEvents) -> WatchShown:
    return WatchShown({
        "run_id": cmd.run_id, "all_runs": cmd.all_runs, "project": cmd.project, "since": cmd.since, "follow": cmd.follow,
        "since_seq": cmd.since_seq, "from_now": cmd.from_now,
    })


def _refused(cmd: WatchEvents) -> WatchRefused:
    return WatchRefused("CliError", EXACTLY_ONE)


def _echoed(run_id: str, all_runs: str, project: str, since: str, follow: str, since_seq: str, from_now: str) -> str:
    """The compact envelope `_echo` prints, each value given as its JSON text."""
    return (
        f'{{"data":{{"all_runs":{all_runs},"follow":{follow},"from_now":{from_now},"project":{project},"run_id":{run_id},'
        f'"since":{since},"since_seq":{since_seq}}},"ok":true}}\n'
    )


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(_echo, ["watch", "run-a"], 0, _echoed('"run-a"', "false", "null", "null", "false", "null", "false"), id="shown"),
    pytest.param(
        _echo, ["watch", "run-a", "--pretty"], 0,
        '{\n  "data": {\n    "all_runs": false,\n    "follow": false,\n    "from_now": false,\n    "project": null,\n'
        '    "run_id": "run-a",\n    "since": null,\n    "since_seq": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["watch"], 3, '{"error":{"message":"' + EXACTLY_ONE + '","type":"CliError"},"ok":false}\n', id="refused",
    ),
    pytest.param(
        _refused, ["watch", "--pretty"], 3,
        '{\n  "error": {\n    "message": "' + EXACTLY_ONE + '",\n    "type": "CliError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(_echo, ["watch", "--all"], 0, _echoed("null", "true", "null", "null", "false", "null", "false"), id="arguments-all"),
    pytest.param(
        _echo, ["watch", "--all-projects"], 0, _echoed("null", "true", "null", "null", "false", "null", "false"),
        id="arguments-all-projects",
    ),
    pytest.param(
        _echo, ["watch", "--all", "--all-projects"], 0, _echoed("null", "true", "null", "null", "false", "null", "false"),
        id="arguments-both",
    ),
    pytest.param(
        _echo, ["watch", "--project", "~/x", "--since", "0", "--since-seq", "0", "--follow", "--from-now"], 0,
        _echoed("null", "false", '"~/x"', "0", "true", "0", "true"), id="arguments-every-option",
    ),
])
def test_watch_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(watch=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


@pytest.mark.parametrize("args", [
    pytest.param(["watch", "--all", "--since", "abc"], id="since-not-an-integer"),
    pytest.param(["watch", "--all", "--since-seq", "abc"], id="since-seq-not-an-integer"),
    pytest.param(["watch", "--nope"], id="unknown-option"),
])
def test_a_usage_error_never_reaches_the_controller(client, args):
    runstore = Mock()
    result = client(runstore=runstore)(args)
    assert (result.exit_code, runstore.watch.called, '"ok"' in result.stdout) == (2, False, False)


HELLO = {
    "event": "watch", "schema": 2, "am": "1.2.3", "head": 2, "cursor_reset": False, "store_id": "s-1",
    "runs_dir": "/d/unlit/runs",
}
HELLO_LINE = '{"am":"1.2.3","cursor_reset":false,"event":"watch","head":2,"runs_dir":"/d/unlit/runs","schema":2,"store_id":"s-1"}\n'


def _event(gseq: int, kind: str) -> dict[str, object]:
    return {
        "seq": gseq, "ts": "2026-10-07T12:00:00Z", "run_id": "run-a", "event": kind, "story": None, "card": None,
        "phase": None, "attempt": None, "payload": {"status": "started"}, "gseq": gseq,
    }


def _event_line(gseq: int, kind: str) -> str:
    return (
        f'{{"attempt":null,"card":null,"event":"{kind}","gseq":{gseq},"payload":{{"status":"started"}},"phase":null,'
        f'"run_id":"run-a","seq":{gseq},"story":null,"ts":"2026-10-07T12:00:00Z"}}\n'
    )


ONE, TWO = _event(1, "run_upsert"), _event(2, "story_upsert")
ONE_LINE, TWO_LINE = _event_line(1, "run_upsert"), _event_line(2, "story_upsert")
UNDECODABLE = "Expecting value: line 1 column 1 (char 0)"


def _lines(*items: object, then: BaseException | None = None):
    def answer(cmd: WatchEvents) -> WatchFollowing:
        def lines():
            yield from items
            if then is not None:
                raise then
        return WatchFollowing(HELLO, lines())
    return answer


@pytest.mark.parametrize("answer, extra, code, out, err", [
    pytest.param(_lines(ONE, TWO), [], 0, HELLO_LINE + ONE_LINE + TWO_LINE, "", id="hello-then-lines"),
    pytest.param(_lines(ONE, TWO), ["--pretty"], 0, HELLO_LINE + ONE_LINE + TWO_LINE, "", id="pretty-changes-no-stream-byte"),
    pytest.param(
        _lines(ONE, WatchBroken("ValueError", UNDECODABLE), TWO), [], 3, HELLO_LINE + ONE_LINE, f"unlit watch: {UNDECODABLE}\n",
        id="broken",
    ),
    pytest.param(_lines(ONE, then=KeyboardInterrupt()), [], 0, HELLO_LINE + ONE_LINE, "", id="ctrl-c"),
    pytest.param(_lines(then=BrokenPipeError()), [], 0, HELLO_LINE, "", id="closed-pipe-after-hello"),
])
def test_watch_streams(client, answer, extra, code, out, err):
    result = client(runstore=Mock(watch=answer))(["watch", "--all", "--follow", *extra])
    assert (result.exit_code, result.stdout, result.stderr) == (code, out, err)


@pytest.mark.parametrize("option", ["--since", "--since-seq"])
def test_a_non_integer_is_a_usage_error_in_ams_words(client, option):
    runstore = Mock()

    result = client(runstore=runstore)(["watch", "--all", option, "abc"])

    shown = " ".join(result.output.replace("│", " ").split())
    assert (
        result.exit_code, runstore.watch.called, "Input should be" in shown,
        f"Invalid value for '{option}': 'abc' is not a valid int." in shown,
    ) == (2, False, False, True)


def test_the_optional_run_id_is_bracketed_once_in_the_usage(client):
    shown = " ".join(client()(["watch", "--help"]).stdout.split())

    assert ("watch [OPTIONS] [RUN_ID]" in shown, "[[RUN_ID]]" in shown) == (True, False)
