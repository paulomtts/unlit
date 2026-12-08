import hashlib
import json
from collections.abc import Mapping
from pathlib import Path, PurePath, PurePosixPath

from unlit.modules.workflow.application.logic.check_gates import hidden_paths, uncommitted_detail
from unlit.modules.workflow.application.logic.command_plan import id_overlay, plan_commands
from unlit.modules.workflow.application.logic.findings import check_report, finding_rows, read_findings
from unlit.modules.workflow.application.logic.merge_gate import dirty_paths
from unlit.modules.workflow.application.logic.protected_paths import (
    changed_paths,
    counted_ignored,
    ignore_files,
    listed_paths,
    pathspecs,
    protected_entries,
    tree_entries,
)
from unlit.modules.workflow.application.logic.suite_report import display, log_section
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.domain.errors import CheckError, UncommittedError


class CheckService:
    """Runs a check's checker commands in a worktree and reports their findings and a fingerprint of the protected
    paths, and judges whether a fixer left those paths as the check found them and committed its fix."""

    def __init__(self, runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort) -> None:
        self._runner = runner
        self._logs = logs
        self._files = files
        self._git = git

    def _worktree(self, worktree: object, name: str) -> str:
        if not isinstance(worktree, (str, PurePath)):
            raise ValueError(f"{name} needs an absolute worktree path, got {worktree!r}")
        text = str(worktree).strip()
        if text == "" or not PurePath(text).is_absolute() or not self._runner.is_directory(text):
            raise ValueError(f"{name} needs an existing absolute worktree directory, got {worktree!r}")
        return text

    def run(
        self,
        checks: object,
        worktree: object,
        protected: object = (),
        *,
        log_dir: Path | None = None,
        run_id: str | None = None,
        card: str | None = None,
        committed: bool = False,
    ) -> dict[str, object]:
        """Run every command of `checks` in `worktree`, in order, and report `{"clean", "count", "findings", "detail",
        "protected"}` (exactly those keys, in that order), as `check_report` builds it.

        Before anything runs, each a `ValueError`: a `worktree` that is not a string or path, or not an existing
        absolute folder once stripped; a malformed `checks` (the planner's own error); no command left once blank ones
        are dropped; a malformed `run_id` or `card`; a malformed `protected`. Every command gets `UNLIT_RUN_ID` and
        `UNLIT_CARD_ID` for the ids that are present, and no overlay when none is.

        A command that prints a findings document adds a row per finding, whatever its exit code; one that exits 0 with
        no finding adds nothing. A command that cannot be started, prints no findings document, or exits non-zero with no
        finding raises `CheckError` naming it and its argv, and no later command runs. `protected` holds, once every
        command ran, the fingerprint of `unlit.toml`, each entry of `protected` and the `.gitignore` of every folder
        above them (`ignore_files`): one key per path git lists at or under them, tracked or untracked, or holds there
        at `HEAD`, as its posix path relative to the worktree, sorted. An untracked path is left out only when the
        `.gitignore` files held at `HEAD` ignore it: one that `.git/info/exclude` or a global excludes file ignores
        counts, and so does one that a `.gitignore` not held at `HEAD`, in its folder or above, could hide
        (`counted_ignored`), that `.gitignore` itself included. Its value is
        `<working> | <committed>`: `<working>` is `file <sha256 of the bytes>`, `link <target>` (never followed),
        `folder`, `missing`, or `beyond a link` when a folder on the way is a link (nothing past it is read);
        `<committed>` is `<mode> <object>` as `HEAD` holds the path, else `uncommitted`. Git is asked with replace refs
        ignored, so a replaced object never stands in for what the branch holds. A missing entry adds nothing. A
        `GitError` listing them propagates.

        With `committed`, after those refusals and before the logs or any command, a worktree that `fix_committed_gate`
        would block raises `UncommittedError`, its text that verdict's detail with `the worktree holds work no commit
        holds, so the check would not judge what the branch holds: ` in place of the gate's lead; a `GitError` asking
        propagates.

        With `log_dir`, both logs are started before the first command (their `OSError` propagates), each command that
        ran appends its sections before it is judged, the detail ends by naming `<log_dir>/findings.json`, and the
        report's findings are written there as indented ASCII JSON and a newline, `[]` when clean. Nothing is written
        there when a command raises.
        """
        text = self._worktree(worktree, "check.run")
        planned = plan_commands(checks)
        if not planned:
            raise ValueError(f"check.run needs at least one checker command, got {checks!r}")
        overlay = id_overlay(run_id, card)
        entries = protected_entries(protected)
        if committed:
            detail = uncommitted_detail(
                "the worktree holds work no commit holds, so the check would not judge what the branch holds: ",
                *self._uncommitted(text),
            )
            if detail is not None:
                raise UncommittedError(detail)
        if log_dir is not None:
            self._logs.start(log_dir)
        rows: list[dict[str, object]] = []
        for command, argv in planned:
            rows.extend(self._findings(display(command, argv), argv, text, overlay, log_dir))
        report = check_report(rows, self._fingerprint(text, entries), str(log_dir) if log_dir is not None else None)
        if log_dir is not None:
            self._files.append_text(log_dir / "findings.json", json.dumps(report["findings"], indent=2) + "\n")
        return report

    def protected_untouched_gate(self, check: object, worktree: object, protected: object) -> dict[str, str] | None:
        """`None` when the fingerprint `run` takes of the protected paths of `worktree` equals `check["protected"]`;
        otherwise a verdict blocked on `protected`. So a path changed in the working tree or at `HEAD`, a file turned
        into a link or a link into a file, and a path added or removed each fail it, whatever the index hides.

        A `check` that is not a mapping, or whose `protected` is not a mapping, is blocked with no file read and no git
        call; an empty mapping is a fingerprint. Otherwise a `worktree` or `protected` that `run` would refuse raises
        the same `ValueError`, named for this gate, and the detail names every path added, removed or changed, sorted,
        joined by `", "`. An `OSError` reading the paths and a `GitError` listing them propagate.
        """
        if not isinstance(check, Mapping) or not isinstance(check.get("protected"), Mapping):
            return {
                "blocked": "protected",
                "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted.",
            }
        text = self._worktree(worktree, "check.protected_untouched_gate")
        entries = protected_entries(protected)
        changed = changed_paths(check["protected"], self._fingerprint(text, entries))
        if not changed:
            return None
        return {
            "blocked": "protected",
            "detail": "the fixer changed protected path(s): "
            + ", ".join(changed)
            + ". Nothing it did is accepted; put those paths back as they were, then resume.",
        }

    def fix_committed_gate(self, worktree: object) -> dict[str, str] | None:
        """`None` when `git status --porcelain --untracked-files=all` in `worktree` lists nothing and no index entry is
        hidden from it (`git ls-files -v`, `hidden_paths`), both asked with replace refs ignored; otherwise a verdict
        blocked on `fix` whose detail is `uncommitted_detail`'s, led by `the fix is not committed, so the branch would
        not hold it: `, over each status line as `dirty_paths` shows it and each hidden entry. A `GitError` propagates:
        never a pass, never a verdict."""
        lead = "the fix is not committed, so the branch would not hold it: "
        detail = uncommitted_detail(lead, *self._uncommitted(str(worktree)))
        return None if detail is None else {"blocked": "fix", "detail": detail}

    def _uncommitted(self, worktree: str) -> tuple[list[str], list[str]]:
        status = self._git.run(["-C", worktree, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all"])
        flags = self._git.run(["-C", worktree, "--no-replace-objects", "ls-files", "-v", "-z"])
        return dirty_paths(status), hidden_paths(flags)

    def _findings(
        self, shown: str, argv: list[str], text: str, overlay: dict[str, str], log_dir: Path | None
    ) -> list[dict[str, object]]:
        try:
            result = self._runner.run(argv, text, overlay or None)
        except (FileNotFoundError, PermissionError, NotADirectoryError) as error:
            raise CheckError(f"could not run {shown}: {error}", argv=argv) from error
        if log_dir is not None:
            self._logs.append(
                log_dir,
                log_section(shown, result.exit_code, result.stdout),
                log_section(shown, result.exit_code, result.stderr),
            )
        try:
            findings = read_findings(result.stdout)
        except ValueError as error:
            raise CheckError(
                f'{shown} printed no findings document (one JSON object with a "findings" list): {error}', argv=argv
            ) from error
        if not findings and result.exit_code != 0:
            raise CheckError(f"{shown} exited {result.exit_code} but reported no finding", argv=argv)
        return finding_rows(shown, findings)

    def _fingerprint(self, worktree: str, entries: list[str]) -> dict[str, str]:
        spec = pathspecs([*entries, *ignore_files(entries)])
        listed = listed_paths(self._git.run([
            "-C", worktree, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
            "--exclude-per-directory=.gitignore", *spec,
        ]))
        ignored = listed_paths(self._git.run([
            "-C", worktree, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
            "--exclude-per-directory=.gitignore", *spec,
        ]))
        committed = tree_entries(self._git.run([
            "-C", worktree, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", *spec,
        ]))
        counted = counted_ignored(ignored, listed, committed)
        base = Path(worktree)
        root = self._files.real_path(base)
        return {
            key: f"{self._working(base, root, key)} | {committed.get(key, 'uncommitted')}"
            for key in sorted({*listed, *counted, *committed})
        }

    def _working(self, base: Path, root: Path, key: str) -> str:
        relative = PurePosixPath(key)
        path = base.joinpath(*relative.parts)
        if self._files.real_path(path.parent) != root.joinpath(*relative.parent.parts):
            return "beyond a link"
        target = self._files.link_target(path)
        if target is not None:
            return f"link {target}"
        if self._files.is_file(path):
            return f"file {hashlib.sha256(self._files.read_bytes(path)).hexdigest()}"
        if self._files.is_folder(path):
            return "folder"
        return "missing"
