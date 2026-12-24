# Jungle mobs — visual concepts only

Five original low-poly native SoulFu DDD models and painted colour atlases:
- `JGFROG.DDD` / `JGFROGT.JPG`: 878 vertices, 1680 triangles, 5 temporary component bones, 19 prototype pose frames. Refined individually: continuous sculpted skin, dorsal texture restricted to back, closed seated eye domes, and single-mesh articulated webbed feet.
- `JGCENTI.DDD` / `JGCENTT.JPG`: 2202 vertices, 3924 triangles, 25 temporary rigid component bones; 19 prototype pose frames.
- `JGJAGUAR.DDD` / `JGJAGUT.JPG`: 1431 vertices, 2402 triangles, 7 temporary rigid component bones; 19 prototype pose frames.
- `JGPLANT.DDD` / `JGPLANTT.JPG`: 746 vertices, 1292 triangles, 4 temporary rigid component bones; 7 prototype pose frames.
- `JGGOLEM.DDD` / `JGGOLEMT.JPG`: 1644 vertices, 3066 triangles, 6 temporary rigid component bones; 19 prototype pose frames.

The authoring tool `qa/jungle/jungle-mob-design.py` uses the existing binary DDD asset pipeline, with outlines and per-face native cartoon shading. It creates models, textures, and rest/idle/walk prototype poses; the plant is rooted and has only rest/idle poses. These are isolated visual candidates, not finalized animation sets. No scripts, combat, AI, monsters, campaign tables, spawns, maps, sounds, gameplay or Windows build are added. The user will approve art first. The GitHub Actions workflow builds only the native renderer, validates model and texture integrity, and captures each design from four native angles plus a fixed-camera scale sheet. 
