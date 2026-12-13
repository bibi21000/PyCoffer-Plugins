"""Click interface of the plugin : the commands are added to ``pycoffer``.

The group ``cli`` is merged with the ones of the other plugins : its name is
not used, but the names of its sub-groups and commands must not clash with the
other plugins.
"""

import click
from pycoffer import main_lib


@click.group()
def cli():
    pass  # pragma: no cover


@cli.group(name="skel", help="Manage the skel entries in the coffer.")
def group():
    pass  # pragma: no cover


@group.command(name="ls", help="List the entries.")
@main_lib.opt_configuration
@main_lib.opt_coffer
def ls_(conf, coffer):
    with main_lib.open_coffer(conf, coffer, "r") as ff, ff.plugin("skel") as plg:
        for info in plg.getmembers():
            click.echo(f"{info.name}\t{info.value}")


@group.command(help="Add or replace an entry.")
@main_lib.opt_configuration
@main_lib.opt_coffer
@click.option("--name", required=True, help="The name of the entry.")
@click.option("--value", required=True, help="The value of the entry.")
def add(conf, coffer, name, value):
    with main_lib.open_coffer(conf, coffer, "a") as ff, ff.plugin("skel") as plg:
        plg.add(plg.Info(name=name, value=value))


@group.command(help="Delete an entry.")
@main_lib.opt_configuration
@main_lib.opt_coffer
@click.option("--name", required=True, help="The name of the entry.")
def delete(conf, coffer, name):
    with main_lib.open_coffer(conf, coffer, "a") as ff, ff.plugin("skel") as plg:
        plg.delete(name)
