"""A program that asks the `gate` slot line of one machine, one command a line.

Run as `python -m tests.modules.resources.application.line_asker <data_dir> <config_dir> <host_root>` from the
repository root. It builds the app once at start over the real edges, with `data_dir` also its temp folder, and keeps
the place to name, `NEW_PLACE` at start, and the hold of the last grant. Each line of standard input, stripped, is a
command answered by exactly one line of standard output:

- `claim`: claim a `gate` slot under no project ceiling, naming the place to name. `granted` when it is granted, and
  the place to name is `NEW_PLACE` again; the reason as given when it is withheld, and the place to name is the place
  it answered; `refused <result>` for any other result.
- `release`: give back the slot of the last grant; `done`.
- `leave`: give up the place to name, when there is one; `done`.
- any other line: `unknown <line>`.

At the end of its input the program ends with exit status 0.
"""
import sys
from pathlib import Path

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings
from unlit.modules.resources.contract import NEW_PLACE, ClaimSlot, LeaveLine, ReleaseSlot, SlotGranted, SlotWithheld


class _Asker:
    def __init__(self, app: App) -> None:
        self._resources = app.resources
        self._place: int | None = NEW_PLACE
        self._hold = 0

    def answer(self, command: str) -> str:
        if command == "claim":
            return self._claim()
        if command == "release":
            self._resources.release(ReleaseSlot(self._hold))
            return "done"
        if command == "leave":
            if self._place is not None:
                self._resources.leave(LeaveLine(self._place))
            return "done"
        return f"unknown {command}"

    def _claim(self) -> str:
        match self._resources.claim(ClaimSlot("gate", None, self._place)):
            case SlotGranted(hold=hold):
                self._hold, self._place = hold, NEW_PLACE
                return "granted"
            case SlotWithheld(reason=reason, place=place):
                self._place = place
                return reason
            case other:
                return f"refused {other}"


def main(argv: list[str]) -> int:
    """Answer the commands of standard input over the folders `argv[1]`, `argv[2]` and `argv[3]`; `0` at its end."""
    data, config, host = (Path(arg) for arg in argv[1:4])
    app = build_app(
        Settings(data_dir=data, author=None, resources=True, config_dir=config, host_root=host, temp_dir=data)
    )
    asker = _Asker(app)
    while line := sys.stdin.readline():
        sys.stdout.write(asker.answer(line.strip()) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
