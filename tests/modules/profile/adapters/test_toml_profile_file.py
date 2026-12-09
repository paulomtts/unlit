from collections.abc import Callable
from pathlib import Path

import pytest

from tests.modules.profile.prompt_contract import PROMPTS_READ, PROMPTS_REFUSED
from unlit.infra.files import LocalFiles
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable, PromptUnreadable


def adapter() -> TomlProfileFile:
    return TomlProfileFile(LocalFiles())


def test_toml_is_read_as_a_document(tmp_path: Path):
    (tmp_path / "unlit.toml").write_text('version = 1\n[run]\nisolation = "none"\n', encoding="utf-8")
    assert adapter().read(tmp_path / "unlit.toml") == {"version": 1, "run": {"isolation": "none"}}


def test_a_file_that_is_not_there_is_none(tmp_path: Path):
    assert adapter().read(tmp_path / "unlit.toml") is None


@pytest.mark.parametrize("content", [
    pytest.param(b"version = ", id="broken TOML is unreadable"),
    pytest.param(b"\xff\xfe\x00", id="bytes that are not UTF-8 are unreadable"),
])
def test_read_refuses(tmp_path: Path, content: bytes):
    (tmp_path / "unlit.toml").write_bytes(content)
    with pytest.raises(ProfileUnreadable):
        adapter().read(tmp_path / "unlit.toml")


def test_a_file_without_read_permission_is_unreadable_and_says_why(tmp_path: Path):
    path = tmp_path / "unlit.toml"
    path.write_text("version = 1\n", encoding="utf-8")
    path.chmod(0o000)
    try:
        with pytest.raises(ProfileUnreadable) as caught:
            adapter().read(path)
    finally:
        path.chmod(0o600)
    assert "Permission" in caught.value.reason


def test_a_folder_in_place_of_the_file_is_unreadable(tmp_path: Path):
    with pytest.raises(ProfileUnreadable):
        adapter().read(tmp_path)


def test_a_new_file_holds_the_text(tmp_path: Path):
    adapter().create(tmp_path / "unlit.toml", "version = 1\n")
    assert (tmp_path / "unlit.toml").read_text(encoding="utf-8") == "version = 1\n"


def test_an_existing_file_is_never_overwritten(tmp_path: Path):
    (tmp_path / "unlit.toml").write_text("mine", encoding="utf-8")
    with pytest.raises(ProfileExists):
        adapter().create(tmp_path / "unlit.toml", "version = 1\n")
    assert (tmp_path / "unlit.toml").read_text(encoding="utf-8") == "mine"


def test_a_folder_that_is_not_there_is_unwritable(tmp_path: Path):
    with pytest.raises(ProfileUnwritable):
        adapter().create(tmp_path / "missing" / "unlit.toml", "version = 1\n")


def test_text_that_cannot_be_encoded_is_unwritable_and_leaves_no_file(tmp_path: Path):
    with pytest.raises(ProfileUnwritable):
        adapter().create(tmp_path / "unlit.toml", "\udcff")
    assert not (tmp_path / "unlit.toml").exists()


_Layout = Callable[[Path], tuple[Path, str]]


def _repo(tmp: Path) -> Path:
    root = tmp / "repo"
    root.mkdir()
    return root


def _written(tmp: Path, relative: str, data: bytes) -> tuple[Path, str]:
    root = _repo(tmp)
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_bytes(data)
    return root, relative


def _folder(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (root / "d").mkdir()
    return root, "d"


def _dangling(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (root / "p.md").symlink_to(root / "gone.md")
    return root, "p.md"


def _linked_out(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (tmp / "out.md").write_bytes(b"Be brief.\n")
    (root / "p.md").symlink_to(tmp / "out.md")
    return root, "p.md"


def _folder_linked_out(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (tmp / "shared").mkdir()
    (tmp / "shared" / "p.md").write_bytes(b"Be brief.\n")
    (root / ".unlit").mkdir()
    (root / ".unlit" / "prompts").symlink_to(tmp / "shared")
    return root, ".unlit/prompts/p.md"


def _not_utf8(tmp: Path) -> tuple[Path, str]:
    return _written(tmp, "p.md", b"\xff\xfe")


def _nul(tmp: Path) -> tuple[Path, str]:
    return _repo(tmp), "a\x00b.md"


def _too_long(tmp: Path) -> tuple[Path, str]:
    return _repo(tmp), "x" * 300


@pytest.mark.parametrize("layout, message", [
    pytest.param(_folder, "names no file: d", id="a folder names no file"),
    pytest.param(_dangling, "names no file: p.md", id="a dangling symlink names no file"),
    pytest.param(_linked_out, "resolves outside the repository: p.md", id="a symlink to a file outside the root"),
    pytest.param(_folder_linked_out, "resolves outside the repository: .unlit/prompts/p.md",
                 id="a file under a symlinked folder that points outside"),
    pytest.param(_not_utf8, "is not valid UTF-8: p.md", id="bytes that are not UTF-8"),
    pytest.param(_nul, "names no file: a\x00b.md", id="a NUL byte names no file"),
    pytest.param(_too_long, "names no file: " + "x" * 300, id="a name too long names no file"),
])
def test_read_prompt_refuses(tmp_path: Path, layout: _Layout, message: str):
    root, relative = layout(tmp_path)
    with pytest.raises(PromptUnreadable) as caught:
        adapter().read_prompt(root, relative)
    assert caught.value.message == message


class _UnreadableFiles(LocalFiles):
    def read_bytes(self, path: Path) -> bytes | None:
        raise PermissionError(13, "Permission denied", str(path))


def test_a_prompt_that_cannot_be_read_names_no_file(tmp_path: Path):
    root, relative = _written(tmp_path, "p.md", b"Be brief.\n")
    with pytest.raises(PromptUnreadable) as caught:
        TomlProfileFile(_UnreadableFiles()).read_prompt(root, relative)
    assert caught.value.message == "names no file: p.md"


class _RecordingFiles(LocalFiles):
    def __init__(self) -> None:
        self.read: list[Path] = []

    def read_bytes(self, path: Path) -> bytes | None:
        self.read.append(path)
        return super().read_bytes(path)


def test_a_prompt_outside_the_repository_is_never_read(tmp_path: Path):
    root, relative = _folder_linked_out(tmp_path)
    files = _RecordingFiles()
    with pytest.raises(PromptUnreadable):
        TomlProfileFile(files).read_prompt(root, relative)
    assert files.read == []


def _linked_in(tmp: Path) -> tuple[Path, str]:
    root, _ = _written(tmp, "real.md", b"Be brief.\n")
    (root / "p.md").symlink_to(root / "real.md")
    return root, "p.md"


def _root_linked(tmp: Path) -> tuple[Path, str]:
    root, relative = _written(tmp, "p.md", b"Be brief.\n")
    (tmp / "link").symlink_to(root)
    return tmp / "link", relative


@pytest.mark.parametrize("layout, text", [
    pytest.param(lambda tmp: _written(tmp, "p.md", b"Be brief.\n"), "Be brief.\n", id="the trailing newline is kept"),
    pytest.param(lambda tmp: _written(tmp, "p.md", b"a\r\nb\r\n"), "a\r\nb\r\n", id="CRLF is not translated"),
    pytest.param(lambda tmp: _written(tmp, "p.md", "\ufeffhi".encode()), "\ufeffhi", id="a BOM is kept"),
    pytest.param(lambda tmp: (_written(tmp, "a.md", b"Be brief.\n")[0], "./a.md"), "Be brief.\n",
                 id="a leading dot part is read"),
    pytest.param(lambda tmp: _written(tmp, ".unlit/prompts/a.md", b"Be brief.\n"), "Be brief.\n",
                 id="a file in a hidden folder is read"),
    pytest.param(_linked_in, "Be brief.\n", id="a symlink to a file inside the root is read"),
    pytest.param(_root_linked, "Be brief.\n", id="a root reached through a symlink is read"),
])
def test_read_prompt_returns_the_text_as_it_is(tmp_path: Path, layout: _Layout, text: str):
    root, relative = layout(tmp_path)
    assert adapter().read_prompt(root, relative) == text


def _with_prompts(tmp: Path, prompts: dict[str, str]) -> Path:
    root = _repo(tmp)
    for relative, text in prompts.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_bytes(text.encode("utf-8"))
    return root


@pytest.mark.parametrize("prompts, relative, text", PROMPTS_READ)
def test_the_adapter_reads_a_prompt_as_the_contract_says(tmp_path: Path, prompts, relative, text):
    assert adapter().read_prompt(_with_prompts(tmp_path, prompts), relative) == text


@pytest.mark.parametrize("prompts, relative, message", PROMPTS_REFUSED)
def test_the_adapter_refuses_a_prompt_as_the_contract_says(tmp_path: Path, prompts, relative, message):
    with pytest.raises(PromptUnreadable) as caught:
        adapter().read_prompt(_with_prompts(tmp_path, prompts), relative)
    assert caught.value.message == message
