"""Masking and `as_unlit` on hand-built values: no `am`, no sandbox."""

import copy
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.scenario.masking import BACKUP_STAMP, CLAIM_HOLDER, DEAD_LEASE, MASKS, MaskError, as_unlit, mask
from tests.scenario.recording import dump

ROOT = Path("/tmp/unlit-one_card_run-0kxql3ca")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

UUID_M = "08e1692e-81be-4254-a3ac-5dc189b4d295"
UUID_S = "03f5a2e1-859b-4da0-a09b-8970a29d4f77"
UUID_T = "bb1aa3cb-c4f1-454a-bea9-fc24fc392953"
README = Path(__file__).with_name("README.md")


def _hexed(seed, label):
    return hashlib.sha256(f"{seed}-{label}".encode()).hexdigest()


def _uuid(seed, label):
    h = _hexed(seed, label)
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def _one_card_body(seed, root, subject="base", status="done"):
    """A body shaped like `one_card_run`'s, whose every varying value is drawn from `seed` and lies under `root`."""
    milestone, story, subtask = _uuid(seed, "milestone"), _uuid(seed, "story"), _uuid(seed, "subtask")
    run_id = f"20261130T1158{seed:02d}Z-{subtask[:8]}"
    branch = f"m1/task-subtask-{subtask[:8]}"
    project = f"{root}/sandbox/project"
    start = datetime(2026, 11, 30, 11, 58, seed, tzinfo=UTC)
    times = [start + timedelta(milliseconds=17 * step, microseconds=seed) for step in range(3)]
    base, tip, token = _hexed(seed, "base")[:40], _hexed(seed, "tip")[:40], _hexed(seed, "token")[:32]
    return {
        "cards": {"milestone": milestone, "story": story, "subtask": subtask},
        "commands": [
            {
                "argv": ["run", "--card", subtask, "--repo-dir", project],
                "envelope": {
                    "ok": True,
                    "data": {"run_id": run_id, "branch": branch, "worktree": f"{project}/.claude/worktrees/{branch}", "status": status},
                },
            }
        ],
        "board": {
            "after": [{"id": subtask, "comments": [{"author": "am", "body": f"am · done · run {run_id}\nam-key: {run_id}/{subtask}/done"}]}]
        },
        "git": {
            "branches": {"main": base, branch: tip},
            "log": {branch: [{"sha": tip, "parents": [base], "subject": subject}]},
            "contains": {branch: ["main"]},
        },
        "reads": {
            "status": {
                "run": {"id": run_id, "started_at": times[0].isoformat().replace("+00:00", "Z"), "finished_at": str(times[2])},
                "event": {"ts": times[1].isoformat().replace("+00:00", "Z"), "created_at": str(times[1])},
                "lease": {"token": token, "pid": 3000 + seed, "host": f"host-{seed}"},
                "attempts": [{"duration": 0.03 + seed / 1000}, {"duration": None}],
                "stdout": json.dumps({"card_id": subtask, "commit": tip}),
            }
        },
    }


@pytest.mark.parametrize(
    "body, expected",
    [
        pytest.param(
            {"path": f"{ROOT}/sandbox/project"}, {"path": "<tmp>/sandbox/project"}, id="temp-root: the sandbox folder becomes <tmp>"
        ),
        pytest.param({"run_id": "20261130T115805Z-bb1aa3cb"}, {"run_id": "<run:1>"}, id="run-id: am's run id becomes <run:1>"),
        pytest.param({"card_id": UUID_T}, {"card_id": "<uuid:1>"}, id="uuid: a card id becomes <uuid:1>"),
        pytest.param(
            {"card_id": UUID_T, "branch": "m1/task-subtask-bb1aa3cb"},
            {"card_id": "<uuid:1>", "branch": "m1/task-subtask-<uuid8:1>"},
            id="uuid-short: a branch's short id becomes <uuid8:1>, numbered as its uuid",
        ),
        pytest.param({"ts": "2026-11-30T11:58:05.767250Z"}, {"ts": "<time:1:iso-z>"}, id="time: a timestamp becomes <time:1:iso-z>"),
        pytest.param({"sha": "74cc2a03131684a8e97accdf1734b99876f33fc9"}, {"sha": "<sha:1>"}, id="sha: a commit becomes <sha:1>"),
        pytest.param({"token": "3a53275a57614178b361e5389abc1632"}, {"token": "<hex32:1>"}, id="hex32: a lease token becomes <hex32:1>"),
        pytest.param(
            {"message": "Command '['<python>', '-c', 'x']' timed out after 9.99998951802263 seconds"},
            {"message": "Command '['<python>', '-c', 'x']' timed out after <seconds> seconds"},
            id="timeout-seconds: the seconds a timed-out command had left become <seconds>",
        ),
        pytest.param(
            {"preserved_ref": "refs/am/stale/task-1/0123abcd-20261130T111236Z"},
            {"preserved_ref": "refs/am/stale/task-1/0123abcd-<stamp>"},
            id="stale-stamp: a preserved stale branch's time stamp becomes <stamp>",
        ),
        pytest.param(
            {"refs/am/stale/task-1/0123abcd-20261130T111236Z": "old tip"},
            {"refs/am/stale/task-1/0123abcd-<stamp>": "old tip"},
            id="stale-stamp: the stamp is replaced in a key too",
        ),
        pytest.param(
            {"argv": ["hash-object", "-w", "<tmp>/scratch/agent-manager-docs-commit-7_0mr9lj/commit"]},
            {"argv": ["hash-object", "-w", "<tmp>/scratch/agent-manager-docs-commit-<scratch>/commit"]},
            id="docs-scratch: the random suffix of docs_commit's scratch folder becomes <scratch>",
        ),
        pytest.param({"pid": 3178}, {"pid": "<pid:1>"}, id="pid: a process id becomes <pid:1>"),
        pytest.param({"host": "desktop"}, {"host": "<host>"}, id="host: a host name becomes <host>"),
        pytest.param({"duration": 0.0317}, {"duration": "<duration>"}, id="duration: a duration becomes <duration>"),
        pytest.param(
            {"heartbeat_at": "2026-11-30T11:58:05.767250+00:00"},
            {"heartbeat_at": "<heartbeat>"},
            id="heartbeat: a lease heartbeat becomes <heartbeat>",
        ),
        pytest.param(
            {"message": "card x is being driven by run y (pid 3178 on desktop, heartbeat 4s ago); wait for it"},
            {"message": "card x is being driven by run y (pid <pid> on <host>, heartbeat <age>s ago); wait for it"},
            id="claim-holder: a claim holder's pid, host and heartbeat age become placeholders",
        ),
        pytest.param(
            {"line": "You've hit your weekly limit · resets Dec 3, 8pm (UTC)"},
            {"line": "You've hit your weekly limit · resets <day>, 8pm (UTC)"},
            id="limit-reset-day: the day a weekly limit resets on becomes <day>",
        ),
        pytest.param(
            {"line": "You've hit your session limit · resets 4:37pm (UTC)"},
            {"line": "You've hit your session limit · resets <clock> (UTC)"},
            id="limit-reset-clock: the clock time a session limit resets at becomes <clock>",
        ),
        pytest.param(
            {"detail": "that is 77.2h away, over --max-limit-wait 6h"},
            {"detail": "that is <hours>h away, over --max-limit-wait 6h"},
            id="limit-away: the distance to a reset becomes <hours>",
        ),
        pytest.param(
            {"first": UUID_M, "control": {"lease": None, "requests": [], "claims": [f"card:{UUID_T}", f"card:{UUID_M}"]}},
            {"control": {"lease": None, "requests": [], "claims": ["card:<uuid:1>", "card:<uuid:2>"]}, "first": "<uuid:1>"},
            id="control-claims: a status control block's claims are sorted once masked",
        ),
    ],
)
def test_each_mask_replaces_its_values(body, expected):
    assert mask(body, ROOT) == expected


def test_temp_root_is_masked_in_its_given_and_resolved_spellings(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real)
    body = {"given": f"{link}/sandbox", "resolved": f"{real.resolve()}/sandbox"}

    assert mask(body, link) == {"given": "<tmp>/sandbox", "resolved": "<tmp>/sandbox"}


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"plan_hash": "8dd3cfd8"}, id="an 8-hex word that starts no uuid of the body is kept"),
        pytest.param({"short": "a" * 39, "long": "b" * 41}, id="39 and 41 hex runs are no sha"),
        pytest.param({"seq": 4, "gseq": 9, "exit_code": 0}, id="sequence numbers and exit codes are kept"),
        pytest.param({"timeout": 1800.0, "max_limit_wait_hours": 0.0, "harness_timeout": None}, id="settings are kept"),
        pytest.param({"duration": None}, id="a null duration is kept"),
        pytest.param({"duration": True}, id="a boolean duration is kept"),
        pytest.param({"pid": True}, id="a boolean pid is kept"),
        pytest.param({"pid": "3178"}, id="a pid that is a string is kept"),
        pytest.param({"word": "v" + "deadbeef" * 5 + "z"}, id="a hex run inside a longer word is kept"),
        pytest.param({"heartbeat_at": None}, id="a null heartbeat is kept"),
        pytest.param({"line": "You've hit your session limit · resets 5pm (UTC)"}, id="a fixed reset hour is kept"),
        pytest.param({"claims": ["card:b", "card:a"]}, id="claims outside a status control block keep their order"),
        pytest.param({"reason": "bwrap true timed out after 10s"}, id="a probe's whole-second timeout is kept"),
        pytest.param({"reason": "gave up after 9.5 seconds"}, id="seconds without timed out are kept"),
        pytest.param({"ratio": "0.75"}, id="a bare decimal is kept"),
        pytest.param({"ref": "refs/am/stale/task-1/x-20261130T111236Z"}, id="a stamp not after a slash and 8 hex is kept"),
        pytest.param({"ref": "refs/am/stale/task-1/0123abcd-20261130T111236Z-later"}, id="a stamp followed by a dash is kept"),
        pytest.param({"path": "<tmp>/scratch/other-prefix-7_0mr9lj/commit"}, id="a random suffix after another prefix is kept"),
        pytest.param({"path": "<tmp>/agent-manager-docs-commit-7_0mr9lj9/commit"}, id="a suffix longer than 8 is kept"),
    ],
)
def test_values_that_do_not_vary_are_kept(body):
    assert mask(body, ROOT) == body


def test_a_run_id_stays_the_run_id_masks_own():
    assert mask({"run_id": "20261130T111236Z-0123abcd"}, ROOT) == {"run_id": "<run:1>"}


def test_one_value_gets_one_placeholder_as_value_substring_and_key():
    body = {
        "cards": {"subtask": UUID_T},
        "comment": f"am-key: 20261130T115805Z-bb1aa3cb/{UUID_T}/done",
        "stdout": json.dumps({"card_id": UUID_T}),
        "contains": {UUID_T: [], "m1/task-subtask-bb1aa3cb": ["main"]},
    }

    assert mask(body, ROOT) == {
        "cards": {"subtask": "<uuid:1>"},
        "comment": "am-key: <run:1>/<uuid:1>/done",
        "stdout": json.dumps({"card_id": "<uuid:1>"}),
        "contains": {"<uuid:1>": [], "m1/task-subtask-<uuid8:1>": ["main"]},
    }


def test_numbering_follows_first_appearance():
    body = {"branch": "m1/task-subtask-bb1aa3cb", "cards": {"milestone": UUID_M, "story": UUID_S, "subtask": UUID_T}}

    assert mask(body, ROOT) == {
        "branch": "m1/task-subtask-<uuid8:3>",
        "cards": {"milestone": "<uuid:1>", "story": "<uuid:2>", "subtask": "<uuid:3>"},
    }


def test_times_are_ranked_by_instant_and_keep_their_spelling():
    body = {
        "late": "2026-11-30T11:58:07.000001Z",
        "middle": "2026-11-30T11:58:06Z",
        "early": "2026-11-30T11:58:05.767250Z",
        "early_again": "2026-11-30 11:58:05.767250+00:00",
        "naive": "2026-11-30T11:58:06",
        "offset": "2026-11-30T12:58:07.000001+01:00",
    }

    assert mask(body, ROOT) == {
        "late": "<time:3:iso-z>",
        "middle": "<time:2:iso-z>",
        "early": "<time:1:iso-z>",
        "early_again": "<time:1:space-offset>",
        "naive": "<time:2:iso-naive>",
        "offset": "<time:3:iso-offset>",
    }


def test_two_passes_that_differ_only_in_varying_values_mask_alike(tmp_path):
    first_root, second_root = tmp_path / "unlit-one_card_run-aaaa", tmp_path / "unlit-one_card_run-bbbb"
    first, second = _one_card_body(1, first_root), _one_card_body(2, second_root)

    assert dump(first) != dump(second)
    assert dump(mask(first, first_root)) == dump(mask(second, second_root))


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"subject": "another subject"}, id="a different commit subject stays different"),
        pytest.param({"status": "escalated"}, id="a different run status stays different"),
    ],
)
def test_a_real_difference_is_not_masked_away(tmp_path, changes):
    first_root, second_root = tmp_path / "unlit-one_card_run-aaaa", tmp_path / "unlit-one_card_run-bbbb"
    first, second = _one_card_body(1, first_root), _one_card_body(2, second_root, **changes)

    assert dump(mask(first, first_root)) != dump(mask(second, second_root))


def test_mask_does_not_change_its_input(tmp_path):
    body = _one_card_body(1, tmp_path)
    before = copy.deepcopy(body)

    mask(body, tmp_path)

    assert body == before


def test_mask_is_idempotent(tmp_path):
    once = mask(_one_card_body(1, tmp_path), tmp_path)

    assert mask(once, tmp_path) == once


def test_keys_that_would_merge_are_refused():
    two_uuids = {"contains": {f"x-{UUID_M}": [], f"x-{UUID_T}": []}}
    two_forms = {"contains": {"2026-11-30T11:58:05Z": [], "2026-11-30 11:58:05+00:00": []}}
    one_instant = {"contains": {"2026-11-30T11:58:05.5Z": [], "2026-11-30T11:58:05.500000Z": []}}

    assert mask(two_uuids, ROOT) == {"contains": {"x-<uuid:1>": [], "x-<uuid:2>": []}}
    assert mask(two_forms, ROOT) == {"contains": {"<time:1:iso-z>": [], "<time:1:space-offset>": []}}
    with pytest.raises(MaskError) as caught:
        mask(one_instant, ROOT)
    assert "contains" in str(caught.value)
    assert "2026-11-30T11:58:05.5Z" in str(caught.value)
    assert "2026-11-30T11:58:05.500000Z" in str(caught.value)


@pytest.mark.parametrize(
    "value, expected",
    [
        pytest.param({"author": "am"}, {"author": "unlit"}, id="the comment author am becomes unlit"),
        pytest.param("am · done · run <run:1>", "unlit · done · run <run:1>", id="am's comment heading names unlit"),
        pytest.param("see: am status <run:1>", "see: unlit status <run:1>", id="a command hint names unlit"),
        pytest.param("am-key: <run:1>/<uuid:1>/done", "unlit-key: <run:1>/<uuid:1>/done", id="the am key becomes the unlit key"),
        pytest.param("AM_RUN_ID=1", "UNLIT_RUN_ID=1", id="an AM_ variable becomes an UNLIT_ variable"),
        pytest.param({"AM_CARD_ID": "x"}, {"UNLIT_CARD_ID": "x"}, id="an AM_ variable as a key is renamed"),
    ],
)
def test_as_unlit_renames_the_program(value, expected):
    assert as_unlit(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("agent-manager", id="agent-manager is kept"),
        pytest.param("amend", id="amend is kept"),
        pytest.param("ham", id="ham is kept"),
        pytest.param("Am", id="a capital Am is kept"),
        pytest.param("PAM_X", id="PAM_X is kept"),
        pytest.param("AM_x", id="AM_ before a lowercase letter is kept"),
        pytest.param([3, 0.5, True, None], id="numbers, booleans and null are kept"),
    ],
)
def test_as_unlit_leaves_other_words_alone(value):
    assert as_unlit(value) == value


def test_as_unlit_keeps_the_pin_metadata():
    value = {
        "format": 1,
        "scenario": "one_card_run",
        "am": {"commit": "74cc2a03131684a8e97accdf1734b99876f33fc9"},
        "cards": {},
        "commands": [],
        "events": [],
        "final_status": {},
        "board": {"after": [{"comments": [{"author": "am", "body": "x"}]}]},
        "git": {},
        "reads": {},
    }

    renamed = as_unlit(value)

    assert renamed == {**value, "board": {"after": [{"comments": [{"author": "unlit", "body": "x"}]}]}}


def test_a_heartbeat_takes_no_time_rank():
    early = {
        "acquired_at": "2026-11-30T11:58:01+00:00",
        "heartbeat_at": "2026-11-30T11:58:02+00:00",
        "finished_at": "2026-11-30T11:58:03+00:00",
    }
    late = {**early, "heartbeat_at": "2026-11-30T11:58:09+00:00"}

    assert mask(early, ROOT) == mask(late, ROOT) == {
        "acquired_at": "<time:1:iso-offset>",
        "heartbeat_at": "<heartbeat>",
        "finished_at": "<time:2:iso-offset>",
    }


def test_as_unlit_keeps_the_pin_metadata_of_a_format_2_recording():
    value = {
        "format": 2,
        "scenario": "story_two_in_sequence",
        "am": {"commit": "74cc2a03131684a8e97accdf1734b99876f33fc9"},
        "cards": {},
        "commands": [],
        "streams": [],
        "runs": [],
        "listing": {},
        "board": {},
        "git": {},
        "observed": {"report": {"resume": "am resume r1"}},
    }

    assert as_unlit(value) == {**value, "observed": {"report": {"resume": "unlit resume r1"}}}


def test_the_readme_lists_every_mask():
    text = README.read_text(encoding="utf-8")

    assert [m.name for m in MASKS] == [
        "heartbeat",
        "claim-holder",
        "run-is-live",
        "dead-lease",
        "lane-time",
        "temp-root",
        "board-file",
        "backup-stamp",
        "run-id",
        "uuid",
        "uuid-short",
        "time",
        "sha",
        "hex32",
        "timeout-seconds",
        "stale-stamp",
        "docs-scratch",
        "pid",
        "host",
        "duration",
        "limit-reset-day",
        "limit-reset-clock",
        "limit-away",
        "harness-killed",
        "store-busy-elapsed",
        "control-claims",
    ]
    assert [m.name for m in MASKS if f"`{m.name}`" not in text] == []


def test_lane_time_masks_only_lane_recordings():
    times = {
        "started_at": "2026-11-30T11:58:03+00:00",
        "ended_at": "2026-11-30 11:58:01.250000+00:00",
        "ts": "2026-11-30T11:58:02Z",
    }

    lanes = mask({"times": times, "observed": {"order": "lanes"}}, ROOT)
    plain = mask({"times": times, "observed": {}}, ROOT)

    assert lanes["times"] == {"started_at": "<lane-time:iso-offset>", "ended_at": "<lane-time:space-offset>", "ts": "<lane-time:iso-z>"}
    assert "<time:" not in json.dumps(lanes)
    assert plain["times"] == {"started_at": "<time:3:iso-offset>", "ended_at": "<time:1:space-offset>", "ts": "<time:2:iso-z>"}


def test_a_heartbeat_in_a_lane_recording_is_still_a_heartbeat():
    lease = {"heartbeat_at": "2026-11-30T11:58:02+00:00", "acquired_at": "2026-11-30T11:58:01+00:00"}
    body = {"lease": lease, "observed": {"order": "lanes"}}

    assert mask(body, ROOT)["lease"] == {"heartbeat_at": "<heartbeat>", "acquired_at": "<lane-time:iso-offset>"}


def test_claim_holder_masks_only_the_holder():
    run_id = "20261130T115805Z-bb1aa3cb"
    message = (
        f"card {UUID_T} is being driven by run {run_id} (pid 41234 on build-01.example.net, heartbeat 3.5s ago);"
        f" wait for it, or `am pause {run_id}`"
    )
    live = "run is still running in pid 41234 on build-01 (heartbeat 3s ago)"

    masked = mask({"message": message, "live": live}, ROOT)

    assert masked == {
        "message": (
            "card <uuid:1> is being driven by run <run:1> (pid <pid> on <host>, heartbeat <age>s ago);"
            " wait for it, or `am pause <run:1>`"
        ),
        "live": "run is still running in pid <pid> on <host> (heartbeat <age>s ago)",
    }
    assert CLAIM_HOLDER.search(live) is None


STAMP = "20261130T120000Z"
DIGEST_ONE = hashlib.sha256(b"/tmp/one").hexdigest()
DIGEST_TWO = hashlib.sha256(b"/tmp/two").hexdigest()
BOARDS = f"{ROOT}/sandbox/data/agent-manager/boards"


def test_board_file_masks_a_detached_board_s_stem_and_numbers_each():
    first, second = f"{STAMP}-{DIGEST_ONE}", f"20261130T120001Z-{DIGEST_TWO}"
    body = {"log": f"{BOARDS}/{first}.log", "report": f"{BOARDS}/{first}.report.json", "other": f"{BOARDS}/{second}.log"}

    assert mask(body, ROOT) == {
        "log": "<tmp>/sandbox/data/agent-manager/boards/<board:1>.log",
        "report": "<tmp>/sandbox/data/agent-manager/boards/<board:1>.report.json",
        "other": "<tmp>/sandbox/data/agent-manager/boards/<board:2>.log",
    }


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(f"{STAMP}-{DIGEST_ONE[:63]}", id="63 hex"),
        pytest.param(f"{STAMP}-{DIGEST_ONE}a", id="65 hex"),
        pytest.param(f"x{STAMP}-{DIGEST_ONE}", id="a stem glued to a letter"),
    ],
)
def test_board_file_leaves_what_is_not_a_whole_stem(text):
    assert mask({"text": text}, ROOT) == {"text": text}


def test_board_file_and_run_id_mask_one_string_apart():
    text = f"board {STAMP}-{DIGEST_ONE} ran 20261130T120000Z-0aaaaaaa"

    assert mask({"text": text}, ROOT) == {"text": "board <board:1> ran <run:1>"}


@pytest.mark.parametrize(
    "detail, expected",
    [
        pytest.param(
            "the harness timed out and was killed after 60.1s",
            "the harness timed out and was killed after <seconds>s",
            id="seconds to a tenth are masked",
        ),
        pytest.param("killed after 60s", "killed after 60s", id="whole seconds are kept"),
        pytest.param("killed after s", "killed after s", id="no seconds are kept"),
    ],
)
def test_harness_killed_masks_only_the_measured_seconds(detail, expected):
    assert mask({"detail": detail}, ROOT) == {"detail": expected}


def test_run_is_live_masks_the_holder_and_numbers_the_run():
    run_id = "20261130T115805Z-bb1aa3cb"
    message = (
        f"run {run_id} is still running in pid 41234 on build-01.example.net (heartbeat 3.5s ago);"
        f" wait for it to exit, or `am status {run_id}`"
    )

    assert mask({"message": message}, ROOT) == {
        "message": (
            "run <run:1> is still running in pid <pid> on <host> (heartbeat <age>s ago);"
            " wait for it to exit, or `am status <run:1>`"
        )
    }


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("in pid 7 on host (heartbeat 12s ago)", id="whole seconds"),
        pytest.param("in pid 7 on a.b-c.example (heartbeat 0.25s ago)", id="a dotted host and a fraction"),
    ],
)
def test_run_is_live_masks_each_holder_shape(text):
    assert mask({"text": text}, ROOT) == {"text": "in pid <pid> on <host> (heartbeat <age>s ago)"}


def test_a_claimed_error_is_masked_by_claim_holder_only():
    message = "branch m10-integrate is being driven by run 20261130T115805Z-bb1aa3cb (pid 4242 on h, heartbeat 1s ago)"

    assert mask({"message": message}, ROOT) == {
        "message": "branch m10-integrate is being driven by run <run:1> (pid <pid> on <host>, heartbeat <age>s ago)"
    }


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("the lease names pid 12", id="a bare pid"),
        pytest.param("in pid 12 on host", id="no heartbeat"),
        pytest.param("in pid x on host (heartbeat 3s ago)", id="no digits"),
    ],
)
def test_run_is_live_leaves_other_texts(text):
    assert mask({"text": text}, ROOT) == {"text": text}


@pytest.mark.parametrize(
    "message, expected",
    [
        pytest.param(
            "record_attempt: the database stayed busy or locked through 1 attempt(s) over 30.1 s"
            " (retry budget: 5 attempts within 10 s)",
            "record_attempt: the database stayed busy or locked through 1 attempt(s) over <seconds> s"
            " (retry budget: 5 attempts within 10 s)",
            id="seconds to a tenth are masked",
        ),
        pytest.param("over 30 s", "over 30 s", id="whole seconds are kept"),
        pytest.param("cover 1.2 s", "cover 1.2 s", id="a longer word is kept"),
    ],
)
def test_store_busy_elapsed_masks_only_the_measured_seconds(message, expected):
    assert mask({"message": message}, ROOT) == {"message": expected}


def test_dead_lease_masks_the_holder_a_dead_run_error_names():
    run_id = "20261130T115805Z-bb1aa3cb"
    message = (
        f"run {run_id} is not running: its lease is held by pid 41234 on build-01.example-net, last heartbeat 12s ago;"
        f" `am resume {run_id}` picks it up, or `am reset {run_id}` closes it"
    )

    masked = mask({"message": message}, ROOT)

    assert masked == {
        "message": (
            "run <run:1> is not running: its lease is held by pid <pid> on <host>, last heartbeat <age>s ago;"
            " `am resume <run:1>` picks it up, or `am reset <run:1>` closes it"
        )
    }


def test_each_holder_is_masked_by_its_own_mask_only():
    claimed = "card x is being driven by run r (pid 41234 on h-1, heartbeat 3.5s ago); wait for it"
    live = "run r is still running in pid 41234 on h-1 (heartbeat 3s ago); wait for it"
    dead = "its lease is held by pid 41234 on h-1, last heartbeat 7s ago;"

    masked = mask({"claimed": claimed, "live": live, "dead": dead, "other": "held by pid x on h-1"}, ROOT)

    assert masked == {
        "claimed": "card x is being driven by run r (pid <pid> on <host>, heartbeat <age>s ago); wait for it",
        "live": "run r is still running in pid <pid> on <host> (heartbeat <age>s ago); wait for it",
        "dead": "its lease is held by pid <pid> on <host>, last heartbeat <age>s ago;",
        "other": "held by pid x on h-1",
    }
    assert DEAD_LEASE.search(claimed) is None
    assert DEAD_LEASE.search(live) is None


@pytest.mark.parametrize(
    "raw, expected",
    [
        pytest.param(
            f"{ROOT}/sandbox/data/agent-manager/backups/am-20261130T111236Z.db",
            "<tmp>/sandbox/data/agent-manager/backups/am-<stamp>.db",
            id="the default backup path",
        ),
        pytest.param("am-20261130T111236Z-72b33884", "am-<run:1>", id="a run id is the run-id mask's"),
        pytest.param("xam-20261130T111236Z.db", "xam-20261130T111236Z.db", id="not a whole token"),
    ],
)
def test_backup_stamp_masks_only_the_default_backup_file_s_stamp(raw, expected):
    assert mask({"path": raw}, ROOT) == {"path": expected}
    assert (BACKUP_STAMP.search(raw) is not None) == raw.endswith("/am-20261130T111236Z.db")
