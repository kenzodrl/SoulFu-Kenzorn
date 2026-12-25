# Forest content — final isolated design snapshot

Design closure only. The approved Forest area (rooms, terrain, city, exploration
graph, quests, bosses, existing monster logic and native audio) and the final
visually approved Forest inventory tier are archived together. This commit is
not a playable release, has no new production equipment registration, loot
changes, shop changes, combat balancing, save migration, or main/Rust merge.
The weapon and spell proposals in [FOREST-GEAR-DESIGN.md](FOREST-GEAR-DESIGN.md)
are deferred until the campaign-wide balancing stage.

## Exact ancestry and sources

- Direct parent: `aafd1bf426e213739d3cb170f0f09f13285da3b8` — final native Forest SFX branch
  `preview/jungle-native-sfx-complete`; successful focused CI 51803533264,
  artifact 17856280012, SHA-256
  `27259230cc86ef47269a22cb445079b7b94f08fc4428fbbacc2098e6babb198d`.
- Approved Forest graph ancestor: `092935269a3750fb187479fd82dd952a6bb17e95`.
- Exact transplanted final visual-only gear source:
  `2b1ceda50be31f09128c87e9533214528e9e8f1b` (`preview/forest-gear-design-approved`).
  Only the source tree's approved 44 art blobs are copied. No production
  code, visual CI workflow, external Astra branch, scripts, or other content
  was merged.
- All 40 supplied effects and four supplied Forest musical tracks,
  and all files present in the audio parent, are preserved by identity.
  Earlier audio notes are retained, not reimplemented. See
  [FOREST-COMMON-MONSTER-SFX.md](FOREST-COMMON-MONSTER-SFX.md) and
  [FOREST-NATIVE-MUSIC.md](FOREST-NATIVE-MUSIC.md).

## Native visual resource manifest

13 equipment model DDD files (five armour components and eight weapon/shield
models), 13 model-local PCX textures, 14 inventory icon PCXs (three armour,
eight weapons/shield, three spell orbs), and four preview particle sprite
PCXs. Spell inventory orbs have **no physical held models**. The VFX assets are
not registered as combat actions; `qa/forest-gear/magic-fixture.h` and
`qa/forest-gear/render-magic.py` are archived, inactive visual-only test
references, not loaded into the production engine. Additional art tooling and
historical drafts remain in the referenced source branch.

| Native resource | Exact Git blob SHA-1 from approved art source |
|---|---|
| `datadir/=FBRIAR.PCX` | `bce2f3b5d8493e2bfb5140d77fcacf715077ae60` |
| `datadir/=FFLEAF.PCX` | `f867d3256ac22b7e74859a8188680a240d831b2a` |
| `datadir/=FG00.PCX` | `225a5982b94876d8c02a49b35bb87e8b277f889c` |
| `datadir/=FG01.PCX` | `6b87c291b2ed5c5e710c76b4f405df27aba72f63` |
| `datadir/=FG02.PCX` | `10466f5d6071afcf8822debbf30746822fb821a4` |
| `datadir/=FG03.PCX` | `e2dab0d5daa1569b2e643847826487ae447e4d09` |
| `datadir/=FG04.PCX` | `2dd134d9df8fe7ced844294a7799fef96736e360` |
| `datadir/=FG05.PCX` | `c4fed8f147d105d5ca59b707158437f18287792c` |
| `datadir/=FG06.PCX` | `8ad25da166286c61231580679a7ba8ebeb056e11` |
| `datadir/=FG07.PCX` | `1917ae8d6998263614ed0de38511db0819779589` |
| `datadir/=FG08.PCX` | `e3317dee7b8721e5d546d618108ed9321a27025a` |
| `datadir/=FG09.PCX` | `fad251966e258867a3e968efd80a50ab510f1fcf` |
| `datadir/=FG10.PCX` | `9299b49aa851b933376074375d0d0cb1cd36e5a9` |
| `datadir/=FG11.PCX` | `2ffad25ca8fe6dd1ddb880ff689dbbee1a97df4c` |
| `datadir/=FG12.PCX` | `a293f9a5b5f7698495ca1fe46715dbc27fa7802b` |
| `datadir/=FG13.PCX` | `63eeb484cde94caa115ea229917e064ea92e87e6` |
| `datadir/=FSEED.PCX` | `1282e9ff2eb1f725ac2c0a51434c4b1d6c326be3` |
| `datadir/=FSPINE.PCX` | `5bc3cd926056ae8686eddf16945e3d894de62087` |
| `datadir/FHARMS.DDD` | `781290cb86efb42e41e075b5fb5fa7e102aed837` |
| `datadir/FHARMS.PCX` | `297ce4a6152f8939ccc754efc9779cd0a325dc3d` |
| `datadir/FHAXE.DDD` | `33c35efd3a19ff7a6bfa8a3775de6f579a8d5d6d` |
| `datadir/FHAXE.PCX` | `c049d6f4976a38cf4630e0112e2d31cfeee9dd40` |
| `datadir/FHBODY.DDD` | `2da653cbd3804f7724255fea1b618f7ae4dd1a8c` |
| `datadir/FHBODY.PCX` | `fd02c3fc5a2a5c5e457d041d47592f847a065cc2` |
| `datadir/FHBOW.DDD` | `95930d89dabbcf4f5df7ba1c74a2f8adf52abec3` |
| `datadir/FHBOW.PCX` | `9e8ab6ec526b95e85509c9a78aedd063fb2313d9` |
| `datadir/FHDAGR.DDD` | `22c4a7c06873b905704a17416dd72eba8ceb2025` |
| `datadir/FHDAGR.PCX` | `912c727d4f17250034cd2cd29122c6ad99f31002` |
| `datadir/FHFEET.DDD` | `9939b21f1d73045ce166ec787c30f051d7355566` |
| `datadir/FHFEET.PCX` | `297ce4a6152f8939ccc754efc9779cd0a325dc3d` |
| `datadir/FHHATCH.DDD` | `d6aed2369f86b203168281a693b0d6328f4274f4` |
| `datadir/FHHATCH.PCX` | `2e724ab4ca8dbaea528a1e292942abd32a6acadc` |
| `datadir/FHHELM.DDD` | `90e27099019d58170f4c16d552e677d524b8c3fa` |
| `datadir/FHHELM.PCX` | `48995fc04326de4b58e515bae6e1008909c9d20f` |
| `datadir/FHLEGS.DDD` | `7e29341be9958596316eccd53d5aeeddab5642ea` |
| `datadir/FHLEGS.PCX` | `297ce4a6152f8939ccc754efc9779cd0a325dc3d` |
| `datadir/FHMACE.DDD` | `9b14b37783da49c31d0260cc94e5c5ea9e378e00` |
| `datadir/FHMACE.PCX` | `59c2bc7cf12e96be0030d729c30f277ad1f9436b` |
| `datadir/FHSHLD.DDD` | `cff75d9fbdad51d2d4abc104aa4b69884ca8a16e` |
| `datadir/FHSHLD.PCX` | `548be9668b82b6dbc54b68a2f48e4a545073eae2` |
| `datadir/FHSPEAR.DDD` | `f8dd2a4c0ad5c467b427f98258e74fdec02a71da` |
| `datadir/FHSPEAR.PCX` | `375318dbc0b202043d00f946d8b5b2e52de67b61` |
| `datadir/FHSWORD.DDD` | `75e6f033f0dd2fa6428b5f9bc57ca8cc383e6e40` |
| `datadir/FHSWORD.PCX` | `de7cd0c6a28b264a40cc1e9a4a73dd242695c4ad` |

## Audio resource manifest (unchanged)

All of these existed in the direct parent and are retained exactly.

| Native OGG | Git blob SHA-1 from green audio parent |
|---|---|
| `CNTATK.OGG` | `4db6ed9e14618431a628362c09bd7583f7c0b5ae` |
| `CNTDEAD.OGG` | `65cbabdfa609fe0a73674092b4461c54abd7477e` |
| `CNTHURT.OGG` | `887c1c02ae6d0ec15525377761e762396ac587ef` |
| `CNTWALK.OGG` | `7a59a3f78cbe1ee51f5bde4d230a7b677cceeae8` |
| `DRGDASH.OGG` | `fd29f7eee23a456b7156606b515d6e6424dc8d7d` |
| `DRGDEAD.OGG` | `f0bac106a60888289a10de5a690fa33493e3d0ac` |
| `DRGFLY.OGG` | `088f32c964a0d1cc1ab6ea295e1d471d33199d3d` |
| `DRGHURT.OGG` | `01ab5e68e0c994da816d8b5febb3be23d68ebc89` |
| `ELFRUINS.OGG` | `15f768b5f6f60020f0525b2fda42889b38db634c` |
| `FREXPLOR.OGG` | `8e4d83962a08dcaa9a54183adbf0408dda042ed5` |
| `FROGCROK.OGG` | `3f18312c23e7c199bf17faf0be7eddc9fd253217` |
| `FROGSPIT.OGG` | `fd9d67185e99c6ad1c688e434ab6055468e79d24` |
| `FROGSPLH.OGG` | `ecf0f4a600f5dc1089c4c8e8b403c24dea2e2806` |
| `GLMATK.OGG` | `7526eb3a15087db971b5946d03b73873fe6bcc38` |
| `GLMDEAD.OGG` | `c718068156bb738f5c6acbbb1e5dacee3b4d5789` |
| `GLMHURT.OGG` | `bf651bb1e221f887a3ee1a48d34f9f5fd9679575` |
| `GLMSTEP.OGG` | `2d9446b30c211e172eca5a121429519df4b63ce6` |
| `GOLCRUMB.OGG` | `9e357d5fda2de9555e129a233ae46c2967ebec79` |
| `GOLSLAM.OGG` | `a281a40b7fa2fe5200f8f5129085a747bc0794c2` |
| `GOLSTOMP.OGG` | `56621eace0658594d5c1047ca7b24594a4838784` |
| `GOLSWEEP.OGG` | `924fb15d0d53d4cc266582d99e2da547c7c80e07` |
| `GOLWAKE.OGG` | `3c7053035b3f3ea73eed4a750ac2a9bb8875609f` |
| `JAGBITE.OGG` | `7171a20cb741750f4d41282e6545f6b4af3e0c32` |
| `JAGDEATH.OGG` | `6f57744522a81de9d98b92bfe42f97c2ccb8e5bd` |
| `JAGLEAP.OGG` | `727a23508103f8c248c886eeedfadd7dff952172` |
| `JAGMUSIC.OGG` | `f7b9ca2f3e2acba70cb56465821e31538b790dc5` |
| `JAGROAR.OGG` | `070b95b3b89a0210e19846dd30e8eb9e0de6891c` |
| `JGALERT.OGG` | `92cd1b2e9a75b29df03bca48bad49beb10cf6c68` |
| `JGBITE.OGG` | `105a5830b985e2012b881257ae1d3ae5f69897b2` |
| `JGDEAD.OGG` | `c46784fbd548e49c403864a92bf9105568f2114f` |
| `JGHURT.OGG` | `824afc716659c6ceca4c24eeec003a562835b6f7` |
| `MONKALRT.OGG` | `c98fd5d9faab937dbbcf0db80e7e8aac72ad94d7` |
| `MONKATK.OGG` | `eb80a9ff5165445081de2419920ea9642a62dfb5` |
| `MONKDEAD.OGG` | `19900bb6ce256306b1a6098330b526cc8048a7bd` |
| `MONKHURT.OGG` | `6e8b27a0d6be88f79d352fd14f7f3a57d55e1f70` |
| `PLNTBITE.OGG` | `3c197c6bfc833e9ee2dfd23dbd560f1155d23850` |
| `PLNTDEAD.OGG` | `46fcc32a34a358a91ff9ab63f6231f7c937c18d1` |
| `PLNTHURT.OGG` | `263f1aa8a5f670fe6ffde607be229766a83e41ed` |
| `PLNTWARN.OGG` | `e6b29daa1471c61e2b281604f67d2b4e05176210` |
| `ROOTMUS.OGG` | `bbfcdf29113017d1a104a8aece088c9d3e098138` |
| `TATUATK.OGG` | `714eb4fc12d90c2d031040ba10f70f69f36bb1e4` |
| `TATUCURL.OGG` | `95ebe52c5c0eb74adbe9947b31199164c6216cb6` |
| `TATUDEAD.OGG` | `390c180d9499c179d458acce92d197efdd910800` |
| `TATUROLL.OGG` | `c4ce71f39483d51ab914ca98ee7af9a78e9a0f3a` |

## Verification scope

Verify parent ancestry, approved blob identity and a strict append-only tree
diff against the green audio parent. Existing graph/room/quest source,
execution and asset-registry files are not changed by this design archive.
Existing gear icon and pose visuals have prior native renderer/WSTATUS approval;
the new common SFX have prior focused native 1/2/4-player validation. This
consolidation does not repeat full native builds or regression runs, and does
not claim newly implemented equipment gameplay or a complete listening test.
Plan Rust integration and campaign-wide balance after the other biomes.
