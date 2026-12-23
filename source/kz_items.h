// 16-bit item IDs for the SoulFu actor, window and particle records.
//
// The low byte of every item slot stays where Aaron Bishop's scripts, saves
// and our own tools have always found it. The high byte lives in the same
// record, so anything that copies, swaps or clears an actor carries both.
// Never read a slot as a bare byte: 256 would look like an empty slot.
#ifndef KZ_ITEMS_H
#define KZ_ITEMS_H
#include <stdint.h>

typedef uint16_t KzItemId;

// MAX_ITEM_TYPE (item.c) is the only limit. DEFINE.TXT mirrors it as ITEM_LAST.
enum {
    KZ_ITEM_NONE = 0,
    KZ_ITEM_LEGACY = 256,        // First ID that needs the high byte.
    KZ_ITEM_LAST = MAX_ITEM_TYPE-1,
    KZ_ITEM_REFUSED = 65535,     // C-side answer for "no such ID". Never stored.
    KZ_BAG = 224, KZ_BAG_END = 240,
    KZ_LEFT = 242, KZ_RIGHT = 243, KZ_LEGS = 248,
    KZ_COMPARE = 31,             // WSTATUS: item under comparison.
    KZ_SHOP = 140, KZ_SHOP_END = 146,
    KZ_SHOT_THROWN = 72, KZ_SHOT_ITEM = 74, KZ_SHOT_WEAPON = 75, KZ_SHOT_HIGH = 85
};

_Static_assert(MAX_ITEM_TYPE>KZ_ITEM_LEGACY && MAX_ITEM_TYPE<KZ_ITEM_REFUSED,"item limit must fit the slot type");
_Static_assert(CHARACTER_SIZE==KZ_ITEM_HIGH+32 && WINDOW_SIZE==CHARACTER_SIZE && PARTICLE_SIZE==88,
               "item high bytes follow the 616 original bytes of each record");

static unsigned kz_item_refusals;

static int kz_item_in_range(intptr_t id) {
    return id>=0 && id<MAX_ITEM_TYPE;
}
// Old IDs stay writable even when a script is missing, as before. A new ID
// must be registered, so a typo or a foreign save cannot create a ghost item.
static int kz_item_known(intptr_t id) {
    return kz_item_in_range(id) && (id<KZ_ITEM_LEGACY || item_type_script[id]);
}
static void kz_item_refuse(const char *where,intptr_t id) {
    if(kz_item_refusals++<32)
        log_message("ERROR:  %s refused item ID %lld (limit %d)",where,(long long)id,KZ_ITEM_LAST);
}

static int kz_item_record(const unsigned char *p,const unsigned char *first,size_t size,size_t count) {
    const uintptr_t at=(uintptr_t)p,base=(uintptr_t)first;
    return at>=base && at<base+size*count && (at-base)%size==0;
}
static int kz_item_wearable(int offset) {
    return (offset>=KZ_BAG && offset<KZ_BAG_END) || (offset>=KZ_LEFT && offset<=KZ_LEGS);
}
// Offset of the high byte, or -1 when this object has no item at that offset.
static int kz_item_high(const unsigned char *object,intptr_t offset) {
    const int window=kz_item_record(object,main_window_data[0],WINDOW_SIZE,MAX_WINDOW);
    if(window || kz_item_record(object,main_character_data[0],CHARACTER_SIZE,MAX_CHARACTER)) {
        if(kz_item_wearable(offset))return KZ_ITEM_HIGH+(int)offset-KZ_BAG;          // 616..640
        if(window && offset==KZ_COMPARE)return KZ_ITEM_HIGH+25;                       // 641
        if(window && offset>=KZ_SHOP && offset<KZ_SHOP_END)
            return KZ_ITEM_HIGH+26+(int)offset-KZ_SHOP;                               // 642..647
        return -1;
    }
    // A particle carries at most one item. Byte 85 is cleared by obj_spawn.
    if((offset==KZ_SHOT_THROWN || offset==KZ_SHOT_ITEM || offset==KZ_SHOT_WEAPON) &&
       kz_item_record(object,main_particle_data[0],PARTICLE_SIZE,MAX_PARTICLE))return KZ_SHOT_HIGH;
    return -1;
}
static KzItemId kz_item_get(const unsigned char *object,intptr_t offset) {
    const int high=kz_item_high(object,offset);
    if(high<0) {
        kz_item_refuse("read from a non-item slot",offset);
        return KZ_ITEM_NONE;
    }
    const unsigned id=object[offset]|((unsigned)object[high]<<8);
    return kz_item_in_range(id) ? (KzItemId)id : KZ_ITEM_NONE;
}
// A refused write leaves the slot exactly as it was.
static int kz_item_set(unsigned char *object,intptr_t offset,intptr_t id) {
    const int high=kz_item_high(object,offset);
    if(high<0 || !kz_item_known(id)) {
        kz_item_refuse(high<0?"write to a non-item slot":"slot",id);
        return 0;
    }
    object[offset]=(unsigned char)id;
    object[high]=(unsigned char)(id>>8);
    return 1;
}
static int kz_item_free_bag(const unsigned char *actor) {
    for(int slot=KZ_BAG;slot<KZ_BAG_END;slot++)if(!kz_item_get(actor,slot))return slot;
    return 0;
}
static void kz_item_clear(unsigned char *actor,int first,int count) {
    for(int slot=first;slot<first+count;slot++)kz_item_set(actor,slot,KZ_ITEM_NONE);
}

// Families: comparator, companion AI and shared scripts were written around
// ranges of the first 256 IDs. A new ID joins one of them explicitly. Without
// that it belongs to none, instead of aliasing whatever shares its low byte.
static KzItemId kz_item_family(intptr_t id) {
    if(!kz_item_in_range(id))return KZ_ITEM_NONE;
    return id<KZ_ITEM_LEGACY ? (KzItemId)id : item_type_family[id];
}
// Weapon variants use three bits and armor variants two. Other items have none.
static int kz_item_bits(intptr_t family) {
    return family>=136 && family<232 ? 7 : family>=48 && family<124 ? 3 : 0;
}
static int kz_item_join(intptr_t first,intptr_t count,intptr_t family) {
    if(first<KZ_ITEM_LEGACY || count<1 || count>8 || !kz_item_in_range(first+count-1) ||
       family<1 || family+count>KZ_ITEM_LEGACY)return 0;
    if((first^family)&kz_item_bits(family))return 0;
    for(int n=0;n<count;n++)item_type_family[first+n]=(KzItemId)(family+n);
    return 1;
}
// The same piece of equipment with other variant bits, 0 for the plain one.
// Loot, brands and disenchant all go through here. The first 256 IDs answer
// as the old masks did. A new ID answers with itself unless the wanted ID is
// registered in the same family, so a weapon without variants never changes.
static KzItemId kz_item_variant(intptr_t id,intptr_t bits) {
    const KzItemId family=kz_item_family(id);
    const int mask=kz_item_bits(family);
    if(!kz_item_in_range(id))return KZ_ITEM_NONE;
    if(!mask || bits<0 || bits>mask)return (KzItemId)id;
    const KzItemId want=(KzItemId)((id&~(intptr_t)mask)|bits);
    if(id>=KZ_ITEM_LEGACY && (!kz_item_known(want) || kz_item_family(want)!=((family&~mask)|bits)))return (KzItemId)id;
    return want;
}
// Legacy network packets have one byte per item. Show nothing rather than
// the wrong item. The network mode itself is disabled in this build.
static unsigned char kz_item_net(const unsigned char *actor,int offset) {
    const KzItemId id=kz_item_get(actor,offset);
    return id<KZ_ITEM_LEGACY ? (unsigned char)id : KZ_ITEM_NONE;
}
static int kz_nav_usable(int id) {
    return kz_item_known(id) && item_type_script[id] && !item_type_ammo[id] &&
           sdf_read_unsigned_short(item_type_script[id]+FAST_FUNCTION_DIRECTUSAGE)!=0;
}
#endif
