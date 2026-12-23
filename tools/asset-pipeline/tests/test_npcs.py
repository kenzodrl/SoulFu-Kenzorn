"""Definitions of residents and objects, their scripts, rooms and patches.
Everything here is invented; what needs the engine is in test_npc_game.py."""
import copy
import http.client
import json
import os
import re
import threading
import unittest
from unittest import mock

from .fixtures import HERE, town_folder
from .test_files import Case
from sfpipe import assembly, npc, npc_game, npc_page, npc_script, patch, sdf, srf, staging
from sfpipe.errors import CODES

WORKER = {
    'schema': 'sfpipe-npc', 'version': 1, 'id': 'CNSMITH', 'name': 'Smith',
    'type': 'worker', 'look': {'class': 'dwarf', 'right': 'HAMMER'},
    'routine': {'work': 'slash_right', 'times': 2},
    'place': {'room': 'HALL', 'at': [0, -10], 'facing': 'north'}}
BOX = {
    'schema': 'sfpipe-npc', 'version': 1, 'id': 'CNBOX', 'name': 'Box',
    'type': 'object', 'look': {'model': 'WORM', 'textures': [
        'SKIN', 'SKIN', 'SKIN']},
    'talk': 'Nothing in it.', 'place': {'room': 'HALL', 'at': [-10, 20]}}
QUEST = {
    **WORKER, 'id': 'CNQUEST', 'name': 'Asks', 'type': 'quest',
    'routine': 'stand', 'flags': ['accepted', 'paid'],
    'place': {'room': 'HALL', 'at': [20, 10]},
    'talk': {
        'start': [{'if': {'flag': 'paid'}, 'go': 'thanks'}, {'go': 'ask'}],
        'pages': {
            'ask': {'text': 'A fish?', 'choices': [
                {'text': 'Yes', 'set': 'accepted'},
                {'text': 'Here', 'if': {'flag': 'accepted'}, 'take': 'FISH',
                 'give': 'HEAL', 'set': 'paid', 'go': 'thanks'}]},
            'thanks': {'text': 'Good.'}}}}


def changed(data, path, value):
    """A copy with one field changed: 'talk.pages.ask.text'."""
    data = copy.deepcopy(data)
    where, *rest = path.split('.')
    at = data
    while rest:
        at = at.setdefault(where, {}) if isinstance(at, dict) \
            else at[int(where)]
        where, *rest = rest
    if isinstance(at, list):
        at[int(where)] = value
    else:
        at[where] = value
    return data


class Npc(Case):
    def setUp(self):
        super().setUp()
        town_folder(self.game)
        self.before = {p.name: p.read_bytes() for p in self.game.iterdir()}
        self.source = sdf.open_source(self.game)
        self.known = npc.Game(self.source)
        self.stage = staging.new(self.dir / 'stage', self.source)

    def good(self, data, *allow):
        return npc.complete(data, self.known, allow)

    def bad(self, code, data, words='', allow=()):
        with self.assertRaises(sdf.AssetError) as caught:
            npc.complete(data, self.known, allow)
        self.assertEqual(caught.exception.code, code, caught.exception)
        self.assertIn(words, str(caught.exception))


class Definitions(Npc):
    def test_defaults_give_nothing_away(self):
        for data in (WORKER, BOX):
            d = self.good(data)
            self.assertEqual(d['needs'], [])
            self.assertEqual((d['body']['team'], d['body']['xp']),
                             ('neutral', 0))
            self.assertFalse(d['body']['blocks'] or d['body']['fights'] or
                             d['body']['follows'] or d['body']['takes_damage'])

    def test_wrong_fields(self):
        for code, path, value, words in (
                ('E_NAME', 'id', 'smith', 'capital letters'),
                ('E_NAME', 'id', 'CTOOLONGNAME', ''),
                ('E_COLLISION', 'id', 'CVILLAGE', 'reserved'),
                ('E_NPC', 'version', 2, 'schema'),
                ('E_NPC', 'name', '', 'needs a text'),
                ('E_NPC', 'name', 'x' * 25, 'at most 24'),
                ('E_NPC', 'name', 'Jo\u00e3o', 'cannot show'),
                ('E_NPC', 'name', 'a"b', 'cannot show'),
                ('E_NPC', 'type', 'king', 'resident'),
                ('E_NPC', 'colour', 1, 'unknown field'),
                ('E_NPC', 'look.class', 'druid', 'druid'),
                ('E_NPC', 'look.face', 16, '0 to 15'),
                ('E_NPC', 'look.hair', 'plaid', 'chestnut'),
                ('E_NPC', 'look.helmet', 'HAMMER', 'not worn there'),
                ('E_NPC', 'look.left', 'FISH', 'shows nothing'),
                ('E_MISSING', 'look.right', 'SPOON', 'no such item'),
                ('E_NPC', 'look', {'class': 'elf', 'model': 'WORM'}, 'one of'),
                ('E_MISSING', 'look', {'animal': 'CDODO'}, 'creature'),
                ('E_NPC', 'looks', [{}] * 8, 'at most 8'),
                ('E_NPC', 'body.team', 'good', 'ally'),
                ('E_NPC', 'body.xp', 10, 'only an enemy'),
                ('E_NPC', 'body.fights', True, 'has a side'),
                ('E_NPC', 'body.takes_damage', True, 'in the way'),
                ('E_NPC', 'body.hits', 9999, '1 to 250'),
                ('E_NPC', 'body.speed', 3, 'unknown field'),
                ('E_NPC', 'routine', 'dance', 'patrol'),
                ('E_NPC', 'routine', {'patrol': [[0, 0]]}, 'two or more'),
                ('E_NPC', 'routine', [{'walk': [0, 99]}], '-40 to 40'),
                ('E_NPC', 'routine', [{'wait': 0}], '0.1'),
                ('E_NPC', 'routine', [{'fly': 1}], 'needs one of'),
                ('E_ANIM', 'routine', {'rest': 'sit'}, 'cannot do'),
                ('E_ANIM', 'routine', {'work': 'hammer'}, 'cannot do'),
                ('E_NPC', 'place.at', [0], '[x, y]'),
                ('E_NPC', 'place.at', [0, 1e6], 'number'),
                ('E_NPC', 'place.facing', 'up', 'degrees'),
                ('E_NPC', 'place.look', 1, 'looks'),
                ('E_NPC', 'flags', [str(i) for i in range(9)], 'small'),
                ('E_NPC', 'flags', {'a': 0, 'b': 0}, 'same number')):
            with self.subTest(path=path, value=value):
                self.bad(code, changed(WORKER, path, value), words)
        self.bad('E_MISSING', changed(BOX, 'look.model', 'SHIP'), 'model')
        self.bad('E_MISSING', changed(BOX, 'look.textures', ['MOON'] * 3))
        self.bad('E_NPC', changed(BOX, 'look.textures', ['SKIN']), 'layers')
        self.bad('E_NPC', changed(BOX, 'routine', {'wait': 1}))
        self.bad('E_NPC', {k: v for k, v in BOX.items() if k != 'talk'})

    def test_everything_wrong_is_told_at_once(self):
        data = changed(changed(WORKER, 'body.hits', 0), 'type', 'king')
        self.bad('E_NPC', data, 'body.hits')
        self.bad('E_NPC', data, 'king')

    def test_wrong_conversations(self):
        ask = 'talk.pages.ask.choices.'
        for code, path, value, words in (
                ('E_MISSING', ask + '0.go', 'moon', 'not a page'),
                ('E_MISSING', ask + '0.set', 'moon', 'not in flags'),
                ('E_MISSING', ask + '0.if', {'flag': 'moon'}, 'flags'),
                ('E_MISSING', ask + '1.take', 'SPOON', 'no such item'),
                ('E_NPC', ask + '1.give', {'item': 'HEAL', 'count': 9}, '8'),
                ('E_NPC', ask + '0.text', 'x' * 29, 'at most 28'),
                ('E_NPC', ask + '0.if', {'moon': 1}, 'one of'),
                ('E_NPC', 'talk.pages.ask.choices',
                 [{'text': 'a'}] * 5, 'at most 4'),
                ('E_NPC', 'talk.pages.ask.next', 'thanks', 'never'),
                ('E_NPC', 'talk.pages.lost', {'text': 'x'}, 'no page leads'),
                ('E_NPC', 'talk.start', [{'if': {'flag': 'paid'},
                                          'go': 'ask'}], 'last rule'),
                ('E_NPC', 'talk.open', 'shout', 'near'),
                ('E_NPC', 'talk.range', 40, '2 to 15'),
                ('E_NPC', 'talk.pages.thanks.text', 'a // b', 'cannot show')):
            with self.subTest(path=path, value=value):
                self.bad(code, changed(QUEST, path, value), words, ('items',))
        self.bad('E_MISSING', changed(QUEST, 'flags', []), 'needs at least',
                 ('items',))

    def test_permissions(self):
        fight = {'fights': True, 'blocks': True, 'takes_damage': True,
                 'team': 'good'}
        for data, words in (
                (changed(WORKER, 'body', {'blocks': True}), ['block']),
                (changed({**WORKER, 'routine': 'stand'}, 'body',
                         {'follows': True}), ['follow']),
                (changed({**WORKER, 'routine': 'stand'}, 'body', fight),
                 ['block', 'combat', 'damage']),
                (changed({**WORKER, 'routine': 'stand'}, 'body', {
                    **fight, 'team': 'monster', 'xp': 9}),
                 ['block', 'damage', 'enemy', 'xp']),
                (QUEST, ['items'])):
            self.assertEqual(self.good(data, *npc.ALLOW)['needs'], words)
            for w in words:
                self.bad('E_PERMIT', data, f'--allow {w}',
                         [x for x in words if x != w])
        self.refused('E_UNSUPPORTED', self.good, WORKER, 'everything')

    def test_reward_without_memory(self):
        path = 'talk.pages.ask.choices.'
        once = changed(QUEST, path + '1.set', [])
        self.bad('E_PERMIT', once, 'repeat-reward', ('items',))
        # A state that somebody can take back does not protect anything.
        back = changed(QUEST, path + '0.clear', 'paid')
        self.bad('E_PERMIT', back, 'repeat-reward', ('items',))
        # Only the wrong one of two states is remembered for good.
        self.assertEqual(self.good(changed(QUEST, path + '1.set', [
            'accepted', 'paid']), 'items')['needs'], ['items'])

    def test_long_text_becomes_pages(self):
        d = self.good(changed(BOX, 'talk', 'word ' * 60))
        pages = d['talk']['pages']
        self.assertGreater(len(pages), 1)
        self.assertTrue(all(len(p['lines']) <= 5 and all(
            len(x) <= 30 for x in p['lines']) for p in pages))
        self.assertEqual([p['next'] for p in pages],
                         [p['name'] for p in pages[1:]] + ['close'])

    def test_broken_files(self):
        path = self.dir / 'x.json'
        for words in ('{', '[1]', '{"id": 1, "id": 2}', '"x"', 'null'):
            path.write_text(words)
            with self.assertRaises(sdf.AssetError):
                npc.load(path, self.known)
        self.refused('E_MISSING', npc.load, self.dir / 'no.json', self.known)


class Scripts(Npc):
    def test_same_definition_same_script(self):
        one = npc_script.write(self.good(QUEST, 'items'))
        self.assertEqual(one, npc_script.write(self.good(QUEST, 'items')))
        self.assertNotIn(b'\r', one)
        found = npc_script.check('CNQUEST.SRC', one)
        self.assertEqual((found['allowed'], found['flags']),
                         (['items'], {'accepted': 0, 'paid': 1}))

    def test_limits_of_the_compiler(self):
        many = {**WORKER, 'looks': [{'face': i} for i in range(1, 8)],
                'talk': {'pages': {'a': {'text': 'w' * 30 + ' ' + 'z' * 30,
                                         'choices': [
                    {'text': 'x' * 28, 'go': 'a'}] * 4}}},
                'routine': [{'walk': [1, i]} for i in range(24)]}
        for data in (many, QUEST, BOX, WORKER):
            for line in npc_script.write(self.good(data, 'items')).decode(
                    ).split('\n'):
                code = line.split('//')[0]
                self.assertLessEqual(len(re.findall(
                    r'"[^"]*"|\w+|[^\s\w]', code)), 60, line)
                self.assertEqual((len(code) - len(code.lstrip())) % 2, 0)

    def test_the_look_is_the_one_of_the_definition(self):
        d = self.good({**WORKER, 'looks': [{'right': None}]})
        npc_game.build([d], self.stage)
        world = assembly.open_world(self.stage.source())
        for look, models in ((0, ['PLAYER.DDD', 'WORM.DDD']),
                             (1, ['PLAYER.DDD'])):
            found = assembly.character(world, 'CNSMITH', byte_223=look)
            self.assertEqual([p['model'] for p in found['pieces']], models)

    def test_only_own_scripts(self):
        raw = npc_script.write(self.good(WORKER))
        for wrong in (raw.replace(b'KZNPC.Keep(self)', b'self.money = 9'),
                      raw.replace(b'Allowed: -', b'Allowed: magic'),
                      b'int Spawn()\n  return 1\n', b'', b'\xff' * 9):
            self.refused('E_SCRIPT', self.stage.apply, 'CNSMITH.SRC', wrong)
        for name in ('CPLAYER.SRC', 'KZNPC.SRC'):
            with self.assertRaises(sdf.AssetError):
                self.stage.apply(name, raw)
        self.refused('E_UNSUPPORTED', self.stage.apply, 'CNSMITH.RUN', b'x')
        self.assertEqual(self.stage.changes, [])

    def test_missing_references(self):
        raw = npc_script.write(self.good(BOX))
        # The shared scripts are not there yet.
        self.refused('E_MISSING', self.stage.apply, 'CNBOX.SRC', raw)
        npc_game.build([self.good(BOX)], self.stage)
        (self.stage.tree / 'WORM.DDD').unlink()
        self.refused('E_MISSING', npc_game.check_script, 'CNBOX.SRC', raw,
                     self.stage.source())


class Places(Npc):
    def setUp(self):
        super().setUp()
        self.found = {d['id']: d for d in (
            self.good(WORKER), self.good(BOX), self.good(QUEST, 'items'))}
        npc_game.build(list(self.found.values()), self.stage)

    def room(self):
        return srf.decode(self.stage.source().read('HALL.SRF'), 'HALL.SRF')

    def put(self, **changes):
        d = {**copy.deepcopy(self.found['CNSMITH']), **changes}
        return npc_game.room_with(d, self.stage.source(), 'HALL.SRF',
                                  d['place'])

    def at(self, x, y):
        return [{'room': 'HALL.SRF', 'at': [x, y], 'facing': 0., 'look': 0}]

    def test_append_only(self):
        old = self.room().groups[0]
        npc_game.place(self.found['CNSMITH'], self.stage)
        npc_game.place(self.found['CNQUEST'], self.stage)
        things = self.room().groups[0]
        self.assertEqual(things[:len(old)], old)
        self.assertEqual([t.name for t in things[len(old):]], [
            'CNSMITH.RUN', 'CNQUEST.RUN', 'KZFLAG.RUN', 'KZFLAG.RUN'])
        self.assertEqual([t.detail for t in things[len(old):]],
                         [0xF8, 0xF8, 0xF8, 0xF9])
        # Again: nothing new. Another place: the same entry moves.
        self.assertFalse(npc_game.place(self.found['CNQUEST'], self.stage)[0][
            'changed'])
        moved = {**self.found['CNSMITH'], 'place': self.at(5, -12)}
        raw = npc_game.room_with(moved, self.stage.source(), 'HALL.SRF',
                                 moved['place'])[0]
        self.assertEqual([t.name for t in srf.decode(raw).groups[0]],
                         [t.name for t in things])

    def test_bad_places(self):
        for x, y, code, words in (
                (12.8, 10, 'E_PLACE', 'ledge'),     # half in it
                (90, 90, 'E_PLACE', 'no floor'),
                (10, -9, 'E_COLLISION', 'GUARD')):
            with self.subTest(at=(x, y)):
                with self.assertRaises(sdf.AssetError) as caught:
                    self.put(place=self.at(x, y))
                self.assertEqual(caught.exception.code, code)
                self.assertIn(words, str(caught.exception))
        self.assertIn('no door leads', self.put(place=self.at(10, 10),
                                                routine=[])[1][0])
        self.assertEqual(self.put()[1], [])
        number, at, way = npc_game.doors(self.room())[0]
        x, y = at + way * 2
        with self.assertRaises(sdf.AssetError) as caught:
            self.put(place=self.at(float(x), float(y)))
        self.assertIn(f'door of wall {number}', str(caught.exception))

    def test_routes(self):
        self.put(place=self.at(0, 10), routine=[{'walk': [-5.0, 0.0]}])
        with self.assertRaises(sdf.AssetError) as caught:
            self.put(place=self.at(0, 10), routine=[{'walk': [0.0, 20.0]}])
        self.assertIn('cannot walk', str(caught.exception))

    def test_states(self):
        npc_game.place(self.found['CNQUEST'], self.stage)
        twin = self.good({**QUEST, 'id': 'CNTWIN', 'place': {
            'room': 'HALL', 'at': [20, 15]}}, 'items')
        npc_game.build([twin], self.stage)
        self.refused('E_COLLISION', npc_game.place, twin, self.stage)
        friend = {**WORKER, 'id': 'CNFRIEND', 'other_flags': {'theirs': 1},
                  'place': {'room': 'HALL', 'at': [0, 20]},
                  'talk': {'start': [
                      {'if': {'flag': 'theirs'}, 'go': 'b'}, {'go': 'a'}],
                      'pages': {'a': {'text': 'No.'}, 'b': {'text': 'Yes.'}}}}
        found = self.good(friend)
        npc_game.build([found], self.stage)
        npc_game.place(found, self.stage)
        far = self.good({**friend, 'other_flags': {'theirs': 5}})
        npc_game.build([far], self.stage, replace=True)
        self.refused('E_MISSING', npc_game.place, far, self.stage)

    def test_build_before_place(self):
        d = self.good({**WORKER, 'id': 'CNNEW'})
        self.refused('E_MISSING', npc_game.place, d, self.stage)
        other = self.good({**WORKER, 'name': 'Other'})
        self.refused('E_SCRIPT', npc_game.place, other, self.stage)
        self.refused('E_COLLISION', npc_game.build, [other], self.stage)
        npc_game.build([other], self.stage, replace=True)

    def test_id_of_the_game(self):
        for name in ('CBEAST', 'CPLAYER'):
            d = self.good({**WORKER, 'id': name})
            self.refused('E_COLLISION', npc_game.build, [d], self.stage,
                         None, True)

    def test_blocking(self):
        """A solid one may not shut the way between two doors."""
        d = self.good({**WORKER, 'routine': 'stand', 'body': {
            'blocks': True}}, 'block')
        room, name = self.room(), 'HALL.SRF'
        floor = npc_game.Floor(self.stage.source(), room, name)
        npc_game.check_place(d, d['place'][0], room, floor, [], [])
        wide = {**d, 'body': {**d['body'], 'radius': 0.8}}
        with mock.patch.object(npc_game, 'BODY', 40):
            self.refused('E_PLACE', npc_game.check_place, wide,
                         d['place'][0], room, floor, [], [])


class Patches(Npc):
    def test_there_and_back(self):
        d = self.good(QUEST, 'items')
        npc_game.build([d], self.stage)
        npc_game.place(d, self.stage)
        data = patch.make(self.source, self.stage.source(), title='one')
        self.assertEqual(data, patch.make(self.source, self.stage.source(),
                                          title='one'))
        self.assertEqual([f['name'] for f in data['files']], [
            'CNQUEST.SRC', 'KZFLAG.SRC', 'KZNPC.SRC', 'KZTALK.SRC',
            'HALL.SRF'])
        self.assertEqual(data['needs'], ['items', 'objects'])
        other = staging.new(self.dir / 'other', self.source)
        for allow in ((), ('items',), ('objects',)):
            self.refused('E_GAMEPLAY', patch.to_stage, data, other,
                         allow=allow)
        self.assertEqual(other.changes, [])
        patch.to_stage(data, other, allow=('items', 'objects'))
        self.assertEqual(other.verify(), [])
        patch.to_stage(data, other, back=True)
        self.assertEqual(sorted(other.source().names()),
                         sorted(self.before))
        for name, raw in self.before.items():
            self.assertEqual(other.source().read(name), raw)

    def test_folder_and_archive_are_one(self):
        d = self.good(QUEST, 'items')
        npc_game.build([d], self.stage)
        packed = sdf.open_source(self.stage.package())
        old = sdf.open_source(staging.new(self.dir / 'b', self.source
                                          ).package())
        data = patch.make(self.source, self.stage.source())
        self.assertEqual(data, patch.make(old, packed))
        self.assertEqual(data, patch.make(self.source, packed))
        patch.check(data, packed, back=True)
        other = staging.new(self.dir / 'other', old)
        patch.to_stage(data, other, allow=('items',))
        self.assertEqual(other.source().read('CNQUEST.SRC'),
                         npc_script.write(d))

    def test_a_patch_cannot_hide_a_permission(self):
        d = self.good(QUEST, 'items')
        npc_game.build([d], self.stage)
        data = patch.make(self.source, self.stage.source())
        lie = {**data, 'needs': []}
        lie['sha256'] = patch._digest({k: v for k, v in lie.items()
                                       if k != 'sha256'})
        other = staging.new(self.dir / 'other', self.source)
        self.refused('E_PATCH', patch.to_stage, lie, other)

    def test_revert(self):
        npc_game.build([self.good(BOX)], self.stage)
        npc_game.place(self.good(BOX), self.stage)
        self.stage.revert()
        self.assertEqual(sorted(self.stage.source().names()),
                         sorted(self.before))
        self.assertEqual(self.stage.verify(), [])


class Page(Npc):
    """The local page: what it refuses, and the same checks as the tool."""

    def setUp(self):
        super().setUp()
        self.folder = self.dir / 'defs'
        self.folder.mkdir()
        args = mock.Mock(port=0, program=None, compiler=None)
        with mock.patch.dict(os.environ, clear=False) as env:
            env.pop('SFPIPE_PREVIEW', None)
            self.http, self.address = npc_page.server(self.folder, self.stage,
                                                      args)
        self.port = self.http.server_address[1]
        self.key = self.address.split('key=')[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.RequestHandlerClass.desk.shown.cleanup)
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)

    def ask(self, name, data=None, method='POST', **headers):
        link = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30)
        self.addCleanup(link.close)
        link.request(method, name, None if data is None else json.dumps(data),
                     {'X-Key': self.key, 'Content-Type': 'application/json',
                      **headers})
        got = link.getresponse()
        raw = got.read()
        return got.status, json.loads(raw) if raw[:1] == b'{' else raw

    def test_only_this_page(self):
        self.assertEqual(self.http.server_address[0], '127.0.0.1')
        self.assertEqual(self.ask('/', method='GET')[0], 403)
        good = '/?key=' + self.key
        self.assertEqual(self.ask(good, method='GET')[0], 200)
        self.assertEqual(self.ask(good, method='GET', Host='evil.example')[0],
                         403)
        self.assertEqual(self.ask('/info', {}, **{'X-Key': 'x'})[0], 403)
        self.assertEqual(self.ask('/info', {}, **{
            'Content-Type': 'text/plain'})[0], 400)
        for name in ('/serve', '/__init__', '/program', '/../sfassets.py'):
            self.assertEqual(self.ask(name, {})[0], 400)

    def test_only_its_folder(self):
        for name in ('../x.json', 'a/b.json', 'x.txt', '.json', 'c:x.json',
                     '', None, 'x.json/..'):
            for action in ('read', 'save', 'new'):
                self.assertEqual(self.ask(f'/{action}', {
                    'name': name, 'type': 'guard', 'text': json.dumps(BOX)
                    })[0], 422, name)
        self.assertEqual(list(self.dir.glob('*.json')), [])

    def test_work(self):
        text = json.dumps(BOX)
        info = self.ask('/info', {})[1]
        self.assertEqual(info['files'], [])
        self.assertIn('HAMMER', info['items']['right'])
        self.assertEqual(self.ask('/save', {'name': 'box.json', 'text': text})[
            0], 200)
        self.assertEqual(self.ask('/read', {'name': 'box.json'})[1]['text'],
                         text)
        status, said = self.ask('/save', {'name': 'box.json', 'text': '{'})
        self.assertEqual((status, said['error'][:7]), (422, '[E_NPC]'))
        quest = {'name': 'q.json', 'text': json.dumps(QUEST)}
        self.assertIn('E_PERMIT', self.ask('/check', quest)[1]['error'])
        self.assertEqual(self.ask('/check', {**quest, 'allow': ['items']})[1][
            'needs'], ['items'])
        self.assertEqual(self.ask('/map', {'room': 'HALL'})[0], 200)
        made = self.ask('/build', {'name': 'box.json', 'text': text})[1]
        self.assertTrue(made['rooms'][0]['changed'])
        self.assertIn('CNBOX.RUN', [t.name for t in srf.decode(
            self.stage.source().read('HALL.SRF')).groups[0]])


class Commands(Npc):
    def test_from_nothing_to_a_room(self):
        path = self.dir / 'box.json'
        path.write_text(json.dumps(BOX))
        stage = str(self.stage.path)
        self.tool('npc', 'check', path, '--source', self.game)
        made = self.tool('npc', 'build', path, '--stage', stage, '--out',
                         self.dir / 'out')
        self.assertEqual(made['built'][0]['rules']['experience'], 0)
        self.assertTrue((self.dir / 'out/CNBOX.npc.json').is_file())
        self.tool('npc', 'place', path, '--stage', stage)
        self.tool('patch', 'make', self.dir / 'box.patch', self.game, stage)
        status, _, err = self.run_tool('npc', 'build', path)
        self.assertEqual(status, 2)
        self.assertIn('--stage', err)
        quest = self.dir / 'quest.json'
        quest.write_text(json.dumps(QUEST))
        status, _, err = self.run_tool('npc', 'check', quest, '--source',
                                       self.game)
        self.assertEqual(status, 2)
        self.assertIn('E_PERMIT', err)
        self.refused('E_COLLISION', npc.together, [self.good(BOX)] * 2)

    def test_new(self):
        for kind in npc.TYPES:
            path = self.dir / f'my-{kind}.json'
            self.tool('npc', 'new', kind, path)
            self.assertEqual(npc.read(path)['type'], kind)
        self.assertEqual(self.run_tool('npc', 'new', 'object', path)[0], 2)

    def test_codes(self):
        words = ''.join((HERE.parent / 'sfpipe' / f'{n}.py').read_text()
                        for n in ('npc', 'npc_game', 'npc_page', 'npc_script', 'npc_view'))
        for code in set(re.findall(r"'(E_[A-Z]+)'", words)):
            self.assertIn(code, CODES)


if __name__ == '__main__':
    unittest.main()
