"""During regeneration wall IDs are bytes, including the fifth entry."""
import sys
from pathlib import Path
p=Path(sys.argv[1])/'source/map.c'
s=p.read_text(encoding='latin1')
old='*((unsigned short*) (map_room_data[i]+j+24)) = 255;'
assert s.count(old)==1
s=s.replace(old,'''// Wall IDs occupy 24..28. Byte 29 is the door-open bitset.
                    map_room_data[i][24+j] = 255;
                    map_room_data[i][29] &= (unsigned char)~(1u << j);''')
p.write_text(s,encoding='latin1')
