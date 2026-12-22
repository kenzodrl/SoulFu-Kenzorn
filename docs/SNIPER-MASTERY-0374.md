# v0.37.4 candidate: Sniper specialization

Base: f73b5656dafbfddc6eb331d128bbe29e9f4c7dce (v0.37.3 validated). Work is isolated from the candidate currently under manual review and main.

- INT 30: raw comparison remains 7–9. INT 50: 11–13; heavy armor bonus is separate. No changes to Gonne, Bazooka, ammo reserves/cost, classes, economy, or other combat rules.
- Increased target acquisition and firing cadence scale with mastery; extra damage against heavy ordinary armor, respecting immunity.
- Retain all Windows gameplay, high-item IDs, character creation and menus tests. Run 60 additional matched endgame encounters, five seeds per six layouts, both Sniper and Sniper + Guardian. Record HP removed, wins, survival, damage, ammunition and target movement.
- Manual approval before integration with main. Results pending.

Initial Windows diagnostic ran 60 encounters: Sniper 15/30 wins, 22/30 survival, 71.4% median net twin-dragon HP removed; Guardian 17/30, 24/30 alive, 97.9% median, two wins. Real damage/armor/immune/Bazooka checks passed. Inventory preview failed because displayed 7–9 at INT50; make preview use bounded raw INT/class, using the same mastery arithmetic, while retaining real damage. Following isolated preview correction, skip unrelated dedicated navigation job; final merged candidate will run all suites. 

Second preview run identified actual compiler defect: in WSTATUS.RUN RangedLow, `return 7+lo` compiled to PUSH 7; RETURNINT; PUSH lo; ADD, leaving arithmetic unreachable. The source was present in the exact downloaded Windows package. Compiling all extracted scripts locally with pinned SSC and disassembling with pinned SBCA confirmed `lo = lo+7` then `return lo` emits ADD, store, then RETURNINT in order. The corrected preview is included in v0.37.6 integration candidate; verify Windows merchant behavior before main. The Sniper's actual combat behavior is unchanged from the 60-trial benchmark.
