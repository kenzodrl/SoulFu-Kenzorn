// Unit test of items.h on records laid out like the engine's.
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#define MAX_ITEM_TYPE 4096
#define KZ_ITEM_HIGH 616
#define CHARACTER_SIZE 648
#define WINDOW_SIZE 648
#define PARTICLE_SIZE 88
#define MAX_CHARACTER 128
#define MAX_WINDOW 64
#define MAX_PARTICLE 4096
static unsigned char main_character_data[MAX_CHARACTER][CHARACTER_SIZE];
static unsigned char main_window_data[MAX_WINDOW][WINDOW_SIZE];
static unsigned char main_particle_data[MAX_PARTICLE][PARTICLE_SIZE];
static unsigned char *item_type_script[MAX_ITEM_TYPE];
static unsigned short item_type_family[MAX_ITEM_TYPE];
static int logged;
static void log_message(const char *format,...) { (void)format; logged++; }
#include "items.h"

static const int bag_and_worn[]={224,225,226,227,228,229,230,231,232,233,234,235,236,237,238,239,242,243,244,245,246,247,248};
enum { WORN=sizeof bag_and_worn/sizeof *bag_and_worn };

int main(void) {
    static unsigned char script[1];
    for(int i=0;i<MAX_ITEM_TYPE;i++)item_type_script[i]=script;
    unsigned char *a=main_character_data[5],*b=main_character_data[6],*w=main_window_data[3],*p=main_particle_data[4095];

    // Every ID, old and new, comes back whole from each kind of record.
    for(int id=0;id<MAX_ITEM_TYPE;id++) {
        assert(kz_item_set(a,224,id) && kz_item_get(a,224)==id && a[224]==(id&255) && a[616]==id>>8);
        assert(kz_item_set(w,31,id) && kz_item_get(w,31)==id);
        assert(kz_item_set(p,74,id) && kz_item_get(p,74)==id);
        assert(kz_item_family(id)==(id<256?id:0));
    }
    // Pairs that used to alias.
    const int pair[][2]={{0,256},{1,257},{255,511},{0,512},{0,1024},{255,4095}};
    for(unsigned n=0;n<sizeof pair/sizeof *pair;n++) {
        kz_item_set(a,224,pair[n][0]);kz_item_set(a,225,pair[n][1]);
        assert(a[224]==a[225] && kz_item_get(a,224)!=kz_item_get(a,225));
    }
    // Slots do not overlap each other, the colors, or the first 616 bytes.
    memset(a,0xA5,CHARACTER_SIZE);memset(b,0x5A,CHARACTER_SIZE);
    for(int n=0;n<WORN;n++)assert(kz_item_set(a,bag_and_worn[n],n%2?4095-n:n));
    for(int n=0;n<WORN;n++)assert(kz_item_get(a,bag_and_worn[n])==(n%2?4095-n:n));
    int touched=0;
    for(int i=0;i<CHARACTER_SIZE;i++) {
        int mine=0;
        for(int n=0;n<WORN;n++)mine|=i==bag_and_worn[n] || i==bag_and_worn[n]+392;
        if(!mine)assert(a[i]==0xA5); else touched++;
        assert(b[i]==0x5A);
    }
    assert(touched==2*WORN);
    memset(w,0,WINDOW_SIZE);
    for(int n=0;n<6;n++)assert(kz_item_set(w,140+n,4000+n));
    kz_item_set(w,31,511);
    for(int n=0;n<6;n++)assert(kz_item_get(w,140+n)==4000+n);
    assert(kz_item_get(w,31)==511);

    // A copied or swapped record keeps whole items.
    memcpy(b,a,CHARACTER_SIZE);
    for(int n=0;n<WORN;n++)assert(kz_item_get(b,bag_and_worn[n])==kz_item_get(a,bag_and_worn[n]));

    // Refusals: the slot stays as it was.
    const intptr_t bad[]={MAX_ITEM_TYPE,MAX_ITEM_TYPE+1,65535,65536,65537,-1,-256,INT32_MIN,INT32_MAX,(intptr_t)1<<40};
    kz_item_set(a,224,511);
    for(unsigned n=0;n<sizeof bad/sizeof *bad;n++) {
        const unsigned before=kz_item_refusals;
        assert(!kz_item_set(a,224,bad[n]) && kz_item_get(a,224)==511 && kz_item_refusals==before+1);
        assert(!kz_item_in_range(bad[n]) && !kz_item_known(bad[n]) && !kz_item_family(bad[n]));
    }
    item_type_script[300]=item_type_script[30]=NULL;
    assert(!kz_item_set(a,224,300) && kz_item_get(a,224)==511); // Unregistered new ID.
    assert(kz_item_set(a,224,30) && kz_item_get(a,224)==30);    // Old IDs keep the old rule.
    const int no_slot[]={0,31,140,223,240,241,249,616,647};
    for(unsigned n=0;n<sizeof no_slot/sizeof *no_slot;n++) {
        const unsigned char before=no_slot[n]<CHARACTER_SIZE?a[no_slot[n]]:0;
        assert(!kz_item_set(a,no_slot[n],1) && a[no_slot[n]]==before && !kz_item_get(a,no_slot[n]));
    }
    assert(!kz_item_set(a+1,224,1) && !kz_item_set(p,224,1) && !kz_item_set(w,146,1));
    unsigned char stray[700]={0};
    assert(!kz_item_set(stray,224,1));
    // Bytes out of range, as in a damaged record, read as an empty slot.
    a[224]=1;a[616]=16;
    assert(kz_item_get(a,224)==KZ_ITEM_NONE);
    assert(logged==32 && kz_item_refusals>32); // The log cannot flood.

    // 256 fills a cell.
    kz_item_clear(a,KZ_BAG,16);
    assert(kz_item_free_bag(a)==224);
    for(int i=0;i<16;i++)kz_item_set(a,224+i,256);
    assert(!kz_item_free_bag(a));
    kz_item_set(a,239,0);
    assert(kz_item_free_bag(a)==239 && !a[631]);
    assert(kz_item_net(a,224)==0);kz_item_set(a,224,255);assert(kz_item_net(a,224)==255);

    // Families keep variant bits and never cover old IDs.
    assert(kz_item_join(264,8,152));
    for(int n=0;n<8;n++)assert(kz_item_family(264+n)==152+n && (kz_item_family(264+n)&7)==((264+n)&7));
    assert(kz_item_join(512,4,68) && kz_item_family(515)==71 && kz_item_family(516)==0);
    assert(kz_item_join(4095,1,20) && kz_item_family(4095)==20);
    assert(!kz_item_join(265,8,152) && !kz_item_join(514,4,68) && !kz_item_join(255,2,152));
    assert(!kz_item_join(4090,8,152) && !kz_item_join(4096,1,1) && !kz_item_join(300,9,1));
    assert(!kz_item_join(300,0,1) && !kz_item_join(300,1,0) && !kz_item_join(296,8,250) && !kz_item_join(-8,8,152));

    // Variants: the first 256 IDs answer as the v0.36.0 masks did, registered or not.
    item_type_script[153]=NULL;
    for(int id=0;id<256;id++)for(int bits=0;bits<8;bits++) {
        const int mask=id>=136 && id<=231?7:id>=48 && id<=123?3:0;
        assert(kz_item_variant(id,bits)==(mask && bits<=mask?(id&~mask)|bits:id));
    }
    // New blocks keep their own high byte. 264 & 248 used to be 8.
    for(int n=0;n<8;n++)for(int bits=0;bits<8;bits++)assert(kz_item_variant(264+n,bits)==264+bits);
    for(int n=0;n<4;n++)for(int bits=0;bits<4;bits++)assert(kz_item_variant(512+n,bits)==512+bits);
    assert(kz_item_variant(512,4)==512 && kz_item_variant(264,-1)==264 && kz_item_variant(264,8)==264);
    // Without the wanted ID, or with another family there, the item stays itself.
    item_type_script[266]=NULL;
    assert(kz_item_variant(264,2)==264 && kz_item_variant(265,2)==265 && kz_item_variant(264,3)==267);
    assert(kz_item_join(272,1,152) && kz_item_join(280,1,152) && kz_item_join(281,1,161));
    for(int bits=0;bits<8;bits++)assert(kz_item_variant(272,bits)==272 && kz_item_variant(280,bits)==280 && kz_item_variant(257,bits)==257);
    assert(kz_item_variant(4095,1)==4095 && kz_item_variant(4096,0)==0 && kz_item_variant(-1,0)==0);

    // Cost: a full bag scan of every actor, many times over.
    const clock_t start=clock();
    volatile unsigned sum=0;
    enum { FRAMES=2000 };
    for(int f=0;f<FRAMES;f++)for(int c=0;c<MAX_CHARACTER;c++)for(int n=0;n<WORN;n++)sum+=kz_item_get(main_character_data[c],bag_and_worn[n]);
    const double us=(double)(clock()-start)/CLOCKS_PER_SEC*1e6/FRAMES;
    printf("Item ID tests passed: 0..%d, aliases, overlap, refusals, families. All slots of all actors: %.1f us\n",KZ_ITEM_LAST,us);
    assert(us<2000);
}
