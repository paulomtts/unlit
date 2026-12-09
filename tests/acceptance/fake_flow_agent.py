"""A stand-in for the `claude` executable that plays what the scripted stand-in cannot: a repository's own step, and an
`implement` or a `review` whose brief names no plan.

Installed as `<bin>/claude` behind `#!<python>`, beside a verbatim copy of the scripted stand-in, `<bin>/fake_claude.py`,
whose brief parsing and schema skeleton it loads from that copy at run time. It reads the brief named by the `-p`
sentence, the phase from its `# phase:` head and the result path and schema from its `## Result contract`.

An own step (a phase that is none of `BUILT_IN`) answers the first entry of its list in the JSON file `ANSWERS` of the
repository's git common dir, an object from step name to a list of `{"ok", "feedback"}`, and writes the file back
without it; with no file, no list or an empty list it answers `{"ok": true, "feedback": ""}`. It changes no file of the
worktree.

An `implement` whose brief lacks `## plan_path` or `## plan_hash` writes `IMPLEMENTATION.md` naming the card, stages
everything and, when the tree changed, commits it as `feat: implement this card`, with the trailer
`Plan-Hash: <## plan_hash>` when the brief has that section; it answers `resumed` exactly when nothing changed.

A `review` whose brief lacks `## plan_path` or `## plan_hash` reports what git says in its working folder: the
porcelain, the commits of `<## base_branch>..HEAD` and those of them that carry `Plan-Hash: <## plan_hash>` (none with
no such section). When the scripted stand-in's review-fail marker names the brief's `## branch`, its porcelain is
`REVIEW_FAIL_PORCELAIN` instead.

Every other launch replaces itself with `<python> <bin>/fake_claude.py`, its arguments, working folder and environment
unchanged. A brief it cannot read exits non-zero with a message on stderr, writing nothing. Standard library only.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path
from types import ModuleType

ANSWERS = "fake-flow-answers"
"""The JSON file, in the repository's git common dir, of the answers each own step gives, first entry first."""

BUILT_IN = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "fix", "resolve")
"""The agent phases the engine owns; every other agent phase is a repository's own step."""

PLANLESS = ("plan_path", "plan_hash")
"""The sections whose absence makes an `implement` or a `review` this stand-in's to play."""

REPORT = "the flow stand-in played this step from the brief and from git alone"
"""The fixed text of an `implement` report and a `review` fix summary."""

REVIEW_FAIL_PORCELAIN = "?? fake-flow: the review-fail marker names this branch"
"""The porcelain a planless `review` reports for a branch the review-fail marker names."""


def scripted() -> ModuleType:
    """The copy `<bin>/fake_claude.py`, loaded as a module and not run."""
    path = Path(__file__).with_name("fake_claude.py")
    spec = importlib.util.spec_from_file_location("fake_claude", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"fake flow agent: cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def own_answer(fake: ModuleType, cwd: Path, step: str) -> dict[str, object]:
    """The first answer `ANSWERS` holds for `step`, the file written back without it; `ok` and no feedback when none."""
    path = fake._common_dir_file(cwd, ANSWERS)
    table = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    queue = table.get(step) or []
    if not queue:
        return {"ok": True, "feedback": ""}
    table[step] = queue[1:]
    path.write_text(json.dumps(table), encoding="utf-8")
    return {"ok": bool(queue[0]["ok"]), "feedback": str(queue[0]["feedback"])}


def implement(fake: ModuleType, cwd: Path, found: dict[str, str], payload: dict) -> dict:
    """Commit `IMPLEMENTATION.md` naming the card, tagged with the brief's plan hash when it has one."""
    digest = found.get("plan_hash", "").strip()
    (cwd / fake.IMPLEMENTATION_NAME).write_text(f"# implementation of {found.get('card', '').strip()}\n", encoding="utf-8")
    fake.git(cwd, "add", "-A")
    resumed = fake.git(cwd, "status", "--porcelain").strip() == ""
    if not resumed:
        trailer = f"\n\nPlan-Hash: {digest}" if digest else ""
        fake.git(cwd, "commit", "-m", f"feat: implement this card{trailer}")
    return fake.override(
        payload, blocked=False, blocked_reason=None, resumed=resumed, plan_hash=digest, report=REPORT,
    )


def review(fake: ModuleType, cwd: Path, found: dict[str, str], payload: dict) -> dict:
    """Report the porcelain and the commit counts of `<## base_branch>..HEAD`, failing a branch the marker names."""
    digest = found.get("plan_hash", "").strip()
    base = fake._section(found, "base_branch", "review")
    branch = fake._section(found, "branch", "review")
    revisions = fake.git(cwd, "rev-list", f"{base}..HEAD").split()
    tagged = [
        revision for revision in revisions
        if digest and f"Plan-Hash: {digest}" in fake.git(cwd, "show", "-s", "--format=%B", revision)
    ]
    failing = branch in fake.review_fail_branches(cwd)
    porcelain = REVIEW_FAIL_PORCELAIN if failing else fake.git(cwd, "status", "--porcelain").strip()
    return fake.override(
        payload, findings=[], unresolved_blockers=[], fix_summary=REPORT, porcelain=porcelain,
        commit_count=len(revisions), tagged_count=len(tagged), plan_hash=digest,
    )


def main(argv: list[str]) -> int:
    """Play an own step, a planless `implement` or a planless `review`, or hand the launch to `fake_claude.py`."""
    fake = scripted()
    try:
        text = fake.prompt_path_from_argv(argv).read_text(encoding="utf-8")
        phase = fake.phase_of(text)
        result_path = fake.result_path_of(text)
        payload = fake.payload_from_schema(fake.schema_of(text))
    except (fake.FakeClaudeError, OSError) as error:
        sys.stderr.write(f"fake flow agent: {error}\n")
        return 2
    found = fake.sections(text)
    planless = any(name not in found for name in PLANLESS)
    cwd = Path(os.getcwd())
    if phase not in BUILT_IN:
        answer = fake.override(payload, **own_answer(fake, cwd, phase))
    elif phase == "implement" and planless:
        answer = implement(fake, cwd, found, payload)
    elif phase == "review" and planless:
        answer = review(fake, cwd, found, payload)
    else:
        script = Path(__file__).with_name("fake_claude.py")
        os.execv(sys.executable, [sys.executable, str(script), *argv])
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(answer, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
