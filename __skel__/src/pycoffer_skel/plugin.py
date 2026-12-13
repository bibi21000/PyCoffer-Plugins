"""A skeleton plugin for PyCoffer

This skeleton is a small, working ``file`` plugin : it stores named values in a
store of the coffer. Keep what you need, remove what you don't (the command
line, the profile step, ...), and replace the content.

How PyCoffer uses it :

- the entry point ``skel`` (see ``pyproject.toml``) gives the class ``Skel`` ;
- ``coffer.plugin("skel")`` creates it **without arguments**, loads its store
  (``store_load``), gives it to you, and, if ``modified`` is true when the
  ``with`` block ends, writes it back (``store_dump``) ;
- the store is a pickle loaded through an allow-list : every class you store
  must be in ``store_classes``.

A ``file`` plugin holds the lock of the coffer during the whole ``with`` block :
never call the coffer (read, write, ...) from inside it.
"""

__author__ = "Plugin Author"
__email__ = "author@example.com"

import logging
from typing import ClassVar

from pycoffer.plugins import CliInterface, FilePlugin, PluginInfo, ProfileInterface, classproperty

log = logging.getLogger(__name__)


class SkelInfo(PluginInfo):
    """One entry of the store (``name``, ``ctime`` and ``mtime`` come from PluginInfo)."""

    def __init__(self, name=None, value=None, **kwargs):
        super().__init__(name=name, **kwargs)
        self.value = value


class Skel(FilePlugin, CliInterface, ProfileInterface):
    """A skeleton plugin for PyCoffer"""

    desc = "A skeleton plugin for PyCoffer"
    # The store of the plugin in the coffer : always in '.plugins/', unique.
    arcname = ".plugins/skel"
    # Every class which is stored : the store can't be loaded otherwise.
    store_classes = (SkelInfo,)

    # Parameters of a step when the plugin is used in a profile.
    profile_params: ClassVar[dict] = {
        "name": "The name of the entry.",
        "value": "The value of the entry.",
    }
    profile_required = ("name", "value")

    def __init__(self):
        super().__init__()
        self.store = {}

    @classproperty
    def Info(cls):
        """Factory for the entries."""
        return SkelInfo

    # -- the CLI is loaded lazily : importing the plugin must stay cheap ----

    @classmethod
    def cli(cls):
        """Return the click group, added to the ``pycoffer`` command."""
        import importlib

        return importlib.import_module("pycoffer_skel.plugin_cli").cli

    # -- the store -----------------------------------------------------------

    def store_load(self, data):
        """Load the store read from the coffer.

        The data come from a file : check them, even if the loading of the
        pickle is restricted."""
        if data is not None:
            if not isinstance(data, dict):
                raise ValueError(f"Invalid store : {type(data).__name__}")
            for key, value in data.items():
                if not isinstance(key, str) or not isinstance(value, SkelInfo):
                    raise ValueError("Invalid store : bad entry")
            self.store = data
        self._modified = False

    def store_dump(self):
        """Return what is written in the coffer."""
        self._modified = False
        return self.store

    # -- the API of the plugin -----------------------------------------------

    def getmembers(self):
        """The entries, sorted by name."""
        return [self.store[name] for name in sorted(self.store)]

    def add(self, info, replace=True):
        """Add an entry."""
        if not isinstance(info, SkelInfo):
            raise ValueError("Need a SkelInfo")
        if replace is False and info.name in self.store:
            raise IndexError("This entry already exists")
        self.store[info.name] = info
        self._modified = True

    def get(self, name):
        """Return an entry (KeyError if it doesn't exist)."""
        return self.store[name]

    def delete(self, name):
        """Delete an entry (KeyError if it doesn't exist)."""
        del self.store[name]
        self._modified = True

    # -- the profiles --------------------------------------------------------

    def profile_run(self, dry=False, name=None, value=None):
        """Run a step of a profile. With ``dry``, change nothing."""
        if dry is True:
            return ["would add an entry"]
        self.add(self.Info(name=name, value=value))
        return ["added an entry"]
