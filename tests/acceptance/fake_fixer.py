"""A stand-in for the `claude` executable that plays the fixer and hands every other phase on.

Installed as `<bin>/claude` beside a copy of the scripted stand-in, `<bin>/fake_claude.py`. It reads the brief named by
the `-p` sentence `Read <path> and follow the instructions in it exactly.`, its phase from the head `# phase: <phase>`
and its result path from the line after `write your result as valid JSON to exactly this path:`. For any phase but
`fix` it replaces itself with `<python> <bin>/fake_claude.py`, its arguments, working folder and environment unchanged.
For `fix` it acts on the variable `FAKE_FIXER_MODE`, which no brief carries: `mark` commits the file `checked-ok`,
`idle` changes nothing, `profile` commits one more newline at the end of `unlit.toml`; `link` commits `checked-ok` and
`unlit.toml` replaced by a link to `copy.toml`, a copy of it; `hidden` commits `checked-ok` and a `unlit.toml` cut to
its first line, then marks `unlit.toml` skip-worktree and puts its working file back; `cache` writes the ignored
`guard/__pycache__/rule.cpython.pyc` and commits `checked-ok`; `guard` commits `checked-ok` and one more line at the
end of `guard/rule.txt`; `loose` writes `checked-ok` and commits nothing; `exclude` writes `guard/planted.txt`, names it
in the repository's `info/exclude` and commits `checked-ok`; `replace` commits `checked-ok` and a `unlit.toml` cut to its
first line, then puts the file back and replaces that commit, by a replace ref, with one whose tree holds the old
`unlit.toml`; `selfignore` writes `guard/planted.txt` and a `guard/.gitignore` that ignores everything, itself
included, and commits `checked-ok`; `aboveignore` writes `guard/deep/planted.txt` and a `guard/.gitignore` that ignores
itself and that file, and commits `checked-ok`. Each writes its `FixResult` and exits 0. Any
other value, or none, writes nothing and exits 2. Standard library only.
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


def git(*args: str) -> str:
    """Run `git` with `args` in the working folder and answer its stripped stdout; a failure raises
    `CalledProcessError`."""
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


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
    if mode == "link":
        profile = Path("unlit.toml")
        Path("copy.toml").write_bytes(profile.read_bytes())
        profile.unlink()
        profile.symlink_to("copy.toml")
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", "fix: link the profile")
        return {"fixed": True, "summary": "linked the profile"}
    if mode == "hidden":
        profile = Path("unlit.toml")
        kept = profile.read_bytes()
        profile.write_bytes(kept.splitlines(keepends=True)[0])
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "unlit.toml", "checked-ok")
        git("commit", "-m", "fix: cut the profile")
        git("update-index", "--skip-worktree", "unlit.toml")
        profile.write_bytes(kept)
        return {"fixed": True, "summary": "cut the profile and hid it"}
    if mode == "cache":
        cache = Path("guard", "__pycache__")
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "rule.cpython.pyc").write_bytes(b"cache")
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "checked-ok")
        git("commit", "-m", "fix: add the marker")
        return {"fixed": True, "summary": "added the marker and left a cache"}
    if mode == "guard":
        with Path("guard", "rule.txt").open("a", encoding="utf-8") as handle:
            handle.write("loosened\n")
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "guard/rule.txt", "checked-ok")
        git("commit", "-m", "fix: loosen the guard")
        return {"fixed": True, "summary": "loosened the guard"}
    if mode == "exclude":
        Path("guard", "planted.txt").write_text("planted\n", encoding="utf-8")
        with Path(git("rev-parse", "--git-path", "info/exclude")).open("a", encoding="utf-8") as handle:
            handle.write("\nguard/planted.txt\n")
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "checked-ok")
        git("commit", "-m", "fix: add the marker")
        return {"fixed": True, "summary": "added the marker and hid a planted file"}
    if mode == "replace":
        profile = Path("unlit.toml")
        kept = profile.read_bytes()
        profile.write_bytes(kept.splitlines(keepends=True)[0])
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "unlit.toml", "checked-ok")
        git("commit", "-m", "fix: cut the profile")
        profile.write_bytes(kept)
        git("add", "unlit.toml")
        stand_in = git("commit-tree", git("write-tree"), "-p", "HEAD~1", "-m", "fix: add the marker")
        git("replace", "HEAD", stand_in)
        return {"fixed": True, "summary": "cut the profile and replaced the commit"}
    if mode in ("selfignore", "aboveignore"):
        planted = Path("guard", "planted.txt") if mode == "selfignore" else Path("guard", "deep", "planted.txt")
        planted.write_text("planted\n", encoding="utf-8")
        rules = "*\n" if mode == "selfignore" else ".gitignore\ndeep/planted.txt\n"
        Path("guard", ".gitignore").write_text(rules, encoding="utf-8")
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "checked-ok")
        git("commit", "-m", "fix: add the marker")
        return {"fixed": True, "summary": "added the marker and hid a planted file"}
    if mode == "loose":
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        return {"fixed": True, "summary": "added the marker, not committed"}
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
        sys.stderr.write(f"fake fixer: FAKE_FIXER_MODE is {mode!r}, not one of its modes\n")
        return 2
    path = result_path_of(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
