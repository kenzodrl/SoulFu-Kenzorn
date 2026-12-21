#include <stdint.h>
#include "kz_priest_buffs.h"
static KzPriestBuffs kz_priest_buffs[MAX_CHARACTER];
static unsigned short kz_priest_buff_room[MAX_CHARACTER];
static unsigned int kz_priest_buff_last_bonus[MAX_CHARACTER];
static unsigned char kz_priest_buff_bonus_used[MAX_CHARACTER];
static unsigned char *kz_bless_arrow_script, *kz_bless_swing_script, *kz_bless_gun_script;

static void kz_priest_clear_buff(unsigned int i) {
    if(i<MAX_CHARACTER){
        kz_priest_buffs[i]=(KzPriestBuffs){0};
        kz_priest_buff_bonus_used[i]=0;
    }
}
static KzPriestBuffs *kz_priest_live_buff(unsigned int i) {
    if(kz_priest_buff_room[i]!=map_current_room){
        kz_priest_clear_buff(i);
        kz_priest_buff_room[i]=map_current_room;
    }
    return kz_priest_buffs+i;
}
static unsigned int kz_priest_buff_apply(int source,int target,int role) {
    if(source<0 || source>=MAX_CHARACTER || target<0 || target>=MAX_CHARACTER ||
       !main_character_on[source] || !main_character_on[target])return 0;
    unsigned char *a=main_character_data[source], *b=main_character_data[target];
    if(role==0 && source==target && b[82]){
        if(kz_priest_buff_room[target]!=map_current_room)return 0;
        const KzPriestBuffs *s=kz_priest_buffs+target;
        const unsigned int elapsed=main_game_frame-s->bless_set;
        const unsigned int seconds=s->bless_amount && elapsed<KZ_BLESS_FRAMES ?
            (KZ_BLESS_FRAMES-elapsed+59u)/60u:0;
        return (seconds<<2) |
            (kz_buff_live(main_game_frame,s->ward_set,KZ_WARD_FRAMES)?s->ward_left:0u);
    }
    if(a[204]!=2 || !a[82] || !b[82] || a[78]!=b[78] || a[78]==TEAM_NEUTRAL)return 0;
    KzPriestBuffs *s=kz_priest_live_buff(target);
    if(role==1)return kz_ward_apply(s,main_game_frame,a[88]);
    if(role==2)return kz_bless_apply(s,main_game_frame,a[88]);
    return 0;
}
static unsigned char *kz_priest_damage_asset(const char *name) {
    unsigned char *idx=sdf_find_filetype((char*)name,SDF_FILE_IS_RUN);
    return idx ? sdf_index_get_data(idx) : NULL;
}
static int kz_priest_bless_projectile(unsigned char *pc) {
    // This whitelist intentionally excludes lingering magic, poison, cones,
    // explosions/rockets and all area damage from the Priest's own rites.
    uintptr_t address=(uintptr_t)pc, base=(uintptr_t)main_particle_data[0];
    if(address<base || address>(uintptr_t)main_particle_data[MAX_PARTICLE-1])return 0;
    uintptr_t distance=address-base;
    if(distance%PARTICLE_SIZE || pc[67]!=EVENT_HIT_CHARACTER)return 0;
    unsigned char *script=main_particle_script_start[distance/PARTICLE_SIZE];
    if(!script)return 0;
    if(script==kz_bless_swing_script){
        unsigned short flags;
        memcpy(&flags,pc+60,2);
        return (flags&PART_STUCK_ON)!=0;
    }
    if(script==kz_bless_arrow_script)return 1;
    return script==kz_bless_gun_script && pc[75]!=133;
}
static unsigned int kz_priest_damage_mod(unsigned int target,unsigned int amount,int friendly,unsigned int type,unsigned int team) {
    unsigned int source=global_attacker;
    if(friendly || !amount || type==DAMAGE_WOUND || source>=MAX_CHARACTER || source==target ||
       !main_character_on[source] || !main_character_data[source][82] ||
       !main_character_data[target][82] || main_character_data[source][78]!=team ||
       team==TEAM_NEUTRAL) return amount;

    KzPriestBuffs *attacker=kz_priest_live_buff(source);
    if(attacker->bless_amount && (!kz_priest_buff_bonus_used[source] ||
       main_game_frame-kz_priest_buff_last_bonus[source]>=12u) && kz_priest_bless_projectile(current_object_data)){
        unsigned int bonus=kz_bless_bonus(attacker,main_game_frame,1);
        if(bonus){
            amount+=bonus;
            kz_priest_buff_bonus_used[source]=1;
            kz_priest_buff_last_bonus[source]=main_game_frame;
        }
    }
    return kz_ward_absorb(kz_priest_live_buff(target),main_game_frame,amount,1);
}
