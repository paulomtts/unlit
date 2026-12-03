import os
from pathlib import Path

from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    marker_suffix,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
from unlit.modules.workflow.application.ports.files import Files


class PlanCheckService:
    """Whether a card already has a plan that Validate signed off, and signing a plan off."""

    def __init__(self, files: Files) -> None:
        self._files = files

    def find_validated_plan(
        self, card: object, plans_dir: object | None = None, *, repo_dir: object | None = None,
        worktree: object | None = None,
    ) -> dict[str, object]:
        """The card's newest plan and whether it holds `VALIDATED_MARKER`.

        The plans are looked for in `plans_dir` when given, else in `docs/superpowers/plans` of `worktree` when that is
        given and not blank, else in `.claude/plans` of `repo_dir`. A bad card id, or none of the three, raises
        `ValueError` before any folder is listed. A folder
        that cannot be listed, or holds no plan of the card, gives `{"found": False, "path": "", "validated": False}`.
        A plan that cannot be read gives `found` true, `validated` false and an `error` naming the path and why;
        otherwise `{"found": True, "path": <path>, "validated": <marker held>}`, with no `error` key.
        """
        short = card_short_id(card)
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

    def mark_validated(self, plan_path: object, worktree: object | None = None) -> dict[str, object]:
        """Append `VALIDATED_MARKER` as the plan's last line unless it already holds it: `{"path": <path>, "appended":
        <whether anything was written>}`; a plan already holding it keeps its bytes.

        A blank `plan_path`, or a relative one with a blank `worktree`, raises `ValueError` before anything is read;
        any error reading the plan, `UnicodeDecodeError` included, reaches the caller and nothing is written.
        """
        path = resolved_plan_path(plan_path, worktree)
        suffix = marker_suffix(self._files.read_text(path))
        if suffix == "":
            return {"path": str(path), "appended": False}
        self._files.append_text(path, suffix)
        return {"path": str(path), "appended": True}
