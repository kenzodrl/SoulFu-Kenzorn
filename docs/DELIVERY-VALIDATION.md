# Windows delivery validation

This file marks the current `rebuild/kenzorn-ui-from-zero` tree as the source for a fresh Windows x64 delivery build.

A successful compile is not sufficient for release. The produced portable archive must contain the executable, `datafile.sdf`, SDL2 runtime libraries, and the matching game assets from the same workflow run. The installer and portable archive must be generated from the same build output. Runtime and visual checks must be reported separately from compilation checks.
