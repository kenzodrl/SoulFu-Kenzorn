"""Add restrained light to subterranean surfaces and finish the outdoor cutaway."""
from pathlib import Path
import sys,shutil
src=Path(sys.argv[1])/'source'
def sub(name,old,new):
    p=src/name
    s=p.read_text('latin1')
    assert s.count(old)==1,(p,old)
    p.write_text(s.replace(old,new),'latin1')
shutil.copyfile(Path(__file__).with_name('stone.h'),src/'kz_stone.h')
sub('room.c','#include "kz_light.h"','#include "kz_light.h"\n#include "kz_stone.h"')
sub('room.c','''                                kz_daylight(color_temp,light);
                            } else {''','''                                kz_daylight(color_temp,light);
                            } else if (kz_region && !(flags & ROOM_TEXTURE_FLAG_PAPERDOLL)) {
                                float height;
                                memcpy(&height,current_vertex_data+8,sizeof height);
                                kz_stone(color_temp,light,kz_region,room_water_type==WATER_TYPE_LAVA,height-room_water_level);
                            } else {''')
sub('soulfu.c','      unsigned int town_slot=0;', '''      kz_region=0;
      if(map_current_room<num_map_room){
          const unsigned char *r=map_room_data[map_current_room];
          if(r[12] && !(r[13] & MAP_ROOM_FLAG_OUTSIDE) && r[11]>=1 && r[11]<=7)kz_region=r[11];
      }
      unsigned int town_slot=0;''')
# Only the diagnostic binary renders a matched room-only pair. No input or
# game tick between the two views. Retain the active lamp in both images.
sub('soulfu.c','      static int captured=0;', '''      static int captured=0;
      int stone_compare=qa_stone_pair && kz_region==7;
      if(stone_compare) {
          glPushAttrib(GL_ALL_ATTRIB_BITS);
          kz_region=0;
          room_draw(roombuffer);
          qa_image("stone-before.bmp");
          glPopAttrib();
          glDepthMask(GL_TRUE);
          display_clear_zbuffer();
          kz_region=7;
          qa_stone_pair=0;
      }''')
sub('soulfu.c','      if (compare) { qa_image("pilot.bmp"); captured=1; }','''      if (compare) { qa_image("pilot.bmp"); captured=1; }
      if (stone_compare)qa_image("stone-after.bmp");''')
# In an oblique reverse view the old alpha cut removed the arch only when
# the fade was complete. Use its front/back boundary for TOWN000 alone.
sub('charact.c','               character_data[79]<=64 && map_current_room<num_map_room &&',
    '               (character_data[79]<=64 || (kz_town_light && character_data[79]<192)) && map_current_room<num_map_room &&')
