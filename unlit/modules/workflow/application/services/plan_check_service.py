import os
from pathlib import Path

from unlit.modules.workflow.application.logic.note_card import note_path
from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    WRITTEN_PLANS,
    WRITTEN_SPECS,
    card_short_id,
    card_text_digest,
    is_current,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError


class PlanCheckService:
    """Whether a card already has a plan that Validate signed off, and signing a plan off."""

    def __init__(self, files: Files, git: GitPort) -> None:
        self._files = files
        self._git = git

    def find_validated_plan(
        self, card: object, plans_dir: object | None = None, *, repo_dir: object | None = None,
        worktree: object | None = None, card_details: object | None = None,
    ) -> dict[str, object]:
        """The card's newest plan and whether it holds `VALIDATED_MARKER`; on a fresh walk, the card's stale documents
        removed first.

        A bad card id, or no folder to look in, raises `ValueError` before any folder is listed or any file removed.

        With `plans_dir` not given, `worktree` not blank and `card_details` given, each regular file of
        `docs/superpowers/plans` of `worktree` that `matches_card` holds for is kept when `is_current` holds for its
        text and `card_text_digest(card_details)`, and deleted otherwise (an unreadable plan included); each such file
        of `docs/superpowers/specs` is deleted unless a kept plan has its name. A folder that cannot be listed holds
        nothing; an `OSError` deleting reaches the caller. The answer carries `discarded`, the deleted files relative to
        `worktree` as POSIX text, plans then specs, each in name order: with no kept plan `{"found": False, "path": "",
        "validated": False, "discarded": ...}`, else `{"found": True, "path": <the greatest kept plan>, "validated":
        True, "discarded": ...}`. When `discarded` is not empty and `card_details` declares a note (`note_path`), that
        note is deleted too when it is a regular file in `worktree` and `git -C <worktree> ls-files --error-unmatch --
        <note>` fails with exit code 1 (git does not track it), so an earlier attempt's note cannot stand in for this
        walk's; the note is not listed in `discarded`, and any other `GitError` leaves it in place.

        Otherwise nothing is removed and there is no `discarded` key. The plans are looked for in `plans_dir` when
        given, else in `docs/superpowers/plans` of `worktree` when that is given and not blank, else in `.claude/plans`
        of `repo_dir`. A folder that cannot be listed, or holds no plan of the card, gives `{"found": False, "path": "",
        "validated": False}`. A plan that cannot be read gives `found` true, `validated` false and an `error` naming the
        path and why; otherwise `{"found": True, "path": <path>, "validated": <marker held>}`, with no `error` key.
        """
        short = card_short_id(card)
        root = "" if worktree is None else str(worktree).strip()
        if plans_dir is None and root != "" and card_details is not None:
            answer = self._current_plan(short, card_text_digest(card_details), Path(root))
            if answer["discarded"]:
                self._discard_note(Path(root), note_path(card_details))
            return answer
        directory = plans_directory(plans_dir, repo_dir, worktree)
        try:
            names = self._files.list_names(Path(directory))
        except OSError:
            return {"found": False, "path": "", "validated": False}
        name = pick_plan(names, short)
        if name is None:
            return {"found": False, "path": "", "validated": False}
        path = os.path.join(directory, name)
        try:
            text = self._files.read_text(Path(path))
        except (OSError, UnicodeDecodeError) as error:
            return {"found": True, "path": path, "validated": False, "error": f"could not read {path}: {error}"}
        return {"found": True, "path": path, "validated": VALIDATED_MARKER in text}

    def _current_plan(self, short: str, digest: str, root: Path) -> dict[str, object]:
        plans, specs = root / WRITTEN_PLANS, root / WRITTEN_SPECS
        kept: list[str] = []
        discarded: list[str] = []
        for name in self._documents(plans, short):
            if self._holds_current(plans / name, digest):
                kept.append(name)
                continue
            self._files.remove(plans / name)
            discarded.append((WRITTEN_PLANS / name).as_posix())
        for name in self._documents(specs, short):
            if name in kept:
                continue
            self._files.remove(specs / name)
            discarded.append((WRITTEN_SPECS / name).as_posix())
        if not kept:
            return {"found": False, "path": "", "validated": False, "discarded": discarded}
        return {"found": True, "path": os.path.join(str(plans), kept[-1]), "validated": True, "discarded": discarded}

    def _discard_note(self, root: Path, declared: str | None) -> None:
        if declared is None or not self._files.is_file(root / declared):
            return
        try:
            self._git.run(["-C", str(root), "ls-files", "--error-unmatch", "--", declared])
        except GitError as error:
            if error.exit_code == 1:
                self._files.remove(root / declared)

    def _documents(self, folder: Path, short: str) -> list[str]:
        try:
            names = self._files.list_names(folder)
        except OSError:
            return []
        return sorted(name for name in names if matches_card(name, short) and self._files.is_file(folder / name))

    def _holds_current(self, path: Path, digest: str) -> bool:
        try:
            return is_current(self._files.read_text(path), digest)
        except (OSError, UnicodeDecodeError):
            return False

    def mark_validated(
        self, plan_path: object, worktree: object | None = None, card_details: object | None = None,
    ) -> dict[str, object]:
        """Append `VALIDATED_MARKER` as the plan's last line unless it already holds it and, when `card_details` is given,
        then the line `<!-- task-pipeline: card-text <card_text_digest(card_details)> -->` unless the plan's last
        card-text line is already that digest: `{"path": <path>, "appended": <whether anything was written>}`; a plan
        needing neither keeps its bytes.

        A blank `plan_path`, or a relative one with a blank `worktree`, raises `ValueError` before anything is read;
        any error reading the plan, `UnicodeDecodeError` included, reaches the caller and nothing is written.
        """
        path = resolved_plan_path(plan_path, worktree)
        digest = None if card_details is None else card_text_digest(card_details)
        suffix = marker_suffix(self._files.read_text(path), digest)
        if suffix == "":
            return {"path": str(path), "appended": False}
        self._files.append_text(path, suffix)
        return {"path": str(path), "appended": True}
