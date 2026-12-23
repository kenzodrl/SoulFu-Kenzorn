"""Top-center and compact the one shared automap only during Split Screen.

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
    if(kz_split.active && play_game_active && !win[32]) { // from_pause at stat10l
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
     "    if(kz_split.active && script==kz_split_script(\"WAUTOMAP\") && !main_window_data[kz_split.running][32]) return kz_split_map_layout().scale;\n"),
    ("        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n",
     "        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n"
     "        case 35: return kz_split.active && play_game_active; // UI_MAP_COMPACT\n"))
edit(data/"DEFINE.TXT",
    ("#define UI_HEIGHT                  20\n",
     "#define UI_HEIGHT                  20\n#define UI_MAP_COMPACT             35\n"))
edit(data/"WAUTOMAP.SRC",
    ("#define force_update self.stat09h\n",
     "#define force_update self.stat09h\n#define dragmap self.stat11l\n"),
    ("  from_pause = FALSE\n  button_two = 0\n",
     "  from_pause = FALSE\n  button_two = 0\n  dragmap = FALSE\n"),
    ("  int curx, cury, curroom, curlevel, flags\n",
     "  int curx, cury, curroom, curlevel, flags\n  int compact, can_drag, buttons, inside_map\n"),
    ("  float frustumx, frustumy\n",
     "  float frustumx, frustumy, mapfrustum\n"),
    ("  self = FindSelf()\n\n\n  // Close from WMESSAGE...",
     "  self = FindSelf()\n  compact = !from_pause && SystemGet(SYS_UINAV, UI_MAP_COMPACT, 0)\n\n\n  // Close from WMESSAGE..."),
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
     "  if(compact)\n    mapfrustum = 0.23\n"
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
within("    display_texture_off();\n", """    // Retain the classic SoulFu map palette in both camera modes.
    const int compact=kz_split.active && play_game_active && !pause_active;
    const float icon_size=50.f;
    display_texture_off();
""")
within("side_xy[X] = -map_side_xy[Y]*50.0f;","side_xy[X] = -map_side_xy[Y]*icon_size;")
within("side_xy[Y] = map_side_xy[X]*50.0f;","side_xy[Y] = map_side_xy[X]*icon_size;")
p.write_bytes((text[:start]+block+text[end:]).replace("\n","\r\n").encode("latin-1") if crlf else (text[:start]+block+text[end:]).encode("latin-1"))
print("Split Screen: shared compact minimap patched")

# The split overlay is a passive HUD, not an independent movable window.
# Keep the classic shared-camera map unchanged and fully interactive.
edit(data/"WAUTOMAP.SRC",
    ("  if(button0 == 255)\n    ButtonSound()\n    GoPoof(POOF_SELF)\n",
     "  if(button0 == 255)\n    ButtonSound()\n    GoPoof(POOF_SELF)\n    return 0\n"),
    ("  TitleBar(!compact, 0.0, 1.5, StringLanguage(6))\n\n\n  // Main window\n  WindowBorder(FALSE,-7.5, 1.5, 15, 15, BORDER_FULL)",
     """  if(compact)
    // Only the floating map itself; zero visual border, zero title.
    WindowBorder(FALSE,-7.5, 0.0, 15, 15, BORDER_NONE)
  else
    TitleBar(TRUE, 0.0, 1.5, StringLanguage(6))
    WindowBorder(FALSE,-7.5, 1.5, 15, 15, BORDER_FULL)"""),
    ("  sx = SystemGet(SYS_MAPSIDENORMAL, 1, 0)*0.0035\n",
     "  sx = SystemGet(SYS_MAPSIDENORMAL, 1, 0)*0.0035\n  if(compact)\n    // North is stable; each player's separate camera arrow turns.\n    sx = 0.0\n    sy = 0.35\n"),
    ("    can_drag = inside_map && dragmap", "    can_drag = FALSE"),
    ("  // Figger out where the automap camera is...\n", """  if(compact)
    // Follow the actual current room continuously without recenter clicks.
    camx = MAPGEN.GetRoomX(curroom)*0.5 + 32768.0
    camy = MAPGEN.GetRoomY(curroom)*0.5 + 32768.0
    oldroom = curroom

  // Figger out where the automap camera is...
"""),
    ("  Window3DEnd()\n", """  Window3DEnd()
  if(compact)
    return 0
"""))
# Bias only the drawn camera, not the room selection / stored map center.
edit(data/"WAUTOMAP.SRC",
    ("  // Draw the map\n  Window3DStart(0.0, 0.0, 15, 15, FALSE)",
     "  // Draw the map\n  if(compact)\n    cy = cy - 125.0\n  Window3DStart(0.0, 0.0, 15, 15, FALSE)"))
# Toggle from Game Menu (the configured Select/Menu key), then resume.
edit(data/"WFADER.SRC",
    ("""        map = FindWindow(65535, "FILE:WAUTOMAP.RUN")
        if(map)
          // Opened by mouse before...""",
     """        map = FindWindow(65535, "FILE:WAUTOMAP.RUN")
        if(SystemGet(SYS_UINAV, UI_MAP_COMPACT, 0))
          if(map)
            map.stat00l = 255
          else
            map = Spawn(WINDOW, midx, 0.0, 1.0, "FILE:WAUTOMAP.RUN")
          escape_mode = FALSE
          SystemSet(SYS_PAUSE, 0, 0, FALSE)
          ClearButtons()
          return 0
        if(map)
          // Opened by mouse before..."""),
    ('      button_four = ButtonImage(button_four, 0.0, 4.4, 16.0, 1.9, "Map")',
     """      if(SystemGet(SYS_UINAV, UI_MAP_COMPACT, 0))
        if(FindWindow(65535, "FILE:WAUTOMAP.RUN"))
          button_four = ButtonImage(button_four, 0.0, 4.4, 16.0, 1.9, "Map: On")
        else
          button_four = ButtonImage(button_four, 0.0, 4.4, 16.0, 1.9, "Map: Off")
      else
        button_four = ButtonImage(button_four, 0.0, 4.4, 16.0, 1.9, "Map")"""))
p=data/"WMESSAGE.SRC"
s=p.read_text("latin1")
a=s.index("  // Map tool...");z=s.index("  // Quit game tool...",a)
part=s[a:z]
assert "icon1 == 255" in part
p.write_text(s[:a]+"  // The split minimap is controlled exclusively by Game Menu.\n  if(!SystemGet(SYS_UINAV, UI_MAP_COMPACT, 0))\n"+''.join("  "+line if line.strip() else line for line in part.splitlines(keepends=True)) + s[z:],encoding="latin1")
# The border opcode still updates the script origin; skip its hit box as
# well as drawing for the deliberately passive split map only.
p=src/"runsrc.c"
s=p.read_text("latin1")
a=s.index("            case OPCODE_WINDOWBORDER:")
z=s.index("            case OPCODE_WINDOWSTRING:",a)
part=s[a:z]
anchor="                // Allow the players to drag windows around..."
assert part.count(anchor)==1
part=part.replace(anchor,'''                if(!k && kz_split.active && kz_split.running>=0 &&
                   main_window_script_start[kz_split.running]==kz_split_script("WAUTOMAP") &&
                   !main_window_data[kz_split.running][32]) break;
'''+anchor)
p.write_text(s[:a]+part+s[z:],encoding="latin1")

# Outlined rooms and unambiguous markers placed at the current room's actual
# exit-wall centers (not estimated directions). The map itself stays north-up.
p=src/"map.c";s=p.read_text("latin1");a=s.index("void map_automap_draw()");z=s.index("//-----------------------------------------------------------------------------------------------",a);block=s[a:z]
assert block.count("    // Current room is drawn as bright yellow...")==1
block=block.replace("    // Current room is drawn as bright yellow...", """        if(compact) {
            static unsigned char ink[4]={24,20,27,255};
            const float fat=4.0f;
            room_draw_srf(room_a_xyz[X]-fat,room_a_xyz[Y],0.0f,room_a_srf_file,ink,room_a_rotation,ROOM_MODE_MINIMAP);
            room_draw_srf(room_a_xyz[X]+fat,room_a_xyz[Y],0.0f,room_a_srf_file,ink,room_a_rotation,ROOM_MODE_MINIMAP);
            room_draw_srf(room_a_xyz[X],room_a_xyz[Y]-fat,0.0f,room_a_srf_file,ink,room_a_rotation,ROOM_MODE_MINIMAP);
            room_draw_srf(room_a_xyz[X],room_a_xyz[Y]+fat,0.0f,room_a_srf_file,ink,room_a_rotation,ROOM_MODE_MINIMAP);
        }
        // Current room is drawn as bright yellow...""")
block=block.replace("0.15f * (((float) sqrt", "(compact ? 0.12f : 0.15f) * (((float) sqrt")
block=block.replace("        if(map_room_data[room_a][13] & (MAP_ROOM_FLAG_DUAL_LEVEL | MAP_ROOM_FLAG_TOWN | MAP_ROOM_FLAG_BOSS | MAP_ROOM_FLAG_VIRTUE))", "        if((!compact || room_a!=map_current_room) && (map_room_data[room_a][13] & (MAP_ROOM_FLAG_DUAL_LEVEL | MAP_ROOM_FLAG_TOWN | MAP_ROOM_FLAG_BOSS | MAP_ROOM_FLAG_VIRTUE)))")
block=block.replace("-map_side_xy[Y]*icon_size","-(compact ? 0.f : map_side_xy[Y])*icon_size").replace("map_side_xy[X]*icon_size","(compact ? -1.f : map_side_xy[X])*icon_size")
anchor="    display_zbuffer_on();"
assert block.count(anchor)==1
block=block.replace(anchor,'''    kz_minimap_door_count=0;
    kz_minimap_direction_count=0;
    if(compact && map_current_room<num_map_room) {
        room_a=map_current_room;
        room_a_srf_file=model_slot_get_ptr(map_room_data[room_a]);
        room_a_xyz[X]=((*((unsigned short*) (map_room_data[room_a]+4)))-32768.0f)*10.0f;
        room_a_xyz[Y]=((*((unsigned short*) (map_room_data[room_a]+6)))-32768.0f)*10.0f;
        room_a_xyz[Z]=0.f;
        room_a_rotation=*((unsigned short*) (map_room_data[room_a]+8));
        display_texture_off();
        repeat(j,5) {
            room_b=*((unsigned short*) (map_room_data[room_a]+14+(j<<1)));
            if(room_b>=num_map_room) continue;
            if(!room_find_wall_center(room_a_srf_file,room_a_rotation,map_room_data[room_a][24+j],
                                      room_a_door_xyz,room_a_xyz,0.f)) continue;
            kz_minimap_door_count++;
            const float x=room_a_door_xyz[X],y=room_a_door_xyz[Y];
            static unsigned char ink[4]={16,13,21,255};
            for(int outline=1;outline>=0;outline--) {
                const float r=outline?9.f:5.f;
                display_color(outline?ink:med_yellow);
                display_start_fan();
                    display_vertex_xy(x,y+r);display_vertex_xy(x+r,y);
                    display_vertex_xy(x,y-r);display_vertex_xy(x-r,y);
                display_end();
            }
        }
        // Real marker origin: room-local hero coordinates already include the
        // rotation used by room_uncompress; offset only by this map room's
        // exact global origin. Arrows face each player's camera-forward vector.
        static unsigned char colors[4][4]={
            {255,80,73,255},{94,209,255,255},{94,239,117,255},{246,104,236,255}};
        static unsigned char border[4]={15,12,18,255};
        for(int n=0;n<kz_split.count;n++) {
            const int p=kz_split.order[n];
            const unsigned short id=local_player_character[p];
            if(id>=MAX_CHARACTER || !main_character_on[id]) continue;
            float xy[2];memcpy(xy,main_character_data[id],sizeof xy);
            if(!isfinite(xy[0]) || !isfinite(xy[1])) continue;
            const float x=room_a_xyz[X]+xy[0], y=room_a_xyz[Y]+xy[1];
            const unsigned short turn=kz_split.view[p].rotation[X];
            kz_minimap_direction[p]=turn;
            kz_minimap_marker_xy[p][0]=x;kz_minimap_marker_xy[p][1]=y;
            kz_minimap_direction_count++;
            float dx,dy;
            kz_minimap_forward(turn,&dx,&dy);
            dy=-dy; // screen Y to the north-up map world Y
            const float sx=-dy,sy=dx;
            // The base of the small arrow is exactly the actor position.
            // The outlined tip shows the heading even over classic yellow.
            for(int outline=1;outline>=0;outline--) {
                const float L=outline?36.f:30.f,W=outline?15.f:10.5f;
                const float back=outline?8.f:4.5f;
                display_color(outline?border:colors[p]);
                display_start_fan();
                    display_vertex_xy(x+dx*L,y+dy*L);
                    display_vertex_xy(x-dx*back+sx*W,y-dy*back+sy*W);
                    display_vertex_xy(x+dx*1.0f,y+dy*1.0f);
                    display_vertex_xy(x-dx*back-sx*W,y-dy*back-sy*W);
                display_end();
            }
        }
        display_texture_on();
    }
    display_zbuffer_on();''')
p.write_text(s[:a]+"static int kz_minimap_door_count;\nstatic unsigned short kz_minimap_direction[MAX_LOCAL_PLAYER];\nstatic int kz_minimap_direction_count;\nstatic float kz_minimap_marker_xy[MAX_LOCAL_PLAYER][2];\n"+block+s[z:],encoding="latin1")
print("Split map: classic colors, higher HUD, exact hero-position arrows and persistent menu toggle")
