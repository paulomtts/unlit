# Testing

How the system is tested: which kind of test each part admits, where a test is placed, and how one is written. Each ring admits one kind of test, so a test's tier follows from the ring its subject lives in (architecture.md, section 2). Tests mirror the app: `tests/modules/<module>/<part>/`, `tests/cli/`, `tests/architecture/`.

## Index

- [[#1. Tiers]]
- [[#2. Running]]
- [[#3. Placement]]
  - [[#3.1 unit]]
  - [[#3.2 integration]]
  - [[#3.3 rendering]]
  - [[#3.4 git]]
  - [[#3.5 acceptance]]
  - [[#3.6 scenario (deleted)]]
  - [[#3.7 soak]]
  - [[#3.8 guard]]
- [[#4. Examples]]
- [[#5. Files]]
  - [[#5.1 One file per]]
  - [[#5.2 Tables]]
  - [[#5.3 Tables in the other tiers]]
- [[#6. Edges, fakes and mocks]]
- [[#7. Data]]
- [[#8. How a test is written]]
  - [[#8.1 Where helpers live]]
  - [[#8.2 How tests are named]]
  - [[#8.3 What a conftest.py may hold]]
  - [[#8.4 How an edge fake stays honest]]
- [[#9. Guards]]
  - [[#9.1 The enforcement section]]

## 1. Tiers

| Tier | Subject | Proves | May touch |
|---|---|---|---|
| unit | `domain/`, `application/logic/`, `adapters/`, `kernel/`, `kernel/logic/` | an invariant, a value rule, a state transition, a pure rule, an adapter's translation | nothing: no I/O, no clock (checked by `uses.never` for the pure parts), no fakes; an adapter gets a stub of its `infra/` client |
| integration | `application/controller.py`, with the services behind it | one `Result` variant per path, driven through the controller | the real controller over the real adapters, other modules included, as `bootstrap/` wires them; fakes only for the edges (section 6); files and SQLite in the sandbox folder; real `git` only in a repository in the sandbox |
| rendering | `cli/` | what the terminal output shows for each `Result`; never a business outcome | a fake controller, injected; the real controller's class only as a type, never called |
| git | the adapters that drive git | the code that drives git does to a real repository what it should: worktrees, branches, merges, commits | real `git`, only in a repository the test builds in `tmp_path`; nothing else outside the process |
| acceptance | a command, through `bootstrap/` | a whole command works through the real wiring: arguments in, output and exit code out | the app built by `bootstrap/`; a temporary folder for every path a command reads or writes |
| soak | an adapter or the wiring, under repetition | the code holds up under long or repeated use, with no contention and no leak | real threads and child processes, and real files, git and board in `tmp_path`; nothing outside `tmp_path` |
| guard | the source tree | a rule of the architecture holds | `tests/architecture/` |

`infra/` gets no tier of its own: it wraps outside technology; adapters are tested against a stub of it.

`bootstrap/` gets no tier of its own: it wires the app and holds no rule; it has no test of its own.

> [!NOTE]
> `application/logic/` sits in the application ring but holds pure functions with no port, so it is unit-tested.

## 2. Running

The commands that run the tiers appear here and nowhere else.

- unit, integration, rendering, acceptance, git, guard: `uv run pytest -q -n 4`, which runs the suite on four `pytest-xdist` workers; it does not collect `tests/soak/`
- soak: `uv run pytest tests/soak -q`
- before a release, the random sequences of whole runs and board edits: `nice -n 19 uv run python -m tests.modules.runs.application.services.build_sequences 1 1001`. It runs the seeds from the first number up to the second, about two seconds each, and prints for each that fails its seed, the shortest sequence that still fails and what went wrong. Give it new seeds each time, `TMPDIR` in a folder of its own, and start two at most. A sequence that finds a fault becomes a row of `test_build_sequences.py`, which the normal suite runs with three fixed seeds.

The suite has a time budget: the gate command above stays under 300 s on the maintainer's machine, so it can gate every card. Measured on 2026-12-16, with every test over real code and fakes only at the edges, and the temporary folder in memory (a `tmpfs`; with it on disk, SQLite's writes make the suite many times slower): 15387 tests in 288 s, run on four `pytest-xdist` workers (`-n 4`). If the budget is missed, the levers, in order: fewer `git` processes per runs test (seed refs with `git update-ref` in the template repository); a disk or database fake at the `infra/` client where a profile shows the cost; more `pytest-xdist` workers than four, where the machine has the cores.

The project also ships a linter config, `ruff.toml`, for the rules that are the same in every file (imports sorted and absolute, a return type on public functions, no `print`, no naive datetime, pytest style). What differs by part, such as which imports, names and outside packages a part may use, lives in the profile and is checked by `xarch check`, not in the linter config.

## 3. Placement

Which ring does the subject live in? That is the tier. When it is not obvious, run the litmus tests in the order of the table in section 1. The first one it passes is where the test goes.

A test imports only what the part its folder mirrors may import (architecture.md, section 5), not all that its tier may touch: a test in `tests/modules/<module>/domain/` imports no adapter, though the unit tier tests both. A test in `tests/modules/<module>/application/` mirrors `application/controller.py`, so it imports what the controller may. A tier may name more with `imports.also`, such as the values a test builds its fakes' answers with; `profile check` lists each target the bundled profile does not give as looser.

### 3.1 unit

> [!TIP]
> **Litmus test.** Does it prove a rule, value or transition by building the object and asking it, or by calling a pure function from `logic/`, or by handing an adapter a stub client and checking what it translates, with no port in sight? If yes, it is a unit test. If it needs a port to get an answer, it is an integration test. If it asserts how a port was called, it is testing nothing.

### 3.2 integration

> [!TIP]
> **Litmus test.** Does it drive one use case through its real controller, wired as the program wires it, from the state in `given` with the command in `when`, and assert the `Result` in `then`? If yes, it is an integration test. If it asserts what a fake of `unlit`'s own code holds, it proves the fake: assert the `Result`, or what a real read gives back. If it asserts how a row is stored or read back, it is a unit test of the adapter. If it needs a fake that is not an edge, the fake is the bug.

### 3.3 rendering

> [!TIP]
> **Litmus test.** Does it prove what the terminal output shows for one `Result`, with a fake controller injected, asserting only what is shown and never an exit code? If yes, it is a rendering test. If it asserts what the use case did, or needs the real controller to mean anything, it is an integration test wearing a screen.

### 3.4 git

> [!TIP]
> **Litmus test.** Does it run the real `git` in a repository it builds in a temporary folder, call one adapter that drives git, and assert what the repository holds afterwards (branches, worktrees, commits, files)? If yes, it is a git test. If it hands the adapter a stub in place of git, it is a unit test. If it asserts a business rule of a domain value rather than what the repository holds, it is a unit test. If it runs a command through `bootstrap/`, it is an acceptance test.

### 3.5 acceptance

> [!TIP]
> **Litmus test.** Does it build the app with `bootstrap/`, run one command with its arguments, and assert the parsed output and the exit code? If yes, it is an acceptance test. If it injects a fake controller, it is a rendering test. If it calls a controller directly, it is an integration test.

### 3.6 scenario (deleted)

The scenario tier, `tests/scenario/`, replayed the recordings of the pinned `am` engine through the real wiring, with a scripted stand-in for the agent. Milestone M11 deleted it, with its CI job `scenario` and its pytest and `xarch` settings, on 2026-12-22. The `am` recordings stay as data in `tests/recordings/`, as `am` made them, and are never edited; the runstore, seam and git tests read them. The stand-in agent, `fake_claude.py`, and its tests live in `tests/acceptance/`, beside the acceptance tests that start it. The other sections keep their numbers.

### 3.7 soak

> [!TIP]
> **Litmus test.** Does it run the same work many times or for a long time, from several threads or processes at once, to look for a race, a lock held too long, or a resource that is not given back? If yes, it is a soak test. If one pass proves what it asserts, it is a git or acceptance test.

### 3.8 guard

> [!TIP]
> **Litmus test.** Does it read the source tree and fail on a rule of architecture.md, whatever the app does? If yes, it is a guard. If it runs the app, it is not a guard.

## 4. Examples

One module, `documents`, with a use case `publish` (architecture.md, section 8). Each tier has its test here, holding only what its row allows. Where a tier's cases share a shape, the test is a table (section 5.2).

The guard test is the one example that is a real file: `xarch init` writes it as shown, with the app folder's name in place of `app`.

```python
# unit: tests/modules/documents/application/logic/test_staleness.py
@pytest.mark.parametrize("published_at, now, stale", [
    pytest.param(None, NOW, False, id="a draft is never stale"),
    pytest.param(NOW - timedelta(days=365), NOW, False, id="a document published a year ago is not stale"),
    pytest.param(NOW - timedelta(days=366), NOW, True, id="a document published over a year ago is stale"),
])
def test_is_stale(published_at, now, stale):
    assert is_stale(a_document(published_at=published_at), now) is stale

# an invariant that raises is its own test: tests/modules/documents/domain/test_document.py
def test_a_document_without_a_title_cannot_be_published():
    with pytest.raises(DocumentIncomplete):
        a_document(title="").publish(NOW)

# an adapter's translation: tests/modules/documents/adapters/test_db_document_repo.py
def test_a_row_is_translated_to_a_document():
    session = Mock(get=lambda model, id: DocumentRow(id=A_ID, title="Hello", published_at=None))
    doc = DbDocumentRepo(session).get(A_ID)
    assert (doc.id, doc.title, doc.published_at) == (A_ID, "Hello", None)

# integration: tests/modules/documents/application/test_publish.py (its table is in section 5.2)
"""Use case: publish a document."""

@pytest.mark.parametrize("given, when, then", [
    pytest.param([a_document(title="Hello")], PublishDocument(A_ID), Published(DocumentView(A_ID, "Hello")),
                 id="a document with a title is published"),
    pytest.param([],                          PublishDocument(A_ID), Missing(),
                 id="a document that does not exist is missing"),
    pytest.param([a_document(title="")],      PublishDocument(A_ID), Rejected("The document needs a title."),
                 id="a document without a title is rejected"),
])
def test_publish(given, when, then):
    assert controller(given).publish(when) == then

# rendering: tests/cli/test_publish.py
@pytest.mark.parametrize("result, shown", [
    pytest.param(Published(DocumentView(A_ID, "Hello")), "Published Hello", id="a published document shows its title"),
    pytest.param(Missing(), "No such document", id="a missing document says so"),
    pytest.param(Rejected("The document needs a title."), "The document needs a title.",
                 id="a rejected document shows the reason"),
])
def test_publish(client, result, shown):
    output = client(Mock(publish=lambda cmd: result))(["documents", "publish", str(A_ID)]).output
    assert shown in output

# guard: tests/architecture/test_rules.py (written by `xarch init`)
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).parents[2]


def test_the_architecture_holds():
    check = subprocess.run([sys.executable, "-m", "xarch", "check", "--strict", "--app", str(PROJECT / "app")],
                           capture_output=True, text=True)
    assert check.returncode == 0, check.stdout + check.stderr
```

## 5. Files

### 5.1 One file per

| Tier | One file per | Its cases come from |
|---|---|---|
| unit | domain object or rule | the invariants in the module doc; a rule's cases are a table of its inputs and its answer |
| integration | use case | a Given / When / Then table: a row for every `Result` variant, happy and unhappy |
| rendering | command or page | a table of the `Result` and what is shown, a row for every variant it shows |
| git | adapter that drives git | a table of the repository's starting state, the call and what the repository holds afterwards, a row for every success and every failure git reports |
| acceptance | command group | a table of arguments and the expected envelope and exit code, a row for every success and every failure the command reports |
| soak | resource under test | a table of the number of workers and repetitions and the invariant that must hold at the end (no lost write, one winner, nothing left behind) |
| guard | project, since one test runs every guard | the guards of section 9 |

### 5.2 Tables

A table is the standard way to write tests that share a shape: one test function, one row per case. A use case's test is a table with the columns Given / When / Then, one row per path through it, and it is the integration tier's alone. A unit test proves a rule or a translation, and neither has a Given (section 5.3). The table is the list of scenarios: a row is a scenario, and its `id` is the scenario's name. The example in section 4 is such a table.

| Column | Holds |
|---|---|
| `given` | the state the real stores start with (the cards a board holds, the runs a store recorded, the files of a repository) and what the edges answer (the agent's results, a command's exit code, the time) |
| `when` | the use case's command, from the module's `contract/` |
| `then` | the `Result` variant that comes back |

Every row is a `pytest.param(..., id="<a sentence stating the outcome>")`, and the `id` is the row's name: a bare tuple has none and is reported. The columns are named by the first argument of `parametrize`, so no comment labels them. The rows hold one `then` per `Result` variant at least, happy and unhappy, so a variant with neither a row nor a standalone test is an untested path, and a row whose `then` is not a variant is a missing `Result`.

The body has no `if`, `match`, `try`, `for` or `while`: it arranges from `given`, acts with `when` and asserts `== then`.

> [!TIP]
> **Litmus test.** Can the case be written as the state the real stores start with and what the edges answer, a command, and the `Result` that comes back, with the same body as every other row? If yes, it is a row. If its body needs a branch, a loop or another assertion, it has its own test next to the table.

A case that is not state in, command, `Result` out gets its own standalone test beside the table, named for its outcome (section 8.2). Two cases are typical:

- A fire-only edge port (section 6, `Reexec`) has nothing to put in `given` and nothing to read back: the test asserts the call on a `Mock(spec=<Port>)`. A fire-only port of `unlit`'s own code runs for real, and the test asserts what a real read gives back.
- A `Result` that carries a generated value, such as a fresh id, cannot be written as a value in `then`: the test asserts what it can, such as the title.

When a use case needs the state of more than one port, `given` holds the keyword arguments of the module's `controller(...)` helper (section 8.1), and the body is `controller(**given)`:

```python
# tests/modules/documents/application/test_create.py
"""Use case: create a document."""

@pytest.mark.parametrize("given, when, then", [
    pytest.param(dict(review=Denied("spam")), CreateDocument("Buy now"), Rejected("spam"),
                 id="a title the review denies is rejected"),
])
def test_create(given, when, then):
    assert controller(**given).create(when) == then

def test_a_created_document_comes_back_with_its_title():
    result = controller().create(CreateDocument("Hello"))
    assert isinstance(result, Created) and result.view.title == "Hello"
```

> [!IMPORTANT]
> `xarch check` reads the table from the file, never runs it. The test file `test_<use case>.py` holds a test parametrized over the columns `given`, `when` and `then`, whose rows are literal `pytest.param(...)` calls with an `id`: written in the decorator, or as a list assigned once at the top of the file. A row's `then` is a variant of the use case's union, called or bare, and every variant is the `then` of a row or is named in a standalone test of the file. A branch in the body of the table test is reported (section 9).

### 5.3 Tables in the other tiers

A unit test and a rendering test use the same table when their cases share a shape. Given, When and Then belong to a use case, so their columns are named for what they hold.

- A unit table's columns are the rule's inputs and its answer, as in `test_is_stale`: a row is one input and what the rule says of it.
- A rendering table's columns are the `Result` and what the user sees, the page or the terminal output. Only what is shown is asserted: no status-code or exit-code column, since what the use case decided is the `Result`'s to say.

The same rules hold: every row is a `pytest.param` with an `id` that states the outcome, the body has no branch, and a test whose case does not share the shape, such as an invariant that raises, stands alone.

## 6. Edges, fakes and mocks

A test runs real code. A port is filled by its production adapter, built by `bootstrap/`, unless the port is an **edge**: one whose production adapter does nothing but reach the outside world.

| The port reaches | Stand-in | Examples |
|---|---|---|
| the outside world, and answers, or passes time (an edge the code under test depends on) | a fake in `tests/fakes/`, named `Fake<Port>`, one per port, scripted by the test | `ProcessLauncher`, `ProbeRunner`, `Detacher`, `CommandRunner`, `GitPort`, `Polls`, `Processes`, `Clock`, `IdSource`, `Sleeper` (its fake moves the fake clock) |
| the outside world, only fired, with nothing to read back | `Mock(spec=<Port>)`, asserting the call and its payload | `Reexec` |
| disk or SQLite | the production adapter, over files and databases in the sandbox folder. `/proc` and `/sys` are folders under a root (`Settings.host_root`, `/` in production): a test writes the files it needs (`proc/meminfo`, `proc/pressure/memory`, ...) into its sandbox and the production reader reads them, so no fake is added | `DiskFiles`, `DbCardRepo`, `DbStatusReader`, `FolderHostReader` |
| `unlit`'s own code (another module's controller, a service, the graph runner) | the production adapter over the real thing | `WorkflowSubtaskWalker`, `RunstoreRunRecords` (adapters of `runs`, in `unlit/modules/runs/adapters/`), `BoardModuleBoard` |

> [!TIP]
> **Litmus test.** Does the production adapter of this port do anything but call the outside world (start a process, run `git`, read the clock, sleep, draw a random id)? If it does, the port is `unlit`'s own code: run it. If it does not, it is an edge: fake it. Disk and SQLite are the outside world too, but they are fast in the sandbox, so they are real.

An edge fake is scripted, not modelled: it answers what the test gives it and records what it was asked. It holds none of `unlit`'s rules, so it has nothing to drift from. `tests/fakes/` holds the edge fakes, the scripted agent the process launcher plays (`scripted_agent.py`), and `edges.py`, which hands them to `bootstrap/`; it holds nothing else, and `tests/architecture/test_fakes_are_edges.py` fails on any other fake.

A failure of the outside world is injected at the edge: a fake edge scripted to fail; else a real condition in the sandbox (a missing file, a held lock); else, in the adapter's unit test, a stub of its `infra/` client.

**One exception: a guard against a mistake in our own code** (owner, 2026-12-30). Some code promises that a run goes on, or cleans up, even when a part of `unlit` itself breaks. To prove such a guard, and for nothing else, a test may make one method of a real part raise. All of this holds:

- No real condition causes the error. Where one exists, the test uses it.
- One method is replaced, on the real object `bootstrap/` or the test's helper builds, and it only raises. It may first do its real work. It answers nothing made up.
- The test names the guard it proves, in its name, and fails when that guard is taken out.

It covers these six tests. A new one is added to this list.

| Test, in `tests/modules/resources/application/` | The guard |
|---|---|
| `services/test_line_service_faults.py::test_a_mistake_in_the_count_counts_nobody_and_is_named` | a broken line counts nobody and stops no claim |
| `services/test_line_service_faults.py::test_a_mistake_in_taking_a_ticket_answers_no_place_and_leaves_none_behind` | the same, for a new place |
| `services/test_line_service_faults.py::test_a_mistake_while_a_named_place_is_refused_gives_that_place_up` | the same, for a place already held |
| `services/test_line_service_faults.py::test_a_mistake_in_dropping_a_ticket_is_no_error_of_leave` | leaving the line never raises |
| `test_claim_slot_line.py::test_a_claim_that_fails_after_its_refusal_leaves_no_place_behind` | a claim that breaks leaves no place behind |
| `test_claim_slot_line.py::test_a_claim_that_fails_keeps_the_place_it_named` | a claim that breaks gives up only a place it took itself |

## 7. Data

A test builds the state it needs, so the reader sees all of it: in an integration test it is the `given` column of its table, row by row. No tier runs a shared seed.

| Tier | Where its data comes from |
|---|---|
| unit | built in the test; a rule's inputs are the columns of its table |
| integration | the `given` column: what the real stores hold, written through the real controllers or ports by the module's `wired(...)` helper, and what the edges answer; a builder per aggregate for the common shape, never a shared dataset |
| rendering | none: the `result` column is what the fake controller returns |
| git | repositories built by the test in `tmp_path`, and the module's domain values built by the test to hand to the adapter; never the repository's own files |
| acceptance | files written into `tmp_path` by the test; never the repository's own files |
| soak | built by the test in `tmp_path`; never shared with another test |
| guard | none |

> [!NOTE]
> The seed is product code. It lives in `bootstrap/`, the only part that sees every module, and the demo environment runs it.

## 8. How a test is written

The tier says where a test goes. This section says how one is written: where its helpers live, how it is named, what a `conftest.py` may hold and how an edge fake stays honest.

### 8.1 Where helpers live

| Helper | Lives in | What it is |
|---|---|---|
| builders, such as `a_document(...)` | `tests/modules/<module>/builders.py` | one builder per aggregate, each argument defaulted so a test names only what it cares about; the constants a test does not care about (`NOW`, `A_ID`) live beside them |
| `wired(...)` and `controller(...)` | `tests/modules/<module>/application/wired.py` | `wired(**given)` builds the real app over fake edges (`wired_app`), writes the starting state of `given` through the real controllers and ports, and returns the controller with what a test reads after the call; `controller(**given)` is its controller alone |
| `client` | `tests/cli/conftest.py` | a fixture that builds the entry point around the fake controller it is given |
| edge fakes, `fake_edges`, `wired_app`, `SANDBOX` | `tests/fakes/` | one fake per edge port (section 6), and the bundle that hands them to `bootstrap/` |
| `wait_until(...)` | `tests/modules/runstore/wait.py` | the one wall-clock wait of the tests: polls a condition until it holds, fails with a message after a timeout that only expires on failure; any other wait uses a `join` or `Event.wait`, and no test asserts on elapsed time (`tests/architecture/test_no_wall_clock.py`) |

```python
# tests/modules/documents/builders.py
NOW = datetime(2026, 1, 1)
A_ID = DocumentId(UUID(int=1))

def a_document(id: DocumentId = A_ID, title: str = "Hello", published_at: datetime | None = None) -> Document:
    return Document(id, title, published_at)

# tests/modules/documents/application/wired.py
@dataclass(frozen=True)
class Wired:
    documents: DocumentController
    app: App

def wired(repo: Iterable[Document] = (), review: Allowed | Denied = Allowed(), now: datetime = NOW) -> Wired:
    # the real app as bootstrap/ wires it; the clock is the one edge this module reads
    app = wired_app(fake_edges(clock=FakeClock(now)))
    # each argument is a start state, written through the real stores and controllers in the sandbox
    for document in repo:
        app.ports.documents.repo.add(document)
    app.moderation.set_review(review)
    return Wired(app.documents, app)

def controller(repo: Iterable[Document] = (), review: Allowed | Denied = Allowed(), now: datetime = NOW) -> DocumentController:
    return wired(repo, review, now).documents

# tests/cli/conftest.py
@pytest.fixture
def client():
    def build(controller: DocumentController):
        cli = Typer()
        cli.add_typer(documents_commands.app, name="documents")
        # the command gets the fake controller
        return partial(CliRunner().invoke, cli, obj=App(cli=cli, documents=controller))
    return build
```

> [!NOTE]
> `controller` is a plain function, not a fixture, so the test calls it directly. A test of one store passes its `given` as the first argument, `controller(given)`, and a test of several passes `controller(**given)`, so both forms of section 5.2 read the same. `bootstrap/` builds the service of architecture.md, section 8.4, `DocumentService(repo, review, clock)`, over the real `DbDocumentRepo` and `ModerationContentReview` and the fake clock; `wired(...)` returns the app too, so a test can read the real stores after the call.

### 8.2 How tests are named

A test file is `test_<subject>.py`, in the folder that mirrors the subject's path in the app. What a test function is called depends on whether it is a table or stands alone.

- A table test is named for the use case or the rule it covers: `test_publish`, `test_is_stale`. The outcome is in the rows: each row's `id` is a sentence that states it, and pytest reports the row as `test_publish[a document without a title is rejected]`.
- A standalone test is named for its outcome, never for the method under test.

```python
def test_publish(given, when, then): ...                    # a table: the use case; every row's id states an outcome
def test_a_created_document_comes_back_with_its_title(): ...   # standalone: the outcome
def test_create(): ...                                      # standalone, and the method under test: never
```

> [!TIP]
> **Litmus test.** When the test fails, does its report tell what broke without opening the file? If yes, it states an outcome: the row's `id` for a table, the name for a standalone test. If it only names the method under test, it says what was called, not what should be true.

### 8.3 What a conftest.py may hold

A `conftest.py` holds fixtures that build things, such as a client. It never holds data, a shared seed or a fake's state. A test folder that needs one has one, beside its tests, and there is no catch-all at the root of `tests/`.

> [!IMPORTANT]
> A `conftest.py` that holds data or a fake's state is the shared seed of section 7 under another name, and a test could no longer show all the state it depends on.

### 8.4 How an edge fake stays honest

An edge fake is checked three ways. `xarch check` requires it to exist for every edge port that is read. The type checker checks its shape: `Edges` in `bootstrap/` types each field with its port. And it is scripted, not modelled: the answer comes from the test, so the fake has no behaviour of its own to drift. What the real edge does with the same call is the subject of the adapter's own test (the `git` tier for `GitCli`, the unit tier for the others).

## 9. Guards

`xarch check` runs every guard below on the app and on `tests/`. `xarch init` writes the guard test, `tests/architecture/test_rules.py` (section 4): it runs `xarch check --strict` on the app, and it is what runs every guard with the project's test suite, so a broken rule fails the build. `xarch check` can also run in CI or in a pre-commit hook. The ones named for a key of the architecture file follow from it; the others are switched on by name in its `guards`.

- `structure`: every folder and file of the layout exists, in the app and in every `modules/<name>/`.
- `may-import`: every import between parts is one that the `imports.may` of the importing part allows (architecture.md, section 5).
- `libraries`: a part imports only the outside packages listed for it (`domain/`: pydantic; `adapters/`: sqlmodel, pygents, grafo; `infra/`: sqlmodel; `cli/`: typer; `bootstrap/`: sqlmodel, typer; `kernel/`: pydantic); the standard library is always allowed, and tests are not checked.
- `never-use`: a part neither imports nor uses by name what its `uses.never` list names (`domain/`, `application/logic/`, `application/ports/`, `kernel/` and `kernel/logic/`: `datetime.datetime.now`, `datetime.datetime.utcnow`, `datetime.datetime.today`, `datetime.date.today`, `time.time`, `time.time_ns`, `time.monotonic`, `time.perf_counter`, `builtins.open`, `builtins.print`, `builtins.input`, `sys.stdin`, `sys.stdout`, `sys.stderr`, `os.environ`, `os.getenv`, `socket`, `subprocess`, `sqlite3`, `urllib`, `http`, `shutil`, `pathlib.Path.cwd`, `pathlib.Path.absolute`, `os.getcwd`, `os.path.abspath`, `os.path.realpath`, `pathlib.Path.resolve`, `pathlib.Path.home`, `pathlib.Path.expanduser`, `os.path.expanduser`, `os.getcwdb`, `os.chdir`; `application/services/`, `application/controller.py` and `adapters/`: `pathlib.Path.cwd`, `pathlib.Path.absolute`, `pathlib.Path.resolve`, `pathlib.Path.home`, `pathlib.Path.expanduser`, `os.getcwd`, `os.getcwdb`, `os.chdir`, `os.path.abspath`, `os.path.realpath`, `os.path.expanduser`, `.absolute()`, `.resolve()`, `.expanduser()`, `.chdir()`, `os.environ`, `os.getenv`; `contract/`: `datetime.datetime.now`, `datetime.datetime.utcnow`, `datetime.datetime.today`, `datetime.date.today`, `time.time`, `time.time_ns`, `time.monotonic`, `time.perf_counter`, `builtins.open`, `builtins.print`, `builtins.input`, `sys.stdin`, `sys.stdout`, `sys.stderr`, `os.environ`, `os.getenv`, `socket`, `subprocess`, `sqlite3`, `urllib`, `http`, `shutil`, `pathlib.Path.cwd`, `pathlib.Path.absolute`, `os.getcwd`, `os.path.abspath`, `os.path.realpath`, `pathlib.Path.resolve`, `pathlib.Path.home`, `pathlib.Path.expanduser`, `os.path.expanduser`, `os.getcwdb`, `os.chdir`, `typing.Any`; `infra/` and `cli/`: `os.environ`, `os.getenv`), and neither do the unit tests of those parts. It catches what is written in the part's own files, through their imports and aliases, and a method written `.name()` called on anything but the object itself and what it holds; not a name reached through a variable or `getattr`, nor I/O done on the part's behalf elsewhere.
- `tiers`: a test lives in the folder that mirrors its subject in the app, and imports only that part and what it may import (a test in a folder that mirrors no part, its tier's subject and what that may import); only a test whose tier tests `application/ports/` imports the fakes in `tests/fakes/`; it imports no other test file.
- `types-only`: a rendering test uses `application/controller.py` only as a type: it may import it and annotate with it, and never calls it.
- `test tree`: every folder below `tests/modules/` mirrors a folder of the app.
- `cycles`: no `modules/<name>/` imports from another that imports, directly or through others, from it; each group of them that import each other is reported once, with the dependencies to cut and their imports.
- `must-import`: every file of `adapters/` imports from `infra/`, any module's `contract/`, or an outside package, or reaches one through a file of its own part; a package file and a file with no code of its own are exempt.
- `holds`: a file of `domain/`, `application/ports/`, `application/services/`, `application/controller.py` and `adapters/` defines classes, never a public function at the top level; a file of `application/logic/` and `kernel/logic/` defines functions, never a class (a private one too) but exceptions and the records its functions return; listed in the enforcement section, and fails `check --strict` only.
- `immutable`: every record of `application/logic/` and `kernel/logic/` is an immutable record, as the Python data file marks one; listed in the enforcement section, and fails `check --strict` only.
- `names`: every class of `application/services/` is named `*Service`.
- `names`: every class of `application/controller.py` is named `*Controller`.
- `built-by`: only code of `bootstrap/` builds a class of `application/services/`; tests are not read.
- `built-by`: only code of `bootstrap/` builds a class of `application/controller.py`; tests are not read.
- `built-by`: only code of `bootstrap/` builds a class of `adapters/`; tests are not read.
- `package-only`: `contract/` is imported as a package, never by its files, from outside it.
- `scenario-coverage`: every variant of a union named `<Name>Result` in `contract/` is the `then` of a row of the table (columns `given`, `when`, `then`) in `test_<name>.py` among the integration tests (section 5.2), or is named by a standalone test of that file; every row is a `pytest.param` with an `id`, and a table test has no `if`, `match`, `try`, `for` or `while` statement and no `if` expression.
- `no-comments`: no `#` comments in the app or its tests; docstrings and tool directives (`# type: ignore`, `# noqa`, `# pragma:`) stay.
- `closed-tree`: every Python file of the app lies in a part, or is the package file (`__init__.py`) of a folder of the layout.
- `stand-ins`: every `Protocol` in `application/ports/` is fire-only (every method returns `None`) or read (any method returns a value), each method annotated; every read port `<Port>` has a fake `Fake<Port>` in `tests/fakes/`; only the ports the profile lists as edges need a fake; a read port that is not an edge has none, and is never mocked; and every mock in the integration tests names what it stands in for, `Mock(spec=<Port>)` (or, from a fixture, `mocker.Mock(spec=<Port>)`), never a read port (section 6).
- `no-duplicates`: no two functions of the app have the same code, names and formatting aside, when each holds at least 4 statements; tests are not compared.
- `no-twins`: no two public classes in parts of different names declare the same fields in the same order, when each declares at least 3; types and defaults aside, tests not read. Nor is one a copy of another that renames some of its fields (from 3 fields: more than half of its names kept in place, and each renamed field's type), or that keeps at least half of its fields in its order (from 3 fields).
- `dead-code`: every `Protocol` in `application/ports/` is named by another file of the app, and every fake in `tests/fakes/` by a test; the wiring and re-exports do not count. A file of a part with a tier that no test of that tier reaches, directly or through files of parts of the same tier, is listed in the enforcement section, and fails `check --strict` only.
- `pass-through`: a method of `application/services/`, `application/controller.py` and `adapters/` whose whole body forwards to one call on a collaborator, or returns an attribute of what that call answers, is listed in the enforcement section, and fails `check --strict` only.
- `no-callbacks`: no function of `domain/` and `application/logic/` calls a parameter annotated as a callable: it is handed values, never a way to fetch them.
- `private-imports`: no file of the app or its tests imports a name that starts with `_` from another file of them.

One line per guard. A guard the project adds itself is a check of its own under `tests/architecture/`, written up from `artifacts/guards/_template.md`.

### 9.1 The enforcement section

After the violations, `xarch check` prints an `enforcement` section: the state of its own enforcement, so that a clean check reached by weakening it shows. It names the profile in force, a bundled one or a custom file with the bundled profile it most resembles (the one sharing the most parts), and the guards it leaves off; for a custom file, every way it is looser than that profile: an `imports.may` target or an `imports.libraries` package added to a part, a `types_only` mark dropped from an entry of a part's `imports.may`, an `imports.must` target added to a part or the key dropped, a `uses.never` name dropped, a part newly marked `untested`, a part redefined without the `litmus` the bundled profile gives it, a tier that lost an `imports.types_only` part or its `uses.apply_never`, a target a tier's tests may also import (`imports.also`), a name dropped from `testing.skips`, a file of `files` no longer `pinned`, a name `reserved` no longer holds, a public name `guards.dead-code.known` accepts as only the tests', a part `guards.no-twins.translated` lists. Then the pairs of classes `no-twins` accepts as translations, each with the function that translates; the Python files of the app that no part and no folder of the layout governs, which no check reads; the files `xarch init` writes that are missing, or, for a pinned one such as the guard test, changed from what `init` would write now; the tests skipped or expected to fail; the dynamic imports (`importlib.import_module`, `__import__`), whose targets the import rules cannot see; and the checks met to the letter only, as `weak`: a fake that does not define every method its port declares, a `Result` variant credited to a standalone test whose body holds no `assert`, and what the guards of section 9 list without failing (`holds`, `immutable`, `pass-through`, and `dead-code`'s untested files and names only the tests use, but those `guards.dead-code.known` accepts, which it names apart). `xarch check --format json` gives the same as one JSON document.

The section never changes the exit code. `xarch check --strict` fails on every finding in it except the guards that the bundled profile in force, or the one a custom profile is compared with, also leaves off (none here), and except the ways a custom profile is looser, which are information, but for a part left without the `litmus` the bundled profile gives it, which fails too. The guard test runs `xarch check --strict`, since a fresh project has no such finding, so a weak finding fails the build as a violation does; it is pinned, so editing it is itself reported.
