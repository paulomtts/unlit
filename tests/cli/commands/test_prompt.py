import json
import re

import pytest


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("fragments", [
    pytest.param(["`unlit --help`", "`unlit <command> --help`", "memory"],
                 id="prompt points agents at the help and at their memory"),
    pytest.param(["**Whenever you edit a registered document, run `unlit doc update <id>` right after.**"],
                 id="prompt keeps the doc update rule inline and bold"),
    pytest.param(["authoritative", "other projects", "not-found", "unlit next", "blocked_by", "blockers", "released",
                  "all of its children"],
                 id="prompt states the blocking contract"),
])
def test_prompt_shows(client, fragments):
    shown = client()(["prompt"]).output
    assert [fragment for fragment in fragments if fragment not in shown] == []


def test_prompt_prints_markdown_not_json(client):
    shown = client()(["prompt"]).output
    with pytest.raises(json.JSONDecodeError):
        json.loads(shown)
    assert (shown.startswith("## Task tracking with unlit\n"), shown.endswith("right after.**\n"), shown.endswith("\n\n")) == (
        True, True, False)


def test_prompt_says_unlit_never_brd(client):
    shown = client()(["prompt"]).output
    assert ("unlit" in shown, "brd" in shown) == (True, False)


def test_prompt_is_the_first_command_listed_in_the_root_help(client):
    shown = _plain(client()(["--help"]).output)
    first = shown.find("prompt Print a short CLAUDE.md snippet explaining how to use unlit.")
    assert (first != -1, first < shown.find("init Register the current directory")) == (True, True)
