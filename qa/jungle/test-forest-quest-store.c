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
static KzGame1 legacy(const KzGame *g) {
    KzGame1 old;
    memset(&old,0,sizeof old);
    memcpy(old.magic,"KZS1",4);
    old.count=g->count;old.room=g->room;
    memcpy(old.map,g->map,sizeof old.map);
    memcpy(old.players,g->players,sizeof old.players);
    for(int i=0;i<128;i++)memcpy(&old.actor[i],&g->actor[i],sizeof old.actor[i]);
    memcpy(old.particle,g->particle,sizeof old.particle);
    memcpy(old.camera,g->camera,2);
    uint32_t crc=kz_crc(&old,offsetof(KzGame1,checksum));
    memcpy(old.checksum,&crc,4);
    return old;
}
static void put(const char *path,const void *data,size_t size) {
    FILE *f=fopen(path,"wb");
    assert(f && fwrite(data,1,size,f)==size && !fclose(f));
}
static int same(const char *path,const void *data,size_t size) {
    static KzByte read[sizeof(KzGame)+1];
    FILE *f=fopen(path,"rb");
    if(!f)return 0;
    size_t n=fread(read,1,sizeof read,f);
    fclose(f);
    return n==size && !memcmp(read,data,size);
}
// Files from v0.36.0 and earlier, and the high item bytes of the new layout.
static void items(void) {
    static KzGame game,got;
    static KzGame1 old,later;
    char keep[]="slot.dat.v1",bak[]="slot.dat.bak";
    remove(slot);remove(bak);remove(keep);
    game=original;
    // Every byte of the actor record matters, so none may shift.
    for(int i=0;i<255;i++)game.actor[0].data[i]=(KzByte)(i*7+3);
    for(int i=0;i<16;i++)game.actor[0].data[224+i]=(KzByte)(i*17);
    game.particle[9].active=1;memcpy(game.particle[9].script,"PDROP",5);
    game.particle[9].data[74]=255;
    kz_seal(&game);
    old=legacy(&game);
    old.particle[9].data[85]=0x5A; // Unused then: garbage must not become an ID.
    uint32_t crc=kz_crc(&old,offsetof(KzGame1,checksum));memcpy(old.checksum,&crc,4);
    put(slot,&old,sizeof old);
    assert(kz_version(slot)==1 && kz_load(slot,&got,NULL)==KZ_VALID && !memcmp(&got,&game,sizeof game));
    assert(same(slot,&old,sizeof old) && !same(keep,&old,sizeof old)); // Reading writes nothing.
    // A v1 file is refused when damaged, cut, extended or relabelled.
    for(size_t at=0;at<sizeof old;at+=4999) {
        KzGame1 bad=old;
        ((KzByte *)&bad)[at]^=1;
        put(slot,&bad,sizeof bad);
        assert(kz_load(slot,&got,NULL)==KZ_DAMAGED);
    }
    put(slot,&old,sizeof old-1);assert(kz_load(slot,&got,NULL)==KZ_DAMAGED);
    put(slot,&game,sizeof old);assert(kz_load(slot,&got,NULL)==KZ_DAMAGED);  // current cut to v1 size.
    static KzGame wide;memset(&wide,0,sizeof wide);memcpy(&wide,&old,sizeof old);
    put(slot,&wide,sizeof wide);assert(kz_load(slot,&got,NULL)==KZ_DAMAGED); // v1 padded to current size.
    // The first save keeps the v1 bytes. Later saves never touch that copy.
    put(slot,&old,sizeof old);
    next=game;next.actor[0].item_high[0]=1;next.actor[0].item_high[24]=15;next.particle[9].data[85]=1;kz_seal(&next);
    kz_fail_replace=1;
    assert(!kz_store(slot,&next,NULL) && same(slot,&old,sizeof old));
    kz_fail_replace=0;
    assert(kz_store(slot,&next,NULL) && kz_version(slot)==3 && same(keep,&old,sizeof old));
    assert(kz_read(slot,&got,NULL)==KZ_VALID && got.actor[0].item_high[0]==1 && got.actor[0].item_high[24]==15 && got.particle[9].data[85]==1);
    assert(kz_read(bak,&got,NULL)==KZ_VALID && !memcmp(&got,&game,sizeof game));
    later=old;later.camera[0]^=1;crc=kz_crc(&later,offsetof(KzGame1,checksum));memcpy(later.checksum,&crc,4);
    put(slot,&later,sizeof later);
    assert(kz_store(slot,&next,NULL) && same(keep,&old,sizeof old));
    // A v1 backup still rescues a broken slot.
    put(slot,"x",1);put(bak,&old,sizeof old);
    assert(kz_load(slot,&got,NULL)==KZ_BACKUP && !memcmp(&got,&game,sizeof game));
    // High bytes over the color bytes, and versions we do not know.
    for(int n=16;n<18;n++) {
        next=game;next.actor[0].item_high[n]=1;kz_seal(&next);
        assert(!kz_valid(&next) && !kz_store(slot,&next,NULL));
    }
    next=game;memcpy(next.magic,"KZS4",4);crc=kz_checksum(&next);memcpy(next.checksum,&crc,4);
    remove(bak);put(slot,&next,sizeof next);
    assert(kz_load(slot,&got,NULL)==KZ_DAMAGED && kz_version(slot)==4 && same(slot,&next,sizeof next));
    remove(slot);remove(bak);remove(keep);
    puts("Save format tests passed: v1 import byte for byte, v1 copy kept once, high item bytes, unknown versions");
}

// Additional exact KZS2 wire-format regression and explicit forest state.
static void forest(void){
    static KzGame game,loaded,bad;
    static KzGame2 v2,corrupt;
    remove(slot);remove("slot.dat.bak");remove("slot.dat.v2");
    game=original;
    game.count=2;memcpy(game.map[1].name,"JUNGSHRN",8);memset(game.map[1].properties+10,255,10);game.map[1].properties[28]|=3;
    memcpy(game.map[0].name,"JUNGBOS0",8);game.map[0].properties[29]|=8; // exact historical Jaguar gate mask
    game.actor[0].item_high[0]=1;game.actor[0].item_high[24]=15;
    game.particle[3].active=1;memcpy(game.particle[3].script,"PDROP",5);game.particle[3].data[85]=9;
    kz_seal(&game);
    memset(&v2,0,sizeof v2);memcpy(&v2,&game,offsetof(KzGame2,checksum));memcpy(v2.magic,"KZS2",4);
    uint32_t crc=kz_crc(&v2,offsetof(KzGame2,checksum));memcpy(v2.checksum,&crc,4);
    put(slot,&v2,sizeof v2);
    assert(kz_version(slot)==2 && kz_read(slot,&loaded,NULL)==KZ_VALID && !memcmp(&loaded,&game,sizeof game));
    assert(!kz_forest_compassion_mark(&loaded.forest,loaded.map[1].properties[28]));
    assert(same(slot,&v2,sizeof v2) && !same("slot.dat.v2",&v2,sizeof v2));
    corrupt=v2;corrupt.actor[0].data[15]^=1;put(slot,&corrupt,sizeof corrupt);assert(kz_read(slot,&loaded,NULL)==KZ_DAMAGED);
    put(slot,&v2,sizeof v2-1);assert(kz_read(slot,&loaded,NULL)==KZ_DAMAGED);
    put(slot,&v2,sizeof v2);
    kz_fail_replace=1;assert(!kz_store(slot,&game,NULL)&&same(slot,&v2,sizeof v2));kz_fail_replace=0;
    assert(kz_store(slot,&game,NULL)&&kz_version(slot)==3&&same("slot.dat.v2",&v2,sizeof v2));
    assert(kz_read("slot.dat.bak",&loaded,NULL)==KZ_VALID&&!memcmp(&loaded,&game,sizeof game));
    const char *names[]={"JUNGLE01","JUNGLE03","JUNGLE10","JUNGBOS1","JUNGBOS0","JUNGSHRN"};
    game.count=6;game.room=2;
    for(int i=0;i<6;i++){memcpy(game.map[i].name,names[i],8);memset(game.map[i].properties+10,255,10);}
    game.map[4].properties[29]|=8;game.map[5].properties[28]|=3;
    game.forest.stage[0]=1;game.forest.stage[1]=2;game.forest.stage[2]=3;game.forest.awakened=0;
    kz_seal(&game);assert(kz_store(slot,&game,NULL)&&kz_load(slot,&loaded,NULL)==KZ_VALID&&!memcmp(&loaded,&game,sizeof game));
    bad=game;bad.forest.stage[0]=4;kz_seal(&bad);assert(!kz_valid(&bad));
    bad=game;bad.forest.awakened=1;kz_seal(&bad);assert(!kz_valid(&bad));
    bad=game;memcpy(bad.map[0].name,"JUNGLE03",8);kz_seal(&bad);assert(!kz_valid(&bad));
    game.forest.stage[0]=game.forest.stage[1]=3;game.forest.awakened=1;kz_seal(&game);
    assert(kz_store(slot,&game,NULL)&&kz_read(slot,&loaded,NULL)==KZ_VALID&&!memcmp(&loaded,&game,sizeof game));
    game.forest.awakened=2;kz_seal(&game);
    assert(kz_store(slot,&game,NULL)&&kz_read(slot,&loaded,NULL)==KZ_VALID&&!memcmp(&loaded,&game,sizeof game));
    assert(!kz_forest_compassion_mark(&loaded.forest,loaded.map[5].properties[28])); // old KZS3 visited empty shrine
    assert(!kz_forest_compassion_mark(&loaded.forest,0) && !kz_forest_compassion_mark(&loaded.forest,2));
    game.map[5].properties[28]=(game.map[5].properties[28]&~3u)|1u;kz_seal(&game);
    assert(kz_store(slot,&game,NULL)&&kz_read(slot,&loaded,NULL)==KZ_VALID&&!memcmp(&loaded,&game,sizeof game));
    assert(kz_forest_compassion_mark(&loaded.forest,loaded.map[5].properties[28]));
    puts("PASS old empty shrine 11 not claimed, explicit 01 survives exact KZS3; old KZS1/2 zero quest cannot claim.");
    bad=game;bad.forest.awakened=3;kz_seal(&bad);assert(!kz_valid(&bad));
    bad=game;bad.forest.stage[1]=2;kz_seal(&bad);assert(!kz_valid(&bad));
    assert(same("slot.dat.v2",&v2,sizeof v2));
    remove(slot);remove("slot.dat.bak");remove("slot.dat.v2");
    puts("PASS KZS2 exact migration/CRC/legacy recovery copy, all explicit quest stages, invalid states and awakening and terminal defeat persistence, independent Jaguar record11 old mask.");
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
    size_t cuts[]={0,1,6,44,offsetof(KzGame,players),offsetof(KzGame,actor),offsetof(KzGame,actor)+offsetof(KzActor,item_high),offsetof(KzGame,particle),sizeof(KzGame1),sizeof next-1};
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
    items();
    forest();
    remove(slot);
    printf("Storage tests passed (%zu bytes): round trip, corruption, bounds, backup, I/O and failed replacement\n",sizeof next);
}
