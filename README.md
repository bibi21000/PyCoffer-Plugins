# PyCoffer-Plugins

Plugins for [PyCoffer](https://github.com/bibi21000/PyCoffer), developed by third parties.

PyCoffer keeps confidential data in an encrypted coffer. A plugin adds a feature to it
(import the data of an application, synchronise files, store structured data, ...). Every
plugin of this repository is a standalone Python package in its own directory.

> **Security.** A plugin runs with full access to the content of every coffer it is used
> on. The plugins of this repository are written by third parties: **read the code of a
> plugin before you install it**, as you would for any software that handles your secrets.

## Layout

```
PyCoffer-Plugins/
├── plugins/             one directory per plugin (own pyproject.toml, src/, tests/)
│   └── <name>/
├── __skel__/            the template of a plugin: pyproject.toml, src/, tests/
├── PLUGIN.md            the brief to give to an AI assistant to develop a plugin
├── manage.py            creates a plugin from the template
├── tests/               tests of manage.py
└── .github/workflows/   the CI
```

## Create a plugin

```bash
python manage.py new my-plugin -d "What it does"
```

The name is made of lower case letters and digits, separated by `-` or `_`. It must be
unique: it is the name used in `coffer.plugin("my-plugin")` and in the profiles, so it can't
be the name of a plugin of PyCoffer (`password`, `chrome`, `rsync`, ...) or of another
installed plugin. The author comes from `-a` / `-e`, or from your git configuration.

This creates `plugins/my-plugin/`:

| File | Content |
|---|---|
| `pyproject.toml` | Copy of the template, with the names, description and author of your plugin and its entry point in the `cofferfile.plugin` group |
| `PLUGIN.md` | Copy of the AI brief, with the identity of your plugin filled in |
| `README.md` | To rewrite |
| `src/pycoffer_my_plugin/` | A small working plugin (class, command line) to start from |
| `tests/test_plugin.py` | The validation of PyCoffer (`test_contract`) and sample tests |

## Develop it with an AI assistant

1. Open `plugins/my-plugin/PLUGIN.md` and fill in the last section, **User request**: what
   the plugin must do, which data it handles, the platforms, the interfaces.
2. Give the whole file to your AI assistant, together with the content of
   `plugins/my-plugin/`. The instructions in the file describe the plugin API, the security
   rules, the tests to write and the report to give back.
3. Review what it wrote. You are responsible for the plugin: read the code, in particular
   everything which touches a secret, a file or the network.
4. Check it:

   ```bash
   cd plugins/my-plugin
   pip install -e ".[test]"
   pytest
   ruff check .
   ```

## How plugins are validated

PyCoffer provides the pytest fixtures which check a plugin
(`pycoffer.pytest_plugin`, enabled by `addopts = "-p pycoffer.pytest_plugin"` in the
`pyproject.toml` of the plugin). The `plugin_contract` fixture verifies, on a real `bank` and
a real `store` coffer:

- the entry point exists, is unique, and loads;
- the class is a PyCoffer plugin with a known category, a description, and can be created
  without arguments;
- the store of a `FilePlugin` has a unique `arcname` in `.plugins/`, declares its
  `store_classes`, and can be written then read back through the restricted loader;
- the data of a `FilePlugin` are confined: its loader refuses the hostile globals
  (`os.system`, `eval`) and the data classes of the other plugins, its store stays under
  its own `arcname`, and its instances get no handle on the coffer (`plugin_isolation`
  fixture checks this on its own);
- the command line (`cli()`) returns a click command, and the profile parameters are
  consistent.

The GitHub workflows run these tests for every plugin of `plugins/` (Linux with Python 3.9,
3.12 and 3.13, plus macOS and Windows with 3.12), and test `manage.py`, the template, and a
plugin generated from the template.

## Use a plugin

```bash
pip install "git+https://github.com/bibi21000/PyCoffer-Plugins#subdirectory=plugins/my-plugin"
```

Then, in Python, `coffer.plugin("my-plugin")`, and its commands in `pycoffer --help`.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). Each plugin states its own license in its `pyproject.toml`.
