# Kenzorn Main Menu Rebuild 2.0

## Visual target
Use the approved four-panel reference supplied on 2026-12-18. The in-game main menu must retain native game controls and text while adopting the torchlit stone arch, red-and-gold banners, sunset castle vista, Kenzorn wordmark, compact framed menu, character and quote balloon.

## Implementation
- Work on `feature/kenzorn-menu-rebuild-2`; do not modify `main`.
- Preserve the community SoulFu base and gameplay patches from Lotes 3, 4 and 5.
- Pixelate the 16:9 menu viewport from the detailed scene artwork using nearest-neighbor scaling and a restrained palette.
- Integrate the Kenzorn wordmark into the menu scene so it has no opaque JPEG background rectangle.
- Keep all eight original menu actions wired to their original action handlers.
- Use the engine's native string renderer for menu labels to avoid opaque glyph-atlas cell backgrounds.
- Place the menu and logo as a right-of-center composition, leaving the original character and quote balloon on the right.

## Acceptance checks
1. Workflow applies all patches cleanly.
2. All 13 conditional button call sites are repositioned without changing action state variables or handlers.
3. Script compiler completes without errors.
4. Windows x64 portable package is assembled.
5. Runtime inspection confirms the visual layout, button hit areas, character/quote layering, and all menu actions.
