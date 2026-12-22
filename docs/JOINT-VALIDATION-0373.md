# v0.37.3: Druid animation and attack feedback
Based on v0.37.2 integration; manual feedback from Kenzo 22 December. Keep damage formulas, gates and mana unchanged.
- Wolf: original approved sweep interpolated to 19 frames; contact delayed from tick 3 to 6, cadence increases accordingly.
- Bear: broad torso-driven swipe with planted opposite paw; rearing before two-paw slam, planted rear feet; bone orientation recomputed to follow animated joints. Ground impact ring and sound.
- Bat: small forward swoop on bite; distinct violet sonic ring projectile (single target), not web or area splash.
- Draco: forebody and one claw rake using dragon rig's native leg chain, not a bite; native-looking FIRE0 fireball, PFIRBALL trail, visual-only PEXPLODE with original sounds. Damage owned by Druid scripts: direct hit and same splash radius; explodes on hostile or terrain, friendly/neutral excluded. No mana, no additional damage component. Charge timing unchanged.
- Asset generation validated using original Wuff/Tranch/Bat/Dragon DDDs and supplied bear mesh; tests assert paw and torso displacement, plant feet, claw motion vs muzzle. Windows regression checks delayed Wolf hit, Bat swoop, Draco direct/terrain explosion and friendly filtering, all prior menus and saves.

## Bear walking and jumping follow-up
Replaced copied Wuff walk with a four-beat 36-frame gait (same root 60 and movement speed); all four paws retain positive floor clearance with lifts ~1726 skeleton units. Corrected the source of leg distortion: head enlargement now follows each joint's bind anatomy instead of its momentary position. Jump has five anticipation/takeoff frames, four tucked airborne frames, seven settling/landing frames; actual physics unchanged. Asset assertions passed and the rebuilt DDD contains 312 frames. Actual Windows jump, flight and movement regression still required.
