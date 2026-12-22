# Druid follow-up v0.37.5

Based on the tested v0.37.3 build. No Sniper candidate code is included. Manual approval before merging main.

- Draco: fireball lifetime 20 → 36 ticks; forward speed preserved, longer altitude-aim search 15 → 28 units. Impacts on terrain, water, solid neutral scenery and hostile creatures explode with a brighter native effect. Friendly/neutral health is unchanged; enemies take the same direct/splash damage. Expiry without collision dissipates.
- Draco left attack: 30 native animation frames, 13th tick contact, both claw chains (22 and 23) move forward in a coordinated strike; wing and chest motion, recalculated bone bases. Single damage impact, unchanged damage.
- Bear swipe: 31 native frames vs Wolf's 19, slower anticipation (contact at tick 14), broader front-paw and trunk arc, other 3 paws planted. Ground slam still tick 13; ring, dust and brief native Entangle thorn sprites, visual only and no immobilization.
- Local generation validates actual stock DDD data: bear paw lateral span 11900, chest 3105, 3 support feet planted; Draco claws forward span 3269/3238, chest height span 1092. No claims on visual quality until in-game playtest.
- Windows QA asserts delayed swipe, fireball extended lifetime, terrain/neutral collision, no duplicate damage or friendly fire. Run full existing regressions.
