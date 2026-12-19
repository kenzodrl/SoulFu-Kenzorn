# First playable milestone — menu to first map

## Target
Produce a Windows x64 test build that can be launched from the main menu, open Local Game, create and save a Soldier or Wizard profile, and enter a controllable first-map test area.

## Implemented in this milestone
- Main menu retains the approved reference artwork and eight independent interaction hitboxes.
- Local Game opens the Player 1 setup screen.
- Character name generation, Soldier/Wizard selection, appearance parameters and legacy-table-based stat rolls remain available.
- Character profiles are saved to `user://local_player.cfg`.
- The new **Create & Enter World** action saves the profile and changes to `res://scenes/first_map.tscn`.
- The first map is a Godot 3D gameplay sandbox with a controllable third-person test character, collision, movement, jump, run, camera look and pause/return controls.
- Load Game checks for a saved profile and reopens the character setup screen with the saved values.
- Settings exposes local master-volume and fullscreen controls.
- Controls, High Scores, It's Free and Network Game now have dedicated information panels rather than silent/unwired menu buttons.
- CI runs a headless startup test for the first-map scene before exporting Windows x64.

## Explicit limitations
- The first map is a newly constructed playable test courtyard, not yet a converted original SoulFu map or the original MAPGEN output.
- The player in the test map is a temporary capsule placeholder, not the assembled legacy Soldier/Wizard model.
- The character-creation 3D preview remains disabled until the original shared skeleton, body-part selection, skinning and texture channels are ported correctly.
- Network Game is informational only; multiplayer transport is not implemented.
- High Scores is informational only; legacy score storage and ranking rules are not yet ported.
- Load Game currently restores the saved character profile into setup; full save-slot/world-state loading is not implemented.
- The other original gameplay systems (combat, enemies, items, inventory, progression, original map assets and world scripting) are not represented by this milestone.

## Acceptance checks
1. Godot 4.3 imports the project without script errors.
2. Main menu and Local Game scenes pass headless startup.
3. First-map scene passes headless startup.
4. Windows x64 export is produced and packaged.
5. Runtime interaction on Windows is still a separate manual acceptance check; CI export success alone is not proof of a fully playable original game.
