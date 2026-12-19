from pathlib import Path
import sys,re
src=Path(sys.argv[1])
version=Path(__file__).with_name('VERSION').read_text().strip()
def edit(name,updates):
    p=src/(name+'.SRC')
    s=p.read_bytes().decode('latin1')
    for old,new,n in updates:
        assert s.count(old)==n,(name,old,s.count(old))
        s=s.replace(old,new)
    p.write_bytes(s.encode('latin1'))
# Fresh upstream builds retain the original footer; packaged v0.5.2 has branding.
main=(src/'WMAIN.SRC').read_bytes().decode('latin1')
if main.count('SoulFu: Kenzorn v0.5.2') == 1:
    edit('WMAIN',[('SoulFu: Kenzorn v0.5.2','SoulFu: Kenzorn v'+version,1)])
else:
    edit('WMAIN',[('www.AaronBishopGames.com','SoulFu: Kenzorn v'+version,1)])
edit('WLOADER',[
 ('slot_load     self.stat00l','slot_load     self.stat01l',1),
 ('  if(slot_load != old_slot)','  if(slot_load != old_slot)\n    button_two = 0',1),
 ('    if(!SystemGet(SYS_LOAD, slot_load+1, 0))','    else',1)])
edit('WSAVE',[
 ('#define slot_save', '#define pending_slot self.stat13l\n#define save_timer self.stat14w\n#define slot_save',1),
 ('  slot_save = 0','  slot_save = 0\n  pending_slot = 0\n  save_timer = 0',1),
 ('  slot_save = slot>>8','''  if(slot_save != (slot>>8))
    button_one = 0
  slot_save = slot>>8
  if(save_timer > SystemGet(SYS_MAINFRAMESKIP,0,0))
    save_timer = save_timer - SystemGet(SYS_MAINFRAMESKIP,0,0)
  else
    save_timer = 0
  if(save_timer == 0 || pending_slot != (slot_save+1))
    pending_slot = 0''',1),
 ('    fader.stat02l = TRUE','''    if(fader)
      fader.stat02l = TRUE
    else
      SystemSet(SYS_PAUSE, 0, 0, FALSE)''',1),
 ('  if((MAPGEN.GetRoomFlags(curroom) & MAP_ROOM_FLAG_TOWN) || CHEAT)\n    if(button_one == 250)\n      ButtonSound()\n      //Save Game\n      SystemSet(SYS_SAVE,slot_save+1,0,0)\n  else\n    SystemSet(SYS_PAUSE, 0, 0, FALSE)\n    GoPoof(POOF_SELF)', '''  i = MAPGEN.GetNumberOfRooms()
  if(i < 1 || i > 255 || curroom < 0 || curroom >= i)
    i = 1
    pending_slot = 0
    save_timer = 0
  else
    i = 0
    if((MAPGEN.GetRoomFlags(curroom) & MAP_ROOM_FLAG_TOWN) || CHEAT)
      if(button_one == 250)
        if(SystemGet(SYS_LOAD,slot_save+1,0) && pending_slot != (slot_save+1))
          pending_slot = slot_save+1
          save_timer = 300
          ButtonSound()
        else
          pending_slot = 0
          save_timer = 0
          SystemSet(SYS_SAVE,slot_save+1,0,0)
          ButtonSound()
    else
      SystemSet(SYS_PAUSE, 0, 0, FALSE)
      GoPoof(POOF_SELF)''',1),
 ('  button_one = ButtonImage(button_one,1.0, 15.0, 10.0, 2.0, StringLanguage(218))','''  if(i)
    button_one = 0
    WindowString(WHITE,0.0,15.0,"Invalid map")
    WindowString(WHITE,0.0,16.0,"Save blocked")
  else
    if(pending_slot)
      button_one = ButtonImage(button_one,1.0,15.0,10.0,2.0,"Overwrite?")
    else
      button_one = ButtonImage(button_one,1.0,15.0,10.0,2.0,StringLanguage(218))''',1)])
jump='''int KZJump(int hold)
  int self, key
  self = FindSelf()
  if(FindByIndex(self.mount) || self.daction == ACTION_KNOCK_OUT || self.daction == ACTION_STUN)
    return FALSE
  if(self.eqspec1 == ITEM_JUMP)
    key = BUTTON_SPECIAL1
  else
    if(self.eqspec2 == ITEM_JUMP)
      key = BUTTON_SPECIAL2
    else
      if(self.eqleft == ITEM_JUMP)
        key = BUTTON_LEFT
      else
        if(self.eqright == ITEM_JUMP)
          key = BUTTON_RIGHT
        else
          return FALSE
  if(hold)
    ButtonPress(BUTTON_PRESS_AND_HOLD, key, hold)
  else
    ButtonPress(BUTTON_PRESS, key, 0)
  return TRUE

'''
p=src/'STANDARD.SRC'
head,body=p.read_bytes().decode('latin1').split('int AISeekHeart()')
ai,tail=body.split('  // Standard pit avoidance hack...',1)
assert ai.count('ButtonPress(BUTTON_PRESS, BUTTON_SPECIAL1, 0)')==7
ai=ai.replace('ButtonPress(BUTTON_PRESS, BUTTON_SPECIAL1, 0)','KZJump(0)')
ai=ai.replace('                KZJump(0)\n                self.aistate = STANDARD_AISTATE_FOLLOW','                if(KZJump(0))\n                  self.aistate = STANDARD_AISTATE_FOLLOW\n                else\n                  self.aistate = STANDARD_AISTATE_WANDER')
p.write_bytes((head+jump+'int AISeekHeart()'+ai+'  // Standard pit avoidance hack...'+tail).encode('latin1'))
edit('STANDARD',[
 ('  float x, y, distance, heartdistance\n','  float x, y, distance, heartdistance, previous_x, previous_y\n',1),
 ('  if(self.hits == self.hitsmax)\n    return FALSE\n\n  // Find the nearest dropped heart.', '''  if(self.hits >= self.hitsmax || self.hits == 0 || self.daction == ACTION_KNOCK_OUT || self.daction == ACTION_STUN)
    return FALSE
  if(FindByIndex(self.mount) || FindByIndex(self.rider))
    return FALSE

  // Find the nearest dropped heart.''',1),
 ('    self.gotox = heart.x\n    self.gotoy = heart.y','    previous_x = self.gotox\n    previous_y = self.gotoy\n    self.gotox = heart.x\n    self.gotoy = heart.y',1),
 ('    if(!FindPath())\n      self.gotox = self.x\n      self.gotoy = self.y\n      return FALSE','    if(!FindPath())\n      self.gotox = previous_x\n      self.gotoy = previous_y\n      return FALSE',1),
 ('          if(dottarget > 0.0 && target.daction == ACTION_BLOCK && blockable && target.pttimer == 0)','''          // Wuff uses ACTION_BLOCK to charge a leap, not a shield.
          if(target.daction == ACTION_BLOCK)
            if(SystemGet(SYS_CHARACTERSCRIPTFILE, 0, FindIndex(target)) == "FILE:CWUFF.RUN")
              blockable = FALSE
          if(dottarget > 0.0 && target.daction == ACTION_BLOCK && blockable && target.pttimer == 0)''',1)])
edit('CSQUIRE',[('ButtonPress(BUTTON_PRESS_AND_HOLD, BUTTON_SPECIAL1, 10)','STANDARD.KZJump(10)',3)])
