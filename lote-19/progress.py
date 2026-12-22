"""Apply after Lot 18. Progress by XP and reward each actual visit once."""
from pathlib import Path
import sys,textwrap
tree=Path(sys.argv[1])
data=tree/'datadir'
def src(name):
    return data/(name+'.SRC')
def change(path,old,new,n=1):
    if isinstance(path,str): path=src(path)
    s=path.read_text('latin1')
    assert s.count(old)==n,(path,old,s.count(old))
    path.write_text(s.replace(old,new),encoding='latin1')
def section(file,first,last,new):
    path=src(file) if isinstance(file,str) else file
    s=path.read_text('latin1')
    a=s.index(first); b=s.index(last,a+len(first))
    change(path,s[a:b],new)
p=tree/'source/experi.c'
section(p,'unsigned char  level_badges_needed','//------','\n')
change(p,'    unsigned char can_level_up;\n','')
change(p,'    unsigned char number_of_badges, i;\n','')
section(p,'                if(character_data[90] == 255)','                if(level > 0','')
s=p.read_text('latin1')
a=s.index('                    // Figure out how much experience')
b=s.index('                        // Were we really asking',a)
c=s.index('                    }\n                }\n            }\n            else',b)
change(p,s[a:c+22],'                    // XP alone determines the next level for every class.\n'+
       textwrap.indent(textwrap.dedent(s[b:c]),'                    '))
assert 'level_badges' not in p.read_text() and 'can_level_up' not in p.read_text()
# FOUND is also set by Mapping. The separate entry flag survives KZ1 saves.
change(data/"DEFINE.TXT",'#define MAP_ROOM_FLAG_OUTSIDE     4','#define MAP_ROOM_FLAG_OUTSIDE     4\n#define KZ_VISITED                2')
section('MAPGEN','    if(!(flags & MAP_ROOM_FLAG_FOUND))','    if(flags & MAP_ROOM_FLAG_TOWN)', '''    if(!(flags & KZ_VISITED))
      flags = flags | KZ_VISITED | MAP_ROOM_FLAG_FOUND
      SystemSet(SYS_MAPROOM, room, MAP_ROOM_UPDATE_FLAGS, flags)
      if(room != 0)
        i = 0
        while(i < 4)
          index = SystemGet(SYS_LOCALPLAYER, i, 0)
          target = FindByIndex(index)
          if(target)
            if(target.hits && target.team == TEAM_GOOD)
              ExperienceFunction(index, EXPERIENCE_VIRTUE_DILLIGENCE, 1, FALSE)
              if(target.level >= 5)
                ExperienceFunction(index, EXPERIENCE_GIVE, 24+(SystemGet(SYS_MAPROOM, room, MAP_ROOM_LEVEL)*3), FALSE)
              else
                ExperienceFunction(index, EXPERIENCE_GIVE, 8, FALSE)
          i++
''')
# Retain the original trap reservations, map record and room transitions.
section('CDOOR','  // Go through all of the characters','  i = 0\n  while(i < MAX_CHARACTER)','  // Restore trap reservations before recording the room.\n')
section('CDOOR','    if(target)\n      // Is it a chest','      if(SystemGet(SYS_RESERVECHARACTER, i, 0) == 255)','    if(!target)\n')
section('CDOOR','  // Cost players some dilligence','  // Move characters','')
change('CDOOR','  int found, index, new_spin','  int index, new_spin')
# A successful chest transaction is already one-shot via MapObjectDefeated.
for name in ('CCHEST','CCHESTA'):
    anchor='      ExperienceFunction(FindIndex(target), EXPERIENCE_VIRTUE_DILLIGENCE, 2, FALSE)'
    change(name,anchor,anchor+'''
      if(IndexIsLocalPlayer(FindIndex(target)) && target.level >= 5)
        ExperienceFunction(FindIndex(target), EXPERIENCE_GIVE, 15, FALSE)''')
change('WSTATUS','      FileWriteByte(customer, 93+merchant, (FileReadByte(customer, 93+merchant)&252)|2)', '''      FileWriteByte(customer, 93+merchant, (FileReadByte(customer, 93+merchant)&252)|2)
      ExperienceFunction(FindIndex(customer), EXPERIENCE_GIVE, 60*merchant, FALSE)''')
# Shrines keep their score and prayer rewards, without passives that disable
# consumables, helpers, tactics or a party member's equipment.
for name in ('IHEAL','ISHEAL','IPORC','IMEAT'):
    stat='vircour' if name in ('IHEAL','ISHEAL') else 'virfait'
    change(name,f'''  if(self.{stat} != 255)
    STANDARD.AutoReload(self, grip)
    Effect(self)
  else
    BuzzerSound()''','''  STANDARD.AutoReload(self, grip)
  Effect(self)''')
    change(name,f'''    if(self.{stat} != 255)
      Effect(self)
      SystemSet(SYS_KEEPITEM, 0, 0, FALSE)
    else
      BuzzerSound()''','''    Effect(self)
    SystemSet(SYS_KEEPITEM, 0, 0, FALSE)''')
change('WSTATUS','          if(binding.vircour != 255)\n            mode = MODE_CANRESPAWN','          mode = MODE_CANRESPAWN')
section('WSTATUS','    if(binding.virfait == 255)','  overlay_file=SystemGet','')
section('PITEM','    if(target.virfait == 255)','  overlay = SystemGet','    if(!KZGEAR.Allow(target, item))\n      can_use = FALSE\n')
change('IANIMATE',' && self.virfait != 255','')
section('GENERIC','      // Players with badge of compassion','    player++','''      number = number + (target.int/10)
      if(target.class == CLASS_SOLDIER)
        number++
''')
section('PATTACK',"      // Don't allow us to hit guys on floor",'      // Is the target in front','')
change('PATTACK',' && owner.virhono < 255','')
section('STANDARD','          if(self.virfait == 255 && self.food > 4)','        return TRUE','')
