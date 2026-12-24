/* Sparse unordered edge lookup for large rooms' optional volumetric shadows.
 * Preserve the original edge insertion order and first/last check-vertices,
 * including legacy 16-bit counter wrap. The on-disk/runtime layout is unchanged. */
#ifndef KZ_ROOM_EDGE_HASH_H
#define KZ_ROOM_EDGE_HASH_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define KZ_EDGE_SLOTS 131072u
typedef struct { uint32_t key, index_plus_one; } kz_room_edge_entry;
static uint16_t kz_edge_get(const unsigned char *p) { uint16_t n; memcpy(&n,p,2); return n; }
static void kz_edge_put(unsigned char *p,uint16_t n) { memcpy(p,&n,2); }
static void kz_room_edge_add(kz_room_edge_entry *table,unsigned char *data,
                            uint16_t a,uint16_t b,uint16_t check)
{
    uint32_t key = a <= b ? ((uint32_t)a << 16)|b : ((uint32_t)b << 16)|a;
    uint32_t mix = key;
    uint16_t n;
    unsigned char *out;
    mix ^= mix >> 16; mix *= UINT32_C(0x7feb352d);
    mix ^= mix >> 15; mix *= UINT32_C(0x846ca68b); mix ^= mix >> 16;
    mix &= KZ_EDGE_SLOTS-1;
    while(table[mix].index_plus_one) {
        if(table[mix].key==key) {
            out=data+2+8u*(table[mix].index_plus_one-1u);
            kz_edge_put(out+6,check);
            return;
        }
        mix=(mix+1u)&(KZ_EDGE_SLOTS-1);
    }
    n=kz_edge_get(data);
    out=data+2+8u*n;
    kz_edge_put(out,a);kz_edge_put(out+2,b);
    kz_edge_put(out+4,check);kz_edge_put(out+6,check);
    table[mix].key=key;table[mix].index_plus_one=(uint32_t)n+1;
    n=(uint16_t)(n+1u);kz_edge_put(data,n);
    /* At wrap the legacy scanner considers the list empty again. */
    if(!n) memset(table,0,KZ_EDGE_SLOTS*sizeof *table);
}
#endif
