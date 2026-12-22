"""Runs the parts of the game scripts (.SRC) that choose models and textures.

Which pieces a character wears is decided by its own ModelSetup() function,
and the items by ITEMREG.SRC. Copying those rules into tables would go stale,
so this module interprets the scripts themselves. It knows only what these
functions use; anything else returns 0 and is listed in `World.unknown`.

The language: two spaces per block, no semicolons, names in any case. All
bitwise operators share one level, as in source/dcodesrc.c.
"""
import re

from .errors import AssetError
from .sdf import text

TOKEN = re.compile(r'''\s*(?:(?P<str>"[^"]*")|(?P<num>\d+\.\d*|\.\d+|\d+)|'''
                   r'''(?P<name>[A-Za-z_]\w*)|'''
                   r'''(?P<op>\+\+|--|<<|>>|==|!=|<=|>=|&&|\|\||'''
                   r'''[-+*/%&|^<>=!(),.~]))''')
LEVELS = [('||', '&&'), ('==', '!=', '<', '>', '<=', '>='),
          ('&', '|', '^', '<<', '>>'), ('+', '-'), ('*', '/', '%')]
FUNCTION = re.compile(r'(?:(int|float)\s+)?(\w+)\s*\(([^()]*)\)$', re.I)
DECLARATION = re.compile(r'(int|float)\s+(\w[\w\s,]*)$', re.I)
STEP_LIMIT = 200000
# Engine calls that GENERIC.SRC must not replace. Every other unknown name is
# looked up there, as the script compiler of the game does.
ENGINE = {'FINDSELF', 'MODELASSIGN', 'SYSTEMGET', 'SYSTEMSET', 'STRING'}


class File(str):
    """A "FILE:NAME.EXT" value."""


class Pointer:
    """An object, or a place inside it such as self+MODEL_HEAD_FILE."""

    def __init__(self, thing, offset=0):
        self.thing, self.offset = thing, offset

    def key(self):
        return id(self.thing), self.offset

    def __eq__(self, other):
        return isinstance(other, Pointer) and self.key() == other.key()

    def __hash__(self):
        return hash(self.key())


class Thing:
    """Memory of one character: bytes, equipped items and model slots."""

    def __init__(self, **values):
        self.memory, self.items, self.slots = {}, {}, {}
        self.first = values


class Return(Exception):
    pass


def _tokens(line):
    out, at = [], 0
    while at < len(line):
        if line[at] == '/' and line[at:at + 2] == '//':
            break
        m = TOKEN.match(line, at)
        if not m:
            if line[at:].strip().startswith('//') or not line[at:].strip():
                break
            raise AssetError('E_UNSUPPORTED', f'script text {line[at:]!r}')
        kind = m.lastgroup
        value = m[kind]
        # A comment can only start between two tokens.
        if value == '/' and line[m.start(kind):m.start(kind) + 2] == '//':
            break
        out.append((kind, value.upper() if kind == 'name' else value))
        at = m.end()
    return out


class Script:
    """Functions of one file, still as text lines: {NAME: (args, block)}."""

    def __init__(self, name, raw):
        self.name, self.defines, self.functions = name, {}, {}
        body = None
        for line in text(raw).split('\n'):
            line = line.replace('\t', '  ')
            bare = line.strip()
            if not bare or bare.startswith('//'):
                continue
            if bare.startswith('#'):
                part = bare.split(None, 2)
                if part[0].lower() == '#define' and len(part) == 3:
                    self.defines[part[1].upper()] = part[2]
                continue
            indent = len(line) - len(line.lstrip(' '))
            if indent == 0:
                m = FUNCTION.match(re.sub(r'\s*//.*', '', bare))
                body = []
                if m:
                    args = [a.split()[-1].upper() for a in m[3].split(',')
                            if a.strip()]
                    self.functions[m[2].upper()] = (args, body)
            elif body is not None:
                body.append((indent // 2, bare))


class World:
    """All scripts of one source, with the few engine calls they need."""

    def __init__(self, source):
        self.source, self.scripts, self.unknown = source, {}, {}
        defines = Script('DEFINE', source.read('DEFINE.TXT')).defines \
            if 'DEFINE.TXT' in source else {}
        self.defines = defines
        self.offsets, self.kinds = {}, {}
        if 'DEFINE.TXT' in source:
            for line in text(source.read('DEFINE.TXT')).split('\n'):
                m = re.match(r'#proper\s+(\w+)\s+(\w)\s+(\d+)', line)
                if m:
                    self.offsets[m[1].upper()] = int(m[3])
                    self.kinds[m[1].upper()] = m[2]
        self.item, self.grip, self.binding = 0, 0, 0
        self.registry, self.family = {}, {}
        self.strings, self.steps, self.language = {}, 0, None
        if 'ITEMREG.SRC' in source:
            self.call('ITEMREG', 'SETUP', [], Pointer(Thing()))

    # ---- scripts and values
    def script(self, name):
        name = name.upper()
        if name not in self.scripts:
            file = name + '.SRC'
            self.scripts[name] = Script(name, self.source.read(file)) \
                if file in self.source else None
        return self.scripts[name]

    def define(self, script, name):
        """Text of a #define, from the script first and then DEFINE.TXT."""
        if script and name in script.defines:
            return script.defines[name]
        return self.defines.get(name)

    def value(self, name):
        """Number of a name of DEFINE.TXT."""
        got = self.define(None, name.upper())
        if got is None:
            raise AssetError('E_MISSING', f'{name}: not in DEFINE.TXT')
        return int(re.match(r'\d+', got)[0])

    def has(self, script, function):
        s = self.script(script)
        return bool(s and function.upper() in s.functions)

    def call(self, script, function, args, me):
        s = self.script(script)
        if not s or function.upper() not in s.functions:
            raise AssetError('E_MISSING', f'{script}.{function}: no such '
                             'script function')
        names, block = s.functions[function.upper()]
        run = _Run(self, s, me)
        run.vars.update(zip(names, list(args) + [0] * len(names)))
        try:
            run.block(block, 0, len(block))
        except Return as r:
            return r.args[0]
        return 1

    def start(self):
        self.steps, self.unknown, self.strings = 0, {}, {}

    # ---- engine functions
    def engine(self, name, args, me):
        method = getattr(self, 'do_' + name.lower(), None)
        if method is None:
            self.unknown[name] = self.unknown.get(name, 0) + 1
            return 0
        return method(me, *args)

    def do_findself(self, me):
        return me

    def do_findbinding(self, me):
        return 0

    def do_findowner(self, me):
        return 0

    def do_rolldice(self, me, count, sides):
        return count                    # lowest roll: always the same model

    def do_modelassign(self, me, place, value):
        if isinstance(place, Pointer):
            place.thing.slots[place.offset] = value
        return 1

    def do_filereadbyte(self, me, where, offset):
        if isinstance(where, Pointer):
            return where.thing.memory.get(where.offset + offset, 0)
        name = str(where).split(':', 1)[-1].upper()
        raw = self.source.read(name)
        return raw[offset] if offset < len(raw) else 0

    def do_string(self, me, number):
        return ('string', number)

    def do_stringclear(self, me, where):
        self.strings[where] = ''
        return 1

    def do_stringappend(self, me, where, what, limit=0):
        self.strings[where] = self.strings.get(where, '') + str(what or '')
        return 1

    def do_stringappendnumber(self, me, where, what, limit=0):
        return self.do_stringappend(me, where, str(what))

    def do_stringlanguage(self, me, number):
        if self.language is None:
            self.language = self.source.read('ENGLISH.LAN') \
                if 'ENGLISH.LAN' in self.source else b''
        at = int.from_bytes(self.language[number * 4 + 1:number * 4 + 4], 'big')
        if number < 1 or not 0 < at < len(self.language):
            return ''
        return self.language[at:].split(b'\0', 1)[0].decode('latin-1')

    def do_systemget(self, me, what, a=0, b=0):
        names = self._system_names()
        name = names.get(what)
        if name == 'SYS_ITEMFAMILY':
            return self.family.get(a, a)
        if name == 'SYS_ITEMINDEX':
            return self.item
        if name == 'SYS_WEAPONGRIP':
            return self.grip
        if name and name.startswith('SYS_ITEMREGISTRY'):
            return self.registry.get(a, {}).get(name[16:].lower(), 0)
        self.unknown[name or f'SystemGet {what}'] = 1
        return 0

    def do_systemset(self, me, what, a=0, b=0, value=0):
        name = self._system_names().get(what)
        if name == 'SYS_ITEMREGISTRYCLEAR':
            self.registry, self.family = {}, {}
        elif name and name.startswith('SYS_ITEMREGISTRY'):
            self.registry.setdefault(a, {})[name[16:].lower()] = value
        elif name == 'SYS_ITEMFAMILY':
            for i in range(b):
                self.family[a + i] = value + i
        elif name == 'SYS_WEAPONGRIP':
            self.grip = a or b or value
        elif name == 'SYS_WEAPONMODELSETUP':
            self._weapon(me)
        else:
            self.unknown[name or f'SystemSet {what}'] = 1
        return 1

    def _system_names(self):
        if not hasattr(self, '_names'):
            self._names = {int(v.split()[0]): k for k, v in
                           self.defines.items() if k.startswith('SYS_')
                           and v.split()[0].isdigit()}
        return self._names

    def _weapon(self, me):
        """The engine's SYS_WEAPONMODELSETUP: ask the item in that hand."""
        hand = (self.grip - self.value('MODEL_LEFT_FILE')) // 24 & 3
        me.thing.slots[self.grip] = 0
        self.item = self.get(me, ('EQLEFT', 'EQRIGHT', 'EQSPEC1',
                                  'EQSPEC2')[hand])
        script = script_of(self.registry.get(self.item, {}).get('script'))
        if script and self.has(script, 'ModelSetup'):
            self.call(script, 'ModelSetup', [], me)

    # ---- properties
    def get(self, pointer, name):
        if not isinstance(pointer, Pointer) or name not in self.offsets:
            return 0
        store = pointer.thing.items if self.kinds[name] == 'E' \
            else pointer.thing.memory
        return store.get(pointer.offset + self.offsets[name], 0)

    def put(self, pointer, name, value):
        if isinstance(pointer, Pointer) and name in self.offsets:
            kind = self.kinds[name]
            store = pointer.thing.items if kind == 'E' \
                else pointer.thing.memory
            if kind in 'BW' and isinstance(value, int):
                value &= 0xFF if kind == 'B' else 0xFFFF
            store[pointer.offset + self.offsets[name]] = value


def script_of(value):
    """'KZTHROW' for the value FILE:KZTHROW.RUN."""
    if isinstance(value, File):
        return value[5:].rsplit('.', 1)[0]
    return None


class _Run:
    """One running function: its variables and the expression reader."""

    def __init__(self, world, script, me):
        self.world, self.script, self.me, self.vars = world, script, me, {}

    def block(self, lines, start, end):
        i = start
        while i < end:
            self.world.steps += 1
            if self.world.steps > STEP_LIMIT:
                raise AssetError('E_UNSUPPORTED', f'{self.script.name}: the '
                                 'script does not finish')
            depth, line = lines[i]
            after = i + 1
            while after < end and lines[after][0] > depth:
                after += 1
            words = _tokens(line)
            if not words:
                i += 1
                continue
            first = words[0][1]
            if first == 'IF':
                yes = self.evaluate(words[1:])
                other = after < end and lines[after][0] == depth and \
                    re.match(r'else\b', lines[after][1], re.I)
                stop = after
                if other:
                    stop = after + 1
                    while stop < end and lines[stop][0] > depth:
                        stop += 1
                if yes:
                    self.block(lines, i + 1, after)
                elif other:
                    self.block(lines, after + 1, stop)
                i = stop
                continue
            if first == 'WHILE':
                while self.evaluate(words[1:]):
                    self.block(lines, i + 1, after)
                    self.world.steps += 1
                    if self.world.steps > STEP_LIMIT:
                        break
                i = after
                continue
            if first == 'RETURN':
                raise Return(self.evaluate(words[1:]) if words[1:] else 1)
            if first in ('INT', 'FLOAT') and len(words) > 1:
                i += 1
                continue
            self.statement(words)
            i += 1

    def statement(self, words):
        if words[-1][1] in ('++', '--') and words[-1][0] == 'op':
            step = 1 if words[-1][1] == '++' else -1
            self.assign(words[:-1], self.evaluate(words[:-1]) + step)
            return
        depth = 0
        for i, (kind, value) in enumerate(words):
            depth += (value == '(') - (value == ')') if kind == 'op' else 0
            if kind == 'op' and value == '=' and depth == 0:
                self.assign(words[:i], self.evaluate(words[i + 1:]))
                return
        self.evaluate(words)

    def assign(self, words, value):
        if len(words) == 1:
            self.vars[words[0][1]] = value
        elif len(words) == 3 and words[1][1] == '.':
            self.world.put(self.name(words[0][1]), words[2][1], value)
        else:
            raise AssetError('E_UNSUPPORTED', f'{self.script.name}: target '
                             f'{[w[1] for w in words]}')

    def evaluate(self, words):
        self.words, self.at, saved = words, 0, \
            (getattr(self, 'words', None), getattr(self, 'at', 0))
        try:
            value = self.level(0)
            if self.at != len(words):
                raise AssetError('E_UNSUPPORTED', f'{self.script.name}: '
                                 f'{" ".join(w[1] for w in words)}')
            return value
        finally:
            self.words, self.at = saved

    def peek(self):
        return self.words[self.at] if self.at < len(self.words) \
            else (None, None)

    def take(self, expected=None):
        got = self.peek()
        if got[0] is None or (expected and got[1] != expected):
            raise AssetError('E_UNSUPPORTED', f'{self.script.name}: expected '
                             f'{expected or "more"} in '
                             f'{" ".join(w[1] for w in self.words)}')
        self.at += 1
        return got

    def level(self, n):
        if n == len(LEVELS):
            return self.unary()
        left = self.level(n + 1)
        while self.peek()[0] == 'op' and self.peek()[1] in LEVELS[n]:
            op = self.take()[1]
            left = _apply(op, left, self.level(n + 1))
        return left

    def unary(self):
        kind, value = self.peek()
        if kind == 'op' and value in '-!':
            self.take()
            inner = self.unary()
            return int(not inner) if value == '!' else -inner
        return self.atom()

    def atom(self):
        kind, value = self.take()
        if kind == 'num':
            return float(value) if '.' in value else int(value)
        if kind == 'str':
            body = value[1:-1]
            return File(body.upper()) if body.upper().startswith('FILE:') \
                else body
        if value == '(':
            got = self.level(0)
            self.take(')')
            return got
        if kind != 'name':
            raise AssetError('E_UNSUPPORTED', f'{self.script.name}: {value}')
        if self.peek() == ('op', '.'):
            self.take()
            member = self.take()[1]
            if self.peek() == ('op', '('):
                args = self.arguments()
                if self.world.has(value, member):
                    return self.world.call(value, member, args, self.me)
                self.world.unknown[f'{value}.{member}'] = 1
                return 0
            return self.world.get(self.name(value), member)
        if self.peek() == ('op', '('):
            args = self.arguments()
            if value in ('INT', 'TOINT'):
                return int(args[0])
            if value in ('FLOAT', 'TOFLOAT'):
                return float(args[0])
            if value in self.script.functions:
                return self.world.call(self.script.name, value, args, self.me)
            if value not in ENGINE and self.world.has('GENERIC', value):
                return self.world.call('GENERIC', value, args, self.me)
            return self.world.engine(value, args, self.me)
        return self.name(value)

    def arguments(self):
        self.take('(')
        args = []
        while self.peek() != ('op', ')'):
            args.append(self.level(0))
            if self.peek() == ('op', ','):
                self.take()
        self.take(')')
        return args

    def name(self, name):
        if name in self.vars:
            return self.vars[name]
        got = self.world.define(self.script, name)
        if got is not None:
            return self.evaluate(_tokens(got))
        return 0                        # variables start at zero


def _apply(op, a, b):
    if op == '==':
        return int(a == b)
    if op == '!=':
        return int(a != b)
    if op == '&&':
        return int(bool(a) and bool(b))
    if op == '||':
        return int(bool(a) or bool(b))
    if isinstance(a, Pointer) and op in '+-':
        return Pointer(a.thing, a.offset + (b if op == '+' else -b))
    if not all(isinstance(x, (int, float)) for x in (a, b)):
        return 0
    if op == '+':
        return a + b
    if op == '-':
        return a - b
    if op == '*':
        return a * b
    if op in '/%' and not b:
        return 0
    if op == '/':
        return int(a / b) if isinstance(a, int) and isinstance(b, int) \
            else a / b
    if op == '%':
        return a % b
    if op in ('<', '>', '<=', '>='):
        return int({'<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b}[op])
    a, b = int(a), int(b)
    return {'&': a & b, '|': a | b, '^': a ^ b, '<<': a << (b & 31),
            '>>': a >> (b & 31)}[op]
