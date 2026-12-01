"""Masking: the values that differ between two passes of one scenario, replaced by stable placeholders; and `as_unlit`.

`mask` is applied to every recording before it is saved, so two passes of one scenario give the same text. A body in the lane form
(`observed.order == LANE_ORDER`) has its times masked by `lane-time`, unranked, instead of by `time`. `as_unlit` renames
the program in what `am` prints about itself; it is never applied on save, only by the replay.
"""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from tests.scenario.recording import FORMATS


class MaskError(ValueError):
    """Masking would make two keys of one object equal."""


LANE_ORDER = "lanes"
"""The value of `observed.order` in a body recorded in the lane form (`lanes.lane_form`)."""


@dataclass(frozen=True)
class Mask:
    """One named mask: the placeholder it writes and what it matches."""

    name: str
    placeholder: str
    description: str


MASKS = (
    Mask("heartbeat", "<heartbeat>", "the string value of a field named heartbeat_at, before times are ranked"),
    Mask(
        "claim-holder",
        "(pid <pid> on <host>, heartbeat <age>s ago)",
        "the holder's pid, host and heartbeat age a ClaimedError message names, inside any string value",
    ),
    Mask(
        "run-is-live",
        "in pid <pid> on <host> (heartbeat <age>s ago)",
        "the holder's pid, host and heartbeat age a RunIsLiveError message names, inside any string value",
    ),
    Mask(
        "dead-lease",
        "held by pid <pid> on <host>, last heartbeat <age>s ago",
        "the holder's pid, host and heartbeat age a DeadRunError message names for a dead lease, inside any string value",
    ),
    Mask("lane-time", "<lane-time:FORM>", "in a body whose observed.order is lanes only, an ISO time the time mask would match, unranked"),
    Mask("temp-root", "<tmp>", "the sandbox's temporary folder, as given and resolved, anywhere in a string"),
    Mask("board-file", "<board:N>", "a detached board's file stem, 8 digits T 6 digits Z - 64 hex, as a whole token"),
    Mask("backup-stamp", "am-<stamp>.db", "the stamp of am's default backup file, am- 8 digits T 6 digits Z .db, as a whole token"),
    Mask("run-id", "<run:N>", "am's run id, 8 digits T 6 digits Z - 8 hex, as a whole token"),
    Mask("uuid", "<uuid:N>", "a lowercase canonical uuid, as a whole token"),
    Mask("uuid-short", "<uuid8:N>", "the first 8 hex of a uuid found in the same recording, as a whole token"),
    Mask("time", "<time:N:FORM>", "an ISO date and time, with T or a space, optional fraction and zone, as a whole token"),
    Mask("sha", "<sha:N>", "40 lowercase hex, as a whole token"),
    Mask("hex32", "<hex32:N>", "32 lowercase hex, as a whole token"),
    Mask("timeout-seconds", "<seconds>", "a decimal number with a fraction between `timed out after ` and ` seconds`"),
    Mask("stale-stamp", "<stamp>", "a preserved stale branch's UTC stamp, 8 digits T 6 digits Z, right after `/<8 hex>-`"),
    Mask("docs-scratch", "<scratch>", "the random suffix of docs_commit's scratch folder, after `/agent-manager-docs-commit-`"),
    Mask("pid", "<pid:N>", "the integer value of a field named pid"),
    Mask("host", "<host>", "the string value of a field named host"),
    Mask("duration", "<duration>", "the number value of a field named duration"),
    Mask("limit-reset-day", "resets <day>", "the day a usage-limit line resets on, resets Mon d, as a whole token"),
    Mask("limit-reset-clock", "resets <clock> (UTC)", "the clock time a usage-limit line resets at, resets h:mmam (UTC), as a whole token"),
    Mask("limit-away", "that is <hours>h away", "how far away a usage-limit reset is, that is N.Nh away, as a whole token"),
    Mask("harness-killed", "killed after <seconds>s", "the seconds a killed harness's detail names, killed after N.Ns, as a whole token"),
    Mask("store-busy-elapsed", "over <seconds> s", "the seconds a StoreBusyError message names, over N.N s, as a whole token"),
    Mask("control-claims", "(sorted)", "the claims of am status's control block, which am orders by raw key: sorted once masked"),
)
"""Every mask, in the order `mask` applies them."""


def _token(pattern: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![A-Za-z0-9])(?:{pattern})(?![A-Za-z0-9])")


RUN_ID = _token(r"\d{8}T\d{6}Z-[0-9a-f]{8}")
UUID = _token(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
TIME = _token(r"\d{4}-\d{2}-\d{2}([T ])\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(Z|[+-]\d{2}:\d{2})?")
SHA = _token(r"[0-9a-f]{40}")
HEX32 = _token(r"[0-9a-f]{32}")
LIMIT_RESET_DAY = _token(r"resets [A-Z][a-z]{2} \d{1,2}")
LIMIT_RESET_CLOCK = _token(r"resets \d{1,2}:\d{2}[ap]m \(UTC\)")
LIMIT_AWAY = _token(r"that is \d+\.\dh away")
BOARD_FILE = _token(r"\d{8}T\d{6}Z-[0-9a-f]{64}")
"""A detached board's file stem (pin `orchestrate.py` l. 3175, `paths.project_digest` l. 49): the stamp, then the
sha256 of the resolved root."""

HARNESS_KILLED = _token(r"killed after \d+\.\ds")
"""The measured seconds in a killed harness's detail (pin `dispatch.py` l. 265, `{duration:.1f}`)."""

CLAIM_HOLDER = re.compile(r"\(pid \d+ on [^,()\s]+, heartbeat \d+(?:\.\d+)?s ago\)")
"""The holder `am` names in a `ClaimedError` message (pin `cli.py` l. 935-946)."""

CLAIM_HOLDER_PLACEHOLDER = "(pid <pid> on <host>, heartbeat <age>s ago)"
"""What `CLAIM_HOLDER` is replaced by."""

RUN_IS_LIVE = re.compile(r"in pid \d+ on [^\s()]+ \(heartbeat \d+(?:\.\d+)?s ago\)")
"""The holder `am` names in a `RunIsLiveError` message (pin `cli.py` l. 926-932)."""

RUN_IS_LIVE_PLACEHOLDER = "in pid <pid> on <host> (heartbeat <age>s ago)"
"""What `RUN_IS_LIVE` is replaced by."""

DEAD_LEASE = re.compile(r"held by pid \d+ on [^\s,]+, last heartbeat \d+s ago")
"""The holder `am` names in a `DeadRunError` message for a dead lease (pin `cli.py` l. 4235-4240; the age is whole
seconds, `_heartbeat_age`)."""

DEAD_LEASE_PLACEHOLDER = "held by pid <pid> on <host>, last heartbeat <age>s ago"
"""What `DEAD_LEASE` is replaced by."""

BACKUP_STAMP = _token(r"am-\d{8}T\d{6}Z\.db")
"""The file name of `am backup`'s default target (pin `paths.default_backup_path`): `am-` and a UTC stamp."""

BACKUP_STAMP_PLACEHOLDER = "am-<stamp>.db"
"""What `BACKUP_STAMP` is replaced by."""

STORE_BUSY_ELAPSED = _token(r"over \d+\.\d s")
"""The measured seconds in a `StoreBusyError` message (pin `store/db.py` l. 291-293, `{elapsed:.1f}`)."""

STORE_BUSY_PLACEHOLDER = "over <seconds> s"
"""What `STORE_BUSY_ELAPSED` is replaced by."""
TIMEOUT_SECONDS = re.compile(r"(?<=timed out after )\d+\.\d+(?= seconds)")
DOCS_SCRATCH = re.compile(r"(?<=/agent-manager-docs-commit-)[A-Za-z0-9_]{8}(?![A-Za-z0-9_])")
STALE_STAMP = re.compile(r"(?<=/[0-9a-f]{8}-)\d{8}T\d{6}Z(?![A-Za-z0-9-])")


def _walk_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _walk_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)


def _walk_pids(value: object) -> Iterator[int]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "pid" and type(item) is int:
                yield item
            yield from _walk_pids(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_pids(item)


def _numbered(pattern: re.Pattern[str], texts: list[str], label: str) -> Callable[[str], str]:
    numbers: dict[str, int] = {}
    for text in texts:
        for found in pattern.finditer(text):
            numbers.setdefault(found.group(0), len(numbers) + 1)
    return lambda text: pattern.sub(lambda found: f"<{label}:{numbers[found.group(0)]}>", text)


def _form(separator: str, zone: str | None) -> str:
    kind = "naive" if zone is None else "z" if zone == "Z" else "offset"
    return f"{'iso' if separator == 'T' else 'space'}-{kind}"


def _instant(text: str) -> datetime:
    moment = datetime.fromisoformat(text)
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _times(texts: list[str]) -> Callable[[str], str]:
    instants = sorted({_instant(found.group(0)) for text in texts for found in TIME.finditer(text)})
    ranks = {instant: rank for rank, instant in enumerate(instants, start=1)}

    def placeholder(found: re.Match[str]) -> str:
        return f"<time:{ranks[_instant(found.group(0))]}:{_form(found.group(1), found.group(2))}>"

    return lambda text: TIME.sub(placeholder, text)


def _lane_times() -> Callable[[str], str]:
    def placeholder(found: re.Match[str]) -> str:
        return f"<lane-time:{_form(found.group(1), found.group(2))}>"

    return lambda text: TIME.sub(placeholder, text)


def _in_lanes(body: dict) -> bool:
    observed = body.get("observed")
    return isinstance(observed, dict) and observed.get("order") == LANE_ORDER


def _temp_root(temp_root: Path) -> Callable[[str], str]:
    spellings = sorted({str(temp_root), str(temp_root.resolve())}, key=len, reverse=True)

    def replace(text: str) -> str:
        for spelling in spellings:
            text = text.replace(spelling, "<tmp>")
        return text

    return replace


def _stages(body: dict, temp_root: Path) -> list[Callable[[str], str]]:
    texts = list(_walk_strings(body))
    stages: list[Callable[[str], str]] = []

    def learn(stage: Callable[[str], str]) -> None:
        nonlocal texts
        stages.append(stage)
        texts = [stage(text) for text in texts]

    learn(_temp_root(temp_root))
    learn(_numbered(BOARD_FILE, texts, "board"))
    learn(lambda text: BACKUP_STAMP.sub(BACKUP_STAMP_PLACEHOLDER, text))
    learn(_numbered(RUN_ID, texts, "run"))
    uuids: dict[str, int] = {}
    for text in texts:
        for found in UUID.finditer(text):
            uuids.setdefault(found.group(0), len(uuids) + 1)
    learn(lambda text: UUID.sub(lambda found: f"<uuid:{uuids[found.group(0)]}>", text))
    shorts: dict[str, int] = {}
    for full, number in uuids.items():
        shorts.setdefault(full[:8], number)
    if shorts:
        short = _token("|".join(sorted(shorts)))
        learn(lambda text: short.sub(lambda found: f"<uuid8:{shorts[found.group(0)]}>", text))
    learn(_lane_times() if _in_lanes(body) else _times(texts))
    learn(_numbered(SHA, texts, "sha"))
    learn(_numbered(HEX32, texts, "hex32"))
    learn(lambda text: TIMEOUT_SECONDS.sub("<seconds>", text))
    learn(lambda text: STALE_STAMP.sub("<stamp>", text))
    learn(lambda text: DOCS_SCRATCH.sub("<scratch>", text))
    learn(lambda text: LIMIT_RESET_DAY.sub("resets <day>", text))
    learn(lambda text: LIMIT_RESET_CLOCK.sub("resets <clock> (UTC)", text))
    learn(lambda text: LIMIT_AWAY.sub("that is <hours>h away", text))
    learn(lambda text: HARNESS_KILLED.sub("killed after <seconds>s", text))
    learn(lambda text: STORE_BUSY_ELAPSED.sub(STORE_BUSY_PLACEHOLDER, text))
    return stages


def _field(key: str, value: object, pids: dict[int, int]) -> tuple[bool, object]:
    if key == "pid" and type(value) is int:
        return True, f"<pid:{pids[value]}>"
    if key == "host" and isinstance(value, str):
        return True, "<host>"
    if key == "duration" and type(value) in (int, float):
        return True, "<duration>"
    return False, value


def _rebuild(value: object, text: Callable[[str], str], pids: dict[int, int], path: str) -> object:
    if isinstance(value, str):
        return text(value)
    if isinstance(value, list):
        return [_rebuild(item, text, pids, f"{path}[{index}]") for index, item in enumerate(value)]
    if not isinstance(value, dict):
        return value
    rebuilt: dict[str, object] = {}
    raw_keys: dict[str, str] = {}
    for key, item in value.items():
        masked = text(key)
        if masked in raw_keys:
            raise MaskError(f"masking {path or 'the body'} would merge its keys {raw_keys[masked]!r} and {key!r} into {masked!r}")
        raw_keys[masked] = key
        replaced, item = _field(key, item, pids)
        here = f"{path}.{key}" if path else key
        rebuilt[masked] = item if replaced else _rebuild(item, text, pids, here)
    return rebuilt


def mask(body: dict, temp_root: Path) -> dict:
    """`body` with every value of `MASKS` replaced by its placeholder; `body` itself is not changed.

    One raw value gets one placeholder wherever it appears: as a value, inside a longer string, or as an object key.
    Masking that would make two keys of one object equal raises `MaskError` naming the object and both raw keys.
    """
    body = _without_holders(_without_heartbeats(body))
    stages = _stages(body, temp_root)
    pids: dict[int, int] = {}
    for pid in _walk_pids(body):
        pids.setdefault(pid, len(pids) + 1)

    def text(value: str) -> str:
        for stage in stages:
            value = stage(value)
        return value

    return _sorted_control_claims(_rebuild(body, text, pids, ""))


def _without_heartbeats(value: object) -> object:
    if isinstance(value, list):
        return [_without_heartbeats(item) for item in value]
    if not isinstance(value, dict):
        return value
    return {
        key: "<heartbeat>" if key == "heartbeat_at" and isinstance(item, str) else _without_heartbeats(item)
        for key, item in value.items()
    }


def _without_holders(value: object) -> object:
    if isinstance(value, str):
        held = CLAIM_HOLDER.sub(CLAIM_HOLDER_PLACEHOLDER, value)
        return DEAD_LEASE.sub(DEAD_LEASE_PLACEHOLDER, RUN_IS_LIVE.sub(RUN_IS_LIVE_PLACEHOLDER, held))
    if isinstance(value, list):
        return [_without_holders(item) for item in value]
    if isinstance(value, dict):
        return {key: _without_holders(item) for key, item in value.items()}
    return value


CONTROL_KEYS = frozenset({"lease", "requests", "claims"})
"""The keys of `am status`'s control block, whose `claims` `am` lists in the order of their raw keys."""


def _sorted_control_claims(value: object) -> object:
    if isinstance(value, list):
        return [_sorted_control_claims(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt = {key: _sorted_control_claims(item) for key, item in value.items()}
    claims = rebuilt.get("claims")
    if set(rebuilt) == CONTROL_KEYS and isinstance(claims, list) and all(isinstance(claim, str) for claim in claims):
        rebuilt["claims"] = sorted(claims)
    return rebuilt


KEY_PREFIX = re.compile(r"(?<![A-Za-z0-9_-])am-key:")
VARIABLE_PREFIX = re.compile(r"(?<![A-Za-z0-9_])AM_(?=[A-Z])")
PROGRAM = re.compile(r"(?<![A-Za-z0-9_-])am(?![A-Za-z0-9_-])")


def _renamed(text: str) -> str:
    text = KEY_PREFIX.sub("unlit-key:", text)
    text = VARIABLE_PREFIX.sub("UNLIT_", text)
    return PROGRAM.sub("unlit", text)


def _renamed_value(value: object) -> object:
    if isinstance(value, str):
        return _renamed(value)
    if isinstance(value, list):
        return [_renamed_value(item) for item in value]
    if isinstance(value, dict):
        return {_renamed(key): _renamed_value(item) for key, item in value.items()}
    return value


def as_unlit(value: object) -> object:
    """`value` with the program renamed in every string and key: `am-key:` to `unlit-key:`, `AM_X` to `UNLIT_X`, the word `am` to `unlit`.

    A whole recording keeps its top-level `am` key and the pin's metadata under it. Never applied on save; the replay uses it.
    """
    if isinstance(value, dict) and frozenset(value) in FORMATS.values():
        return {key: item if key == "am" else _renamed_value(item) for key, item in value.items()}
    return _renamed_value(value)
