# Classic SoulFu jungle material comparison

Visual-only successor of 0a7e7a50091694cde498d2933ccf0805dd5da0f5. Eight local ELR JPEG slots now point to six unchanged SoulFu-original JPEG blobs. All six references were independently confirmed byte-identical in the pinned upstream ac6840327d61d279305f12a135e84678626677c8 (original tree). No geometry, collision, UV, doors, skyboxes, engine or gameplay changes.

| Local visual material | Original SoulFu texture | Why |
| --- | --- | --- |
| ELRGRASS | MPFL01A | Native lawn, broad green shapes and subtle drawn tufts instead of densely mottled noise |
| ELRPATH | MPFL00A | Native ochre scattered pebble texture with broad flat ground and readable outlines |
| ELRPAVE | MPFL07A | Native neutral grey rounded cobblestones, drawn dark seams; retains the stone palette of the jungle shrines |
| ELRSTONE | MPWL01B | Native rough light blocks and thick moss-brown mortar for constructed ruins |
| ELRNAT and ELRROCK | MPWL08D | Native gray fractured rock faces; no masonry courses, only natural angular cracks |
| ELRBARK and ELRROOT | MPWL08A | Warm native brown angular striations repurposed for coherent trunks and roots |

Original materials retain original bytes and their native dimensions; local names keep all other game rooms unaffected. Native rendered trial with original MPFL09B showed conspicuous orange paving across the ancient stone court; the quieter MPFL07A was selected instead. Other jungle-specific green moss, foliage, vines, timber-end, ornaments, water and black passage materials remain as approved. Renderer uses native game scene data, fixed equal cameras/ticks with the previous artifact 17788547445. Screenshots and boards only, no executable/package or campaign regression.
