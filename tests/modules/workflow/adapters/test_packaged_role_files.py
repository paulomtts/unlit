import hashlib
import tomllib
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.domain.errors import RoleBundleError

POLICY = """\
allowed_tools = ["Read", "Grep"]
max_attempts = 2
required_capabilities = []

[default_model]
claude = "sonnet"
"""

SHIPPED = ["coder", "explorer", "fixer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]

DEFAULT_MODELS = {
    "explorer": "sonnet",
    "spec_author": "opus",
    "planner": "opus",
    "spec_critic": "sonnet",
    "plan_critic": "sonnet",
    "coder": "sonnet",
    "reviewer": "opus",
    "resolver": "opus",
    "fixer": "opus",
}

SHIPPED_FILES = sorted(
    [f"{role}/{name}" for role in SHIPPED for name in ("system.md", "policy.toml", "VENDORED.lock")]
    + [
        "coder/methodology/test-driven-development.md",
        "planner/methodology/writing-plans.md",
        "spec_author/methodology/writing-plans.md",
    ]
)


def a_lock_entry(
    file: str, text: str, *, upstream: str = "superpowers/6.4.1/skills/writing-plans/SKILL.md", sha256: str | None = None
) -> str:
    digest = sha256 or hashlib.sha256(text.encode("utf-8")).hexdigest()
    return f'[[vendored]]\nfile = "{file}"\nupstream = "{upstream}"\nsha256 = "{digest}"\n'


def a_bundle(
    root: Path,
    name: str = "coder",
    *,
    system: str | None = "Standing instructions for the coder role.\n",
    policy: str | None = POLICY,
    lock: str | None = "vendored = []\n",
    methodology: dict[str, str] | None = None,
) -> Path:
    folder = root / name
    (folder / "methodology").mkdir(parents=True, exist_ok=True)
    if system is not None:
        (folder / "system.md").write_text(system, encoding="utf-8")
    if policy is not None:
        (folder / "policy.toml").write_text(policy, encoding="utf-8")
    if lock is not None:
        (folder / "VENDORED.lock").write_text(lock, encoding="utf-8")
    for file, text in (methodology or {}).items():
        (folder / "methodology" / file).write_text(text, encoding="utf-8")
    return folder


def role_files(root: Path) -> PackagedRoleFiles:
    return PackagedRoleFiles(LocalFiles(), root)


def load_error(root: Path, name: str = "coder") -> RoleBundleError:
    with pytest.raises(RoleBundleError) as caught:
        role_files(root).load(name)
    return caught.value


def shipped_lock(role: str) -> list[dict[str, str]]:
    path = PackagedRoleFiles.BUNDLES / role / "VENDORED.lock"
    return tomllib.loads(path.read_text(encoding="utf-8"))["vendored"]


def shipped(role: str):
    return PackagedRoleFiles(LocalFiles()).load(role)


def test_loading_a_bundle_returns_its_name_and_verbatim_system_text(tmp_path):
    system = "# Coder\n\nWrite the failing test first.\n\n\ttrailing tab line\n"
    folder = a_bundle(tmp_path, system=system)
    bundle = role_files(tmp_path).load("coder")
    assert (bundle.name, bundle.system) == ("coder", system)
    assert bundle.system == (folder / "system.md").read_text(encoding="utf-8")


def test_loading_a_bundle_exposes_every_policy_field(tmp_path):
    a_bundle(
        tmp_path,
        policy=(
            'allowed_tools = ["Read", "Edit", "Bash"]\n'
            "max_attempts = 3\n"
            'required_capabilities = ["browser"]\n'
            "\n"
            "[default_model]\n"
            'claude = "sonnet"\n'
            'codex = "gpt-5"\n'
        ),
    )
    policy = role_files(tmp_path).load("coder").policy
    assert policy.allowed_tools == ["Read", "Edit", "Bash"]
    assert policy.max_attempts == 3
    assert policy.required_capabilities == ["browser"]
    assert policy.default_model == {"claude": "sonnet", "codex": "gpt-5"}


def test_methodology_documents_are_keyed_by_filename_with_exact_text(tmp_path):
    tdd = "# TDD\n\nRED, GREEN, REFACTOR.\n"
    plans = "# Writing plans\n\nBite-sized steps.\n"
    a_bundle(
        tmp_path,
        lock=a_lock_entry("test-driven-development.md", tdd) + "\n" + a_lock_entry("writing-plans.md", plans),
        methodology={"test-driven-development.md": tdd, "writing-plans.md": plans},
    )
    assert role_files(tmp_path).load("coder").methodology == {"test-driven-development.md": tdd, "writing-plans.md": plans}


def test_a_crlf_methodology_file_is_hashed_as_its_bytes_and_read_with_newlines_translated(tmp_path):
    raw = b"# TDD\r\n\r\nRED, GREEN, REFACTOR.\r\n"
    folder = a_bundle(tmp_path, lock=a_lock_entry("tdd.md", "", sha256=hashlib.sha256(raw).hexdigest()))
    (folder / "methodology" / "tdd.md").write_bytes(raw)
    assert role_files(tmp_path).load("coder").methodology == {"tdd.md": "# TDD\n\nRED, GREEN, REFACTOR.\n"}


def test_two_loads_of_the_same_role_are_equal(tmp_path):
    a_bundle(tmp_path)
    assert role_files(tmp_path).load("coder") == role_files(tmp_path).load("coder")


def test_names_are_the_sorted_folder_names(tmp_path):
    a_bundle(tmp_path, "reviewer")
    a_bundle(tmp_path, "coder")
    a_bundle(tmp_path, "explorer")
    assert role_files(tmp_path).names() == ["coder", "explorer", "reviewer"]


def test_names_leave_out_private_and_dotted_folders_and_files(tmp_path):
    a_bundle(tmp_path, "coder")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / ".ipynb_checkpoints").mkdir()
    (tmp_path / "README.md").write_text("not a bundle\n", encoding="utf-8")
    assert role_files(tmp_path).names() == ["coder"]


def test_names_of_a_folder_that_does_not_exist_are_empty(tmp_path):
    assert role_files(tmp_path / "nowhere").names() == []


def test_an_unknown_role_raises_naming_the_role(tmp_path):
    a_bundle(tmp_path, "coder")
    error = load_error(tmp_path, "archaeologist")
    assert (error.role, error.reason, error.path) == ("archaeologist", "no such role bundle", tmp_path / "archaeologist")
    assert "archaeologist" in str(error)


def test_a_file_where_a_bundle_should_be_is_an_unknown_role(tmp_path):
    (tmp_path / "coder").write_text("not a directory\n", encoding="utf-8")
    assert load_error(tmp_path).reason == "no such role bundle"


@pytest.mark.parametrize("name", [
    pytest.param("..", id="the parent folder is refused by name"),
    pytest.param(".", id="the root itself is refused by name"),
    pytest.param("../coder", id="a bundle above the root is refused by name"),
    pytest.param("nested/coder", id="a nested path is refused by name"),
    pytest.param("", id="an empty name is refused by name"),
])
def test_a_role_name_that_is_a_path_fragment_is_rejected(tmp_path, name):
    root = tmp_path / "bundles"
    root.mkdir()
    a_bundle(root, "coder")
    a_bundle(tmp_path, "coder", system="Bundle outside the bundles root.\n")
    error = load_error(root, name)
    assert (error.reason, error.role, error.path) == ("not a role name", name, root)


def test_an_unreadable_bundle_file_raises(tmp_path):
    folder = a_bundle(tmp_path)
    (folder / "system.md").unlink()
    (folder / "system.md").mkdir()
    error = load_error(tmp_path)
    assert "unreadable" in error.reason
    assert error.path == folder / "system.md"
    assert isinstance(error.__cause__, OSError)


@pytest.mark.parametrize("omitted, file", [
    pytest.param("system", "system.md", id="a missing system file is named"),
    pytest.param("policy", "policy.toml", id="a missing policy file is named"),
    pytest.param("lock", "VENDORED.lock", id="a missing lock file is named"),
])
def test_a_missing_bundle_file_raises_naming_it(tmp_path, omitted, file):
    a_bundle(tmp_path, **{omitted: None})
    error = load_error(tmp_path)
    assert (error.reason, error.path) == ("file is missing", tmp_path / "coder" / file)


@pytest.mark.parametrize("system", [
    pytest.param("", id="an empty system file raises"),
    pytest.param("   \n\t\n", id="a blank system file raises"),
])
def test_an_empty_system_file_raises(tmp_path, system):
    a_bundle(tmp_path, system=system)
    error = load_error(tmp_path)
    assert (error.reason, error.path) == ("system.md is empty", tmp_path / "coder" / "system.md")


def test_a_non_utf8_system_file_raises(tmp_path):
    folder = a_bundle(tmp_path)
    (folder / "system.md").write_bytes(b"# Coder\n\xff\xfe not utf-8\n")
    error = load_error(tmp_path)
    assert (error.reason, error.path) == ("file is not valid UTF-8", folder / "system.md")
    assert isinstance(error.__cause__, UnicodeDecodeError)


def test_malformed_policy_toml_raises_with_the_path(tmp_path):
    a_bundle(tmp_path, policy='allowed_tools = ["Read"\nmax_attempts = 1\n')
    error = load_error(tmp_path)
    assert error.reason.startswith("file is not valid TOML: ")
    assert error.path == tmp_path / "coder" / "policy.toml"
    assert str(error.path) in str(error)


def test_a_policy_that_breaks_the_schema_raises_from_its_file(tmp_path):
    a_bundle(tmp_path, policy='allowed_tools = ["Read"]\nmax_attempts = 0\n\n[default_model]\nclaude = "opus"\n')
    error = load_error(tmp_path)
    assert error.reason.startswith("policy.toml did not validate")
    assert error.path == tmp_path / "coder" / "policy.toml"


def test_malformed_lock_toml_raises_with_the_path(tmp_path):
    a_bundle(tmp_path, lock="[[vendored]\nfile = \n")
    error = load_error(tmp_path)
    assert error.reason.startswith("file is not valid TOML: ")
    assert error.path == tmp_path / "coder" / "VENDORED.lock"


def test_a_lock_that_breaks_the_schema_raises_from_its_file(tmp_path):
    a_bundle(tmp_path, lock='[[vendored]]\nfile = "tdd.md"\nupstream = "skills/tdd/SKILL.md"\nsha256 = "nope"\n')
    error = load_error(tmp_path)
    assert error.reason.startswith("VENDORED.lock did not validate")
    assert error.path == tmp_path / "coder" / "VENDORED.lock"


def test_a_lock_entry_without_a_file_raises(tmp_path):
    a_bundle(tmp_path, lock=a_lock_entry("writing-plans.md", "# Writing plans\n"))
    error = load_error(tmp_path)
    assert error.reason == "VENDORED.lock names 'writing-plans.md', which does not exist"
    assert error.path == tmp_path / "coder" / "methodology" / "writing-plans.md"


def test_a_methodology_file_without_a_lock_entry_raises(tmp_path):
    a_bundle(tmp_path, methodology={"stowaway.md": "# Unlocked text\n"})
    error = load_error(tmp_path)
    assert (error.reason, error.path) == (
        "methodology files with no VENDORED.lock entry: stowaway.md",
        tmp_path / "coder" / "methodology",
    )


def test_a_tampered_vendored_file_raises_the_drift_error(tmp_path):
    original = "# TDD\n\nRED, GREEN, REFACTOR.\n"
    a_bundle(
        tmp_path,
        lock=a_lock_entry("test-driven-development.md", original),
        methodology={"test-driven-development.md": original + "and vibes.\n"},
    )
    error = load_error(tmp_path)
    assert "has drifted" in error.reason
    assert "test-driven-development.md" in error.reason
    assert error.path == tmp_path / "coder" / "methodology" / "test-driven-development.md"


def test_duplicate_lock_entries_raise(tmp_path):
    text = "# Writing plans\n\nBite-sized steps.\n"
    a_bundle(
        tmp_path,
        lock=a_lock_entry("writing-plans.md", text) + "\n" + a_lock_entry("writing-plans.md", text, upstream="somewhere/else/SKILL.md"),
        methodology={"writing-plans.md": text},
    )
    error = load_error(tmp_path)
    assert (error.reason, error.path) == ("VENDORED.lock has two entries for 'writing-plans.md'", tmp_path / "coder" / "VENDORED.lock")


def test_the_first_failing_lock_entry_wins_over_a_later_duplicate(tmp_path):
    a_bundle(tmp_path, lock=a_lock_entry("writing-plans.md", "# a\n") + "\n" + a_lock_entry("writing-plans.md", "# a\n"))
    assert load_error(tmp_path).reason == "VENDORED.lock names 'writing-plans.md', which does not exist"


@pytest.mark.parametrize("file", [
    pytest.param("../system.md", id="an entry that climbs out is refused"),
    pytest.param("nested/tdd.md", id="a nested entry is refused"),
    pytest.param("..", id="the parent folder as an entry is refused"),
])
def test_a_lock_entry_pointing_outside_the_bundle_is_rejected(tmp_path, file):
    a_bundle(tmp_path, lock=a_lock_entry(file, "# anything\n"))
    error = load_error(tmp_path)
    assert (error.reason, error.path) == (
        f"lock entry {file!r} is not a plain filename inside methodology/",
        tmp_path / "coder" / "VENDORED.lock",
    )


def test_a_symlinked_methodology_file_is_rejected(tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("# Text from outside the bundle\n", encoding="utf-8")
    folder = a_bundle(tmp_path, lock=a_lock_entry("writing-plans.md", outside.read_text(encoding="utf-8")))
    (folder / "methodology" / "writing-plans.md").symlink_to(outside)
    error = load_error(tmp_path)
    assert error.reason == "methodology file 'writing-plans.md' resolves outside the bundle"


def test_a_symlink_that_stays_inside_methodology_loads(tmp_path):
    text = "# Writing plans\n"
    folder = a_bundle(
        tmp_path,
        lock=a_lock_entry("writing-plans.md", text) + "\n" + a_lock_entry("plans.md", text),
        methodology={"writing-plans.md": text},
    )
    (folder / "methodology" / "plans.md").symlink_to(folder / "methodology" / "writing-plans.md")
    assert role_files(tmp_path).load("coder").methodology == {"writing-plans.md": text, "plans.md": text}


def test_a_bundle_without_a_methodology_folder_loads_with_no_methodology(tmp_path):
    folder = a_bundle(tmp_path)
    (folder / "methodology").rmdir()
    assert role_files(tmp_path).load("coder").methodology == {}


def test_the_packaged_bundles_sit_beside_the_adapter():
    assert (PackagedRoleFiles.BUNDLES.name, PackagedRoleFiles.BUNDLES.parent.name) == ("bundles", "adapters")
    assert shipped("coder").name == "coder"


def test_the_packaged_bundles_are_the_thirty_shipped_files():
    bundles = PackagedRoleFiles.BUNDLES
    found = sorted(path.relative_to(bundles).as_posix() for path in bundles.rglob("*") if path.is_file())
    assert found == SHIPPED_FILES
    assert len(found) == 30


def test_the_names_are_exactly_the_nine_shipped_roles():
    assert PackagedRoleFiles(LocalFiles()).names() == SHIPPED


@pytest.mark.parametrize("role", [pytest.param(role, id=f"{role} loads") for role in SHIPPED])
def test_every_shipped_bundle_loads(role):
    bundle = shipped(role)
    assert bundle.name == role
    assert bundle.system.strip()
    assert bundle.policy.allowed_tools
    assert bundle.policy.max_attempts > 0


@pytest.mark.parametrize("role", [pytest.param(role, id=f"{role} pins {DEFAULT_MODELS[role]}") for role in SHIPPED])
def test_every_shipped_bundle_pins_its_claude_model(role):
    assert shipped(role).policy.default_model["claude"] == DEFAULT_MODELS[role]


@pytest.mark.parametrize("role", [pytest.param(role, id=f"{role} matches its lock") for role in SHIPPED])
def test_shipped_vendored_files_match_their_recorded_hashes(role):
    folder = PackagedRoleFiles.BUNDLES / role / "methodology"
    recorded = {entry["file"]: entry["sha256"] for entry in shipped_lock(role)}
    assert {file: hashlib.sha256((folder / file).read_bytes()).hexdigest() for file in recorded} == recorded


@pytest.mark.parametrize("role", [pytest.param(role, id=f"{role} lock and folder agree") for role in SHIPPED])
def test_shipped_lock_and_methodology_folder_agree(role):
    folder = PackagedRoleFiles.BUNDLES / role / "methodology"
    assert sorted(entry["file"] for entry in shipped_lock(role)) == sorted(path.name for path in folder.glob("*.md"))


def test_writing_plans_and_tdd_reach_the_roles_that_need_them():
    assert "writing-plans.md" in shipped("planner").methodology
    assert "writing-plans.md" in shipped("spec_author").methodology
    assert shipped("coder").methodology["test-driven-development.md"].strip()


@pytest.mark.parametrize("role", [pytest.param(role, id=f"{role} vendors only what its prompt names") for role in SHIPPED])
def test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names(role):
    bundle = shipped(role)
    assert [file for file in bundle.methodology if file not in bundle.system] == []


def test_the_resolver_policy_allows_editing_and_retries_once_on_opus():
    policy = shipped("resolver").policy
    assert policy.allowed_tools == ["Bash", "Read", "Edit", "Write", "Grep", "Glob"]
    assert policy.max_attempts == 2
    assert policy.default_model == {"claude": "opus"}
    assert policy.required_capabilities == []


def test_the_resolver_vendors_no_methodology():
    folder = PackagedRoleFiles.BUNDLES / "resolver"
    assert shipped("resolver").methodology == {}
    assert not (folder / "methodology").exists()
    assert (folder / "VENDORED.lock").read_bytes() == b"vendored = []\n"


@pytest.mark.parametrize("rule", [
    pytest.param("merge is in progress", id="the prompt says a merge is in progress"),
    pytest.param("git diff HEAD...", id="the prompt shows how to see both sides"),
    pytest.param("both stories", id="the prompt keeps both stories"),
    pytest.param("git add", id="the prompt stages the resolution"),
    pytest.param("git commit --no-edit", id="the prompt commits the merge"),
    pytest.param("git merge --abort", id="the prompt forbids aborting the merge"),
    pytest.param("git reset", id="the prompt forbids resetting"),
    pytest.param("git checkout", id="the prompt forbids checking out"),
    pytest.param("not conflicted", id="the prompt leaves files that are not conflicted alone"),
    pytest.param("result file", id="the prompt asks for the result file"),
])
def test_the_resolver_prompt_states_the_merge_rules(rule):
    assert rule in shipped("resolver").system


def test_the_fixer_policy_allows_editing_and_retries_once_on_opus():
    policy = shipped("fixer").policy
    assert policy.allowed_tools == ["Bash", "Read", "Edit", "Write", "Grep", "Glob"]
    assert policy.max_attempts == 2
    assert policy.default_model == {"claude": "opus"}
    assert policy.required_capabilities == []


def test_the_fixer_policy_file_is_the_resolvers_byte_for_byte():
    bundles = PackagedRoleFiles.BUNDLES
    assert (bundles / "fixer" / "policy.toml").read_bytes() == (bundles / "resolver" / "policy.toml").read_bytes()


def test_the_fixer_vendors_no_methodology():
    folder = PackagedRoleFiles.BUNDLES / "fixer"
    assert shipped("fixer").methodology == {}
    assert not (folder / "methodology").exists()
    assert (folder / "VENDORED.lock").read_bytes() == b"vendored = []\n"


@pytest.mark.parametrize("rule", [
    pytest.param("never the check", id="the prompt fixes the code never the check"),
    pytest.param("Never create, change or delete a path", id="the prompt forbids touching a protected path"),
    pytest.param("`findings`", id="the prompt names the findings section"),
    pytest.param("`feedback`", id="the prompt names the feedback section"),
    pytest.param("`checks`", id="the prompt names the checks section"),
    pytest.param("`protected`", id="the prompt names the protected section"),
    pytest.param("refuses the whole fix", id="the prompt says a touched protected path refuses the fix"),
    pytest.param("`verification`", id="the prompt names the verification section"),
    pytest.param("git add", id="the prompt stages the fix"),
    pytest.param("git commit", id="the prompt commits the fix"),
    pytest.param("leave the tree clean", id="the prompt leaves the tree clean"),
    pytest.param("Uncommitted work is refused", id="the prompt says uncommitted work is refused"),
    pytest.param("rewrites or discards history", id="the prompt forbids rewriting history"),
    pytest.param("result file", id="the prompt asks for the result file"),
])
def test_the_fixer_prompt_states_the_fix_rules(rule):
    assert rule in shipped("fixer").system


def test_the_fixer_prompt_names_no_checker():
    assert "xarch" not in shipped("fixer").system.lower()
