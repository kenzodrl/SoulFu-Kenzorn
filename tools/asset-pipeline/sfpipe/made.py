"""Scripts that the tools of the Studio write: whose they are, and whether
they are still as they were made. Scripts of the game never pass."""
from . import effect_script, npc_script

WRITERS = (npc_script, effect_script)


def header(raw):
    """What the header says, None for a script of the game."""
    return next((h for w in WRITERS if (h := w.header(raw))), None)


def check(name, raw):
    """Refuse a script that no tool wrote, or that was changed since."""
    writer = effect_script if effect_script.header(raw) else npc_script
    return writer.check(name, raw)
