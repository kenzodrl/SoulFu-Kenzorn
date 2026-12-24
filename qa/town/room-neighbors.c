#include <stdio.h>
#include <assert.h>
#include <time.h>
#include "../../source/kz_room_neighbors.h"
static void old(unsigned char *d, unsigned n) {
  for(unsigned i=0;i<n;i++) {
    uint16_t v[3]; for(unsigned k=0;k<3;k++)v[k]=kz_room_neighbor_read(d+32*i+18+2*k);
    for(unsigned j=0;j<i;j++) {
      unsigned match=0;
      for(unsigned m=0;m<3;m++) {
        uint16_t x=kz_room_neighbor_read(d+32*j+18+2*m);
        if(x==v[0]||x==v[1]||x==v[2])match++;
      }
      if(match>1){kz_room_neighbor_append(d+32*j,i);kz_room_neighbor_append(d+32*i,j);}
    }
  }
}
static unsigned char *newmesh(unsigned n) {
  unsigned char *p=calloc(n,32);assert(p);
  for(unsigned i=0;i<n;i++) for(unsigned j=0;j<8;j++)kz_room_neighbor_write(p+32*i+2+2*j,65535);
  return p;
}
static void check(unsigned n,unsigned vertices,unsigned seed) {
  unsigned char *a=newmesh(n),*b=malloc(n*32);assert(b);srand(seed);
  for(unsigned i=0;i<n;i++)for(unsigned k=0;k<3;k++)kz_room_neighbor_write(a+32*i+18+2*k,rand()%vertices);
  memcpy(b,a,n*32);old(a,n);assert(kz_room_fill_neighbors(b,n));assert(!memcmp(a,b,n*32));free(a);free(b);
}
int main(void) {
  for(unsigned s=0;s<100;s++)check(200,2+s%63,s);
  check(600,1,11);check(1200,65536,42);check(2048,128,73);
  const unsigned n=65535;
  unsigned char *p=newmesh(n);
  for(unsigned i=0;i<n;i++){
    unsigned cell=i/2;
    uint16_t v0=cell, v1=cell+1, v2=cell+257, v3=cell+258;
    kz_room_neighbor_write(p+32*i+18,v0);
    kz_room_neighbor_write(p+32*i+20,(i%2)?v2:v1);
    kz_room_neighbor_write(p+32*i+22,(i%2)?v3:v2);
  }
  clock_t start=clock();
  assert(kz_room_fill_neighbors(p,n));
  double ms=(clock()-start)*1000.0/CLOCKS_PER_SEC;
  assert(kz_room_neighbor_read(p)>0);
  printf("PASS 103 byte-exact reference meshes; 65535 triangles in %.2f ms CPU\n",ms);
  free(p);return 0;
}
