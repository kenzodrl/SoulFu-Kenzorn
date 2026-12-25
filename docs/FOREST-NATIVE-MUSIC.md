# Forest — native music, four exact supplied recordings

Base: 85cfe4e06c72a37905381d6f05f9fccdff7423cd (approved native graph + first
and boss sound effects). Kenzo supplied the four original WAV recordings.
None was fetched, synthesized, reconstructed from an existing song, or
replaced. Only the provided audio is used. All four are 90 s, 48 kHz stereo
PCM16 originals, converted with ffmpeg Soxr high-precision resampling to
22,050 Hz stereo and Vorbis q6, with original musical content and duration
unaltered. The game decodes normal OGG to RAW. No transcriptions or MUS note
assembly were made.

| Supplied WAV | Native resource | WAV SHA-256 | OGG SHA-256 |
|---|---|---|---|
| Forest Exploration.wav | FREXPLOR.OGG | 8a029f1cb3fe56c41d03919d507c2c81786b8354911317a0c71a2a2442506d8b | e93e5c584c6b3af7695b3d7b0063d8a9e342d9ad9644d6d8b9bd9df44da12ed9 |
| The Verdant Ruins.wav | ELFRUINS.OGG | c8c9be732203ee1e98588c5e51ce81b70f053eb2bc08ee9b71623f90a4c059f5 | 105953ace89b829d42981764ffb93f43f258911a4bab97c863abbcc1fc51856e |
| Sovereign Jaguar.wav | JAGMUSIC.OGG | aab9269471fe4055610b8348fdd5dfcacc7cf0da041e3f439cf7cc0f738ec168 | 575ef2c2398a84f2f4e9cdbb22f4165ed8885fb9a78c7842305dcbce01b15bf4 |
| Ancient Root Guardian.wav | ROOTMUS.OGG | bcb260524031c2da8d07bf8435ea43c33f9bb55400de2893abac6e94fc3d4319 | 15f4dfb5798a74ce20cc03bef71b754f6c4d79f1e6e049e80a2586c13a0e6c97 |

Output peaks measured -6.9/-5.2/-4.1/-4.8 dBFS. The original sample seam
was close; the codec can introduce discontinuity, so only the last/first
5ms of the provided PCM are overlapped at runtime (90 s payload exact;
subsequent loop period ~89.995 s). On theme changes there is a 20ms
crossfade. These technical checks are not subjective listening.

## Native selection

- Exploration from Sewers and in every ordinary Forest room; same track ID
  preserves the global playhead across room doors, including co-op.
- Only ELFTWN0 uses The Verdant Ruins recording.
- Jaguar's arena initially uses exploration. The successful existing
  reveal gate starts the Jaguar recording. Retreat ends the theme;
  pre-reveal re-entry uses exploration. Terminal defeat changes to
  exploration at the existing persisted gate bit, not lethal damage.
- The Guardian arena uses exploration before awakening. The original
  authenticated third altar starts the Guardian recording. Existing
  awakened quest state keeps it active until terminal disassembly,
  including retreat/re-entry while the quest is awakened. Finished
  quest/shrine/grotto uses exploration.
- Original outside-Forest MUS resource selection, role and legacy-level
  mapping is byte-exact. Future releases can keep old and new graph saves;
  there is no new saved music state.

## Mixer implementation

Legacy MUS is a sequencer, not a suitable encoded soundtrack container.
The normal OGG decoder already produces interleaved PCM16 at 22,050 Hz.
The four exact names are the only RAWs accepted by the stereo path in
`source/kz_pcm_music.h`, through the existing PlayMusic opcode and
master music setting. They never consume a positional mono SFX channel.
Dedicated tracker-only mix storage preserves the same additive result
and limiter for legacy music; on PCM transition it fades/cuts only the
tracker contribution and its pending note channels, not queued SFX.
The user music volume/mute is applied in the callback and the PCM
playhead continues while muted. SDL lock protects track switches and
resource-reset pointer clearing. All old tracks remain unchanged.

The four assets add ~4.16 MB compressed, and the legacy eager decoder
uses ~30.3 MiB additional decoded PCM memory (four 90 s stereo tracks);
no runtime codec work or background synthesis.

Private native QA parses actual 4 decoded RAW buffers, verifies sample
count and mixer arithmetic, exact loop/stereo/volume and repeated
selection identity, then exercises native door callbacks, Jaguar reveal
and defeat, three actual altar deposits and terminal Guardian, Caves and
legacy graph map selection. The SDL device is paused; no original MUS
notes or speaker playback are used. Old MUS requests are inspected by
filename, not rendered. The first sound pack, boss sound pack, approved
map graph, resources and gameplay remain intact.

## Rust port

Preserve the exact supplied OGG payloads, 22,050 Hz stereo decoding /
conversion if needed, one global looping music stream separate from SFX,
same-track continuation + user master music volume, tiny fades based only
on supplied samples, and exact quest/reveal/terminal state transitions.
Retain the old MUS selection outside the Forest or a semantically
equivalent legacy player. Main, Rust and distributable game untouched.
