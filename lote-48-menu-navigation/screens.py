"""Script side of the navigation lote: one entry per screen."""


def screens(data, edit):
    edit(data/"DEFINE.TXT",
         ("#define SYS_ITEMVARIANT            234\n",
          "#define SYS_ITEMVARIANT            234\n#define SYS_UINAV                  236\n"
          + "".join(f"#define {name:<26} {value}\n" for name, value in (
              # SystemSet(SYS_UINAV, command, key, value). Same numbers as kz_nav.h.
              ("UI_MODAL", 1), ("UI_HOLD", 2), ("UI_SKIP", 3), ("UI_PREFER", 4), ("UI_MEMORY", 5),
              ("UI_LISTEN", 6), ("UI_CONFIG", 7), ("UI_WAITPAD", 8), ("UI_MANUAL", 9), ("UI_PROMPT", 10),
              ("UI_RESET", 11), ("UI_DEFAULTS", 12), ("UI_NOTE", 13), ("UI_MARK", 14), ("UI_HELP", 15), ("UI_POPUP", 16),
              ("UI_UNCAST", 17), ("UI_NAMING", 18), ("UI_EQUIP_LABEL", 21),
              # SystemGet(SYS_UINAV, command, key)
              ("UI_TAKE", 1), ("UI_PLAYER", 2), ("UI_DEVICE", 3), ("UI_NAME", 4), ("UI_REMEMBER", 5),
              ("UI_ANYKEY", 6), ("UI_PADNAME", 7), ("UI_OWNER", 8), ("UI_MENUKEY", 9), ("UI_UNUSEDPAD", 10),
              ("UI_CANCEL", 11), ("UI_AXIS", 12), ("UI_USABLE", 14), ("UI_CASTER", 15), ("UI_ONLINE", 16), ("UI_HELD", 17), ("UI_ARRIVED", 18), ("UI_BINDING_NAME", 21),
              # Actions
              ("ACT_UP", 0), ("ACT_DOWN", 1), ("ACT_LEFT", 2), ("ACT_RIGHT", 3), ("ACT_CONFIRM", 4),
              ("ACT_BACK", 5), ("ACT_MENU", 6), ("ACT_PREV", 7), ("ACT_NEXT", 8), ("ACT_DEL", 9), ("ACT_ALT", 10)))),
         ("#define PLAYER_DEVICE_BUTTON_ITEMS_DOWN 9\n",
          "#define PLAYER_DEVICE_BUTTON_ITEMS_DOWN 9\n#define PLAYER_DEVICE_BUTTON_MENU 9\n"))

    back = "SystemGet(SYS_UINAV, UI_TAKE, ACT_BACK)"
    menu = "SystemGet(SYS_UINAV, UI_TAKE, ACT_MENU)"

    # ------------------------------------------------ pause, save and map ----
    edit(data/"WFADER.SRC",
         ("#define KEYESCAPE  41\n",
          "#define button_three  self.stat03h   // Resume\n#define button_four   self.stat04l   // Map\n"
          "#define button_five   self.stat04h   // Messages\n#define asking        self.stat05l   // Exit confirmation\n"
          "#define button_yes    self.stat05h\n#define button_no     self.stat06l\n"),
         ("  button_one = 0\n  button_two = 0\n\n\n", "  button_one = 0\n  button_two = 0\n  ClearButtons()\n\n\n"),
         ("  int    self, alpha, scaling, skip, curroom, roomflags, save_window\n",
          "  int    self, alpha, scaling, skip, curroom, roomflags, map, log, hero, players\n"),
         ("Spawn()\n", """ClearButtons()
  int self
  self = FindSelf()
  button_three = 0
  button_four = 0
  button_five = 0
  asking = FALSE
  button_yes = 0
  button_no = 0


//-----------------------------------------------------------------------
Spawn()
"""))
    text = (data/"WFADER.SRC").read_text(encoding="latin-1")
    start = text.index("    // Draw the escape mode window...")
    assert text.count("SYS_PAUSE") == 1 and text[start:].count("button_two = 0") == 1
    (data/"WFADER.SRC").write_text(text[:start] + f'''    // Pause menu.  Opened by the Menu command of any player...
    map = FindWindow(65535, "FILE:WAUTOMAP.RUN")
    if(map)
      if(map.stat10l == FALSE)
        map = 0
    if(!map)
      if({menu})
        ButtonSound()
        if(asking)
          asking = FALSE
          SystemSet(SYS_UINAV, UI_RESET, 0, 0)
        else
          escape_mode = !escape_mode
          SystemSet(SYS_UINAV, UI_MEMORY, 1, 0)
          // Reuse the F9-pause code
          SystemSet(SYS_PAUSE, 0, 0, escape_mode)
      else
        if(escape_mode)
          if({back})
            ButtonSound()
            if(asking)
              asking = FALSE
              SystemSet(SYS_UINAV, UI_RESET, 0, 0)
            else
              escape_mode = FALSE
              SystemSet(SYS_PAUSE, 0, 0, FALSE)
    if(escape_mode)
      if(map)
        // The map is on top...
        return 0
      SystemSet(SYS_UINAV, UI_MODAL, 0, 0)


      if(button_yes == 250)
        ButtonSound()
        GoPoof(POOF_ALL_OTHER_WINDOWS)
        Spawn(WINDOW, midx, 150.0, 1.0, "FILE:WMAIN.RUN")
        SystemSet(SYS_LEAVEGAME, 0, 0, 0)
        GoPoof(POOF_SELF)
        return 0
      if(asking)
        if(button_no == 250)
          ButtonSound()
          asking = FALSE
          SystemSet(SYS_UINAV, UI_RESET, 0, 0)
        WindowBorder(FALSE, -13.0, -3.0, 26, 6, BORDER_FULL)
        CenterString(WHITE, 13.0, 0.5, "Exit to the main menu?")
        CenterString(YELLOW, 13.0, 2.0, "Unsaved progress is lost")
        SystemSet(SYS_UINAV, UI_PREFER, 0, 2)
        button_no = ButtonImage(button_no, 0.0, 4.0, 13.0, 2.0, "Stay")
        button_yes = ButtonImage(button_yes, 13.0, 4.0, 13.0, 2.0, "Exit")
        return 0


      if(button_one == 250)
        ButtonSound()
        asking = TRUE
        button_yes = 0
        button_no = 0
        SystemSet(SYS_UINAV, UI_RESET, 0, 0)
      if(button_three == 250)
        ButtonSound()
        escape_mode = FALSE
        SystemSet(SYS_PAUSE, 0, 0, FALSE)
        ClearButtons()
        return 0
      curroom = MAPGEN.GetCurrentRoom()
      roomflags = MAPGEN.GetRoomFlags(curroom)
      if((roomflags & MAP_ROOM_FLAG_TOWN) || CHEAT)
        if(button_two == 250)
          Spawn(WINDOW, midx, 150.0, 1.0, "FILE:WSAVE.RUN")
          ButtonSound()
          escape_mode = FALSE
          button_two = 0
          return 0
      else
        if(button_two == 250)
          BuzzerSound()
      if(button_four == 250)
        ButtonSound()
        button_four = 0
        // Come back to this option...
        SystemSet(SYS_UINAV, UI_MEMORY, 1, 1)
        map = FindWindow(65535, "FILE:WAUTOMAP.RUN")
        if(map)
          // Opened by mouse before...  Start again as part of the menu
          map.stat00l = 255
        map = Spawn(WINDOW, midx, 60.0, 1.0, "FILE:WAUTOMAP.RUN")
        if(map)
          map.stat10l = TRUE
          return 0
      log = FindWindow(65535, "FILE:WMESSAGE.RUN")
      if(log && button_five == 250)
        // The message window hides itself when it is moved up...
        ButtonSound()
        if(log.stat00l)
          log.stat00l = FALSE
          log.y = -999.0
        else
          log.stat00l = TRUE
          log.y = 999.0


      WindowBorder(FALSE, -8.0, -6.0, 16, 12, BORDER_FULL)
      CenterString(WHITE, 8.0, 0.4, "Game Menu")
      // Say who has the menu when more than one hero is playing...
      players = 0
      skip = 0
      while(skip < 4)
        hero = SystemGet(SYS_LOCALPLAYER, skip, 0)
        if(FindByIndex(hero))
          players++
        skip++
      skip = SystemGet(SYS_UINAV, UI_OWNER, 0)
      if(players > 1 && skip)
        StringClear(String(0))
        StringAppend(String(0), StringLanguage(3), 32)
        StringAppendNumber(String(0), skip, 32)
        CenterString(YELLOW, 8.0, 1.3, String(0))
      // The first option when the menu opens, the last one used after a submenu...
      skip = 2
      if(SystemGet(SYS_UINAV, UI_REMEMBER, 1))
        skip = 1
      SystemSet(SYS_UINAV, UI_PREFER, 0, skip)
      button_three = ButtonImage(button_three, 0.0, 2.5, 16.0, 1.9, "Resume")
      button_four = ButtonImage(button_four, 0.0, 4.4, 16.0, 1.9, "Map")
      button_five = ButtonImage(button_five, 0.0, 6.3, 16.0, 1.9, "Messages")
      if((roomflags & MAP_ROOM_FLAG_TOWN) || CHEAT)
        button_two = ButtonImage(button_two, 0.0, 8.2, 16.0, 1.9, StringLanguage(218))  // Save Game
      else
        button_two = ButtonImage(button_two, 0.0, 8.2, 16.0, 1.9, StringLanguage(241))  // Cant Save
      button_one = ButtonImage(button_one, 0.0, 10.1, 16.0, 1.9, StringLanguage(19))
    else
      button_one = 0
      button_two = 0
      ClearButtons()
  return 0


//-----------------------------------------------------------------------
''', encoding="latin-1")


    edit(data/"WSAVE.SRC",
         ("#define KEYESCAPE  41\n", ""),
         ("  if(SystemGet(SYS_KEYPRESSED, KEYESCAPE, 0))\n",
          f"  SystemSet(SYS_UINAV, UI_MODAL, 0, 0)\n  if({back} || {menu})\n    ButtonSound()\n"),
         ("      button_one = ButtonImage(button_one,1.0,15.0,10.0,2.0,\"Overwrite?\")\n",
          "      WindowString(YELLOW,0.0,12.0,\"Slot in use\")\n"
          "      button_one = ButtonImage(button_one,1.0,15.0,10.0,2.0,\"Overwrite?\")\n"))

    edit(data/"WAUTOMAP.SRC",
         ("#define force_update self.stat09h\n",
          "#define force_update self.stat09h\n#define from_pause self.stat10l   // Part of the pause menu\n#define button_two self.stat10h\n"),
         ("  button1 = 0\n  force_update = FALSE\n", "  button1 = 0\n  force_update = FALSE\n  from_pause = FALSE\n  button_two = 0\n"),
         ("  // Title bar\n",
          "  if(from_pause)\n    SystemSet(SYS_TOPWINDOW, 0, 0, 0)\n    SystemSet(SYS_UINAV, UI_MODAL, 0, 0)\n"
          f"    if({back} || {menu} || button_two == 250)\n"
          "      ButtonSound()\n      GoPoof(POOF_SELF)\n      return 0\n\n\n  // Title bar\n"),
         ("  oldx = curx\n",
          "  if(from_pause)\n"
          "    // Arrows, D-pad or stick move the view...\n"
          "    offx = SystemGet(SYS_UINAV, UI_AXIS, 0) * SystemGet(SYS_MAINFRAMESKIP, 0, 0) * -0.1\n"
          "    offy = SystemGet(SYS_UINAV, UI_AXIS, 1) * SystemGet(SYS_MAINFRAMESKIP, 0, 0) * -0.1\n"
          "    camx = camx+(offx*sy)+(offy*sx)\n    camy = camy-(offx*sx)+(offy*sy)\n"
          "  oldx = curx\n"),
         ("  button1 = WindowImage(x-1.0, y-1.0, 2.0, 2.0, NULL, NULL, 0)\n",
          "  button1 = WindowImage(x-1.0, y-1.0, 2.0, 2.0, NULL, NULL, 0)\n"
          "  if(from_pause)\n    button_two = ButtonImage(button_two, 9.0, 13.0, 6.0, 2.0, \"Close\")\n"))

    # ---------------------------------------------------------- controls ----
    load = ("      SystemSet(SYS_PLAYERDEVICE, player, i, key)\n      i++\n")
    edit(data/"WSTART.SRC",
         ("    // Device setup failed...\n    SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_TYPE, 0)\n    return 0\n",
          "    // Device setup failed...  Keep the bindings and give it back when it is plugged in...\n"
          "    SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_TYPE, 0)\n"
          "    SystemSet(SYS_UINAV, UI_WAITPAD, 0, player)\n"),
         (load, load + "    // Menu command.  Zero is the default of the device\n"
          "    key = (FileReadByte(file, offset+30)<<8) | FileReadByte(file, offset+31)\n"
          "    SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU, key)\n"),
         ("      button = FileReadByte(file, 19+offset+i)\n      SystemSet(SYS_PLAYERDEVICE, player, i, button)\n      i++\n",
          "      button = FileReadByte(file, 19+offset+i)\n      SystemSet(SYS_PLAYERDEVICE, player, i, button)\n      i++\n"
          "    SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU, FileReadByte(file, offset+29))\n"))

    row = "WindowImage(9.0, i+1, 11.0, 1.0, NULL, NULL, 0) == 255"
    gap = "    while(i < 9)\n      WindowImage(9.0, i+1, 0.0, 0.0, NULL, NULL, 0)\n"
    edit(data/"WCONTROL.SRC",
         # The original settings of players 2 to 4 leave the left hand of a pad without a button.
         ("      // Load settings from the config file...\n      LoadBindings()\n",
          "      // Load settings from the config file...\n      LoadBindings()\n      if(i > 1)\n"
          "        if(SystemGet(SYS_PLAYERDEVICE, player, 0) == 0)\n          SystemSet(SYS_UINAV, UI_DEFAULTS, 0, player)\n"))
    edit(data/"WCONTROL.SRC",
         # Load and save the tenth command in the free bytes of each record.
         ("      key = key | FileReadByte(file, offset+(i<<1)+1)\n      SystemSet(SYS_PLAYERDEVICE, player, i, key)\n      i++\n",
          "      key = key | FileReadByte(file, offset+(i<<1)+1)\n      SystemSet(SYS_PLAYERDEVICE, player, i, key)\n      i++\n"
          "    key = (FileReadByte(file, offset+30)<<8) | FileReadByte(file, offset+31)\n"
          "    SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU, key)\n"),
         ("        key = FileReadByte(file, offset + i + 19)\n      SystemSet(SYS_PLAYERDEVICE, player, i, key)\n      i++\n",
          "        key = FileReadByte(file, offset + i + 19)\n      SystemSet(SYS_PLAYERDEVICE, player, i, key)\n      i++\n"
          "    SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU, FileReadByte(file, offset+29))\n"),
         ("      FileWriteByte(file, offset+(i<<1)+1, (key&255))\n      i++\n",
          "      FileWriteByte(file, offset+(i<<1)+1, (key&255))\n      i++\n"
          "    key = SystemGet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU)\n"
          "    FileWriteByte(file, offset+30, (key>>8))\n    FileWriteByte(file, offset+31, (key&255))\n"),
         ("        FileWriteByte(file, offset + i + 19, key)\n      i++\n",
          "        FileWriteByte(file, offset + i + 19, key)\n      i++\n"
          "    FileWriteByte(file, offset+29, SystemGet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU))\n"),
         ("Refresh()\n", """// Bind one command.  The Menu command never shares its input with another one...
Bind(int i, int key)
  int self, j, old
  self = FindSelf()
  if(i == PLAYER_DEVICE_BUTTON_MENU)
    old = SystemGet(SYS_UINAV, UI_MENUKEY, player)
    j = 0
    while(j < 9)
      if(SystemGet(SYS_PLAYERDEVICE, player, j) == key)
        // Trade places, so the other command keeps an input
        SystemSet(SYS_PLAYERDEVICE, player, j, old)
      j++
  else
    if(SystemGet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU) == key)
      old = SystemGet(SYS_PLAYERDEVICE, player, i)
      SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MENU, old)
  if(!SystemSet(SYS_PLAYERDEVICE, player, i, key))
    BuzzerSound()


//-----------------------------------------------------------------------
Refresh()
"""),
         ("  if(prior_scale > 2040)\n    SystemSet(SYS_WINDOWSCALE, 0, 0, 2040)\n",
          "  if(prior_scale > 1500)\n    SystemSet(SYS_WINDOWSCALE, 0, 0, 1500)\n"),
         ("  if(prior_scale > 2040)\n    SystemSet(SYS_WINDOWSCALE, 0, 0, prior_scale)",
          "  if(prior_scale > 1500)\n    SystemSet(SYS_WINDOWSCALE, 0, 0, prior_scale)"),
         ("  WindowBorder(FALSE, -10.0, -5.5, 20, 11, BORDER_FULL)\n",
          "  WindowBorder(FALSE, -10.0, -5.5, 20, 12, BORDER_FULL)\n"
          "  if(pad_listen)\n    // Every button belongs to the capture until it ends...\n"
          "    SystemSet(SYS_UINAV, UI_LISTEN, 0, player)\n"
          "    if(SystemGet(SYS_UINAV, UI_CANCEL, 0))\n      pad_listen = 0\n      BuzzerSound()\n"),
         ("    WindowString(WHITE, 0.0, 10.0, StringLanguage(243))\n",
          "    WindowString(WHITE, 0.0, 11.0, StringLanguage(243))\n    WindowString(WHITE, 0.0, 10.0, \"Menu\")\n    WindowString(WHITE, 7.0, 10.0, \":\")\n"),
         ("WindowYesBox(mouse_shop, 10.35, 10.0)", "WindowYesBox(mouse_shop, 10.35, 11.0)"),
         ("WindowYesBox(mouse_shop, 19.0, 10.0)", "WindowYesBox(mouse_shop, 19.0, 11.0)"),
         ("ButtonImage(camera_preset, 11.8, 10.0, 8.2, 1.0,", "ButtonImage(camera_preset, 11.8, 11.0, 8.2, 1.0,"),
         ("    while(i < 9)\n      if(" + row, "    while(i < 10)\n      if(" + row, 2),
         (gap, gap.replace("i < 9", "i < 10"), 2),
         ("    while(i < 9)\n      current = SystemGet(SYS_PLAYERDEVICE, player, i)\n      StringClear(String(0))\n",
          "    while(i < 10)\n      current = SystemGet(SYS_PLAYERDEVICE, player, i)\n      if(i == 9)\n"
          "        // The button really in use, chosen or automatic\n        current = SystemGet(SYS_UINAV, UI_MENUKEY, player)\n      StringClear(String(0))\n", 2),
         ("          pad_listen = 0\n          current = lastkey\n          SystemSet(SYS_PLAYERDEVICE, player, i, lastkey)\n",
          "          pad_listen = 0\n          Bind(i, lastkey)\n          current = lastkey\n"),
         ("          StringAppendNumber(String(0), current, 16)\n        if(current == 20)\n",
          "          StringAppendNumber(String(0), current, 16)\n          StringAppend(String(0), \" \", 16)\n"
          "          StringAppend(String(0), SystemGet(SYS_UINAV, UI_PADNAME, (player<<5)|current), 16)\n        if(current == 20)\n"),
         # The keyboard waits like the pads: the old key stays until a new one arrives.
         ("        SystemSet(SYS_PLAYERDEVICE, player, i, 0)\n", "        pad_listen = i+1\n"),
         ("      if(current == 0)\n        lastkey = SystemGet(SYS_LASTKEYPRESSED, (device>>8), 0)\n        if(lastkey != 0)\n"
          "          current = lastkey\n          SystemSet(SYS_PLAYERDEVICE, player, i, lastkey)\n",
          "      if(pad_listen == (i+1))\n        current = 0\n        lastkey = SystemGet(SYS_LASTKEYPRESSED, (device>>8), 0)\n        if(lastkey != 0)\n"
          "          pad_listen = 0\n          Bind(i, lastkey)\n          current = lastkey\n"),
         ("        if(current == 98)\n          StringAppend(String(0), \"(Pad0)\", 16)\n",
          "        if(current == 98)\n          StringAppend(String(0), \"(Pad0)\", 16)\n"
          "        if(current == 40)\n          StringAppend(String(0), \"(Enter)\", 16)\n"
          "        if(current == 41)\n          StringAppend(String(0), \"(Esc)\", 16)\n"
          "        if(current == 43)\n          StringAppend(String(0), \"(Tab)\", 16)\n"
          "        if(current == 44)\n          StringAppend(String(0), \"(Space)\", 16)\n"
          "        if(current == 79)\n          StringAppend(String(0), \"(Right)\", 16)\n"
          "        if(current == 80)\n          StringAppend(String(0), \"(Left)\", 16)\n"
          "        if(current == 81)\n          StringAppend(String(0), \"(Down)\", 16)\n"
          "        if(current == 82)\n          StringAppend(String(0), \"(Up)\", 16)\n"))

    edit(data/"WCLOSER.SRC",
         ("#define button_one    self.stat02l\n",
          "#define button_one    self.stat02l\n#define button_two    self.stat02h   // Cancel\n"
          "#define button_three  self.stat03l   // Defaults\n#define asking        self.stat04w   // Ticks left to confirm the defaults\n"),
         ("  button_one = 0\n", "  self.y = self.y - 7.0   // Room for the button help below\n"
          "  button_one = 0\n  button_two = 0\n  button_three = 0\n  asking = 0\n"
          "  // Keep the settings as they are now, so Cancel can bring them back...\n  SystemSet(SYS_UINAV, UI_CONFIG, 0, FALSE)\n"),
         ("  if(button_one == 250)\n",
          f"  if(button_two == 250 || {back})\n    SystemSet(SYS_UINAV, UI_CONFIG, 0, TRUE)\n    button_one = 250\n"
          "  if(asking > SystemGet(SYS_MAINFRAMESKIP, 0, 0))\n    asking = asking - SystemGet(SYS_MAINFRAMESKIP, 0, 0)\n  else\n    asking = 0\n"
          "  if(button_three == 250)\n    ButtonSound()\n    if(asking)\n      asking = 0\n"
          "      SystemSet(SYS_UINAV, UI_DEFAULTS, 0, 0)\n      SystemSet(SYS_UINAV, UI_DEFAULTS, 0, 1)\n"
          "      SystemSet(SYS_UINAV, UI_DEFAULTS, 0, 2)\n      SystemSet(SYS_UINAV, UI_DEFAULTS, 0, 3)\n"
          "    else\n      asking = 300\n"
          "  if(button_one == 250)\n"),
         ("  WindowBorder(FALSE, -9.0, -0.5, 18, 2, BORDER_FULL)\n", "  WindowBorder(FALSE, -18.0, -0.5, 36, 2, BORDER_FULL)\n"),
         ("  button_one = ButtonImage(button_one, 0.0, 0.0, 18.0, 2.0, StringLanguage(20))\n",
          "  button_one = ButtonImage(button_one, 0.0, 0.0, 14.0, 2.0, StringLanguage(20))\n"
          "  button_two = ButtonImage(button_two, 14.0, 0.0, 10.0, 2.0, \"Cancel\")\n"
          "  if(asking)\n    button_three = ButtonImage(button_three, 24.0, 0.0, 12.0, 2.0, \"Reset all?\")\n"
          "  else\n    button_three = ButtonImage(button_three, 24.0, 0.0, 12.0, 2.0, \"Defaults\")\n"))

    # ---------------------------------------------------------- settings ----
    edit(data/"WSETTING.SRC",
         ("Spawn()\n  int self, file, offset\n", "// Values of the saved configuration...\nLoadValues()\n  int self, file\n"),
         ("  flip_pan_on       = FileReadByte(file, 102)\n  button_one = 0\n",
          """  flip_pan_on       = FileReadByte(file, 102)
  button_one = 0
  button_two = 0


//-----------------------------------------------------------------------
Spawn()
  LoadValues()


//-----------------------------------------------------------------------
// Volume, text size and effects change while they are edited.  Bring them back...
Cancel()
  int self, was_mip, was_fast
  self = FindSelf()
  was_mip = mip_on
  was_fast = fastandugly_on
  LoadValues()
  SystemSet(SYS_WINDOWSCALE, 0, 0, (scaling&768)<<2)
  SystemSet(SYS_MUSICVOLUME, 0, 0, music_volume)
  SystemSet(SYS_SFXVOLUME, 0, 0, sound_volume)
  SystemSet(SYS_CARTOONMODE, 0, 0, cartoon_mode)
  SystemSet(SYS_WATERLAYERSACTIVE, 0, 0, pretty_water_on)
  SystemSet(SYS_FLIPPAN, 0, 0, flip_pan_on)
  if(was_mip != mip_on || was_fast != fastandugly_on)
    SystemSet(SYS_MIPMAPACTIVE, 0, 0, mip_on)
    SystemSet(SYS_FASTANDUGLY, 0, 0, fastandugly_on)
    UpdateFiles(UPDATE_RELOADALLTEXTURES)
"""),
         ("#define button_one        self.stat06l\n", "#define button_one        self.stat06l\n#define button_two        self.stat06h   // Cancel\n"),
         ("  // Button actions\n",
          f"  // Button actions\n  if(button_two == 250 || {back})\n    Cancel()\n    ButtonSound()\n"
          "    Spawn(WINDOW, screenx / 2, 150.0, 1.0, \"FILE:WMAIN.RUN\")\n    GoPoof(POOF_SELF)\n    return 0\n"),
         ("  button_one = ButtonImage(button_one, 0.0, 15.0, 20.0, 2.0, StringLanguage(20))\n",
          "  button_one = ButtonImage(button_one, 0.0, 15.0, 13.0, 2.0, StringLanguage(20))\n"
          "  button_two = ButtonImage(button_two, 13.0, 15.0, 7.0, 2.0, \"Cancel\")\n"))

    # ----------------------------------------------------- other windows ----
    edit(data/"WSCREEN.SRC",
         ("  if(SystemGet(SYS_KEYPRESSED, 41, 0))  // Escape key\n", f"  if({back})  // Escape key or the Back button\n"))
    edit(data/"WNETMAP.SRC",
         ("    self.y = 150.0\n    if(button_one == 250)\n", f"    self.y = 150.0\n    if(button_one == 250 || {back})\n"),
         ("  if(button_seven == 250)\n", f"  if(button_seven == 250 || {back})\n"))
    badges = [(f"            WindowImage(x, y-0.5, 2.0, 2.0, NULL, StringLanguage({n}), 255)\n",
               f"            SystemSet(SYS_UINAV, UI_SKIP, 0, TRUE)\n            WindowImage(x, y-0.5, 2.0, 2.0, NULL, StringLanguage({n}), 255)\n")
              for n in range(78, 83)]
    edit(data/"WHISCORE.SRC",
         ("  // Button actions\n  if(button_one == 250)\n", f"  // Button actions\n  if(button_one == 250 || {back})\n"), *badges)
    edit(data/"WLOADER.SRC",
         ("  // Button actions\n  if(button_one == 250)\n", f"  // Button actions\n  if(button_one == 250 || {back})\n"))
    edit(data/"WLEAVE.SRC",
         ("#define button_two    self.stat02h\n", "#define button_two    self.stat02h\n#define asking        self.stat03w   // Ticks left to confirm the exit\n"),
         ("  button_two = 0\n", "  button_two = 0\n  asking = 0\n"),
         ("  // Button actions\n  if(button_one == 250)\n",
          "  // Button actions.  Back asks first, because the new heroes are lost...\n"
          "  if(asking > SystemGet(SYS_MAINFRAMESKIP, 0, 0))\n    asking = asking - SystemGet(SYS_MAINFRAMESKIP, 0, 0)\n  else\n    asking = 0\n"
          f"  if({back})\n    ButtonSound()\n    if(asking)\n      button_one = 250\n    else\n      asking = 240\n"
          "  if(button_one == 250)\n"),
         ("  button_one = ButtonImage(button_one, 0.0, 0.0, 18.0, 2.0, StringLanguage(233))  // Exit Game\n",
          "  if(asking)\n    button_one = ButtonImage(button_one, 0.0, 0.0, 18.0, 2.0, \"Leave heroes?\")\n"
          "  else\n    button_one = ButtonImage(button_one, 0.0, 0.0, 18.0, 2.0, StringLanguage(233))  // Exit Game\n"))
