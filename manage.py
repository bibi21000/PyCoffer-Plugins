#!/usr/bin/env python3
"""Manage the plugins of the PyCoffer-Plugins repository.

Commands:

    python manage.py new NAME [-d DESCRIPTION] [-a AUTHOR] [-e EMAIL]
        Create plugins/NAME from the skeleton (__skel__) and PLUGIN.md.

    python manage.py list [--json]
        List the plugins of the repository.

Only the standard library is used (Python 3.9+).
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKEL = ROOT / "__skel__"
PLUGINS = ROOT / "plugins"
PLUGIN_MD = ROOT / "PLUGIN.md"

SKEL_NAME = "skel"
"""The name of the skeleton plugin, replaced in the copy."""
SKEL_DESCRIPTION = "A skeleton plugin for PyCoffer"
SKEL_AUTHOR = "Plugin Author"
SKEL_EMAIL = "author@example.com"

NAME_RE = re.compile(r"^[a-z][a-z0-9]*(?:[_-][a-z0-9]+)*$")
"""Lower case words (letters and digits) separated by ``-`` or ``_``."""
MAX_NAME = 32

BUILTIN_NAMES = frozenset({
    # The plugins distributed with PyCoffer : an entry point with the same name
    # makes both unusable (Coffer.plugin wants exactly one match).
    "applemail", "brave", "chrome", "chromium", "crypt", "dev", "edge", "evolution",
    "fido", "firefox", "opera", "password", "rsync", "safari", "steam", "survival",
    "thunderbird", "vivaldi",
    # Names which would shadow words of the PyCoffer command line.
    "bank", "store", "market", "null", "profile", "version", "upgrade", "update",
    "runtime", "split", "paper", "pyz", "test",
})

TEXT_SUFFIXES = {".py", ".toml", ".md", ".txt", ".cfg", ".yml", ".yaml", ".json", ""}
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "htmlcov"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
SKIP_NAMES = {".coverage", "coverage.xml", "junit.xml", ".DS_Store"}


class ManageError(Exception):
    """A user error : reported without a traceback."""


# --------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------

def installed_plugin_names():
    """The names of the plugins installed in this environment (may be empty)."""
    try:
        from importlib.metadata import entry_points
    except ImportError:  # pragma: no cover
        return set()
    try:
        return {ep.name for ep in entry_points(group="cofferfile.plugin")}
    except Exception:  # noqa: BLE001 : never block the creation of a plugin for that
        return set()


def repository_plugin_names():
    """The names of the plugin directories of the repository."""
    if not PLUGINS.is_dir():
        return []
    return sorted(p.name for p in PLUGINS.iterdir() if (p / "pyproject.toml").is_file())


def check_name(name, plugins_dir=None):
    """Raise a ManageError if ``name`` can't be the name of a new plugin."""
    plugins_dir = PLUGINS if plugins_dir is None else plugins_dir
    if not NAME_RE.match(name):
        raise ManageError(
            f"Invalid plugin name {name!r}: use lower case letters and digits, "
            "words separated by '-' or '_' (for example 'my-plugin'), starting with a letter."
        )
    if len(name) > MAX_NAME:
        raise ManageError(f"The plugin name is too long ({len(name)} > {MAX_NAME}).")
    if name == SKEL_NAME:
        raise ManageError(f"{SKEL_NAME!r} is the name of the skeleton: choose another one.")
    if name in BUILTIN_NAMES:
        raise ManageError(
            f"{name!r} is already used by PyCoffer (a plugin or a command): choose another name."
        )
    if (plugins_dir / name).exists():
        raise ManageError(f"The plugin {name!r} already exists ({plugins_dir / name}).")
    installed = installed_plugin_names()
    # Plugins of this repository which are installed in the environment are not a clash
    if name in installed - set(repository_plugin_names()):
        raise ManageError(f"A plugin named {name!r} is already installed: choose another name.")


def identifiers(name):
    """The names derived from the plugin name."""
    words = re.split(r"[_-]", name)
    return {
        "name": name,
        "package": "pycoffer_" + "_".join(words),
        "dist": "pycoffer-plugin-" + "-".join(words),
        "class": "".join(w.capitalize() for w in words),
    }


# --------------------------------------------------------------------------
# Personalisation
# --------------------------------------------------------------------------

def git_config(key):
    """A value of the git configuration, or None."""
    try:
        out = subprocess.run(  # noqa: S603 : fixed command
            ["git", "config", "--get", key],  # noqa: S607
            capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = out.stdout.strip()
    return value or None


def personalize_skel(text, ids, description, author, email):
    """Replace the skeleton identity by the one of the new plugin.

    The skeleton is a real, working plugin : its identity is made of concrete
    words, replaced here, longest first."""
    text = text.replace("pycoffer-plugin-" + SKEL_NAME, ids["dist"])
    text = text.replace("pycoffer_" + SKEL_NAME, ids["package"])
    text = text.replace(SKEL_DESCRIPTION, description)
    text = text.replace(SKEL_AUTHOR, author)
    text = text.replace(SKEL_EMAIL, email)
    # Class names : Skel, SkelInfo, ...
    text = re.sub(r"\bSkel(?=[A-Z]|\b)", ids["class"], text)
    # The entry point, the arcname, the command, ... (whole word only : it
    # doesn't touch 'skeleton' or '__skel__')
    return re.sub(r"\bskel\b", ids["name"], text)


def personalize_brief(text, ids, description, author):
    """Fill the identity of the brief (PLUGIN.md)."""
    values = {
        "NAME": ids["name"],
        "PACKAGE": ids["package"],
        "DIST": ids["dist"],
        "CLASS": ids["class"],
        "DESCRIPTION": description,
        "AUTHOR": author,
    }
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def is_text(path):
    return path.suffix in TEXT_SUFFIXES


def copy_skel(target, ids, description, author, email):
    """Copy the skeleton into ``target``, renaming and personalizing it."""
    for src in sorted(SKEL.rglob("*")):
        rel = src.relative_to(SKEL)
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in rel.parts):
            continue
        if src.suffix in SKIP_SUFFIXES or src.name in SKIP_NAMES:
            continue
        dst_rel = Path(*[ids["package"] if part == "pycoffer_" + SKEL_NAME else part
                         for part in rel.parts])
        dst = target / dst_rel
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            text = src.read_text(encoding="utf-8") if is_text(src) else None
        except UnicodeDecodeError:
            text = None
        if text is None:
            shutil.copyfile(src, dst)
        else:
            dst.write_text(personalize_skel(text, ids, description, author, email),
                           encoding="utf-8", newline="\n")


def new_plugin(name, description=None, author=None, email=None, plugins_dir=None):
    """Create ``plugins/<name>``. Return its path."""
    plugins_dir = PLUGINS if plugins_dir is None else plugins_dir
    check_name(name, plugins_dir)
    if not SKEL.is_dir():
        raise ManageError(f"The skeleton directory is missing: {SKEL}")
    if not PLUGIN_MD.is_file():
        raise ManageError(f"The brief is missing: {PLUGIN_MD}")

    ids = identifiers(name)
    description = description or f"A PyCoffer plugin: {name}"
    author = author or git_config("user.name") or SKEL_AUTHOR
    email = email or git_config("user.email") or SKEL_EMAIL
    for label, value in (("description", description), ("author", author), ("email", email)):
        if "\n" in value or '"' in value or "\\" in value:
            raise ManageError(f"The {label} can't contain a quote, a backslash or a new line.")

    target = plugins_dir / name
    target.mkdir(parents=True)
    try:
        copy_skel(target, ids, description, author, email)
        brief = personalize_brief(PLUGIN_MD.read_text(encoding="utf-8"), ids, description, author)
        (target / "PLUGIN.md").write_text(brief, encoding="utf-8", newline="\n")
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def cmd_new(args):
    target = new_plugin(args.name, args.description, args.author, args.email)
    ids = identifiers(args.name)
    try:
        shown = target.relative_to(Path.cwd())
    except ValueError:
        shown = target
    print(f"Created {shown}")
    print()
    print("Next steps:")
    print(f"  1. Edit the last section of {shown / 'PLUGIN.md'} (\"User request\"),")
    print("     then give the whole file to your AI assistant.")
    print(f"  2. cd {shown}")
    print("  3. pip install -e \".[test]\" && pytest && ruff check .")
    print()
    print(f"Entry point: {ids['name']}   package: {ids['package']}   class: {ids['class']}")
    return 0


def cmd_list(args):
    names = repository_plugin_names()
    if args.json:
        print(json.dumps(names))
    else:
        for name in names:
            print(name)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Manage the PyCoffer plugins of this repository.")
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="Create a plugin from the skeleton.")
    new.add_argument("name", help="The name of the plugin, e.g. 'my-plugin' (lower case, digits, '-' or '_').")
    new.add_argument("-d", "--description", help="One-line description.")
    new.add_argument("-a", "--author", help="Author name (default: git user.name).")
    new.add_argument("-e", "--email", help="Author email (default: git user.email).")
    new.set_defaults(func=cmd_new)

    lst = sub.add_parser("list", help="List the plugins.")
    lst.add_argument("--json", action="store_true", help="JSON output (used by the CI).")
    lst.set_defaults(func=cmd_list)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ManageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
