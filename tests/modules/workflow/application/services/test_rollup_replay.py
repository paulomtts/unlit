"""The `rollup` cases of the steps seam recording that open a board, replayed against `RollupService` over the real
board of a wired program: one program per case, its `do` list in order, every outcome and observation the recorded
one."""

import json
from collections import Counter
from contextlib import chdir
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import Wired, lock_free, wired
from tests.modules.workflow.steps_recording import CASES, Case, cases, opens_board
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.domain.errors import BoardError


def recorded(entry: dict[str, Any]) -> dict[str, Any]:
    """A recorded outcome as the replay compares it: a raised error by its type, its message (which `str(error)` must
    equal too) and its error type; `argv` and `exit_code` are not compared."""
    if "raised" not in entry:
        return entry
    raised = entry["raised"]
    attributes = raised["attributes"]
    return {"raised": {"type": raised["type"], "message": attributes["message"], "str": attributes["message"],
                       "error_type": attributes["error_type"]}}


class Replay:
    """One case's `do` list played against the real board of a new wired program, its `board` step a project registered
    there: the ids of the cards it names, the outcome of every `set_status` call, and one `True` per `holding` block
    that finished."""

    def __init__(self, case: Case) -> None:
        self.folder = SANDBOX / "replay" / case.id
        self.wired: Wired = wired()
        self.board = self.wired.app.ports.workflow.board
        self.service = RollupService(self.board)
        self.place: Path | None = None
        self.ids: dict[str, str] = {}
        self.outcomes: list[dict[str, Any]] = []
        self.finished: list[bool] = []

    def text(self, value: str) -> str:
        """`value` with `<case>` as the case folder and each `<card:X>` as the id of the card named `X`."""
        value = value.replace("<case>", str(self.folder))
        for name, card_id in self.ids.items():
            value = value.replace(f"<card:{name}>", card_id)
        return value

    def expand(self, value: Any) -> Any:
        """`value` with `text` applied to every string, through lists, dict keys and dict values."""
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.expand(each) for each in value]
        if isinstance(value, dict):
            return {self.expand(key): self.expand(each) for key, each in value.items()}
        return value

    def play(self, steps: list[dict[str, Any]]) -> None:
        """Every step, in order; an unknown step fails the test."""
        for step in steps:
            match step:
                case {"board": path}:
                    self.place = Path(self.text(path))
                    self.place.mkdir(parents=True)
                    self.unlit("init")
                case {"card": {"name": name, "title": title, **rest}}:
                    parent = rest.get("parent")
                    self.ids[name] = self.unlit(
                        "add", f"--title={title}",
                        *([] if parent is None else [f"--parent={self.ids[parent]}"]),
                        *(f"--blocked-by={self.ids[blocker]}" for blocker in rest.get("blocked_by", [])),
                    )["id"]
                case {"brd": ["update", card, "--status", status]}:
                    self.unlit("update", self.text(card), f"--status={status}")
                case {"call": "set_status", "args": args}:
                    self.outcomes.append(self.call(self.expand(args)))
                case {"holding": {"lock": "board", "path": path, "same_thread": True, "do": inner}}:
                    with self.board.write_lock(Path(self.text(path))):
                        self.play(inner)
                    self.finished.append(True)
                case _:
                    raise AssertionError(f"no replay for the step {step!r}")

    def unlit(self, *args: str) -> dict[str, Any]:
        """The data `unlit <args>` answers on the wired program's command line, run in the board's folder; a non-zero
        exit fails the test."""
        assert self.place is not None
        with chdir(self.place):
            result = CliRunner().invoke(self.wired.app.cli, list(args), obj=self.wired.app)
        assert result.exit_code == 0, result.stdout
        return json.loads(result.stdout)["data"]

    def call(self, args: dict[str, Any]) -> dict[str, Any]:
        """One `set_status` call's outcome: what it answered, or the `BoardError` it raised."""
        try:
            return {"returned": self.service.set_status(args["card"], args["status"], repo_dir=Path(args["repo_dir"]))}
        except BoardError as error:
            return {"raised": {"type": type(error).__name__, "message": error.message, "str": str(error),
                               "error_type": error.error_type}}

    @staticmethod
    def free(key: str) -> bool:
        """Whether the real project lock a `locks_free` key names (`<lock> <path>`) is free now."""
        name, path = key.split(" ", 1)
        return lock_free(Path(path), name)

    def observed(self, expected: dict[str, Any]) -> dict[str, Any]:
        """What the case observes, read from the board for each key the recording holds."""
        seen: dict[str, Any] = {}
        if "board" in expected:
            seen["board"] = {name: self.board.show(self.ids[name], repo_dir=self.place).status for name in expected["board"]}
        if "locks_free" in expected:
            seen["locks_free"] = {self.text(key): self.free(self.text(key)) for key in expected["locks_free"]}
        if "finished" in expected:
            seen["finished"] = self.finished
        return seen


@pytest.mark.parametrize("case", cases("rollup", board=True))
def test_each_rollup_case_answers_what_am_recorded(case: Case):
    replay = Replay(case)
    replay.play(case.given["do"])
    assert replay.outcomes == [replay.expand(recorded(entry)) for entry in case.returned]
    assert replay.observed(case.observed) == replay.expand(case.observed)


def test_every_recorded_case_is_replayed():
    rollup = [case for case in CASES if case.call == "rollup"]
    assert (len(rollup), len({case.id for case in rollup})) == (37, 37)
    assert Counter(opens_board(case) for case in rollup) == Counter({False: 13, True: 24})
