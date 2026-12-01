# 03.1.5.1 workflow: the role files and their loader — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s role-bundle loader (`roles/loader.py`), its 27 bundle files and its 37 tests into `unlit`'s `workflow` module: the records, the error and every check that needs no file system in `domain/`, the reading in `adapters/packaged_role_files.py` behind a new `RoleFiles` read port, with a `FakeRoleFiles`, behaviour and every reason text unchanged.

**Architecture:** `domain/errors.py` gains `RoleBundleError`; a new `domain/roles.py` holds the frozen `pydantic` records (`Policy`, `VendoredFile`, `VendorLock`, `RoleBundle`) with the pure checks as their methods. `application/ports/role_files.py` declares `RoleFiles` (`names()`, `load(name)`); `adapters/packaged_role_files.py` implements it as `PackagedRoleFiles(files: LocalFiles, root=None)`, reading through `unlit.infra.files.LocalFiles` and listing folders with `pathlib`, and imports no `pydantic`. The 27 data files sit byte-identical under `adapters/bundles/`. A test map records where each of `am`'s 37 tests went.

**Tech Stack:** Python 3.13, `pydantic` (domain only), `tomllib`, `hashlib`, pytest, ruff (line length 140; `PT` rules: a `parametrize` names argument is one comma-separated string and its rows a list), xarch (`uv run xarch`). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin`: never edit, import or install it; Task 1 copies its data files and Task 4 diffs against them, nothing else touches it. Every line of code you need is in this plan.

**Spec:** `docs/superpowers/specs/03-1-5-1-workflow-the-364e862b.md` (prepended in full below, under "The spec").

**How this plan was made:** every file of Tasks 1-4 was written into this worktree at `c6e726c`, run, and then removed again. After all four tasks: `uv run pytest -q` gave `4085 passed`, `uv run ruff check` gave `All checks passed!`, `uv run xarch check --strict` gave `OK: no violations`; `diff -r` against `am`'s bundles printed nothing; the wheel listed the 27 files. Two mutations were tried and each failed exactly one test: refusing every symlink instead of comparing real paths failed `test_a_symlink_that_stays_inside_methodology_loads`; hashing the decoded text instead of the raw bytes failed `test_a_crlf_methodology_file_is_hashed_as_its_bytes_and_read_with_newlines_translated`. A script checked that the map has 37 rows in `am`'s order and that every `A::`/`D::` test and row id it cites is a collected test id.

## Departures from the spec

None in behaviour, placement or reason texts. Details the spec leaves open, decided here:

- **The duplicate check is `VendoredFile.check_unique(seen, *, role, lock_path)`**, a method of the entry (the spec
  offered a `VendorLock` method or the adapter loop). It runs first for each entry, so B5 step 6's order is kept.
- **The port test is two tables**, not one: `test_the_fake` (`given, when, then`, `when` an `operator.methodcaller`)
  for the answers, and `test_the_fake_refuses` (`given, name, reason`) for the two raising rows, since a table's body
  has no branch and a raise needs `pytest.raises`. It adds the row `no bundles have no names`.
- **Each domain check has a table of its refusals and a standalone test that a good input passes**
  (`test_a_plain_role_name_passes` and so on): a table row that passes would need a different body.
- **The adapter test has four more helpers** than `a_bundle` and `a_lock_entry`: `role_files(root)`,
  `load_error(root, name="coder")` (the `RoleBundleError` a load raises), `shipped(role)` and `shipped_lock(role)`.
- **The adapter hashes `LocalFiles.read_bytes(path) or b""`**: `read_bytes` is typed `bytes | None` (`None` only when
  the file vanished after its text was read, a race `am` would also have hashed as a missing file's error).
- **`file is missing` has no `__cause__`**: `LocalFiles.read_text` swallows `FileNotFoundError` into `None`. Recorded
  as Finding 6 of the map; `unlit/infra/files.py` is not changed (spec, Out of scope).
- **Three review-focus tests are added to the adapter test** beyond T3's list (see Review Focus).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green at the end of every task.
- No `#` comments; contract-only docstrings, one line per public class and method; `am`'s design citations dropped.
- The role files are carried as data; no word of the 27 files changes; byte-identical to `am`'s.
- `pydantic` only in `domain/` and its tests; `adapters/` and its tests import no `pydantic` and call no `.resolve()`.
- No test imports a name starting with `_`; nothing skipped or marked xfail; no `monkeypatch`.
- Table tests: `pytest.mark.parametrize` with every row a `pytest.param(..., id="<the outcome>")`; no `if`, `for`, `while`, `try` or `match` in a table's body. Standalone tests are named for their outcome.
- No edit under `tests/scenario/`, to `tests/architecture/test_rules.py`, to the profile, to `pyproject.toml`, to `unlit/infra/files.py`, to `application/controller.py`.
- No command; nothing wired into `unlit/cli/` or `unlit/bootstrap/`; `pygents` and `grafo` not used.
- No `__init__.py` under `adapters/bundles/`; no `workflow/infra/` folder.
- If `xarch check` flags anything this plan says it accepts, stop and report it; never loosen the profile or a guard.

## Review Focus

The five inputs no `am` test covered that are most likely to bite, most likely first, each with the test that pins it:

1. **A role name with a path separator or `..` reaching a real bundle outside the root.** Expected: refused on the
   name, `not a role name`, path the root, before any join. Task 2 `D::test_check_name` (5 rows); Task 3
   `A::test_a_role_name_that_is_a_path_fragment_is_rejected` (a loadable bundle is planted above the root).
2. **A methodology file with CRLF line endings.** Expected: the lock's digest is of the raw bytes, so it loads; its
   text has `\n` line endings. Task 3 `A::test_a_crlf_methodology_file_is_hashed_as_its_bytes_and_read_with_newlines_translated`.
3. **A symlink inside `methodology/`.** Expected: to a sibling inside the folder it loads; to a file outside it is
   refused (`resolves outside the bundle`). Task 3 `A::test_a_symlink_that_stays_inside_methodology_loads` and
   `A::test_a_symlinked_methodology_file_is_rejected`.
4. **A lock with a duplicate entry whose first entry also fails.** Expected: the first entry's error wins. Task 3
   `A::test_the_first_failing_lock_entry_wins_over_a_later_duplicate`.
5. **`max_attempts = true` in `policy.toml`.** Expected: refused by the strict int. Task 2
   `D::test_policy_parse[a boolean max_attempts is refused]`.

`D` is `tests/modules/workflow/domain/test_roles.py`; `A` is `tests/modules/workflow/adapters/test_packaged_role_files.py`.

---

### Task 1: The 27 role files, byte-identical

**Files:**
- Create: `unlit/modules/workflow/adapters/bundles/` (27 files, copied)

**Interfaces:**
- Consumes: nothing.
- Produces: the folder `unlit/modules/workflow/adapters/bundles/<role>/` for the eight roles `coder`, `explorer`,
  `plan_critic`, `planner`, `resolver`, `reviewer`, `spec_author`, `spec_critic`, each with `system.md`,
  `policy.toml`, `VENDORED.lock`, and `coder/methodology/test-driven-development.md`,
  `planner/methodology/writing-plans.md`, `spec_author/methodology/writing-plans.md`. Task 3 reads them.

- [ ] **Step 1: Check the target is free and the placement**

Run: `ls unlit/modules/workflow/adapters/ && uv run xarch where unlit/modules/workflow/adapters/bundles/coder/system.md`
Expected: `adapters/` has no `bundles` entry and no tracked file but `__init__.py` (empty, untracked role-named folders such as `coder/` may be
left over from an earlier attempt: ignore them, they hold no file, and `git status` does not show them); `xarch where` reports part `adapters/` in module `workflow`.

- [ ] **Step 2: Copy the bundles**

```bash
cp -r /home/mtts/Code/agent-manager-pin/src/agent_manager/roles/bundles unlit/modules/workflow/adapters/bundles
```

- [ ] **Step 3: Prove the copy is byte-identical, complete, and free of tool names**

```bash
diff -r /home/mtts/Code/agent-manager-pin/src/agent_manager/roles/bundles unlit/modules/workflow/adapters/bundles && echo IDENTICAL
find unlit/modules/workflow/adapters/bundles -type f | wc -l
find unlit/modules/workflow/adapters/bundles -name '__init__.py' -o -name '__pycache__' | wc -l
grep -rlE '\bam\b|\bbrd\b|AM_|am-key|agent.manager' unlit/modules/workflow/adapters/bundles || echo NOHIT
```

Expected, line by line: `IDENTICAL`, `27`, `0`, `NOHIT`. If `grep` lists a file, stop: the spec says no file holds a
tool name, and the three methodology files are hash-locked.

- [ ] **Step 4: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (the suite is unchanged), `All checks passed!`, `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/adapters/bundles
git commit -m "workflow: the role files, from am's roles/bundles/, byte-identical, as data of adapters/"
```

---

### Task 2: `RoleBundleError`, the bundle records and their checks (domain)

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (add an import at line 1, append a class)
- Create: `unlit/modules/workflow/domain/roles.py`
- Modify: `tests/modules/workflow/domain/test_errors.py` (imports at lines 1-3, append a test)
- Create: `tests/modules/workflow/domain/test_roles.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces (Task 3 relies on these exact names):
  - `unlit.modules.workflow.domain.errors.RoleBundleError(RuntimeError)`: `__init__(self, reason: str, *, role: str, path: Path)`, attributes `reason`, `role`, `path`; `str(error) == f"role {role!r}: {reason} ({path})"`.
  - `unlit.modules.workflow.domain.roles`:
    - `HARNESS_KEY: re.Pattern[str]`
    - `Policy` (`allowed_tools: list[str]`, `default_model: dict[str, str]`, `max_attempts: int`, `required_capabilities: list[str] = []`); `Policy.parse(data: Mapping[str, object], *, role: str, path: Path) -> Policy` (classmethod)
    - `VendoredFile` (`file: str`, `upstream: str`, `sha256: str`); `check_unique(self, seen: Collection[str], *, role: str, lock_path: Path) -> None`; `check_filename(self, *, role: str, lock_path: Path) -> None`; `check_digest(self, content: bytes, *, role: str, path: Path) -> None`
    - `VendorLock` (`vendored: list[VendoredFile] = []`); `VendorLock.parse(data: Mapping[str, object], *, role: str, path: Path) -> VendorLock` (classmethod); `check_no_orphans(self, present: Iterable[str], *, role: str, methodology_dir: Path) -> None`
    - `RoleBundle` (`name: str`, `system: str`, `policy: Policy`, `methodology: dict[str, str] = {}`); `RoleBundle.check_name(name: str, *, root: Path) -> None` (staticmethod); `RoleBundle.check_system(text: str, *, role: str, path: Path) -> str` (staticmethod)

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/modules/workflow/domain/roles.py`
Expected: part `domain/` in module `workflow`, libraries `pydantic`, tested by `tests/modules/workflow/domain/test_roles.py`.

- [ ] **Step 2: Write the failing error test**

In `tests/modules/workflow/domain/test_errors.py`, replace the first three lines:

```python
import pytest

from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, LimitWaitInterrupted, WorkflowError
```

with:

```python
from pathlib import Path

import pytest

from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, LimitWaitInterrupted, RoleBundleError, WorkflowError
```

and append at the end of the file:

```python


def test_a_role_bundle_error_names_the_role_the_reason_and_the_path():
    error = RoleBundleError("no such role bundle", role="coder", path=Path("/x/coder"))
    assert (error.reason, error.role, error.path) == ("no such role bundle", "coder", Path("/x/coder"))
    assert str(error) == "role 'coder': no such role bundle (/x/coder)"
    assert isinstance(error, RuntimeError)
```

- [ ] **Step 3: Write the failing records test**

Create `tests/modules/workflow/domain/test_roles.py` (the folder already has `__init__.py`):

```python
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
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_roles.py`
Expected: two collection errors, `ImportError: cannot import name 'RoleBundleError'` and
`ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.roles'`.

- [ ] **Step 5: Add `RoleBundleError`**

In `unlit/modules/workflow/domain/errors.py`, replace line 1, `from typing import Any`, with:

```python
from pathlib import Path
from typing import Any
```

and append at the end of the file:

```python


class RoleBundleError(RuntimeError):
    """A role bundle that could not be loaded: `role` names it, `path` is the offending file or folder, `reason` says why."""

    def __init__(self, reason: str, *, role: str, path: Path) -> None:
        self.reason = reason
        self.role = role
        self.path = path
        super().__init__(f"role {role!r}: {reason} ({path})")
```

- [ ] **Step 6: Write the records and their checks**

Create `unlit/modules/workflow/domain/roles.py`:

```python
"""A role's bundle as loaded: its policy, its vendored-methodology lock, and the checks that need no file system."""

import hashlib
import re
from collections.abc import Collection, Iterable, Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from unlit.modules.workflow.domain.errors import RoleBundleError

HARNESS_KEY = re.compile(r"^[a-z][a-z0-9_-]*$")


class _Model(BaseModel):
    """Every bundle record: frozen, and unknown keys are refused."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def _is_plain_name(name: str) -> bool:
    return name not in {"", ".", ".."} and name == Path(name).name


class Policy(_Model):
    """`policy.toml`: the tools a role may use, its model per harness, its attempt budget and the capabilities it needs."""

    allowed_tools: list[str] = Field(min_length=1)
    default_model: dict[str, str] = Field(min_length=1)
    max_attempts: int = Field(gt=0, strict=True)
    required_capabilities: list[str] = Field(default_factory=list)

    @field_validator("allowed_tools", "required_capabilities")
    @classmethod
    def _entries_are_non_empty(cls, value: list[str]) -> list[str]:
        for entry in value:
            if not entry.strip():
                raise ValueError("entries must be non-empty strings")
        return value

    @field_validator("default_model")
    @classmethod
    def _harness_keys_are_well_shaped(cls, value: dict[str, str]) -> dict[str, str]:
        for harness, model in value.items():
            if not HARNESS_KEY.match(harness):
                raise ValueError(f"{harness!r} is not a harness name")
            if not model.strip():
                raise ValueError(f"default model for {harness!r} is empty")
        return value

    @classmethod
    def parse(cls, data: Mapping[str, object], *, role: str, path: Path) -> "Policy":
        """The policy in `data`, read from `path`; `RoleBundleError` when it breaks the schema."""
        try:
            return cls.model_validate(data)
        except ValidationError as error:
            raise RoleBundleError(f"policy.toml did not validate: {error}", role=role, path=path) from error


class VendoredFile(_Model):
    """One `[[vendored]]` entry of `VENDORED.lock`: a methodology file, where it came from, and the SHA-256 of its bytes."""

    file: str = Field(min_length=1)
    upstream: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    def check_unique(self, seen: Collection[str], *, role: str, lock_path: Path) -> None:
        """`RoleBundleError` when an earlier entry of the lock at `lock_path`, one of `seen`, names the same file."""
        if self.file in seen:
            raise RoleBundleError(f"VENDORED.lock has two entries for {self.file!r}", role=role, path=lock_path)

    def check_filename(self, *, role: str, lock_path: Path) -> None:
        """`RoleBundleError` when `file` is not a plain file name inside `methodology/`."""
        if not _is_plain_name(self.file):
            raise RoleBundleError(
                f"lock entry {self.file!r} is not a plain filename inside methodology/", role=role, path=lock_path
            )

    def check_digest(self, content: bytes, *, role: str, path: Path) -> None:
        """`RoleBundleError` when `content`, the bytes of the file at `path`, does not hash to `sha256`."""
        digest = hashlib.sha256(content).hexdigest()
        if digest != self.sha256:
            raise RoleBundleError(
                f"vendored {self.file!r} has drifted from {self.upstream}: "
                f"VENDORED.lock records {self.sha256}, the file hashes to "
                f"{digest} -- re-sync deliberately or restore the file",
                role=role,
                path=path,
            )


class VendorLock(_Model):
    """`VENDORED.lock`: every methodology file a bundle vendors; an empty list is a role that vendors nothing."""

    vendored: list[VendoredFile] = Field(default_factory=list)

    @classmethod
    def parse(cls, data: Mapping[str, object], *, role: str, path: Path) -> "VendorLock":
        """The lock in `data`, read from `path`; `RoleBundleError` when it breaks the schema."""
        try:
            return cls.model_validate(data)
        except ValidationError as error:
            raise RoleBundleError(f"VENDORED.lock did not validate: {error}", role=role, path=path) from error

    def check_no_orphans(self, present: Iterable[str], *, role: str, methodology_dir: Path) -> None:
        """`RoleBundleError` naming, sorted, every name in `present` that no entry locks."""
        locked = {entry.file for entry in self.vendored}
        orphans = sorted(name for name in present if name not in locked)
        if orphans:
            raise RoleBundleError(
                "methodology files with no VENDORED.lock entry: " + ", ".join(orphans), role=role, path=methodology_dir
            )


class RoleBundle(_Model):
    """One role, loaded whole: its standing instructions, its policy, and its methodology texts keyed by file name."""

    name: str = Field(min_length=1)
    system: str = Field(min_length=1)
    policy: Policy
    methodology: dict[str, str] = Field(default_factory=dict)

    @staticmethod
    def check_name(name: str, *, root: Path) -> None:
        """`RoleBundleError` when `name` is not a plain folder name under `root`."""
        if not _is_plain_name(name):
            raise RoleBundleError("not a role name", role=name, path=root)

    @staticmethod
    def check_system(text: str, *, role: str, path: Path) -> str:
        """`text`, the content of `system.md` at `path`; `RoleBundleError` when it is blank."""
        if not text.strip():
            raise RoleBundleError("system.md is empty", role=role, path=path)
        return text
```

Every reason text above is `am`'s, byte for byte (spec B4); the drift reason uses two ASCII hyphens `--`.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_roles.py`
Expected: `51 passed` (11 in `test_errors.py`, 40 in `test_roles.py`).

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `All checks passed!`, `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py unlit/modules/workflow/domain/roles.py tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_roles.py
git commit -m "workflow: the role bundle records, their checks and RoleBundleError, from am's roles/loader.py, in domain/"
```

---

### Task 3: The `RoleFiles` port, its fake, and the `PackagedRoleFiles` adapter

The three land together: a port nothing names fails `dead-code`, a read port with no fake fails `stand-ins`, and a
fake no test names fails `dead-code`. With all three and their tests, `xarch check --strict` is clean.

**Files:**
- Create: `unlit/modules/workflow/application/ports/role_files.py`
- Create: `tests/fakes/fake_role_files.py`
- Create: `unlit/modules/workflow/adapters/packaged_role_files.py`
- Create: `tests/modules/workflow/application/ports/__init__.py` (empty)
- Create: `tests/modules/workflow/application/ports/test_role_files.py`
- Create: `tests/modules/workflow/adapters/__init__.py` (empty)
- Create: `tests/modules/workflow/adapters/test_packaged_role_files.py`

**Interfaces:**
- Consumes: Task 2's `RoleBundleError`, `Policy`, `RoleBundle`, `VendorLock` (with `Policy.parse`, `VendorLock.parse`,
  `RoleBundle.check_name`, `RoleBundle.check_system`, `VendoredFile.check_unique`, `.check_filename`, `.check_digest`,
  `VendorLock.check_no_orphans`); Task 1's `adapters/bundles/`; `unlit.infra.files.LocalFiles` (existing:
  `read_text(path) -> str | None`, `read_bytes(path) -> bytes | None`, `is_folder(path) -> bool`,
  `real_path(path) -> Path`).
- Produces:
  - `unlit.modules.workflow.application.ports.role_files.RoleFiles(Protocol)`: `names(self) -> list[str]`, `load(self, name: str) -> RoleBundle`.
  - `unlit.modules.workflow.adapters.packaged_role_files.PackagedRoleFiles(RoleFiles)`: `BUNDLES: ClassVar[Path]`, `__init__(self, files: LocalFiles, root: Path | None = None)`, `names()`, `load(name)`.
  - `tests.fakes.fake_role_files.FakeRoleFiles`: `__init__(self, bundles: Mapping[str, RoleBundle | RoleBundleError] | None = None)`, attribute `bundles: dict`, `names()`, `load(name)`.

- [ ] **Step 1: Confirm the placements**

```bash
uv run xarch where unlit/modules/workflow/application/ports/role_files.py
uv run xarch where unlit/modules/workflow/adapters/packaged_role_files.py
uv run xarch where tests/fakes/fake_role_files.py
uv run xarch where tests/modules/workflow/application/ports/test_role_files.py
uv run xarch where tests/modules/workflow/adapters/test_packaged_role_files.py
```

Expected: the port is `application/ports/` (libraries: none; tested by the integration-tier port test); the adapter
is `adapters/` (may import `infra/`; never uses `.resolve()`; tested by the unit-tier adapter test); the fake is a
fake in `tests/fakes/`; the port test is integration tier and may import `tests/fakes/`; the adapter test is unit
tier and may not import fakes.

- [ ] **Step 2: Create the two new test folders**

```bash
mkdir -p tests/modules/workflow/application/ports tests/modules/workflow/adapters
touch tests/modules/workflow/application/ports/__init__.py tests/modules/workflow/adapters/__init__.py
```

- [ ] **Step 3: Write the failing port test**

Create `tests/modules/workflow/application/ports/test_role_files.py`:

```python
from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_role_files import FakeRoleFiles
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1)
CODER = RoleBundle(name="coder", system="Standing instructions for the coder role.\n", policy=POLICY)
BROKEN = RoleBundleError("system.md is empty", role="planner", path=Path("planner/system.md"))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"reviewer": CODER, "coder": CODER}, methodcaller("names"), ["coder", "reviewer"], id="names come back sorted"),
    pytest.param({}, methodcaller("names"), [], id="no bundles have no names"),
    pytest.param({"coder": CODER}, methodcaller("load", "coder"), CODER, id="a held bundle loads"),
])
def test_the_fake(given, when, then):
    port: RoleFiles = FakeRoleFiles(given)
    assert when(port) == then


@pytest.mark.parametrize("given, name, reason", [
    pytest.param({"planner": BROKEN}, "planner", "system.md is empty", id="a held error raises"),
    pytest.param({"coder": CODER}, "archaeologist", "no such role bundle", id="an unknown name raises no such role bundle"),
])
def test_the_fake_refuses(given, name, reason):
    port: RoleFiles = FakeRoleFiles(given)
    with pytest.raises(RoleBundleError) as caught:
        port.load(name)
    assert (caught.value.reason, caught.value.role) == (reason, name)
```

- [ ] **Step 4: Write the failing adapter test**

Create `tests/modules/workflow/adapters/test_packaged_role_files.py`. It builds synthetic bundles in `tmp_path` around
a real `LocalFiles()`, then checks the eight shipped bundles through `PackagedRoleFiles(LocalFiles())`; it imports no
`pydantic` and calls no `.resolve()`:

```python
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

SHIPPED = ["coder", "explorer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]

DEFAULT_MODELS = {
    "explorer": "sonnet",
    "spec_author": "opus",
    "planner": "opus",
    "spec_critic": "sonnet",
    "plan_critic": "sonnet",
    "coder": "sonnet",
    "reviewer": "opus",
    "resolver": "opus",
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


def test_the_packaged_bundles_are_the_twenty_seven_files_of_am():
    bundles = PackagedRoleFiles.BUNDLES
    found = sorted(path.relative_to(bundles).as_posix() for path in bundles.rglob("*") if path.is_file())
    assert found == SHIPPED_FILES
    assert len(found) == 27


def test_the_names_are_exactly_the_eight_shipped_roles():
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
```

- [ ] **Step 5: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/ports tests/modules/workflow/adapters`
Expected: two collection errors, `ModuleNotFoundError: No module named 'tests.fakes.fake_role_files'` (or
`...application.ports.role_files`) and `No module named 'unlit.modules.workflow.adapters.packaged_role_files'`.

- [ ] **Step 6: Write the port**

Create `unlit/modules/workflow/application/ports/role_files.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.roles import RoleBundle


class RoleFiles(Protocol):
    """Where the role bundles are read from."""

    def names(self) -> list[str]:
        """Every role there is, sorted."""
        ...

    def load(self, name: str) -> RoleBundle:
        """The bundle of the role `name`, loaded whole; `RoleBundleError` when it cannot be."""
        ...
```

- [ ] **Step 7: Write the fake**

Create `tests/fakes/fake_role_files.py`:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import RoleBundle


class FakeRoleFiles:
    def __init__(self, bundles: Mapping[str, RoleBundle | RoleBundleError] | None = None) -> None:
        self.bundles = dict(bundles or {})

    def names(self) -> list[str]:
        return sorted(self.bundles)

    def load(self, name: str) -> RoleBundle:
        if name not in self.bundles:
            raise RoleBundleError("no such role bundle", role=name, path=Path(name))
        held = self.bundles[name]
        if isinstance(held, RoleBundleError):
            raise held
        return held
```

- [ ] **Step 8: Write the adapter**

Create `unlit/modules/workflow/adapters/packaged_role_files.py`:

```python
import tomllib
from pathlib import Path
from typing import ClassVar

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle, VendorLock


class PackagedRoleFiles(RoleFiles):
    """The role bundles in a folder of the file system, by default the `bundles/` folder that ships beside this file."""

    BUNDLES: ClassVar[Path] = Path(__file__).parent / "bundles"

    def __init__(self, files: LocalFiles, root: Path | None = None) -> None:
        self._files = files
        self._root = self.BUNDLES if root is None else root

    def names(self) -> list[str]:
        """The sorted names of the root's sub-folders, those starting with `.` or `_` left out; `[]` when there is no root."""
        if not self._files.is_folder(self._root):
            return []
        return sorted(entry.name for entry in self._root.iterdir() if entry.is_dir() and not entry.name.startswith((".", "_")))

    def load(self, name: str) -> RoleBundle:
        """The bundle in the folder `name` under the root, read and checked whole; `RoleBundleError` on the first failure."""
        RoleBundle.check_name(name, root=self._root)
        folder = self._root / name
        if not self._files.is_folder(folder):
            raise RoleBundleError("no such role bundle", role=name, path=folder)
        system_path = folder / "system.md"
        system = RoleBundle.check_system(self._read(name, system_path), role=name, path=system_path)
        policy_path = folder / "policy.toml"
        policy = Policy.parse(self._read_toml(name, policy_path), role=name, path=policy_path)
        lock_path = folder / "VENDORED.lock"
        lock = VendorLock.parse(self._read_toml(name, lock_path), role=name, path=lock_path)
        methodology = self._read_methodology(name, folder / "methodology", lock, lock_path)
        return RoleBundle(name=name, system=system, policy=policy, methodology=methodology)

    def _read(self, role: str, path: Path) -> str:
        try:
            text = self._files.read_text(path)
        except UnicodeDecodeError as error:
            raise RoleBundleError("file is not valid UTF-8", role=role, path=path) from error
        except OSError as error:
            raise RoleBundleError(f"file is unreadable: {error.strerror}", role=role, path=path) from error
        if text is None:
            raise RoleBundleError("file is missing", role=role, path=path)
        return text

    def _read_toml(self, role: str, path: Path) -> dict[str, object]:
        text = self._read(role, path)
        try:
            return tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            raise RoleBundleError(f"file is not valid TOML: {error}", role=role, path=path) from error

    def _read_methodology(self, role: str, folder: Path, lock: VendorLock, lock_path: Path) -> dict[str, str]:
        documents: dict[str, str] = {}
        for entry in lock.vendored:
            entry.check_unique(documents, role=role, lock_path=lock_path)
            entry.check_filename(role=role, lock_path=lock_path)
            path = folder / entry.file
            if not path.is_file():
                raise RoleBundleError(f"VENDORED.lock names {entry.file!r}, which does not exist", role=role, path=path)
            if not self._files.real_path(path).is_relative_to(self._files.real_path(folder)):
                raise RoleBundleError(f"methodology file {entry.file!r} resolves outside the bundle", role=role, path=path)
            text = self._read(role, path)
            entry.check_digest(self._files.read_bytes(path) or b"", role=role, path=path)
            documents[entry.file] = text
        if self._files.is_folder(folder):
            lock.check_no_orphans([path.name for path in folder.glob("*.md")], role=role, methodology_dir=folder)
        return documents
```

The order of `load` is spec B5's: name, folder, `system.md`, `policy.toml`, `VENDORED.lock`, then per lock entry
(duplicate, plain filename, is a file, real path inside `methodology/`, text, digest of the raw bytes), then orphans
when `methodology/` is a folder. `path.is_file()`, `iterdir()` and `glob()` are plain `pathlib`, which the
adapter's `uses.never` allows; `.resolve()` is not, so the escape check goes through `LocalFiles.real_path`.

- [ ] **Step 9: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/ports tests/modules/workflow/adapters`
Expected: `98 passed` (5 port-test rows, 93 adapter tests and rows).

- [ ] **Step 10: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `All checks passed!`, `OK: no violations` (no `strict:` line). If `xarch` reports
`RoleFiles is a port that nothing else in the app names`, the adapter does not subclass `RoleFiles`; if it reports a
`stand-ins` finding, `tests/fakes/fake_role_files.py` is missing or misnamed.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/application/ports/role_files.py unlit/modules/workflow/adapters/packaged_role_files.py tests/fakes/fake_role_files.py tests/modules/workflow/application/ports tests/modules/workflow/adapters
git commit -m "workflow: the RoleFiles port, its fake, and PackagedRoleFiles, the reading half of am's roles/loader.py"
```

---

### Task 4: The test map, the wheel and the byte identity

**Files:**
- Create: `docs/project/engine-test-map/test_loader.md`

**Interfaces:**
- Consumes: the test names and row ids of Tasks 2 and 3, exactly as written there.
- Produces: the map; nothing in code.

- [ ] **Step 1: Prove the 27 files ship in the wheel**

```bash
WHEEL_DIR=$(mktemp -d)
uv build --wheel --out-dir "$WHEEL_DIR"
python3 -m zipfile -l "$WHEEL_DIR"/*.whl | awk '{print $1}' | grep '^unlit/modules/workflow/adapters/bundles/' | grep -v '/$' | wc -l
rm -rf "$WHEEL_DIR"
```

Expected: `27`. (The listing also has 12 folder entries ending in `/`; the `grep -v '/$'` drops them.)

- [ ] **Step 2: Prove the copy is still byte-identical**

Run: `diff -r /home/mtts/Code/agent-manager-pin/src/agent_manager/roles/bundles unlit/modules/workflow/adapters/bundles && echo IDENTICAL`
Expected: `IDENTICAL`.

- [ ] **Step 3: Write the map**

Create `docs/project/engine-test-map/test_loader.md`:

````markdown
# Test map: `am` `tests/roles/test_loader.py`

Source: `am` at `74cc2a0`, `tests/roles/test_loader.py`, which tests `src/agent_manager/roles/loader.py` and the bundle
files under `src/agent_manager/roles/bundles/`. Card `364e862b`.

## Findings

1. **27 data files, not 29, and no line changed.** `find -type f` under `am`'s `roles/bundles/` counts 27 (the design
   says 29). None of them contains `am`, `brd`, `AM_`, `am-key`, `agent-manager` or `agent_manager` as a word, so the
   copy under `unlit/modules/workflow/adapters/bundles/` is byte-identical: this map lists zero changed lines. The three
   methodology files are hash-locked in their `VENDORED.lock`, so an edit would make `load` raise the drift error.
2. **The entry points are renamed**, because a file of `adapters/` holds classes, never a public top-level function
   (guard `holds`): `bundles_dir()` → `PackagedRoleFiles.BUNDLES`, `list_roles(root)` →
   `PackagedRoleFiles(files, root).names()`, `load_role(name, root=)` → `PackagedRoleFiles(files, root).load(name)`.
3. **The port's test proves the fake, not the adapter.** `RoleFiles` has no use case yet; its integration-tier test
   (`tests/modules/workflow/application/ports/test_role_files.py`) exists so `FakeRoleFiles` is named (`dead-code`)
   and answers as the port promises. The adapter's behaviour is proved by `A` below.
4. **Packaging and byte identity are proved by a command, not a test**: `uv build --wheel` lists the 27 files under
   `unlit/modules/workflow/adapters/bundles/`, and `diff -r` against `am`'s `roles/bundles/` prints nothing. Building a
   wheel is no tier's subject, and no test may read the `am` checkout. `A::test_the_packaged_bundles_are_the_twenty_seven_files_of_am`
   pins the file list inside the repository.
5. **Callers left for other cards**: `am:prompt.py`, `am:dispatch.py`, `am:workflow/phases.py:103` and their tests
   (`am:tests/test_prompt.py`, `am:tests/roles/test_{critic,document,one_shot,reviewer}_briefs.py`,
   `am:tests/harness/test_claude.py:59`) use the loader but are not this card's; they are not rows of this map.
6. **A missing file's `RoleBundleError` has no `__cause__`.** `unlit.infra.files.LocalFiles.read_text` turns
   `FileNotFoundError` into `None`, so `file is missing` is raised without the original exception chained; in `am` it
   was chained. Reason, role and path are unchanged; no `am` test looked at the cause.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `RoleBundleError` | `unlit/modules/workflow/domain/errors.py` |
| `HARNESS_KEY`, `Policy`, `VendoredFile`, `VendorLock`, `RoleBundle`, `_Model` | `unlit/modules/workflow/domain/roles.py` |
| the checks of `load_role`, `_read_system`, `_read_policy`, `_read_methodology`, `_resolve_methodology`, `_reject_orphan_files` that need no file system | `unlit/modules/workflow/domain/roles.py`: `RoleBundle.check_name`, `RoleBundle.check_system`, `Policy.parse`, `VendorLock.parse`, `VendoredFile.check_unique`, `VendoredFile.check_filename`, `VendoredFile.check_digest`, `VendorLock.check_no_orphans` |
| `bundles_dir`, `list_roles`, `load_role`, `_read_text`, `_load_toml`, and the reading half of the rest | `unlit/modules/workflow/adapters/packaged_role_files.py` (`PackagedRoleFiles`), behind `unlit/modules/workflow/application/ports/role_files.py` (`RoleFiles`) |
| `roles/bundles/` (27 files) | `unlit/modules/workflow/adapters/bundles/` |

## Tests

`D` is `tests/modules/workflow/domain/test_roles.py`; `A` is `tests/modules/workflow/adapters/test_packaged_role_files.py`.
No row is `left`: every `am` test has a proof.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_loading_a_bundle_returns_its_name_and_verbatim_system_text:77` | carried | `A::test_loading_a_bundle_returns_its_name_and_verbatim_system_text` | |
| `test_loading_a_bundle_exposes_every_policy_field:88` | carried | `A::test_loading_a_bundle_exposes_every_policy_field` and `D::test_a_policy_keeps_every_field` | |
| `test_required_capabilities_defaults_to_empty:110` | reshaped | `D::test_a_policy_without_required_capabilities_has_none` | built from a mapping, no file |
| `test_methodology_documents_are_keyed_by_filename_with_exact_text:125` | carried | `A::test_methodology_documents_are_keyed_by_filename_with_exact_text` | |
| `test_two_loads_of_the_same_role_are_equal:144` | carried | `A::test_two_loads_of_the_same_role_are_equal` | |
| `test_a_loaded_bundle_is_immutable:152` | reshaped | `D::test_a_loaded_bundle_is_immutable` | in the domain test: `adapters/` and its tests may not import `pydantic` |
| `test_list_roles_returns_sorted_directory_names:160` | reshaped | `A::test_names_are_the_sorted_folder_names` | `list_roles` is `names()` (Finding 2) |
| `test_list_roles_ignores_private_and_dotted_directories:168` | reshaped | `A::test_names_leave_out_private_and_dotted_folders_and_files` | |
| `test_bundles_dir_points_inside_the_installed_package:177` | reshaped | `A::test_the_packaged_bundles_sit_beside_the_adapter` | the parent is `adapters`, not `roles`; also loads `coder` without a root |
| `test_unknown_role_raises_naming_the_role:184` | carried | `A::test_an_unknown_role_raises_naming_the_role` | the path is asserted too |
| `test_a_file_where_a_bundle_should_be_is_an_unknown_role:195` | carried | `A::test_a_file_where_a_bundle_should_be_is_an_unknown_role` | |
| `test_a_role_name_that_is_a_path_fragment_is_rejected:205` | reshaped | `A::test_a_role_name_that_is_a_path_fragment_is_rejected[the parent folder is refused by name, the root itself is refused by name, a bundle above the root is refused by name, a nested path is refused by name, an empty name is refused by name]` and `D::test_check_name` (5 rows) | |
| `test_an_unreadable_bundle_file_raises_the_loader_error:224` | carried | `A::test_an_unreadable_bundle_file_raises` | the cause is asserted to be an `OSError` |
| `test_list_roles_of_a_directory_that_does_not_exist_is_empty:236` | reshaped | `A::test_names_of_a_folder_that_does_not_exist_are_empty` | |
| `test_a_missing_bundle_file_raises_naming_it:248` | reshaped | `A::test_a_missing_bundle_file_raises_naming_it[a missing system file is named, a missing policy file is named, a missing lock file is named]` | the whole reason, not a substring; no cause (Finding 6) |
| `test_an_empty_system_file_raises:259` | reshaped | `A::test_an_empty_system_file_raises[an empty system file raises, a blank system file raises]` and `D::test_check_system` (2 rows) | |
| `test_a_non_utf8_system_file_raises_the_loader_error:269` | carried | `A::test_a_non_utf8_system_file_raises` | |
| `test_malformed_policy_toml_raises_with_the_path:280` | carried | `A::test_malformed_policy_toml_raises_with_the_path` | |
| `test_policy_schema_violations_raise:321` | reshaped | `D::test_policy_parse` (the nine `am` rows, plus `a boolean max_attempts is refused` and `a blank required capability is refused`) and `A::test_a_policy_that_breaks_the_schema_raises_from_its_file` | the rows are mappings in the domain test; one row end to end through the adapter |
| `test_malformed_lock_toml_raises_with_the_path:331` | carried | `A::test_malformed_lock_toml_raises_with_the_path` | |
| `test_lock_schema_violations_raise:362` | reshaped | `D::test_vendor_lock_parse` (the six `am` rows) and `A::test_a_lock_that_breaks_the_schema_raises_from_its_file` | one row end to end through the adapter |
| `test_a_lock_entry_without_a_file_raises:372` | carried | `A::test_a_lock_entry_without_a_file_raises` | |
| `test_a_methodology_file_without_a_lock_entry_raises:382` | carried | `A::test_a_methodology_file_without_a_lock_entry_raises` and `D::test_methodology_names_with_no_lock_entry_are_orphans` | |
| `test_a_tampered_vendored_file_raises_the_drift_error:392` | carried | `A::test_a_tampered_vendored_file_raises_the_drift_error` and `D::test_a_file_whose_bytes_differ_from_the_lock_has_drifted` | the domain test pins the whole reason |
| `test_duplicate_lock_entries_raise:408` | carried | `A::test_duplicate_lock_entries_raise` and `D::test_a_name_already_seen_in_the_lock_is_a_duplicate` | |
| `test_a_lock_entry_pointing_outside_the_bundle_is_rejected:426` | reshaped | `A::test_a_lock_entry_pointing_outside_the_bundle_is_rejected[an entry that climbs out is refused, a nested entry is refused, the parent folder as an entry is refused]` and `D::test_check_filename` (3 rows) | |
| `test_a_symlinked_methodology_file_is_rejected:435` | carried | `A::test_a_symlinked_methodology_file_is_rejected` | |
| `test_list_roles_returns_exactly_the_eight_shipped_roles:479` | reshaped | `A::test_the_names_are_exactly_the_eight_shipped_roles` | |
| `test_every_shipped_bundle_loads:485` | reshaped | `A::test_every_shipped_bundle_loads` (8 rows, `<role> loads`) | |
| `test_every_shipped_bundle_pins_its_claude_model:495` | reshaped | `A::test_every_shipped_bundle_pins_its_claude_model` (8 rows, `<role> pins <model>`) | |
| `test_shipped_vendored_files_match_their_recorded_hashes:500` | reshaped | `A::test_shipped_vendored_files_match_their_recorded_hashes` (8 rows, `<role> matches its lock`) | one comparison of two mappings instead of a loop of asserts |
| `test_shipped_lock_and_methodology_directory_agree:513` | reshaped | `A::test_shipped_lock_and_methodology_folder_agree` (8 rows, `<role> lock and folder agree`) | |
| `test_writing_plans_and_tdd_reach_the_roles_that_need_them:522` | carried | `A::test_writing_plans_and_tdd_reach_the_roles_that_need_them` | |
| `test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names:530` | reshaped | `A::test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names` (8 rows, `<role> vendors only what its prompt names`) | |
| `test_the_resolver_policy_allows_editing_and_retries_once_on_opus:540` | carried | `A::test_the_resolver_policy_allows_editing_and_retries_once_on_opus` | |
| `test_the_resolver_vendors_no_methodology:549` | carried | `A::test_the_resolver_vendors_no_methodology` | |
| `test_the_resolver_prompt_states_the_merge_rules:572` | reshaped | `A::test_the_resolver_prompt_states_the_merge_rules` (10 rows, `the prompt ...`) | the `am` comment becomes the row ids |

## New tests, no `am` row

| `unlit` test | what it pins |
|---|---|
| `D::test_a_plain_role_name_passes`, `D::test_a_non_blank_system_text_comes_back_as_it_is`, `D::test_a_plain_filename_passes`, `D::test_a_name_not_seen_in_the_lock_is_unique`, `D::test_a_file_whose_bytes_match_the_lock_passes`, `D::test_no_orphans_passes`, `D::test_an_empty_list_is_a_valid_lock` | each domain check lets a good input through |
| `A::test_a_crlf_methodology_file_is_hashed_as_its_bytes_and_read_with_newlines_translated` | the digest is over the raw bytes, the text keeps Python's newline translation |
| `A::test_the_first_failing_lock_entry_wins_over_a_later_duplicate` | the order of the per-entry checks |
| `A::test_a_symlink_that_stays_inside_methodology_loads` | the escape check compares real paths, it does not refuse every symlink |
| `A::test_a_bundle_without_a_methodology_folder_loads_with_no_methodology` | no orphan check without the folder |
| `A::test_the_packaged_bundles_are_the_twenty_seven_files_of_am` | no file lost in the copy |
| `tests/modules/workflow/domain/test_errors.py::test_a_role_bundle_error_names_the_role_the_reason_and_the_path` | the error's message shape |
| `tests/modules/workflow/application/ports/test_role_files.py::test_the_fake`, `::test_the_fake_refuses` | the fake answers as the port promises (Finding 3) |
````

- [ ] **Step 4: Check the map against the collected tests and against `am`**

```bash
uv run python - <<'PY'
import re
import subprocess

text = open("docs/project/engine-test-map/test_loader.md").read()
rows = [line for line in text.split("## Tests")[1].split("## New tests")[0].splitlines() if line.startswith("| `test_")]
collected = set(subprocess.run(["uv", "run", "pytest", "--collect-only", "-q", "tests/modules/workflow"],
                               capture_output=True, text=True).stdout.splitlines())
files = {"A": "tests/modules/workflow/adapters/test_packaged_role_files.py", "D": "tests/modules/workflow/domain/test_roles.py"}
names = {item.split("::")[1].split("[")[0] for item in collected if "::" in item}
bad = 0
for match in re.finditer(r"`([AD])::(test_\w+)(?:\[([^\]]*)\])?`", text):
    prefix, name, row_ids = match.groups()
    if name not in names:
        print("no such test", name)
        bad += 1
    for row_id in row_ids.split(", ") if row_ids else []:
        if f"{files[prefix]}::{name}[{row_id}]" not in collected:
            print("no such row", name, row_id)
            bad += 1
am = [re.match(r"def (\w+)", line).group(1) for line in open("/home/mtts/Code/agent-manager-pin/tests/roles/test_loader.py") if line.startswith("def test_")]
print(len(rows), [re.match(r"\| `(\w+):", row).group(1) for row in rows] == am, bad)
PY
```

Expected: `37 True 0`.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `All checks passed!`, `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_loader.md
git commit -m "docs: the test map for am's tests/roles/test_loader.py"
```

---

## Self-review against the spec

- **B1** (27 files, byte-identical, no `__init__.py`): Task 1 Steps 2-3, Task 4 Steps 1-2, `A::test_the_packaged_bundles_are_the_twenty_seven_files_of_am`.
- **B2** (`RoleBundleError`): Task 2 Step 5, `test_a_role_bundle_error_names_the_role_the_reason_and_the_path`.
- **B3** (records, frozen, `extra="forbid"`, strict `max_attempts`): Task 2 Step 6; T1 tables and `test_a_loaded_bundle_is_immutable`.
- **B4** (checks and their reasons): Task 2 Step 6, one table or test per check; duplicate check as `VendoredFile.check_unique` (Departures).
- **B5** (port, adapter, order, reading errors): Task 3 Steps 6 and 8; T3 tests in Step 4.
- **B6** (`FakeRoleFiles`): Task 3 Step 7; `test_the_fake`, `test_the_fake_refuses`.
- **T1-T4**: every test named in the spec is in Tasks 2-3 under the spec's name, except T4's single table, split in two (Departures).
- **Out of the test files** (wheel, `diff -r`): Task 4 Steps 1-2.
- **Test map** (37 rows, five findings, plus Finding 6): Task 4 Step 3, checked by Step 4.
- **Gates**: the last step but one of every task.

---

## The spec (prepended verbatim)

The whole spec follows, its headings moved down two levels so they nest under this one; nothing else differs.

---

### 03.1.5.1 workflow: the role files and their loader — spec

Card `364e862b`, milestone 1 (inner rings) of phase 03, first subtask of story S5 (`849b7224`). Built on `c6e726c`.
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>`,
with source paths under `src/agent_manager/` and test paths under `tests/`. Never edit, import or install it.

#### Intent

`am:roles/loader.py` (298 lines) reads a role's bundle (`system.md`, `policy.toml`, `VENDORED.lock`, and the vendored
`methodology/*.md` files) from a folder shipped inside the package, validates it, and hands back one frozen
`RoleBundle`, or raises one `RoleBundleError` naming the role, the offending path and a reason. Its 37 test functions
(`am:tests/roles/test_loader.py`) come over with it, and so do the bundle files themselves, as data.

What a caller sees does not change: the same records with the same fields and validation, the same reasons in the
same order of checks, the same error message shape, the same eight shipped roles with byte-identical text. Four
things change, none of them behaviour:

1. **The split.** `am`'s loader mixes reading with checking. In `unlit` the records, the error and every check that
   needs no file system go to `domain/`; the reading (folder listing, file reads, TOML parsing, the symlink check)
   goes to an adapter behind a new read port (card; *design* §6 lines 138-140).
2. **The names of the entry points.** `am`'s top-level functions `bundles_dir()`, `list_roles(root)` and
   `load_role(name, *, root)` become a class, because a file of `adapters/` holds classes, never a public top-level
   function (`docs/project/testing.md` §9, guard `holds`): `PackagedRoleFiles(files, root=None)` with
   `BUNDLES`, `names()` and `load(name)`.
3. **The home of the data.** `am:roles/bundles/` becomes `unlit/modules/workflow/adapters/bundles/`.
4. **No `#` comments, contract-only docstrings** (*design* §3 line 60), and tests reshaped to
   `docs/project/testing.md` (*design* §7 lines 176-181).

#### Inherited constraints

| Constraint | From |
|---|---|
| The role files are carried as data; only tool names change (`brd`, `am` → `unlit`); no other word changes. | *design* §5 lines 118-119 |
| Where a person, an agent or a repository sees `am`, `brd`, `AM_...`, `am-key:`, write `unlit`, `UNLIT_...`, `unlit-key:`. | *design* §5 lines 112-116; card |
| `roles/*` goes to the `workflow` module. | *design* §6 line 146 |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port. | *design* §6 lines 138-140 |
| `pydantic` only where records are validated on the way in or out, and only where the profile allows it. | *design* §3 lines 57-59, §6 lines 152-154 |
| No `#` comments, contract-only docstrings, every guard on. | *design* §3 line 60 |
| Code moves, never changes what it does. | *design* §6 lines 161-162; card |
| Tests reshaped to the tier their folder gives; no test reaches a private name; nothing skipped. | *design* §7 lines 177-181 |
| A test map lists every `am` test against its `unlit` proof or `left` with the reason; an unproved behaviour is a finding. | *design* §7 lines 186-191 |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. | *design* §3 lines 54-56; card |
| No command; nothing wired into `unlit/cli/` or `unlit/bootstrap/`; `pygents` and `grafo` not used. | card |
| Nothing under `tests/scenario/` is edited. | card; *design* §7 line 192 |

#### Placement (verified with `uv run xarch where` and a scratch `xarch check --strict`, reverted)

| Path | Part | May use | Its test |
|---|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (add `RoleBundleError`) | `domain/` | `pydantic`; no I/O, no `Path.resolve` | unit: `tests/modules/workflow/domain/test_errors.py` (exists; add tests) |
| `unlit/modules/workflow/domain/roles.py` (new) | `domain/` | same | unit: `tests/modules/workflow/domain/test_roles.py` |
| `unlit/modules/workflow/application/ports/role_files.py` (new) | `application/ports/` | no library | integration: `tests/modules/workflow/application/ports/test_role_files.py` |
| `tests/fakes/fake_role_files.py` (new) | fakes | — | named by the port test |
| `unlit/modules/workflow/adapters/packaged_role_files.py` (new) | `adapters/` | `infra/`, ports, domain; not `pydantic`; no `.resolve()` | unit: `tests/modules/workflow/adapters/test_packaged_role_files.py` |
| `unlit/modules/workflow/adapters/bundles/<role>/...` (27 data files) | `adapters/` | — | through the adapter test |

What the scratch run proved, so the planner need not rediscover it:

- An adapter file must import from `infra/` (`parts.adapters.imports.must`): the adapter takes
  `unlit.infra.files.LocalFiles`. `LocalFiles` already has every read the adapter needs: `read_text` (`None` when
  missing), `read_bytes`, `is_folder`, `real_path` (symlinks followed, the stand-in for the banned `.resolve()`).
  `unlit/infra/files.py` is not changed. Listing a folder (`iterdir`, `glob`, `is_dir`) is done with `pathlib` in the
  adapter, which its `uses.never` allows.
- A port nothing names fails `dead-code`; the adapter names it by subclassing it: `class PackagedRoleFiles(RoleFiles)`.
- A read port with no fake fails `stand-ins`; a fake no test names fails `dead-code`. So `FakeRoleFiles` exists and the
  port's own integration-tier test names it (B6). With these three, `xarch check --strict` is clean.
- The data folder under `adapters/` is not flagged, and `uv build --wheel` ships all 27 files with the default
  `uv_build` settings (`pyproject.toml` `[tool.uv.build-backend] module-root = ""`); `pyproject.toml` is not changed.
- `pydantic` may not be imported by `adapters/` nor by its tests, so every `ValidationError` is caught in `domain/`
  and the immutability test lives in the domain test.

No `workflow/infra/` folder is created (no part covers it). `application/controller.py` is not changed.

#### Behaviour

##### B1. The data files

The 27 files of `am:roles/bundles/` (not 29, as *design* line 118 says: `find -type f` counts 27) are copied
byte-identical to `unlit/modules/workflow/adapters/bundles/`, same relative paths:

- `<role>/system.md`, `<role>/policy.toml`, `<role>/VENDORED.lock` for each of `coder`, `explorer`, `plan_critic`,
  `planner`, `resolver`, `reviewer`, `spec_author`, `spec_critic` (24 files);
- `coder/methodology/test-driven-development.md`, `planner/methodology/writing-plans.md`,
  `spec_author/methodology/writing-plans.md` (3 files).

No line changes: none of the 27 files contains `am`, `brd`, `AM_`, `am-key`, `agent-manager` or `agent_manager` as a
word (checked with `grep -rlE '\bam\b|\bbrd\b|AM_|am-key|agent.manager'`, no hit). The three methodology files are
hash-locked in their `VENDORED.lock`; any edit would make `load` raise the drift error. No `__init__.py` is added
under `bundles/`. After the copy, `diff -r /home/mtts/Code/agent-manager-pin/src/agent_manager/roles/bundles
unlit/modules/workflow/adapters/bundles` prints nothing.

##### B2. `RoleBundleError` (`am:roles/loader.py:34-47`), in `domain/errors.py`

`RoleBundleError(RuntimeError)`, `__init__(self, reason: str, *, role: str, path: Path)`, sets `reason`, `role`,
`path`; `str(error) == f"role {role!r}: {reason} ({path})"`. It is an `Exception`, so it fits
`Workflow.validate(role_errors=...)` (`unlit/modules/workflow/domain/phases.py:85-90`) unchanged.

##### B3. The records (`am:roles/loader.py:28-114`), in `domain/roles.py`

Carried as they are, `pydantic` models frozen with `extra="forbid"` (a private shared base is fine):

- `HARNESS_KEY = re.compile(r"^[a-z][a-z0-9_-]*$")`, module constant.
- `Policy`: `allowed_tools: list[str]` (at least one; every entry non-blank), `default_model: dict[str, str]` (at least
  one; every key matches `HARNESS_KEY`, else `"{key!r} is not a harness name"`; every value non-blank, else
  `"default model for {key!r} is empty"`), `max_attempts: int` (`> 0`, strict: `"two"` and `true` refused),
  `required_capabilities: list[str]` (default `[]`; every entry non-blank). Non-blank failure text:
  `"entries must be non-empty strings"`.
- `VendoredFile`: `file: str` (non-empty), `upstream: str` (non-empty), `sha256: str` (`^[0-9a-f]{64}$`).
- `VendorLock`: `vendored: list[VendoredFile]` (default `[]`).
- `RoleBundle`: `name: str` (non-empty), `system: str` (non-empty), `policy: Policy`, `methodology: dict[str, str]`
  (default `{}`).

Assigning to a field of any of them raises `pydantic.ValidationError`; two equal loads compare equal.

##### B4. The checks that need no file system, in `domain/roles.py`

Each raises `RoleBundleError` with exactly this reason and path. They are methods on the records (a `domain/` file
holds classes); the names below are the interface the planner fixes, the texts are fixed by `am`:

| Check | Reason | `path` | From |
|---|---|---|---|
| `RoleBundle.check_name(name, *, root)`: `name` in `{"", ".", ".."}` or `name != Path(name).name` | `not a role name` | `root` | `:139-140` |
| `RoleBundle.check_system(text, *, role, path) -> str`: `text.strip()` is empty | `system.md is empty` | `path` | `:170-174` |
| `Policy.parse(data, *, role, path) -> Policy`: schema fails | `policy.toml did not validate: {ValidationError}` | `path` | `:187-194` |
| `VendorLock.parse(data, *, role, path) -> VendorLock`: schema fails | `VENDORED.lock did not validate: {ValidationError}` | `path` (the lock) | `:199-204` |
| `VendoredFile.check_filename(*, role, lock_path)`: `file` in `{"", ".", ".."}` or `file != Path(file).name` | `lock entry {file!r} is not a plain filename inside methodology/` | lock path | `:251-256` |
| `VendoredFile.check_digest(content: bytes, *, role, path)`: `sha256(content).hexdigest() != sha256` | `vendored {file!r} has drifted from {upstream}: VENDORED.lock records {sha256}, the file hashes to {digest} -- re-sync deliberately or restore the file` | the methodology file | `:218-226` |
| `VendorLock.check_no_orphans(present, *, role, methodology_dir)`: names in `present` not in the lock, sorted | `methodology files with no VENDORED.lock entry: ` + `", ".join(orphans)` | `methodology_dir` | `:274-298` |

The duplicate-entry check (`VENDORED.lock has two entries for {file!r}`, path the lock, `:211-216`) runs per entry,
in lock order, against the entries already loaded, so its place in the order of B5 is kept; the planner may make it a
`VendorLock` method taking the names already seen, or keep it in the adapter loop.

##### B5. `RoleFiles` port and `PackagedRoleFiles` adapter (`am:roles/loader.py:117-271`)

Port, `application/ports/role_files.py`:

```python
class RoleFiles(Protocol):
    def names(self) -> list[str]: ...
    def load(self, name: str) -> RoleBundle: ...
```

Adapter, `adapters/packaged_role_files.py`: `class PackagedRoleFiles(RoleFiles)`, with
`BUNDLES: ClassVar[Path] = Path(__file__).parent / "bundles"` and `__init__(self, files: LocalFiles, root: Path |
None = None)`; `root=None` means `BUNDLES`.

`names()` (`am:list_roles`, `:121-136`): `[]` when the root is not a folder; else the sorted names of the root's
sub-folders, leaving out names that start with `.` or `_`; files are not roles.

`load(name)` (`am:load_role`, `:139-162`) runs these checks in this order; the first that fails raises:

1. B4 `check_name` (before joining, so `"../coder"` never loads a bundle planted above the root).
2. `root / name` is not a folder → `no such role bundle`, path the bundle folder (a file there counts as missing).
3. `system.md`: read (see "Reading a file" below), then B4 `check_system`.
4. `policy.toml`: read, parse as TOML (`file is not valid TOML: {TOMLDecodeError}`, path the file), then
   `Policy.parse`.
5. `VENDORED.lock`: read, parse as TOML (same reason shape), then `VendorLock.parse`.
6. For each lock entry in order: duplicate check (B4); `check_filename`; `methodology/<file>` is not a file →
   `VENDORED.lock names {file!r}, which does not exist`, path the methodology file; its real path is not inside the
   real path of `methodology/` (both through `LocalFiles.real_path`) → `methodology file {file!r} resolves outside the
   bundle`, path the methodology file; read its text; `check_digest` over its raw bytes (`LocalFiles.read_bytes`, so
   line endings are hashed as they are on disk while the text keeps Python's newline translation, as in `am`).
7. When `methodology/` is a folder: `check_no_orphans` over the names of its `*.md` files.
8. Return `RoleBundle(name=name, system=..., policy=..., methodology={file: text, ...})` in lock order.

Reading a file (`am:_read_text`, `:150-162`): `LocalFiles.read_text` returning `None` → `file is missing`;
`UnicodeDecodeError` → `file is not valid UTF-8`; any other `OSError` (a folder where the file should be, no
permission) → `file is unreadable: {strerror}`; path is always the file; the original exception is the cause.

The adapter imports no `pydantic`; the domain's `parse` methods take the TOML mapping.

##### B6. `FakeRoleFiles`, `tests/fakes/fake_role_files.py`

`FakeRoleFiles(bundles: Mapping[str, RoleBundle | RoleBundleError] | None = None)`. `names()` returns the sorted keys.
`load(name)` returns the held bundle, raises the held error, and for a name it does not hold raises
`RoleBundleError("no such role bundle", role=name, path=Path(name))`. It exists because a read port must have one
(`stand-ins`); later cards drive services with it.

##### Error paths, in one place

Every failure of `load` is a `RoleBundleError`; no `OSError`, `UnicodeDecodeError`, `TOMLDecodeError` or
`ValidationError` escapes, and no partial bundle is returned. `names()` never raises for a missing root.

#### Tests

All new test files get an `__init__.py` in each new test folder, as the existing ones do. Table tests use
`pytest.param(..., id=...)` with ids that state the outcome; standalone tests are named for their outcome
(`docs/project/testing.md` §8.2). No test imports a private name. A synthetic bundle is built in `tmp_path` by a
module-level helper of the adapter test (`a_bundle(root, name="coder", *, system=..., policy=..., lock=...,
methodology=None)`, `None` omits that file; and `a_lock_entry(file, text, *, upstream=..., sha256=None)`), as `am`'s
`make_bundle` and `lock_entry` do (`am:tests/roles/test_loader.py:34-74`).

##### T1. Domain, unit tier: `tests/modules/workflow/domain/test_roles.py`

Unit because `domain/` is unit-tested and the records are pure: they are built from mappings, no file is touched.

- `test_policy_parse` table: the nine `am` schema-violation rows (`am:test_loader.py:291-319`: missing
  `max_attempts`, `max_attempts = "two"`, `max_attempts = 0`, unknown key, empty `allowed_tools`, blank entry, empty
  `default_model`, `"Claude Code!"` key, empty model) each raise with reason starting `policy.toml did not validate`
  and the given path; plus rows `a boolean max_attempts is refused`, `a blank required capability is refused`.
- `test_a_policy_without_required_capabilities_has_none` (`am:110`).
- `test_a_policy_keeps_every_field` (field values as `am:88`).
- `test_vendor_lock_parse` table: the six `am` lock rows (`am:341-360`) raise with reason starting
  `VENDORED.lock did not validate`; a row `an empty list is a valid lock` returns `VendorLock(vendored=[])`.
- `test_check_name` table: `..`, `.`, `../coder`, `nested/coder`, `""` raise `not a role name` with `role` the name
  and `path` the root; `coder` passes.
- `test_check_system` table: `""` and `"   \n\t\n"` raise `system.md is empty`; any non-blank text is returned as is.
- `test_check_filename` table: `../system.md`, `nested/tdd.md`, `..` raise `not a plain filename`; `tdd.md` passes.
- `test_a_file_whose_bytes_differ_from_the_lock_has_drifted`: reason contains `has drifted`, the file name, both
  digests and the upstream; path the file. `test_a_file_whose_bytes_match_the_lock_passes`.
- `test_methodology_names_with_no_lock_entry_are_orphans`: reason lists the orphans sorted, comma-joined; path the
  folder. `test_no_orphans_passes`.
- `test_a_loaded_bundle_is_immutable` (`am:152`): assigning `system` raises `pydantic.ValidationError`.
- The duplicate check, if the planner puts it on `VendorLock`: a row that a name already seen raises
  `VENDORED.lock has two entries for 'writing-plans.md'`.

##### T2. Error, unit tier: `tests/modules/workflow/domain/test_errors.py` (add)

- `test_a_role_bundle_error_names_the_role_the_reason_and_the_path`: attributes kept; `str` is
  `role 'coder': no such role bundle (/x/coder)`.

##### T3. Adapter, unit tier: `tests/modules/workflow/adapters/test_packaged_role_files.py`

Unit because `xarch where` gives `adapters/` the unit tier; like `tests/modules/profile/adapters/test_toml_profile_file.py`
it builds real files in `tmp_path` around a real `LocalFiles()`. It imports no `pydantic` and calls no `.resolve()`.

Synthetic bundles (from `am`, same names unless noted):

- `test_loading_a_bundle_returns_its_name_and_verbatim_system_text` (`am:77`).
- `test_loading_a_bundle_exposes_every_policy_field` (`am:88`).
- `test_methodology_documents_are_keyed_by_filename_with_exact_text` (`am:125`).
- `test_two_loads_of_the_same_role_are_equal` (`am:144`).
- `test_names_are_the_sorted_folder_names` (`am:160`), `test_names_leave_out_private_and_dotted_folders_and_files`
  (`am:168`), `test_names_of_a_folder_that_does_not_exist_are_empty` (`am:236`).
- `test_an_unknown_role_raises_naming_the_role` (`am:184`), `test_a_file_where_a_bundle_should_be_is_an_unknown_role`
  (`am:195`).
- `test_a_role_name_that_is_a_path_fragment_is_rejected` table, five rows (`am:204-221`), with a loadable bundle
  planted one level above the root so a join-first loader would succeed.
- `test_an_unreadable_bundle_file_raises` (`am:224`): a folder in place of `system.md` → reason contains
  `unreadable`, path name `system.md`.
- `test_a_missing_bundle_file_raises_naming_it` table, three rows (`am:240-255`).
- `test_an_empty_system_file_raises` table, two rows (`am:258`).
- `test_a_non_utf8_system_file_raises` (`am:269`).
- `test_malformed_policy_toml_raises_with_the_path` (`am:280`): the path is also in `str(error)`.
- `test_a_policy_that_breaks_the_schema_raises_from_its_file` (`am:321`, one row end to end:
  `max_attempts = 0`; the nine rows are T1).
- `test_malformed_lock_toml_raises_with_the_path` (`am:331`).
- `test_a_lock_that_breaks_the_schema_raises_from_its_file` (`am:362`, one row end to end; the six rows are T1).
- `test_a_lock_entry_without_a_file_raises` (`am:372`), `test_a_methodology_file_without_a_lock_entry_raises`
  (`am:382`), `test_a_tampered_vendored_file_raises_the_drift_error` (`am:392`),
  `test_duplicate_lock_entries_raise` (`am:408`).
- `test_a_lock_entry_pointing_outside_the_bundle_is_rejected` table, three rows (`am:425`).
- `test_a_symlinked_methodology_file_is_rejected` (`am:435`).
- New: `test_a_symlink_that_stays_inside_methodology_loads` (a symlink to a sibling file in `methodology/` whose
  bytes match the lock loads; pins that the escape check compares real paths, not "is a symlink").
- New: `test_a_bundle_without_a_methodology_folder_loads_with_no_methodology` (empty lock, no folder: no orphan
  check, `methodology == {}`).

Shipped bundles (`PackagedRoleFiles(LocalFiles())`, no root):

- `test_the_packaged_bundles_sit_beside_the_adapter` (`am:177` reshaped): `BUNDLES.name == "bundles"`,
  `BUNDLES.parent.name == "adapters"`, and a loader built without a root loads `coder`.
- New: `test_the_packaged_bundles_are_the_twenty_seven_files_of_am`: the sorted relative paths of every file under
  `BUNDLES` equal the 27 of B1 (catches a file lost in the copy).
- `test_the_names_are_exactly_the_eight_shipped_roles` (`am:479`).
- `test_every_shipped_bundle_loads` table, eight rows (`am:484`).
- `test_every_shipped_bundle_pins_its_claude_model` table (`am:494`), with `am`'s `DEFAULT_MODELS`.
- `test_shipped_vendored_files_match_their_recorded_hashes` table (`am:499`), reading the lock with `tomllib` and the
  bytes directly, independent of the adapter.
- `test_shipped_lock_and_methodology_folder_agree` table (`am:512`).
- `test_writing_plans_and_tdd_reach_the_roles_that_need_them` (`am:522`).
- `test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names` table (`am:529`).
- `test_the_resolver_policy_allows_editing_and_retries_once_on_opus` (`am:540`).
- `test_the_resolver_vendors_no_methodology` (`am:549`).
- `test_the_resolver_prompt_states_the_merge_rules` table, ten rows (`am:557-572`), the `am` comment becoming nothing.

##### T4. Port, integration tier: `tests/modules/workflow/application/ports/test_role_files.py`

Integration because `xarch where` puts the port's test there, and it is the only tier that may import
`tests/fakes/`. It proves the fake answers as the port promises, through a variable typed `RoleFiles`:
`test_the_fake` table: names come back sorted; a held bundle loads; a held error raises; an unknown name raises
`RoleBundleError` with reason `no such role bundle`.

##### Out of the test files

- Packaging: the plan runs `uv build --wheel --out-dir <tmp>` and lists the wheel; 27 files under
  `unlit/modules/workflow/adapters/bundles/` must be in it. Not a pytest: building a wheel is no tier's subject.
- Byte identity with `am`: the plan runs the `diff -r` of B1. Not a pytest: no test may read the `am` checkout.

#### The test map (`docs/project/engine-test-map/test_loader.md`)

Same shape as `docs/project/engine-test-map/test_reducers.md`: title `# Test map: \`am\` \`tests/roles/test_loader.py\``,
a source line (commit `74cc2a0`, card `364e862b`), `## Findings` first, `## Where each class went` (records and checks
→ `domain/roles.py`, error → `domain/errors.py`, reading → `adapters/packaged_role_files.py` behind
`application/ports/role_files.py`, data → `adapters/bundles/`), then one row for each of the 37 `am` test functions
with its `unlit` test (path::name, and the row id for a table), as listed in T1-T3. No row is `left`: every `am` test
has a proof. Findings to write:

1. **27 data files, not 29**, and **no line changed**: none contains a tool name; the map lists zero changed lines and
   says so (card: "the map file lists every line changed").
2. **The entry points are renamed**: `bundles_dir()` → `PackagedRoleFiles.BUNDLES`, `list_roles(root)` →
   `PackagedRoleFiles(files, root).names()`, `load_role(name, root=)` → `.load(name)`; required by `holds`.
3. **The port's test proves the fake, not the adapter**: the port has no use case yet; its integration test exists so
   the fake is named (`dead-code`). The adapter's behaviour is proved by T3.
4. **Packaging and byte identity are proved by a command in the plan, not by a test** (see "Out of the test files").
5. **Callers left for other cards**: `am:prompt.py`, `am:dispatch.py`, `am:workflow/phases.py:103` and their tests
   (`am:tests/test_prompt.py`, `am:tests/roles/test_{critic,document,one_shot,reviewer}_briefs.py`,
   `am:tests/harness/test_claude.py:59`) use the loader but are not this card's; they are not rows of this map.

#### Hand-off to the planner

- Copy the data first (`cp -r`), run the `diff -r` and the 27-file count, then write the domain (T1, T2), the port and
  fake (T4), the adapter (T3), then the test map. Run `uv run xarch where <path>` before creating each file.
- Each task ends with `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green. If
  `xarch check` flags anything this spec says it accepts, stop and report it; never loosen the profile or a guard.
- Docstrings: one contract line per public class and method; `am`'s design-section citations are dropped.

##### Review focus candidates (for the plan's Review Focus section)

1. A role name with a path separator or `..` reaching a real bundle outside the root — must fail on the name, before
   any join (T1, T3 rows).
2. A methodology file with CRLF line endings — hashed over raw bytes, so a locked CRLF file still loads; its text is
   newline-translated as in `am`.
3. A symlink inside `methodology/` pointing at a sibling — loads; pointing outside — refused (T3 both).
4. A lock with a duplicate entry whose first entry also fails — the first entry's error wins (order of B5 step 6).
5. `max_attempts = true` in `policy.toml` — refused by strict int (T1 row).

#### Out of scope

- Prompt building, dispatch, and the role loading in workflow phases (`am:prompt.py`, `am:dispatch.py`,
  `am:workflow/phases.py`): other cards of S5 and milestone 4.
- Any use case, service, controller change, command, or wiring in `unlit/cli/` or `unlit/bootstrap/`.
- Changing `unlit/infra/files.py`, `pyproject.toml`, the profile, or any guard.
- `am`'s other `tests/roles/` files and their maps.
- Editing any word of the data files.

#### Done when

- The 27 files sit under `unlit/modules/workflow/adapters/bundles/`, byte-identical to `am`'s, and are in the built
  wheel.
- `RoleBundleError`, the records and the checks are in `domain/`; `RoleFiles`, `PackagedRoleFiles` and
  `FakeRoleFiles` exist as in B5-B6; T1-T4 pass.
- `docs/project/engine-test-map/test_loader.md` has 37 rows and the five findings.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.

<!-- task-pipeline: validated -->
