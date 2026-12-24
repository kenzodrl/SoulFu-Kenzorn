# Jungle render-only tree occlusion

The original SoulFu exterior walls become invisible from their backfaces due to
face culling. Jungle trees are closed native SRF meshes; they did not inherit
that effect. The renderer now selectively hides the authored tree groups whose
three vertical bounds intersect the current camera-to-target segment. The
finite line excludes trees behind the target and uses each viewport's own
camera. The same visibility test is applied to opaque, transparent and
silhouette passes; a partly mixed strip retains every visible triangle.

The 18 `JNGOCCxx.DAT` files are ownership indexes only (no room geometry), regenerated against the final approved forest manifest. Every appended detailed rooted entrance triangle is explicitly protected by its exact source triangle partition and original vertex floor, including city vine triangles sharing slot 13. New dedicated portal textures and frame vertices cannot be suppressed.
They are generated from the actual source tree species and matched to exact
checked-in SRF vertices. All 18 rooms matched authored tree positions exactly;
zero partially assigned faces in tree texture slots. Each group has three
height-band bounds derived from original vertex positions, which rotate with
the room. The generator writes a new output folder without modifying SRF files:

```
PYTHONPATH=tools/asset-pipeline python qa/town/jungle-tree-occlusion-metadata.py --data datadir --out /tmp/tree-metadata
```

Re-run the metadata generator after changing vertex order/tree geometry.
The native preview compares blocked views, unchanged clear controls, and actual approved entrance camera views. It supports a test-only `treeocclusion 0/1` toggle to compare the
same camera and simulation state. Runtime defaults to enabled in jungle
titles only. Collision, original meshes, tree placement, scenery and
campaign behavior are unchanged. No playable build or gameplay test included.
