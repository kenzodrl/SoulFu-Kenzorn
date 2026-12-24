# Willowheart Grove — Elf and Druid city visual study

This is an entirely new, independent native SRF. The world/campaign table and all existing maps, class mechanics, inventory and saves remain unchanged. Doors, archery targets, standing stones and lights are decorative. No active shops, stock, characters, missions or playable distribution are included. The name is provisional.

The floor is made as a connected, radial woodland clearing with an entrance aligned on the southern approach, an open stone ring surrounding an ancient living tree, six layered organic wood and masonry volumes (forest supplies west/east and a northern gathering hall), a raised supported timber gallery flanking the hall, a crescent ritual stone circle, water basin, native-style bark, leaf and wood materials, crystal geometry, rooted perimeter trees and decorative flora. Native water uses the SRF water slot and real room level. No immutable/shared texture is modified.

The room authoring source is `qa/town/elf-druid-grove-design.py`. The independent `ELF*` JPG maps are room-specific authoring assets, color-derived from existing SoulFu/Kenzorn materials; `ELFGLASS` and `ELFDOOR` are hand-built small texture designs. Only referenced textures are published here. Renderer-only workflow checks exact native room bytes then captures its native game-engine images. Gameplay checks and integration intentionally deferred.

The standalone native renderer explicitly selects the outdoor town view for ELFTWN0 only, because no campaign map entry exists. The gallery now lands at the raised stone-supported sanctuary threshold; distinct leaf-vault roof silhouettes, real raised tree platform, timber covered annex connections and native top-water triangles are present.

Ground placement samples actual quantized terrain triangles before planting; peripheral trees are omitted if the full root envelope touches a path, unsupported land or water. Fern and flower footprints require grass/moss, and root endpoints follow the actual slope.
