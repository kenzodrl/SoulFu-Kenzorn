from pathlib import Path
import re

root = Path("source-tree/datadir")
generic_path = root / "GENERIC.SRC"
generic = generic_path.read_text(encoding="latin-1")
start = generic.find("int KenzornButtonImage(")
end = generic.find("int ButtonImage(", start)
if start < 0 or end < 0:
    raise SystemExit("Kenzorn UI prototype: shared button helper not found.")
helper = '''int KenzornButtonImage(int value, float x, float y, float w, float h, int tag)
  float label_x, label_y, label_width, scale
  scale = 0.78
  label_width = StringLength(tag)*scale*0.72
  if(value < 250)
    value = WindowImage(x, y, w, h, "FILE:KBTN.RGB", NULL, 0)
  else
    WindowImage(x+w, y+h, -w, -h, "FILE:KBTN.RGB", NULL, 0)
    value--
  label_x = x + (w-label_width)*0.5
  label_y = y + (h-scale)*0.5
  KenzornString(tag, label_x, label_y, scale, WHITE)
  return value


// Invisible image-backed hitbox for the artwork-based Kenzorn main menu.
// The labels and button frames are baked into KMENU.JPG; this helper only
// preserves the original WindowImage mouse/keyboard interaction state.
int KenzornMenuHitbox(int value, float x, float y, float w, float h)
  if(value < 250)
    value = WindowImage(x, y, w, h, NULL, NULL, 0)
  else
    WindowImage(x+w, y+h, -w, -h, NULL, NULL, 0)
    value--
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

for token in [
    'MAPGEN.SetCurrentRoom(room)',
    'SystemSet(SYS_LOAD, slot_load+1, 0, 0)',
    'SystemSet(SYS_STARTGAME, 0, 0, 0)',
    'Spawn(WINDOW, screenx / 2, 150.0, 1.0, "FILE:WFADER.RUN")',
]:
    if token not in loader:
        raise SystemExit("Kenzorn UI prototype: load-flow invariant missing: " + token)
print("Kenzorn UI prototype applied: shared button renderer, normalized main-menu hitboxes, and matching save-slot browser buttons.")
