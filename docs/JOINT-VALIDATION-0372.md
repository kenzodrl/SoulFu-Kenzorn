# Joint validation 0.37.2
Based on the verified v0.37.1 integration (b16fd77a61a91976aabcdde6581b7190f0092a12). Manual feedback: proximity opened shop without controller focus; navigation hints needed native framing and better text readability.
- Shop contact stocks inventory and leaves panel closed, regardless of legacy mouse-shop preference. The pad's mapped Menu (Start by default) opens/closes the nearby shop; the legacy Items command remains an explicit keyboard/pad alternative. Away from shops Start still pauses. Existing mouse click interaction remains.
- Per-player routing preserves independent co-op controls, recruitment and regular menus.
- All control hints now use native SoulFu border textures, white native ASCII glyphs with shadow, larger type where space permits, and wrap for multiplayer.
- New checks: no auto-open even with legacy mouse flag, direct Start then purchase, repeat Start toggles, independent shops then pause away; full existing navigation and integrated gameplay regression.
Main and original PR branches unchanged until manual validation.
