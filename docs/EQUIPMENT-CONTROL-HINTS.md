# Equipment control labels

Weapons and Special I/II now show each local player's configured gameplay button directly over the corresponding equipment slot (L/R/I/II). The native SoulFu font and existing window layout are retained; the label scales to fit the slot and doesn't create a new interactive widget. A keyboard's real SDL key name is used, with compact names for long modifier/keypad keys. Controllers use their detected SDL layout, explicit D-pad/stick/trigger names or the real numbered button for unfamiliar devices. Unassigned actions say `Unbound`.

The inventory action list also names the assigned gameplay key in the left/right/special equip choices. The existing Select/Back hints still name the menu-operation buttons; the gameplay key shown on each Equip choice is the one that will activate that hand or spell after the item is installed. Neither input mapping nor item logic changes.

Regression `qa/nav/split-equip-hints.txt` boots a real keyboard+pad two-player game, sets distinct control assignments, opens both inventories via the actual controls, verifies all eight rendered labels from the native frame, captures 720p/1080p, then changes one assignment and checks the affected label changes without leaking to P1. Existing navigation and split-screen checks still run. The SDL virtual controller test is not evidence of a physical controller.
