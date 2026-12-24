# Preview releases and scoped QA

**Policy:** the branch under player review is not a stable release. Compile and verify every preview package, exercise the changed area, and keep full regressions for merge candidates and main.

| Branch or manual scope | Windows checks | Native checks |
| --- | --- | --- |
| `preview/visual-*` or `quick` | Compile, validate packaged data, checksums, startup, clean shutdown | Run only the relevant native asset/render check when required |
| `preview/menu-*` / `menu` | Quick checks plus keyboard/mouse navigation; use `nav_patterns` for relevant scripts | As needed |
| `preview/minimap-*` / `minimap` | Quick checks plus representative two-player minimap | Native minimap 2–4 player cases and screenshots |
| `preview/coop-*` / `coop` | Quick checks plus selected co-op scenarios | As needed |
| `preview/gameplay-*` / `gameplay` | Quick checks plus selected `runtime_focus` | As needed |
| PR into main / main push / manual `full` | Full gameplay, menus, saves, split-screen traces and benchmarks | Full native regression |

The Windows workflow offers explicit `scope`, `nav_patterns` (comma-separated), and `runtime_focus` inputs on manual runs. Main and pull requests into main override any narrower scope. The preview branch name selects a default for push events. A visual-only change does not automatically test unrelated gameplay or co-op. The test evidence must still cover the actual symptom and affected systems (e.g., a city loading bug needs a real Local Game startup test). Keep build artifacts labelled by commit, never overwrite user saves, and do not merge an unapproved experimental city or visual branch.
