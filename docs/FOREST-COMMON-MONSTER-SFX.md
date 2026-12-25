# Native common Forest monster SFX — remaining 28 supplied cues

Audio-only child of the validated Forest graph + 12 previous supplied SFX + four user-created tracks (d35606ff). Source: user attachment `soulfu_monstros_28_sfx(1).zip`, SHA256 `9c6cd96ba6eb0bbaa1093e5720cdcff64f48ab99abbc526555f5893f7be3d0e7`. Only these original recordings are converted: 44100Hz mono PCM16 → native 22050Hz mono OGG/Vorbis q6, soxr precision 28; no pitch editing, trimming, new synthesis, or music change. All source/converted SHA256 and source frame counts in `qa/jungle/forest-common-sfx-assets.json`.

| User WAV | Native OGG | Event |
|---|---|---|
| centopeia_caminhada.wav | CNTWALK.OGG | Actual crawling displacement |
| centopeia_ataque.wav | CNTATK.OGG | Centipede native frame151 contact |
| centopeia_dor.wav | CNTHURT.OGG | Actual HP decrease |
| centopeia_morte.wav | CNTDEAD.OGG | Terminal/pit |
| libelula_voo.wav | DRGFLY.OGG | Actual flight displacement |
| libelula_investida.wav | DRGDASH.OGG | Committed dive strike at frame61–63 |
| libelula_dor.wav | DRGHURT.OGG | Actual HP decrease |
| libelula_morte.wav | DRGDEAD.OGG | Terminal/pit |
| macaco_prego_alerta.wav | MONKALRT.OGG | Live target acquired |
| macaco_prego_ataque.wav | MONKATK.OGG | Native slash marker |
| macaco_prego_dor.wav | MONKHURT.OGG | Actual HP decrease |
| macaco_prego_morte.wav | MONKDEAD.OGG | Terminal/pit |
| tatu_enrolar.wav | TATUCURL.OGG | Native curl start |
| tatu_rolar.wav | TATUROLL.OGG | Real rolling displacement |
| tatu_ataque.wav | TATUATK.OGG | Native bash marker |
| tatu_morte.wav | TATUDEAD.OGG | Terminal/pit |
| jaguar_alerta.wav | JGALERT.OGG | Live target acquired |
| jaguar_mordida.wav | JGBITE.OGG | Native bash-right marker |
| jaguar_dor.wav | JGHURT.OGG | Actual HP decrease |
| jaguar_morte.wav | JGDEAD.OGG | Terminal/pit |
| planta_preparacao.wav | PLNTWARN.OGG | Accepted native wind-up |
| planta_mordida.wav | PLNTBITE.OGG | Native frame72 bite |
| planta_dor.wav | PLNTHURT.OGG | Actual HP decrease |
| planta_morte.wav | PLNTDEAD.OGG | Terminal/pit |
| golem_passo.wav | GLMSTEP.OGG | Native dry-ground gait displacement |
| golem_ataque.wav | GLMATK.OGG | Native fist marker |
| golem_dor.wav | GLMHURT.OGG | Actual HP decrease |
| golem_morte.wav | GLMDEAD.OGG | Authenticated core guardian defeat |

Native C/SSC transient gate `SYS_FORESTSFX=250`: checks actual actor generation (slot reuse/reentry), existing damage serial (HP decreases only), per-actor cooldown and one death latch. Alert re-arms after at least 120 gameplay frames without target, never each player or AI check. Movement checks actual planar displacement over nearby gameplay samples; emits finite one-shots no faster than 84/92/88/32 frames for centipede/dragonfly/armadillo/golem respectively, only active actions. Curl 36 frames minimum; pain 26 frames minimum, death once. All events use native `PlaySound` 256 pitch/positional attenuation/master SFX volume; no new per-frame random draw, infinite looping or changes to quest/combat timers. Paused game emits no new actor calls; already audible tails can finish naturally. The old generic impact effects remain untouched.

Attacks use existing approved state/animation contact latches, including missed swing audio on actual committed contact marker. Plant anticipation only after Begin accepts the real attack. Golem common sound only on CJPGOLEM, never CJROOTBS; task progression and Jade Core remain native. No changes to game data save schema, models, stats, music, boss scripts, frog scripts or previously supplied recordings. Rust port: preserve the same generation-keyed transient state, HP-decrease serial and native event timing, remap the read-only audio gateway; do not serialize audio state. Subjective listening is not asserted; technical decoder and native request fixture only.
