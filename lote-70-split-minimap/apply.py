"""Center and compact the one shared automap only during Split Screen.

Runs after lote-54, whose viewport state is the source of truth. No game-tick
changes; no map data, player data, input routing, or save changes.
"""
from pathlib import Path
from shutil import copyfile
import sys

root=Path(sys.argv[1])
src,data=root/"source",root/"datadir"
here=Path(__file__).parent

def edit(path,*pairs):
    raw=path.read_bytes().decode("latin-1")
    crlf="\r\n" in raw
    text=raw.replace("\r\n","\n")
    for old,new in pairs:
        assert text.count(old)==1, (path.name,old,text.count(old))
        text=text.replace(old,new)
    path.write_bytes((text.replace("\n","\r\n") if crlf else text).encode("latin-1"))

copyfile(here/"minimap_core.h",src/"minimap_core.h")
edit(src/"kz_split.h",
    ('#include "split_core.h"\n',
     '#include "split_core.h"\n#include "minimap_core.h"\n'),
    ("        float x, y;\n    } window[MAX_WINDOW];",
     "        float x, y;\n        int map_width, map_height;\n    } window[MAX_WINDOW];"),
    ("static void kz_split_window_in(int id) {\n",
     """// An automap belongs to the party, never to the player beneath the mouse.
static KzMiniMapLayout kz_split_map_layout(void) {
    return kz_minimap_layout(screen_x,screen_y,virtual_x,virtual_y,script_window_scale);
}
static int kz_split_map_window(int id) {
    if(main_window_script_start[id]!=kz_split_script("WAUTOMAP")) return 0;
    unsigned char *win=main_window_data[id];
    float at[2]; memcpy(at,win,sizeof at);
    if(kz_split.active && play_game_active) {
        if(!kz_split.window[id].inside) {
            kz_split.window[id].inside=1;
            kz_split.window[id].x=at[X]; kz_split.window[id].y=at[Y];
            kz_split.window[id].map_width=screen_x;
            kz_split.window[id].map_height=screen_y;
        }
        const KzMiniMapLayout r=kz_split_map_layout();
        at[X]=r.x; at[Y]=r.y;
        memcpy(win,at,sizeof at);
    } else if(kz_split.window[id].inside) {
        // Restore the exact previous position as Shared resumes.
        at[X]=kz_split.window[id].x; at[Y]=kz_split.window[id].y;
        if(kz_split.window[id].map_width!=screen_x || kz_split.window[id].map_height!=screen_y) {
            // If resized while split, don't restore an off-screen classic map.
            const float s=script_window_scale;
            const float lo=7.5f*s, hi=virtual_x-lo;
            at[X]=hi<lo ? virtual_x*.5f : fminf(hi,fmaxf(lo,at[X]));
            at[Y]=fmaxf(0.f,fminf(virtual_y-16.5f*s,at[Y]));
        }
        memcpy(win,at,sizeof at);
        kz_split.window[id].inside=0;
    }
    return 1;
}
static void kz_split_window_in(int id) {
"""),
    ("    if(!play_game_active && main_window_script_start[id]==kz_split_script(\"WMAIN\")) {\n",
     "    if(kz_split_map_window(id)) return;\n"
     "    if(!play_game_active && main_window_script_start[id]==kz_split_script(\"WMAIN\")) {\n"))
edit(src/"kz_nav.h",
    ("    if(kz_split.ui>=0) return kz_split_text_size(script);\n",
     "    if(kz_split.ui>=0) return kz_split_text_size(script);\n"
     "    if(kz_split.active && script==kz_split_script(\"WAUTOMAP\")) return kz_split_map_layout().scale;\n"),
    ("        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n",
     "        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n"
     "        case 35: return kz_split.active && play_game_active; // UI_MAP_COMPACT\n"))
edit(data/"DEFINE.TXT",
    ("#define UI_HEIGHT                  20\n",
     "#define UI_HEIGHT                  20\n#define UI_MAP_COMPACT             35\n"))
edit(data/"WAUTOMAP.SRC",
    ("#define force_update self.stat09h\n",
     "#define force_update self.stat09h\n#define dragmap self.stat10l\n"),
    ("  force_update = FALSE\n\n//-----------------------------------------------------------------------\nRefresh()",
     "  force_update = FALSE\n  dragmap = FALSE\n\n//-----------------------------------------------------------------------\nRefresh()"),
    ("  int curx, cury, curroom, curlevel, flags\n",
     "  int curx, cury, curroom, curlevel, flags\n  int compact, can_drag, buttons, inside_map\n"),
    ("  float frustumx, frustumy\n",
     "  float frustumx, frustumy, mapfrustum\n"),
    ("  self = FindSelf()\n\n\n  // Close from WMESSAGE...",
     "  self = FindSelf()\n  compact = SystemGet(SYS_UINAV, UI_MAP_COMPACT, 0)\n\n\n  // Close from WMESSAGE..."),
    ("  TitleBar(TRUE, 0.0, 1.5, StringLanguage(6))",
     "  TitleBar(!compact, 0.0, 1.5, StringLanguage(6))"),
    ("  if(oldx < 1500 && oldy < 1500)\n",
     """  can_drag = TRUE
  if(compact)
    // The fixed minimap must never capture a click or drag elsewhere.
    inside_map = (curx >= 0 && cury >= 0 && curx < 1500 && cury < 1500)
    buttons = SystemGet(SYS_CURSORBUTTONDOWN, 0, 0) + SystemGet(SYS_CURSORBUTTONDOWN, 0, 1) + SystemGet(SYS_CURSORBUTTONDOWN, 0, 2)
    if(buttons == 0)
      dragmap = FALSE
    if(inside_map && (SystemGet(SYS_CURSORBUTTONPRESSED, 0, 0) || SystemGet(SYS_CURSORBUTTONPRESSED, 0, 1) || SystemGet(SYS_CURSORBUTTONPRESSED, 0, 2)))
      dragmap = TRUE
    can_drag = inside_map && dragmap
  else
    dragmap = FALSE
  if(can_drag && oldx < 1500 && oldy < 1500)
"""),
    ("  Window3DPosition(0.4, 0.4, 3000.0, WIN_FRUSTUM)\n",
     "  mapfrustum = 0.4\n"
     "  if(compact)\n    mapfrustum = 0.34\n"
     "  Window3DPosition(mapfrustum, mapfrustum, 3000.0, WIN_FRUSTUM)\n"))

# Map art is native: retain staircase/town/boss/virtue icons, current room gold,
# and room geometry; improve contrast only in split, and enlarge its symbols.
p=src/"map.c"
raw=p.read_bytes().decode("latin-1"); crlf="\r\n" in raw
text=raw.replace("\r\n","\n")
start=text.index("void map_automap_draw()")
end=text.index("//-----------------------------------------------------------------------------------------------",start)
block=text[start:end]
def within(old,new):
    global block
    assert block.count(old)==1,(old,block.count(old))
    block=block.replace(old,new)
within("    display_texture_off();\n", """    // Compact map palette: distinct current room and explored routes.
    // The classic automap and its colors remain unchanged outside Split Screen.
    static unsigned char compact_gold[4]={255,235,144,255};
    static unsigned char compact_blue[4]={143,191,220,255};
    static unsigned char compact_link[4]={185,216,229,255};
    const int compact=kz_split.active && play_game_active;
    const float icon_size=compact ? 62.f : 50.f;
    display_texture_off();
""")
within("display_color(med_yellow);","display_color(compact ? compact_gold : med_yellow);")
within("display_color(dark_yellow);","display_color(compact ? compact_link : dark_yellow);")
within("room_a_srf_file, yellow, room_a_rotation, ROOM_MODE_MINIMAP","room_a_srf_file, compact ? compact_gold : yellow, room_a_rotation, ROOM_MODE_MINIMAP")
within("room_a_srf_file, dark_yellow, room_a_rotation, ROOM_MODE_MINIMAP","room_a_srf_file, compact ? compact_blue : dark_yellow, room_a_rotation, ROOM_MODE_MINIMAP")
within("side_xy[X] = -map_side_xy[Y]*50.0f;","side_xy[X] = -map_side_xy[Y]*icon_size;")
within("side_xy[Y] = map_side_xy[X]*50.0f;","side_xy[Y] = map_side_xy[X]*icon_size;")
p.write_bytes((text[:start]+block+text[end:]).replace("\n","\r\n").encode("latin-1") if crlf else (text[:start]+block+text[end:]).encode("latin-1"))
print("Split Screen: shared compact minimap patched")
