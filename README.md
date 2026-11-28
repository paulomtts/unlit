# unlit

A dark software factory: a board and a run engine in one tool.
Command line: `unlit` (alias `un`).

Status: phase 01, scaffold.

## Repository profile

A repository describes how unlit works on it in `unlit.toml` at its root:

```toml
version = 1

[run]
base_branch = "main"

[verify]
commands = ["uv run pytest -q", "uv run ruff check", "uv run xarch check --strict"]
```

```bash
unlit profile check [PATH]     # validate the file and show the values in force
unlit profile explain [KEY]    # what each key means, accepts and defaults to
unlit profile new [FOLDER]     # write unlit.toml in FOLDER (default .), never replacing one
```

Every command prints JSON (`--pretty` indents it) and exits 1 on failure.
A flag beats the profile, and the profile beats the built-in default.
