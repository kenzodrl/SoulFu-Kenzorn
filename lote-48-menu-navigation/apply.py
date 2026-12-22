"""Interface navigation, configurable Menu command and focus based inventory.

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
copyfile(here/"nav_core.h", src/"kz_nav_core.h")
copyfile(here/"kz_nav.h", src/"kz_nav.h")

edit(src/"soulfu.h",
     ("#define MAX_PLAYER_DEVICE_BUTTON 9 ", "#define MAX_PLAYER_DEVICE_BUTTON 10"),
     ("#define PLAYER_DEVICE_BUTTON_ITEMS_DOWN 9",
      "#define PLAYER_DEVICE_BUTTON_ITEMS_DOWN 9           // SYS_LOCALPLAYERINPUT only\n"
      "#define PLAYER_DEVICE_BUTTON_MENU 9                 // SYS_PLAYERDEVICE only. 0 is the default for the device"))

edit(src/"kz_input.h",
     ("static void kz_refresh_pads(int hotplug) {\n",
      "// Interface side of a pad change, in kz_nav.h.\n"
      "static void kz_nav_open_pad(int pad,int device);\n"
      "static void kz_nav_pads_moved(const int *previous,int old_count);\n"
      "static void kz_nav_pad_lost(int player,int previous_pad);\n"
      "static void kz_nav_give_pads_back(unsigned fresh);\n\n"
      "static void kz_refresh_pads(int hotplug) {\n"
      "    unsigned fresh=0;\n"),
     ("    int original[MAX_LOCAL_PLAYER];\n", "    int original[MAX_LOCAL_PLAYER], old_pad[MAX_LOCAL_PLAYER];\n"),
     ("        original[i]=(hotplug", "        old_pad[i]=pad;\n        original[i]=(hotplug"),
     ("    input_free_joysticks();\n    memset(kz_pad_key",
      "    kz_nav_keep_guids();\n    input_free_joysticks();\n    memset(kz_pad_key"),
     ("static void kz_nav_give_pads_back(unsigned fresh);\n",
      "static void kz_nav_give_pads_back(unsigned fresh);\nstatic void kz_nav_keep_guids(void);\n"),
     ("        kz_read_axes(num_joystick,i);\n",
      "        kz_read_axes(num_joystick,i);\n        kz_nav_open_pad(num_joystick,i);\n        fresh|=1u<<num_joystick;\n"),
     ("            if(previous[n]!=id) continue;\n",
      "            if(previous[n]!=id) continue;\n            fresh&=~(1u<<num_joystick);\n"),
     ("    if (!hotplug) return;\n", "    if (!hotplug) return;\n    kz_nav_pads_moved(previous,old_count);\n"),
     ("        if(pad<num_joystick) continue;\n        player_device_xy",
      "        if(pad<num_joystick) continue;\n        kz_nav_pad_lost(i,old_pad[i]);\n        player_device_xy"),
     ("            player_device_button_unpressed[i][b]=TRUE;\n        }\n    }\n}",
      "            player_device_button_unpressed[i][b]=TRUE;\n        }\n    }\n    kz_nav_give_pads_back(fresh);\n}"))

edit(src/"input.c",
     ('#include "kz_input.h"\n', '#include "kz_input.h"\n#include "kz_nav.h"\n'),
     ("    // Block keyboard input for players...\n    if(global_block_keyboard_timer > 0)\n    {\n        global_block_keyboard_timer--;\n    }\n",
      "    // Block keyboard input for players...\n    if(global_block_keyboard_timer > 0)\n    {\n        global_block_keyboard_timer--;\n    }\n"
      "    kz_nav_gate();\n"),
     # Zoom and rotation bindings are menu buttons while a window has the player.
     ("            // Is the player a joystick player?\n            if(player_device_type[i] > 1)\n",
      "            // Is the player a joystick player?\n            if(player_device_type[i] > 1 && !kz_nav.state[i])\n"),
     ("        if(input_active == 0 && global_block_keyboard_timer == 0)\n        {\n            // Zoom in\n",
      "        if(input_active == 0 && global_block_keyboard_timer == 0 && !kz_nav.modal)\n        {\n            // Zoom in\n"))

edit(src/"soulfu.c",
     ("    promotion_count = 0;\n", "    promotion_count = 0;\n    kz_nav_begin();\n"),
     ("      fast_run_script(main_window_script_start[j], FAST_FUNCTION_REFRESH, main_window_data[j]);\n",
      "      kz_nav_enter_window(main_window_data[j]);\n      kz_nav_scale_in(main_window_script_start[j]);\n"
      "      fast_run_script(main_window_script_start[j], FAST_FUNCTION_REFRESH, main_window_data[j]);\n"
      "      kz_nav_scale_out();\n"),
     ("    // Handle funky enchantment targeting clicks...\n", "    kz_nav_end();\n\n    // Handle funky enchantment targeting clicks...\n"),
     ("        if(mouse_down[BUTTON0])\n        {\n          // Draw a click cursor...\n",
      "        if(!kz_nav_cursor())\n        {\n          // Another device drives this menu...\n        }\n"
      "        else if(mouse_down[BUTTON0])\n        {\n          // Draw a click cursor...\n"),
     ("        x+=12.0f;\n        y+=12.0f;\n        alt_text = mouse_text;\n",
      "        kz_nav_text_place(&x, &y);\n        x+=12.0f;\n        y+=12.0f;\n        alt_text = mouse_text;\n"))

NAV = "kz_nav_cursor() && !(kz_nav_flags & KZ_NAV_OFF)"
edit(src/"runsrc.c",
     ("#define SYS_ITEMVARIANT            234\n", "#define SYS_ITEMVARIANT            234\n#define SYS_UINAV                  236\n"),
     # Two keyboard players may both leave a command unbound.
     ("                                if(player_device_type[j] == PLAYER_DEVICE_KEYBOARD)\n",
      "                                if(m && player_device_type[j] == PLAYER_DEVICE_KEYBOARD)\n"),
     ("                    case SYS_TOPWINDOW:\n                        // Delay window",
      "                    case SYS_UINAV:\n                        // j is the command, k its key and m the value...  See kz_nav.h\n"
      "                        kz_nav_set((int) j, (int) k, (int) m);\n                        break;\n"
      "                    case SYS_TOPWINDOW:\n                        // Delay window"),
     ("                    case SYS_TOPWINDOW:\n                        i = main_used_window_count;\n",
      "                    case SYS_UINAV:\n                        i = kz_nav_get((int) j, (int) k);\n                        break;\n"
      "                    case SYS_TOPWINDOW:\n                        i = main_used_window_count;\n"),
     ("            case OPCODE_WINDOWMINILIST:\n", "            case OPCODE_WINDOWMINILIST:\n                kz_nav_flags = 0;\n"),
     ("                    if(mouse_last_object==current_object_data && mouse_last_item==current_object_item)\n"
      "                    {\n                        // Able to handle input clicks...\n",
      "                    kz_nav_flags = kz_nav_widget(KZ_BOX_LIST, current_object_data, current_object_item, e, f, e+(i*script_window_scale), f+script_window_scale);\n"
      "                    if(kz_nav_flags & KZ_NAV_FOCUS)\n"
      "                    {\n"
      "                        // Keyboard or pad...  Open, move the mark, then confirm or cancel...\n"
      "                        if(opcode < 129)\n"
      "                        {\n"
      "                            opcode = 48;  // The frame shows the focus, a full glow hides the words\n"
      "                            if(kz_nav_flags & KZ_NAV_CONFIRM)\n"
      "                            {\n"
      "                                opcode = 129;\n"
      "                                kz_nav.list_pick = m < j ? m : 0;\n"
      "                                kz_nav.trap_next = TRUE;\n"
      "                                delay_promote();\n"
      "                            }\n"
      "                        }\n"
      "                        else\n"
      "                        {\n"
      "                            opcode = opcode < 239 ? opcode+16 : 255;\n"
      "                            kz_nav.trap_next = TRUE;\n"
      "                            kz_nav.list_pick = (kz_nav.list_pick + j + kz_nav_axis(KZ_UI_UP, KZ_UI_DOWN)) % j;\n"
      "                            if(opcode == 255)\n"
      "                            {\n"
      "                                script_temp_f = f + ((1.5f+kz_nav.list_pick)*script_window_scale);\n"
      "                                display_highlight(e, script_temp_f, e+(script_window_scale*i), script_temp_f+script_window_scale);\n"
      "                            }\n"
      "                            if(kz_nav_flags & KZ_NAV_CONFIRM)\n"
      "                            {\n"
      "                                m = kz_nav.list_pick;\n"
      "                                opcode = 128;\n"
      "                            }\n"
      "                            else if(kz_nav_take(KZ_UI_BACK))\n"
      "                            {\n"
      "                                opcode = 128;\n"
      "                            }\n"
      "                        }\n"
      "                    }\n"
      "                    else if(" + NAV + " && mouse_last_object==current_object_data && mouse_last_item==current_object_item)\n"
      "                    {\n                        // Able to handle input clicks...\n"),
     ("                    // Is it expanded???\n                    if(opcode > 128)\n",
      "                    // Is it expanded???\n                    if(!(" + NAV + "))\n                    {\n"
      "                        // The cursor is not in use...\n                    }\n                    else if(opcode > 128)\n"),
     ("                if(mouse_last_item == current_object_item && mouse_last_object == current_object_data)\n"
      "                {\n                    if(mouse_down[BUTTON0])\n",
      "                kz_nav_flags = kz_nav_widget(i > j ? KZ_BOX_SLIDER : KZ_BOX_SCROLL, current_object_data, current_object_item,\n"
      "                    i > j ? e-(.5f*script_window_scale) : e, i > j ? f : f-(.5f*script_window_scale),\n"
      "                    e+((i > j ? i-.5f : i)*script_window_scale), f+((i > j ? j : j-.5f)*script_window_scale));\n"
      "                if(kz_nav_flags & KZ_NAV_FOCUS)\n"
      "                {\n"
      "                    script_temp_i = i > j ? kz_nav_axis(KZ_UI_LEFT, KZ_UI_RIGHT) : kz_nav_axis(KZ_UI_UP, KZ_UI_DOWN);\n"
      "                    if(script_temp_i) k = kz_nav_slide((int) k, script_temp_i);\n"
      "                }\n"
      "                else if(!(" + NAV + "))\n"
      "                {\n"
      "                    // The cursor is not in use...\n"
      "                }\n"
      "                else if(mouse_last_item == current_object_item && mouse_last_object == current_object_data)\n"
      "                {\n                    if(mouse_down[BUTTON0])\n"),
     ("                // Check mouse over...\n                m = 0;\n                if(mouse_x > e && mouse_y > f)\n",
      "                // Check mouse over...\n                m = 0;\n"
      "                kz_nav_flags = ((uintptr_t) call_address) == 1 ? 0 : kz_nav_widget(KZ_BOX_BUTTON, current_object_data, current_object_item, e, f, script_temp_e, script_temp_f);\n"
      "                if(kz_nav_flags & KZ_NAV_FOCUS)\n"
      "                {\n"
      "                    m++;\n"
      "                    if(k < 50) k = k+(main_frame_skip<<1) > 50 ? 50 : k+(main_frame_skip<<1);\n"
      "                    if(k < 1) k = 1;\n"
      "                    if(k >= 50 && arg_address) strcpy(mouse_text, arg_address);\n"
      "                    if(kz_nav_flags & KZ_NAV_CONFIRM)\n"
      "                    {\n"
      "                        k = 255;\n"
      "                        delay_promote();\n"
      "                    }\n"
      "                }\n"
      "                else if(" + NAV + " && mouse_x > e && mouse_y > f)\n"),
     ("                // Is this the active input box?\n",
      "                kz_nav_flags = kz_nav_widget(KZ_BOX_TEXT, current_object_data, current_object_item, e, f, e+(i*script_window_scale), f+script_window_scale);\n"
      "                m = FALSE;\n"
      "                if(kz_nav.key.on && kz_nav.key.box.win == current_object_data && kz_nav.key.box.item == current_object_item)\n"
      "                {\n"
      "                    m = kz_nav_keyboard_apply(call_address);\n"
      "                }\n"
      "                else if(kz_nav_flags & KZ_NAV_CONFIRM)\n"
      "                {\n"
      "                    if(kz_nav_pad_types())\n"
      "                    {\n"
      "                        kz_nav_keyboard_open(call_address, i);\n"
      "                    }\n"
      "                    else\n"
      "                    {\n"
      "                        last_input_object = current_object_data;\n"
      "                        last_input_item = current_object_item;\n"
      "                        last_input_cursor_pos = strlen((char*) call_address);\n"
      "                        input_quick_reset_key_buffer();\n"
      "                    }\n"
      "                }\n\n\n"
      "                // Is this the active input box?\n"),
     ("                    display_input(call_address, e, f, (signed char) i, script_window_scale, (signed char) -1);\n                    push_int_stack(-1);\n",
      "                    display_input(call_address, e, f, (signed char) i, script_window_scale, (signed char) -1);\n                    push_int_stack(m ? 255 : -1);\n"),
     ("                script_temp_f = f+(script_window_scale);\n\n\n\n                if(mouse_x > e && mouse_y > f)\n",
      "                script_temp_f = f+(script_window_scale);\n\n\n\n                if(" + NAV + " && mouse_x > e && mouse_y > f)\n"),
     # Local to the interpreter: a widget may be drawn by a nested script.
     ("    intptr_t int_stack[MAX_STACK];\n", "    intptr_t int_stack[MAX_STACK];\n    unsigned kz_nav_flags = 0;\n"))

# The item can be used from the bag. Ammunition only answers with a buzz.
raw = (src/"kz_items.h").read_text()
assert raw.rstrip().endswith("#endif")
(src/"kz_items.h").write_text(raw.rstrip()[:-6] + '''static int kz_nav_usable(int id) {
    return kz_item_known(id) && item_type_script[id] && !item_type_ammo[id] &&
           sdf_read_unsigned_short(item_type_script[id]+FAST_FUNCTION_DIRECTUSAGE)!=0;
}
#endif
''')

# --------------------------------------------------------------- scripts ----
sys.path.insert(0, str(here))
from screens import screens
from inventory import inventory
screens(data, edit)
copyfile(here/"bag.src", data/"KZBAG.SRC")
inventory(data, edit)
