import hashlib
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle, VendoredFile, VendorLock

ROOT = Path("/bundles")
POLICY_PATH = ROOT / "coder" / "policy.toml"
LOCK_PATH = ROOT / "coder" / "VENDORED.lock"
METHODOLOGY = ROOT / "coder" / "methodology"
SYSTEM_PATH = ROOT / "coder" / "system.md"
TDD = b"# TDD\n\nRED, GREEN, REFACTOR.\n"
TDD_SHA = hashlib.sha256(TDD).hexdigest()
UPSTREAM = "superpowers/6.4.1/skills/test-driven-development/SKILL.md"


def a_policy(**changes):
    return {"allowed_tools": ["Read"], "max_attempts": 1, "default_model": {"claude": "opus"}, **changes}


def without(data, key):
    return {name: value for name, value in data.items() if name != key}


def an_entry(file="tdd.md", sha256=TDD_SHA):
    return VendoredFile(file=file, upstream=UPSTREAM, sha256=sha256)


@pytest.mark.parametrize("data", [
    pytest.param(without(a_policy(), "max_attempts"), id="a missing max_attempts is refused"),
    pytest.param(a_policy(max_attempts="two"), id="a text max_attempts is refused"),
    pytest.param(a_policy(max_attempts=0), id="a zero max_attempts is refused"),
    pytest.param(a_policy(retry_forever=True), id="an unknown key is refused"),
    pytest.param(a_policy(allowed_tools=[]), id="an empty allowed_tools is refused"),
    pytest.param(a_policy(allowed_tools=["Read", " "]), id="a blank allowed tool is refused"),
    pytest.param(a_policy(default_model={}), id="no harness default is refused"),
    pytest.param(a_policy(default_model={"Claude Code!": "opus"}), id="a key that is no harness name is refused"),
    pytest.param(a_policy(default_model={"claude": ""}), id="an empty model is refused"),
    pytest.param(a_policy(max_attempts=True), id="a boolean max_attempts is refused"),
    pytest.param(a_policy(required_capabilities=["browser", "  "]), id="a blank required capability is refused"),
])
def test_policy_parse(data):
    with pytest.raises(RoleBundleError) as caught:
        Policy.parse(data, role="coder", path=POLICY_PATH)
    assert caught.value.reason.startswith("policy.toml did not validate")
    assert (caught.value.role, caught.value.path) == ("coder", POLICY_PATH)


def test_a_policy_without_required_capabilities_has_none():
    assert Policy.parse(a_policy(), role="coder", path=POLICY_PATH).required_capabilities == []


def test_a_policy_keeps_every_field():
    data = {
        "allowed_tools": ["Read", "Edit", "Bash"],
        "max_attempts": 3,
        "required_capabilities": ["browser"],
        "default_model": {"claude": "sonnet", "codex": "gpt-5"},
    }
    assert Policy.parse(data, role="coder", path=POLICY_PATH) == Policy(
        allowed_tools=["Read", "Edit", "Bash"],
        max_attempts=3,
        required_capabilities=["browser"],
        default_model={"claude": "sonnet", "codex": "gpt-5"},
    )


@pytest.mark.parametrize("data", [
    pytest.param({"vendored": [{"file": "tdd.md", "upstream": "skills/tdd/SKILL.md"}]}, id="an entry without sha256 is refused"),
    pytest.param({"vendored": [{"file": "tdd.md", "sha256": "a" * 64}]}, id="an entry without upstream is refused"),
    pytest.param({"vendored": [{"file": "tdd.md", "upstream": "skills/tdd/SKILL.md", "sha256": 5}]},
                 id="a number sha256 is refused"),
    pytest.param({"vendored": [{"file": "tdd.md", "upstream": "skills/tdd/SKILL.md", "sha256": "nope"}]},
                 id="a sha256 that is no digest is refused"),
    pytest.param({"vendored": [{"file": "tdd.md", "upstream": "skills/tdd/SKILL.md", "sha256": "a" * 64, "notes": "hand-edited"}]},
                 id="an unknown key on an entry is refused"),
    pytest.param({"vendored": [], "source": "somewhere"}, id="an unknown top-level key is refused"),
])
def test_vendor_lock_parse(data):
    with pytest.raises(RoleBundleError) as caught:
        VendorLock.parse(data, role="coder", path=LOCK_PATH)
    assert caught.value.reason.startswith("VENDORED.lock did not validate")
    assert (caught.value.role, caught.value.path) == ("coder", LOCK_PATH)


def test_an_empty_list_is_a_valid_lock():
    assert VendorLock.parse({"vendored": []}, role="coder", path=LOCK_PATH) == VendorLock(vendored=[])


@pytest.mark.parametrize("name", [
    pytest.param("..", id="the parent folder is not a role name"),
    pytest.param(".", id="the folder itself is not a role name"),
    pytest.param("../coder", id="a name that climbs out is not a role name"),
    pytest.param("nested/coder", id="a nested path is not a role name"),
    pytest.param("", id="an empty name is not a role name"),
])
def test_check_name(name):
    with pytest.raises(RoleBundleError) as caught:
        RoleBundle.check_name(name, root=ROOT)
    assert (caught.value.reason, caught.value.role, caught.value.path) == ("not a role name", name, ROOT)


def test_a_plain_role_name_passes():
    assert RoleBundle.check_name("coder", root=ROOT) is None


@pytest.mark.parametrize("text", [
    pytest.param("", id="an empty system file is refused"),
    pytest.param("   \n\t\n", id="a blank system file is refused"),
])
def test_check_system(text):
    with pytest.raises(RoleBundleError) as caught:
        RoleBundle.check_system(text, role="coder", path=SYSTEM_PATH)
    assert (caught.value.reason, caught.value.role, caught.value.path) == ("system.md is empty", "coder", SYSTEM_PATH)


def test_a_non_blank_system_text_comes_back_as_it_is():
    text = "# Coder\n\n\ttrailing tab line\n"
    assert RoleBundle.check_system(text, role="coder", path=SYSTEM_PATH) == text


@pytest.mark.parametrize("file", [
    pytest.param("../system.md", id="a name that climbs out is no plain filename"),
    pytest.param("nested/tdd.md", id="a nested path is no plain filename"),
    pytest.param("..", id="the parent folder is no plain filename"),
])
def test_check_filename(file):
    with pytest.raises(RoleBundleError) as caught:
        an_entry(file).check_filename(role="coder", lock_path=LOCK_PATH)
    assert caught.value.reason == f"lock entry {file!r} is not a plain filename inside methodology/"
    assert caught.value.path == LOCK_PATH


def test_a_plain_filename_passes():
    assert an_entry("tdd.md").check_filename(role="coder", lock_path=LOCK_PATH) is None


def test_a_name_already_seen_in_the_lock_is_a_duplicate():
    with pytest.raises(RoleBundleError) as caught:
        an_entry("writing-plans.md").check_unique({"writing-plans.md"}, role="coder", lock_path=LOCK_PATH)
    assert (caught.value.reason, caught.value.path) == ("VENDORED.lock has two entries for 'writing-plans.md'", LOCK_PATH)


def test_a_name_not_seen_in_the_lock_is_unique():
    assert an_entry("tdd.md").check_unique({"writing-plans.md"}, role="coder", lock_path=LOCK_PATH) is None


def test_a_file_whose_bytes_differ_from_the_lock_has_drifted():
    tampered = TDD + b"and vibes.\n"
    digest = hashlib.sha256(tampered).hexdigest()
    with pytest.raises(RoleBundleError) as caught:
        an_entry().check_digest(tampered, role="coder", path=METHODOLOGY / "tdd.md")
    assert caught.value.reason == (
        f"vendored 'tdd.md' has drifted from {UPSTREAM}: VENDORED.lock records {TDD_SHA}, the file hashes to "
        f"{digest} -- re-sync deliberately or restore the file"
    )
    assert caught.value.path == METHODOLOGY / "tdd.md"


def test_a_file_whose_bytes_match_the_lock_passes():
    assert an_entry().check_digest(TDD, role="coder", path=METHODOLOGY / "tdd.md") is None


def test_methodology_names_with_no_lock_entry_are_orphans():
    lock = VendorLock(vendored=[an_entry("tdd.md")])
    with pytest.raises(RoleBundleError) as caught:
        lock.check_no_orphans(["zebra.md", "tdd.md", "stowaway.md"], role="coder", methodology_dir=METHODOLOGY)
    assert caught.value.reason == "methodology files with no VENDORED.lock entry: stowaway.md, zebra.md"
    assert caught.value.path == METHODOLOGY


def test_no_orphans_passes():
    lock = VendorLock(vendored=[an_entry("tdd.md")])
    assert lock.check_no_orphans(["tdd.md"], role="coder", methodology_dir=METHODOLOGY) is None


def test_a_loaded_bundle_is_immutable():
    bundle = RoleBundle(name="coder", system="Standing instructions.\n", policy=Policy.model_validate(a_policy()))
    with pytest.raises(ValidationError):
        bundle.system = "tampered"
