# SoulFu: Kenzorn — development state

## Verified baseline (2026-12-19)
- Source branch: lote-6.2-consolidation.
- Verified build commit: 4b9ad122f24b18b46df718ea1b692361d19e7d3e.
- CI run: https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50488859457 — all steps successful.
- Artifact: 17309494531, expires 2027-01-18. Windows x64 portable package.
- Static stabilization checks, compilation and ZIP integrity passed. Runtime gameplay not verified.

## Development policy
Use this baseline for subsequent work; retain archives and avoid force pushes. Do not promote untested changes to main. Old save compatibility is not required, but new saves must work reliably. Preserve original visual identity. No routine owner approvals or manual compilation required.

## Next gates
1. Establish repeatable runtime smoke testing (startup, menu, new game, clean exit) and retain logs.
2. Audit existing gameplay changes and regression coverage before expanding combat and movement.
3. Implement bounded changes with automated checks, compile, inspect artifacts, document results.
4. Promote only after validation; preserve rollback references.

Update this file with actual evidence after each development cycle. Do not equate successful compilation with functional gameplay validation.
