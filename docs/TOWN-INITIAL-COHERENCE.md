# Initial city: visual coherence only
Baseline: `7e38e99364227bb985a8446fd897503910cc6ce3` (native evidence from action 51500298905).
- Preserve individual approved medieval buildings, all residents and their native scripts, exact 38 object records (6 shop/recruitment points, 6 crates, 4 barrels, 1 chest, 2 mannequin displays, boat, 7 flowers), existing entrance flags and original terrain/water.
- The original checkerboard plaza is now a room-local paving surface based on the actual road material, with restrained engraved central compass from the existing town art.
- Four door-mounted wood signs use the original SoulFu ASCII glyph atlas and actual inventory icons for sold items. The arena label uses the same glyphs; approved two inn signs remain.
- Connect street paving into the general/armor/forge threshold aprons; stone trim conceals visible grass stripes and sky slits at the arena gate while leaving the actual door/portal untouched.
- A short native wood-deck ramp joins the existing lake pier to its approach; original native water, shore, boat, and all scenery otherwise preserved.
- No game scripts, purchase markers, stocks, object indices, collision flags or main branch changed. Authoring source is only a reproducible geometry/texture asset tool. Added 240 authored visual triangles, removed 15 exact decorative reed faces protruding through the native pier, and removed 952 exact same-winding, same-UV duplicate triangles from the inherited mesh (64,506 total). The first native render demonstrated the 16-bit assembled-mesh counter limit; duplicate-only cleanup preserves every unique visible face and avoids the overflow. Geometry/path material/height checks and exact unchanged records performed locally, native renderer only; physical gameplay checks deferred.
- New exact SRF SHA256 `1d9c40c232478b58b828a9aae738357e44418c99bf601601703aa803750237cf`, sign atlas `a50b660b92ab0f622f8916a8ddee0f68cded1b5bad977e175782a96412ee5981`, plaza `4112fab3688f1b5b06478b153f9a6a0ede5e3de1c4485374bebc57a4b40a5bdd`.

Final inspection: capstone underside closes a visible castle ridge sky slit; full arch stone paving reaches the jambs. Three local reed shoots removed from the decking only.

Camera ray analysis identified the last green seam as exposed ground beneath the far castle front; extended only its existing stone facade below grade with matching UVs, preserving the native portal.
