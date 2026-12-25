# Forest gear — visual design approved; gameplay deferred

**Status:** Final approved visual art (Kenzo, 25 December 2026). Gameplay figures,
drop allocation, shops, requirements and prices below are provisional design
notes, **not** implemented and not final balance. The Forest campaign design is
closed for now; reassess all areas together after the remaining biomes.
No main/Rust merge, game packaging, production item registration, save-format
changes or combat behavior is authorized by this document.

## Approved visual assets

The three final armour inventory icons supplied in `Armadura-Perspectiva(1).zip`
replace only `datadir/=FG00.PCX`, `datadir/=FG01.PCX`, and `datadir/=FG02.PCX`.
They are the actual submitted and approved bytes, not a reconstruction.
All approved DDD meshes, armour materials, existing weapon and spell icons,
Guardian Shield, and the native Vinebow hand/drawn-pose correction remain
byte-identical to parent `b739a517be59b53eece3bcd1f589a8501c97a2ea`
(which includes the Vinebow correction at `19fb1dbcbc9f498ec07d8140086f684947354588`).
The external Astra 6.3 revision indicated source `3a79c4f`; only the three
supplied PCXs are imported, not its entire branch.

All images in the new PCXs are 64×64 native indexed sprites with the original
green/gold armour card and magenta RGB transparency key. The approved source
archive also contains the character/item comparison and native WSTATUS image,
already reviewed by Kenzo. Do not alter the final visual revision unless he
explicitly reopens it.

| Icon | Art | Bytes | ZIP CRC-32 | SHA-256 |
|---|---|---:|---|---|
| `=FG00.PCX` | Canopy Helm | 4695 | `7e213ac3` | `33eb99d09cb521e0ef3b62674014cf59fd22334b9ecfee5c40c35b90d02b3a99` |
| `=FG01.PCX` | Barkscale Cuirass | 4725 | `f5a2e033` | `cf405fcc9fcbb5b188f2f4ac6f642e758d60363466704695051d1919de788db9` |
| `=FG02.PCX` | Trailguard Greaves | 4764 | `134effbd` | `d4dd2472aa63af3bf4568ecc2a37819db462020b5cb4efd4511c6b8ab51a36f7` |

Source ZIP SHA-256:
`d9f0312c8ecf9243c0611876ee33875c6aeba3bb2d07ed7b10dee440ec9862bc`.
Keep original source provenance; visual approvals do not imply gameplay
implementation.

## Provisional campaign/drop progression

Add a regional **T2 Forest tier**, exclusive to Forest, between Sewers (T1) and
Caves (formerly T2, now progression T3). Old T2–T6 shift by one *logical tier*.
This gives seven tiers, not counting future additions; three additional
planned biomes could eventually bring the total to ten. None of the existing
item IDs, requirements, inventory semantics or saved data should be renumbered.
Use a Forest-specific regional drop pool; do not put Forest-specific items
into a global pool that would make them drop in unrelated maps. Existing
items retain native behavior. Final migration and balance should be coordinated
with the Rust port and the complete campaign plan to avoid duplicating work.

## Provisional weapons and armour balance

Values are **starting suggestions**, not verified gameplay. Damage ranges are
unscaled base values using the related native family damage conventions.
Use native STR/10 or DEX/10 scaling per relevant item family and class.
Keep reach/cadence improvements conservative; compare against original
families and evaluate solo and cooperative play before finalizing.

| Item | Requirement | Base damage / use |
|---|---:|---|
| Jaguar Fang | DEX 10 | 1–2 cut; boss-only reward |
| Leafsteel Sword | DEX 12 | 2–3 cut |
| Copperroot Axe | STR 12 | 1–2 cut |
| Knotted Stone Mace | STR 15 | 1–3 impact |
| Glassleaf Spear | STR 15 | 1–3 melee; 1 thrown |
| Vinebow | DEX 15 | 1–4 cut; native bow ammunition/animation behavior |
| Splitseed Hatchet | STR 15 | 1 thrown |

Armour reference: native Chain family (original T3). Each of Canopy Helm,
Barkscale Cuirass and Trailguard Greaves proposes STR 15, defense cut 2,
acid 1, all other channels 0. Guardian Shield proposes STR 10 and defense
cut 1, impact 1, acid 1; other channels 0. These suggestions must be tested
against actual class progression, existing gear, damage channel semantics,
and cumulative per-piece reduction. Avoid making a Forest drop obsolete
immediately or overpowering the later areas. Do not implement stat changes
in this visual branch.

## Provisional spell effects

Only inventory icons and visual prototypes have been designed. The orbs are
inventory representations, not physical held objects. Use appropriate
native cast and effects; these are not registered spells. Initial proposal:
INT 20 and 2 mana each, modest INT scaling, subject to playtesting.

| Spell | Proposed effect |
|---|---|
| Thorn Volley | Three outward thorns, 1–2 cut per thorn; cap two contacts per enemy per cast. |
| Briar Ring | Radius 3 around caster; 1–2 damage and brief root against common mobs. Bosses immune to root. |
| Seed Burst | Delay about 0.7 seconds, radius 2, 2–3 acid damage. |

Do not accidentally grant legacy Wizard orbs to Priest or Druid through this
work; class permissions and new IDs are a separate future gameplay decision.

## Provisional regional common loot allocation

Target 32 ordinary regional item slots. This is a design allocation, not the
number guaranteed per run, nor a global RANDITEM table replacement.

| Group | Quantities | Total |
|---|---|---:|
| Armor | 3 each Canopy Helm, Barkscale Cuirass, Trailguard Greaves | 9 |
| Weapons | 2 each Leafsteel Sword, Copperroot Axe, Knotted Stone Mace, Glassleaf Spear, Vinebow, Splitseed Hatchet | 12 |
| Spells | 1 each Thorn Volley, Briar Ring, Seed Burst | 3 |
| Supplies | 2 quiver, 2 Heal, 2 Mana, 1 Meat, 1 Fish | 8 |
| **Total** | | **32** |

Special chests occur **only in boss rooms**. Jaguar's three special chests:
one guarantees Jaguar Fang for the group and the other two draw from the
regional weapon/armour/spell pool. Guardian's three special chests: one
guarantees Guardian Shield for the group and two draw from the regional pool.
Never duplicate the same guaranteed reward in one encounter. Neither boss
exclusive should enter the common loot allocation or a shop. Confirm fairness
and multiplayer reward handling during the final balance stage.

## Provisional Forest-exclusive shop stock

Inventory capacity, UI and the eventual 16-bit item registry must support
the planned six-slot stock natively; do not overwrite existing IDs to force
this today. Existing item availability in other towns remains unchanged,
and no new Forest-specific items should appear in the other towns.

| Shop | Proposed stock |
|---|---|
| Supplies | Existing six entries preserved: Heal, Mana, Fish, Tripe, Gold Bar, One Up |
| Archery | Bow, 10 arrows, Leafsteel Sword, Vinebow, Glassleaf Spear, Splitseed Hatchet |
| Armor | Existing three leather armour pieces, plus the three Forest armour pieces |
| Sanctuary | Magic Missile, Poison Cloud, Entangle, Thorn Volley, Briar Ring, Seed Burst |

Prices are undecided; a later balance pass may interpolate between existing
adjacent tiers, with boss drops remaining special and unavailable for purchase.
Confirm store-slot support and all class/requirements behavior before adding
new registered items in the migrated game.

## Separate Forest work

The approved Forest exploration graph is tracked on
`preview/jungle-exploration-graph` at `092935269a3750fb187479fd82dd952a6bb17e95`.
The independent native audio work remains separate:
`preview/jungle-exploration-audio-consolidated` at
`85cfe4e06c72a37905381d6f05f9fccdff7423cd`, with the separate four-track
native music work `preview/jungle-native-music-four-tracks` at
`d35606ff7e78407c066b94635a32d31380b00245` (heads recorded at consolidation;
do not assume subsequent work is part of this branch).
There has been no merge of audio or any other work into this visual snapshot.

Validation at consolidation: verify the supplied ZIP and each PCX checksum,
CRC-32, native dimensions/mode and displayed frame; compare the datadir diff
against parent and confirm exactly the three approved sprite files differ.
The previous native WSTATUS and approved submitted imagery are evidence of
the design; this archive-only step intentionally performs no gameplay or
packaging validation. Final gameplay tests belong after the other biomes
and Rust integration decisions.
