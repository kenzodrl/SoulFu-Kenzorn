# Three approved city previews, consolidated

Base: `b4200c468fd7827a417732d53d755213fcda123b` (v0.38.6 stable main; no integration into main).

- Initial: `f71627ab5a7f08fa8305823d3977d3233964c801`, TOWN000.SRF SHA-256 `e526a407e53975da434df51a394ef9b23c6fe3138dbc54ca34c84c08db4f89eb`.
- Gnome: `7a0754f4998322a8046e30923d9f52fc80971713`, CAVESTN0.SRF SHA-256 `f0b5754633153eab5cdc18c079cad7a877637feac4372aa2aadb3cbb2494b8c9`; includes 11 individualized inhabitants and two stocky native rig variants.
- Dwarf: `7ea6a7e8f353e0bc683976270c8a5d095a74c1a4`, MINESTN0.SRF SHA-256 `7729798bdabbb360ea107b8f921813c26a865c8f0bf2d330c93f6fa4996d7b66`.

All three exact SRF files and their native assets are reused as Git blobs. The initial revision wins the TOWN000 conflict; the Gnome PSHOP version is a strict extension of the initial door behavior, with Gnome-specific gates and original Dwarf elevated counters unaffected. KZ, GN and DWF texture families have disjoint names (shared KZ assets are byte-identical across initial/Gnome). The room performance/door/dialogue/minimap changes common to initial/Gnome are preserved, with the v0.38.6 Druid changes retained in DEFINE.TXT and runsrc.c; all other Druid fixes are untouched. Native preview Windows saves remain isolated in .soulfu-town-preview as on the approved initial branch. The source-tree game scripts and models are canonical, not generated at runtime.

The isolated combined branch is for visual review and future functional validation. No playable package, campaign graph edits, or gameplay regression in this step. Final authoring and validation source remains available at the exact original commits above, including prior intermediate authoring history. Individual visual validators run on one shared native renderer datafile. No Elf-city work included.
