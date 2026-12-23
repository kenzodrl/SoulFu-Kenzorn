"""WSTATUS and WHELPER: focus, contextual actions and per-player help."""


def inventory(data, edit):
    # Proximity stocks the shop; only explicit input opens it.
    edit(data/"PSHOP.SRC",
         ("""      // Open the window...
      shop_on = TRUE
      if(mouse_shop)
        gem0 = FALSE
        gem1 = FALSE
        gem2 = TRUE
        gem3 = TRUE
        WSTATUS.CenterVertical(wstatus_data)
""", """      // Stock is ready, but no panel opens on contact.
      shop_on = TRUE
      KZBAG.Shut(wstatus_data)
      gem0 = FALSE
      gem1 = FALSE
      gem2 = FALSE
      gem3 = FALSE
      WSTATUS.JustifyVertical(wstatus_data, TRUE)
"""))
    edit(data/"WSTATUS.SRC",
         ("//self.stat17h is unused\n", "#define helper    self.stat17h   // Used by WHELPER and KZBAG\n"),
         ("""  // Figure funky stuff for joystick/keyboard access mode...
  joy_index = 0
  if(joy_mode)
    if(joy_x >= 0 && joy_x <= 5)
      if(joy_y >= 5 && joy_y <= 8)
        joy_index = 224 + joy_x + ((joy_y-5)*6)
        if(joy_y == 7)
          joy_index--
          if(joy_x == 0)
            joy_index = 254
          if(joy_x == 5)
            joy_index = 255
        if(joy_y == 8)
          // Shop access...
          joy_index = 140 + joy_x
""", """  // Figure funky stuff for joystick/keyboard access mode...
  joy_index = 0
  if(joy_mode)
    joy_index = KZBAG.SlotAt(self, joy_x, joy_y)
"""),
         ("  if(icon_index == 245 && binding.class == CLASS_DRUID && item_type == ITEM_NONE)\n",
          """  if(joy_mode)
    c = KZBAG.Note(self, 0)
    if(c == 2 && icon_index != joy_index && icon_index == KZBAG.Note(self, 1))
      // Origin of the item being moved...
      SystemSet(SYS_UINAV, UI_MARK, self.stat02h, 2)
      WindowImage(x, y, 3.0, 3.0, NULL, NULL, 0)
    if(icon_index == joy_index && (c == 0 || c == 2))
      SystemSet(SYS_UINAV, UI_MARK, self.stat02h, 1)
  if(icon_index == 245 && binding.class == CLASS_DRUID && item_type == ITEM_NONE)
"""),
         ("  int item_script, index, joy_index, draw_trash, i, draw_coins, color\n",
          "  int item_script, index, joy_index, draw_trash, i, draw_coins, color, c\n"),
         # Spawn
         ("  joy_timer = 0\n  garbage_mode = FALSE\n", "  joy_timer = 0\n  helper = FALSE\n  KZBAG.Reset(self)\n  garbage_mode = FALSE\n"),
         # Death, a room change or a missing hero
         ("""    // Player is no longer active...  That means the character
""", """    KZBAG.Shut(self)
    // Player is no longer active...  That means the character
"""),
         ("""    if(spawn_delay > 0)
      spawn_delay--
""", """    if(joy_mode)
      if(binding.hits < 1 || !SystemGet(SYS_UINAV, UI_ONLINE, player) || SystemGet(SYS_UINAV, UI_ARRIVED, 0))
        // Nobody can answer a question now.  Every item stays where it is.
        KZBAG.Shut(self)
        JustifyVertical(self, TRUE)
    if(spawn_delay > 0)
      spawn_delay--
"""),
         ("""        gem3 = TRUE
        joy_mode = TRUE
        joy_x = 0
        joy_y = 8
        joy_timer = 0
""", """        gem2 = KZBAG.Fits(self)
        gem3 = TRUE
        KZBAG.Reset(self)
        joy_mode = TRUE
        joy_x = 0
        joy_y = 8
        joy_timer = 0
"""),
         ("""    if(!recruit_open && SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS) && spawn_delay == 0)
      if(shop_on && gem3)
""", """    c = SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS)
    if(KZBAG.Leave(self))
      c = TRUE
    if(!recruit_open && c && spawn_delay == 0)
      KZBAG.Reset(self)
      if(shop_on && gem3)
"""),
         ("""          TargetUnpressAll(binding)
          joy_x = 0
          joy_y = 8
""", """          TargetUnpressAll(binding)
          joy_x = 0
          joy_y = 8
          if(!gem2)
            gem2 = KZBAG.Fits(self)
            JustifyVertical(self, TRUE)
"""),
         ("""            if(joy_y > 7)
              joy_y = 7
            gem0 = FALSE
            gem1 = FALSE
            gem2 = FALSE
            gem3 = TRUE
""", """            if(joy_y > 7)
              joy_y = 5
            if(shop_on)
              joy_x = 0
              joy_y = 8
            gem0 = FALSE
            gem1 = FALSE
            gem2 = KZBAG.Fits(self)
            gem3 = TRUE
"""),
         ("      if(joy_mode && !gem3 && !shop_on && (binding.statpts == 0 || !gem0))\n",
          "      if(joy_mode && !gem3 && !shop_on && (binding.statpts == 0 || !gem0) && KZBAG.Note(self, 4) == 0)\n"))
    # Route Menu to the nearby merchant instead of global pause.
    # Items remains an intentional alternative on keyboard or pad.
    edit(data/"WSTATUS.SRC",
         ("    recruit_open = FALSE\n", """    recruit_open = FALSE
    c = SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS)
    if((shop_on || recruit_near) && SystemGet(SYS_UINAV, UI_ONLINE, player) == 2)
      if(KZBAG.Press(self, ACT_MENU))
        c = TRUE
"""),
         ("    if(recruit_near && !shop_on && spawn_delay == 0)\n      if(SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS))\n",
          "    if(recruit_near && !shop_on && spawn_delay == 0)\n      if(c)\n"),
         ("    c = SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS)\n    if(KZBAG.Leave(self))\n",
          "    if(KZBAG.Leave(self))\n"),
         ("""          if(!mouse_shop)
            gem0 = FALSE
            gem1 = FALSE
            gem2 = FALSE
            gem3 = FALSE
            JustifyVertical(self, TRUE)
""", """          gem0 = FALSE
          gem1 = FALSE
          gem2 = FALSE
          gem3 = FALSE
          JustifyVertical(self, TRUE)
"""),
         ("      MockText(8.5, 0.58, \"Recruit Companions [Items]\")\n",
          """      if(SystemGet(SYS_UINAV, UI_ONLINE, player) == 2)
        MockText(8.5, 0.58, "Recruit Companions [Menu]")
      else
        MockText(8.5, 0.58, "Recruit Companions [Items]")
"""))
    text = (data/"WSTATUS.SRC").read_bytes().decode("latin-1")
    start = text.index("      x = SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_MOVE_LEFT)")
    stop = text.index("    if(self.stat09h == 217)", start)
    old = text[start:stop]
    assert old.count("joy_timer = 50") == 1 and old.count("highy") == 6, old.count("highy")
    end = "\r\n" if "\r\n" in old else "\n"
    text = text[:start] + ("      // Directions, pages and Confirm of this player's own device...\n"
                           "      joy_hit = KZBAG.Input(self, binding, joy_hit)\n\n\n").replace("\n", end) + text[stop:]
    (data/"WSTATUS.SRC").write_bytes(text.encode("latin-1"))
    edit(data/"WSTATUS.SRC",
         ("""    if(recruit_near && !shop_on)
      WindowBorder(""", """    if(joy_mode)
      // The list covers the panel that does not hold the item...
      y = ypos-11.75
      if(shop_on && gem3)
        y = y-7.75
      if(gem2 && gem3 && KZBAG.Note(self, 1) < 240)
        y = y-11.75
      KZBAG.Route(self, binding, ypos+0.15)
      KZBAG.Popup(self, binding, y)
    KZBAG.Help(self, binding)
    if(recruit_near && !shop_on && !joy_mode)
      WindowBorder("""),
         # A comparison would hide where the item is going.
         ("      if(gem3 && !icon_drag && (icon_index == joy_index",
          "      if(gem3 && !icon_drag && (!joy_mode || KZBAG.Note(self, 0) != 2) && (icon_index == joy_index"))

    edit(data/"WSTATUS.SRC",
         ("                start_spawn = FALSE\n", "                start_spawn = FALSE\n                JustifyVertical(self, TRUE)\n"))

    # Bindings above each of the four equipment slots, even for mouse
    # players and empty slots. The renderer fits the actual configured key.
    edit(data/"WSTATUS.SRC",
         ('      CenterString(WHITE, 3.5, 0.0, StringLanguage(199))\n',
          '      SystemSet(SYS_UINAV, UI_EQUIP_LABEL, player, 0)\n'),
         ('      CenterString(WHITE, 3.5, 4.0, StringLanguage(200))\n',
          '      SystemSet(SYS_UINAV, UI_EQUIP_LABEL, player, 1)\n'))

    # Long names stay inside the screen.
    edit(data/"WSTATUS.SRC", ("        MockText(x+1.5, y+4.0, NAME_STRING)\n", "        KZBAG.NameTag(self, x+1.5, y+4.0, NAME_STRING)\n"))

    # The selected button has the same corners as a selected slot.
    text = (data/"WSTATUS.SRC").read_bytes().decode("latin-1")
    end = "\r\n" if "\r\n" in text else "\n"
    def corners(row, line, count=1):
        nonlocal text
        assert text.count(line) == count, line
        pad = line[:len(line)-len(line.lstrip())]
        text = text.replace(line, f"{pad}if(joy_mode && joy_y == {row}){end}{pad}  SystemSet(SYS_UINAV, UI_MARK, self.stat02h, 1){end}{line}")
    corners(9, "        button1 = ButtonImage(button1, 0.0, 4.8, 17, 2.0, shop_pet_two_name)")
    corners(8, "        button7 = ButtonImage(button7, 0.0, 2.8, 17, 2.0, shop_pet_one_name)")
    corners(9, "        button1 = ButtonImage(button1, 0.0, 5.2, 17, 2.0, StringLanguage(195))")
    corners(10, "  click = ButtonImage(0, 4.5, 0.8, 12.5, 1.3, label)")
    for row in range(2, 5):
        corners(row, f"        button{row+2} = ButtonImage(button{row+2}, 15.5, {row+3}.0, 2.0, 1.0, \"+\")")
    corners(0, "        button2 = ButtonImage(button2, 15.5, 3.0, 2.0, 1.0, \"+\")")
    corners(1, "            button3 = ButtonImage(button3, 15.5, 4.0, 2.0, 1.0, String(0))")
    corners(1, "            button3 = ButtonImage(button3, 15.5, 4.0, 2.0, 1.0, \"+\")")
    (data/"WSTATUS.SRC").write_bytes(text.encode("latin-1"))

    # ------------------------------------------------------- companions ----
    edit(data/"WHELPER.SRC",
         ("#define joy_hit     self.stat15h  // For ENCHANT.SRC\n",
          "#define joy_hit     self.stat15h  // For ENCHANT.SRC\n#define helper      self.stat17h  // Opened from the owner's inventory\n"),
         ("  joy_mode = FALSE\n  joy_hit = 0\n",
          "  joy_mode = FALSE\n  joy_hit = 255\n  helper = FALSE\n  // Shared with WSTATUS.RowIcon()...\n"
          "  self.stat01l = FALSE\n  self.stat01h = FALSE\n  self.stat02h = 0\n  self.stat05l = FALSE\n  self.stat16l = 0\n  self.stat16h = 5\n"),
         ("""    // Button actions
    if(button_one == 250)
""", """    if(helper)
      if(!KZBAG.Pack(self, binding))
        GoPoof(POOF_SELF)
        return 0
    // Button actions
    if(button_one == 250)
"""),
         ("      input_return = WindowInput(0.0, 0.0, 16, binding.name, 1)\n",
          "      if(helper && self.stat16h == 6)\n        if(KZBAG.Note(self, 0) == 0)\n          SystemSet(SYS_UINAV, UI_MARK, self.stat02h, 1)\n"
          "      input_return = WindowInput(0.0, 0.0, 16, binding.name, 1)\n      if(helper)\n        input_return = 0\n"),
         ("  WSTATUS.SpecialDragDropStuff()\n",
          "  WSTATUS.SpecialDragDropStuff()\n  if(binding && helper && gem0)\n"
          "    KZBAG.Route(self, binding, 18.2)\n    KZBAG.Popup(self, binding, 17.7)\n    KZBAG.Help(self, binding)\n"))

    # ------------------------------------------------------------ books ----
    edit(data/"IBOOK.SRC",
         ("    if(subwin)\n      if(type == ITEM_BOOK_5)\n",
          "    if(subwin)\n      subwin.stat12l = KZBAG.Reader(FindIndex(self))\n      if(type == ITEM_BOOK_5)\n"))
    edit(data/"WBOOK.SRC",
         ("#define ROG_MAXCHAR   15\n", "#define ROG_MAXCHAR   15\n#define reader        self.stat12l   // Local player plus one\n"),
         ("  file = NULL\n", "  file = NULL\n  reader = 0\n"),
         ("int RogGetKey()\n  int key\n\n  key = 0\n", """int RogPad(int action, int get)
  int self
  self = FindSelf()
  if(reader == 0)
    return FALSE
  if(SystemGet(SYS_UINAV, UI_ONLINE, reader-1) != 2)
    // Keyboard readers have the original keys...
    return FALSE
  return SystemGet(SYS_UINAV, get, ((reader-1)<<4)|action)

int RogGetKey()
  int key

  key = 0
  if(RogPad(ACT_UP, UI_PLAYER))
    key = KEYPAD8
  if(RogPad(ACT_DOWN, UI_PLAYER))
    key = KEYPAD2
  if(RogPad(ACT_LEFT, UI_PLAYER))
    key = KEYPAD4
  if(RogPad(ACT_RIGHT, UI_PLAYER))
    key = KEYPAD6
  if(RogPad(ACT_CONFIRM, UI_PLAYER))
    key = KEYSPACE
"""),
         ("      if(SystemGet(SYS_KEYDOWN, KEYU, 0))\n        special = SPECIAL_USE\n",
          "      if(SystemGet(SYS_KEYDOWN, KEYU, 0) || RogPad(ACT_ALT, UI_HELD))\n        special = SPECIAL_USE\n"),
         ("            if(SystemGet(SYS_KEYDOWN, KEYU, 0))\n              // Trying", "            if(SystemGet(SYS_KEYDOWN, KEYU, 0) || RogPad(ACT_ALT, UI_HELD))\n              // Trying"),
         ("      if(SystemGet(SYS_KEYDOWN, KEYD, 0))\n", "      if(SystemGet(SYS_KEYDOWN, KEYD, 0) || RogPad(ACT_DEL, UI_HELD))\n"),
         ("  // Do all of the Roguelike stuff here...\n", """  // Pages by keyboard or pad...
  i = 0
  if(reader)
    i = KZBAG.Read(reader, (file == "FILE:BKROGUE.DAT" && pageturn == 32))
  if(i == 3)
    ButtonSound()
    GoPoof(POOF_SELF)
    return 0
  if(flipdirection == 0)
    if(i == 1 && pageturn < ((pages>>1)<<5))
      flipdirection = 1
    if(i == 2 && pageturn > 0)
      flipdirection = -1


  // Do all of the Roguelike stuff here...
"""))
