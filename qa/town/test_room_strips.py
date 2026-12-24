"""Compile the actual current stripper functions and compare fast-room bytes."""
from pathlib import Path
import subprocess, tempfile
root=Path(__file__).resolve().parents[2]
source=(root/'source/dcodeddd.c').read_text()
start=source.index('// Single-threaded room compilation scratch.')
end=source.index('//-----------------------------------------------------------------------------------------------\nvoid ddd_strip_fan_geometry',start)
prefix=r'''#include <stdio.h>
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define TRUE 1
#define FALSE 0
#define USED_TEMPORARY 2
#define USED_PERMANENT 1
#define repeat(i,n) for(i=0;i<(n);i++)
#include "kz_room_neighbors.h"
'''
harness=r'''static void run(unsigned short count, int mode, int compare) {
    unsigned char *a=calloc(count,32), *b=calloc(count,32);
    unsigned char *out1=calloc(count,20), *out2=calloc(count,20);
    assert(a&&b&&out1&&out2);
    for(unsigned int i=0;i<count;i++) {
        unsigned int cell=i/2;
        uint16_t v[3];
        if(mode==0){v[0]=(3*i)%65531;v[1]=(3*i+1)%65531;v[2]=(3*i+2)%65531;}
        else{v[0]=cell;v[1]=(i%2)?cell+257:cell+1;v[2]=(i%2)?cell+258:cell+257;}
        for(int n=0;n<8;n++)kz_room_neighbor_write(a+i*32+2+2*n,65535);
        for(int k=0;k<3;k++){kz_room_neighbor_write(a+i*32+18+2*k,v[k]);kz_room_neighbor_write(a+i*32+24+2*k,mode==2 ? (uint16_t)(v[k]+i%5):v[k]);}
        a[i*32+30]=mode==2 ? i%8 : 0;
    }
    if(mode)assert(kz_room_fill_neighbors(a,count));
    memcpy(b,a,count*32);
    unsigned char *p=out1,*q=out2;
    clock_t t=clock(); if(compare)for(unsigned i=0;i<count;i++)while(!(a[i*32+31]&USED_PERMANENT))p=ddd_create_strip(a,p,i,count);
    double oldms=(clock()-t)*1000.0/CLOCKS_PER_SEC;
    t=clock();ddd_prepare_room_strips(b,count);
    for(unsigned i=0;i<count;i++)while(!(b[i*32+31]&USED_PERMANENT))q=ddd_create_room_strip(b,q,i,count);
    double newms=(clock()-t)*1000.0/CLOCKS_PER_SEC;
    if(compare){assert(p-out1==q-out2);assert(!memcmp(out1,out2,p-out1+1));assert(!memcmp(a,b,count*32));}
    printf("PASS count=%u mode=%d old=%.2fms new=%.2fms output=%td %s\n",count,mode,oldms,newms,q-out2,compare?"byte-identical":"large stress");fflush(stdout);
    free(a);free(b);free(out1);free(out2);
}
int main(){for(int mode=0;mode<3;mode++){run(127,mode,1);run(128,mode,1);run(6000,mode,1);}run(65501,0,0);run(65501,1,0);run(65501,2,0);return 0;}
'''
with tempfile.TemporaryDirectory() as temp:
    c=Path(temp)/'test.c'; exe=Path(temp)/'test'
    c.write_text(prefix+source[start:end]+harness)
    subprocess.run(['gcc','-O0','-I',str(root/'source'),str(c),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
