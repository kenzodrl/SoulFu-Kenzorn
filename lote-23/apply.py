"""Place the existing twin-dragon arena at the end of the Abyss."""
from pathlib import Path
from struct import unpack_from
import sys
root=Path(sys.argv[1])
data=root/'datadir'
src=root/'source'
def sub(path,before,after):
    s=path.read_text('latin1')
    assert s.count(before)==1,(path,before)
    path.write_text(s.replace(before,after),'latin1')

# Two candidate entrances in the dormant room. The second leads straight
# into the treasure vault and has no usable door model. Leave it as wall.
arena=data/'BOSS000.SRF'
b=bytearray(arena.read_bytes())
def offset(at):return unpack_from('>I',b,at)[0]
def word(at):return unpack_from('>H',b,at)[0]
walls=offset(52)
exits=[walls+4+i*3 for i in range(word(walls)) if (b[walls+4+i*3]&15)>=3]
assert [b[i]&15 for i in exits]==[4,8]
b[exits[1]] &= 240
g=offset(76)
assert word(g)==1 and word(g+2)==13
objs=[b[g+4+n*22:g+26+n*22] for n in range(13)]
assert [i for i,o in enumerate(objs) if o.startswith(b'CDRAGON.RUN')]==[7,8]
assert all(o[13]==244 and o[14]==1 for o in objs[7:9])
assert objs[1].startswith(b'CBUTTON.RUN') and objs[2].startswith(b'PTRAP.RUN')
assert sum(o.startswith(b'CCHEST.RUN') for o in objs)==8
arena.write_bytes(b)

# The room already saves five door bits in byte 29. Reserve bits 5 and 6
# for distinct native boss deaths only. Leave visited, rewards and doors alone.
c=src/'runsrc.c'
for f in (data/'DEFINE.TXT',c):
    marker='#define MAP_ROOM_LAST_TOWN           21'
    sub(f,marker,marker+'\n#define MAP_ROOM_TWINS               22')
sub(c,'                        if(k == MAP_ROOM_REMOVE)','''                        if(k == MAP_ROOM_TWINS && j == map_current_room && j >= 0 && j < num_map_room &&
                           m >= 0 && m < MAX_CHARACTER && main_character_on[m] &&
                           (map_room_data[j][13]&MAP_ROOM_FLAG_BOSS))
                        {
                            // Called just before native MapObjectDefeated releases the slot.
                            int slot=main_character_data[m][249];
                            if(slot==7 || slot==8) map_room_data[j][29] |= (1u << (slot-2));
                        }
                        if(k == MAP_ROOM_REMOVE)''')
sub(c,'                            if(k == MAP_ROOM_SRF)\n','''                            if(k == MAP_ROOM_TWINS) i = (map_room_data[j][29] >> 5) & 3;
                            if(k == MAP_ROOM_SRF)
''')
p=data/'MAPGEN.SRC'
sub(p,'//      fail = fail | SuperPlopRoom("FILE:ABYSSST0.SRF", AREA_ABYSS_1, -1, FALSE, flags | MAP_ROOM_FLAG_DUAL_LEVEL)',
    '      fail = fail | SuperPlopRoom("FILE:BOSS000.SRF", AREA_ABYSS_1, -1, FALSE, flags | MAP_ROOM_FLAG_BOSS)')
sub(p,'      if(force_from_room > -1)\n        from_room = force_from_room','''      if(file == "FILE:BOSS000.SRF")
        // A single approach through this floor, never a bypass via the stairs.
        if(i <= 1)
          return TRUE
        from_room = first_room_on_level + RollDice(1, i-1)
      if(force_from_room > -1)
        from_room = force_from_room''')
sub(p,'    TextureSet(srf_file, twset, FALSE)','''    TextureSet(srf_file, twset, FALSE)
    if(srf_file == "FILE:BOSS000.SRF")
      if(SystemGet(SYS_MAPROOM, room, MAP_ROOM_TWINS) == 3)
        CBUTTON.UnlockAllGates(TRUE)
      else
        LocalMessage("Abyss", "Cross the bridge. Seek the floor switch.")''')

p=data/'CDRAGON.SRC'
sub(p,'    STANDARD.BossDefeatStart()', '''    if(!(self.sflags & SCRIPT_BOSS_DEFEAT))
      TwinDefeat(self)
    STANDARD.BossDefeatStart()''')
with p.open('a',encoding='latin1') as out:
    out.write('''
int TwinDefeat(int actor)
  int room, old, now
  room = MAPGEN.GetCurrentRoom()
  if(SystemGet(SYS_MAPROOM, room, MAP_ROOM_SRF) != "FILE:BOSS000.SRF")
    return FALSE
  old = SystemGet(SYS_MAPROOM, room, MAP_ROOM_TWINS)
  SystemSet(SYS_MAPROOM, room, MAP_ROOM_TWINS, FindIndex(actor))
  now = SystemGet(SYS_MAPROOM, room, MAP_ROOM_TWINS)
  if(old == now)
    return FALSE
  if(now == 3)
    CBUTTON.UnlockAllGates(FALSE)
    LocalMessage("Victory", "The Abyss is clear. The gate is open.")
    PlayMusic("FILE:VICTORY.MUS", FileReadByte("FILE:VICTORY.MUS", 26), MUSIC_PLAY)
  else
    LocalMessage("Abyss", "One dragon remains.")
  return TRUE
''')
p=data/'PTRAP.SRC'
sub(p,'              if(self.team == TEAM_EVIL)','''              if(!found && SystemGet(SYS_MAPROOM, MAPGEN.GetCurrentRoom(), MAP_ROOM_SRF) == "FILE:BOSS000.SRF")
                PlayMusic("FILE:BOSS.MUS", FileReadByte("FILE:BOSS.MUS", 26), MUSIC_PLAY)
              if(self.team == TEAM_EVIL)''')
p=data/'WMESSAGE.SRC'
sub(p,'      SystemSet(SYS_ROOMRESTOCK, 0, 0, i)','''      if(SystemGet(SYS_MAPROOM,i,MAP_ROOM_SRF) != "FILE:BOSS000.SRF")
        SystemSet(SYS_ROOMRESTOCK, 0, 0, i)''')
sub(p,'  SystemSet(SYS_MESSAGESIZE, 0, 0, sizex)','''  SystemSet(SYS_MESSAGESIZE, 0, 0, sizex)
  i = MAPGEN.GetCurrentRoom()
  if(SystemGet(SYS_MAPROOM,i,MAP_ROOM_SRF) == "FILE:BOSS000.SRF")
    TwinBanner(self,i,screenx,offx)''')
with p.open('a',encoding='latin1') as out:
    out.write('''
int TwinBanner(int panel, int room, float width, float unit)
  int cleared, text, color, i, hero
  float x,y
  i = 0
  while(i < 4)
    hero = SystemGet(SYS_LOCALPLAYER,i,0)
    if(hero < MAX_CHARACTER && SystemGet(SYS_TINKERWHEEL,hero,0) >= 0)
      return FALSE
    i++
  cleared = SystemGet(SYS_MAPROOM,room,MAP_ROOM_TWINS)
  color = 16768128
  text = "Twin Dragons  0/2"
  if(cleared)
    text = "Twin Dragons  1/2"
  if(cleared == 3)
    color = 7471091
    text = "Abyss conquered"
  x = ((width*0.5)-panel.x)/unit
  y = (12.0-panel.y)/unit
  if(panel.y > -15.0)
    y = 8.50
  WindowBorder(FALSE,x,y,-3,-3,BORDER_NONE)
  WindowMegaImage(-12.0,-1.5,12.0,-1.5,12.0,1.5,-12.0,1.5,0.0,0.0,1.0,1.0,WHITE,ALPHA_NONE,"FILE:=RWBAND.RGB")
  WindowString(color,0.0-(0.5*StringLength(text)),-0.5,text)
  return TRUE
''')

# A town passage is drawn on a final pass, independent of wall cutaways.
# Hide only the back of the open portal when its facade has faded.
p=src/'charact.c'
marker='            character_draw_on_pass[i] = (character_data[104] & MORE_FLAG_DOOR) ? 7 : character_draw_on_pass[i];'
sub(p,marker,marker+'''
            if(character_draw_on_pass[i]==7 && (character_data[240]>>6)==0 &&
               character_data[79]<=64 && map_current_room<num_map_room &&
               (map_room_data[map_current_room][13]&MAP_ROOM_FLAG_OUTSIDE))
                character_draw_on_pass[i]=255;''')
print('Abyss: one entrance, two persistent dragons, eight chest objects')

# The open-air town gate has its own four-vertex threshold in WALLSET1.
# Its old dungeon depth shade made a black rectangle against the sky.
# Use the existing bridge material and keep it in daylight on this map.
town=(data/'TOWN000.SRF').read_bytes()
tx=unpack_from('>I',town,56)[0]+32
assert town[tx+96:tx+100]==b'WOOD'
p=src/'room.c'
anchor='    if(base_model >= num_base_model)'
pos=p.read_text('latin1').index('unsigned char* room_wall_segment_function(')
s=p.read_text('latin1')
where=s.index(anchor,pos)
s=s[:where]+'''    unsigned char *town_entry = base_model==3 ? sdf_find_filetype("TOWN000", SDF_FILE_IS_SRF) : NULL;
    int town_walkway = town_entry && srf_file==sdf_index_get_data(town_entry);
'''+s[where:]
p.write_text(s,'latin1')
sub(p,'            if(y < -3.0f)','            if(y < -3.0f && !town_walkway)')
sub(p,'                    texture_to_use = (unsigned char) i;','                    texture_to_use = town_walkway && i==0 ? 12 : (unsigned char) i;')

# Positive pushback on the classic door API is outside. Reflect it through
# the wall midpoint to land on the first span, looking into town. Let the
# controller keep its orientation and leave all other entrances unchanged.
p=data/'CDOOR.SRC'
anchor='        z = MAPGEN.GetRoomDoorXYZ(next_room, current_room, 2, pushback)'
sub(p,anchor,anchor+'''
        if(SystemGet(SYS_MAPROOM, next_room, MAP_ROOM_SRF) == "FILE:TOWN000.SRF")
          x = (2.0*MAPGEN.GetRoomDoorXYZ(next_room, current_room, 0, 0.0))-MAPGEN.GetRoomDoorXYZ(next_room, current_room, 0, 10.0)
          y = (2.0*MAPGEN.GetRoomDoorXYZ(next_room, current_room, 1, 0.0))-MAPGEN.GetRoomDoorXYZ(next_room, current_room, 1, 10.0)''')
