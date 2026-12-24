"""A page to write definitions, only for the person at this computer.

It is the same tool as the command line: the page shows and changes the JSON
file, and every button runs the same checks. Nothing but definitions of one
folder and the test tree is ever written. The server only listens on
127.0.0.1, wants the key of its own address in every request, and serves no
file by path.
"""
import hmac
import io
import json
import os
import re
import secrets
import tempfile
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np
from PIL import Image

from . import assembly, npc, npc_game, npc_script, npc_view, sdf, srf
from .errors import AssetError

PAGE = Path(__file__).with_suffix('.html')
FILE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,40}\.json')
MOST = 1 << 20                  # bytes of one request


class Desk:
    """What the page can ask for. Every method takes and returns JSON."""

    def __init__(self, folder, stage, args):
        self.folder, self.stage, self.args = Path(folder), stage, args
        self.pictures, self.lock = {}, threading.RLock()
        self.game = npc.Game(stage.source())
        self.hands = {}
        found = args.program or os.environ.get('SFPIPE_PREVIEW')
        self.program = found if found and Path(found).is_file() else None
        self.shown = tempfile.TemporaryDirectory(prefix='sfpipe-npc-')

    def path(self, name):
        if not isinstance(name, str) or not FILE.fullmatch(name):
            raise AssetError('E_NAME', f'{name!r}: letters, numbers, - and _, '
                             'and .json at the end')
        return self.folder / name

    def picture(self, image):
        """Keep a picture for the page. Returns its address."""
        out = io.BytesIO()
        image.convert('RGB').save(out, 'PNG')
        key = secrets.token_hex(8)
        self.pictures[key] = out.getvalue()
        while len(self.pictures) > 60:
            self.pictures.pop(next(iter(self.pictures)))
        return f'picture?name={key}'

    def info(self, _):
        source, labels = self.stage.source(), self.game.labels
        if not self.hands:
            for hand in ('right', 'left'):
                self.hands[hand] = sorted(
                    k[5:] for k, v in labels.items()
                    if v in self.game.world.registry and assembly.held_item(
                        self.game.world, v, hand, 0)['pieces'])
        worn = {k: sorted(n[5:] for n, v in labels.items()
                          if low <= v < low + 20 and
                          v in self.game.world.registry) for k, low in (
            (k, labels.get(n, 1 << 20)) for k, n in (
                ('helmet', 'ITEM_HELM_1'), ('armour', 'ITEM_BODY_1'),
                ('legs', 'ITEM_LEGS_1')))}
        return {
            'files': sorted(p.name for p in self.folder.glob('*.json')
                            if FILE.fullmatch(p.name)),
            'rooms': [n[:-4] for n in source.names() if n.endswith('.SRF')],
            'types': npc.TYPES, 'allow': npc.ALLOW, 'classes': npc.CLASSES,
            'colours': npc.COLOURS, 'hair': npc.HAIR, 'do': npc.ACTS,
            'pose': npc.POSES, 'items': {**worn, **self.hands},
            'engine': bool(self.program)}

    def new(self, ask):
        path = self.path(ask['name'])
        npc.start(ask['type'], path)
        return {'text': path.read_text(encoding='utf-8')}

    def read(self, ask):
        return {'text': self.path(ask['name']).read_text(encoding='utf-8')}

    def define(self, ask):
        """The definition in the text field, checked."""
        try:
            data = json.loads(ask['text'], object_pairs_hook=npc._no_twins)
        except ValueError as e:
            raise AssetError('E_NPC', f'not valid JSON: {e}') from None
        d = npc.complete(data, self.game, ask.get('allow', ()),
                         str(ask.get('name', 'definition')))
        npc_game.taken(self.stage.source(), d['id'])
        return d

    def check(self, ask):
        d = self.define(ask)
        out = {'needs': d['needs'], 'notes': [],
               'script': npc_script.write(d).decode('ascii')}
        source = self.stage.source()
        for name in dict.fromkeys(p['room'] for p in d['place']):
            out['notes'] += npc_game.room_with(
                d, source, name, [p for p in d['place']
                                  if p['room'] == name])[1]
        return out

    def save(self, ask):
        path = self.path(ask['name'])
        out = self.check(ask)
        part = path.with_suffix('.part')
        part.write_text(ask['text'], encoding='utf-8', newline='\n')
        part.replace(path)
        return out

    def build(self, ask):
        """Into the test tree, and pictures from the engine."""
        d = self.define(ask)
        with self.lock:
            made = npc_game.build([d], self.stage, self.args.compiler, True)
            report = {'manifest': made[0], 'pictures': []}
            if d['place']:
                report['rooms'] = npc_game.place(d, self.stage)
            if not self.program:
                return report
            with tempfile.TemporaryDirectory(dir=self.shown.name) as folder:
                archive = self.archive()
                seen = npc_view.alone(d, archive, self.program, folder, 200)
                paths = [p for look in seen.values() for p in look.values()]
                for p in d['place'][:1]:
                    paths.append(npc_view.film(
                        d, p, archive, self.program, folder)['picture'])
                for p in paths:
                    with Image.open(p) as im:
                        report['pictures'].append(self.picture(im))
        return report

    def archive(self):
        self.stage.package()
        return sdf.open_source(self.stage.path / 'datafile.sdf')

    def faces(self, ask):
        if not self.program:
            raise AssetError('E_TOOL', 'the pictures need sfpreview: start '
                             'the page with SFPIPE_PREVIEW or --program')
        kind = ask['class']
        with self.lock:
            path = npc_view.looks(self.stage.source(), self.archive(),
                                  self.program, self.shown.name, kind, 96)
            with Image.open(path) as im:
                return {'picture': self.picture(im)}

    def map(self, ask):
        """The room from above: light is high, dark is low, black is wall."""
        source, name = self.stage.source(), str(ask['room']).upper() + '.SRF'
        if name not in source:
            raise AssetError('E_MISSING', f'{name}: no such room')
        room = srf.decode(source.read(name), name)
        grid = npc_game.Floor(source, room, name).grid
        rows, cols = np.nonzero(~np.isnan(grid))
        r0, r1 = rows.min(), rows.max() + 1
        c0, c1 = cols.min(), cols.max() + 1
        part = grid[r0:r1, c0:c1]
        low, high = np.nanpercentile(part, [2, 98])
        shade = np.clip((part - low) / max(high - low, 1), 0, 1) * 150 + 90
        steps = np.zeros(part.shape, bool)
        for axis in (0, 1):
            with np.errstate(invalid='ignore'):
                steps |= np.abs(part - np.roll(part, 1, axis)) > npc_game.STEP
        shade[steps | np.isnan(part)] = 20
        image = Image.fromarray(shade[::-1].astype(np.uint8))
        per, half = npc_game.roomworld.PER_FOOT, len(grid) // 2
        return {
            'picture': self.picture(image), 'per_foot': per,
            'left': (c0 - half) / per, 'top': (r1 - half) / per,
            'size': [int(c1 - c0), int(r1 - r0)],
            'doors': [[float(v) for v in at] for _, at, _ in
                      npc_game.doors(room)],
            'things': [[t.name[:-4], t.place[0] / 256, t.place[1] / 256]
                       for t in room.groups[0] if t.name[-4:] == '.RUN'
                       and t.name != npc_game.FLAG
                       and (t.name[:1] != 'P' or t.name == 'PSHOP.RUN')]
            if room.groups else []}


class Handler(BaseHTTPRequestHandler):
    desk = key = None
    server_version, sys_version = 'sfassets', ''

    def log_message(self, *_):
        pass

    def answer(self, status, kind, raw):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; "
                         "style-src 'unsafe-inline'; script-src "
                         "'unsafe-inline'; base-uri 'none'; form-action "
                         "'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def json(self, status, data):
        self.answer(status, 'application/json',
                    json.dumps(data, ensure_ascii=True).encode())

    def discard_body(self):
        """Drain only a bounded rejected POST body, never parse or apply it.

        Closing a socket with unread request bytes may send a TCP reset on
        Windows before the client receives the intentional 400/403 response.
        Keep the existing strict size and authentication checks.
        """
        size = self.headers.get('Content-Length', '')
        if self.command != 'POST' or not size.isdigit() or len(size) > 8:
            return
        count = int(size)
        if count > MOST:
            return
        old_timeout = self.connection.gettimeout()
        try:
            self.connection.settimeout(1.0)
            self.rfile.read(count)
        except OSError:
            pass
        finally:
            self.connection.settimeout(old_timeout)

    def allowed(self, key):
        """Another web page cannot know the key, nor send this Host."""
        port = self.server.server_address[1]
        good = self.headers.get('Host') in (f'127.0.0.1:{port}',
                                            f'localhost:{port}')
        if good and hmac.compare_digest(key.encode(), self.key.encode()):
            return True
        self.discard_body()
        self.answer(403, 'text/plain', b'use the address that sfassets.py '
                    b'printed')
        return False

    def do_GET(self):
        parts = urlsplit(self.path)
        words = {k: v[0] for k, v in parse_qs(parts.query).items()}
        if not self.allowed(words.get('key', '')):
            return
        if parts.path == '/':
            self.answer(200, 'text/html; charset=utf-8', PAGE.read_bytes())
        elif parts.path == '/picture' and \
                words.get('name') in self.desk.pictures:
            self.answer(200, 'image/png', self.desk.pictures[words['name']])
        else:
            self.answer(404, 'text/plain', b'not here')

    def do_POST(self):
        if not self.allowed(self.headers.get('X-Key', '')):
            return
        name = self.path.strip('/')
        size = self.headers.get('Content-Length', '')
        if name not in ('info', 'new', 'read', 'check', 'save', 'build',
                        'faces', 'map') or not size.isdigit() or \
                int(size) > MOST or self.headers.get(
                    'Content-Type') != 'application/json':
            self.discard_body()
            self.json(400, {'error': 'not a request of this page'})
            return
        try:
            ask = json.loads(self.rfile.read(int(size)))
            self.json(200, getattr(self.desk, name)(ask))
        except AssetError as e:
            self.json(422, {'error': str(e)})
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            traceback.print_exc()
            self.json(422, {'error': f'{type(e).__name__}: {e}'})
        except OSError as e:
            self.json(422, {'error': str(e)})


def server(folder, stage, args):
    """A server that is not running yet, and the address to open."""
    if not Path(folder).is_dir():
        raise AssetError('E_MISSING', f'{folder}: no such folder')
    key = secrets.token_urlsafe(16)
    kind = type('Bound', (Handler,), {'desk': Desk(folder, stage, args),
                                      'key': key})
    http = ThreadingHTTPServer(('127.0.0.1', args.port), kind)
    http.daemon_threads = True
    return http, f'http://127.0.0.1:{http.server_address[1]}/?key={key}'


def serve(folder, stage, args):
    http, address = server(folder, stage, args)
    print(f'Open {address}\nonly this computer can; Ctrl+C ends it',
          flush=True)
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        http.server_close()
        http.RequestHandlerClass.desk.shown.cleanup()
