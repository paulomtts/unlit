"""The gates that judge an agent phase's result: None to pass, a verdict dict to stop, or a warn dict to go on."""

import json
import math
import re
from collections.abc import Iterable, Mapping

from unlit.modules.workflow.application.logic.note_card import note_path


def verification_gate(
    suite_cmds: list[str],
    allow_no_verification: object,
    caller_provided: object,
) -> dict[str, str] | None:
    """``None`` when a suite exists or the opt-out is exactly ``True``, else a blocked verdict."""
    if len(suite_cmds) > 0:
        return None
    if allow_no_verification is True:
        return None
    if caller_provided:
        source = (
            "The caller passed an empty verification.fullSuite; the orchestrator "
            "discovers these from origin/<baseBranch>, so check that the base branch "
            "actually documents its test commands."
        )
    else:
        source = "Exploration found none in CLAUDE.md, the CI workflows, or the manifest."
    return {
        "blocked": "verification",
        "detail": (
            "no full-suite command is available for this repo, so nothing downstream "
            "could verify this subtask — Ship would run zero commands and still "
            "report success. "
            + source
            + " Document the command, pass verification.fullSuite explicitly, or set "
            "allowNoVerification: true to proceed unverified on purpose."
        ),
    }


MIN_SUMMARY_LENGTH = 60
PLACEHOLDER_SUMMARIES = frozenset(
    {"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"}
)


def _json(value: object) -> str:
    """Render ``value`` the way ``JSON.stringify`` does: no spaces after separators."""
    return json.dumps(value, separators=(",", ":"), default=str)


def _field(mapping: object, name: str) -> object:
    """Read ``name`` off a mapping, or ``None`` if it is not a mapping at all."""
    return mapping.get(name) if isinstance(mapping, Mapping) else None


def _either_field(mapping: object, snake: str, camel: str) -> object:
    """``snake``'s value if it has one, else ``camel``'s, else ``None``."""
    value = _field(mapping, snake)
    return _field(mapping, camel) if value is None else value


_JS_DECIMAL = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _js_number(text: str) -> float:
    """Parse ``text`` the way JS ``Number()`` does, or ``nan`` if it would not."""
    body = text.strip()
    if not _JS_DECIMAL.fullmatch(body):
        return math.nan
    return float(body)


def _is_integer(value: object) -> bool:
    """The ``Number.isInteger`` equivalent: a real, finite, whole number."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return value.is_integer()
    return False


def _js_text(value: object) -> str:
    """Render ``value`` as a JS template literal would, not as Python ``repr``."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if value.is_integer():
            return str(int(value))
        return str(value)
    if isinstance(value, int):
        return str(value)
    return _json(value)


def count_of(value: object) -> float | int:
    """The reported count, or ``nan``, never zero, when it is unusable."""
    if isinstance(value, bool):
        return math.nan
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str) and value.strip() != "":
        return _js_number(value)
    return math.nan


def _dirty_tree(review: object) -> dict[str, str] | None:
    """The blocked verdict of a review whose ``porcelain``, as JS text and stripped, is not empty; else ``None``."""
    raw_porcelain = _field(review, "porcelain")
    porcelain = ("" if not raw_porcelain else _js_text(raw_porcelain)).strip()
    if len(porcelain) == 0:
        return None
    return {
        "blocked": "tests",
        "detail": "worktree still dirty after review, so this subtask's commit "
        "would not contain this work (nothing was pushed):\n" + porcelain,
    }


def _no_commits(branch: object, base_branch: object) -> dict[str, str]:
    """The blocked verdict of a branch with no commits on top of its base."""
    return {
        "blocked": "implement",
        "detail": f"branch {branch} has no commits on top of {base_branch} — "
        "implementation produced nothing to ship.",
    }


def _note_present(note_file: object) -> bool:
    """``True`` exactly when ``note_file`` is a mapping whose ``tracked`` is ``False`` and whose ``size`` is an ``int``
    or ``float``, not a ``bool``, finite, and greater than 0."""
    if _field(note_file, "tracked") is not False:
        return False
    size = _field(note_file, "size")
    if isinstance(size, bool) or not isinstance(size, (int, float)):
        return False
    if isinstance(size, float) and not math.isfinite(size):
        return False
    return size > 0


def _zero_commits(branch: object, base_branch: object, card_details: object, note_file: object) -> dict[str, str]:
    """The verdict of a clean branch with no commits on top of its base: ``_no_commits`` when the card declares no note
    (``note_path``), ``{"warn": "note card: no commit, note at <path>"}`` when the declared note is present
    (``_note_present``), blocked at ``implement`` saying git tracks it when ``note_file``'s ``tracked`` is ``True``,
    else blocked at ``implement`` saying it is missing or empty."""
    path = note_path(card_details)
    if path is None:
        return _no_commits(branch, base_branch)
    if _note_present(note_file):
        return {"warn": f"note card: no commit, note at {path}"}
    if _field(note_file, "tracked") is True:
        return {
            "blocked": "implement",
            "detail": f"the card declares a note at {path}, but git tracks it: a note must be the card's own output",
        }
    return {"blocked": "implement", "detail": f"the card declares a note at {path}, but it is missing or empty"}


def review_gate(
    review: object,
    branch: object,
    base_branch: object,
    card_details: object = None,
    note_file: object = None,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the counts are unusable or a present note
    stands in for commits.

    A dirty tree blocks first, then unusable counts warn, whatever the card declares. Zero commits are blocked at
    ``implement`` unless ``card_details`` declares a note (``note_path``) and ``note_file`` is a mapping whose ``size``
    is a finite number above 0 and whose ``tracked`` is ``False``, which is ``{"warn": "note card: no commit, note at
    <path>"}``; a declared note that git tracks, or that is not present, is blocked at ``implement`` naming
    ``<path>``. Commits are judged by their trailers whatever the card declares. It never raises."""
    dirty = _dirty_tree(review)
    if dirty is not None:
        return dirty

    raw_commit = _either_field(review, "commit_count", "commitCount")
    raw_tagged = _either_field(review, "tagged_count", "taggedCount")
    commit_count = count_of(raw_commit)
    tagged_count = count_of(raw_tagged)
    if not _is_integer(commit_count) or not _is_integer(tagged_count):
        return {
            "warn": "review did not report usable commit/trailer counts "
            f"({_js_text(raw_commit)}/{_js_text(raw_tagged)}) — Plan-Hash gate skipped"
        }
    if commit_count == 0:
        return _zero_commits(branch, base_branch, card_details, note_file)
    if tagged_count < commit_count:
        return {
            "blocked": "implement",
            "detail": f"only {_js_text(tagged_count)} of {_js_text(commit_count)} "
            f"commits on {branch} carry their Plan-Hash trailer, so a future run "
            "would read this branch as stale and hard-reset it. Nothing was pushed. "
            "Do NOT re-run this subtask until the trailers are added "
            "(interactively, by a human) or the work is otherwise preserved.",
        }
    return None


def review_commits_gate(
    review: object,
    branch: object,
    base_branch: object,
    card_details: object = None,
    note_file: object = None,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the commit count is unusable or a present
    note stands in for commits; the trailer count is never read.

    A ``porcelain`` that is not empty once read as text and stripped is ``review_gate``'s dirty-tree verdict, whatever the
    count. Else a ``commit_count`` (or, when that is missing or ``None``, ``commitCount``) that is not a whole number is
    ``{"warn": "review did not report a usable commit count (<value>)"}``, ``<value>`` the raw field as JS text; a count
    of 0 is ``review_gate``'s zero-commit verdict for ``branch``, ``base_branch``, ``card_details`` and ``note_file``;
    any other count is ``None``. A ``review`` that is not a mapping has no porcelain and no count. It never raises."""
    dirty = _dirty_tree(review)
    if dirty is not None:
        return dirty
    raw_commit = _either_field(review, "commit_count", "commitCount")
    commit_count = count_of(raw_commit)
    if not _is_integer(commit_count):
        return {"warn": f"review did not report a usable commit count ({_js_text(raw_commit)})"}
    if commit_count == 0:
        return _zero_commits(branch, base_branch, card_details, note_file)
    return None


_PLAN_HASH = re.compile(r"[0-9a-f]{8}")


def is_plan_hash(value: object) -> bool:
    """``True`` only for a ``str`` of exactly 8 lowercase hex characters."""
    return isinstance(value, str) and _PLAN_HASH.fullmatch(value) is not None


def plan_hash_mismatch(recorded: object, reported: object) -> str | None:
    """The warning text, or ``None`` when either hash is unusable or they agree."""
    if not is_plan_hash(recorded) or not is_plan_hash(reported):
        return None
    if recorded == reported:
        return None
    return (
        f"review reported plan_hash {reported}, but docs_commit recorded "
        f"{recorded}; the recorded value is authoritative and the report is "
        "ignored (the plan file may have changed after its trailers were written)."
    )


def plan_hash_gate(recorded: object, reported: object) -> dict[str, str] | None:
    """``{"warn": ...}`` when the reported hash differs from the recorded one, else ``None``; it never blocks."""
    detail = plan_hash_mismatch(recorded, reported)
    return None if detail is None else {"warn": detail}


def stale_branch_gate(result: object) -> dict[str, str] | None:
    """``{"warn": ...}`` naming the preserved ref when the result carries one, else ``None``."""
    preserved = _field(result, "preserved_ref")
    if not preserved:
        return None
    return {
        "warn": f"branch held only commits of an older plan; preserved at {preserved} "
        "and recreated from the base"
    }


def exploration_output_gate(
    explore: object,
    provided_verification: object,
) -> dict[str, str] | None:
    """``None`` when the explore result is plausible, else a verdict with a detail."""
    raw_summary = _field(explore, "summary")
    summary = ("" if not raw_summary else str(raw_summary)).strip()
    if len(summary) < MIN_SUMMARY_LENGTH or summary.lower() in PLACEHOLDER_SUMMARIES:
        return {
            "detail": "exploration summary is implausibly short/placeholder for real "
            f"findings on a subtask: {_json(summary[:80])}"
        }

    full_suite = _either_field(
        _field(explore, "verification"), "full_suite", "fullSuite"
    )
    if not isinstance(full_suite, list):
        return {"detail": "exploration did not return an array for verification.fullSuite"}

    if provided_verification:
        want = _json(_field(provided_verification, "fullSuite") or [])
        got = _json(full_suite)
        if got != want:
            return {
                "detail": "exploration did not return the caller-provided "
                f"verification.fullSuite unchanged (expected {want}, got {got})"
            }
        return None

    if any(not isinstance(cmd, str) or len(cmd.strip()) < 3 for cmd in full_suite):
        return {
            "detail": "exploration's verification.fullSuite contains an implausible "
            f"command: {_json(full_suite)}"
        }
    return None


def verification_passed_gate(result: object) -> dict[str, str] | None:
    """``None`` when the suite passed, else a blocked verdict."""
    if not isinstance(result, Mapping):
        return {
            "blocked": "verification",
            "detail": (
                "no verification result to judge: the verify step returned "
                f"{_js_text(result)} instead of a result mapping, so nothing "
                "established that this subtask's tests are green."
            ),
        }
    if result.get("passed") is True:
        return None
    detail = str(result.get("detail") or "").strip()
    return {
        "blocked": "verification",
        "detail": detail
        or (
            "the verification suite did not pass and reported no detail "
            f"(result: {_json(dict(result))})"
        ),
    }


def implement_blocked_gate(result: object) -> dict[str, str] | None:
    """``None`` when the coder was not blocked, else a blocked verdict."""
    if not isinstance(result, Mapping):
        return {
            "blocked": "implement",
            "detail": (
                "no implement result to judge: the implement phase returned "
                f"{_js_text(result)} instead of a result mapping, so nothing "
                "established that the coder finished its work."
            ),
        }
    if result.get("blocked") is not True:
        return None
    detail = str(result.get("blocked_reason") or "").strip()
    return {
        "blocked": "implement",
        "detail": detail or "the coder reported blocked: true but gave no reason",
    }


def critic_blockers_gate(result: object) -> dict[str, str] | None:
    """``None`` when the critic found no blockers, else a blocked verdict; a result that is not a mapping is a block."""
    if not isinstance(result, Mapping):
        return {"blocked": "validation", "detail": "the validator returned nothing"}
    if not _field(result, "blockers"):
        return None
    raw_reason = _field(result, "reason")
    reason = ("" if not raw_reason else _js_text(raw_reason)).strip()
    return {
        "blocked": "validation",
        "detail": reason or "spec has unresolvable blockers",
    }


def review_blockers_gate(result: object) -> dict[str, str] | None:
    """``None`` when the reviewer left nothing open, else a blocked verdict; a result that is not a mapping is a block, and
    a truthy ``unresolved_blockers`` that cannot be iterated is one blocker."""
    if not isinstance(result, Mapping):
        return {"blocked": "review", "detail": "the review stage returned nothing"}
    raw_blockers = _field(result, "unresolved_blockers") or []
    blockers = list(raw_blockers) if isinstance(raw_blockers, Iterable) else [raw_blockers]
    if not blockers:
        return None
    return {
        "blocked": "review",
        "detail": (
            f"review left {len(blockers)} unresolved blocker(s): "
            f"{'; '.join(map(_js_text, blockers))}"
        ),
    }


def _plan_hash_of(result: object) -> object:
    """The ``plan_hash`` field of a result, or ``None`` when it is not a mapping."""
    return result.get("plan_hash") if isinstance(result, Mapping) else None


def plan_hash_gate_adapter(
    docs_commit: object = None, review: object = None
) -> dict[str, str] | None:
    """``plan_hash_gate`` over the ``plan_hash`` of the docs-commit and review results; a missing result passes."""
    return plan_hash_gate(_plan_hash_of(docs_commit), _plan_hash_of(review))


def step_ok_gate(result: object) -> dict[str, str] | None:
    """``None`` when ``result`` is a mapping whose ``ok`` is exactly ``True``, whatever its ``feedback``; else a blocked
    verdict at ``step``.

    A mapping whose ``ok`` is anything else is blocked with its ``feedback`` as text, stripped, as the detail, or with
    "the step answered ok: false and gave no feedback" when that is empty or the feedback is missing or ``None``. A
    ``result`` that is not a mapping is blocked with "the step returned nothing". It reads nothing but ``result`` and
    never raises.
    """
    if not isinstance(result, Mapping):
        return {"blocked": "step", "detail": "the step returned nothing"}
    if result.get("ok") is True:
        return None
    feedback = result.get("feedback")
    detail = "" if feedback is None else str(feedback).strip()
    return {"blocked": "step", "detail": detail or "the step answered ok: false and gave no feedback"}
