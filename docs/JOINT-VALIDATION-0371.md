# Joint validation v0.37.1

Temporary candidate for Kenzo's combined manual test. No changes to main or source PR branches.

- PR #12 validated v0.36.8: 5ac2bb8f68588426f3c67a6fa8b50c56499cd48b, Windows run 51143872147, 113 integrated evidence checks, 150 moving Druid combat samples, direct-form and control tests; 108 mobility measurements in separate diagnostics.
- PR #13 candidate v0.37.0: 7bbb3cebca8c409de91767ddde273017bb6986ee, tested gameplay commit ba176eb, Windows run 51141467583, 29 navigation scripts and legacy regression passed.
- Common base 9a91cb0e0ee0ccb8a002f9e513f1fd5fa399a13c.
- Combine both trees. Run throw feedback, Priest/Elf targeting, then menu navigation. Exact native counts: 1990 pre-menu files and 276 script pairs. Merge QA changes in probe.h (held Wildshape controls and legal initial HP ceiling, plus nav test runner). No Sniper tuning or future forms in this candidate.
- Joint QA: compile, integrity/startup; moving encounters; high item IDs; Druid creation/save/reload and five actual landings; integrated regression; all 29 menu navigation scripts. Verify no stale throw, cast, attack or menu input on close; test with keyboard, mouse and controllers including two/four players.
- Manual: backup .soulfu, use actual controllers, follow docs/MENU-INVENTORY-QA.md, test spear/axe trajectory and charge, Priest/Elf targeting, Druid transformation wheel and all mobility/attacks. Merge only after Kenzo approves.
