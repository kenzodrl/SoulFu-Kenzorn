"""Optional Split Screen for two, three and four heroes.

Runs after every other lote. Each replacement states how many matches it
expects, so a change in an earlier lote stops the build here.
"""
from pathlib import Path
from shutil import copyfile
import sys
sys.dont_write_bytecode = True

root = Path(sys.argv[1])
src, data = root/"source", root/"datadir"
here = Path(__file__).parent


def edit(path, *pairs):
    """Replace (old, new[, count]) in a latin-1 file, keeping its newlines."""
    raw = path.read_bytes().decode("latin-1")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for old, new, *count in pairs:
        want = count[0] if count else 1
        assert text.count(old) == want, (path.name, old, text.count(old), want)
        text = text.replace(old, new)
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("latin-1"))


# ---------------------------------------------------------------- engine ----
copyfile(here/"split_core.h", src/"split_core.h")
copyfile(here/"kz_split.h", src/"kz_split.h")

edit(src/"soulfu.c",
     # The layout is decided once, before the ticks.
     ("    if(play_game_active)\n    {\n      if(map_current_room < MAX_MAP_ROOM)\n",
      "    kz_split_begin_frame();\n    if(play_game_active)\n    {\n      if(map_current_room < MAX_MAP_ROOM)\n"),
     # The world block becomes the body of a loop. It keeps its indentation, which qa/probe.sh reads.
     ("      map_side_xy[Y] = camera_side_xyz[Y];\n",
      "      map_side_xy[Y] = camera_side_xyz[Y];\n\n\n"
      "      // One picture of the room, or one for each hero in Split Screen.  Nothing in here may change the game.\n"
      "      for(int kz_view = 0; kz_split_draw(kz_view); kz_view++)\n      {\n"),
     ("      character_draw_all(FALSE, TRUE);\n",
      "      character_draw_all(FALSE, TRUE);\n      }\n"),
     ("    kz_nav_begin();\n", "    kz_nav_begin();\n    kz_split_windows_begin();\n"),
     ("      kz_nav_scale_in(main_window_script_start[j]);\n",
      "      kz_split_window_in(j);\n      kz_nav_scale_in(main_window_script_start[j]);\n"),
     ("      kz_nav_scale_out();\n", "      kz_nav_scale_out();\n      kz_split_window_out();\n"))

edit(src/"display.c",
     ("float target_xyz[3]; ", "float kz_split_shake[3];                 // The shake of this frame, for the other views\nfloat target_xyz[3]; "),
     ("    // Do screen shake effect...\n    if(screen_shake_timer > 0)\n    {\n",
      "    // Do screen shake effect...\n    kz_split_shake[X] = kz_split_shake[Y] = kz_split_shake[Z] = 0.0f;\n"
      "    if(screen_shake_timer > 0)\n    {\n"),
     ("        target_xyz[X] += offset_xyz[X];\n",
      "        memcpy(kz_split_shake, offset_xyz, sizeof kz_split_shake);\n        target_xyz[X] += offset_xyz[X];\n"))

# The shadow veil has to reach the corners of a view that opens wider.
edit(src/"volume.c",
     ("#define CORNER_LEFT_SCALE ((virtual_x / virtual_y)*1.26f*ZNEAR)\n#define CORNER_UP_SCALE (1.26f*ZNEAR)\n",
      "#define CORNER_OPEN (kz_split.drawing < 0 ? 1.0f : screen_frustum_y / 0.3f)\n"
      "#define CORNER_LEFT_SCALE ((virtual_x / virtual_y)*1.26f*ZNEAR*CORNER_OPEN)\n"
      "#define CORNER_UP_SCALE (1.26f*ZNEAR*CORNER_OPEN)\n"))

edit(src/"charact.c",
     ("        character = local_player_character[i];\n        int tame_aim=",
      "        kz_split_player_in(i);\n        character = local_player_character[i];\n        int tame_aim="),
     ("            else\n            {\n                // Character is defeated...\n"
      "                repeat(button, 4)\n                {\n"
      "                    player_device_button_unpressed[i][button] = FALSE;\n"
      "                    player_device_button_pressed[i][button] = FALSE;\n"
      "                }\n            }\n        }\n    }\n",
      "            else\n            {\n                // Character is defeated...\n"
      "                repeat(button, 4)\n                {\n"
      "                    player_device_button_unpressed[i][button] = FALSE;\n"
      "                    player_device_button_pressed[i][button] = FALSE;\n"
      "                }\n            }\n        }\n        kz_split_player_out(i);\n    }\n"))

edit(src/"input.c",
     ('#include "kz_nav.h"\n', '#include "kz_split.h"\n#include "kz_nav.h"\n'),
     ("        // Make sure the mouse isn't over a window...\n        if(mouse_last_object == NULL)\n",
      "        const int kz_drag = kz_split_mouse_camera();\n        kz_split_cam_in(kz_drag);\n"
      "        // Make sure the mouse isn't over a window...\n        if(mouse_last_object == NULL)\n"),
     ("        // Allow special +/- zoom controls...  Also 7 and 9 on keypad for rotation...\n",
      "        kz_split_cam_out(kz_drag);\n        const int kz_keys = kz_split_key_camera();\n        kz_split_cam_in(kz_keys);\n"
      "        // Allow special +/- zoom controls...  Also 7 and 9 on keypad for rotation...\n"),
     ("        // Allow joystick players to move camera too...\n        repeat(i, MAX_LOCAL_PLAYER)\n        {\n",
      "        kz_split_cam_out(kz_keys);\n"
      "        // Allow joystick players to move camera too...\n        repeat(i, MAX_LOCAL_PLAYER)\n        {\n            kz_split_cam_in(i);\n"),
     ("                camera_rotation_add_xy[X] += (signed int) (off_x * CAMERA_ROTATION_RATE * main_frame_skip);\n            }\n        }\n",
      "                camera_rotation_add_xy[X] += (signed int) (off_x * CAMERA_ROTATION_RATE * main_frame_skip);\n            }\n"
      "            kz_split_cam_out(i);\n        }\n"))

edit(src/"runsrc.c",
     ("                        display_camera_position(1, 0.0f, 0.0f);\n",
      "                        display_camera_position(1, 0.0f, 0.0f);\n                        kz_split_reset();\n"),
     ("                            camera_to_distance = MAX_CAMERA_DISTANCE;\n                        }\n                        break;\n",
      "                            camera_to_distance = MAX_CAMERA_DISTANCE;\n                        }\n                        kz_split_zoom_out();\n                        break;\n"),
     ("                        camera_rotation_xy[X] = (unsigned short) m;\n",
      "                        kz_split_spin(camera_rotation_xy[X], (unsigned short) m);\n                        camera_rotation_xy[X] = (unsigned short) m;\n"),
     ("                        i = (int) (map_side_xy[j&1] * 100.0f);\n",
      "                        i = (int) ((kz_split_object_view(current_object_data) ? kz_split_object_view(current_object_data)->side : map_side_xy)[j&1] * 100.0f);\n"),
     ("                        i = (int) camera_to_distance;\n", "                        i = kz_split_zoom();\n"),
     ("                        i = (int) camera_rotation_xy[X];\n",
      "                        i = (int) (kz_split_object_view(current_object_data) ? kz_split_object_view(current_object_data)->rotation : camera_rotation_xy)[X];\n"))

# Wheels stay in the upper outer corner of their own view.
# In a quarter of the screen they grow to about the size they have on the whole one.
edit(src/"kz_wheel.h",
     ("    *u=fminf(3.6f,virtual_x/58.0f);\n", "    *u=fminf(kz_split_view(p) && virtual_y<250.f?4.4f:3.6f,virtual_x/58.0f);\n"),
     ("    *y=p<2?17.0f*(*u):266.0f-17.0f*(*u);\n", "    *y=p<2 || kz_split_view(p)?17.0f*(*u):266.0f-17.0f*(*u);\n"))
edit(src/"kz_priest_native.h",
     ("fminf(3.06f,", "fminf(kz_split_view(p) && virtual_y<250.f?4.4f:3.06f,"),
     ("    *y=p<2?84.f:182.f;\n", "    *y=p<2 || kz_split_view(p)?84.f:182.f;\n"))
edit(src/"kz_target_aim.h",
     ("    if(!d)return;\n", "    if(!d)return;\n    kz_split_note_mark(d);\n"))

edit(src/"kz_nav.h",
     ("KZ_GET_HELD, KZ_GET_ARRIVED };", "KZ_GET_HELD, KZ_GET_ARRIVED,\n       KZ_GET_ARRANGE, KZ_GET_HEIGHT };"),
     ("        case KZ_GET_ARRIVED: return kz_nav.arrived;\n",
      "        case KZ_GET_ARRIVED: return kz_nav.arrived;\n"
      "        case KZ_GET_ARRANGE: return kz_split_arrange((key>>8)&(MAX_LOCAL_PLAYER-1),key&255);\n"
      "        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n"),
     ("    if(!play_game_active) { kz_nav_crowd=0; return script_window_scale; }\n",
      "    if(!play_game_active) { kz_nav_crowd=0; return script_window_scale; }\n"
      "    if(kz_split.ui>=0) return kz_split_text_size(script);\n"),
     ("    if(y+size>296.f) y=296.f-size;\n", "    if(y+size>virtual_y-4.f) y=virtual_y-4.f-size;\n"),
     # Personal help and focus belong to the view of their player.
     ("    if(players<1) players=1;\n", "    if(players<1 || kz_split.ui>=0) players=1;\n"),
     ("            kz_nav_slot(kz_nav.mark[i].style,kz_nav.mark[i].l,kz_nav.mark[i].t,kz_nav.mark[i].r,kz_nav.mark[i].b);\n",
      "            const int own=kz_split_ui_in(p);\n            if(own) glLoadMatrixf(window_camera_matrix);\n"
      "            kz_nav_slot(kz_nav.mark[i].style,kz_nav.mark[i].l,kz_nav.mark[i].t,kz_nav.mark[i].r,kz_nav.mark[i].b);\n"
      "            if(own) kz_split_ui_out();\n"),
     ("        for(int p=0;p<MAX_LOCAL_PLAYER;p++) kz_nav_draw_help(p);\n",
      "        for(int p=0;p<MAX_LOCAL_PLAYER;p++) {\n            const int own=kz_split_ui_in(p);\n"
      "            kz_nav_draw_help(p);\n            if(own) kz_split_ui_out();\n        }\n"),
     ("    const float u=11.f, w=u*20.f, x=(virtual_x-w)*.5f, y=112.f;\n",
      "    const float u=fminf(11.f,(virtual_x-16.f)/20.f), w=u*20.f, x=(virtual_x-w)*.5f, y=virtual_y<250.f ? 78.f : 112.f;\n"),
     ("    kz_nav_prompt(help,291.f);\n}\n\nstatic void kz_nav_end",
      "    kz_nav_prompt(help,virtual_y-9.f);\n}\n\nstatic void kz_nav_end"),
     ("    kz_nav_draw_personal();\n    if(kz_nav.key.on",
      "    kz_nav_draw_personal();\n    if(kz_split.notice_left>0) {\n        kz_split.notice_left-=main_frame_skip;\n"
      "        kz_nav_prompt(kz_split.notice,24.f);\n    }\n    if(kz_nav.key.on"),
     ("    if(kz_nav.key.on && kz_nav.key.player && !kz_nav.modal) kz_nav_draw_keyboard();\n",
      "    if(kz_nav.key.on && kz_nav.key.player && !kz_nav.modal) {\n        const int own=kz_split_ui_in(kz_nav.key.player-1);\n"
      "        kz_nav_draw_keyboard();\n        if(own) kz_split_ui_out();\n    }\n"))

# --------------------------------------------------------------- scripts ----
edit(data/"DEFINE.TXT",
     ("#define UI_ARRIVED                 18\n",
      "#define UI_ARRIVED                 18\n#define UI_ARRANGE                 19\n#define UI_HEIGHT                  20\n"))

edit(data/"WSTATUS.SRC",
     ("  remain = 300.0 - size\n", "  remain = SystemGet(SYS_UINAV, UI_HEIGHT, player) - size\n"),
     ("  if(self.y + size > 300.0 || force)\n    self.y = 300.0 - size\n",
      "  if(self.y + size > SystemGet(SYS_UINAV, UI_HEIGHT, player) || force)\n"
      "    self.y = SystemGet(SYS_UINAV, UI_HEIGHT, player) - size\n"),
     ("  self.binding = SystemGet(SYS_LOCALPLAYER, player, 0)\n  binding = FindBinding()\n  if(!binding)\n",
      "  self.binding = SystemGet(SYS_LOCALPLAYER, player, 0)\n"
      "  // Split Screen moves this window to the view of its hero, and back...\n"
      "  c = SystemGet(SYS_UINAV, UI_ARRANGE, (player<<8) | (shop_on&1) | ((gem0&1)<<1) | ((gem1&1)<<2) | ((gem2&1)<<3) | ((gem3&1)<<4))\n"
      "  if(c)\n    JustifyVertical(self, c == 2)\n"
      "  binding = FindBinding()\n  if(!binding)\n"))
edit(data/"KZBAG.SRC", ("  if(size*scale > 300.0)\n", "  if(size*scale > SystemGet(SYS_UINAV, UI_HEIGHT, player))\n"))

# Settings, one more row in the place of the others.
edit(data/"WSETTING.SRC",
     ("#define skip_intro_on     self.stat10l\n", "#define skip_intro_on     self.stat10l\n#define coop_camera       self.stat11w   // 0 Shared, 256 Split Screen\n"),
     ("  flip_pan_on       = FileReadByte(file, 102)\n",
      "  flip_pan_on       = FileReadByte(file, 102)\n  // Any other value is a file from an older version...\n"
      "  coop_camera       = 0\n  if(FileReadByte(file, 103) == 1)\n    coop_camera     = 256\n"),
     ("    FileWriteByte(file, 102, flip_pan_on)\n", "    FileWriteByte(file, 102, flip_pan_on)\n    FileWriteByte(file, 103, (coop_camera>>8)&1)\n"),
     ("  TitleBar(FALSE, 0.0, -8.5, StringLanguage(2))", "  TitleBar(FALSE, 0.0, -9.0, StringLanguage(2))"),
     ("  WindowBorder(FALSE, -0.5*i, 10.85, i, 2, BORDER_FULL)\n", "  WindowBorder(FALSE, -0.5*i, 11.35, i, 2, BORDER_FULL)\n"),
     ("  WindowBorder(FALSE, -10.0, -8.5, 20, 17, BORDER_FULL)\n", "  WindowBorder(FALSE, -13.0, -9.0, 26, 18, BORDER_FULL)\n"),
     ("0.0, 15.0, 13.0, 2.0,", "0.0, 16.0, 13.0, 2.0,"),
     ("13.0, 15.0, 7.0, 2.0,", "13.0, 16.0, 13.0, 2.0,"),
     (".0, 12, ", ".0, 18, ", 7))
text = (data/"WSETTING.SRC").read_bytes().decode("latin-1")
start = text.index("  // Skip intro on/off")
end = text.index("  // Screen settings...")
body = text[start:end]
for n in range(14, 3, -1):
    assert body.count(f", {n}.0") >= 2, ("WSETTING.SRC row", n)
    body = body.replace(f", {n}.0", f", {n+1}.0")
nl = "\r\n" if "\r\n" in text else "\n"
body += nl.join(("  // One camera for the group, or one for each hero...",
                 "  WindowString(WHITE, 0.0, 4.0, \"Co-op Camera:\")",
                 "  coop_camera = WindowMiniList(13.0, 4.0, 13, 2, coop_camera, \"Shared,Split Screen\")",
                 "", "", ""))
(data/"WSETTING.SRC").write_bytes((text[:start]+body+text[end:]).encode("latin-1"))

# The same choice in the pause, when there is somebody to share the screen with.
edit(data/"WFADER.SRC",
     ("  float screenx, midx\n", "  float screenx, midx, row\n"),
     ("#define button_no     self.stat06l\n", "#define button_no     self.stat06l\n#define button_six    self.stat06h   // Co-op Camera\n"),
     ("  button_five = 0\n", "  button_five = 0\n  button_six = 0\n"),
     ("      WindowBorder(FALSE, -8.0, -6.0, 16, 12, BORDER_FULL)\n      CenterString(WHITE, 8.0, 0.4, \"Game Menu\")\n",
      "@@BORDER@@"),
     ("      skip = SystemGet(SYS_UINAV, UI_OWNER, 0)\n      if(players > 1 && skip)\n",
      "      row = 0.0\n      if(players > 1)\n        row = 1.9\n"
      "      WindowBorder(FALSE, -8.0, -6.0 - (row*0.5), 16, 12 + (players > 1)*2, BORDER_FULL)\n"
      "      CenterString(WHITE, 8.0, 0.4, \"Game Menu\")\n"
      "      skip = SystemGet(SYS_UINAV, UI_OWNER, 0)\n      if(players > 1 && skip)\n"),
     ("@@BORDER@@", ""),
     ("      if((roomflags & MAP_ROOM_FLAG_TOWN) || CHEAT)\n        button_two = ButtonImage(button_two, 0.0, 8.2, 16.0, 1.9, StringLanguage(218))",
      "      if(players > 1)\n"
      "        skip = (FileReadByte(\"FILE:CONFIG.DAT\", 103) == 1)\n"
      "        if(button_six == 250)\n          // Seen at once behind the menu, and kept for the next game...\n"
      "          ButtonSound()\n          skip = !skip\n          FileWriteByte(\"FILE:CONFIG.DAT\", 103, skip)\n          button_six = 0\n"
      "        if(skip)\n          button_six = ButtonImage(button_six, 0.0, 8.2, 16.0, 1.9, \"Camera: Split\")\n"
      "        else\n          button_six = ButtonImage(button_six, 0.0, 8.2, 16.0, 1.9, \"Camera: Shared\")\n"
      "      if((roomflags & MAP_ROOM_FLAG_TOWN) || CHEAT)\n        button_two = ButtonImage(button_two, 0.0, 8.2+row, 16.0, 1.9, StringLanguage(218))"),
     ("button_two, 0.0, 8.2, 16.0, 1.9, StringLanguage(241)", "button_two, 0.0, 8.2+row, 16.0, 1.9, StringLanguage(241)"),
     ("button_one, 0.0, 10.1, 16.0, 1.9, StringLanguage(19)", "button_one, 0.0, 10.1+row, 16.0, 1.9, StringLanguage(19)"))
print("Split Screen: engine and scripts patched")

# Mixed input and mouse item transfer (split only). These commands are deliberately
# outside the existing UI query range and do not change the classic Shared camera.
edit(data/"DEFINE.TXT",
     ("#define UI_HEIGHT                  20\n",
      "#define UI_HEIGHT                  20\n"
      "#define UI_SPLIT_ACTIVE            22\n#define UI_SPLIT_DRAGGING          23\n"
      "#define UI_SPLIT_QUEUE             24\n#define UI_SPLIT_DROP_SLOT         25\n"
      "#define UI_SPLIT_NOTE_DRAG         19\n#define UI_SPLIT_HOVER             20\n"))
edit(src/"kz_nav.h",
     ("static int kz_nav_cursor(void) { return !kz_nav_shown() && !kz_nav.quiet; }",
      "static int kz_nav_cursor(void) {\n"
      "    if(kz_split.active && !kz_nav.modal && kz_split.ui>=0) return kz_split.ui==kz_split.mouse;\n"
      "    return !kz_nav_shown() && !kz_nav.quiet;\n"
      "}"),
     ("        if(!pads) kz_nav.quiet=0;\n",
      "        if(!pads || kz_split_mouse_engaged()) {\n"
      "            kz_nav.quiet=0;\n"
      "            if(kz_split_mouse_engaged()) kz_nav.driver=KZ_NAV_MOUSE;\n"
      "        }\n"),
     ("        case KZ_SET_NAMING: kz_nav.naming=1+(value&3); break;\n",
      "        case KZ_SET_NAMING: kz_nav.naming=1+(value&3); break;\n"
      "        case 19: kz_split_note_drag(value); break;\n"
      "        case 20: kz_split_note_hover(kz_nav.running,key,value); break;\n"),
     ("        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n",
      "        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n"
      "        case 22: return kz_split.active;\n"
      "        case 23: return kz_split.active && kz_split.drag_item>0 && mouse_down[0];\n"
      "        case 24: return kz_split_queue_drop();\n"
      "        case 25: return kz_split_drop_slot(kz_nav.running,key);\n"))
edit(src/"soulfu.c",
     ("    kz_nav_end();\n",
      "    kz_nav_end();\n"
      "    kz_split_finish_drag(kz_item_get);\n"
      "    if(kz_split.drag_item>0 && kz_split.drag_item<MAX_ITEM_TYPE)\n"
      "        kz_split_draw_item_icon(item_type_icon[kz_split.drag_item],item_type_overlay[kz_split.drag_item]);\n"))
edit(data/"WSTATUS.SRC",
     ("""  // Swap items...
  if(icon_drop)
    if(mouseover)
""", """  // Capture the actual slot under the mouse. This does not change the
  // inventory until IconSwap validates the transaction.
  if(mouseover && SystemGet(SYS_UINAV, UI_SPLIT_ACTIVE, 0))
    i = x*100
    worked = y*100
    SystemSet(SYS_UINAV, UI_SPLIT_HOVER, icon_index, (i&65535) | ((worked&65535)<<16))
    if(SystemGet(SYS_UINAV, UI_SPLIT_DRAGGING, 0))
      DrawHighlight(x-0.5, y-0.5, timer, 0x80DFFF)

  // Swap items...
  if(icon_drop)
    i = SystemGet(SYS_UINAV, UI_SPLIT_DROP_SLOT, icon_index)
    if((i && i == icon_index) || (mouseover && (icon_from == 65535 || !SystemGet(SYS_UINAV, UI_SPLIT_ACTIVE, 0))))
"""),
     ("""      if(c)
        if(RowIcon(icon_drag, x-1.0, y-1.0) == ITEM_NONE)
          icon_drag = 0
          icon_drop = FALSE
""", """      if(c)
        if(SystemGet(SYS_UINAV, UI_SPLIT_ACTIVE, 0))
          if(icon_drag < 224)
            item_type = SystemGet(SYS_ITEMSLOT, self, icon_drag)
          else
            item_type = SystemGet(SYS_ITEMSLOT, binding, icon_drag)
          if(item_type == ITEM_NONE)
            icon_drag = 0
            icon_drop = FALSE
          else
            // Draw once, above all viewports, after the window pass.
            SystemSet(SYS_UINAV, UI_SPLIT_NOTE_DRAG, 0, item_type)
        else
          if(RowIcon(icon_drag, x-1.0, y-1.0) == ITEM_NONE)
            icon_drag = 0
            icon_drop = FALSE
"""),
     ("""        last_object = SystemGet(SYS_MOUSELASTOBJECT, 0, 0)
        if(last_object != self)
""", """        last_object = SystemGet(SYS_MOUSELASTOBJECT, 0, 0)
        if(last_object && last_object != self && SystemGet(SYS_UINAV, UI_SPLIT_ACTIVE, 0))
          if(!SystemGet(SYS_UINAV, UI_SPLIT_QUEUE, 0))
            // No highlighted inventory slot at release. Keep the item.
            icon_drop = FALSE
            BuzzerSound()
            return FALSE
        if(last_object != self)
"""))
