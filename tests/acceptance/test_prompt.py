import re

SNIPPET = """## Task tracking with unlit

This repo tracks work with `unlit`, a local kanban CLI. At the start of your
first session here, run `unlit --help` (and `unlit <command> --help` for any
command you use) and save what you learn to your memory. Re-run it if unlit
reports an unknown command or option.

Blocking: a card's `status` is authoritative — `blocked` already covers
blockers in other projects, not-found blockers and containers, and
`unlit next` lists only cards that can start now. `blocked_by` ids may
belong to other projects or be not-found; `blockers` gives each one's
project, title, status and `released`. Blocking a story or milestone
waits for all of its children.

**Whenever you edit a registered document, run `unlit doc update <id>` right after.**
"""


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def test_prompt_prints_the_snippet_exactly_and_nothing_else(client, settings):
    result = client(["prompt"])
    assert (result.exit_code, result.stdout, result.stderr, settings.data_dir.exists()) == (0, SNIPPET, "", False)


def test_prompt_with_an_option_is_a_usage_error(client):
    assert client(["prompt", "--pretty"]).exit_code == 2


def test_no_arguments_print_the_help_with_the_guide_and_exit_2(client, settings):
    result = client([])
    shown = _plain(result.stdout)
    assert (result.exit_code, "A dark software factory." in shown,
            "Run `unlit <command> --help` for a command's options." in shown, "Missing command" in result.output,
            result.stderr, settings.data_dir.exists()) == (2, True, True, False, "", False)


def test_the_doc_group_help_creates_no_store(client, settings):
    result = client(["doc", "--help"])
    assert (result.exit_code, result.stderr, settings.data_dir.exists()) == (0, "", False)
