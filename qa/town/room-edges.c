#include <assert.h>
#include <stdio.h>
#include <time.h>
#include "../../source/kz_room_edge_hash.h"
static void legacy(unsigned char *p,uint16_t a,uint16_t b,uint16_t c){
 uint16_t n=kz_edge_get(p);
 for(unsigned int j=0;j<n;++j){
  unsigned char *q=p+2+j*8;uint16_t x=kz_edge_get(q),y=kz_edge_get(q+2);
  if((a==x&&b==y)||(a==y&&b==x)){kz_edge_put(q+6,c);return;}
 }
 unsigned char *q=p+2+8u*n;kz_edge_put(q,a);kz_edge_put(q+2,b);kz_edge_put(q+4,c);kz_edge_put(q+6,c);kz_edge_put(p,(uint16_t)(n+1));
}
int main(void){
 unsigned char *a=calloc(1,2+8*65536u),*b=calloc(1,2+8*65536u);
 kz_room_edge_entry *h=calloc(KZ_EDGE_SLOTS,sizeof *h);
 assert(a&&b&&h);
 uint32_t seed=1;
 for(unsigned int i=0;i<9000;++i){
  seed=1664525u*seed+1013904223u;uint16_t x=(seed>>16)%300;
  seed=1664525u*seed+1013904223u;uint16_t y=(seed>>16)%300;
  legacy(a,x,y,i);kz_room_edge_add(h,b,x,y,i);
  if(!(i%8)){legacy(a,y,x,i+1);kz_room_edge_add(h,b,y,x,i+1);}
 }
 assert(!memcmp(a,b,2+8*65536u));
 memset(b,0,2+8*65536u);memset(h,0,KZ_EDGE_SLOTS*sizeof *h);
 clock_t start=clock();
 for(unsigned int i=0;i<65536u;++i)kz_room_edge_add(h,b,0,(uint16_t)i,42);
 assert(kz_edge_get(b)==0);
 assert(!h[0].index_plus_one);
 kz_room_edge_add(h,b,11,22,33);assert(kz_edge_get(b)==1);
 kz_room_edge_add(h,b,22,11,44);
 assert(kz_edge_get(b)==1&&kz_edge_get(b+2)==11&&kz_edge_get(b+4)==22&&kz_edge_get(b+6)==33&&kz_edge_get(b+8)==44);
 printf("PASS legacy exact 9000 random operations, reversed edges, legacy wrap; 65536 edges %.2f ms\n",1000.0*(clock()-start)/CLOCKS_PER_SEC);
 free(a);free(b);free(h);return 0;
}
