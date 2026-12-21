"""Ground-level recruit interaction; keep the game's native companion shop."""
from pathlib import Path
import sys
from board import map_board, paint

def edit(s, a, b):
    assert s.count(a)==1, a
    return s.replace(a,b,1)

def apply(data):
    shop=data/'PSHOP.SRC'
    status=data/'WSTATUS.SRC'
    p=shop.read_text('latin1')
    s=status.read_text('latin1')
    # This byte is between the legacy stat block and string storage.
    assert 'FileWriteByte(self, 69,' not in s
    p=edit(p, '  if(self.event == EVENT_HIT_CHARACTER ||', '''  // The indoor recruitment board is not a roof or a collision shop.
  if(self.misc7 == SHOP_TYPE_SQUIRE)
    return FALSE
  if(self.event == EVENT_HIT_CHARACTER ||''')
    p=edit(p, '''int Refresh()
  int self
  self = FindSelf()
  self.image = NULL''','''int Refresh()
  int self, i, idx, actor, panel
  float dx, dy, dz
  self = FindSelf()
  if(self.misc7 == SHOP_TYPE_SQUIRE)
    self.image = NULL
    self.flags = 0
    self.timer = 1
    i = 0
    while(i < 4)
      idx = SystemGet(SYS_LOCALPLAYER, i, 0)
      actor = FindByIndex(idx)
      if(actor)
        if(actor.hits)
          dx = actor.x-self.x
          dy = actor.y-self.y
          dz = actor.z-self.z
          if(dx*dx+dy*dy < 12.25 && dz > -0.8 && dz < 1.65)
            panel = FindWindow(idx, "FILE:WSTATUS.RUN")
            if(panel)
              FileWriteByte(panel, 69, 4)
      i++
    return TRUE
  self.image = NULL''')
    s=edit(s,'  int    statmax\n','  int    statmax, recruit_near, recruit_open\n')
    s=edit(s,'''    // Inventory access with keyboard/joystick...  Can you say funky?
    if(SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS) && spawn_delay == 0)''','''    recruit_near = FileReadByte(self, 69)
    if(recruit_near)
      FileWriteByte(self, 69, recruit_near-1)
    recruit_open = FALSE
    // Deliberate interaction only: walking past the board never opens a shop.
    if(recruit_near && !shop_on && spawn_delay == 0)
      if(SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS))
        PSHOP.SetupShopInventory(self, 14)
        gem0 = FALSE
        gem1 = FALSE
        gem2 = FALSE
        gem3 = TRUE
        joy_mode = TRUE
        joy_x = 0
        joy_y = 8
        joy_timer = 0
        joy_hit = 255
        SystemSet(SYS_LOCALPLAYERINPUT, player, 0, FALSE)
        TargetUnpressAll(binding)
        JustifyVertical(self, TRUE)
        recruit_open = TRUE

    // Ordinary inventory and shop interaction.
    if(!recruit_open && SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS) && spawn_delay == 0)''')
    for row, high in ((8,"3.8"),(9,"5.8")):
        s=edit(s, f'        if(joy_mode && joy_y == {row})\n          DrawStatHighlight(8.5, {high},',
               f'        if(!recruit_open && joy_mode && joy_y == {row})\n          DrawStatHighlight(8.5, {high},')
    s=edit(s,'''      WindowBorder(FALSE, -9.5, y+0.5, StringLength(StringLanguage(196)), 1, BORDER_FULL)
      WindowString(WHITE, 0.0, 0.0, StringLanguage(196))''','''      if(merchant_code == 15)
        WindowBorder(FALSE, -9.5, y+0.5, StringLength("Recruit"), 1, BORDER_FULL)
        WindowString(WHITE, 0.0, 0.0, "Recruit")
      else
        WindowBorder(FALSE, -9.5, y+0.5, StringLength(StringLanguage(196)), 1, BORDER_FULL)
        WindowString(WHITE, 0.0, 0.0, StringLanguage(196))''')
    s=edit(s,'    timer = timer + SystemGet(SYS_MAINFRAMESKIP, 0, 0)*900','''    if(recruit_near && !shop_on)
      WindowBorder(FALSE, -8.5, -3.9, 17, 1.2, BORDER_BOX)
      MockText(8.5, 0.58, "Recruit Companions [Items]")
    timer = timer + SystemGet(SYS_MAINFRAMESKIP, 0, 0)*900''')
    shop.write_text(p,'latin1')
    status.write_text(s,'latin1')
    room=data/'TOWN004.SRF'
    room.write_bytes(map_board(room.read_bytes()))
    paint(data/'=KZREC.PCX')

if __name__=='__main__':
    apply(Path(sys.argv[1]))
