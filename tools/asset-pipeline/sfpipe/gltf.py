"""Small reader and writer for binary glTF 2.0 (.glb)."""
import base64
import json
import struct
from contextlib import contextmanager

import numpy as np

from .errors import AssetError

MAGIC, JSON_CHUNK, BIN_CHUNK = 0x46546C67, 0x4E4F534A, 0x004E4942
TYPES = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9,
         'MAT4': 16}
COMPONENTS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
              5125: np.uint32, 5126: np.float32}
NUMBERS = {np.dtype(v): k for k, v in COMPONENTS.items()}
VERTICES, INDICES = 34962, 34963


class Writer:
    def __init__(self, generator):
        self.doc = {'asset': {'version': '2.0', 'generator': generator}}
        self.data = bytearray()

    def add(self, group, item):
        """Append to a top level list and return the index."""
        items = self.doc.setdefault(group, [])
        items.append(item)
        return len(items) - 1

    def view(self, raw, target=None):
        self.data += bytes(-len(self.data) % 4)
        entry = {'buffer': 0, 'byteOffset': len(self.data),
                 'byteLength': len(raw)}
        if target:
            entry['target'] = target
        self.data += raw
        return self.add('bufferViews', entry)

    def accessor(self, values, kind, target=None, bounds=False):
        values = np.ascontiguousarray(values)
        flat = values.reshape(-1, TYPES[kind])
        raw = values.tobytes()
        entry = {'componentType': NUMBERS[values.dtype], 'count': len(flat),
                 'type': kind}
        if target == VERTICES and values.dtype.itemsize * TYPES[kind] % 4:
            # Vertex attributes must start on four byte steps.
            size = values.dtype.itemsize * TYPES[kind]
            step = size + -size % 4
            wide = np.zeros((len(flat), step), np.uint8)
            wide[:, :size] = np.frombuffer(raw, np.uint8).reshape(-1, size)
            entry['bufferView'] = self.view(wide.tobytes(), target)
            self.doc['bufferViews'][-1]['byteStride'] = step
        else:
            entry['bufferView'] = self.view(raw, target)
        if bounds:
            entry['min'] = flat.min(axis=0).tolist()
            entry['max'] = flat.max(axis=0).tolist()
        return self.add('accessors', entry)

    def save(self, path):
        self.data += bytes(-len(self.data) % 4)
        self.doc['buffers'] = [{'byteLength': len(self.data)}]
        text = json.dumps(self.doc, separators=(',', ':'),
                          ensure_ascii=False).encode()
        text += b' ' * (-len(text) % 4)
        size = 12 + 8 + len(text) + 8 + len(self.data)
        with open(path, 'wb') as out:
            out.write(struct.pack('<3I', MAGIC, 2, size))
            out.write(struct.pack('<2I', len(text), JSON_CHUNK) + text)
            out.write(struct.pack('<2I', len(self.data), BIN_CHUNK))
            out.write(self.data)


@contextmanager
def reading(path):
    """glTF is free JSON: a wrong or missing field ends as a clear refusal."""
    try:
        yield
    except (KeyError, IndexError, TypeError, ValueError, AttributeError,
            OverflowError, MemoryError) as e:
        raise AssetError('E_GLB', f'{path}: the structure is not valid glTF '
                         f'({type(e).__name__}: {e})') from e


class Reader:
    def __init__(self, path):
        with open(path, 'rb') as f:
            raw = f.read()
        self.path = str(path)
        if len(raw) < 20 or struct.unpack_from('<2I', raw) != (MAGIC, 2):
            raise AssetError('E_GLB', f'{path}: not a binary glTF 2.0 file')
        if struct.unpack_from('<I', raw, 8)[0] > len(raw):
            raise AssetError('E_TRUNCATED', f'{path}: file is cut short')
        at, self.doc, self.binary = 12, None, b''
        while at + 8 <= len(raw):
            size, kind = struct.unpack_from('<2I', raw, at)
            part = raw[at + 8:at + 8 + size]
            if len(part) != size:
                raise AssetError('E_TRUNCATED', f'{path}: chunk is cut short')
            if kind == JSON_CHUNK and self.doc is None:
                try:
                    self.doc = json.loads(part)
                except ValueError as e:
                    raise AssetError('E_GLB', f'{path}: {e}') from e
            elif kind == BIN_CHUNK and not self.binary:
                self.binary = part
            at += 8 + size
        if not isinstance(self.doc, dict):
            raise AssetError('E_GLB', f'{path}: no JSON part')
        needed = set(self.doc.get('extensionsRequired', ()))
        unknown = needed - {'KHR_materials_unlit', 'KHR_texture_transform'}
        if unknown:
            raise AssetError('E_UNSUPPORTED', f'{path}: needs {sorted(unknown)}'
                             '; export without compression or extensions')

    def group(self, name):
        return self.doc.get(name, [])

    def _buffer(self, i):
        uri = self.doc['buffers'][i].get('uri')
        if uri is None:
            return self.binary
        if not uri.startswith('data:'):
            raise AssetError('E_UNSUPPORTED', f'{self.path}: external buffer; '
                             'save as a single .glb')
        return base64.b64decode(uri.split(',', 1)[1])

    def accessor(self, i):
        """Values as (n,) or (n, k), normalised integers become floats."""
        try:
            a = self.doc['accessors'][i]
            dtype, width = COMPONENTS[a['componentType']], TYPES[a['type']]
            count = a['count']
            if 'sparse' in a:
                raise AssetError('E_UNSUPPORTED', f'{self.path}: sparse data')
            if 'bufferView' not in a:
                values = np.zeros((count, width), dtype)
            else:
                view = self.doc['bufferViews'][a['bufferView']]
                raw = self._buffer(view['buffer'])
                size = np.dtype(dtype).itemsize * width
                step = view.get('byteStride', size)
                start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
                if start + step * (count - 1) + size > len(raw) and count:
                    raise AssetError('E_TRUNCATED', f'{self.path}: accessor '
                                     f'{i} reads past the end')
                values = np.ndarray((count, width), dtype, raw, start,
                                    (step, np.dtype(dtype).itemsize)).copy()
        except (KeyError, IndexError, TypeError) as e:
            raise AssetError('E_GLB', f'{self.path}: accessor {i} is '
                             'not valid') from e
        if a.get('normalized') and values.dtype != np.float32:
            values = np.maximum(
                values / float(np.iinfo(dtype).max), -1).astype(np.float32)
        return values[:, 0] if width == 1 else values

    def image(self, i):
        """PNG or JPEG bytes of an embedded image, or None."""
        image = self.doc['images'][i]
        if 'bufferView' in image:
            view = self.doc['bufferViews'][image['bufferView']]
            start = view.get('byteOffset', 0)
            return self._buffer(view['buffer'])[start:
                                                start + view['byteLength']]
        if image.get('uri', '').startswith('data:'):
            return base64.b64decode(image['uri'].split(',', 1)[1])
        return None
