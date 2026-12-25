# Native forest common actor consolidation

Base: 08a361312382a5b95fe9a840761d1dadc9a5bdad. All 18 level geometries, paths, object identities, probabilities, portals and assets are unchanged. Exactly 93 object-team bytes changed across JUNGLE00–12 (neutral preview -> monster). Exactly three CJPGOLEM records remain neutral/noncolliding, reserved for later quest implementation. All other 5 SRFs are byte-identical.

Production donors:
- 022a65bdb147430bcf7eced1d9740374968fa414: CJPCENT/CJPPLANT/CJPDRAG/JGMOB.SRC and source/charact.c + source/kz_jungle_creatures.h copied exact. Main engine hook only modifies zero-root-offset centipede and dragonfly walking, plus centipede native 61-bone world pose history. No new SSC opcode/API; port Rust should implement the same isolated runtime hook and not serialize trail data.
- f84d28052764122c700e917610df30de092152f1: CJHUNT/CJPJAG/CJPMONK/CJPTATU.SRC and exact approved JGJAGUAR/JGTATU.DDD root-motion/event metadata. Original 8 textures, remaining 6 DDDs exact.
- 2b6027d7b5e2363949cdde13144f6c1c4fb5a501: CJGFROG/PJGFSPIT.SRC, approved frog mesh and texture already exact; wrapper CJPFROG delegates all native callbacks. CJGFROG explicitly checks null target, sets native hostile team/ground at spawn, cancels latch before native damage and provides standard treasure/XP (no custom economy). Original poison projectile/damage/cooldown untouched.

Merge note: later quest successor should keep its CJPGOLEM, core reward/quest changes and arena work. Reconcile SRF changes by OBJECT records (preserve exact record index, positions, probabilities; change only team of active seven types here). Geometry and all JNGOCC DATs exact; rehash final merged SRFs in region manifest/occlusion verifier. C hook copied unmodified; no new shared SSC API. Keep all bosses' reward logic out of this lot. Native proof harness is QA-only and not production game source.

Native tests: actual seven-species aliases from all thirteen SRFs with no-player tick smoke, mixed native 1/2/4 CPLAYER actors, selected frog compatibility tests. No physical controllers, split-screen rendering, full campaign, final tuning or Rust testing.
