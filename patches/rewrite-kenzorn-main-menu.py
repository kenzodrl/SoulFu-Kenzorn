from pathlib import Path
import re

root = Path("source-tree/datadir")
main_path = root / "WMAIN.SRC"
main = main_path.read_text(encoding="latin-1")

render_anchor = "  // Title bar (no drag)"
flash_anchor = "  // Highlight controls menu if we don't have any players setup..."
if main.count(render_anchor) != 1 or main.count(flash_anchor) != 1:
    raise SystemExit("Menu rewrite aborted: expected unique rendering and focus-feedback anchors.")

# Refactor the legacy monolithic Refresh() into a dedicated action controller
# plus a presentation-only Refresh(). Keep the engine side effects verbatim.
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

# Replace the complete legacy presentation with the new independent layout.
start = main.index(render_anchor)
end = main.index(flash_anchor, start)
render = r'''  // KENZORN FRONT-END: independent presentation layer.
  // The original action handlers above remain the single source of game behavior.
  // All coordinates are relative to the centered main-menu window.

  // Main frame and title plate.
  // Wordmark uses its own origin so it never inherits the menu panel offset.
  WindowBorder(FALSE, -5.2, -10.75, 10.4, 2.8, BORDER_NONE)
  KenzornString("SOULFU", 2.28, 0.30, 1.35, WHITE)
  KenzornString("KENZORN", 3.13, 1.70, 0.82, WHITE)
  KenzornString("A COMMUNITY EDITION", 1.74, 2.48, 0.48, WHITE)

  // Separate title plate and menu body; each has an explicit local origin.
  WindowBorder(FALSE, -8.6, -7.35, 17.2, 1.05, BORDER_TITLE)
  KenzornString("MAIN MENU", 6.07, 0.15, 0.78, WHITE)
  WindowBorder(FALSE, -8.6, -6.30, 17.2, 13.65, BORDER_FULL)

  // Eight stable action IDs. Button coordinates are local to the centered panel.
  button1 = KenzornButtonImage(button1, 1.1, 0.70, 15.0, 1.25, StringLanguage(15))   // Local Game
  button8 = KenzornButtonImage(button8, 1.1, 2.15, 15.0, 1.25, StringLanguage(180))  // Load Game
  button2 = KenzornButtonImage(button2, 1.1, 3.60, 15.0, 1.25, StringLanguage(16))  // Network Game
  button3 = KenzornButtonImage(button3, 1.1, 5.05, 15.0, 1.25, StringLanguage(2))    // Settings
  button4 = KenzornButtonImage(button4, 1.1, 6.50, 15.0, 1.25, StringLanguage(17))   // Controls

  if(SystemGet(SYS_DEVTOOL, 0, 0) && CHEAT)
    button5 = KenzornButtonImage(button5, 1.1, 7.95, 15.0, 1.25, StringLanguage(181)) // Tools
  else
    if(SystemGet(SYS_PAYINGCUSTOMER, 0, 0))
      button5 = KenzornButtonImage(button5, 1.1, 7.95, 15.0, 1.25, StringLanguage(182)) // Thanks!
    else
      if(timer & 128)
        if(timer & 64)
          button5 = KenzornButtonImage(button5, 1.1, 7.95, 15.0, 1.25, StringLanguage(183)) // Want More?
        else
          button5 = KenzornButtonImage(button5, 1.1, 7.95, 15.0, 1.25, StringLanguage(184)) // Be Nice!
      else
        if(timer & 64)
          button5 = KenzornButtonImage(button5, 1.1, 7.95, 15.0, 1.25, StringLanguage(185)) // It's Free!
        else
          button5 = KenzornButtonImage(button5, 1.1, 7.95, 15.0, 1.25, StringLanguage(184)) // Be Nice!

  button6 = KenzornButtonImage(button6, 1.1, 9.40, 15.0, 1.25, StringLanguage(186)) // High Scores
  button7 = KenzornButtonImage(button7, 1.1, 10.85, 15.0, 1.25, StringLanguage(19))  // Quit

  // English-only build: language selection and legacy footer are not overlaid.
'''
main = main[:start] + render + "\n\n" + main[end:]

# Ensure the renderer has no remnants of the previous right-anchored layout.
for obsolete in [
    "WindowBorder(FALSE, 6.5, 2.6",
    "WindowBorder(FALSE, 6.5, 3.8",
    "KenzornButtonImage(button1, 0.35",
    "KenzornButtonImage(button7, 0.35",
    "FILE:=FRANCE.RGB", "FILE:=SPAIN.RGB", "FILE:=ITALY.RGB",
    "FILE:=GERMANY.RGB", "FILE:=POLAND.RGB",
]:
    if obsolete in main:
        raise SystemExit("Menu rewrite verification failed; legacy layout remains: " + obsolete)

expected = [
    'KenzornButtonImage(button1, 1.1, 0.70, 15.0, 1.25',
    'KenzornButtonImage(button8, 1.1, 2.15, 15.0, 1.25',
    'KenzornButtonImage(button2, 1.1, 3.60, 15.0, 1.25',
    'KenzornButtonImage(button3, 1.1, 5.05, 15.0, 1.25',
    'KenzornButtonImage(button4, 1.1, 6.50, 15.0, 1.25',
    'KenzornButtonImage(button6, 1.1, 9.40, 15.0, 1.25',
    'KenzornButtonImage(button7, 1.1, 10.85, 15.0, 1.25',
]
for token in expected:
    if token not in main:
        raise SystemExit("Menu rewrite verification failed; missing centered control: " + token)
if main.count("KenzornButtonImage(button") != 13:
    raise SystemExit("Menu rewrite verification failed; all 13 conditional button render calls must remain.")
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
    raise SystemExit("Menu rewrite verification failed; the controller must be defined and called exactly once.")
if "Refresh()\n  int i, self\n  self = FindSelf()\n  KenzornMainMenuActions()" not in main:
    raise SystemExit("Menu rewrite verification failed; Refresh() is not presentation-only.")
print("Kenzorn main menu rewritten: isolated action controller, centered frame, independent wordmark, eight aligned action rows, original action routes preserved.")
