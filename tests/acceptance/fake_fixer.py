"""A stand-in for the `claude` executable that plays the fixer and hands every other phase on.

Installed as `<bin>/claude` beside a copy of the scripted stand-in, `<bin>/fake_claude.py`. It reads the brief named by
the `-p` sentence `Read <path> and follow the instructions in it exactly.`, its phase from the head `# phase: <phase>`
and its result path from the line after `write your result as valid JSON to exactly this path:`. For any phase but
`fix` it replaces itself with `<python> <bin>/fake_claude.py`, its arguments, working folder and environment unchanged.
For `fix` it acts on the variable `FAKE_FIXER_MODE`, which no brief carries: `mark` commits the file `checked-ok`,
`idle` changes nothing, `profile` commits one more newline at the end of `unlit.toml`; each writes its `FixResult` and
exits 0. Any other value, or none, writes nothing and exits 2. Standard library only.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROMPT_SENTENCE = re.compile(r"^Read (?P<path>.+?) and follow the instructions in it exactly\.")
"""The sentence the `-p` argument carries; its `path` group is the brief's path."""

PHASE_HEADER = re.compile(r"^# phase: (?P<phase>\S+)\n# role: (?P<role>\S+)$", re.M)
"""The brief's two-line head, naming the phase and the role."""

RESULT_PATH_LEAD = "write your result as valid JSON to exactly this path:"
"""The sentence that comes immediately before the result path in the brief's result contract."""


def brief_of(argv: list[str]) -> str:
    """The text of the brief the `-p` sentence of `argv` names; a `SystemExit` with code 2 when there is none."""
    if "-p" not in argv:
        raise SystemExit(f"fake fixer: no -p argument in {argv!r}")
    found = PROMPT_SENTENCE.match(argv[argv.index("-p") + 1])
    if found is None:
        raise SystemExit(f"fake fixer: the -p text is not the instruction sentence: {argv!r}")
    return Path(found.group("path")).read_text(encoding="utf-8")


def phase_of(text: str) -> str:
    """The phase the brief's head names; a `SystemExit` when it has no head."""
    found = PHASE_HEADER.search(text)
    if found is None:
        raise SystemExit("fake fixer: the brief carries no `# phase:`/`# role:` head")
    return found.group("phase")


def result_path_of(text: str) -> Path:
    """The first non-blank line after the result contract's lead sentence, as a path; a `SystemExit` when missing."""
    lead = text.find(RESULT_PATH_LEAD)
    if lead >= 0:
        for line in text[lead + len(RESULT_PATH_LEAD):].splitlines():
            if line.strip():
                return Path(line.strip())
    raise SystemExit("fake fixer: the brief names no result path")


def git(*args: str) -> None:
    """Run `git` with `args` in the working folder; a failure raises `CalledProcessError`."""
    subprocess.run(["git", *args], check=True, capture_output=True, text=True)


def fix(mode: str | None) -> dict[str, object] | None:
    """Do what `mode` says in the working folder and answer the `FixResult`, or `None` for an unknown mode."""
    if mode == "mark":
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "checked-ok")
        git("commit", "-m", "fix: add the marker")
        return {"fixed": True, "summary": "added the marker"}
    if mode == "idle":
        return {"fixed": False, "summary": "changed nothing"}
    if mode == "profile":
        with Path("unlit.toml").open("a", encoding="utf-8") as handle:
            handle.write("\n")
        git("add", "unlit.toml")
        git("commit", "-m", "fix: touch the profile")
        return {"fixed": True, "summary": "touched the profile"}
    return None


def main(argv: list[str]) -> int:
    """Hand a phase other than `fix` to `fake_claude.py`; play `fix` by the mode. 0 once a result is written, else 2."""
    text = brief_of(argv)
    if phase_of(text) != "fix":
        script = Path(__file__).with_name("fake_claude.py")
        os.execv(sys.executable, [sys.executable, str(script), *argv])
    mode = os.environ.get("FAKE_FIXER_MODE")
    result = fix(mode)
    if result is None:
        sys.stderr.write(f"fake fixer: FAKE_FIXER_MODE is {mode!r}, not one of mark, idle, profile\n")
        return 2
    path = result_path_of(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
