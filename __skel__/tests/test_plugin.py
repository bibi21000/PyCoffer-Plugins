"""Tests of the plugin.

``test_contract`` is the validation every plugin must pass : it is provided by
the fixtures of PyCoffer (``pycoffer.pytest_plugin``) and runs on every real
coffer type. Keep it, and add your own tests below.
"""

import pytest
from click.testing import CliRunner

PLUGIN = "skel"


@pytest.fixture(params=["bank", "store"])
def coffer_type(request):
    """Run every test on each real coffer type (the default of PyCoffer is the whole tuple
    for ``plugin_contract`` and only its first item for ``coffer_env``)."""
    return (request.param,)


def test_contract(plugin_contract):
    plugin_contract(PLUGIN)


def test_isolation(plugin_isolation):
    """The data of the plugin stay confined : its loader refuses the data classes of
    the other plugins and the hostile globals, and the plugin only writes under its
    own arcname."""
    plugin_isolation(PLUGIN)


def test_roundtrip(coffer_env):
    with coffer_env.open("ab") as ff, ff.plugin(PLUGIN) as plg:
        plg.add(plg.Info(name="hello", value="world"))
    with coffer_env.open("rb") as ff, ff.plugin(PLUGIN) as plg:
        assert [(i.name, i.value) for i in plg.getmembers()] == [("hello", "world")]
        assert plg.get("hello").value == "world"
        assert plg.modified is False


def test_replace_and_delete(coffer_env):
    with coffer_env.open("ab") as ff, ff.plugin(PLUGIN) as plg:
        plg.add(plg.Info(name="a", value="1"))
        plg.add(plg.Info(name="a", value="2"))
        with pytest.raises(IndexError):
            plg.add(plg.Info(name="a", value="3"), replace=False)
        with pytest.raises(ValueError):
            plg.add("not an info")
    with coffer_env.open("ab") as ff, ff.plugin(PLUGIN) as plg:
        assert plg.get("a").value == "2"
        plg.delete("a")
        with pytest.raises(KeyError):
            plg.get("a")
    with coffer_env.open("rb") as ff, ff.plugin(PLUGIN) as plg:
        assert plg.getmembers() == []


def test_store_load_refuses_bad_data():
    from pycoffer_skel.plugin import Skel, SkelInfo

    plg = Skel()
    with pytest.raises(ValueError, match="Invalid store"):
        plg.store_load(["not", "a", "dict"])
    with pytest.raises(ValueError, match="bad entry"):
        plg.store_load({"a": "not an info"})
    with pytest.raises(ValueError, match="bad entry"):
        plg.store_load({1: SkelInfo(name="a", value="b")})
    plg.store_load({"a": SkelInfo(name="a", value="b")})
    assert plg.get("a").value == "b"
    assert plg.modified is False


def test_unmodified_store_is_not_written(coffer_env):
    with coffer_env.open("ab") as ff, ff.plugin(PLUGIN):
        pass
    with coffer_env.open("rb") as ff:
        assert ff.pickle_load(".plugins/skel") is None


def test_profile_step(coffer_env):
    from pycoffer_skel.plugin import Skel

    with coffer_env.open("ab") as ff, ff.plugin(PLUGIN) as plg:
        assert plg.profile_run(dry=True, name="x", value="y") == ["would add an entry"]
        assert plg.modified is False
        assert plg.profile_run(name="x", value="y") == ["added an entry"]
    with coffer_env.open("rb") as ff, ff.plugin(PLUGIN) as plg:
        assert plg.get("x").value == "y"
    assert set(Skel.profile_required) <= set(Skel.profile_params)


def test_cli(coffer_env):
    from pycoffer_skel.plugin_cli import cli

    runner = CliRunner()
    base = ["skel"]
    opts = ["-c", coffer_env.conffile, "-f", "test"]
    result = runner.invoke(cli, [*base, "add", *opts, "--name", "k", "--value", "v"])
    assert result.exit_code == 0, result.output
    result = runner.invoke(cli, [*base, "ls", *opts])
    assert result.exit_code == 0, result.output
    assert "k\tv" in result.output
    result = runner.invoke(cli, [*base, "delete", *opts, "--name", "k"])
    assert result.exit_code == 0, result.output
    result = runner.invoke(cli, [*base, "ls", *opts])
    assert "k\tv" not in result.output
