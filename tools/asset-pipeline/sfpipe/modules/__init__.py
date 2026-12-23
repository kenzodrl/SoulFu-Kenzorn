"""The workbenches of Kenzorn Studio.

Every file here is one module, and is found by itself; nothing else has to be
changed to add one. A module has

  TITLE     what it is for, in one line
  DOC       its page in docs/
  COMMANDS  the commands that belong to it, in the order they are used
  register(add)   optional: makes the commands that sfassets.py does not have
            yet. add(name, action, text) returns an argparse parser; the
            action takes the parsed arguments, prints JSON with cli.show, and
            returns 0, or 1 when a check found a problem.

Test trees, patches, checks and pictures come from the shared library
(staging, patch, cli, native), so everything a module makes can be packed,
shared and undone like the rest. See docs/KENZORN-STUDIO.md.
"""
import importlib
import pkgutil

ORDER = ('models', 'maps', 'npcs', 'materials', 'effects')


def load():
    """{name: module}, the known ones first."""
    names = [m.name for m in pkgutil.iter_modules(__path__)]
    names.sort(key=lambda n: (ORDER.index(n) if n in ORDER else len(ORDER),
                              n))
    return {n: importlib.import_module(f'{__name__}.{n}') for n in names}
