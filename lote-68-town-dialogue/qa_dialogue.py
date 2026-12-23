"""Add a diagnostic to the tool's private native QA driver, never product code."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
anchor='    if(sscanf(t,"talk:%d",&p)==1) {'
assert s.count(anchor)==1
s=s.replace(anchor,'''    if(sscanf(t,"talkview:%d",&p)==1) {
        c=sf_npc_talk(p);
        *out=0;
        if(c) {
            int id=0; while(id<MAX_WINDOW && main_window_data[id]!=c) ++id;
            if(id>=0 && id<MAX_WINDOW) {
                const KzView *v=kz_split_view(p);
                float x,y; memcpy(&x,c,4); memcpy(&y,c+4,4);
                *out=v && kz_split_owner(id)==p && kz_split.window[id].inside &&
                    fabsf(x-v->virtual_x*.5f)<1.0f && y>0 && y<v->virtual_y;
            }
        }
        return 1;
    }
''' +anchor)
p.write_text(s)
