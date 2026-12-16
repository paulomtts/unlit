"""Use case: build the argv that runs one dispatch's harness."""
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.harness.application.wired import controller
from unlit.modules.harness.contract import BuildCommand, CommandBuilt, CommandRefused

PROMPT = DATA / "unlit" / "runs" / "r1" / "bf8e415b" / "explore.1" / "prompt.txt"
RESULT = DATA / "unlit" / "runs" / "r1" / "bf8e415b" / "explore.1" / "result.json"
CWD = SANDBOX / "work" / "tree"
CLAUDE_ARGV = (
    "claude",
    "--model",
    "sonnet",
    "--dangerously-skip-permissions",
    "-p",
    f"Read {PROMPT} and follow the instructions in it exactly. It is your complete brief for this task.",
)
RELATIVE_CWD = (
    "Dispatch.cwd must be absolute, got 'work/tree': the harness starts in the worktree, so a relative path would"
    " resolve inside it -- and a result file written there gets committed (D4 keeps it outside)"
)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, BuildCommand("claude", "sonnet", PROMPT, RESULT, CWD), CommandBuilt(CLAUDE_ARGV),
                 id="claude with absolute paths builds the claude argv"),
    pytest.param({}, BuildCommand("codex", "o-whatever", PROMPT, RESULT, CWD),
                 CommandRefused("LookupError", "no adapter for harness 'codex' (adapters: claude)"),
                 id="a harness with no adapter is refused"),
    pytest.param({}, BuildCommand("claude", "sonnet", PROMPT, RESULT, Path("work/tree")),
                 CommandRefused("ValueError", RELATIVE_CWD), id="a relative cwd is refused with the adapter's message"),
])
def test_build_command(given, when, then):
    assert controller(**given).build_command(when) == then
