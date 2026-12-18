from pathlib import Path
import re

root = Path("source-tree/datadir")
main_path = root / "WMAIN.SRC"
main = main_path.read_text(encoding="latin-1")

# Move the original no-player focus pulse onto the new Controls button bounds.
highlight_positions = [
    ("lx = 0.0  - size", "lx = 2.6 - size"),
    ("rx = 16.0 + size", "rx = 13.4 + size"),
    ("ty = 8.0-y", "ty = 6.5-y"),
    ("by = 10.0-y", "by = 7.5-y"),
    ("ty = 8.0+y", "ty = 6.5+y"),
    ("by = 10.0+y", "by = 7.5+y"),
]
for old, new in highlight_positions:
    if main.count(old) != 1:
        raise SystemExit("Menu rewrite aborted: could not relocate legacy focus pulse: " + old)
    main = main.replace(old, new, 1)

# Remove the two legacy overlays inserted before the old render-section anchor.
# These survived earlier rewrites because they sat just above the replaced block.
legacy_pre_render = [
    '  WindowBorder(FALSE, 6.5, 2.6, 9.0, 1.05, BORDER_TITLE)',
    'KenzornString("MAIN MENU", 0.5, 0.05, 0.78, WHITE)',
    '  WindowBorder(FALSE, -9.0, 15.7, 18, 1, BORDER_LOW_TITLE)',
    '  KenzornString("SOULFU: KENZORN V0.5.0", 3.4, 0.1, 0.70, WHITE)',
]
for old in legacy_pre_render:
    count = main.count(old)
    if count > 1:
        raise SystemExit("Menu rewrite aborted: duplicate legacy pre-render overlay: " + old)
    if count == 1:
        main = main.replace(old, "", 1)

render_anchor = "  // Title bar (no drag)"
flash_anchor = "  // Highlight controls menu if we don't have any players setup..."
if main.count(render_anchor) != 1 or main.count(flash_anchor) != 1:
    raise SystemExit("Menu rewrite aborted: expected unique rendering and focus-feedback anchors.")

# Move all original action side effects into one controller. Refresh becomes
# a presentation entry point and calls that controller once per frame.
refresh_signature = "Refresh()\n  int    i, self\n  float  y, yadd, xpos, xadd\n  float screenx"
if main.count(refresh_signature) != 1:
    raise SystemExit("Menu rewrite aborted: original Refresh() signature was not unique.")
refresh_start = main.index(refresh_signature)
action_marker = "  // Allow us to save data in the window's properties..."
if main.count(action_marker) != 1:
    raise SystemExit("Menu rewrite aborted: action-controller boundary was not unique.")
action_init = main.index("  self = FindSelf()\n", main.index(action_marker)) + len("  self = FindSelf()\n")
render_start = main.index(render_anchor, action_init)
action_body = main[action_init:render_start]

# Preserve screen-centering values used by the original action routes.
controller = """KenzornMainMenuActions()
  int i, self
  float xpos, xadd, screenx
  screenx = SystemGet(SYS_SCREENPARAMS, 0, 2)
  xadd = screenx / 2
  xpos = xadd / 2
  self = FindSelf()
  KenzornMenuKeyboard()
""" + action_body + """


//-----------------------------------------------------------------------
"""
refresh = """Refresh()
  int i, self
  self = FindSelf()
  KenzornMainMenuActions()

"""
main = main[:refresh_start] + controller + refresh + main[render_start:]

# The old message-of-the-day window draws the legacy quote bubble and character
# over the menu. It is intentionally removed; the new scene is self-contained.
bubble_spawn = '  Spawn(WINDOW, 0.0, 0.0, 0.0, "FILE:WBUBBLE.RUN")'
if main.count(bubble_spawn) != 1:
    raise SystemExit("Menu rewrite aborted: expected exactly one legacy quote-bubble spawn.")
main = main.replace(bubble_spawn, "  // Kenzorn menu scene has no legacy quote-bubble overlay.", 1)

# Replace every legacy overlay (title, footer, old panel, flags and promo art)
# with one complete composition. Button IDs and their original action routes
# remain unchanged.
start = main.index(render_anchor)
end = main.index(flash_anchor, start)
render = r'''  // The approved Kenzorn artwork contains the complete menu composition.
  // Keep only invisible WindowImage hitboxes so the original actions stay live.
  WindowBorder(FALSE, -8.0, -7.0, 16.0, 16.0, BORDER_NONE)

  // Hitboxes are mapped to the eight parchment buttons in the approved 16:9 scene.
  // The scene fills a 16x16 virtual viewport; each row is independently clickable.
  button1 = KenzornMenuHitbox(button1, 11.08, 9.88, 1.86, 0.38, menu_selection == 0)
  if(button1 > 0 && button1 < 250)
    menu_selection = 0
  button8 = KenzornMenuHitbox(button8, 11.08, 10.35, 1.86, 0.38, menu_selection == 1)
  if(button8 > 0 && button8 < 250)
    menu_selection = 1
  button2 = KenzornMenuHitbox(button2, 11.08, 10.82, 1.86, 0.38, menu_selection == 2)
  if(button2 > 0 && button2 < 250)
    menu_selection = 2
  button3 = KenzornMenuHitbox(button3, 11.08, 11.29, 1.86, 0.38, menu_selection == 3)
  if(button3 > 0 && button3 < 250)
    menu_selection = 3
  button4 = KenzornMenuHitbox(button4, 11.08, 11.76, 1.86, 0.38, menu_selection == 4)
  if(button4 > 0 && button4 < 250)
    menu_selection = 4
  button5 = KenzornMenuHitbox(button5, 11.08, 12.23, 1.86, 0.38, menu_selection == 5)
  if(button5 > 0 && button5 < 250)
    menu_selection = 5
  button6 = KenzornMenuHitbox(button6, 11.08, 12.70, 1.86, 0.38, menu_selection == 6)
  if(button6 > 0 && button6 < 250)
    menu_selection = 6
  button7 = KenzornMenuHitbox(button7, 11.08, 13.17, 1.86, 0.38, menu_selection == 7)
  if(button7 > 0 && button7 < 250)
    menu_selection = 7
'''
main = main[:start] + render + "\n\n" + main[end:]

# The reference artwork already contains the static Settings highlight and cursor.
# Do not paint the old animated no-player highlight over the baked menu buttons.
flash_start = main.index(flash_anchor)
flash_end = main.index("\n\n\n//-----------------------------------------------------------------------", flash_start)
main = main[:flash_start] + "  // No legacy timer overlay is used in the rebuilt menu.\n" + main[flash_end:]

# Guardrails: fail if old presentation layers or duplicate windows survive.
if main.count("WindowBorder(FALSE, -8.0, -7.0, 16.0, 16.0, BORDER_NONE)") != 1:
    raise SystemExit("Menu rewrite verification failed; the single borderless coordinate origin is missing.")
if "BORDER_FULL" in main or "WindowBorder(FALSE, -7.0, -5.2" in main or "WindowBorder(FALSE, 6.5, 3.8" in main:
    raise SystemExit("Menu rewrite verification failed; an opaque legacy/menu panel is still being drawn.")
for obsolete in [
    'Spawn(WINDOW, 0.0, 0.0, 0.0, "FILE:WBUBBLE.RUN")',
    "TitleBar(FALSE", "www.AaronBishopGames.com",
    "WindowBorder(FALSE, 6.5, 2.6, 9.0, 1.05, BORDER_TITLE)",
    "SOULFU: KENZORN V0.5.0",
    "Copyright 2007, Aaron Bishop", "FILE:=FRANCE.RGB",
    "FILE:=SPAIN.RGB", "FILE:=ITALY.RGB", "FILE:=GERMANY.RGB",
    "FILE:=POLAND.RGB", "KenzornString(\"COPYRIGHT",
]:
    if obsolete in main:
        raise SystemExit("Menu rewrite verification failed; legacy overlay remains: " + obsolete)

expected = [
    'KenzornMenuHitbox(button1, 11.08, 9.88, 1.86, 0.38, menu_selection == 0',
    'KenzornMenuHitbox(button8, 11.08, 10.35, 1.86, 0.38, menu_selection == 1',
    'KenzornMenuHitbox(button2, 11.08, 10.82, 1.86, 0.38, menu_selection == 2',
    'KenzornMenuHitbox(button3, 11.08, 11.29, 1.86, 0.38, menu_selection == 3',
    'KenzornMenuHitbox(button4, 11.08, 11.76, 1.86, 0.38, menu_selection == 4',
    'KenzornMenuHitbox(button5, 11.08, 12.23, 1.86, 0.38, menu_selection == 5',
    'KenzornMenuHitbox(button6, 11.08, 12.70, 1.86, 0.38, menu_selection == 6',
    'KenzornMenuHitbox(button7, 11.08, 13.17, 1.86, 0.38, menu_selection == 7',
]
for token in expected:
    if token not in main:
        raise SystemExit("Menu rewrite verification failed; missing invisible action hitbox: " + token)
if main.count("KenzornMenuHitbox(button") != 8:
    raise SystemExit("Menu rewrite verification failed; expected exactly eight invisible action hitboxes.")
if "KenzornMenuKeyboard()" not in main:
    raise SystemExit("Menu rewrite verification failed; keyboard navigation controller is missing.")
for token in ["SystemGet(SYS_KEYDOWN, 82, 0)", "SystemGet(SYS_KEYDOWN, 81, 0)", "SystemGet(SYS_KEYDOWN, 40, 0)"]:
    if token not in main:
        raise SystemExit("Menu rewrite verification failed; keyboard navigation key binding missing: " + token)
for token in [
    "if(button1 == 250)", "if(button8 == 250)", "if(button2 == 250)",
    "if(button3 == 250)", "if(button4 == 250)", "if(button5 == 250)",
    "if(button6 == 250)", "if(button7 == 250)",
    'Spawn(WINDOW, screenx / 2, 280.0, 1.0, "FILE:WLOADER.RUN")',
    "MAPGEN.Setup()", "SystemSet(SYS_QUITGAME, 0, 0, TRUE)",
]:
    if token not in main:
        raise SystemExit("Menu rewrite verification failed; original action route missing: " + token)

main_path.write_text(main, encoding="latin-1")
if main.count("KenzornMainMenuActions()") != 2:
    raise SystemExit("Menu rewrite verification failed; controller must be defined and called once.")
if "Refresh()\n  int i, self\n  self = FindSelf()\n  KenzornMainMenuActions()" not in main:
    raise SystemExit("Menu rewrite verification failed; Refresh() is not presentation-only.")
print("Kenzorn main menu fully rebuilt: dedicated castle background, no quote bubble, no legacy footer/flags, new wordmark, centered panel, eight functional actions.")
