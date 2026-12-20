"""English quick references in the original 25 by 15 book format."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1])
check='--check' in sys.argv
def read(name):
    return (root/(name+'.SRC')).read_text(encoding='latin1')
def page(rows):
    assert len(rows)<=15,rows
    for line in rows:
        assert len(line)<=25 and line.isascii(),line
    return ''.join(x.ljust(25) for x in rows).ljust(375).encode('ascii')
def insert(name,old,rows):
    p=root/(name+'.DAT')
    src=p.read_bytes()
    data=b''.join(page(r) for r in rows)
    assert len(data)%750==0
    if check:
        assert len(src)==old*375+len(data) and src[375:375+len(data)]==data,name
    else:
        assert len(src)==old*375,name
        p.write_bytes(src[:375]+data+src[375:])
registry=read('ITEMREG')
names=['GUIDE','SPELLS','BEASTS','ARMS','ROGUE']
book=read('IBOOK')
for i,title in enumerate(names):
    before=f'STANDARD.ItemName("BOOK", "{5-i}",'
    after=f'STANDARD.ItemName("BOOK", "{title}",'
    if check:
        assert after in book
    else:
        assert book.count(before)==1
        book=book.replace(before,after)
if not check:
    (root/'IBOOK.SRC').write_text(book,encoding='latin1')
spells=[]
costs=[]
for line in registry.splitlines():
    if not line.strip().startswith('RegisterItem(ITEM_SPELL_'): continue
    fields=[v.strip() for v in line.split('(')[1].split(')')[0].split(',')]
    script=fields[1].split(':')[1].split('.')[0]
    assert read(script) and (not check or (root/(script+'.RUN')).stat().st_size)
    key=fields[0][11:]
    prefix={'ENCHANT':'ENCHANT_', 'FLAME_BRAND':'BRAND_', 'ICE_BRAND':'BRAND_'}.get(key,'')
    cost=re.search(r'^#define '+prefix+r'MANA_COST +([0-9]+)',read(script),re.M)
    assert cost,(fields[0],script)
    costs.append(int(cost[1]))
    spells.append((key.replace('_',' ').title().replace('Iceball','Ice Ball'),int(fields[-3]),int(fields[-2])))
assert len(spells)==24
rows=[]
for level in (10,20,30,40):
    group=[name.ljust(18)+str(mana).rjust(3) for name,req,mana in spells if req==level]
    assert len(group)==6
    rows.append(['  KENZORN   /   ORBS','',f'  Intelligence {level}+','','  Spell          Max MP','']+['  '+v for v in group]+['','  Required capacity,','  not cost per cast.'])
rows[-1][-2:]=['  Turn the page for','  casting costs.']
insert('BKMAGIC1',11,rows)
insert('BKGUIDE',19,[
 ['  TINKER  /  RECIPES','',' Hold Tinker. Choose a',' direction, then release',' once the icon appears.','',' Direction   Build    INT',' Up          Ammo      15',' Up right    Gonne     20',' Right       Gronnade  20',' Down right  Flamer    25',' Down        Tanke     25',' Down left   Hedgehog  25',' Left        Recon     25',' Up left     Copter    30'],
 ['  TINKER  /  RISK',''," G'nome: release neutral",' for workshop. Repeat',' to cancel. Aim to build.','',' Copter, 30 INT',' Base chance        25%'," G'nome levels 1-4  35%"," G'nome levels 5-7  40%"," G'nome levels 8+   45%",'',' Leave a helper slot.',' Failure can hurt you',' and cost items.'],
 ['  EXPLORATION  /  XP','',' Earn XP in battle and',' on your first visit to',' each room. A map shows',' the way. Enter the room',' to claim the reward.','',' Return whenever you',' like. Leaving loot or',' going back costs no XP',' or Diligence.','',' Complete shop requests',' for extra XP.'],
 ['  LEVELS 5 TO 10','',' You can gain every',' level with XP alone.',' Medals are optional.','',' New rooms give more XP',' from level 5. Opening',' a chest also earns XP.','',' Spend five points each',' level. Stats stop at 50.',' Open your status panel',' to see the next target.'],
 ["  G'nome  /  WORKSHOP",'',' Hold Tinker. Wait for',' the icon, then release',' at center. Hold again,',' aim and release.','',' N  Lamp    NE Scanner',' E  Sights  SE Engineer',' S  Pilot   SW Crown',' W  Sniper  NW Bazooka','',' Each new hat costs 3',' rounds. Repeat to swap',' or take it off for free.'],
 ['  FIELD KIT','',' The Scanner marks loot,',' traps and hidden foes.',' The Crown spends ammo',' to mend your machines.','',' Build a gun with an',' empty space in your bag.',' Equip in the right hand.','',' Sniper       Bazooka',' L6  INT 30   L8  INT 35',' 6 to build   8 to build',' 2 per shot   3 per shot'],
])
insert('BKBEAST',19,[
 ['  LUMPKINS','',' Watch the others when',' a Lumpkin falls. Nearby',' fighters can scatter',' before regrouping.','',' A rider stays mounted.',' A stunned creature does',' not run. The group may',' hold its ground near a',' drop or water.','',' Use the opening to',' help a wounded ally.'],
 ['  ELECTRIC ATTACKS','',' Sparks warn of a shock.',' Move out of the firing',' arc before it strikes.','',' A Watcher can counter',' from up close, even if',' you stand behind it.','',' A blue Spork Wraithe',' uses lightning at range',' and a great sword when',' you close the gap.']])
assert (root/'BKROGUE.DAT').stat().st_size==7*375
assert (root/'BKARMS.DAT').stat().st_size==12*375
print('5 book identities, 12 reference pages, 24 orb requirements and 25x15 bounds checked')

# Keep chapter offsets and ornament rows stable. Replace the obsolete
# Centaur and trap mechanics with roles verified against CPLAYER.
import textwrap
pages = [
('Soldier','Keep your shield ready when you close the gap. Your short sword and body armor give you a steady start.', 'Your party can command one extra helper. Share the front line with a squire.'),
('Wizard','Check your first spell before you charge in. You start with either Missile or Poison Cloud.', 'A dagger costs no mana. Save a mana potion for the next crowded room.'),
('Healer','You start with a hammer, a shield, Kiss and three healing potions.', 'Stay close enough to help a fallen ally. Watch your own health before you join the front line.'),
("G'nome",'Keep the Gonne loaded. Hold Tinker and point up to build ammo. Aim up and left for the Copter.', 'Every two INT above 15 add one point of Gonne handling, up to ten. You still need ammo.'),
('Elf','Start a fight at range with your enchanted bow. Your two quivers hold ten arrows apiece.', 'Switch to your dagger when enemies close in. Your high DEX is a good reason to keep moving.'),
('Mystic','Your short sword is ready even when your mana runs low.', 'Check your starting spell. You have either Knock or Disenchant. Choose new orbs by INT and maximum mana.'),
("D'warf",'Let your armor take the first hit. The pick axe needs strength, and you have plenty.', 'Keep your shield close. You start with meat but no healing potion. Visit the shop before a long trip.'),
('Hubbin','Use Hide to choose your next opening. Your dagger carries poison.', 'You start with two fish and a ring. Mira at the general store will trade three keys for one fish.')]
guide=root/'BKGUIDE.DAT'
buf=bytearray(guide.read_bytes())
assert len(buf)==25*375
for i,(title,one,two) in enumerate(pages,17):
    pos=i*375
    divider=bytes(buf[pos+25:pos+50])
    assert divider.startswith(b'\x03\x04')
    lines=[' '+title,'']+textwrap.wrap(one,23,break_long_words=False)+['']+textwrap.wrap(two,23,break_long_words=False)
    block=bytearray(page(lines))
    block[25:50]=divider
    if check:
        assert buf[pos:pos+375]==block,title
    else:
        buf[pos:pos+375]=block
if not check: guide.write_bytes(buf)
print('All eight playable class pages checked. Checked class page offsets.')

# The ten original spell pages describe an earlier spell system.
# Pair each entry with the same script used by ITEMREG.
hints={
 'Missile':'Fire a magic shot.',
 'Poison Cloud':'Spread poison at range.',
 'Animate Dead':'Raise a fallen fighter.',
 'Entangle':'Hold a foe in place.',
 'Disenchant':'Strip an enchantment.',
 'Knock':'Face the lock first.',
 'Flame Wall':'Set a line of fire.',
 'Lightning Bolt':'Aim down a clear lane.',
 'Teleport':'Move in a flash.',
 'Enchant':'Imbue an item.',
 'Mapping':'Reveal nearby rooms.',
 'Luck':'Try your luck.',
 'Fireball':'Hurl a ball of fire.',
 'Ice Ball':'Launch a freezing shot.',
 'Levitate':'Rise above the floor.',
 'Petrify':'Turn a foe to stone.',
 'Portal':'Keep a helper slot free.',
 'Deflect':'Ward off incoming shots.',
 'Firestorm':'Rain fire on a group.',
 'Haste':'Speed up a target.',
 'Invisibility':'Slip out of sight.',
 'Morph':'Change a target\'s form.',
 'Flame Brand':'Add fire to a weapon.',
 'Ice Brand':'Add ice to a weapon.',
}
assert set(hints)=={name for name,_,_ in spells}
cards=[['  CASTING  /  MANA','',' The first four tables',' show what an orb asks',' of its wielder.','',' Each field card lists',' the usual MP cost of',' one cast. Check your',' current mana before',' you use a spell.','',' Watch for a cursor.',' Some spells need you',' to choose a target.']]
for base in range(0,24,3):
    level=spells[base][1]
    card=[f'  FIELD NOTES   INT {level}+', '']
    for n in range(base,base+3):
        name,req,_=spells[n]
        assert req==level
        card.extend([f' {name:<18} {costs[n]} MP',' '+hints[name],'',''])
    cards.append(card)
assert re.search(r'^#define POTION_MANA_COST +2$',read('IBRAND'),re.M)
cards.append(['  ENCHANTING','',' The usual costs on',' these cards are for',' equipment.','',' When you enchant a',' healing or mana potion,',' the cost is 2 MP.','',' Disenchant can strip',' magic from an item.',' Check the target',' before you commit.'])
p=root/'BKMAGIC1.DAT'
buf=p.read_bytes()
assert len(buf)==15*375 and len(cards)==10
data=b''.join(page(lines) for lines in cards)
if check:
    assert buf[5*375:]==data
else:
    p.write_bytes(buf[:5*375]+data)
print('24 spell cards verified against script mana costs and item registry')
