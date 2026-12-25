# Forest: second supplied boss sound pack

Base: `22c0d0ba627e01c59003dcff52132657b75cd02a` (first monster pack).
This preview integrates eight separate WAV effects supplied by Kenzo. The
previous frog and Guardian foot-stomp effects are preserved. No generated or
fetched replacement audio, music changes, altered combat, asset redraw, map,
quest, animation, XP, damage, save schema, or distributable build.

## Source and conversion

Source files were 44,100 Hz, mono PCM16, peak -0.8 dB. For the native 22,050 Hz
mono RAW decoder in `source/dcodeogg.c`, resample and encode Ogg Vorbis.
An initial lossless-to-Vorbis conversion showed reconstructed peaks above
full scale on three clips (Vorbis overshoot), so apply the **same -2 dB gain**
to the eight copies before encoding. Original WAV bytes remain untouched.
Use `ffmpeg -i input.wav -af volume=-2dB -ar 22050 -ac 1 -c:a libvorbis -q:a 7 -map_metadata -1 output.OGG`.
The source timing/sample count is unchanged. No trim, fades, loops, pitch,
synthetic tracks or ambience. Check all decoded float peaks before import
and native signed PCM peaks in QA; normal pitch 256.

| Supplied filename | Length (s) | Resource | WAV SHA-256 | OGG SHA-256 |
|---|---:|---|---|---|
| jaguar_rugido.wav | 1.75 | JAGROAR | 29b2646355581c565a5a51db3079abdd1925fc57f8bbc25ffb690ba25a042d9d | 86303e0d5f86056c274aa11186bcb319898d2de6d67d9aa78e834bac2063050b |
| jaguar_mordida.wav | 0.55 | JAGBITE | 84250cd3eb44ee7a943968b8e1cc75c42856562f0efb6da2476b0bb9db529fd2 | e767320c6cded2228fe09c23a7aac9ae36a6ae980fc4984a7bc8876633632d85 |
| jaguar_salto_aterrissagem.wav | 1.10 | JAGLEAP | 0a3b20a7602352f99a694976d417b4a2fa8c049b2df239b5a2c85c460a58e27d | f8728fbb576f0110464a6585ea68d6433bb48e5dbdead5216538a776228fa605 |
| jaguar_derrota.wav | 1.80 | JAGDEATH | 113e8ce4bf51ed368ff8d1c13d495b5af781f049b55b5734be63233287f23d9f | 748a9190121541faecc5d6f1b226961016d7669ae9678dd87e8f16bcb1c5cdbb |
| guardiao_despertar.wav | 1.85 | GOLWAKE | 2c9a1e44300fc1c0e36e365ffe3c24c06f0fb5ddb10ad21290578f8023c2c0db | 5d15177d9c8e08a1afe608e36e7687f6e03268fbb805d6037d2b8f9a683903ac |
| guardiao_soco.wav | 0.75 | GOLSLAM | a3950a57fbb022bbcea373999f3a0f4b8e300a28d5f2504a1e57e45651b72e82 | 0b79cd54debdffbed0dc9f9d41701f7ad85b47c5ad38f136256c8a51d96876e4 |
| guardiao_varrida.wav | 0.95 | GOLSWEEP | 68a0fc79976793bb32b63425c778a2363a7dac7d22dd13370810db567ed39c25 | 17b9d04f402ccf6b3c62ce96d26d299c9664852612429a426b89a1acf8e7ce68 |
| guardiao_desmoronamento.wav | 1.95 | GOLCRUMB | 3b7a48e436f21a91846467280439ac5965fcae6a84e35322fa69e8d0b4d5ccdf | fd07297c8d2c633b0ab4709df220c39335e3fa59ab5f474e962c2fd7baa5d892 |

## Native synchronization (PlaySound pitch 256)

| Effect | Trigger | Volume |
|---|---|---:|
| JAGROAR | CJAGGAT.Refresh, only after a successful reveal/spawn and intro state assignment. Gate consumes its own existing latch before spawning. Source is the native gate near the triggering heroes. | 120 |
| JAGBITE | CSOVJAG.Refresh, the consumed JAG_BITE attack at closing jaw, around model frame 315. One call before the geometry/one-target damage test, even if evaded. | 225 |
| JAGLEAP | CSOVJAG.Refresh, actual ON_GROUND landing in theatrical or combat leap. One call after the state transition (intro=8, combat=4). No sound at timeout in air, no per-hero sound, no duplicate at animation start. | 235 |
| JAGDEATH | CSOVJAG.Event, native lethal EVENT_DAMAGED/KO start after BossDefeatStart. Its existing boss defeat guard blocks later calls. | 170 |
| GOLWAKE | CJALTAR.TryAwaken, only after authenticated third-core ritual success (native SYS_FORESTCORE write). Sound begins at the awakening trigger/altar as the guardian assembles; already awakened state cannot call it again on room re-entry. | 195 |
| GOLSLAM | CJROOTAI.Strike(1), frame 116 contact on two-fist slam. Native charge consumed before any nested target damage; audio is outside the loop. | 235 |
| GOLSWEEP | CJROOTAI.Strike(2), frame 168 sweep contact. Same latch. | 205 |
| GOLCRUMB | CJROOTBS.Collapse, native lethal KO disassembly start after charge=9, not at terminal reward frame. | 210 |

The supplied earlier GOLSTOMP remains on frame 437, unchanged. The roar
and defeat/wake/sweep/crumble gains are deliberately below full volume to
match their comparatively high average level. Native distance/pan and user's
SFX volume remain active. No new persistent or actor state or extra RNG
calls; the first pack and previous music files/scripts remain byte-exact.
These are technical level checks, not subjective listening.

## Persistence and Rust migration

Each cue is attached to a pre-existing accepted/consumed gameplay transition;
it must not alter AI or advance the quest. The native Jaguar may re-arm
a genuinely new (undefeated) encounter after deliberate retreat; that new
reveal should roar again. Loading the same live encounter must not duplicate
an already-consumed reveal. A terminal defeat never respawns a boss or plays
another death sound. The awakened Guardian remains awake across save/load
and CDOOR re-entry, so re-spawn into the existing active state does not replay
the ritual. Keep the existing quest and gate latches when porting, and post
a single cosmetic SFX event per consumed transition, not per player/target.
Do not serialize audio playback itself.

Native QA instruments the actual PlaySound opcode only in a private
CI renderer, decodes all 12 original supplied resources, tests party
sizes of 1, 2 and 4, misses/interruption, existing damage and terminal rewards,
and save/load/re-entry. The headless SDL dummy device is not claimed as
speaker playback/listening.
