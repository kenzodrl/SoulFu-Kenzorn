"""Calls to a Blender without a window. Optional: only for .blend files."""
import os
import re
import shutil
import subprocess
from pathlib import Path

from .errors import AssetError

BRIDGE = Path(__file__).resolve().parent.parent / 'blender' / 'bridge.py'


def program():
    found = os.environ.get('SFPIPE_BLENDER') or shutil.which('blender')
    if not found or not (Path(found).is_file() or shutil.which(found)):
        raise AssetError('E_TOOL', 'Blender was not found; install it or set '
                         'SFPIPE_BLENDER to its program file')
    return found


def bridge(action, *words, timeout=600):
    """Run one action of blender/bridge.py. Returns what it printed."""
    target = Path(words[1]) if action in ('open', 'save', 'mesh') else None
    if target is not None and target.exists():
        target.unlink()
    done = subprocess.run(
        [program(), '-b', '--factory-startup', '--disable-autoexec',
         '--python-exit-code', '3', '--python', str(BRIDGE), '--', action,
         *map(str, words)], capture_output=True, text=True, errors='replace',
        timeout=timeout)
    log = done.stdout + done.stderr
    if done.returncode or (target is not None and not target.is_file()):
        said = re.findall(r'(E_[A-Z]+): (.*)', log)
        if said:
            raise AssetError(said[-1][0], said[-1][1])
        lines = [x for x in log.split('\n') if x.strip()]
        raise AssetError('E_TOOL', 'Blender failed: ' + ' | '.join(
            lines[-6:])[-600:])
    return log
