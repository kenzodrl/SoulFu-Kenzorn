// Private Kenzorn slots. Windows x64, little endian. No native pointers on disk.
// KZS3 adds an explicit four-byte forest quest after the KZS2 camera.
// KZS2 adds the high byte of each item slot (actor bytes 224..248). KZS1 files
// from v0.36.0 and earlier still load: their item IDs all fit in one byte.
// Included once by runsrc.c and independently by test_store.c.
#ifndef KZ_SAVE_STORE_H
#define KZ_SAVE_STORE_H
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include "forestquest.h"
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <windows.h>
#else
#include <unistd.h>
#endif

typedef unsigned char KzByte;
typedef struct { KzByte name[8], properties[36]; } KzRoom;
enum { KZ_ITEM_FIRST=224, KZ_ITEM_SLOTS=25 };
typedef struct { KzByte script[8], active, reserved, data[255], item_high[KZ_ITEM_SLOTS]; } KzActor;
typedef struct { KzByte script[8], active, reserved, data[255]; } KzActor1;
typedef struct { KzByte script[8], active, data[88], image[2][8]; } KzParticle;
typedef struct {
    KzByte magic[4], count, room;
    KzRoom map[255];
    KzByte players[4][2];
    KzActor actor[128];
    KzParticle particle[4096];
    KzByte camera[2];
    KzForestQuest forest;
    KzByte checksum[4];
} KzGame;

typedef struct {
    KzByte magic[4], count, room;
    KzRoom map[255];
    KzByte players[4][2];
    KzActor actor[128];
    KzParticle particle[4096];
    KzByte camera[2], checksum[4];
} KzGame2;

typedef struct {
    KzByte magic[4], count, room;
    KzRoom map[255];
    KzByte players[4][2];
    KzActor1 actor[128];
    KzParticle particle[4096];
    KzByte camera[2], checksum[4];
} KzGame1;
// Byte arrays only, so neither layout has padding.
_Static_assert(sizeof(KzGame1)==508008 && sizeof(KzGame2)==511208 && sizeof(KzGame)==511212 && sizeof(KzForestQuest)==4,"save layouts are frozen");
_Static_assert(offsetof(KzGame,forest)==offsetof(KzGame2,checksum),"KZS2 prefix unchanged");

static uint16_t kz_word(const KzByte *p) { return p[0] | ((uint16_t)p[1]<<8); }

// CRC-32 detects accidental damage. The model does not authenticate the file.
static uint32_t kz_crc(const void *data,size_t size) {
    const KzByte *p=data;
    static uint32_t table[256];
    if (!table[1]) {
        for (uint32_t n=0; n<256; n++) {
            uint32_t c=n;
            for (int b=0;b<8;b++) c=(c>>1)^((c&1)?0xedb88320u:0);
            table[n]=c;
        }
    }
    uint32_t crc=UINT32_MAX;
    for (size_t i=0;i<size;i++) crc=(crc>>8)^table[(crc^p[i])&255];
    return ~crc;
}
static uint32_t kz_checksum(const KzGame *g) { return kz_crc(g,offsetof(KzGame,checksum)); }

static void kz_seal(KzGame *g) {
    memcpy(g->magic,"KZS3",4);
    uint32_t crc=kz_checksum(g);
    memcpy(g->checksum,&crc,4);
}

static int kz_valid(const KzGame *g) {
    uint32_t crc;
    memcpy(&crc,g->checksum,4);
    if (memcmp(g->magic,"KZS3",4) || g->room>=g->count || crc!=kz_checksum(g) || !kz_forest_valid(&g->forest)) return 0;
    // An active quest belongs only to a campaign with the four unique
    // authored rooms. Older/nonforest saves always migrate to zero stages.
    if(g->forest.stage[0]||g->forest.stage[1]||g->forest.stage[2]||g->forest.awakened){
        static const char *names[4]={"JUNGLE01","JUNGLE03","JUNGLE10","JUNGBOS1"};
        for(int k=0;k<4;k++){
            int found=0;for(int n=0;n<g->count;n++)if(!memcmp(g->map[n].name,names[k],8))found++;
            if(found!=1)return 0;
        }
    }
    for (int n=0;n<g->count;n++) {
        if (!g->map[n].name[0]) return 0;
        for (int d=0;d<5;d++) {
            int dest=kz_word(g->map[n].properties+10+2*d);
            if (dest!=65535 && dest>=g->count) return 0;
        }
    }
    int players=0;
    for (int i=0;i<4;i++) {
        int id=kz_word(g->players[i]);
        if (id==65535) continue;
        if (id>=128 || !g->actor[id].reserved) return 0;
        for(int j=0;j<i;j++) if(kz_word(g->players[j])==id) return 0;
        players++;
    }
    for (int i=0;i<128;i++) {
        const KzActor *a=&g->actor[i];
        if (a->active>1 || (a->reserved>1 && a->reserved!=255) || ((a->active||a->reserved) && !a->script[0])) return 0;
        // Actor bytes 240 and 241 are colors, not items.
        if (a->item_high[16] || a->item_high[17]) return 0;
    }
    for (int i=0;i<4096;i++) {
        const KzParticle *p=&g->particle[i];
        if (p->active>1 || (p->active && !p->script[0])) return 0;
    }
    return players>0;
}

enum { KZ_ABSENT, KZ_VALID, KZ_DAMAGED, KZ_ERROR, KZ_BACKUP };
typedef int (*KzCheck)(const KzGame *);

// A v1 file is checked against its own checksum before any field moves.
static int kz_upgrade(KzGame *g,const KzGame1 *old) {
    uint32_t crc;
    memcpy(&crc,old->checksum,4);
    if (memcmp(old->magic,"KZS1",4) || crc!=kz_crc(old,offsetof(KzGame1,checksum))) return 0;
    memset(g,0,sizeof *g);
    g->count=old->count;
    g->room=old->room;
    memcpy(g->map,old->map,sizeof g->map);
    memcpy(g->players,old->players,sizeof g->players);
    for (int i=0;i<128;i++) memcpy(&g->actor[i],&old->actor[i],sizeof old->actor[i]);
    memcpy(g->particle,old->particle,sizeof g->particle);
    // Unused in v1. It holds the high byte of a dropped item from v2 on.
    for (int i=0;i<4096;i++) g->particle[i].data[85]=0;
    memcpy(g->camera,old->camera,2);
    kz_seal(g);
    return 1;
}

// Import a KZS2 file only after verifying its original CRC. Its complete
// prefix (map, players, actors, particles, camera) is kept byte-identical.
static int kz_upgrade2(KzGame *g,const KzGame2 *old) {
    uint32_t crc;memcpy(&crc,old->checksum,4);
    if(memcmp(old->magic,"KZS2",4)||crc!=kz_crc(old,offsetof(KzGame2,checksum)))return 0;
    memset(g,0,sizeof *g);
    memcpy(g,old,offsetof(KzGame2,checksum));
    kz_seal(g);
    return 1;
}

static int kz_version(const char *path) {
    KzByte magic[4];
    FILE *f=fopen(path,"rb");
    if (!f) return 0;
    int ok=fread(magic,1,4,f)==4 && !memcmp(magic,"KZS",3);
    fclose(f);
    return ok ? magic[3]-'0' : 0;
}

static int kz_read(const char *path,KzGame *g,KzCheck resources) {
    FILE *f=fopen(path,"rb");
    if (!f) return errno==ENOENT ? KZ_ABSENT : KZ_ERROR;
    size_t size=fread(g,1,sizeof *g,f);
    int more=fgetc(f)!=EOF;
    int error=ferror(f);
    if (fclose(f) || error) return KZ_ERROR;
    if (!more && size==sizeof(KzGame1)) {
        KzGame1 *old=malloc(sizeof *old);
        if (!old) return KZ_ERROR;
        memcpy(old,g,sizeof *old);
        int ok=kz_upgrade(g,old);
        free(old);
        if (!ok) return KZ_DAMAGED;
    } else if(!more && size==sizeof(KzGame2)) {
        KzGame2 *old=malloc(sizeof *old);
        if(!old)return KZ_ERROR;
        memcpy(old,g,sizeof *old);
        int ok=kz_upgrade2(g,old);free(old);
        if(!ok)return KZ_DAMAGED;
    } else if (more || size!=sizeof *g) return KZ_DAMAGED;
    if (!kz_valid(g) || (resources && !resources(g))) return KZ_DAMAGED;
    return KZ_VALID;
}

static int kz_load(const char *path,KzGame *g,KzCheck resources) {
    int result=kz_read(path,g,resources);
    if (result==KZ_VALID) return result;
    char bak[1100];
    if (strlen(path)+5>sizeof bak) return KZ_ERROR;
    snprintf(bak,sizeof bak,"%s.bak",path);
    int previous=kz_read(bak,g,resources);
    if (previous==KZ_VALID) return KZ_BACKUP;
    return result==KZ_ABSENT ? previous : result;
}

#ifdef KZ_STORE_TEST
static int kz_fail_replace;
#endif

static int kz_replace(const char *path,const KzGame *g) {
    char tmp[1120];
    if (strlen(path)+24>sizeof tmp) return 0;
    // Exclusive open prevents overlapping writers from truncating each other's files.
#ifdef _WIN32
    snprintf(tmp,sizeof tmp,"%s.%lu.tmp",path,(unsigned long)GetCurrentProcessId());
    int fd=_open(tmp,_O_CREAT|_O_EXCL|_O_WRONLY|_O_BINARY,_S_IREAD|_S_IWRITE);
    if (fd<0) return 0;
    FILE *f=_fdopen(fd,"wb");
    if (!f) { _close(fd); remove(tmp); return 0; }
#else
    snprintf(tmp,sizeof tmp,"%s.%ld.tmp",path,(long)getpid());
    FILE *f=fopen(tmp,"wbx");
#endif
    if (!f) return 0;
    int ok=fwrite(g,1,sizeof *g,f)==sizeof *g && fflush(f)==0;
#ifdef _WIN32
    if (ok) ok=_commit(_fileno(f))==0;
#else
    if (ok) ok=fsync(fileno(f))==0;
#endif
    if (fclose(f)) ok=0;
    KzGame *check=malloc(sizeof *check);
    ok=ok && check && kz_read(tmp,check,NULL)==KZ_VALID && !memcmp(check,g,sizeof *g);
    free(check);
#ifdef KZ_STORE_TEST
    if (kz_fail_replace && !strstr(path,".bak")) ok=0;
#endif
#ifdef _WIN32
    if (ok) ok=MoveFileExA(tmp,path,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
#else
    if (ok) ok=rename(tmp,path)==0;
#endif
    if (!ok) remove(tmp);
    return ok;
}

// Before migrating a legacy slot, preserve its original bytes in .v1/.v2.
// Reading never writes. An existing recovery copy is never replaced.
static int kz_keep_legacy(const char *path,int version) {
    char keep[1100],tmp[1120];
    if (strlen(path)+4>sizeof keep) return 0;
    snprintf(keep,sizeof keep,"%s.v%d",path,version);
    FILE *f=fopen(keep,"rb");
    if (f) return fclose(f)==0;
    if (errno!=ENOENT || !(f=fopen(path,"rb"))) return 0;
    size_t size=version==1?sizeof(KzGame1):sizeof(KzGame2);
    KzByte *old=malloc(size);
    int ok=old && fread(old,1,size,f)==size && fgetc(f)==EOF;
    fclose(f);
    snprintf(tmp,sizeof tmp,"%s.tmp",keep);
    f=ok ? fopen(tmp,"wb") : NULL;
    ok=f && fwrite(old,1,size,f)==size;
    if (f && fclose(f)) ok=0;
    free(old);
    if (ok) ok=rename(tmp,keep)==0;
    if (!ok) remove(tmp);
    return ok;
}

static int kz_store(const char *path,const KzGame *g,KzCheck resources) {
    if (!kz_valid(g) || (resources && !resources(g))) return 0;
    char bak[1100];
    if (strlen(path)+5>sizeof bak) return 0;
    snprintf(bak,sizeof bak,"%s.bak",path);
    KzGame *old=malloc(sizeof *old);
    if (!old) return 0;
    int state=kz_read(path,old,resources);
    // Never rotate a truncated or otherwise invalid file over a usable backup.
    int version=kz_version(path);
    int ok=state!=KZ_ERROR && (state!=KZ_VALID || (version!=1 && version!=2) || kz_keep_legacy(path,version)) &&
           (state!=KZ_VALID || kz_replace(bak,old));
    free(old);
    return ok && kz_replace(path,g);
}
#endif
