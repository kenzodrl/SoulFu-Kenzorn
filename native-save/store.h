// Private Kenzorn v1 slots. Windows x64, little endian. No native pointers on disk.
// Included once by runsrc.c and independently by test_store.c.
#ifndef KZ_SAVE_STORE_H
#define KZ_SAVE_STORE_H
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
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
typedef struct { KzByte script[8], active, reserved, data[255]; } KzActor;
typedef struct { KzByte script[8], active, data[88], image[2][8]; } KzParticle;
typedef struct {
    KzByte magic[4], count, room;
    KzRoom map[255];
    KzByte players[4][2];
    KzActor actor[128];
    KzParticle particle[4096];
    KzByte camera[2], checksum[4];
} KzGame;

static uint16_t kz_word(const KzByte *p) { return p[0] | ((uint16_t)p[1]<<8); }

// CRC-32 detects accidental damage. The model does not authenticate the file.
static uint32_t kz_checksum(const KzGame *g) {
    const KzByte *p=(const KzByte *)g;
    static uint32_t table[256];
    if (!table[1]) {
        for (uint32_t n=0; n<256; n++) {
            uint32_t c=n;
            for (int b=0;b<8;b++) c=(c>>1)^((c&1)?0xedb88320u:0);
            table[n]=c;
        }
    }
    uint32_t crc=UINT32_MAX;
    for (size_t i=0;i<offsetof(KzGame,checksum);i++) crc=(crc>>8)^table[(crc^p[i])&255];
    return ~crc;
}

static void kz_seal(KzGame *g) {
    memcpy(g->magic,"KZS1",4);
    uint32_t crc=kz_checksum(g);
    memcpy(g->checksum,&crc,4);
}

static int kz_valid(const KzGame *g) {
    uint32_t crc;
    memcpy(&crc,g->checksum,4);
    if (memcmp(g->magic,"KZS1",4) || g->room>=g->count || crc!=kz_checksum(g)) return 0;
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
    }
    for (int i=0;i<4096;i++) {
        const KzParticle *p=&g->particle[i];
        if (p->active>1 || (p->active && !p->script[0])) return 0;
    }
    return players>0;
}

enum { KZ_ABSENT, KZ_VALID, KZ_DAMAGED, KZ_ERROR, KZ_BACKUP };
typedef int (*KzCheck)(const KzGame *);

static int kz_read(const char *path,KzGame *g,KzCheck resources) {
    FILE *f=fopen(path,"rb");
    if (!f) return errno==ENOENT ? KZ_ABSENT : KZ_ERROR;
    int exact=fread(g,1,sizeof *g,f)==sizeof *g && fgetc(f)==EOF;
    int error=ferror(f);
    if (fclose(f) || error) return KZ_ERROR;
    if (!exact || !kz_valid(g) || (resources && !resources(g))) return KZ_DAMAGED;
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

static int kz_store(const char *path,const KzGame *g,KzCheck resources) {
    if (!kz_valid(g) || (resources && !resources(g))) return 0;
    char bak[1100];
    if (strlen(path)+5>sizeof bak) return 0;
    snprintf(bak,sizeof bak,"%s.bak",path);
    KzGame *old=malloc(sizeof *old);
    if (!old) return 0;
    int state=kz_read(path,old,resources);
    // Never rotate a truncated or otherwise invalid file over a usable backup.
    int ok=state!=KZ_ERROR && (state!=KZ_VALID || kz_replace(bak,old));
    free(old);
    return ok && kz_replace(path,g);
}
#endif
