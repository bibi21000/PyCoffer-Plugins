# PyCoffer plugin — brief for an AI developer

> **How to use this file (for the human).**
> Fill in the last section, **"User request"**, then give the whole file to your AI assistant
> (together with the content of the plugin directory it sits in). Everything above that
> section is fixed instructions: do not remove it.
>
> `manage.py new <name>` copies this file into the plugin directory and fills in the
> project identity below. In the template at the root of the repository the identity
> fields are still `{{PLACEHOLDERS}}`.

---

## 1. Your task

You are a senior Python developer. Develop the PyCoffer plugin described in
**"User request"** (last section of this file), inside the current plugin directory, in
English (code, comments, docstrings, documentation, commit-style messages).

Work only in the plugin directory (the one that contains this file). Do not modify any
other directory of the repository, and do not modify PyCoffer itself.

The result must be finished work: a working plugin, tests that pass, documentation, and a
short report (section 9).

## 2. Project identity

| | |
|---|---|
| Plugin name (entry point, used in `coffer.plugin("<name>")` and in profiles) | `{{NAME}}` |
| Python package | `{{PACKAGE}}` (in `src/{{PACKAGE}}/`) |
| Distribution name on PyPI | `{{DIST}}` |
| Main class | `{{CLASS}}` in `src/{{PACKAGE}}/plugin.py` |
| One-line description | {{DESCRIPTION}} |
| Author | {{AUTHOR}} |

The directory already contains a **working skeleton** (a small `file` plugin which stores
named values): `pyproject.toml`, `README.md`, `src/{{PACKAGE}}/` and `tests/`. Start from it:
keep what is useful (structure, entry point, contract test, CLI pattern), remove what is not
(the sample entries, the profile step, the command line if the plugin needs none), and
replace the sample logic with the plugin described in the user request.

Never rename the entry point `{{NAME}}`, the package or the distribution: other people may
already refer to them.

## 3. What PyCoffer is

[PyCoffer](https://github.com/bibi21000/PyCoffer) is a Python library to keep confidential
data in an encrypted **coffer**: a single file, encrypted and compressed, which can hold
files and plugin data. A coffer is opened like a file (`pycoffer.open(...)`, mode `"rb"`,
`"wb"`, `"ab"`) and used as a context manager. The coffer types to support are `bank` and
`store` (the real ones). Two other types, `market` and `null`, are insecure and only exist
for tests: never use them in the documentation or as a requirement.

A **plugin** adds a feature to a coffer (import data of an application, synchronise files,
store structured data, ...). Plugins are found through Python entry points, in the group
`cofferfile.plugin`:

```toml
[project.entry-points."cofferfile.plugin"]
{{NAME}} = "{{PACKAGE}}.plugin:{{CLASS}}"
```

and used like this:

```python
with pycoffer.open("my.coffer", "ab", ...) as coffer, coffer.plugin("{{NAME}}") as plg:
    plg.do_something()
```

`Coffer.plugin(name)` finds the entry point, checks that the class is a subclass of
`pycoffer.plugins.Plugin` with a known category, **creates it without any argument**
(`{{CLASS}}()`), prepares it according to its category (section 5), yields it, and finishes
the job when the `with` block ends. Exactly one entry point must match the name: a name
already used by another installed plugin makes both unusable.

## 4. Files

| File | Rule |
|---|---|
| `pyproject.toml` | Edit: version, dependencies, classifiers, keywords. Keep the build backend, the entry point, the `[tool.pytest.ini_options]` section (`-p pycoffer.pytest_plugin`) and the ruff settings. |
| `src/{{PACKAGE}}/plugin.py` | The plugin class. |
| `src/{{PACKAGE}}/plugin_cli.py` | The command line (only if the plugin has one). Delete the file and the `CliInterface` base if not. |
| `tests/test_plugin.py` | Keep `test_contract` **unchanged**. Replace the other tests with yours. Add other test files if useful. |
| `README.md` | Rewrite for the real plugin: purpose, install, Python usage, command line, what is stored, security notes, limits. |
| `PLUGIN.md` | This file. Do not edit it, except the user request if the human asks you to. |

Python 3.9 is the minimum supported version: no `match`, no `X | Y` in runtime annotations,
no 3.10+ only library features.

## 5. The plugin API

Everything is in `pycoffer.plugins`. A plugin inherits **one** category class, plus optional
interfaces.

### 5.1 Categories

| Category class | Use when | What PyCoffer does |
|---|---|---|
| `FilePlugin` | The plugin keeps structured data in the coffer (the most common case). | Loads a store before the `with` block, writes it back after it if `modified` is true. |
| `CofferPlugin` | The plugin reads or writes files in the coffer itself (import, export, synchronisation). | Gives the coffer in `self.coffer_file`; flushes the coffer after the block if `modified` is true. |
| `OtherPlugin` | The plugin only needs the encryption layer, outside the coffer (for example to encrypt files on disk). | Sets `self.crypt_open`, a function to open an encrypted file. |
| `AuthPlugin` | The plugin gives a new way to authorise access (keys, hardware token). Rare. | Class method `authorize(config)`. |

Choose the simplest category that does the job, and say why in the report.

### 5.2 `FilePlugin`

```python
class MyPlugin(FilePlugin):
    desc = "Short description"          # required, not the default "Description"
    arcname = ".plugins/myplugin"       # required: unique file name in '.plugins/'
    store_classes = (MyInfo,)           # EVERY class you put in the store

    def __init__(self):                 # no argument
        super().__init__()
        self.store = {}

    def store_load(self, data):         # data is None if the store does not exist yet
        ...                             # validate it, assign it, then:
        self._modified = False

    def store_dump(self):               # return the object to write
        self._modified = False
        return self.store
```

- The store is a pickle, but it is **loaded through an allow-list**: only the builtin types
  (`dict`, `list`, `tuple`, `set`, `str`, `bytes`, `int`, `float`, `bool`, ...), `datetime`
  types, `OrderedDict`, `Decimal`, `PluginInfo` and the classes in `store_classes` can be
  loaded. A class which is not declared there is **refused when reading back**. Store
  module-level classes only (no lambda, no local class, no function).
- Data classes derive from `PluginInfo` (`name`, `ctime`, `mtime`). Keep a public class
  (without the secrets) and a private one if you want to list entries without exposing
  secrets (see `to_public()` in the PyCoffer `password` plugin).
- Set `self._modified = True` in every method that changes the store. The `modified`
  property is what PyCoffer reads. Do not write the store when nothing changed.
- `store_load` receives data **from a file that may have been tampered with**: check types
  and shapes, raise `ValueError` on anything unexpected.
- Optional human-readable manifest: set `manifest = True` and implement `manifest_data()`
  (a JSON-serialisable dict). The manifest is a plain JSON file stored next to the store
  (`<arcname>.json`), meant to stay readable by a human even decades later: never put
  secrets in it.
- **Locking: the coffer is locked during the whole `with` block.** Never call the coffer
  (`read`, `write`, `getmembers`, `pickle_load`, ...) from inside a `FilePlugin`: it
  deadlocks. Receive data as arguments, return data to the caller.

### 5.3 `CofferPlugin`

```python
class MyPlugin(CofferPlugin):
    desc = "Short description"

    def run(self, coffer):              # optional entry point
        ...
```

- `self.coffer_file` is the open `Coffer`. No lock is held by the plugin machinery.
- Use the **public API of the coffer**: `write(data, arcname)`, `read(arcname)`,
  `add(filename, arcname, replace=True)`, `extract(arcname, path)`, `delete(arcname)`,
  `getmembers()`, `file(arcname, mode)`, `pickle_dump` / `pickle_load(arcname, allowed=...)`.
  Methods starting with an underscore are internal and may change at any release: do not use
  them (some built-in plugins do, because they live inside PyCoffer; you do not).
- Set `self._modified = True` after changing the coffer.
- The coffer must be opened in a mode that allows what you do (`"ab"` to write, `"rb"` to
  read). Fail with a clear error, never silently.

### 5.4 Optional interfaces

- **`CliInterface`**: `cli()` is a class method returning a `click` group. The groups of all
  installed plugins are merged (`click.CommandCollection`) into the `pycoffer` command, so
  the names of your top-level sub-group and commands must be specific to the plugin. Follow
  the skeleton: `{{PACKAGE}}/plugin_cli.py`, loaded lazily inside `cli()`, using
  `pycoffer.main_lib` (`opt_configuration`, `opt_coffer`, `open_coffer(conf, coffer, "r" | "a")`).
  **`cli()` runs every time the `pycoffer` command starts: it must be fast and must never
  raise, otherwise it breaks the command line of every user.** Read-only commands open the
  coffer in `"r"`.
- **`ProfileInterface`**: lets the plugin be a step of a profile (a YAML list of steps run
  on a coffer). Set `profile_params` (name → help text), `profile_required`, `profile_mode`
  (`"r"` if the plugin never changes the coffer, else `"a"`) and implement
  `profile_run(self, dry=False, **params)` which returns a list of lines. With `dry=True`
  nothing may be changed.
- **`ConfigInterface`**, **`AuthInterface`**: only for authentication plugins.

## 6. Rules

These rules are not negotiable. If the user request needs you to break one, **do not break
it**: implement what is possible and explain the conflict in your report.

### Security and privacy

1. The data of a coffer is confidential. **Never log, print or put in an exception message**
   a secret, a key, a file content, or the name of an entry or of a file of the coffer.
   Counts and generic messages only.
2. **No network access** unless the user request explicitly requires it. No telemetry, no
   update check, no download. If a network call is required, make it explicit, opt-in,
   with timeouts, TLS verification on and no secret in a URL.
3. Do not use `pickle`, `dill`, `marshal`, `eval`, `exec`, `yaml.load` (use `safe_load`) or
   `subprocess` with `shell=True` on data that comes from a coffer or from a user. Use the
   allow-listed store (`store_classes`) for structured data.
4. Never accept a secret as a command-line argument without an alternative: it is visible in
   the process list and in the shell history. Prompt for it with `click.option(...,
   prompt=True, hide_input=True)` and document it.
5. Validate every path coming from a coffer before writing to disk (no absolute path, no
   `..`, no symlink traversal). Create the files that hold secrets with mode `0o600`.
6. Never write a secret in the manifest, in the README, in a test fixture that looks real,
   or in the logs. Test data is obviously fake.
7. Never weaken the security of the coffer: do not store keys next to the coffer, do not
   cache decrypted data on disk, do not bypass the restricted loader.
8. Read-only operations must not modify the coffer.

### Quality

1. Python 3.9+, cross-platform (Linux, macOS, Windows): use `os.path` / `pathlib`, no shell
   commands, no assumption about the OS (if a feature is OS specific, detect the OS and
   fail clearly elsewhere).
2. Importing the plugin must be cheap and have no side effect (no file access, no network,
   no heavy import at module level: import optional libraries inside the method that needs
   them).
3. As few dependencies as possible, each with a lower bound, in `pyproject.toml`. Do not add
   a dependency for something the standard library does.
4. Public methods have docstrings; errors are explicit (`ValueError`, `KeyError`,
   `FileNotFoundError`, ... with a helpful message that respects rule 1 of the security
   section).
5. Code style: `ruff check .` must report nothing with the settings of `pyproject.toml`.
6. Keep it simple: no abstraction, option or feature the user did not ask for.

## 7. Tests

- PyCoffer provides the fixtures in `pycoffer.pytest_plugin`, enabled by the
  `-p pycoffer.pytest_plugin` option of `pyproject.toml`:

  | Fixture | What it gives |
  |---|---|
  | `plugin_contract` | `plugin_contract("{{NAME}}")` fails the test with **every** contract violation: entry point, base class, category, `desc`, `arcname`, `store_classes`, store round trip through the restricted loader (on every type of `coffer_type`), data isolation (hostile globals and other plugins' data classes refused by the loader, store confined to its own `arcname`, no handle on the coffer), `cli()`, profile parameters. |
  | `plugin_isolation` | `plugin_isolation("{{NAME}}")` checks only the data isolation: the loader of the plugin (`store_allowed`) refuses `os.system`, `eval` and the data classes of the other plugins (unless they are declared in `store_classes`), the plugin writes only under its own `arcname`, and its instances get no handle on the coffer. Also available without pytest: `pycoffer.pytest_plugin.validate_plugin_isolation(name)`. |
  | `coffer_env` | A real, empty coffer in a temporary directory, of the first type of `coffer_type`. `coffer_env.open("ab")` opens it (`"wb"` creates, `"ab"` modifies, `"rb"` reads). `coffer_env.conffile` is the path of its private configuration file (for the CLI: `-c <conffile> -f test`), `coffer_env.location` the coffer file, `coffer_env.type` its type. |
  | `coffer_type` | A tuple of coffer types, `("bank", "store")` by default. `plugin_contract` checks all of them, `coffer_env` uses the first one. The skeleton overrides it with `params=["bank", "store"]` so that every test runs on both types: keep that override. |
  | `coffer_open` | A coffer created and already opened for writing (`"wb"`), closed after the test. |
  | `random_path`, `random_name` | A temporary directory, a random file name. |

- `tests/test_plugin.py::test_contract` must pass and must not be removed or weakened.
- Test the behaviour, not the implementation: the round trip (write in a coffer, close, read
  back), every public method, the error cases, the command line (`click.testing.CliRunner`),
  the profile step (including `dry=True`), and that a read-only open does not change the
  coffer.
- Tests never touch the real home directory, the real network, the real clipboard or real
  hardware: use `random_path` / `tmp_path`, build fake data, mock the rest. A test that needs
  something unavailable on some platform is skipped with a reason (`pytest.mark.skipif`).
- Aim at covering every line of the plugin (`pytest --cov={{PACKAGE}}`).

## 8. Definition of done

Run these from the plugin directory and fix everything until they are clean:

```bash
pip install -e ".[test]"
pytest
ruff check .
```

Then check that:

- the plugin appears in `pycoffer --help` if it has a command line;
- `README.md` describes the real plugin (no sample text left from the skeleton);
- the version in `pyproject.toml` and in `src/{{PACKAGE}}/__init__.py` is `0.1.0` for a new
  plugin;
- no file outside the plugin directory has been modified.

## 9. Your final report

End your work with a short report, in this order:

1. **What was built**: the category chosen (and why), the public API, the commands, the profile
   parameters.
2. **What is stored** in the coffer and what is secret.
3. **Rules and requests that conflict**, and what you did about it.
4. **Assumptions** you made where the request was open, and **questions** for the human.
5. **Results** of `pytest` and `ruff check .` (the real output summary, not a promise).

---

# User request

> Replace this block with your request (in English if possible), keep it precise, and give
> the whole file to the AI. Delete the instructions in italics.

### What the plugin must do

*Describe the purpose and the behaviour: what is imported, exported, stored or computed,
from where, and in which cases it must fail.*

### Data

*Which data does it handle? Which of them are secret? What is their format and their size
(a few entries, thousands of files, ...)?*

### Platforms and dependencies

*Linux, macOS, Windows? Is a particular application, library or hardware required? Is any
network access allowed (and which)?*

### Interfaces

*Python API only, or also a command line (which commands and options), or also a step of a
profile (which parameters)?*

### Other constraints

*Anything else: naming, limits, behaviour on error, compatibility, examples of the expected
input and output.*
