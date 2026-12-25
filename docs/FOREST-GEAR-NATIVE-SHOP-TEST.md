# Forest regional gear: isolated native shop test
Based on 62d0fb4c9774e2f34dd98223ffac37d6a6a1ee95. This isolated testing branch only implements new items and the Forest city stock, as requested for future testing. It does not publish a playable package, merge main/Rust, change loot tables, campaigns, rewards, existing item stats or drop progression.

The existing 4096-entry registry already supports 16-bit IDs, with high bytes in native bag/equipment, window shop slots, particles and KZS3 save serialization. New IDs are reserved, non-overlapping with original production registrations and diagnostic QA IDs; no IDs are renumbered. Family joins are count 1; aligned variants have no registered alternatives and the engine safely refuses variant remapping. These are baseline native plain items, not enchantable until a specific regional variant set is designed.

| ID | Item | Test price | Actual native family |
|---:|---|---:|---|
| 1536 | HELM | 150 | HELM_2 |
| 1540 | BODY | 150 | BODY_2 |
| 1544 | LEGS | 150 | LEGS_2 |
| 1548 | SHIELD | 75 | SHIELD |
| 1552 | FANG | 35 | DAGGER |
| 1560 | SWORD | 125 | SHORT_SWORD |
| 1568 | AXE | 110 | HATCHET |
| 1576 | MACE | 145 | MACE |
| 1584 | SPEAR | 250 | SPEAR |
| 1588 | BOW | 125 | BOW |
| 1592 | HATCHET | 225 | THROW_AXE |
| 352 | THORN | 100 | SPELL_MISSILE |
| 353 | BRIAR | 100 | SPELL_ENTANGLE |
| 354 | SEED | 110 | SPELL_POISON_CLOUD |

Stock uses existing six-slot WSTATUS and native purchase / restock / ownership logic. In the Forest city only: Supplies unchanged; Archery includes Bow, ten arrows and four regional weapons; Armor three native leather pieces + three forest pieces; Sanctuary three early native spells + three regional spells. Jaguar Fang and Guardian Shield remain boss-exclusive design rewards, never for sale; Copperroot Axe and Knotted Stone Mace are planned common chest loot, absent from shops. These four items are registered and accessible only in private diagnostics for now; actual loot allocation remains intentionally deferred.

Melee uses the original STR/10 damage bonus with DEX requirements for the sword/dagger and native backstab behavior. Vinebow uses DEX/10, native bow poses, quiver consumption and normal projectile. Glassleaf Spear and Splitseed Hatchet use native press/hold, recall and same held model in flight. The actual forest spells are new native scripts (INT 20, 2 mana, no held orb). Armor uses actual native player meshes and defense ratings. The approved resource blobs are unchanged.

Prices are provisional, derived within or below neighboring legacy tier prices, and are not final balance. Full campaign-wide progression balancing, chest rewards/distribution, enchantments and Rust port integration remain pending. See FOREST-GEAR-DESIGN.md for the approved design proposal; its gameplay-deferred statement refers to the original art-only snapshot, not this isolated test branch.
