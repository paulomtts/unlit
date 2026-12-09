"""The cases `ProfileFile.read_prompt` answers alike from `FakeProfileFile` and from `TomlProfileFile`: each row holds
the prompt files under the repository, by relative path, and the path read."""

import pytest

A_PROMPT = "Be brief.\r\nNo dependency that is not in pyproject.toml é.\n"

PROMPTS_READ = [
    pytest.param({"p.md": A_PROMPT}, "p.md", A_PROMPT, id="a prompt is its text as it is"),
    pytest.param({".unlit/prompts/p.md": "Look.\n"}, ".unlit/prompts/p.md", "Look.\n",
                 id="a prompt in a folder is read by its relative path"),
    pytest.param({"p.md": "a" * 32768}, "p.md", "a" * 32768, id="32768 bytes is a prompt"),
]
"""Rows of `(prompts, relative, text)`: `text` is what reading `relative` gives."""

PROMPTS_REFUSED = [
    pytest.param({}, "missing.md", "names no file: missing.md", id="a missing file names no file"),
    pytest.param({"p.md": "Look.\n"}, "q.md", "names no file: q.md", id="another file names no file"),
    pytest.param({"p.md": ""}, "p.md", "is empty: p.md", id="a zero-byte prompt is empty"),
    pytest.param({"p.md": " \t\n  \r\n"}, "p.md", "is empty: p.md", id="spaces, tabs and newlines are empty"),
    pytest.param({"p.md": "a" * 32769}, "p.md", "is 32769 bytes; a prompt is at most 32768",
                 id="32769 bytes is too big"),
    pytest.param({"p.md": "é" * 16385}, "p.md", "is 32770 bytes; a prompt is at most 32768",
                 id="the bytes of the text are counted, not its characters"),
]
"""Rows of `(prompts, relative, message)`: reading `relative` raises `PromptUnreadable` with `message`."""
