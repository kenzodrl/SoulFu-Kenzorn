from pathlib import Path
import re

root = Path("source-tree/datadir")
generic_path = root / "GENERIC.SRC"
generic = generic_path.read_text(encoding="latin-1")
start = generic.find("int KenzornButtonImage(")
end = generic.find("int ButtonImage(", start)
if start < 0 or end < 0:
    raise SystemExit("Kenzorn UI prototype: shared button helper not found.")
if "int KenzornString(" not in generic:
    raise SystemExit("Kenzorn UI prototype: custom Kenzorn typeface helper is missing.")
helper = '''int KenzornButtonImage(int value, float x, float y, float w, float h, int tag)
  float length, label_x, label_y
  length = StringLength(tag)*0.72*0.92
  label_x = x+(w-length)*0.5
  label_y = y+((h-0.92)*0.5)
  if(value < 250)
    value = WindowImage(x, y, w, h, "FILE:KBTN.RGB", NULL, 0)
  else
    WindowImage(x+w, y+h, -w, -h, "FILE:KBTN.RGB", NULL, 0)
    value--
  KenzornString(tag, label_x, label_y, 0.92, WHITE)
  return value


// Main-menu hitbox with independent normal, hover, focus and pressed feedback.
// The approved scene supplies the static pixel-art button artwork.
int KenzornMenuHitbox(int value, float x, float y, float w, float h, int focused)
  int alpha
  alpha = 0
  if(value < 250)
    value = WindowImage(x, y, w, h, NULL, NULL, 0)
    if(value > 0)
      alpha = 90 + (value*2)
    else
      if(focused)
        alpha = 72
  else
    WindowImage(x+w, y+h, -w, -h, NULL, NULL, 0)
    value--
    alpha = 176
  if(alpha > 0)
    WindowMegaImage(x,y, x+w,y, x+w,y+h, x,y+h, 0.0,0.0, 1.0,1.0, WHITE, ALPHA_LIGHT | alpha, "FILE:=RED.RGB")
  return value


// Kenzorn shared UI prototype: used by the main menu and load browser.


'''
generic = generic[:start] + helper + generic[end:]
generic_path.write_text(generic, encoding="latin-1")

main_path = root / "WMAIN.SRC"
main = main_path.read_text(encoding="latin-1")
positions = {"1":"0.0", "8":"2.0", "2":"4.0", "3":"6.0",
             "4":"8.0", "5":"10.0", "6":"12.0", "7":"14.0"}
pattern = re.compile(r'(KenzornButtonImage\(button(1|2|3|4|5|6|7|8),\s*)[^,]+,\s*[^,]+,\s*[^,]+,\s*[^,]+,')
def place_button(match):
    return match.group(1) + "0.0, " + positions[match.group(2)] + ", 16.0, 2.0,"
main, count = pattern.subn(place_button, main)
if count != 13:
    raise SystemExit(f"Kenzorn UI prototype: expected 13 main-menu button call sites, found {count}.")

# Keep keyboard focus and edge-trigger state in unused WMAIN window properties.
defines = """#define menu_selection self.stat19l
#define menu_up_last self.stat19h
#define menu_down_last self.stat20l
#define menu_confirm_last self.stat20h

"""
if main.count("#define menu_selection") == 0:
    marker = "#define FLASH_RATE 300"
    if main.count(marker) != 1:
        raise SystemExit("Kenzorn UI prototype: main-menu state insertion point not unique.")
    main = main.replace(marker, defines + marker, 1)

keyboard = '''KenzornMenuKeyboard()
  int up, down, confirm, self
  self = FindSelf()
  up = SystemGet(SYS_KEYDOWN, 82, 0)
  down = SystemGet(SYS_KEYDOWN, 81, 0)
  confirm = SystemGet(SYS_KEYDOWN, 40, 0)
  if(SystemGet(SYS_KEYDOWN, 44, 0))
    confirm = 1

  if(up && !menu_up_last)
    if(menu_selection > 0)
      menu_selection--
    else
      menu_selection = 7
  if(down && !menu_down_last)
    if(menu_selection < 7)
      menu_selection++
    else
      menu_selection = 0

  if(confirm && !menu_confirm_last)
    if(menu_selection == 0)
      button1 = 250
    if(menu_selection == 1)
      button8 = 250
    if(menu_selection == 2)
      button2 = 250
    if(menu_selection == 3)
      button3 = 250
    if(menu_selection == 4)
      button4 = 250
    if(menu_selection == 5)
      button5 = 250
    if(menu_selection == 6)
      button6 = 250
    if(menu_selection == 7)
      button7 = 250

  menu_up_last = up
  menu_down_last = down
  menu_confirm_last = confirm


'''
if main.count("KenzornMenuKeyboard()") == 0:
    marker = "Spawn()\n"
    if main.count(marker) != 1:
        raise SystemExit("Kenzorn UI prototype: keyboard helper insertion point not unique.")
    main = main.replace(marker, keyboard + marker, 1)
spawn_init = "  ticker_alpha = 0"
if main.count(spawn_init) != 1:
    raise SystemExit("Kenzorn UI prototype: menu state initialization point not unique.")
main = main.replace(spawn_init, spawn_init + "\n  menu_selection = 0\n  menu_up_last = 0\n  menu_down_last = 0\n  menu_confirm_last = 0", 1)
main_path.write_text(main, encoding="latin-1")

loader_path = root / "WLOADER.SRC"
loader = loader_path.read_text(encoding="latin-1")
old_one = 'button_one = ButtonImage(button_one, 0.0, 0.0, 18.0, 2.0, StringLanguage(1))'
old_two = 'button_two = ButtonImage(button_two, 18.0, 0.0, 18.0, 2.0, StringLanguage(180))'
new_one = 'button_one = KenzornButtonImage(button_one, 0.0, 0.0, 18.0, 2.0, StringLanguage(1))'
new_two = 'button_two = KenzornButtonImage(button_two, 18.0, 0.0, 18.0, 2.0, StringLanguage(180))'
if loader.count(old_one) != 1 or loader.count(old_two) != 1:
    raise SystemExit("Kenzorn UI prototype: expected original load-browser button call sites.")
loader = loader.replace(old_one, new_one, 1).replace(old_two, new_two, 1)
loader_path.write_text(loader, encoding="latin-1")

# Give every standard menu/dialog button the same Kenzorn visual treatment.
# Keep the vertical list controls on their native specialized renderer.
for filename in ("WSETTING.SRC", "WHISCORE.SRC", "WSPAWN.SRC", "WLEAVE.SRC"):
    path = root / filename
    source = path.read_text(encoding="latin-1")
    calls = source.count("ButtonImage(")
    if calls == 0:
        raise SystemExit("Kenzorn UI prototype: no standard button calls found in " + filename)
    source = source.replace("ButtonImage(", "KenzornButtonImage(")
    path.write_text(source, encoding="latin-1")
    if re.search(r"(?<!Kenzorn)ButtonImage\(", source):
        raise SystemExit("Kenzorn UI prototype: legacy standard button remains in " + filename)

for token in [
    'MAPGEN.SetCurrentRoom(room)',
    'SystemSet(SYS_LOAD, slot_load+1, 0, 0)',
    'SystemSet(SYS_STARTGAME, 0, 0, 0)',
    'Spawn(WINDOW, screenx / 2, 150.0, 1.0, "FILE:WFADER.RUN")',
]:
    if token not in loader:
        raise SystemExit("Kenzorn UI prototype: load-flow invariant missing: " + token)
for token in ["KenzornMenuKeyboard()", "menu_selection = 0", "SystemGet(SYS_KEYDOWN, 82, 0)", "SystemGet(SYS_KEYDOWN, 81, 0)"]:
    if token not in main:
        raise SystemExit("Kenzorn UI prototype: keyboard navigation invariant missing: " + token)
print("Kenzorn shared controls applied: mouse hover/focus/pressed feedback, keyboard navigation and original save/load flow preserved.")
