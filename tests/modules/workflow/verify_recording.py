"""The `verify` cases of the steps seam recording (`tests/scenario/recordings/seams/steps.json`) as their replay reads
them.

The recording is read from `tests/scenario/` and never written.
"""

import json
import shlex
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import pytest

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "steps.json"
"""The steps' seam recording, as `am` made it."""

PURE_CALLS = frozenset({"last_line", "plain_text", "command_diagnostic", "exit_label"})
"""The output-reading functions a pure `verify` case calls."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `given["do"]` is the list of steps, `returned` one entry per step."""

    id: str
    call: str
    given: dict[str, Any]
    returned: Any
    raised: dict[str, str] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(
    Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"] if entry["call"] == "verify"
)
"""Every case of the recording whose `call` is `verify`, in recording order."""


def is_pure(case: Case) -> bool:
    """Whether every step of `case` is a `{"call", "args"}` step naming one of `PURE_CALLS`, and it has a step."""
    steps = case.given.get("do") or []
    return bool(steps) and all(set(step) == {"call", "args"} and step["call"] in PURE_CALLS for step in steps)


def pure_cases() -> list[pytest.ParameterSet]:
    """A `pytest.param` of each pure case, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in CASES if is_pure(case)]


TRANSLATION = (("AM_RUN_ID", "UNLIT_RUN_ID"), ("AM_CARD_ID", "UNLIT_CARD_ID"))
"""The two words `unlit` renames in a recorded value: the id variables a verification command reads."""


def translate(value: Any) -> Any:
    """`value` with every string and key holding `AM_RUN_ID` or `AM_CARD_ID` renamed as `TRANSLATION` says; every other
    word, `AM_TEST_SENTINEL` included, unchanged."""
    if isinstance(value, str):
        for old, new in TRANSLATION:
            value = value.replace(old, new)
        return value
    if isinstance(value, list):
        return [translate(item) for item in value]
    if isinstance(value, dict):
        return {translate(key): translate(item) for key, item in value.items()}
    return value


TRANSLATED: tuple[Case, ...] = tuple(
    replace(case, given=translate(case.given), returned=translate(case.returned), observed=translate(case.observed))
    for case in CASES
)
"""Every case of `CASES`, its `given`, `returned` and `observed` translated."""


def _calls(case: Case) -> set[str]:
    return {step["call"] for step in case.given["do"] if "call" in step}


def is_suite(case: Case) -> bool:
    """Whether `case` calls `run_suite` and never `run_command`."""
    return "run_suite" in _calls(case) and "run_command" not in _calls(case)


def is_command(case: Case) -> bool:
    """Whether `case` calls `run_command`."""
    return "run_command" in _calls(case)


def suite_cases() -> list[pytest.ParameterSet]:
    """A `pytest.param` of each translated case that `is_suite`, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in TRANSLATED if is_suite(case)]


def command_cases() -> list[pytest.ParameterSet]:
    """A `pytest.param` of each translated case that `is_command`, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in TRANSLATED if is_command(case)]


def expand(value: Any, masks: dict[str, str]) -> Any:
    """`value` with each mask of `masks` (`"<case>"`, `"<python>"`) replaced in every string and key."""
    if isinstance(value, str):
        for mask, text in masks.items():
            value = value.replace(mask, text)
        return value
    if isinstance(value, list):
        return [expand(item, masks) for item in value]
    if isinstance(value, dict):
        return {expand(key, masks): expand(item, masks) for key, item in value.items()}
    return value


def build(value: Any) -> Any:
    """A recorded argument as Python: `{"$path": p}` is `Path(p)`, `{"$tuple": [...]}` a tuple, `{"$bytes": s}`
    `s.encode()`; lists and other mappings are built item by item."""
    if isinstance(value, dict):
        if set(value) == {"$path"}:
            return Path(value["$path"])
        if set(value) == {"$tuple"}:
            return tuple(build(item) for item in value["$tuple"])
        if set(value) == {"$bytes"}:
            return value["$bytes"].encode()
        return {key: build(item) for key, item in value.items()}
    if isinstance(value, list):
        return [build(item) for item in value]
    return value


def plain(value: Any) -> Any:
    """An answer as the recording writes it: a tuple is `{"$tuple": [...]}`; lists and mappings item by item."""
    if isinstance(value, tuple):
        return {"$tuple": [plain(item) for item in value]}
    if isinstance(value, list):
        return [plain(item) for item in value]
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    return value


@dataclass(frozen=True)
class Run:
    """What one recorded verification command gives when it runs: its exit code and streams (masked), the folder it ran
    in (masked), the id overlay its case hands it, and the files it writes (masked path to text)."""

    exit_code: int
    stdout: str = ""
    stderr: str = ""
    cwd: str = "<case>"
    overlay: dict[str, str] | None = None
    writes: dict[str, str] = field(default_factory=dict)


def py(code: str) -> str:
    """The recorded text of a `<python> -c <code>` command."""
    return "<python> -c " + shlex.quote(code)


def _ids_probe(name: str) -> str:
    return py(
        f"import json, os, pathlib; pathlib.Path('<case>/{name}').write_text(json.dumps({{k: os.environ.get(k) for k in "
        "('UNLIT_RUN_ID', 'UNLIT_CARD_ID')}))"
    )


RUNS: dict[str, Run] = {
    py("print('banner'); print('7 passed')"): Run(0, "banner\n7 passed\n"),
    py("print('one')"): Run(0, "one\n"),
    py("print('two')"): Run(0, "two\n"),
    py("print('three')"): Run(0, "three\n"),
    py("import os; print(os.path.realpath(os.getcwd()))"): Run(0, "<case>/wt\n", cwd="<case>/wt"),
    py("print('green')"): Run(0, "green\n", cwd="<case>/repo"),
    py("import sys; sys.stderr.write('AssertionError: boom\\n'); sys.exit(1)"): Run(1, "", "AssertionError: boom\n"),
    py("print('ERROR: 3 lint problems'); raise SystemExit(2)"): Run(2, "ERROR: 3 lint problems\n"),
    py("raise SystemExit(1)"): Run(1),
    py("open('<case>/second-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/second-ran.txt": "ran"}),
    py("raise SystemExit(3)"): Run(3),
    py("import sys; sys.stdout.buffer.write(b'\\xff\\xfe done\\n')"): Run(0, "�� done\n"),
    py("print('z' * 5000)"): Run(0, "z" * 5000 + "\n"),
    py("print('7 passed'); raise SystemExit(1)"): Run(1, "7 passed\n"),
    py("import os, signal; os.kill(os.getpid(), signal.SIGKILL)"): Run(-9),
    py("print(1)") + " ; touch <case>/shell-ran.txt": Run(0, "1\n"),
    py("print('5 passed')"): Run(0, "5 passed\n"),
    py("import sys; sys.stderr.write('error: 2 type errors\\n'); sys.exit(1)"): Run(1, "", "error: 2 type errors\n"),
    py("open('<case>/lint-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/lint-ran.txt": "ran"}),
    py("print('ok')"): Run(0, "ok\n"),
    py("print('0 errors')"): Run(0, "0 errors\n"),
    py("print('E501 line too long'); raise SystemExit(1)"): Run(1, "E501 line too long\n"),
    py("open('<case>/second-lint-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/second-lint-ran.txt": "ran"}),
    py("open('<case>/typecheck-ran.txt', 'w').write('ran')"): Run(0, writes={"<case>/typecheck-ran.txt": "ran"}),
    py("open('<case>/lint-ran.txt', 'w').write('ran'); print('clean')"): Run(
        0, "clean\n", writes={"<case>/lint-ran.txt": "ran"}
    ),
    py(
        "import sys; sys.stdout.write('A' * 700 + '\\nline two\\n7 passed\\n'); sys.stderr.write('E first\\nE second\\n'); "
        "raise SystemExit(1)"
    ): Run(1, "A" * 700 + "\nline two\n7 passed\n", "E first\nE second\n", cwd="<case>/wt"),
    py("import sys; print('one'); sys.stderr.write('warn one\\n')"): Run(0, "one\n", "warn one\n", cwd="<case>/wt"),
    py("print('red'); raise SystemExit(2)"): Run(2, "red\n", cwd="<case>/wt"),
    py("print('never')"): Run(0, "never\n", cwd="<case>/wt"),
    py("print('bad'); raise SystemExit(1)"): Run(1, "bad\n", cwd="<case>/wt"),
    py("print('suite')"): Run(0, "suite\n", cwd="<case>/wt"),
    py("print('types')"): Run(0, "types\n", cwd="<case>/wt"),
    py("print('lint')"): Run(0, "lint\n", cwd="<case>/wt"),
    py("import sys; sys.stdout.write('y' * 200000)"): Run(0, "y" * 200000, cwd="<case>/wt"),
    py("import sys; sys.stdout.buffer.write(b'ok \\xff done\\n')"): Run(0, "ok � done\n", cwd="<case>/wt"),
    _ids_probe("with-ids.json"): Run(
        0,
        cwd="<case>/wt",
        overlay={"UNLIT_RUN_ID": "run-7", "UNLIT_CARD_ID": "e2efd21d"},
        writes={"<case>/with-ids.json": '{"UNLIT_RUN_ID": "run-7", "UNLIT_CARD_ID": "e2efd21d"}'},
    ),
    _ids_probe("without-ids.json"): Run(
        0, cwd="<case>/wt", writes={"<case>/without-ids.json": '{"UNLIT_RUN_ID": null, "UNLIT_CARD_ID": null}'}
    ),
}
"""Each command a recorded `run_suite` step with no scripted runner runs for real, by its recorded text (masked,
translated), and what it gives."""
