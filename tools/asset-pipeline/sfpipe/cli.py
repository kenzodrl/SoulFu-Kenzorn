"""What the commands share: sources, archives, programs, and the answer.

SOURCE is a datafile.sdf, a datadir folder or a test tree. Answers are JSON on
the standard output; a refusal is "[E_CODE] reason" on the error output.
"""
import atexit
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from . import sdf, staging
from .errors import AssetError


def show(report):
    print(json.dumps(report, indent=1, ensure_ascii=False, default=str))


def source_of(path):
    """A source, also when the path is a test tree."""
    path = Path(path)
    if (path / 'manifest.json').is_file():
        return staging.Stage(path).source()
    return sdf.open_source(path)


def preview_program(args):
    found = args.program or os.environ.get('SFPIPE_PREVIEW')
    if not found:
        raise AssetError('E_TOOL', 'give --program with the sfpreview made by '
                         'native/build.py, or set SFPIPE_PREVIEW')
    return found


def archive_of(path):
    """The archive to draw. A test tree is packed into itself first, and a
    folder into a temporary file."""
    if (Path(path) / 'manifest.json').is_file():
        return sdf.open_source(staging.Stage(path).package())
    source = sdf.open_source(path)
    if source.kind == 'archive':
        return source
    # Not TemporaryDirectory: a forked worker would drop it, and so delete it.
    temp = tempfile.mkdtemp(prefix='sfpipe-')
    atexit.register(shutil.rmtree, temp, True)
    target = Path(temp) / 'datafile.sdf'
    sdf.write_archive(source, target)
    return sdf.open_source(target)


def allowed(args):
    return [w for text in args.allow for w in text.split(',') if w]


def run(parser, words=None):
    """Exit code: 0 done, 1 a check found a problem, 2 refused."""
    args = parser.parse_args(words)
    try:
        return args.action_of(args) or 0
    except AssetError as e:
        print(e, file=sys.stderr)
        return 2
    except OSError as e:
        print(f'[E_FILE] {e}', file=sys.stderr)
        return 2
