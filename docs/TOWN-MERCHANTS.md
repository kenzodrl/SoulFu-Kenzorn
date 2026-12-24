# Town merchant refinement
- Four shop markers moved from the roadside/NPC positions to the visible actual door approaches; both inn service points now align with the public side of their signs.
- Town-only ground-level proximity checks replace the elevated shop/roof collision triggers; all other campaign shops retain the original behavior, stock, prices and save format.
- Weapon and armor greetings use existing lower-register voices; general store and magic greetings use their existing higher-register voices and female native heads/hair. Tavern service signs use the native non-verbal button feedback rather than implying a speaker.
- The blacksmith stands beside the existing anvil and strikes it with the hammer; impact sparks and a quiet existing block sound are decorative only. General merchant walks to the stock crate and reaches for items. Magic merchant holds a native-rig open book and studies it. Armor merchant inspects a shield by the displays.
- All eight earlier residents are preserved; a distinct ninth resident serves armor. Existing object indices are preserved; the armorer is appended. The architecture and map geometry are unchanged.
- Real shop tests use the actual markers; routine tests inspect the actual NPC action/state. No full unrelated Windows regression for this preview.
