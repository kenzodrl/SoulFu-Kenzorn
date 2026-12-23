"""Residents in the real engine: conversations, a quest, saves, two players.
Needs the same settings as test_game.py; what is missing is skipped. Every
play is a new process with an empty home folder of its own."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .fixtures import HERE
from .test_game import GAME, PREVIEW
from sfpipe import npc, npc_game, npc_view, patch, sdf, staging

PLAY = os.environ.get('SFPIPE_PLAY') or (
    PREVIEW and str(Path(PREVIEW).with_name('sfplay')))
EXAMPLES = sorted((HERE.parent / 'examples/npc').glob('*.json'))
FISH, HEAL = 124, 34
ONE = (npc_view.QA / '_play.txt').read_text()
TWO = (npc_view.QA / '_two.txt').read_text()

# Hero 0 meets Wilbur, says yes, gives up, says yes again and delivers.
QUEST = '''
let town room
expect npcs:CNFISHER = 1
expect npcs:KZFLAG = 2
let xp hero:0+70
let coins hero:0+188
set bag:0 0
hop 0 CNFISHER 30 0
wait 14
expect talk:0+14 = 0
shot ask
tap 0 RB
wait 14
expect talk:0+14 = 1
expect state:0 = 2
shot quest
tap 0 A
wait 14
expect talk:0+17 = 0
shot accepted
# without a fish there is nothing to hand over: "Still looking", "I give up"
expect talk:0+20 = 2
tap 0 DOWN
tap 0 A
wait 14
pass gave up
hop 0 CNFISHER -200 0
wait 14
expect talk:0 = -1
hop 0 CNFISHER 30 0
wait 14
set item:0+224 124
tap 0 RB
wait 14
expect talk:0+20 = 2
tap 0 A
wait 14
expect talk:0+20 = 3
shot deliver
tap 0 A
wait 14
expect bag:0:124 = 0
expect bag:0:34 = 1
expect hero:0+70 = $xp
expect hero:0+188 = $coins
shot thanks
pass delivered and was paid once
tap 0 A
wait 60
'''
# He still knows, takes nothing and gives nothing.
AGAIN = '''
set item:0+225 124
hop 0 CNFISHER 30 0
wait 14
%s
wait 20
expect talk:0+14 = 1
expect talk:0+20 = 0
shot again
%s
wait 14
%s
wait 14
expect bag:0:124 = 1
expect bag:0:34 = 1
pass no second reward
'''
PAD = ('tap 0 RB', 'tap 0 A', 'tap 0 A')
SAVE = '''
hop 0 CNFISHER -100 0
wait 30
expect state:0 = 0
tap 0 START
until modal = 1
wait 4
tap 0 DOWN 3
tap 0 A
until win:WSAVE = 1
wait 10
tap 0 DOWN
wait 3
tap 0 A
wait 14
shot saved
tap 0 B
wait 8
quit
'''
LOAD = '''
until win:KZINTRO = 1
wait 5
attach 1
tap 0 A
until win:WMAIN = 1
wait 14
tap 0 DOWN
tap 0 A
until win:WLOADER = 1
wait 14
tap 0 DOWN
wait 2
seek 0 RIGHT focus 2
tap 0 A
until play = 1
until state:0 = 0
wait 60
'''

SCRIPTS = {
    # The guard walks his way, minds nobody, and gives nothing when hit.
    'guard': ONE + '''
expect npcs:CNGUARD = 1
expect npc:CNGUARD+78 = 0
expect npcw:CNGUARD+76 = 65535
expect npc:CNGUARD+210 = 0
expect helpers:0 = 0
let all chars
let xp hero:0+70
let drops drops
mark
wait 750
expect far:CNGUARD > 600
expect far:CNGUARD < 800
expect far:CNSMITH < 50
expect far:CNFISHER < 50
expect far:CNNOTICE < 10
expect far:CNVILLAG > 300
pass everybody keeps to the routine
shot routine
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
hurt CNGUARD 0
wait 60
expect npcs:CNGUARD = 1
expect npc:CNGUARD+82 > 0
expect hero:0+70 = $xp
expect chars = $all
expect drops = $drops
expect helpers:0 = 0
pass hits give no experience, items or allies
quit
''',
    # Quest, the same room again after another one, and a save.
    'quest': ONE + QUEST + AGAIN % PAD + '''
enter 0 -1
wait 30
expect npcs:CNFISHER = 0
let out room
expect $out != $town
enter 0 $town
wait 60
expect npcs:CNFISHER = 1
expect npcs:CNGUARD = 1
expect npcs:CNSMITH = 1
expect npcs:CNNOTICE = 1
expect npcs:CNVILLAG = 2
set item:0+225 0
''' + AGAIN % PAD + SAVE,
    # Accepted but not delivered also survives, and can still be given up.
    'half': ONE + '''
let town room
set bag:0 0
hop 0 CNFISHER 30 0
wait 14
tap 0 RB
wait 14
tap 0 A
wait 14
tap 0 B
wait 14
enter 0 -1
wait 30
enter 0 $town
wait 60
expect npcs:KZFLAG = 1
hop 0 CNFISHER 30 0
wait 14
tap 0 RB
wait 14
expect talk:0+20 = 2
shot remembered
pass the first step is remembered
tap 0 DOWN
tap 0 A
wait 14
quit
''',
    # Two heroes at the same resident, on pages of their own.
    'two': TWO + '''
set item:0+224 124
set item:1+224 124
hop 0 CNFISHER 30 -15
hop 1 CNFISHER 30 15
wait 14
expect talk:0+14 = 0
expect talk:1+14 = 0
tap 0 RB
wait 14
expect talk:0+14 = 1
expect talk:1+14 = 0
expect state:0 = 2
expect state:1 = 0
shot one-talks
tap 1 RB
wait 14
tap 1 DOWN
wait 4
expect talk:0+17 = 0
expect talk:1+17 = 1
shot both
pass the choices are apart
tap 1 UP
tap 0 A
wait 14
expect talk:0+20 = 3
# hero 1 still reads the question; "I will" is no longer offered there
tap 1 A
wait 14
expect talk:1+14 != 1
expect bag:1:124 = 1
hop 1 CNFISHER -200 0
wait 14
hop 1 CNFISHER 30 15
wait 14
tap 1 RB
wait 14
expect talk:1+20 = 3
shot race
# both say "Here it is" in the same frame
down 0 A
down 1 A
wait 3
up 0 A
up 1 A
wait 14
let first bag:0:34
let second bag:1:34
print $first
print $second
let fish0 bag:0:124
let fish1 bag:1:124
print $fish0
print $fish1
expect $first != $second
expect $first != $fish0
expect $second != $fish1
shot paid
pass one reward for one fish
quit
''',
    # Two heroes at different residents.
    'apart': TWO + '''
hop 0 CNFISHER 30 0
hop 1 CNNOTICE 40 0
wait 14
tap 0 RB
tap 1 RB
wait 14
expect talk:0+14 = 1
expect talk:1+14 = 1
expect talk:0+20 = 2
expect talk:1+20 = 2
let box talk:1+12
expect talk:0+12 != $box
shot apart
tap 1 B
wait 10
expect talk:0+14 = 1
expect talk:1+14 != 1
expect state:1 = 0
mark
axis 1 0 25000
wait 20
axis 1 0 0
expect moved:1 > 0
expect moved:0 = 0
pass one talks while the other one walks
quit
''',
    # A full bag is asked first; nothing is taken.
    'full': ONE + '''
hop 0 CNFISHER 30 0
wait 14
set bag:0 48
tap 0 RB
wait 14
tap 0 A
wait 14
expect talk:0+20 = 2
pass a full bag has no fish to give
quit
'''}

# Two boxes side by side: the prompt belongs to the nearer one.
NEAR = ONE + '''
hop 0 CNLEFT 30 0
wait 14
expect talk:0+14 = 0
let left talk:0+12
hop 0 CNRIGHT 30 0
wait 14
expect talk:0+14 = 0
let right talk:0+12
expect $left != $right
tap 0 RB
wait 14
hop 0 CNLEFT 30 0
wait 14
expect talk:0+14 = 1
expect talk:0+12 = $right
pass the nearer one talks and is not interrupted
quit
'''

FOUR = (npc_view.QA / 'four.txt').read_text().split('shot four-town')[0]
KEYS = (npc_view.QA / 'mixed.txt').read_text().split('# the pad walks')[0]
# Two players on one keyboard. The game gives the second one no keys, so T, G,
# F and H to walk and R for the Talk item are bound here, as a person does in
# the controls window.
BOTH = KEYS.replace('seek 0 DOWN pick 2', 'seek 0 DOWN pick 1').replace(
    'expect type:1 = 2\nexpect bind:1:0 = 1\n', 'expect type:1 = 1\n'
    'bind 1 3 21\nbind 1 5 23\nbind 1 6 10\nbind 1 7 9\nbind 1 8 11\n')
KINDS = {
    # Four conversations with one resident at once.
    'four': FOUR + '''
hop 0 CNFISHER 25 -25
hop 1 CNFISHER 30 -8
hop 2 CNFISHER 30 8
hop 3 CNFISHER 25 25
wait 14
expect talk:0+14 = 0
expect talk:1+14 = 0
expect talk:2+14 = 0
expect talk:3+14 = 0
tap 0 RB
tap 1 RB
tap 3 RB
wait 14
tap 1 DOWN
wait 6
expect talk:0+17 = 0
expect talk:1+17 = 1
expect talk:2+14 = 0
expect talk:3+17 = 0
expect state:0 = 2
expect state:2 = 0
shot four
tap 1 B
wait 10
expect talk:0+14 = 1
expect talk:1+14 != 1
expect talk:3+14 = 1
pass four players, four conversations
quit
''',
    # Player 1 on the keyboard and mouse, player 2 on a pad.
    'keys': KEYS + '''
hop 0 CNFISHER 30 -15
hop 1 CNFISHER 30 15
wait 14
key PageDown
wait 14
expect talk:0+14 = 1
expect talk:1+14 = 0
tap 0 RB
wait 14
expect talk:1+14 = 1
key Down
wait 5
expect talk:0+17 = 1
expect talk:1+17 = 0
shot keys
key Backspace
wait 10
expect talk:0+14 != 1
expect talk:1+14 = 1
pass keyboard and pad have their own conversation
quit
''',
    # The first player has Enter and Backspace, the second one the four keys.
    # Talk is given to that one: an Elf starts with another ability there.
    'board': BOTH + '''
set item:1+245 2
hop 0 CNFISHER 30 -15
hop 1 CNFISHER 30 15
wait 14
key PageDown
wait 14
expect talk:0+14 = 1
expect talk:1+14 = 0
shot board-ask
key R
wait 14
expect talk:1+14 = 1
key G
wait 5
expect talk:0+17 = 0
expect talk:1+17 = 1
key T
wait 5
expect talk:1+17 = 0
shot board
key H
wait 14
expect talk:1+20 = 2
expect talk:0+14 = 1
key F
wait 10
expect talk:1+14 != 1
expect talk:0+14 = 1
key Backspace
wait 10
expect talk:0+14 != 1
pass two players on one keyboard
quit
''',
    # An animal that walks, one that follows, and three that can be hurt.
    'kinds': ONE + '''
expect npcs:CNDOG = 1
expect npcs:CNPET = 1
expect npcs:CNWALL = 1
let xp hero:0+70
let drops drops
expect helpers:0 = 0
mark
hop 0 CNPET 60 0
wait 200
expect near:0:CNPET < 480
expect far:CNPET > 100
expect far:CNDOG > 250
expect npcw:CNPET+76 = 65535
expect helpers:0 = 0
shot animals
pass follows without being a companion
hurt CNWEAK 0
hurt CNWEAK 0
hurt CNWEAK 0
wait 100
expect npcs:CNWEAK = 1
expect npc:CNWEAK+82 = 10
expect hero:0+70 = $xp
expect drops = $drops
pass a neutral one is hurt, never killed, and gives nothing
quit
''',
    # A guard of the good side against a creature of the other one.
    'fight': ONE + '''
expect npc:CNKNIGHT+78 = 2
expect npc:CNBANDIT+78 = 1
expect npcw:CNKNIGHT+76 = 65535
expect helpers:0 = 0
let xp hero:0+70
shot sides
# the dice decide when the first hit lands
wait 300
until npc:CNKNIGHT+82 < 200
until npc:CNBANDIT+82 < 200
expect helpers:0 = 0
shot fight
hurt CNPRIZE 0
hurt CNPRIZE 0
wait 200
expect npcs:CNPRIZE = 0
expect hero:0+70 > $xp
expect helpers:0 = 0
pass both sides fight, and only the enemy gives experience
quit
'''}

HURT = {'takes_damage': True, 'blocks': True}
SIDE = {'body': {**HURT, 'fights': True, 'hits': 200, 'team': 'good'}}
SWORD = {'class': 'soldier', 'right': 'SWORD'}
CROWDS = {'kinds': {
    'CNDOG': ('animal', {'animal': 'CWUFF'}, [-10, -14], {'routine': [
        {'walk': [4, 0]}, {'wait': 1}, {'walk': [0, 0]}, {'wait': 1}]}),
    'CNPET': ('animal', {'animal': 'CWUFF', 'subtype': 1}, [6, -14],
              {'body': {'follows': True}}),
    'CNWALL': ('merchant', {'class': 'dwarf'}, [16, 4],
               {'body': {'blocks': True}, 'talk': 'Wait here.'}),
    'CNWEAK': ('resident', {'class': 'elf'}, [-14, 14],
               {'body': {**HURT, 'hits': 20}})
}, 'fight': {
    'CNKNIGHT': ('guard', SWORD, [-6, 16], SIDE),
    'CNBANDIT': ('guard', SWORD, [-6, 11], {
        'body': {**SIDE['body'], 'team': 'monster'}}),
    'CNPRIZE': ('guard', SWORD, [18, 2], {
        'body': {**SIDE['body'], 'team': 'monster', 'hits': 20, 'xp': 100}})
}}


@unittest.skipUnless(GAME and PLAY and Path(PLAY).is_file(),
                     'SFPIPE_GAME or sfplay is not set')
class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix='sfpipe-npc-'))
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.source = sdf.open_source(GAME)
        cls.stage = staging.new(cls.dir / 'stage', cls.source)
        game = npc.Game(cls.source)
        cls.found = [npc.load(p, game, ('items',)) for p in EXAMPLES]
        cls.reports = npc_game.build(cls.found, cls.stage)
        for d in cls.found:
            npc_game.place(d, cls.stage)
        cls.archive = cls.stage.package()
        near = cls.two_boxes(game)
        pool = ThreadPoolExecutor(max(2, os.cpu_count() or 2))
        cls.addClassCleanup(pool.shutdown)
        run = {n: pool.submit(cls.play, n, SCRIPTS[n]) for n in SCRIPTS}
        run['near'] = pool.submit(cls.play, 'near', NEAR, archive=near)
        for n in KINDS:
            run[n] = pool.submit(cls.play, n, KINDS[n], archive=cls.crowd(
                game, n) if n in CROWDS else None)
        run['before'] = pool.submit(cls.play, 'before', ONE + SAVE.replace(
            'hop 0 CNFISHER -100 0\n', ''), archive=GAME)
        saved = cls.dir / 'played'
        keys = ('key PageDown', 'key Return', 'key Return')
        run['quest'].result(), run['before'].result()
        run['loaded'] = pool.submit(
            cls.play, 'loaded', LOAD + AGAIN.replace(
                'set item:0+225 124\n', '') % keys + 'quit\n',
            saved / 'quest/new/home')
        run['older'] = pool.submit(
            cls.play, 'older', LOAD + 'print npcs:CNFISHER\n'
            'print npcs:CNGUARD\nshot older\nquit\n',
            saved / 'before/new/home')
        cls.logs = {n: r.result() for n, r in run.items()}

    @classmethod
    def two_boxes(cls, game):
        stage, found = staging.new(cls.dir / 'near', cls.source), []
        for name, x in (('CNLEFT', 14), ('CNRIGHT', 10.5)):
            data = npc.read(HERE.parent / 'examples/npc/notice.json')
            data |= {'id': name, 'place': {**data['place'], 'at': [x, -12]}}
            data['talk']['range'] = 6
            found.append(npc.complete(data, game, (), name))
        npc_game.build(found, stage)
        for d in found:
            npc_game.place(d, stage)
        return stage.package()

    @classmethod
    def crowd(cls, game, folder):
        """Some of every kind that the examples do not show."""
        stage, found = staging.new(cls.dir / folder, cls.source), []
        for name, (kind, look, at, more) in CROWDS[folder].items():
            found.append(npc.complete({
                'schema': npc.SCHEMA, 'version': 1, 'id': name, 'name': name,
                'type': kind, 'look': look,
                'place': {'room': 'TOWN000', 'at': at}, **more}, game,
                tuple(npc.ALLOW), name))
        npc_game.build(found, stage)
        for d in found:
            npc_game.place(d, stage)
        return stage.package()

    @classmethod
    def play(cls, name, script, home=None, archive=None):
        path, out = cls.dir / f'{name}.txt', cls.dir / 'played' / name
        path.write_text(script)
        words = [sys.executable, str(HERE.parent / 'native/play.py'), PLAY,
                 str(archive or cls.archive), str(out), str(path)]
        done = subprocess.run(words + (['--home', str(home)] if home else []),
                              capture_output=True, text=True)
        log = (out / 'new/probe.log')
        keep = os.environ.get('SFPIPE_KEEP')
        if keep:
            (Path(keep) / name).mkdir(parents=True, exist_ok=True)
            for f in (out / 'new').glob('*.*'):
                if f.suffix in ('.bmp', '.log'):
                    shutil.copy(f, Path(keep) / name / f.name)
        return done.returncode, log.read_text() if log.is_file() else \
            done.stderr

    def good(self, name, *said):
        code, log = self.logs[name]
        self.assertEqual(code, 0, log[-600:])
        for words in said:
            self.assertIn(f'PASS {words}', log)

    def test_nearer_one(self):
        self.good('near', 'the nearer one talks and is not interrupted')

    def test_routine_and_no_gain(self):
        self.good('guard', 'everybody keeps to the routine',
                  'hits give no experience, items or allies')

    def test_quest_once(self):
        self.good('quest', 'gave up', 'delivered and was paid once')
        self.assertEqual(self.logs['quest'][1].count('no second reward'), 2)

    def test_quest_half_way(self):
        self.good('half', 'the first step is remembered')

    def test_full_bag(self):
        self.good('full', 'a full bag has no fish to give')

    def test_two_players(self):
        self.good('two', 'the choices are apart', 'one reward for one fish')

    def test_four_players(self):
        self.good('four', 'four players, four conversations')

    def test_keyboard_and_pad(self):
        self.good('keys', 'keyboard and pad have their own conversation')

    def test_one_keyboard(self):
        self.good('board', 'two players on one keyboard')

    def test_other_kinds(self):
        self.good('kinds', 'follows without being a companion',
                  'a neutral one is hurt, never killed, and gives nothing')

    def test_fighters(self):
        self.good('fight', 'both sides fight, and only the enemy gives experience')

    def test_two_residents(self):
        self.good('apart', 'one talks while the other one walks')

    def test_saves(self):
        """Load in a new process; and a save from before the residents."""
        self.good('quest')
        self.good('before')
        self.good('loaded', 'no second reward')
        self.good('older')
        # A known limit, in the manual: the room of an old save is full of
        # "gone" marks, so new residents only come in a new game.
        self.assertEqual(re.findall(r'npcs:\w+ = (\d+)', self.logs['older'][1]),
                         ['0', '0'])

    def test_patch_there_and_back(self):
        data = patch.make(self.source, self.stage.source(), title='five')
        self.assertEqual(data['needs'], ['items', 'objects'])
        other = staging.new(self.dir / 'other', self.source)
        before = {n: other.source().read(n) for n in ('TOWN000.SRF',)}
        with self.assertRaises(sdf.AssetError):
            patch.to_stage(data, other, allow=('objects',))
        patch.to_stage(data, other, allow=('objects', 'items'))
        self.assertEqual(len(npc_game.compile_stage(other)), 8)
        self.assertEqual(other.verify(), [])
        for f in data['files']:
            self.assertEqual(sdf.sha256(other.source().read(f['name'])),
                             f['after']['sha256'])
        patch.to_stage(data, other, back=True)
        self.assertEqual(other.changes, [])
        self.assertEqual(other.verify(), [])
        self.assertEqual(sorted(other.source().names()),
                         sorted(self.source.names()))
        for n, raw in before.items():
            self.assertEqual(other.source().read(n), raw)
