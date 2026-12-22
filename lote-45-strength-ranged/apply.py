"""Add four strength weapons using four approved legacy item positions."""
from pathlib import Path
from shutil import copyfile
import sys, re
from collections import Counter
from art import write_spears
root=Path(sys.argv[1]); src,data=root/"source",root/"datadir"
here=Path(__file__).parent
def sub(p,old,new):
    s=p.read_bytes(); old=old.encode("ascii"); new=new.encode("ascii")
    assert s.count(old)==1,(p,old,s.count(old))
    p.write_bytes(s.replace(old,new))
copyfile(here/"engine.h",src/"kz_throwkit.h")
copyfile(here/"item.src",data/"KZTHROW.SRC")
copyfile(here/"projectile.src",data/"KZPTHROW.SRC")
for p in (src/"runsrc.c",data/"DEFINE.TXT"):
    assert not any(len(l.split())>2 and l.startswith(b"#define SYS_") and l.split()[2]==b"248" for l in p.read_bytes().splitlines())
    sub(p,"#define SYS_DRUIDFORM","#define SYS_THROWKIT               248\n#define SYS_DRUIDFORM")
sub(data/"DEFINE.TXT","#define ITEM_KISS",
    "#define ITEM_THROW_AXE        30\n#define ITEM_GREAT_THROW_AXE  31\n#define ITEM_SPEAR            32\n#define ITEM_WAR_SPEAR        4\n#define ITEM_KISS")
sub(src/"runsrc.c","                    case SYS_DRUIDFORM:",
    "                    case SYS_THROWKIT:\n                        i = kz_throw_read(j,k);\n                        break;\n                    case SYS_DRUIDFORM:")
p=src/"charact.c"
sub(p,'#include "kz_druid_engine.h"', '#include "kz_druid_engine.h"\n#include "kz_throwkit.h"')
sub(p,"        if(kz_druid_button(character,code,button)) return;",
    "        if(kz_druid_button(character,code,button)) return;\n        if(kz_throw_button(character,code,button,axis)) return;")
sub(p,"                    on_dial |= kz_druid_input(i,character);",
    "                    on_dial |= kz_druid_input(i,character);\n                    kz_throw_sync(i,character);")
p=data/"ITEMREG.SRC"
for old,name,icon,price,req in (
    ("LETTER","THROW_AXE","KZAXE1",300,20),
    ("HORN","GREAT_THROW_AXE","KZAXE2",700,40),
    ("DOLL","SPEAR","KISPEAR",350,20),
    ("KISS","WAR_SPEAR","KILANCE",850,40)):
    raw=p.read_bytes()
    raw,n=re.subn(rb"(?m)^  RegisterItem\(ITEM_"+old.encode()+rb",[^\r\n]+",
       f'  RegisterItem(ITEM_{name}, "FILE:KZTHROW.RUN", "FILE:={icon}.RGB", NULL, {price}, ITEM_FLAG_WEAPON, {req}, 0, 0, 0, 0)'.encode(),raw)
    assert n==1,(old,n)
    p.write_bytes(raw)
sub(data/"PATTACK.SRC","  enchantment = SystemGet(SYS_ITEMINDEX, 0, 0)&7",
    "  enchantment = SystemGet(SYS_ITEMINDEX, 0, 0)&7\n  if(KZTHROW.IsNew(SystemGet(SYS_ITEMINDEX, 0, 0)))\n    enchantment = 0")
sub(data/"CPLAYER.SRC","    self.manamax = 8\n    self.manatap = 0\n    self.mana = 8\n  KZPRIEST.MigrateRites(self)",
    "    KZPRIEST.MigrateRites(self)\n    self.manamax = 8\n    self.manatap = 0\n    self.mana = 8")
p=data/"WSTATUS.SRC"
sub(p,"int RangedFamily(int item)\n","int RangedFamily(int item)\n  if(KZTHROW.IsNew(item))\n    return 3\n")
sub(p,"int RangedLow(int actor, int item)\n  int lo, variant",
    "int RangedLow(int actor, int item)\n  int lo, variant\n  if(KZTHROW.IsNew(item))\n    return KZTHROW.ShotBase(item)+(actor.str/10)")
sub(p,"int RangedHigh(int actor, int item)\n  int high",
    "int RangedHigh(int actor, int item)\n  int high\n  if(KZTHROW.IsNew(item))\n    return RangedLow(actor, item)")
sub(p,'  if(chosen == 132)\n    WindowString(YELLOW, 0.65, 5.33, "Armor piercing")',
    '  if(KZTHROW.IsSpear(chosen))\n    WindowString(YELLOW, 0.65, 5.33, "Tap: thrust / Hold: throw")\n  if(KZTHROW.IsAxe(chosen))\n    WindowString(YELLOW, 0.65, 5.33, "Returns after throw")\n  if(chosen == 132)\n    WindowString(YELLOW, 0.65, 5.33, "Armor piercing")')
# Preserve spell orb slots and each original treasure family. Replace only
# two occurrences of an overrepresented result in each relevant tier.
p=data/"RANDITEM.DAT"
r=bytearray(p.read_bytes()); assert len(r)>=192
for level,items in ((3,(30,32)),(4,(30,32)),(5,(31,4)),(6,(31,4))):
    start=(level-1)*32
    for item in items:
        counts=Counter(r[start:start+28])
        k=max((v for v in counts if 136<=v<232 and counts[v]>1),key=counts.get)
        j=r.index(k,start,start+28)
        r[j]=item
p.write_bytes(r)
write_spears(data)
print("STR ranged: four registered items, native gesture input, reusable projectiles and level-gated loot")
