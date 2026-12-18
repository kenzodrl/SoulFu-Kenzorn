# Kenzorn UI System Rewrite

## Goal

Replace the stacked, patch-based menu/loading presentation with a small, coherent UI layer for the private Kenzorn build. Keep the SoulFu gameplay/runtime and existing game data formats intact.

## Non-goals

- Do not rewrite the 3D renderer, world simulation, networking, character creation rules, or save-file format.
- Do not change the semantics of Local Game, Load Game, Network Game, Settings, Controls, High Scores, Be Nice/Thanks, or Quit.
- Do not discard the existing save slots or player bindings.
- Do not patch the upstream community repository or the `main` branch.

## Proposed structure

### 1. UI state and navigation

Use one explicit screen-state owner for the front-end flow:

- Boot / intro
- Main menu
- Local-game player setup
- Load-slot selection
- Loading transition
- Settings
- Controls
- High scores
- Confirmation / error overlays

Every transition must have one entry and exit path. Returning from a child screen restores the prior screen instead of recreating the main menu ad hoc. Escape/back behavior is consistent.

### 2. Rendering

Separate presentation from behavior. UI panels, typography, buttons, focus/hover/pressed states, modal overlays, and transitions are drawn by shared helpers. Background artwork is a separate scene layer and must not contain baked-in UI labels, copyright text, menu buttons, language badges, or interactive indicators.

Use the engine's existing input/window APIs first. If they cannot support a required behavior, add a narrow rendering/input abstraction in the engine rather than adding more per-screen coordinate patches.

### 3. Main menu

Create a dedicated Kenzorn main-menu screen with a single background scene and eight functional actions. Each button has one stable action ID; visual layout is independent from the action handler. The menu is responsive to the engine's virtual screen dimensions and aspect ratio.

### 4. Load flow

Keep save-slot discovery and save data handling compatible with the existing `SYS_LOAD` and `MAPGEN` mechanisms. Replace only the presentation/navigation around them:

1. Load Game opens a dedicated slot browser.
2. Slot selection previews availability and player data without starting the game.
3. Confirm validates the slot, restores the expected local-player setup, and enters the loading transition.
4. Cancel returns to the previous screen.
5. Missing/corrupt slots show an in-app message and never leave the user on a blank screen.

### 5. Loading screen

Replace the current one-off `display_loadin()` art routine with a dedicated loading renderer that:
- draws one background with correct aspect-ratio handling;
- draws the Kenzorn mark and progress indicator as independent layers;
- clamps progress to 0..1 and handles unknown progress gracefully;
- releases/reloads texture resources safely across display changes;
- does not assume that a JPEG has already been decoded by an unrelated window script.

### 6. Asset pipeline

Keep source artwork at its authored resolution. Generate runtime textures deterministically and validate dimensions, alpha/transparency, color depth, and expected filenames during the build. Never bake live UI into the background image. Avoid JPEG for pixel-art UI where compression artifacts are visible; use a lossless format supported by the engine or convert to its native texture format.

## Rewritten main-menu milestone

The previous right-anchored prototype is superseded by `patches/rewrite-kenzorn-main-menu.py`. This pass replaces the complete legacy rendering section of `WMAIN.SRC` with a centered presentation layer: a transparent coordinate origin, wordmark composited into the scene artwork, and eight aligned action rows without an opaque panel. It preserves the original action handlers and engine routes for local play, loading, networking, settings, controls, scores, and quit. The asset pipeline also retains the full 512x288 authored menu-scene resolution instead of reducing it to 256x144 and enlarging it again.

This milestone is still subject to a successful script compilation and runtime visual/input verification. A successful build is not proof that the menu has been visually accepted.

## Complete main-menu rebuild

The main-menu presentation is now replaced by a detailed castle scene cropped from the lower-right panel of `assets/kenzorn-screens.svg` and a newly composed foreground UI. The foreground contains a centered framed panel, SoulFu/Kenzorn wordmark, and eight aligned actions. The legacy quote-bubble window is no longer spawned from the main menu; legacy title/footer/language-flag overlays are removed. The fifth action is relabeled to match its existing support/developer/thank-you behavior. The original action handlers are isolated in `KenzornMainMenuActions()`; `Refresh()` delegates to that controller and draws the presentation. The no-player focus animation is retargeted to the new Controls row.

The build must validate the menu rewrite and compile all scripts before the installer is considered deliverable. Runtime visual and input testing still requires launching the build in a Windows graphical session.

## Root-cause correction: single coordinate space and scene ownership

The failed screenshot exposed two concrete implementation defects: the main-menu script positioned its controls relative to a WindowBorder origin but supplied already-offset negative coordinates, so the menu shifted a second time; and the workflow replaced the detailed four-scene menu artwork with a much simpler geometric placeholder. The corrected implementation now:

- Uses one borderless 16x16 WindowBorder solely to establish the menu coordinate origin.
- Removes the opaque full panel; the background scene owns the entire 16:9 composition.
- Places all eight hit-tested actions in one centered column inside that coordinate space.
- Retargets the no-player focus animation to the actual Controls row.
- Uses the detailed lower-right Kenzorn scene from kenzorn-screens.svg instead of overwriting it with the flat placeholder.
- Composites the transparent SoulFu/Kenzorn wordmark into the menu scene and integrates the adventurer, quote, community badge, and copyright footer into the artwork.
- Keeps the original menu action handlers and navigation routes in KenzornMainMenuActions().

The build is required to reject any remaining opaque menu panel or old coordinate origin. A successful compile still does not replace runtime screenshot and input validation.
## Implementation sequence

1. Map all existing front-end transitions and save/load side effects.
2. Introduce shared UI helpers and explicit screen IDs/state.
3. Rebuild main menu with preserved action handlers.
4. Rebuild save-slot browser and confirmation/cancel behavior.
5. Replace loading renderer and asset lifecycle.
6. Remove legacy overlays and old patch-generated menu/loading code.
7. Add build-time checks for assets, scripts, and transitions.
8. Produce a portable Windows build and inspect runtime screenshots before declaring completion.

## Acceptance criteria

- No overlapping or duplicated scene/UI elements at 16:9 and 4:3.
- No black/empty background due to missing texture conversion or ordering.
- All main-menu actions retain their original behavior.
- Load slots can be selected, cancelled, confirmed, and loaded.
- Missing slots produce a clear error state.
- Loading progress remains visible and correctly scaled.
- UI labels remain crisp at supported display scales.
- Runtime screenshot review is required; compilation success alone is not acceptance.


## Prototype milestone
The first implementation milestone shares one Kenzorn button renderer between the main menu and save-slot browser while preserving original menu action handlers and save/load engine operations. This is a visual/interaction prototype, not yet the complete state-machine replacement described above. The full navigation and loading lifecycle remains subsequent work after the prototype is compiled and inspected.

## Artwork-first menu reconstruction

The previous implementation was still treating the menu as a set of independently rendered labels and buttons. That was the wrong composition model for the approved reference. The main menu is now a single authored scene: castle, banners, torchlight, single English-language flag, wordmark, framed menu plaque, all eight button faces and labels, Settings highlight, adventurer, quotation, treasure props, and copyright/version plaques are part of the scene artwork.

The game code now places eight invisible `WindowImage` hitboxes over those painted buttons. The original button state variables and action routes remain in `WMAIN.SRC`; the visible button art is no longer drawn a second time by `KenzornButtonImage`. The save browser continues to use the shared visible button renderer.

The workflow uploads the rendered `KMENU.JPG` as a separate `Kenzorn-Menu-Preview` artifact so the image can be inspected before treating the installer as visually accepted. This preview step is separate from the Windows build and does not claim a live Windows runtime test.
