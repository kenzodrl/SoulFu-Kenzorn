#ifndef KZ_PRIEST_BUFFS_H
#define KZ_PRIEST_BUFFS_H
typedef struct {
    unsigned ward_set, bless_set;
    unsigned char ward_left, ward_amount, bless_amount;
} KzPriestBuffs;

enum { KZ_WARD_FRAMES=720, KZ_BLESS_FRAMES=480, KZ_WARD_HITS=3 };

static inline unsigned kz_buff_live(unsigned now,unsigned then,unsigned duration) {
    return now-then<duration;
}
static inline unsigned kz_ward_rank(unsigned intelligence) {
    unsigned n=intelligence/10u;
    return n>5u?5u:n;
}
static inline int kz_ward_apply(KzPriestBuffs *buff,unsigned now,unsigned intelligence) {
    unsigned rank=kz_ward_rank(intelligence);
    if(!rank)return 0;
    // A second Priest cannot overwrite a stronger ward that still protects.
    if(buff->ward_left && kz_buff_live(now,buff->ward_set,KZ_WARD_FRAMES) && buff->ward_amount>rank)
        return 0;
    buff->ward_set=now;
    buff->ward_amount=(unsigned char)rank;
    buff->ward_left=KZ_WARD_HITS;
    return 1;
}
static inline unsigned kz_ward_absorb(KzPriestBuffs *buff,unsigned now,unsigned damage,int direct) {
    if(!buff->ward_left)return damage;
    if(!kz_buff_live(now,buff->ward_set,KZ_WARD_FRAMES)){
        buff->ward_left=0;
        return damage;
    }
    // Blocked or ambient attacks don't consume a charge. A normal damaging
    // direct attack still consumes one when it only has one HP to deal.
    if(!direct || !damage)return damage;
    buff->ward_left--;
    return damage>buff->ward_amount ? damage-buff->ward_amount : 1u;
}
static inline int kz_bless_apply(KzPriestBuffs *buff,unsigned now,unsigned intelligence) {
    unsigned amount=1u+(intelligence>=35u);
    if(buff->bless_amount>amount && kz_buff_live(now,buff->bless_set,KZ_BLESS_FRAMES))
        return 0;
    buff->bless_set=now;
    buff->bless_amount=(unsigned char)amount;
    return 1;
}
static inline unsigned kz_bless_bonus(const KzPriestBuffs *buff,unsigned now,int connected_direct_attack) {
    return connected_direct_attack && kz_buff_live(now,buff->bless_set,KZ_BLESS_FRAMES)
        ? buff->bless_amount : 0u;
}
#endif
