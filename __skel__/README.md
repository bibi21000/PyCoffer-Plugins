# pycoffer-plugin-skel

A skeleton plugin for PyCoffer

A plugin for [PyCoffer](https://github.com/bibi21000/PyCoffer).

## Install

```bash
pip install pycoffer-plugin-skel
```

## Usage

```python
import pycoffer

with pycoffer.open("my.coffer", "ab", ...) as coffer, coffer.plugin("skel") as plg:
    plg.add(plg.Info(name="hello", value="world"))
```

Command line (once installed, the commands appear in `pycoffer --help`):

```bash
pycoffer skel add --name hello --value world
pycoffer skel ls
```

## Development

```bash
pip install -e ".[test]"
pytest
ruff check .
```

## License

MIT
