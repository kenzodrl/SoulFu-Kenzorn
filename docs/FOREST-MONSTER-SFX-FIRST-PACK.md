# Forest: first supplied monster sound pack

Base: `546be27710b238b8e9a27af526cc55a66227db8c`. This preview contains only four
user-provided sound effects and three additive native SSC event hooks. It does
not include a distributable build, alter main or the Rust port, replace existing
music, or introduce dialogue or synthesized audio.

## Source and conversion

Kenzo supplied the original 44,100 Hz mono PCM16 files separately from this
repository. The engine decodes Ogg Vorbis into mono RAW at 22,050 Hz
(`source/dcodeogg.c`), and plays at pitch 256 through `source/sound.c`.
The only conversion was mono 22,050 Hz resampling + high-quality Vorbis
compression (ffmpeg `-ar 22050 -ac 1 -c:a libvorbis -q:a 7 -map_metadata -1`).
No normalization, trimming, looping, added ambience or altered pitch. The
8-character names fit the SDF resource index. Original WAVs remain unchanged.

| Source | Duration | Asset / decoded RAW | WAV SHA-256 | OGG SHA-256 |
|---|---:|---|---|---|
| sapo_coaxar.wav | 0.65 s | FROGCROK | 2e090cd903a42406edeec5bd58e66ba54fe0866294fd7f7a7315cef558b21197 | 67f2e2a4f0bb0462f72b66666274affdab14dcc59bdbd044f9c8a9f345ca80f9 |
| sapo_cuspe_acido.wav | 0.55 s | FROGSPIT | 4dbad0bf1e35b21079690aa3024b82d7946c70d57e91a3283237c96a31f3a8d4 | 3a839388487ad29e020d16215b9d8382882c849ae1cee2f1b31cd149cc4b50a6 |
| sapo_respingo_veneno.wav | 1.05 s | FROGSPLH | e02f724f6354b0d627e45e32f6152538336b999e2b77a6d5702ba2f414489ecd | 910081118763a292739de57b40c09d961c6827f5bb4f784ca545ef2a90dedc13 |
| golem_stone_ground_slam.wav | 1.80 s | GOLSTOMP | 7d9d3144e9e2f12c5c15a57ef73f66eafb82ccad36ae213b3c8a6d475c21bc0f | eb44e59264be3a1605b967e20e77f26d826303321c387c053b698d4d01ed33f8 |

## The exact native events

- **FROGCROK**: `CJGFROG.StartSpit`, successful entry into ACTION_MAGIC only.
  Existing 90-native-tick cooldown is the debounce; no idle sound spam.
  Pitch 256, volume 160.
- **FROGSPIT**: `CJGFROG.FrameEvent`, only after its approved animation event
  consumes eqcol23 and successfully spawns one PJGFSPIT. No launch cue for an
  interrupted/dead frog or failed spawn. Pitch 256, volume 205.
- **FROGSPLH**: `PJGFSPIT.Event` at the particle's collision position, after
  misc7 consumed latch and before damage. A valid character or physical
  environment contact only; ignored allies, deflection, or air-expiry do not
  create this cue. The original visual burst is unchanged. Pitch 256,
  volume 215.
- **GOLSTOMP**: `CJROOTAI.Strike(ROOT_STOMP)` at the third attack's real
  animation contact (frame 437), outside the per-target loop. It plays once
  on ground contact even when a hero dodges; no cue on interrupted/death
  windup. This is the boss's foot stomp, not the ordinary golem punch,
  two-fist slam, or sweep. Pitch 256, volume 230.

Use the native positional `PlaySound` path, camera attenuation and master
SFX settings. No new world state, random calls, AI timers, attacks, animation
frames, hit areas, damage, XP, inventory, saves, quest or campaign behavior.
The selected input source remains reproducible by SHA-256. Peak levels were
checked before/after conversion; subjective fidelity and in-game listening
are not asserted by a dummy SDL device.

## Port to Rust later

Retain the raw asset names or map them to the same exact OGG payloads; decode
mono at normal pitch and use the existing local distance/pan and SFX master
volume. Preserve the attack/particle's existing once-only latches and the
stomp contact, not per-player callbacks. A queued sound is a local cosmetic
event and never advances attack state, damage, physics, or save data.
