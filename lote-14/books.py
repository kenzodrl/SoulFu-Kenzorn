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
for line in registry.splitlines():
    if not line.strip().startswith('RegisterItem(ITEM_SPELL_'): continue
    fields=[v.strip() for v in line.split('(')[1].split(')')[0].split(',')]
    script=fields[1].split(':')[1].split('.')[0]
    assert read(script) and (not check or (root/(script+'.RUN')).stat().st_size)
    spells.append((fields[0][11:].replace('_',' ').title(),int(fields[-3]),int(fields[-2])))
assert len(spells)==24
rows=[]
for level in (10,20,30,40):
    group=[name.ljust(18)+str(mana).rjust(3) for name,req,mana in spells if req==level]
    assert len(group)==6
    rows.append(['  KENZORN   /   ORBS','',f'  Intelligence {level}+','','  Spell          Max MP','']+['  '+v for v in group]+['','  Required capacity,','  not cost per cast.'])
rows[-1][-2:]=['  The older text follows.','  Use these tables first.']
insert('BKMAGIC1',11,rows)
insert('BKGUIDE',19,[
 ['  TINKER  /  RECIPES','',' Hold Tinker. Choose a',' direction, then release',' once the icon appears.','',' Direction   Build    INT',' Up          Ammo      15',' Up right    Gonne     20',' Right       Gronnade  20',' Down right  Flamer    25',' Down        Tanke     25',' Down left   Hedgehog  25',' Left        Recon     25',' Up left     Copter    30'],
 ['  TINKER  /  RISK','',' Release at the center',' to cancel. A brighter',' bulb means better odds.','',' Leave an inventory slot',' for equipment or a free',' helper slot for a ride.','',' The Copter needs 30 INT',' for about 25% success.',' Failure can hurt you',' and cost items. Build',' away from a fight.']])
insert('BKBEAST',19,[
 ['  LUMPKINS','',' Watch the others when',' a Lumpkin falls. Nearby',' fighters can scatter',' before regrouping.','',' A rider stays mounted.',' A stunned creature does',' not run. The group may',' hold its ground near a',' drop or water.','',' Use the opening to',' help a wounded ally.'],
 ['  ELECTRIC ATTACKS','',' Sparks warn of a shock.',' Move out of the firing',' arc before it strikes.','',' A Watcher can counter',' from up close, even if',' you stand behind it.','',' A blue Spork Wraithe',' uses lightning at range',' and a great sword when',' you close the gap.']])
assert (root/'BKROGUE.DAT').stat().st_size==7*375
assert (root/'BKARMS.DAT').stat().st_size==12*375
print('5 book identities, 8 reference pages, 24 orb requirements and 25x15 bounds checked')
