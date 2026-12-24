"""Compile and exercise the real map removal function without GL or scripts."""
from pathlib import Path
import subprocess,sys,tempfile
s=(Path(sys.argv[1])/'source/map.c').read_text(encoding='latin1')
a=s.index('void map_remove_room(void)\n')
fn=s[a:s.index('\n}',a)+2]
with tempfile.TemporaryDirectory() as folder:
    p=Path(folder)/'remove.c'
    p.write_text('''#include <assert.h>
#include <string.h>
#define repeat(i,n) for(i=0;i<(n);++i)
static unsigned short num_map_room;
static _Alignas(4) unsigned char map_room_data[8][40];
'''+fn+'''
int main(void) {
    for(int index=0;index<5;index++) {
        num_map_room=7;
        unsigned char *r=map_room_data[0];
        memset(map_room_data,255,sizeof map_room_data);
        for(int n=0;n<5;n++) {
            unsigned short dest=(index==n)?6:(n+1);
            memcpy(r+14+2*n,&dest,2);
            r[24+n]=n+7;
        }
        r[29]=31;
        r[30]=97;
        map_remove_room();
        assert(num_map_room==6);
        for(int n=0;n<5;n++){
            unsigned short dest;
            memcpy(&dest,r+14+2*n,2);
            assert(dest==(index==n?65535:(n+1)));
            assert(r[24+n]==(index==n?255:n+7));
        }
        assert(r[29]==(31 & ~(1<<index)));
        assert(r[30]==97);
    }
    num_map_room=0;
    map_remove_room();
    assert(num_map_room==0);
}''')
    exe=p.with_suffix('')
    subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-fno-strict-aliasing','-fsanitize=undefined','-fno-sanitize-recover=all',str(p),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print('5 door removals, adjacent walls, open flags, difficulty and empty map passed')
