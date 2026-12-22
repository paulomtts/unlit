"""Use case: check `run`'s flags and settle the settings a new run starts with."""

import json

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import SILENT_PROFILE, Wired, a_repository, git, wired
from unlit.modules.runs.contract import RecordedSettings, RunFlagRefused, RunSettled, SettleRefused, SettleRun

NOWHERE = SANDBOX / "nowhere"
REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
TIMEOUT = "'--harness-timeout'"
FROM_ENV = "--verify-from-env"
HOSTILE = ["pytest -k 'not slow'", 'echo "q"', "back\\slash", "a\nb", "café", ""]
TASK_TEXT = "explore, spec, validate_spec, plan, validate_plan, implement, review"
PROFILE = '[run]\nbase_branch = "trunk"\n[verify]\ncommands = ["profile suite"]\n[harness]\ntimeout = 900\n'
TRUNK = {"trunk": ["t"]}
FROM_PROFILE = RecordedSettings(base_branch="trunk", verify=("profile suite",), harness_timeout=900.0)
PROFILE_FILE = REPO / "unlit.toml"
FALLBACK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
UNAVAILABLE = (
    "isolation bwrap is unavailable: bwrap --bind / / --dev-bind /dev /dev --proc /proc --unshare-pid --die-with-parent"
    " --new-session true exited 1 — pass --isolation none to run without it"
)
UNREADABLE = f"{PROFILE_FILE} cannot be read: Expected ']' at the end of a table declaration (at line 1, column 5)"
MILESTONE = SettleRun(REPO, milestone="M3", branch_prefix="m3")
ORIGIN_HEAD_AT_TRUNK = ("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")


def wired_over(given: dict) -> Wired:
    """The program over a new `REPO` holding `given`'s `profile` (silent when absent) and `branches`, with each of its
    `git` argument lists run in it, and its probe runner answering `given`'s `probes` (`bwrap` passes when absent)."""
    a_repository(branches=given.get("branches"), profile=given.get("profile", SILENT_PROFILE))
    for args in given.get("git", ()):
        git(REPO, *args)
    return wired(probes=given.get("probes", {"bwrap": 0}))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, MILESTONE, RunSettled(REPO, RecordedSettings(), "main", "bwrap"), id="settled"),
    pytest.param({"profile": PROFILE, "branches": TRUNK}, MILESTONE, RunSettled(REPO, FROM_PROFILE, "trunk", "bwrap"),
                 id="settled-from-profile"),
    pytest.param(
        {"profile": PROFILE, "branches": TRUNK},
        SettleRun(REPO, milestone="M3", branch_prefix="m3", base_branch="main", max_concurrent=2, isolation="none",
                  verify=("flag suite",), harness_timeouts=("600",), max_limit_wait_hours=1.5),
        RunSettled(REPO, RecordedSettings(base_branch="main", max_concurrent=2, isolation="none", verify=("flag suite",),
                                          harness_timeout=600.0, max_limit_wait_hours=1.5), "main", "direct"),
        id="flags-over-profile",
    ),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json='["uv run pytest"]'),
                 RunSettled(REPO, RecordedSettings(verify=("uv run pytest",)), "main", "bwrap"), id="from-env-suite"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json=json.dumps(HOSTILE)),
                 RunSettled(REPO, RecordedSettings(verify=tuple(HOSTILE)), "main", "bwrap"), id="from-env-hostile"),
    pytest.param({"profile": PROFILE, "branches": TRUNK},
                 SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json="[]"),
                 RunSettled(REPO, FROM_PROFILE, "trunk", "bwrap"), id="from-env-empty-list"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True),
                 RunFlagRefused(FROM_ENV, "--verify-from-env needs UNLIT_VERIFY_JSON, and it is unset"), id="from-env-unset"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json='["SECRET", 1]'),
                 RunFlagRefused(FROM_ENV, "UNLIT_VERIFY_JSON is not a JSON list of strings"), id="from-env-bad-value"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify=("x",), verify_from_env=True, verify_json="[]"),
                 RunFlagRefused(FROM_ENV, "--verify and --verify-from-env are exclusive"), id="from-env-with-verify"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", harness_timeouts=("900", "implement=3600")),
                 RunSettled(REPO, RecordedSettings(harness_timeout=900.0, harness_timeouts={"implement": 3600.0}), "main",
                            "bwrap"),
                 id="harness-timeouts"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3"), RunSettled(REPO, RecordedSettings(), "main", "bwrap"),
                 id="no-harness-timeout"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", harness_timeouts=("59",)),
                 RunFlagRefused(TIMEOUT, "'59': seconds must be from 60 to 86400 inclusive"), id="flag-refused-timeout"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}"),
                 id="card-refuses-resolve"),
    pytest.param({}, SettleRun(REPO, story="Story 1", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}"),
                 id="story-refuses-resolve"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunSettled(REPO, RecordedSettings(harness_timeouts={"resolve": 600.0}), "main", "bwrap"),
                 id="milestone-accepts-resolve"),
    pytest.param({}, SettleRun(REPO, board=True, harness_timeouts=("resolve=600",)),
                 RunSettled(REPO, RecordedSettings(harness_timeouts={"resolve": 600.0}), "main", "bwrap"),
                 id="board-accepts-resolve"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", harness_timeouts=("bogus=600",)),
                 RunFlagRefused(TIMEOUT, f"'bogus=600': unknown phase 'bogus'; the agent phases are: {TASK_TEXT}, resolve"),
                 id="milestone-lists-resolve"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", dry_run=True, harness_timeouts=("abc",)),
                 RunFlagRefused(TIMEOUT, "'abc': 'abc' is not a number of seconds"),
                 id="dry-run-refuses-a-malformed-timeout"),
    pytest.param({}, SettleRun(REPO, card="c1", milestone="M3", branch_prefix="m3", harness_timeouts=("abc",)),
                 RunFlagRefused("'--card' / '--milestone'", "give --card or --milestone, not both"), id="flag-refused-target"),
    pytest.param({}, SettleRun(NOWHERE, milestone="M3", branch_prefix="m3"), SettleRefused("RepoDirError", REPO_DIR),
                 id="repo-dir"),
    pytest.param({"profile": "[run]\nmax_concurrent = 0\n"}, MILESTONE,
                 SettleRefused("InvalidProfileError", f"{PROFILE_FILE} is not a valid profile: run.max_concurrent: must be 1 or more"),
                 id="invalid-profile"),
    pytest.param({"profile": "[run\n"}, MILESTONE, SettleRefused("UnreadableProfileError", UNREADABLE),
                 id="unreadable-profile"),
    pytest.param({"probes": {"bwrap": 1, "unshare": 1}}, MILESTONE,
                 RunSettled(REPO, RecordedSettings(), "main", "direct", FALLBACK), id="isolation-auto-falls-back"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", isolation="bwrap"),
                 RunSettled(REPO, RecordedSettings(isolation="bwrap"), "main", "bwrap"), id="isolation-named"),
    pytest.param({"probes": {"bwrap": 1}}, SettleRun(REPO, milestone="M3", branch_prefix="m3", isolation="bwrap"),
                 SettleRefused("IsolationUnavailableError", UNAVAILABLE), id="isolation-unavailable"),
    pytest.param({"probes": {}}, SettleRun(REPO, milestone="M3", branch_prefix="m3", dry_run=True),
                 RunSettled(REPO, RecordedSettings(), "main"), id="dry-run-probes-nothing"),
    pytest.param({"branches": TRUNK}, SettleRun(REPO, milestone="M3", branch_prefix="m3", base_branch="trunk"),
                 RunSettled(REPO, RecordedSettings(base_branch="trunk"), "trunk", "bwrap"), id="base-from-flag"),
    pytest.param({"profile": '[run]\nbase_branch = "trunk"\n', "branches": TRUNK}, MILESTONE,
                 RunSettled(REPO, RecordedSettings(base_branch="trunk"), "trunk", "bwrap"), id="base-from-profile"),
    pytest.param({"branches": {"origin/trunk": ["t"]}, "git": [ORIGIN_HEAD_AT_TRUNK]}, MILESTONE,
                 RunSettled(REPO, RecordedSettings(), "trunk", "bwrap"), id="base-derived"),
    pytest.param({"branches": TRUNK}, SettleRun(REPO, milestone="M3", branch_prefix="m3", base_branch="nope"),
                 SettleRefused("BaseBranchError", f"--base-branch 'nope' is not a branch of {REPO}; existing branches: main, trunk"),
                 id="base-missing"),
    pytest.param({}, SettleRun(NOWHERE, milestone="M3", branch_prefix="m3", base_branch="nope"),
                 SettleRefused("RepoDirError", REPO_DIR), id="repo-dir-before-base"),
])
def test_settle(given, when, then):
    assert wired_over(given).runs.settle(when) == then


def test_a_settle_without_the_flag_waits_five_hours_and_a_zero_flag_never_waits():
    runs = wired_over({}).runs

    assert (
        runs.settle(SettleRun(REPO, card="c1", branch_prefix="m3")),
        runs.settle(SettleRun(REPO, card="c1", branch_prefix="m3", max_limit_wait_hours=0.0)),
    ) == (
        RunSettled(REPO, RecordedSettings(max_limit_wait_hours=5.0), "main", "bwrap"),
        RunSettled(REPO, RecordedSettings(max_limit_wait_hours=0.0), "main", "bwrap"),
    )
