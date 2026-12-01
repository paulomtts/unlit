"""The verify group of the steps seam: one case per test of `am`'s `tests/steps/test_verify.py` it can carry."""

import hashlib
import shlex

from tests.scenario.steps_builders import (
    CASE,
    FINE,
    PYTHON,
    R0,
    RE,
    call,
    capture,
    case,
    check,
    chmod,
    command_runner,
    contains,
    encoded,
    env,
    equals,
    err,
    mkdir,
    obs,
    path,
    path_prepend,
    raise_answer,
    repo,
    result_answer,
    ret,
    same_as,
    snapshot,
    tuple_of,
    write,
)

C = CASE
"""The case folder, the worktree of most cases."""

L = f"{CASE}/logs"
"""The case's log folder."""

WT = f"{CASE}/wt"
"""The case's worktree folder, for the tests that make one."""

R = f"{CASE}/repo"
"""The case's repository."""

BIN = f"{CASE}/bin"
"""The folder of executables a case puts in front of `PATH`."""

NO_ARG = object()
"""Marks an argument `RS` leaves out."""

PROBE = "import json, os; print(json.dumps({k: os.environ.get(k) for k in ('AM_RUN_ID', 'AM_CARD_ID', 'AM_TEST_SENTINEL', 'PATH')}))"
"""The pin's child that prints the four variables its tests read, as JSON."""

PROBE_PATH = "/usr/bin:/bin"
"""The `PATH` a probe case sets, so the probe's answer holds no machine path."""

ONE_HEADER = r"(?s)(?:(?!==> ).)*==> (?:(?!==> ).)*"
"""A text holding `==> ` exactly once."""


def py(script: str) -> str:
    """The command string `<python> -c <script>`, the script shell-quoted (the test's `_py`)."""
    return f"{PYTHON} -c {shlex.quote(script)}"


def RS(commands: object, worktree: object = C, explore: object = NO_ARG, runner: dict | None = None, **named: object) -> dict:
    """`run_suite(commands=..., worktree=...)` with `explore` when given, a runner built from `runner`, and `named`."""
    args: dict = {"commands": commands, "worktree": worktree, **named}
    if explore is not NO_ARG:
        args["explore"] = explore
    return call("run_suite", runner=runner, **args)


def Rx(code: int, out: str, error: str) -> dict:
    """A two-parameter runner under which every command answers `code`, `out` and `error`."""
    return command_runner(answers=(result_answer([], code, out, error),))


def green(command: object, tail: str) -> dict:
    """A green row of `verified`."""
    return {"command": command, "ok": True, "tail": tail}


def red(command: object, code: int, tail: str) -> dict:
    """A red row of `verified`."""
    return {"command": command, "ok": False, "exit_code": code, "tail": tail}


def ran(index: int, *argvs: list[str], cwd: str = C, overlay: object = "absent") -> dict:
    """Call `index`'s runner got exactly these argvs, each in `cwd` with the env `overlay`."""
    return equals(obs("command_calls", str(index)), [{"argv": argv, "cwd": cwd, "env": overlay} for argv in argvs])


def nothing_ran(index: int) -> dict:
    """Call `index`'s runner was never called."""
    return equals(obs("command_calls", str(index)), [])


def passed(index: int, value: bool = True) -> dict:
    """Call `index`'s result says `passed` is `value`."""
    return equals(ret(index, "passed"), value)


def commands_of(index: int, *commands: object) -> list[dict]:
    """Call `index`'s `verified` rows are exactly these commands, in order."""
    return [check(ret(index, "verified"), "length", value=len(commands))] + [
        equals(ret(index, "verified", row, "command"), command) for row, command in enumerate(commands)
    ]


def tool(name: str) -> list[dict]:
    """An executable `name` in `BIN`, put in front of `PATH` (the pin's patched `shutil.which`)."""
    return [write(f"{BIN}/{name}", "#!/bin/sh\n"), chmod(f"{BIN}/{name}", 493)]


def logs(stdout: str, stderr: str) -> list[dict]:
    """`L/stdout.log` and `L/stderr.log` hold exactly these texts."""
    return [equals(obs("files", f"{L}/stdout.log"), stdout), equals(obs("files", f"{L}/stderr.log"), stderr)]


LOG_FILES = {"files": [f"{L}/stdout.log", f"{L}/stderr.log"]}
"""The observation of both logs."""


def marker(name: str) -> str:
    """The path of a marker file in the case folder."""
    return f"{CASE}/{name}"


def write_marker(name: str, then: str = "") -> str:
    """A command that writes `ran` to the marker `name` (then runs `then`)."""
    return py(f"open({marker(name)!r}, 'w').write('ran'){then}")


def probe_case(name: str, inherited: dict, overlay: object, checks: list[dict], observe: dict | None = None) -> dict:
    """`run_command([<python>, -c, PROBE], C[, env=overlay])` under the `inherited` variables and `PROBE_PATH`."""
    args: dict = {"argv": [PYTHON, "-c", PROBE], "cwd": C}
    if overlay is not None:
        args["env"] = overlay
    do = [env(PATH=PROBE_PATH, **inherited), call("run_command", **args)]
    return case("verify", name, do, ["returned"], [equals(ret(0, "exit_code"), 0), *checks], observe)


def seen(name: str, value: str | None) -> dict:
    """The probe's JSON shows the variable `name` as `value`."""
    shown = "null" if value is None else f'"{value}"'
    return contains(ret(0, "stdout"), f'"{name}": {shown}')


def ids_probe(target: str) -> str:
    """A command writing the two ids it sees, as JSON, to `target`."""
    return py(
        "import json, os, pathlib; "
        f"pathlib.Path({target!r}).write_text(json.dumps("
        "{k: os.environ.get(k) for k in ('AM_RUN_ID', 'AM_CARD_ID')}))"
    )


UV_EXPLORE = {"verification": {"fullSuite": ["uv run pytest"], "typecheck": "uv run mypy", "lint": ["uv run ruff check"]}}
"""The explore of `typecheck_and_lint_run_after_the_suite_in_order`."""

NONE_LIKE = [
    "none",
    "None",
    "NONE (CLAUDE.md: there is no separate lint or typecheck command)",
    "none - this repo has no typecheck",
    "n/a",
    "N/A: nothing to run",
    "null",
    "nil",
]
"""The pin's none-like Explore entries, in row order."""

MALFORMED = [
    ("None", None),
    ("nonsense", "nonsense"),
    ("7", 7),
    ("explore3", []),
    ("explore4", {}),
    ("explore5", {"other": {"typecheck": "uv run mypy"}}),
    ("explore6", {"verification": None}),
    ("explore7", {"verification": "uv run mypy"}),
    ("explore8", {"verification": ["uv run mypy"]}),
    ("explore9", {"verification": {}}),
    ("explore10", {"verification": {"typecheck": None, "lint": None}}),
]
"""The pin's malformed or absent explores, by pin id."""

WRONG_TYPE = [
    {"typecheck": "", "lint": [7]},
    {"typecheck": "", "lint": ["uv run ruff check", ["ruff", 7]]},
    {"typecheck": 7, "lint": []},
    {"typecheck": "", "lint": 7},
    {"typecheck": "", "lint": "uv run ruff check"},
    {"typecheck": "uv run 'mypy", "lint": []},
]
"""The pin's wrong-type verifications, in row order."""

OVERLAYS = [
    ({"card": "c-1"}, {"AM_CARD_ID": "c-1"}),
    ({"run_id": "r-1"}, {"AM_RUN_ID": "r-1"}),
    ({"run_id": "", "card": "c-1"}, {"AM_CARD_ID": "c-1"}),
    ({"run_id": "r-1", "card": "   "}, {"AM_RUN_ID": "r-1"}),
]
"""The pin's ids and the overlay each gives, in row order."""

BLANK_IDS = [{"run_id": "", "card": ""}, {"run_id": "   ", "card": "\t"}, {"run_id": None, "card": "  "}]
"""The pin's blank ids, in row order."""

NON_STRING_IDS = [
    ("card_123", "card", 123, "123"),
    ("run_id_value1", "run_id", ["r-1"], "['r-1']"),
    ("card_c_1", "card", encoded("c-1"), "b'c-1'"),
]
"""The pin's non-string ids: pin id, name, value, and the value's repr."""

SIGNALS = [("SIGKILL", -9), ("SIGTERM", -15), ("SIGSEGV", -11)]
"""The pin's signal rows."""

NOISY_E = "\x1b[31m" + "E" * 400 + "\x1b[0m"
"""The ANSI-coloured over-long stderr of `ansi_colour_and_over_long_lines_are_flattened_in_the_result`."""

NOISY_P = "\x1b[32m" + "P" * 5000 + "\x1b[0m"
"""The ANSI-coloured over-long stdout of `the_exit_code_survives_over_long_and_ansi_stream_content`."""

HUGE = py("import sys; sys.stdout.write('y' * 200000)")
"""The command of `a_huge_output_is_logged_in_full`."""

HUGE_LOG = f"==> {HUGE} (exit 0)\n" + "y" * 200000 + "\n"
"""The stdout log `a_huge_output_is_logged_in_full` expects."""

RED_STREAMS = py(
    "import sys; sys.stdout.write('A' * 700 + '\\nline two\\n7 passed\\n'); sys.stderr.write('E first\\nE second\\n'); raise SystemExit(1)"
)
"""The red command of `a_red_commands_full_streams_are_logged_verbatim_under_its_header`."""

TWO_RESULTS = [py("print('ok')"), py("print('bad'); raise SystemExit(1)")]
"""A green then a red command."""

FAILING_TYPECHECK = py("import sys; sys.stderr.write('error: 2 type errors\\n'); sys.exit(1)")
"""The typecheck of `a_failing_typecheck_fails_the_suite_and_stops_lint`."""

FIRST_LINT = py("print('E501 line too long'); raise SystemExit(1)")
"""The failing lint of `a_failing_lint_after_a_green_typecheck_names_the_lint_command`."""

ENGINE_LINT = write_marker("lint-ran.txt", "; print('clean')")
"""The lint of `the_engine_binds_the_real_explore_dump_into_the_run`."""

ENGINE_DUMP = {
    "refused": False,
    "reason": None,
    "summary": "verify runs Explore's typecheck and lint",
    "verification": {"full_suite": [py("raise SystemExit(9)")], "typecheck": py("print('0 errors')"), "lint": [ENGINE_LINT]},
}
"""`ExploreResult(...).model_dump(mode="json")` of `the_engine_binds_the_real_explore_dump_into_the_run`, as a literal."""


def _helpers() -> list[dict]:
    """The cases of the pure helpers, `last_line` to `exit_label`."""
    return [
        case(
            "verify",
            "last_line_is_the_last_non_empty_trimmed_line",
            [call("last_line", text="mise tools: python@3.12\n  42 passed  \n\n")],
            ["returned"],
            [equals(ret(0), "42 passed")],
        ),
        case(
            "verify",
            "last_line_is_empty_for_empty_whitespace_and_none",
            [call("last_line", text=""), call("last_line", text="   \n\t\n"), call("last_line", text=None)],
            ["returned"] * 3,
            [equals(ret(0), ""), equals(ret(1), ""), equals(ret(2), "")],
        ),
        case(
            "verify",
            "last_line_drops_the_carriage_return_of_crlf_output",
            [call("last_line", text="first\r\nsecond\r\n")],
            ["returned"],
            [equals(ret(0), "second")],
        ),
        case(
            "verify",
            "plain_text_strips_ansi_sequences_and_control_characters",
            [call("plain_text", text="\x1b[31mred\x1b[0m\tfail\x07")],
            ["returned"],
            [equals(ret(0), "red fail")],
        ),
        case(
            "verify",
            "plain_text_truncates_past_the_cap_with_one_ellipsis",
            [
                call("plain_text", text="x" * 301, max_chars=300),
                call("plain_text", text="x" * 300, max_chars=300),
                call("plain_text", text="y" * 400),
            ],
            ["returned"] * 3,
            [equals(ret(0), "x" * 300 + "…"), equals(ret(1), "x" * 300), equals(ret(2), "y" * 300 + "…")],
        ),
        case("verify", "plain_text_is_the_empty_string_for_none", [call("plain_text", text=None)], ["returned"], [equals(ret(0), "")]),
        case(
            "verify",
            "command_diagnostic_prefers_the_last_stderr_line",
            [call("command_diagnostic", stdout="out line", stderr="boom: failed\n", fallback="fallback")],
            ["returned"],
            [equals(ret(0), "boom: failed")],
        ),
        case(
            "verify",
            "command_diagnostic_falls_back_to_stdout_when_stderr_is_blank",
            [call("command_diagnostic", stdout="banner\nERROR: 3 lint problems\n", stderr="  \n", fallback="fallback")],
            ["returned"],
            [equals(ret(0), "ERROR: 3 lint problems")],
        ),
        case(
            "verify",
            "command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank",
            [call("command_diagnostic", stdout="", stderr="", fallback="./gate.sh exited with code 2")],
            ["returned"],
            [equals(ret(0), "./gate.sh exited with code 2")],
        ),
        case(
            "verify",
            "command_diagnostic_never_returns_an_empty_string",
            [
                call("command_diagnostic", stdout="", stderr="", fallback="   "),
                call("command_diagnostic", stdout=None, stderr=None, fallback=None),
            ],
            ["returned"] * 2,
            [equals(ret(0), "no output"), equals(ret(1), "no output")],
        ),
        *[
            case(
                "verify",
                f"exit_label_formats_codes_verbatim_{code}",
                [call("exit_label", exit_code=code)],
                ["returned"],
                [equals(ret(0), f"exit {code}")],
            )
            for code in (1, 2, 300)
        ],
        *[
            case(
                "verify",
                f"exit_label_names_the_signal_of_a_negative_code_{name}",
                [call("exit_label", exit_code=code)],
                ["returned"],
                [equals(ret(0), f"exit {code} (signal {name})")],
            )
            for name, code in SIGNALS
        ],
        case(
            "verify",
            "exit_label_falls_back_to_the_bare_number_for_an_unknown_signal",
            [call("exit_label", exit_code=-200)],
            ["returned"],
            [equals(ret(0), "exit -200 (signal 200)")],
        ),
    ]


def _real_runs() -> list[dict]:
    """The cases that run real commands through `run_suite`, from a single green command to a killed one."""
    stderr_red = py("import sys; sys.stderr.write('AssertionError: boom\\n'); sys.exit(1)")
    stdout_red = py("print('ERROR: 3 lint problems'); raise SystemExit(2)")
    stop_red = py("raise SystemExit(1)")
    silent = py("raise SystemExit(3)")
    green_looking = py("print('7 passed'); raise SystemExit(1)")
    killed = py("import os, signal; os.kill(os.getpid(), signal.SIGKILL)")
    single = py("print('banner'); print('7 passed')")
    one, two, three = py("print('one')"), py("print('two')"), py("print('three')")
    return [
        case(
            "verify",
            "a_single_green_command_passes_with_its_last_stdout_line",
            [RS([single])],
            ["returned"],
            [passed(0), equals(ret(0, "detail"), ""), equals(ret(0, "verified"), [green(single, "7 passed")])],
        ),
        case(
            "verify",
            "every_green_command_runs_in_order",
            [RS([one, two, three])],
            ["returned"],
            [
                passed(0),
                *commands_of(0, one, two, three),
                equals(ret(0, "verified", 0, "tail"), "one"),
                equals(ret(0, "verified", 1, "tail"), "two"),
                equals(ret(0, "verified", 2, "tail"), "three"),
            ],
        ),
        case(
            "verify",
            "commands_run_with_cwd_set_to_the_worktree",
            [mkdir(WT), RS([py("import os; print(os.path.realpath(os.getcwd()))")], WT)],
            ["returned"],
            [equals(ret(0, "verified", 0, "tail"), WT)],
        ),
        case(
            "verify",
            "an_empty_command_list_passes_with_nothing_verified",
            [RS([])],
            ["returned"],
            [equals(ret(0), {"passed": True, "verified": [], "detail": ""})],
        ),
        case(
            "verify",
            "run_suite_leaves_the_worktree_and_the_repo_untouched",
            [repo(R), capture("head", R, "rev-parse", "HEAD"), RS([py("print('green')")], R)],
            ["returned"],
            [passed(0), equals(obs("trees", R, "status"), ""), same_as(obs("trees", R, "sha"), obs("captured", "head"))],
            {"trees": [R]},
        ),
        case(
            "verify",
            "a_red_command_reports_its_stderr_line",
            [RS([stderr_red])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [red(stderr_red, 1, "exit 1 — AssertionError: boom")]),
                equals(ret(0, "detail"), f"verification failed: {stderr_red} — exit 1 — AssertionError: boom"),
            ],
        ),
        case(
            "verify",
            "a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line",
            [RS([stdout_red])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified", 0, "ok"), False),
                equals(ret(0, "verified", 0, "exit_code"), 2),
                equals(ret(0, "verified", 0, "tail"), "exit 2 — ERROR: 3 lint problems"),
                contains(ret(0, "detail"), "ERROR: 3 lint problems"),
            ],
        ),
        case(
            "verify",
            "a_red_command_stops_the_commands_after_it",
            [RS([stop_red, write_marker("second-ran.txt")])],
            ["returned"],
            [passed(0, False), *commands_of(0, stop_red), equals(obs("files", marker("second-ran.txt")), None)],
            {"files": [marker("second-ran.txt")]},
        ),
        case(
            "verify",
            "a_silent_red_command_still_carries_a_tail_and_a_detail",
            [RS([silent])],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 3 — no output"),
                equals(ret(0, "detail"), f"verification failed: {silent} — exit 3 — no output"),
            ],
        ),
        case(
            "verify",
            "undecodable_output_is_replaced_rather_than_crashing_the_step",
            [RS([py("import sys; sys.stdout.buffer.write(b'\\xff\\xfe done\\n')")])],
            ["returned"],
            [passed(0), check(ret(0, "verified", 0, "tail"), "ends_with", value="done")],
        ),
        case(
            "verify",
            "a_huge_real_output_is_capped_at_three_hundred_characters",
            [RS([py("print('z' * 5000)")])],
            ["returned"],
            [equals(ret(0, "verified", 0, "tail"), "z" * 300 + "…")],
        ),
        case(
            "verify",
            "ansi_colour_and_over_long_lines_are_flattened_in_the_result",
            [RS(["fake-linter"], runner=Rx(1, "", NOISY_E))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 1 — " + "E" * 291 + "…"),
                equals(ret(0, "detail"), f"verification failed: fake-linter — exit 1 — {'E' * 400}"),
            ],
        ),
        case(
            "verify",
            "a_red_command_with_a_green_looking_last_line_names_its_exit_code",
            [RS([green_looking])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [red(green_looking, 1, "exit 1 — 7 passed")]),
                equals(ret(0, "detail"), f"verification failed: {green_looking} — exit 1 — 7 passed"),
            ],
        ),
        case(
            "verify",
            "a_command_killed_by_a_signal_is_reported_as_that_signal",
            [RS([killed])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified", 0, "exit_code"), -9),
                equals(ret(0, "verified", 0, "tail"), "exit -9 (signal SIGKILL) — no output"),
                check(ret(0, "detail"), "ends_with", value="— exit -9 (signal SIGKILL) — no output"),
            ],
        ),
    ]


def _scripted_results() -> list[dict]:
    """The cases whose runner answers a scripted result, and the argv and launch cases after them."""
    red_first = command_runner(answers=(result_answer(["red"], 1, "1 failed\n", ""), FINE))
    unlaunchable = command_runner(answers=(raise_answer([], "FileNotFoundError"),))
    unrunnable = command_runner(answers=(raise_answer([], "PermissionError"),))
    return [
        case(
            "verify",
            "a_signal_style_code_from_the_runner_is_labelled_with_its_name",
            [RS(["fake-suite"], runner=Rx(-11, "", "Segmentation fault\n"))],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [red("fake-suite", -11, "exit -11 (signal SIGSEGV) — Segmentation fault")]),
                equals(ret(0, "detail"), "verification failed: fake-suite — exit -11 (signal SIGSEGV) — Segmentation fault"),
            ],
        ),
        case(
            "verify",
            "an_unknown_negative_code_falls_back_to_the_bare_number",
            [RS(["fake-suite"], runner=Rx(-200, "", ""))],
            ["returned"],
            [equals(ret(0, "verified", 0, "exit_code"), -200), equals(ret(0, "verified", 0, "tail"), "exit -200 (signal 200) — no output")],
        ),
        case(
            "verify",
            "the_exit_code_survives_over_long_and_ansi_stream_content",
            [RS(["fake-suite"], runner=Rx(2, NOISY_P, ""))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "exit_code"), 2),
                equals(ret(0, "verified", 0, "tail"), "exit 2 — " + "P" * 291 + "…"),
                check(ret(0, "detail"), "starts_with", value="verification failed: fake-suite — exit 2 — "),
                check(ret(0, "detail"), "length", value=601),
                check(ret(0, "detail"), "lacks", value="\x1b"),
            ],
        ),
        case(
            "verify",
            "a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code",
            [RS(["fake-suite"], runner=Rx(1, "7 passed\n", "DeprecationWarning: old API\n"))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 1 — DeprecationWarning: old API"),
                equals(ret(0, "detail"), "verification failed: fake-suite — exit 1 — DeprecationWarning: old API"),
            ],
        ),
        case(
            "verify",
            "a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail",
            [RS(["fake-suite"], runner=Rx(1, "", "boom  \r\n\r\n"))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 1 — boom"),
                equals(ret(0, "detail"), "verification failed: fake-suite — exit 1 — boom"),
            ],
        ),
        case(
            "verify",
            "an_out_of_range_positive_code_is_reported_verbatim",
            [RS(["fake-suite"], runner=Rx(300, "", "weird\n"))],
            ["returned"],
            [equals(ret(0, "verified", 0, "exit_code"), 300), equals(ret(0, "verified", 0, "tail"), "exit 300 — weird")],
        ),
        case(
            "verify",
            "a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv",
            [RS([tuple_of("fake", "suite")], runner=Rx(1, "", ""))],
            ["returned"],
            [
                equals(ret(0, "verified"), [red({"$tuple": ["fake", "suite"]}, 1, "exit 1 — no output")]),
                equals(ret(0, "detail"), "verification failed: fake suite — exit 1 — no output"),
            ],
        ),
        case(
            "verify",
            "only_the_red_row_after_green_rows_gains_an_exit_code",
            [RS(["one", "two", "red"], runner=red_first)],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [green("one", "fine"), green("two", "fine"), red("red", 1, "exit 1 — 1 failed")]),
                check(ret(0), "keys", value=["detail", "passed", "verified"]),
            ],
        ),
        case(
            "verify",
            "a_command_that_cannot_be_launched_raises_verify_error",
            [RS(["definitely-not-a-real-binary --version"], runner=unlaunchable)],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "definitely-not-a-real-binary")],
        ),
        case(
            "verify",
            "an_unrunnable_command_raises_verify_error_too",
            [RS(["./not-executable.sh"], runner=unrunnable)],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "./not-executable.sh")],
        ),
        case(
            "verify",
            "blank_and_empty_command_entries_are_skipped",
            [RS(["", "   ", "echo hi", []], runner=R0)],
            ["returned"],
            [ran(0, ["echo", "hi"]), passed(0), *commands_of(0, "echo hi")],
        ),
        case(
            "verify",
            "a_command_of_the_wrong_type_raises_before_anything_runs",
            [RS(["echo hi", 7], runner=R0), RS([["echo", 7]], runner=R0)],
            ["raised:ValueError"] * 2,
            [nothing_ran(0), nothing_ran(1)],
        ),
        case("verify", "commands_that_are_not_iterable_raise_value_error", [RS(7)], ["raised:ValueError"], []),
        case(
            "verify",
            "a_missing_relative_or_non_directory_worktree_raises",
            [
                RS(["echo hi"], "relative/path", runner=R0),
                RS(["echo hi"], f"{C}/missing", runner=R0),
                write(f"{C}/file.txt", "not a directory"),
                RS(["echo hi"], f"{C}/file.txt", runner=R0),
            ],
            ["raised:ValueError"] * 3,
            [nothing_ran(0), nothing_ran(1), nothing_ran(2)],
        ),
        case(
            "verify",
            "a_command_string_is_split_into_argv_and_never_handed_to_a_shell",
            [RS(["uv run pytest -k 'not slow' > /var/out"], runner=R0)],
            ["returned"],
            [ran(0, ["uv", "run", "pytest", "-k", "not slow", ">", "/var/out"])],
        ),
        case(
            "verify",
            "shell_metacharacters_are_not_interpreted_by_a_real_process",
            [RS([f"{py('print(1)')} ; touch {marker('shell-ran.txt')}"])],
            ["returned"],
            [passed(0), equals(obs("files", marker("shell-ran.txt")), None)],
            {"files": [marker("shell-ran.txt")]},
        ),
        case(
            "verify",
            "argv_sequences_and_a_path_worktree_are_accepted",
            [RS(tuple_of(tuple_of("echo", "hi")), path(C), runner=R0)],
            ["returned"],
            [ran(0, ["echo", "hi"]), equals(ret(0, "verified", 0, "command"), {"$tuple": ["echo", "hi"]}), passed(0)],
        ),
    ]


def _explore() -> list[dict]:
    """The cases of Explore's typecheck and lint."""
    pytest_argv, mypy_argv, ruff_argv = ["uv", "run", "pytest"], ["uv", "run", "mypy"], ["uv", "run", "ruff", "check"]
    none_like = [
        case(
            "verify",
            f"a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like{row}",
            [RS(["uv run pytest"], C, {"verification": {"typecheck": text, "lint": [text, "uv run ruff check"]}}, R0)],
            ["returned"],
            [ran(0, pytest_argv, ruff_argv), passed(0), *commands_of(0, "uv run pytest", "uv run ruff check")],
        )
        for row, text in enumerate(NONE_LIKE)
    ]
    malformed = [
        case(
            "verify",
            f"a_malformed_or_absent_verification_runs_only_the_suite_{name}",
            [RS(["uv run pytest"], C, explore, R0)],
            ["returned"],
            [ran(0, pytest_argv), passed(0)],
        )
        for name, explore in MALFORMED
    ]
    wrong_type = [
        case(
            "verify",
            f"a_wrong_type_explore_entry_raises_before_anything_runs_verification{row}",
            [RS(["uv run pytest"], C, {"verification": verification}, R0)],
            ["raised:ValueError"],
            [nothing_ran(0)],
        )
        for row, verification in enumerate(WRONG_TYPE)
    ]
    snake = {
        "verification": {
            "full_suite": ["uv run pytest", "uv run pytest tests/e2e"],
            "typecheck": "uv run mypy",
            "lint": ["uv run ruff check"],
        }
    }
    two_lints = {"verification": {"typecheck": "uv run mypy", "lint": ["uv run ruff check", "uv run ruff format --check"]}}
    empty = {"verification": {"typecheck": "", "lint": []}}
    blank = {"verification": {"typecheck": "   ", "lint": ["", "  ", "uv run ruff check"]}}
    return [
        case(
            "verify",
            "typecheck_and_lint_run_after_the_suite_in_order",
            [RS(["uv run pytest"], C, UV_EXPLORE, R0)],
            ["returned"],
            [
                ran(0, pytest_argv, mypy_argv, ruff_argv),
                passed(0),
                equals(ret(0, "detail"), ""),
                equals(
                    ret(0, "verified"), [green("uv run pytest", "fine"), green("uv run mypy", "fine"), green("uv run ruff check", "fine")]
                ),
            ],
        ),
        case(
            "verify",
            "every_lint_command_runs_in_list_order",
            [RS(["uv run pytest"], C, two_lints, R0)],
            ["returned"],
            [ran(0, pytest_argv, mypy_argv, ruff_argv, ["uv", "run", "ruff", "format", "--check"])],
        ),
        case(
            "verify",
            "the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored",
            [RS(["uv run pytest"], C, snake, R0)],
            ["returned"],
            [ran(0, pytest_argv, mypy_argv, ruff_argv)],
        ),
        case(
            "verify", "no_explore_means_only_the_suite", [RS(["uv run pytest"], runner=R0)], ["returned"], [ran(0, pytest_argv), passed(0)]
        ),
        case(
            "verify",
            "an_empty_typecheck_and_empty_lint_run_only_the_suite",
            [RS(["x"], C, empty, R0), RS([], C, empty, R0)],
            ["returned"] * 2,
            [ran(0, ["x"]), passed(0), equals(ret(1), {"passed": True, "verified": [], "detail": ""})],
        ),
        case(
            "verify",
            "a_blank_typecheck_and_blank_lint_entries_are_skipped",
            [RS(["uv run pytest"], C, blank, R0)],
            ["returned"],
            [ran(0, pytest_argv, ruff_argv), *commands_of(0, "uv run pytest", "uv run ruff check")],
        ),
        *none_like,
        case(
            "verify",
            "a_real_command_that_merely_starts_with_none_letters_still_runs",
            [
                *tool("nonexistent-checker"),
                path_prepend(BIN),
                RS([], C, {"verification": {"typecheck": "nonexistent-checker --strict", "lint": []}}, R0),
            ],
            ["returned"],
            [ran(0, ["nonexistent-checker", "--strict"])],
        ),
        case(
            "verify", "a_none_like_verify_command_from_the_cli_is_still_run", [RS(["none"], C, None, R0)], ["returned"], [ran(0, ["none"])]
        ),
        *malformed,
        *wrong_type,
    ]


def _explore_runs() -> list[dict]:
    """The cases of Explore's commands run for real, the unlaunchable typecheck and the engine's binding."""
    suite, ok = py("print('5 passed')"), py("print('ok')")
    silent_typecheck = py("raise SystemExit(3)")
    zero_errors = py("print('0 errors')")
    stop_red = py("raise SystemExit(1)")
    mypy_missing = command_runner(record=True, answers=(raise_answer(["definitely-not-mypy"], "FileNotFoundError"), FINE))
    files = {"files": [marker("lint-ran.txt"), marker("second-lint-ran.txt"), marker("typecheck-ran.txt")]}
    return [
        case(
            "verify",
            "a_failing_typecheck_fails_the_suite_and_stops_lint",
            [RS([suite], C, {"verification": {"typecheck": FAILING_TYPECHECK, "lint": [write_marker("lint-ran.txt")]}})],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [green(suite, "5 passed"), red(FAILING_TYPECHECK, 1, "exit 1 — error: 2 type errors")]),
                equals(ret(0, "detail"), f"verification failed: {FAILING_TYPECHECK} — exit 1 — error: 2 type errors"),
                equals(obs("files", marker("lint-ran.txt")), None),
            ],
            files,
        ),
        case(
            "verify",
            "a_silent_failing_typecheck_still_carries_a_tail_and_a_detail",
            [RS([ok], C, {"verification": {"typecheck": silent_typecheck, "lint": []}})],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified", -1), red(silent_typecheck, 3, "exit 3 — no output")),
                check(ret(0, "detail"), "starts_with", value="verification failed:"),
                contains(ret(0, "detail"), "— exit 3 — no output"),
            ],
        ),
        case(
            "verify",
            "a_failing_lint_after_a_green_typecheck_names_the_lint_command",
            [RS([ok], C, {"verification": {"typecheck": zero_errors, "lint": [FIRST_LINT, write_marker("second-lint-ran.txt")]}})],
            ["returned"],
            [
                passed(0, False),
                check(ret(0, "verified"), "length", value=3),
                equals(ret(0, "verified", 0, "ok"), True),
                equals(ret(0, "verified", 1, "ok"), True),
                equals(ret(0, "verified", 2, "ok"), False),
                equals(ret(0, "verified", -1, "command"), FIRST_LINT),
                equals(ret(0, "verified", -1, "tail"), "exit 1 — E501 line too long"),
                equals(ret(0, "detail"), f"verification failed: {FIRST_LINT} — exit 1 — E501 line too long"),
                equals(obs("files", marker("second-lint-ran.txt")), None),
            ],
            files,
        ),
        case(
            "verify",
            "a_red_suite_command_stops_before_typecheck_runs",
            [RS([stop_red], C, {"verification": {"typecheck": write_marker("typecheck-ran.txt"), "lint": []}})],
            ["returned"],
            [passed(0, False), *commands_of(0, stop_red), equals(obs("files", marker("typecheck-ran.txt")), None)],
            files,
        ),
        case(
            "verify",
            "an_unlaunchable_typecheck_raises_verify_error",
            [
                *tool("definitely-not-mypy"),
                path_prepend(BIN),
                RS(["uv run pytest"], C, {"verification": {"typecheck": "definitely-not-mypy .", "lint": []}}, mypy_missing),
            ],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "definitely-not-mypy"), ran(0, ["uv", "run", "pytest"], ["definitely-not-mypy", "."])],
        ),
        case(
            "verify",
            "the_engine_binds_the_real_explore_dump_into_the_run",
            [RS([suite], C, ENGINE_DUMP)],
            ["returned"],
            [passed(0), *commands_of(0, suite, zero_errors, ENGINE_LINT), equals(obs("files", marker("lint-ran.txt")), "ran")],
            {"files": [marker("lint-ran.txt")]},
        ),
        case(
            "verify",
            "the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase",
            [RS([suite])],
            ["returned"],
            [equals(ret(0), {"passed": True, "verified": [green(suite, "5 passed")], "detail": ""})],
        ),
    ]


def _logged() -> list[dict]:
    """The cases of the persisted output under `log_dir`."""
    first, second = py("import sys; print('one'); sys.stderr.write('warn one\\n')"), py("print('two')")
    red_two, never = py("print('red'); raise SystemExit(2)"), py("print('never')")
    suite, typecheck, lint = py("print('suite')"), py("print('types')"), py("print('lint')")
    undecodable = py("import sys; sys.stdout.buffer.write(b'ok \\xff done\\n')")
    no_newline = command_runner(answers=(result_answer(["first"], 0, "no newline", ""), result_answer(["second"], -9, "", "killed")))
    missing = command_runner(answers=(raise_answer(["missing-cmd"], "FileNotFoundError"), result_answer([], 0, "fine\n", "warn\n")))
    always_missing = command_runner(answers=(raise_answer([], "FileNotFoundError"),))
    huge = hashlib.sha256(HUGE_LOG.encode()).hexdigest()
    return [
        case(
            "verify",
            "a_red_commands_full_streams_are_logged_verbatim_under_its_header",
            [mkdir(WT), mkdir(L), RS([RED_STREAMS], WT, log_dir=path(L))],
            ["returned"],
            [
                passed(0, False),
                *logs(
                    f"==> {RED_STREAMS} (exit 1)\n" + "A" * 700 + "\nline two\n7 passed\n",
                    f"==> {RED_STREAMS} (exit 1)\nE first\nE second\n",
                ),
            ],
            LOG_FILES,
        ),
        case(
            "verify",
            "a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order",
            [
                mkdir(WT),
                mkdir(L),
                write(f"{L}/stdout.log", "stale\n"),
                write(f"{L}/stderr.log", "stale\n"),
                RS([first, second], WT, log_dir=path(L)),
            ],
            ["returned"],
            [
                passed(0),
                *logs(
                    f"==> {first} (exit 0)\none\n==> {second} (exit 0)\ntwo\n", f"==> {first} (exit 0)\nwarn one\n==> {second} (exit 0)\n"
                ),
            ],
            LOG_FILES,
        ),
        case(
            "verify",
            "a_command_after_a_red_one_never_runs_and_gets_no_section",
            [mkdir(WT), mkdir(L), RS([red_two, never], WT, log_dir=path(L))],
            ["returned"],
            [
                *logs(f"==> {red_two} (exit 2)\nred\n", f"==> {red_two} (exit 2)\n"),
                check(obs("files", f"{L}/stdout.log"), "matches", value=ONE_HEADER),
                check(obs("files", f"{L}/stderr.log"), "matches", value=ONE_HEADER),
            ],
            LOG_FILES,
        ),
        case(
            "verify",
            "no_log_dir_writes_nothing_and_returns_the_same_result",
            [
                mkdir(WT),
                mkdir(L),
                mkdir(f"{C}/data"),
                env(XDG_DATA_HOME=f"{C}/data"),
                snapshot("before", "<data>"),
                RS(TWO_RESULTS, WT),
                snapshot("after", "<data>"),
                RS(TWO_RESULTS, WT, log_dir=path(L)),
            ],
            ["returned"] * 2,
            [
                equals(obs("dirs", WT), []),
                same_as(obs("snapshots", "after"), obs("snapshots", "before")),
                same_as(ret(1), ret(0)),
                check(ret(1), "keys", value=["detail", "passed", "verified"]),
            ],
            {"dirs": [WT]},
        ),
        case(
            "verify",
            "a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own",
            [mkdir(L), RS(["first", "second"], runner=no_newline, log_dir=path(L))],
            ["returned"],
            logs(
                "==> first (exit 0)\nno newline\n==> second (exit -9 (signal SIGKILL))\n",
                "==> first (exit 0)\n==> second (exit -9 (signal SIGKILL))\nkilled\n",
            ),
            LOG_FILES,
        ),
        case(
            "verify",
            "an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it",
            [mkdir(L), RS(["ok-cmd", "missing-cmd"], runner=missing, log_dir=path(L))],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "missing-cmd"), *logs("==> ok-cmd (exit 0)\nfine\n", "==> ok-cmd (exit 0)\nwarn\n")],
            LOG_FILES,
        ),
        case(
            "verify",
            "an_unlaunchable_first_command_leaves_both_logs_present_and_empty",
            [mkdir(L), RS(["missing-cmd"], runner=always_missing, log_dir=path(L))],
            ["raised:VerifyError"],
            logs("", ""),
            LOG_FILES,
        ),
        case(
            "verify",
            "explore_typecheck_and_lint_get_sections_after_the_suite",
            [mkdir(WT), mkdir(L), RS([suite], WT, {"verification": {"typecheck": typecheck, "lint": [lint]}}, log_dir=path(L))],
            ["returned"],
            logs(
                f"==> {suite} (exit 0)\nsuite\n==> {typecheck} (exit 0)\ntypes\n==> {lint} (exit 0)\nlint\n",
                f"==> {suite} (exit 0)\n==> {typecheck} (exit 0)\n==> {lint} (exit 0)\n",
            ),
            LOG_FILES,
        ),
        case(
            "verify",
            "a_huge_output_is_logged_in_full",
            [mkdir(WT), mkdir(L), RS([HUGE], WT, log_dir=path(L))],
            ["returned"],
            [passed(0), equals(obs("digests", f"{L}/stdout.log"), {"length": len(HUGE_LOG), "sha256": huge})],
            {"digests": [f"{L}/stdout.log"]},
        ),
        case(
            "verify",
            "undecodable_output_is_logged_with_replacement_characters",
            [mkdir(WT), mkdir(L), RS([undecodable], WT, log_dir=path(L))],
            ["returned"],
            [equals(obs("files", f"{L}/stdout.log"), f"==> {undecodable} (exit 0)\nok � done\n")],
            LOG_FILES,
        ),
        case(
            "verify",
            "an_unwritable_log_dir_raises_before_any_command_runs",
            [RS(["uv run pytest"], runner=R0, log_dir=path(f"{C}/absent"))],
            ["raised:FileNotFoundError"],
            [nothing_ran(0), contains(err(0, "message"), f"{C}/absent/stdout.log")],
        ),
    ]


def _ids() -> list[dict]:
    """The cases of `AM_RUN_ID` and `AM_CARD_ID` in a command's environment."""
    both = {"AM_RUN_ID": "r-1", "AM_CARD_ID": "c-1"}
    stale = {"AM_RUN_ID": "stale", "AM_CARD_ID": "stale"}
    overlay_7 = {"AM_RUN_ID": "run-7", "AM_CARD_ID": "e2efd21d"}
    explore = {"verification": {"typecheck": "mypy .", "lint": ["ruff check ."]}}
    with_ids, without_ids = marker("with-ids.json"), marker("without-ids.json")
    overlays = [
        case(
            "verify",
            f"the_overlay_holds_only_the_present_ids_ids{row}_overlay{row}",
            [RS(["a"], runner=RE, **ids)],
            ["returned"],
            [ran(0, ["a"], overlay=overlay)],
        )
        for row, (ids, overlay) in enumerate(OVERLAYS)
    ]
    blanks = [
        case("verify", f"blank_ids_count_as_absent_ids{row}", [RS(["a"], runner=R0, **ids)], ["returned"], [passed(0), ran(0, ["a"])])
        for row, ids in enumerate(BLANK_IDS)
    ]
    non_strings = [
        case(
            "verify",
            f"a_non_string_id_raises_before_anything_runs_{name}",
            [RS(["a"], runner=RE, **{key: value})],
            ["raised:ValueError"],
            [nothing_ran(0), contains(err(0, "message"), key), contains(err(0, "message"), shown)],
        )
        for name, key, value, shown in NON_STRING_IDS
    ]
    return [
        probe_case(
            "run_command_overlays_both_ids_on_the_inherited_environment",
            {"AM_TEST_SENTINEL": "kept", "AM_RUN_ID": None, "AM_CARD_ID": None},
            both,
            [
                seen("AM_RUN_ID", "r-1"),
                seen("AM_CARD_ID", "c-1"),
                seen("AM_TEST_SENTINEL", "kept"),
                seen("PATH", PROBE_PATH),
                equals(obs("environ", "PATH"), PROBE_PATH),
            ],
            {"environ": ["PATH"]},
        ),
        probe_case(
            "run_command_overlay_replaces_a_stale_inherited_id",
            {**stale, "AM_TEST_SENTINEL": "kept"},
            both,
            [seen("AM_RUN_ID", "r-1"), seen("AM_CARD_ID", "c-1"), seen("AM_TEST_SENTINEL", "kept")],
        ),
        probe_case(
            "run_command_without_env_never_leaks_an_inherited_id",
            {**stale, "AM_TEST_SENTINEL": "kept"},
            None,
            [
                seen("AM_RUN_ID", None),
                seen("AM_CARD_ID", None),
                seen("AM_TEST_SENTINEL", "kept"),
                seen("PATH", PROBE_PATH),
                equals(obs("environ", "PATH"), PROBE_PATH),
            ],
            {"environ": ["PATH"]},
        ),
        probe_case(
            "run_command_overlay_with_one_id_still_drops_the_other_inherited_one",
            stale,
            {"AM_CARD_ID": "c-1"},
            [seen("AM_RUN_ID", None), seen("AM_CARD_ID", "c-1")],
        ),
        probe_case(
            "run_command_does_not_change_the_parents_environment",
            {"AM_RUN_ID": "outer", "AM_CARD_ID": None},
            both,
            [equals(obs("environ", "AM_RUN_ID"), "outer"), equals(obs("environ", "AM_CARD_ID"), None)],
            {"environ": ["AM_RUN_ID", "AM_CARD_ID"]},
        ),
        case(
            "verify",
            "both_ids_reach_every_planned_command_including_explore_extras",
            [*tool("mypy"), *tool("ruff"), path_prepend(BIN), RS(["uv run pytest"], C, explore, RE, run_id="run-7", card="e2efd21d")],
            ["returned"],
            [passed(0), ran(0, ["uv", "run", "pytest"], ["mypy", "."], ["ruff", "check", "."], overlay=overlay_7)],
        ),
        case(
            "verify",
            "no_ids_call_a_strict_two_parameter_runner_exactly_as_before",
            [RS(["a b", "c"], runner=R0)],
            ["returned"],
            [passed(0), ran(0, ["a", "b"], ["c"])],
        ),
        *overlays,
        *blanks,
        *non_strings,
        case(
            "verify",
            "a_non_string_id_raises_before_the_logs_are_started",
            [mkdir(L), RS(["a"], runner=RE, log_dir=path(L), run_id=7)],
            ["raised:ValueError"],
            [nothing_ran(0), equals(obs("dirs", L), [])],
            {"dirs": [L]},
        ),
        case(
            "verify",
            "ids_do_not_change_the_result_or_the_logs",
            [
                mkdir(WT),
                mkdir(f"{C}/plain"),
                mkdir(f"{C}/ids"),
                RS(TWO_RESULTS, WT, log_dir=path(f"{C}/plain")),
                RS(TWO_RESULTS, WT, log_dir=path(f"{C}/ids"), run_id="r-1", card="c-1"),
            ],
            ["returned"] * 2,
            [
                same_as(ret(1), ret(0)),
                same_as(obs("files", f"{C}/ids/stdout.log"), obs("files", f"{C}/plain/stdout.log")),
                same_as(obs("files", f"{C}/ids/stderr.log"), obs("files", f"{C}/plain/stderr.log")),
            ],
            {"files": [f"{C}/{folder}/{log}" for folder in ("plain", "ids") for log in ("stdout.log", "stderr.log")]},
        ),
        case(
            "verify",
            "the_default_runner_exports_both_ids_to_a_real_command",
            [env(**stale), mkdir(WT), RS([ids_probe(with_ids)], WT, run_id="run-7", card="e2efd21d"), RS([ids_probe(without_ids)], WT)],
            ["returned"] * 2,
            [
                passed(0),
                passed(1),
                equals(obs("files", with_ids), '{"AM_RUN_ID": "run-7", "AM_CARD_ID": "e2efd21d"}'),
                equals(obs("files", without_ids), '{"AM_RUN_ID": null, "AM_CARD_ID": null}'),
            ],
            {"files": [with_ids, without_ids]},
        ),
    ]


VERIFY_CASES: list[dict] = [*_helpers(), *_real_runs(), *_scripted_results(), *_explore(), *_explore_runs(), *_logged(), *_ids()]
"""Every verify case, in the order of the pin's tests."""
