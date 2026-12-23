"""Data archives (.SDF) and plain `datadir` folders behind one interface.

The layout follows sdp/main.c and source/datafile.c: a 64 byte header, one
16 byte index entry per file, a 16 byte separator and the data, each part with
a fixed number added to its bytes.
"""
import hashlib
import os
import re
from pathlib import Path

import numpy as np

from .errors import AssetError

TYPES = {1: 'TXT', 2: 'JPG', 3: 'OGG', 4: 'RGB', 5: 'RAW', 6: 'SRF', 7: 'MUS',
         8: 'DAT', 9: 'SRC', 10: 'RUN', 11: 'PCX', 12: 'LAN', 13: 'DDD',
         14: 'RDY'}
CODES = {name: code for code, name in TYPES.items()}
HEADER = 64
ENTRY = 16
MAX_FILES = 4096
RULE = b'-' * 16
INDEX_KEYS = np.repeat(np.array([97, 11, 53, 53], np.uint8), 4)
DATA_KEY = 37
# 8.3 name: the engine keeps eight bytes and a type, always in upper case.
NAME = re.compile(r"[A-Z0-9_=+\-!#$%&'()@^`{}~]{1,8}\.("
                  + '|'.join(CODES) + ')')


def check_name(name):
    if not NAME.fullmatch(name):
        raise AssetError('E_NAME', f'{name!r}: use at most 8 upper case '
                         'characters, a dot and a known type, e.g. KZBOW.DDD')
    return name


def text(raw):
    """Lines of a script or text file; archives end lines with a zero."""
    return raw.decode('latin-1').replace('\0', '\n').replace('\r', '')


def _shift_index(raw, sign):
    table = np.frombuffer(raw, np.uint8).reshape(-1, ENTRY)
    keys = INDEX_KEYS if sign > 0 else 0 - INDEX_KEYS
    return (table + keys).tobytes()


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


class Folder:
    """A datadir: one file per asset."""
    kind = 'folder'

    def __init__(self, path):
        self.path = Path(path)
        self.files = {}
        for p in sorted(self.path.iterdir()):
            # The packer cuts long names: TITLELOGO.PCX is TITLELOG.PCX.
            stem, _, kind = p.name.upper().rpartition('.')
            name = f'{stem[:8]}.{kind}'
            if p.is_file() and NAME.fullmatch(name):
                if name in self.files:
                    raise AssetError('E_COLLISION', f'{p.name}: and '
                                     f'{self.files[name].name} would both '
                                     f'become {name}')
                self.files[name] = p
        if not self.files:
            raise AssetError('E_MISSING', f'{path}: no SoulFu asset here')

    def names(self):
        return list(self.files)

    def read(self, name):
        if name not in self.files:
            raise AssetError('E_MISSING', f'{name}: not in {self.path}')
        return self.files[name].read_bytes()

    def __contains__(self, name):
        return name in self.files


class Archive:
    """A packed datafile.sdf."""
    kind = 'archive'

    def __init__(self, path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        found = re.search(rb'(\d+) files', raw[:HEADER], re.I)
        if b'SOULFU DATA FILE' not in raw[:HEADER] or not found:
            raise AssetError('E_SDF', f'{path}: not a SoulFu data file')
        count = int(found[1])
        end = HEADER + ENTRY * count + len(RULE)
        if count > MAX_FILES or end > len(raw):
            raise AssetError('E_SDF', f'{path}: bad file count {count}')
        index = _shift_index(raw[HEADER:end - len(RULE)], -1)
        self.raw, self.files = raw, {}
        for i in range(count):
            e = index[i * ENTRY:(i + 1) * ENTRY]
            offset = end + int.from_bytes(e[:4], 'big')
            size = int.from_bytes(e[5:8], 'big')
            kind = TYPES.get(e[4] & 15)
            stem = e[8:].split(b'\0')[0].decode('latin-1')
            if not kind:
                continue
            if offset + size > len(raw):
                raise AssetError('E_SDF', f'{stem}.{kind}: outside the archive')
            name = f'{stem}.{kind}'
            if name in self.files:
                raise AssetError('E_COLLISION', f'{name}: twice in {path}')
            self.files[name] = (offset, size)

    def names(self):
        return sorted(self.files)

    def read(self, name):
        if name not in self.files:
            raise AssetError('E_MISSING', f'{name}: not in {self.path}')
        offset, size = self.files[name]
        part = np.frombuffer(self.raw, np.uint8, size, offset)
        return (part - np.uint8(DATA_KEY)).tobytes()

    def __contains__(self, name):
        return name in self.files


def open_source(path):
    """A datadir folder or a .sdf file."""
    path = Path(path)
    if path.is_dir():
        return Folder(path)
    if path.is_file():
        return Archive(path)
    raise AssetError('E_MISSING', f'{path}: no such folder or archive')


def write_archive(source, path):
    """Pack every file of a source, like `sdp -p -n` but in name order."""
    names = sorted(source.names())
    if len(names) > MAX_FILES:
        raise AssetError('E_LIMIT', f'{len(names)} files, limit {MAX_FILES}')
    index, data, offset = [], [], 0
    for name in names:
        raw = source.read(name)
        stem, kind = name.rsplit('.', 1)
        if len(raw) >= 1 << 24:
            raise AssetError('E_LIMIT', f'{name}: {len(raw)} bytes')
        if kind in ('SRC', 'TXT'):
            raw = raw.replace(b'\n', b'\0')
        index.append(offset.to_bytes(4, 'big') + bytes([CODES[kind]])
                     + len(raw).to_bytes(3, 'big')
                     + stem.encode('latin-1').ljust(8, b'\0'))
        data.append((np.frombuffer(raw, np.uint8) + np.uint8(DATA_KEY)
                     ).tobytes())
        offset += len(raw)
    count = f'{len(names)} files'.encode().ljust(16, b' ')
    head = RULE + b'SOULFU DATA FILE' + count + RULE
    # Whole or not at all, also when two commands pack the same tree.
    part = Path(f'{path}.{os.getpid()}.part')
    part.write_bytes(head + _shift_index(b''.join(index), 1) + RULE
                     + b''.join(data))
    os.replace(part, path)
