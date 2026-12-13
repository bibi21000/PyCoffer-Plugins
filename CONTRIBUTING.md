# Contributing a plugin

Thank you for adding a plugin. The development and the documentation are in **English**
(code, comments, docstrings, README, issues and pull requests).

## Process

1. Fork the repository.
2. Create your plugin: `python manage.py new <name>` (see the [README](README.md)).
3. Develop it (alone or with an AI assistant, using the `PLUGIN.md` of the plugin).
4. Make the checks pass from `plugins/<name>/`:
   ```bash
   pip install -e ".[test]"
   pytest
   ruff check .
   ```
5. Open a pull request which changes **only** `plugins/<name>/`.

## Checklist for the pull request

- [ ] The plugin is in its own directory and works alone (no dependency on another plugin
      of this repository).
- [ ] The name is unique and is not the name of a PyCoffer plugin or command.
- [ ] `tests/test_plugin.py::test_contract` is present and passes (it runs on `bank` and
      `store` coffers).
- [ ] Every public feature is tested, including the error cases, and the tests touch neither
      the real home directory, nor the network, nor real hardware.
- [ ] `ruff check .` is clean; the code runs on Python 3.9 to 3.13, on Linux, macOS and
      Windows (or states clearly the platforms it supports).
- [ ] The `README.md` of the plugin describes what it does, what it stores, what is secret,
      and its limits.
- [ ] No secret, key or real personal data in the code, the tests or the documentation.
- [ ] Nothing is logged or printed which is a secret, a content or the name of an entry of
      the coffer.
- [ ] No network access, unless it is the purpose of the plugin and it is documented,
      opt-in, and uses TLS with a timeout.
- [ ] The dependencies are few, justified, and have a lower bound.

## Rules of the repository

- A plugin is maintained by its author. A plugin which stops working with a release of
  PyCoffer, or which is found to be unsafe, can be removed.
- A pull request which modifies `__skel__`, `PLUGIN.md`, `manage.py` or the workflows is a
  change of the tooling: it must keep `tests-repository` green, and the generated plugin
  must still pass the validation.
