"""Restrict the color pilot to the first town mesh. No changes to game assets."""
from pathlib import Path
import shutil,sys
src=Path(sys.argv[1])/'source'
shutil.copyfile(Path(__file__).with_name('kz_light.h'),src/'kz_light.h')
r=src/'room.c'
s=r.read_text(encoding='latin1')
pos=s.index('void room_draw(unsigned char* data)\n')
s=s[:pos]+'#include "kz_light.h"\n'+s[pos:]
before='''                            color_temp[0] = light;
                            color_temp[1] = light;
                            color_temp[2] = light;'''
assert s[pos:].count(before)==2
s=s[:pos]+s[pos:].replace(before,'''                            if (kz_town_light && !(flags & ROOM_TEXTURE_FLAG_PAPERDOLL)) {
                                kz_daylight(color_temp,light);
                            } else {
                                color_temp[0] = color_temp[1] = color_temp[2] = light;
                            }''',1)
r.write_text(s,encoding='latin1')
p=src/'soulfu.c'
s=p.read_text(encoding='latin1')
anchor='      room_draw(roombuffer);'
assert s.count(anchor)==1
s=s.replace(anchor,'''      unsigned int town_slot=0;
      if (map_current_room<num_map_room) memcpy(&town_slot,map_room_data[map_current_room],4);
      kz_town_light=town_slot && town_slot<=(unsigned)sdf_num_files &&
                    !memcmp(sdf_index+16*(town_slot-1)+8,"TOWN000",8);
#ifdef KZ_COMPARE_LIGHT
      static int captured=0;
      int compare=kz_town_light && !captured && !getenv("KZ_RELOAD") && main_game_frame>=65;
      if (compare) {
          glPushAttrib(GL_ALL_ATTRIB_BITS);
          kz_town_light=0;
          room_draw(roombuffer);
          qa_image("reference.bmp");
          glPopAttrib();
          glDepthMask(GL_TRUE);
          display_clear_zbuffer();
          kz_town_light=1;
      }
#endif
      room_draw(roombuffer);
#ifdef KZ_COMPARE_LIGHT
      if (compare) { qa_image("pilot.bmp"); captured=1; }
#endif''')
p.write_text(s,encoding='latin1')
