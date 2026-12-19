#define KZ_STORE_TEST
#include "store.h"
#include <assert.h>

static KzGame original, next, snapshot;
static int reject(const KzGame *g) { (void)g; return 0; }
static const char *slot="slot.dat";
static void damaged(size_t len, int extra) {
    FILE *f=fopen(slot,"wb");
    assert(f && fwrite(&next,1,len,f)==len);
    if (extra) fputc(1,f);
    assert(!fclose(f));
}
int main(void) {
    assert(kz_load(slot,&snapshot,NULL)==KZ_ABSENT);
    original.count=1;
    memcpy(original.map[0].name,"TOWN000",7);
    memset(original.map[0].properties+10,255,10);
    memset(original.players,255,8);
    memset(original.players[0],0,2);
    original.actor[0].reserved=original.actor[0].active=1;
    memcpy(original.actor[0].script,"CPLAYER",7);
    kz_seal(&original);
    assert(kz_store(slot,&original,NULL));
    assert(kz_load(slot,&snapshot,NULL)==KZ_VALID && !memcmp(&snapshot,&original,sizeof original));
    assert(kz_load(slot,&snapshot,reject)==KZ_DAMAGED);
    assert(!kz_store("absent/slot.dat",&original,NULL));
    next=original;
    next.actor[0].data[82]=77;
    assert(!kz_store(slot,&next,NULL));
    kz_seal(&next);
    kz_fail_replace=1;
    assert(!kz_store(slot,&next,NULL));
    assert(kz_read(slot,&snapshot,NULL)==KZ_VALID && !memcmp(&snapshot,&original,sizeof original));
    kz_fail_replace=0;
    assert(kz_store(slot,&next,NULL));
    assert(kz_load(slot,&snapshot,NULL)==KZ_VALID && !memcmp(&snapshot,&next,sizeof next));
    size_t cuts[]={0,1,6,44,offsetof(KzGame,players),offsetof(KzGame,actor),offsetof(KzGame,particle),sizeof next-1};
    for (size_t i=0;i<sizeof cuts/sizeof *cuts;i++) {
        damaged(cuts[i],0);
        assert(kz_load(slot,&snapshot,NULL)==KZ_BACKUP && !memcmp(&snapshot,&original,sizeof original));
    }
    damaged(sizeof next,1);
    assert(kz_load(slot,&snapshot,NULL)==KZ_BACKUP);
    assert(kz_store(slot,&next,NULL));
    assert(kz_read("slot.dat.bak",&snapshot,NULL)==KZ_VALID && !memcmp(&snapshot,&original,sizeof original));
    assert(!remove(slot));
    assert(kz_load(slot,&snapshot,NULL)==KZ_BACKUP);
    assert(!remove("slot.dat.bak"));
    next.actor[0].data[10]^=1; damaged(sizeof next,0);
    assert(kz_load(slot,&snapshot,NULL)==KZ_DAMAGED);
#define BAD(field,value) do { next=original; next.field=value; kz_seal(&next); assert(!kz_valid(&next)); } while(0)
    BAD(count,0); BAD(room,1); BAD(map[0].properties[10],77);
    BAD(players[0][0],128); BAD(actor[0].reserved,0); BAD(actor[0].script[0],0);
    BAD(particle[0].active,1); BAD(actor[0].active,2);
    remove(slot);
    printf("Storage tests passed (%zu bytes): round trip, corruption, bounds, backup, I/O and failed replacement\n",sizeof next);
}
