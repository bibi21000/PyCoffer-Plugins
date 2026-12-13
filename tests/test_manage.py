"""Tests of manage.py"""

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def manage():
    spec = importlib.util.spec_from_file_location("manage", ROOT / "manage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def plugins_dir(manage, tmp_path, monkeypatch):
    """An empty plugins directory (the real one is never touched)."""
    path = tmp_path / "plugins"
    path.mkdir()
    monkeypatch.setattr(manage, "PLUGINS", path)
    monkeypatch.setattr(manage, "installed_plugin_names", set)
    return path


def run(manage, *argv):
    return manage.main(list(argv))


# --- names -----------------------------------------------------------------

@pytest.mark.parametrize(("name", "expected"), [
    ("notes", ("notes", "pycoffer_notes", "pycoffer-plugin-notes", "Notes")),
    ("my-notes", ("my-notes", "pycoffer_my_notes", "pycoffer-plugin-my-notes", "MyNotes")),
    ("my_notes2", ("my_notes2", "pycoffer_my_notes2", "pycoffer-plugin-my-notes2", "MyNotes2")),
])
def test_identifiers(manage, name, expected):
    ids = manage.identifiers(name)
    assert (ids["name"], ids["package"], ids["dist"], ids["class"]) == expected
    assert ids["package"].isidentifier()
    assert ids["class"].isidentifier()


@pytest.mark.parametrize("name", ["", "Notes", "1notes", "my notes", "my--notes", "notes-", "-notes", "my.notes",
                                  "../x", "notes/", "a" * 33, "é"])
def test_invalid_names(manage, plugins_dir, name):
    with pytest.raises(manage.ManageError, match="name"):
        manage.check_name(name, plugins_dir)


@pytest.mark.parametrize("name", ["password", "chrome", "survival", "profile"])
def test_reserved_names(manage, plugins_dir, name):
    with pytest.raises(manage.ManageError, match="already used by PyCoffer"):
        manage.check_name(name, plugins_dir)


def test_skeleton_name(manage, plugins_dir):
    with pytest.raises(manage.ManageError, match="skeleton"):
        manage.check_name("skel", plugins_dir)


def test_installed_name(manage, plugins_dir, monkeypatch):
    monkeypatch.setattr(manage, "installed_plugin_names", lambda: {"taken"})
    with pytest.raises(manage.ManageError, match="already installed"):
        manage.check_name("taken", plugins_dir)
    manage.check_name("free", plugins_dir)


def test_installed_name_of_this_repository_is_not_a_clash(manage, plugins_dir, monkeypatch):
    # A plugin of the repository, installed with 'pip install -e', can be listed
    monkeypatch.setattr(manage, "installed_plugin_names", lambda: {"mine"})
    (plugins_dir / "mine").mkdir()
    (plugins_dir / "mine" / "pyproject.toml").write_text("")
    with pytest.raises(manage.ManageError, match="already exists"):
        manage.check_name("mine", plugins_dir)


# --- new -------------------------------------------------------------------

def test_new_plugin(manage, plugins_dir):
    target = manage.new_plugin("my-notes", "Store my notes", "Jane Doe", "jane@example.org")
    assert target == plugins_dir / "my-notes"

    files = sorted(str(p.relative_to(target)).replace("\\", "/") for p in target.rglob("*") if p.is_file())
    assert files == [
        "PLUGIN.md",
        "README.md",
        "pyproject.toml",
        "src/pycoffer_my_notes/__init__.py",
        "src/pycoffer_my_notes/plugin.py",
        "src/pycoffer_my_notes/plugin_cli.py",
        "tests/test_plugin.py",
    ]

    pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "pycoffer-plugin-my-notes"' in pyproject
    assert 'description = "Store my notes"' in pyproject
    assert 'name = "Jane Doe", email = "jane@example.org"' in pyproject
    assert 'my-notes = "pycoffer_my_notes.plugin:MyNotes"' in pyproject
    assert 'packages = ["src/pycoffer_my_notes"]' in pyproject
    assert "-p pycoffer.pytest_plugin" in pyproject

    if sys.version_info >= (3, 11):
        import tomllib
        data = tomllib.loads(pyproject)
        assert data["project"]["entry-points"]["cofferfile.plugin"] == {
            "my-notes": "pycoffer_my_notes.plugin:MyNotes"}

    # Nothing of the skeleton identity is left
    for path in target.rglob("*"):
        if path.is_file() and path.name != "PLUGIN.md":
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"\bskel\b|pycoffer_skel|\bSkel", text), path
            assert "Plugin Author" not in text, path
            assert "author@example.com" not in text, path
            assert "A skeleton plugin for PyCoffer" not in text, path
    for path in target.rglob("*.py"):
        compile(path.read_text(encoding="utf-8"), str(path), "exec")


def test_new_plugin_brief(manage, plugins_dir):
    target = manage.new_plugin("my-notes", "Store my notes", "Jane Doe", "jane@example.org")
    brief = (target / "PLUGIN.md").read_text(encoding="utf-8")
    assert "`my-notes`" in brief
    assert "`pycoffer_my_notes`" in brief
    assert "`pycoffer-plugin-my-notes`" in brief
    assert "`MyNotes`" in brief
    assert "Store my notes" in brief
    assert "Jane Doe" in brief
    for token in ("NAME", "PACKAGE", "DIST", "CLASS", "DESCRIPTION", "AUTHOR"):
        assert "{{" + token + "}}" not in brief
    # The instructions come first, the request of the user is the last section
    assert brief.rindex("# User request") > brief.index("## 9. Your final report")
    assert brief.rstrip().endswith("*")


def test_brief_template_keeps_its_placeholders():
    brief = (ROOT / "PLUGIN.md").read_text(encoding="utf-8")
    for token in ("NAME", "PACKAGE", "DIST", "CLASS", "DESCRIPTION", "AUTHOR"):
        assert "{{" + token + "}}" in brief
    # Only the last section is for the user
    assert brief.count("\n# User request") == 1
    assert brief.index("## 1. Your task") < brief.index("\n# User request")


def test_new_plugin_defaults(manage, plugins_dir, monkeypatch):
    monkeypatch.setattr(manage, "git_config", lambda key: None)
    target = manage.new_plugin("notes")
    pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
    assert 'description = "A PyCoffer plugin: notes"' in pyproject
    assert 'name = "Plugin Author", email = "author@example.com"' in pyproject
    config = {"user.name": "Git Name", "user.email": "git@example.org"}
    monkeypatch.setattr(manage, "git_config", config.get)
    target = manage.new_plugin("notes2")
    pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "Git Name", email = "git@example.org"' in pyproject


@pytest.mark.parametrize("bad", ['say "hi"', "back\\slash", "two\nlines"])
def test_new_plugin_refuses_unsafe_metadata(manage, plugins_dir, bad):
    with pytest.raises(manage.ManageError, match="description"):
        manage.new_plugin("notes", description=bad)
    assert not (plugins_dir / "notes").exists()


def test_new_plugin_twice(manage, plugins_dir):
    manage.new_plugin("notes")
    with pytest.raises(manage.ManageError, match="already exists"):
        manage.new_plugin("notes")


def test_new_plugin_cleans_up_on_failure(manage, plugins_dir, monkeypatch):
    def boom(*args, **kwargs):
        raise OSError("disk full")
    monkeypatch.setattr(manage, "copy_skel", boom)
    with pytest.raises(OSError, match="disk full"):
        manage.new_plugin("notes")
    assert not (plugins_dir / "notes").exists()


def test_new_plugin_ignores_build_leftovers(manage, plugins_dir, tmp_path, monkeypatch):
    skel = tmp_path / "skel"
    (skel / "src" / "pycoffer_skel" / "__pycache__").mkdir(parents=True)
    (skel / "src" / "pycoffer_skel" / "__pycache__" / "x.pyc").write_bytes(b"x")
    (skel / "src" / "pycoffer_skel" / "a.py").write_text("class Skel: pass\nNAME = 'skel'\n")
    (skel / ".coverage").write_bytes(b"SQLite format 3\x00\x95")
    (skel / "data.bin").write_bytes(b"\x95\x96")
    (skel / ".pytest_cache").mkdir()
    (skel / ".pytest_cache" / "f").write_text("x")
    (skel / "pycoffer_plugin_skel.egg-info").mkdir()
    (skel / "pycoffer_plugin_skel.egg-info" / "PKG-INFO").write_text("x")
    monkeypatch.setattr(manage, "SKEL", skel)
    target = manage.new_plugin("notes")
    files = sorted(str(p.relative_to(target)).replace("\\", "/") for p in target.rglob("*") if p.is_file())
    assert files == ["PLUGIN.md", "data.bin", "src/pycoffer_notes/a.py"]
    assert (target / "data.bin").read_bytes() == b"\x95\x96"
    assert (target / "src" / "pycoffer_notes" / "a.py").read_text() == "class Notes: pass\nNAME = 'notes'\n"


# --- command line ------------------------------------------------------------

def test_cli_new_and_list(manage, plugins_dir, capsys):
    assert run(manage, "list", "--json") == 0
    assert json.loads(capsys.readouterr().out) == []

    assert run(manage, "new", "notes", "-d", "Notes", "-a", "A", "-e", "a@example.org") == 0
    out = capsys.readouterr().out
    assert "Created" in out
    assert "User request" in out

    assert run(manage, "new", "other") == 0
    capsys.readouterr()
    assert run(manage, "list") == 0
    assert capsys.readouterr().out.split() == ["notes", "other"]
    assert run(manage, "list", "--json") == 0
    assert json.loads(capsys.readouterr().out) == ["notes", "other"]


def test_cli_error(manage, plugins_dir, capsys):
    assert run(manage, "new", "Bad Name") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: Invalid plugin name")
    assert list(plugins_dir.iterdir()) == []


def test_cli_needs_a_command(manage):
    with pytest.raises(SystemExit) as exc:
        run(manage)
    assert exc.value.code == 2
