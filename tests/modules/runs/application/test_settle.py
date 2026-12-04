"""Use case: check `run`'s flags and settle the settings a new run starts with."""

import json
from pathlib import Path

import pytest

from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.story_rig import ROOT, TASK_PHASES, a_settle_rig
from unlit.modules.runs.application.logic.base_branch import ORIGIN_HEAD
from unlit.modules.runs.contract import RecordedSettings, RunFlagRefused, RunSettled, SettleRefused, SettleRun
from unlit.modules.runs.domain.errors import (
    InvalidProfileError,
    IsolationUnavailableError,
    RecordsRefusedError,
    UnreadableProfileError,
)
from unlit.modules.runs.domain.settings import ProfileValues

FOLDER = Path("rel/repo")
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
TIMEOUT = "'--harness-timeout'"
FROM_ENV = "--verify-from-env"
HOSTILE = ["pytest -k 'not slow'", 'echo "q"', "back\\slash", "a\nb", "café", ""]
TASK_TEXT = ", ".join(TASK_PHASES)
PROFILE = ProfileValues(base_branch="trunk", verify=("profile suite",), harness_timeout=900.0)
FROM_PROFILE = RecordedSettings(base_branch="trunk", verify=("profile suite",), harness_timeout=900.0)
PROFILE_FILE = ROOT / "unlit.toml"
FALLBACK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
UNAVAILABLE = IsolationUnavailableError("bwrap", "bwrap --ro-bind / / true: exit 1")
MILESTONE = SettleRun(FOLDER, milestone="M3", branch_prefix="m3")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, MILESTONE, RunSettled(ROOT, RecordedSettings(), "main", "bwrap"), id="settled"),
    pytest.param({"profile": PROFILE}, MILESTONE, RunSettled(ROOT, FROM_PROFILE, "trunk", "bwrap"),
                 id="settled-from-profile"),
    pytest.param(
        {"profile": PROFILE},
        SettleRun(FOLDER, milestone="M3", branch_prefix="m3", base_branch="main", max_concurrent=2, isolation="none",
                  verify=("flag suite",), harness_timeouts=("600",), max_limit_wait_hours=1.5),
        RunSettled(ROOT, RecordedSettings(base_branch="main", max_concurrent=2, isolation="none", verify=("flag suite",),
                                          harness_timeout=600.0, max_limit_wait_hours=1.5), "main", "direct"),
        id="flags-over-profile",
    ),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", verify_from_env=True, verify_json='["uv run pytest"]'),
                 RunSettled(ROOT, RecordedSettings(verify=("uv run pytest",)), "main", "bwrap"), id="from-env-suite"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", verify_from_env=True, verify_json=json.dumps(HOSTILE)),
                 RunSettled(ROOT, RecordedSettings(verify=tuple(HOSTILE)), "main", "bwrap"), id="from-env-hostile"),
    pytest.param({"profile": PROFILE}, SettleRun(FOLDER, card="c1", branch_prefix="m3", verify_from_env=True, verify_json="[]"),
                 RunSettled(ROOT, FROM_PROFILE, "trunk", "bwrap"), id="from-env-empty-list"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", verify_from_env=True),
                 RunFlagRefused(FROM_ENV, "--verify-from-env needs UNLIT_VERIFY_JSON, and it is unset"), id="from-env-unset"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", verify_from_env=True, verify_json='["SECRET", 1]'),
                 RunFlagRefused(FROM_ENV, "UNLIT_VERIFY_JSON is not a JSON list of strings"), id="from-env-bad-value"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", verify=("x",), verify_from_env=True, verify_json="[]"),
                 RunFlagRefused(FROM_ENV, "--verify and --verify-from-env are exclusive"), id="from-env-with-verify"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", harness_timeouts=("900", "implement=3600")),
                 RunSettled(ROOT, RecordedSettings(harness_timeout=900.0, harness_timeouts={"implement": 3600.0}), "main",
                            "bwrap"),
                 id="harness-timeouts"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3"), RunSettled(ROOT, RecordedSettings(), "main", "bwrap"),
                 id="no-harness-timeout"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", harness_timeouts=("59",)),
                 RunFlagRefused(TIMEOUT, "'59': seconds must be from 60 to 86400 inclusive"), id="flag-refused-timeout"),
    pytest.param({}, SettleRun(FOLDER, card="c1", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}"),
                 id="card-refuses-resolve"),
    pytest.param({}, SettleRun(FOLDER, story="Story 1", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}"),
                 id="story-refuses-resolve"),
    pytest.param({}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunSettled(ROOT, RecordedSettings(harness_timeouts={"resolve": 600.0}), "main", "bwrap"),
                 id="milestone-accepts-resolve"),
    pytest.param({}, SettleRun(FOLDER, board=True, harness_timeouts=("resolve=600",)),
                 RunSettled(ROOT, RecordedSettings(harness_timeouts={"resolve": 600.0}), "main", "bwrap"),
                 id="board-accepts-resolve"),
    pytest.param({}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", harness_timeouts=("bogus=600",)),
                 RunFlagRefused(TIMEOUT, f"'bogus=600': unknown phase 'bogus'; the agent phases are: {TASK_TEXT}, resolve"),
                 id="milestone-lists-resolve"),
    pytest.param({}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", dry_run=True, harness_timeouts=("abc",)),
                 RunFlagRefused(TIMEOUT, "'abc': 'abc' is not a number of seconds"),
                 id="dry-run-refuses-a-malformed-timeout"),
    pytest.param({}, SettleRun(FOLDER, card="c1", milestone="M3", branch_prefix="m3", harness_timeouts=("abc",)),
                 RunFlagRefused("'--card' / '--milestone'", "give --card or --milestone, not both"), id="flag-refused-target"),
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, MILESTONE,
                 SettleRefused("RepoDirError", REPO_DIR), id="repo-dir"),
    pytest.param({"profile": InvalidProfileError(PROFILE_FILE, [("run.max_concurrent", "must be at least 1")])}, MILESTONE,
                 SettleRefused("InvalidProfileError", f"{PROFILE_FILE} is not a valid profile: run.max_concurrent: must be at least 1"),
                 id="invalid-profile"),
    pytest.param({"profile": UnreadableProfileError(PROFILE_FILE, "bad toml")}, MILESTONE,
                 SettleRefused("UnreadableProfileError", f"{PROFILE_FILE} cannot be read: bad toml"), id="unreadable-profile"),
    pytest.param({"isolation": {"auto": ("direct", FALLBACK)}}, MILESTONE,
                 RunSettled(ROOT, RecordedSettings(), "main", "direct", FALLBACK), id="isolation-auto-falls-back"),
    pytest.param({}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", isolation="bwrap"),
                 RunSettled(ROOT, RecordedSettings(isolation="bwrap"), "main", "bwrap"), id="isolation-named"),
    pytest.param({"isolation": {"bwrap": UNAVAILABLE}}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", isolation="bwrap"),
                 SettleRefused("IsolationUnavailableError", str(UNAVAILABLE)), id="isolation-unavailable"),
    pytest.param({"isolation": {"auto": ("direct", FALLBACK)}},
                 SettleRun(FOLDER, milestone="M3", branch_prefix="m3", dry_run=True),
                 RunSettled(ROOT, RecordedSettings(), "main"), id="dry-run-probes-nothing"),
    pytest.param({}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", base_branch="trunk"),
                 RunSettled(ROOT, RecordedSettings(base_branch="trunk"), "trunk", "bwrap"), id="base-from-flag"),
    pytest.param({"profile": ProfileValues(base_branch="trunk")}, MILESTONE,
                 RunSettled(ROOT, RecordedSettings(base_branch="trunk"), "trunk", "bwrap"), id="base-from-profile"),
    pytest.param({"git": {ORIGIN_HEAD: "origin/trunk\n"}}, MILESTONE,
                 RunSettled(ROOT, RecordedSettings(), "trunk", "bwrap"), id="base-derived"),
    pytest.param({}, SettleRun(FOLDER, milestone="M3", branch_prefix="m3", base_branch="nope"),
                 SettleRefused("BaseBranchError", f"--base-branch 'nope' is not a branch of {ROOT}; existing branches: main, trunk"),
                 id="base-missing"),
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)},
                 SettleRun(FOLDER, milestone="M3", branch_prefix="m3", base_branch="nope"),
                 SettleRefused("RepoDirError", REPO_DIR), id="repo-dir-before-base"),
])
def test_settle(given, when, then):
    assert controller(a_settle_rig(**given)).settle(when) == then
