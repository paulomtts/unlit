"""Builders for the steps seam's cases: plain-data actions, runners, observations and checks, each a small dict.

Every builder returns exactly the plain data the steps driver reads (see `seams/steps_driver.py` and the spec's B1), so
a case reads as the pin test it carries. Nothing here runs anything.
"""

CASE = "<case>"
"""Stands for the case's own folder."""

PYTHON = "<python>"
"""Stands for the pin's interpreter."""


def case(group: str, name: str, do: list[dict], expect: list[str], checks: list[dict], observe: dict | None = None) -> dict:
    """One case of the steps seam: `id` is `<group>.<name>`, `call` the group; `expect` and `checks` stay with the recorder."""
    return {"id": f"{group}.{name}", "call": group, "given": {"do": do, "observe": observe or {}}, "expect": expect, "checks": checks}


def card(name: str) -> str:
    """The token for the id of the board card made under `name`."""
    return f"<card:{name}>"


def captured(name: str) -> str:
    """The token for the text a `capture` stored under `name`."""
    return f"<captured:{name}>"


def repo(path: str) -> dict:
    """A git repository on `main` at `path` with one commit `add README.md` holding `README.md` = `base\\n`."""
    return {"repo": path}


def bare(path: str) -> dict:
    """A bare git repository on `main` at `path`."""
    return {"bare": path}


def git(cwd: str, *args: str, expect_failure: bool = False, capture: str | None = None, raw: bool = False) -> dict:
    """`git -C cwd args...`; a non-zero exit fails the case unless `expect_failure`, which needs one."""
    action: dict = {"git": [cwd, *args]}
    if expect_failure:
        action["expect_failure"] = True
    if capture is not None:
        action["capture"] = capture
    if raw:
        action["raw"] = True
    return action


def capture(name: str, cwd: str, *args: str, raw: bool = False) -> dict:
    """`git -C cwd args...`, its stdout stored under `name` (trailing newlines removed unless `raw`)."""
    spec: dict = {"name": name, "git": [cwd, *args]}
    if raw:
        spec["raw"] = True
    return {"capture": spec}


def commit(cwd: str, file: str, text: str, message: str | None = None) -> dict:
    """Write `cwd/file`, add it, commit it with `message` (default `add <file>`)."""
    spec = {"cwd": cwd, "file": file, "text": text}
    if message is not None:
        spec["message"] = message
    return {"commit": spec}


def write(path: str, text: str) -> dict:
    """Write `text` to `path`, byte-exact, parents made."""
    return {"write": {"path": path, "text": text}}


def write_bytes(path: str, hex_text: str) -> dict:
    """Write the bytes `bytes.fromhex(hex_text)` to `path`, parents made."""
    return {"write_bytes": {"path": path, "hex": hex_text}}


def mkdir(path: str) -> dict:
    """Make the folder `path`, parents made."""
    return {"mkdir": path}


def remove(path: str) -> dict:
    """Delete the file or whole tree at `path`."""
    return {"remove": path}


def symlink(link: str, target: str) -> dict:
    """Make `link` a symlink to `target`."""
    return {"symlink": {"link": link, "target": target}}


def chmod(path: str, mode: int) -> dict:
    """Set `path`'s mode to `mode`."""
    return {"chmod": {"path": path, "mode": mode}}


def env(**values: str | None) -> dict:
    """Set (or, for None, unset) these variables for the rest of the case."""
    return {"env": values}


def path_prepend(path: str) -> dict:
    """Put `path` in front of `PATH` for the rest of the case."""
    return {"path_prepend": path}


def board(path: str) -> dict:
    """`brd init` in `path`, which becomes the case's board folder."""
    return {"board": path}


def new_card(name: str, title: str, parent: str | None = None, blocked_by: tuple[str, ...] = ()) -> dict:
    """`brd add --title title [--parent <card:parent>]`, its id remembered as `name`, then one `brd block` per blocker."""
    spec: dict = {"name": name, "title": title}
    if parent is not None:
        spec["parent"] = parent
    if blocked_by:
        spec["blocked_by"] = list(blocked_by)
    return {"card": spec}


def brd(*args: str) -> dict:
    """`brd args...` in the board folder."""
    return {"brd": list(args)}


def status(name: str, value: str) -> dict:
    """`brd update <card:name> --status value`."""
    return brd("update", card(name), "--status", value)


def snapshot(name: str, path: str) -> dict:
    """Store every path under `path` (`<data>` is `XDG_DATA_HOME`) in `observed.snapshots[name]`."""
    return {"snapshot": {"name": name, "path": path}}


def call(function: str, runner: dict | None = None, call_env: dict | None = None, **args: object) -> dict:
    """Call the public `function` with `args` as keyword arguments, a runner built from `runner`, `call_env` for this call only."""
    action: dict = {"call": function, "args": args}
    if runner is not None:
        action["runner"] = runner
    if call_env is not None:
        action["env"] = call_env
    return action


def threads(*lists: list[dict], order: str | None = None) -> dict:
    """Run each list of calls in its own thread, all started together; `order="sorted"` sorts their entries."""
    action: dict = {"threads": [list(calls) for calls in lists]}
    if order is not None:
        action["order"] = order
    return action


def holding(lock: str, path: str, do: list[dict], same_thread: bool = False, wait: float | None = None) -> dict:
    """Hold the public `git` or `board` lock of `path` while `do`'s calls run."""
    spec: dict = {"lock": lock, "path": path, "do": do}
    if same_thread:
        spec["same_thread"] = True
    if wait is not None:
        spec["wait"] = wait
    return {"holding": spec}


def path(text: str) -> dict:
    """An argument built as `pathlib.Path(text)`."""
    return {"$path": text}


def tuple_of(*items: object) -> dict:
    """An argument built as a tuple."""
    return {"$tuple": list(items)}


def encoded(text: str) -> dict:
    """An argument built as `text.encode()`."""
    return {"$bytes": text}


def from_hex(text: str) -> dict:
    """An argument built as `bytes.fromhex(text)`."""
    return {"$hex": text}


def one_shot(*items: object) -> dict:
    """An argument built as a one-shot iterator over `items`."""
    return {"$iter": list(items)}


def namespace(**attributes: object) -> dict:
    """An argument built as a `types.SimpleNamespace` with these attributes."""
    return {"$object": attributes}


def joined(*parts: str) -> dict:
    """An argument built as the parts concatenated."""
    return {"$join": list(parts)}


def returned_value(index: int) -> dict:
    """An argument built as the value call `index` of this case returned."""
    return {"$returned": index}


def git_runner(inner: str = "git", record: bool = False, answers: tuple[dict, ...] = (), overlap: dict | None = None,
               barrier: dict | None = None) -> dict:
    """A git runner: scripted `answers` first, then `inner` (`git` runs the real one, `empty` returns '')."""
    spec: dict = {"inner": inner}
    if record:
        spec["record"] = True
    if answers:
        spec["answers"] = list(answers)
    if overlap is not None:
        spec["overlap"] = overlap
    if barrier is not None:
        spec["barrier"] = barrier
    return spec


REC = git_runner(record=True)
"""The real git runner, recording every argv."""


def stdout_answer(when: list[str], stdout: str) -> dict:
    """A git answer: an argv holding every `when` token returns `stdout`."""
    return {"when": when, "stdout": stdout}


def error_answer(when: list[str], message: str, exit_code: int | None) -> dict:
    """A git answer: an argv holding every `when` token raises `GitError(message, exit_code=exit_code)`."""
    return {"when": when, "error": {"message": message, "exit_code": exit_code}}


def before_answer(when: list[str], actions: list[dict]) -> dict:
    """A git answer: before an argv holding every `when` token runs for real, run these setup actions."""
    return {"when": when, "before": actions}


def command_runner(inner: str = "none", params: str = "two", record: bool = False, answers: tuple[dict, ...] = ()) -> dict:
    """A command runner for `run_suite`: `params` `two` (argv, cwd) or `env` (argv, cwd, env=None)."""
    spec: dict = {"inner": inner, "params": params}
    if record:
        spec["record"] = True
    if answers:
        spec["answers"] = list(answers)
    return spec


def result_answer(when: list[str], exit_code: int, stdout: str, stderr: str) -> dict:
    """A command answer: an argv holding every `when` token returns this `CommandResult`."""
    return {"when": when, "exit_code": exit_code, "stdout": stdout, "stderr": stderr}


def raise_answer(when: list[str], error: str) -> dict:
    """A command answer: an argv holding every `when` token raises `error` (`FileNotFoundError`, `PermissionError`, ...)."""
    return {"when": when, "raise": error}


FINE = result_answer([], 0, "fine\n", "")
"""Every command passes, printing `fine`."""

R0 = command_runner(record=True, answers=(FINE,))
"""A recording two-parameter runner under which every command passes."""

RE = command_runner(params="env", record=True, answers=(FINE,))
"""A recording runner taking an `env` overlay, under which every command passes."""


def read_runner(suffix: str, errno: int, message: str) -> dict:
    """A plan reader: a path ending in `suffix` raises `PermissionError(errno, message)`, others are read."""
    raised = {"type": "PermissionError", "errno": errno, "message": message}
    return {"inner": "read_file", "answers": [{"when_suffix": suffix, "raise": raised}]}


def ret(index: int, *keys: object) -> list:
    """The path to what call `index` returned, then `keys`."""
    return ["returned", index, "returned", *keys]


def err(index: int, *keys: object) -> list:
    """The path to what call `index` raised, then `keys` (`type`, `message`, `attributes`)."""
    return ["returned", index, "raised", *keys]


def obs(*keys: object) -> list:
    """The path into `observed`."""
    return ["observed", *keys]


def check(at: list, op: str, **fields: object) -> dict:
    """One check: `op` (one of `CHECK_OPS`) on the value at `at`, with its `value`, `other`, `count`, `where` or `where_same`."""
    return {"path": at, "op": op, **fields}


def equals(at: list, value: object) -> dict:
    """The value at `at` equals `value`."""
    return check(at, "equals", value=value)


def same_as(at: list, other: list) -> dict:
    """The value at `at` equals the value at `other`."""
    return check(at, "same_as", other=other)


def contains(at: list, value: object) -> dict:
    """The string at `at` holds `value`, or the list holds the element."""
    return check(at, "contains", value=value)


def lacks(at: list, value: object) -> dict:
    """The string at `at` does not hold `value`, or the list does not hold the element."""
    return check(at, "lacks", value=value)
