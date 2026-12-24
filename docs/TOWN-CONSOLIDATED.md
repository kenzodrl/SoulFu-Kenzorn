# Consolidated town preview

This branch is a separate experimental build based on the validated main v0.38.5 (cc1475d68b0ce5b90db18e7bf6959b7e4d70e8e1). It adds only the town content from the verified previous playable package d6c00cc2 and the latest authored farm/road geometry c332ac1. The actual assets are now tracked directly under datadir with an exact provenance ledger in TOWN-CONSOLIDATED-ASSETS.json. No patch chain is required to build. Windows saves are isolated in .soulfu-town-preview. Do not merge to main before Kenzo has approved the visual and physical-controller tests.

Validation: normal Windows and Linux builds, native shop/recruitment/lake/deck tests and direct engine renders, plus all stable regression tests. Future edits update the real TOWN000.SRF and its native resources directly.
