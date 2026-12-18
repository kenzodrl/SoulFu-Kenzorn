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
render = r'''  // SOULFU: KENZORN - rebuilt main-menu presentation.
  // WKENZBG owns the full-screen castle artwork and baked-in wordmark.
  // This borderless window establishes one consistent 16x16 UI coordinate space.
  WindowBorder(FALSE, -8.0, -7.0, 16.0, 16.0, BORDER_NONE)

  // Menu heading sits below the logo; no opaque legacy panel is drawn.
  KenzornString("MAIN MENU", 6.2, 0.85, 0.55, WHITE)

  // Eight centered, evenly spaced, interactive actions.
  button1 = KenzornButtonImage(button1, 2.6, 2.00, 10.8, 0.95, "LOCAL GAME")
  button8 = KenzornButtonImage(button8, 2.6, 3.20, 10.8, 0.95, "LOAD GAME")
  button2 = KenzornButtonImage(button2, 2.6, 4.40, 10.8, 0.95, "NETWORK GAME")
  button3 = KenzornButtonImage(button3, 2.6, 5.60, 10.8, 0.95, "SETTINGS")
  button4 = KenzornButtonImage(button4, 2.6, 6.80, 10.8, 0.95, "CONTROLS")

  // Keep the original fifth action route and its account-dependent behavior.
  if(SystemGet(SYS_DEVTOOL, 0, 0) && CHEAT)
    button5 = KenzornButtonImage(button5, 2.6, 8.00, 10.8, 0.95, "DEVELOPER TOOLS")
  else
    if(SystemGet(SYS_PAYINGCUSTOMER, 0, 0))
      button5 = KenzornButtonImage(button5, 2.6, 8.00, 10.8, 0.95, "THANK YOU")
    else
      button5 = KenzornButtonImage(button5, 2.6, 8.00, 10.8, 0.95, "SUPPORT THE GAME")

  button6 = KenzornButtonImage(button6, 2.6, 9.20, 10.8, 0.95, "HIGH SCORES")
  button7 = KenzornButtonImage(button7, 2.6, 10.40, 10.8, 0.95, "QUIT")

  // No title panel, footer window, language flag, or legacy artwork overlays.
'''
main = main[:start] + render + "\n\n" + main[end:]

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
    'KenzornButtonImage(button1, 2.6, 2.00, 10.8, 0.95',
    'KenzornButtonImage(button8, 2.6, 3.20, 10.8, 0.95',
    'KenzornButtonImage(button2, 2.6, 4.40, 10.8, 0.95',
    'KenzornButtonImage(button3, 2.6, 5.60, 10.8, 0.95',
    'KenzornButtonImage(button4, 2.6, 6.80, 10.8, 0.95',
    'KenzornButtonImage(button6, 2.6, 9.20, 10.8, 0.95',
    'KenzornButtonImage(button7, 2.6, 10.40, 10.8, 0.95',
]
for token in expected:
    if token not in main:
        raise SystemExit("Menu rewrite verification failed; missing new action row: " + token)
if main.count("KenzornButtonImage(button") != 10:
    raise SystemExit("Menu rewrite verification failed; expected 10 calls including 3 support states.")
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
