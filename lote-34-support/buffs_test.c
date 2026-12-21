#include "buffs.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
int main(void) {
    KzPriestBuffs a={0}, b={0};
    assert(!kz_ward_apply(&a,10,9));
    assert(kz_ward_apply(&a,20,20) && a.ward_left==3);
    assert(kz_ward_absorb(&a,21,7,0)==7 && a.ward_left==3);
    assert(kz_ward_absorb(&a,21,0,1)==0 && a.ward_left==3);
    assert(kz_ward_absorb(&a,21,7,1)==5 && a.ward_left==2);
    assert(kz_ward_absorb(&b,21,7,1)==7);
    assert(!kz_ward_apply(&a,22,10) && a.ward_left==2);
    assert(kz_ward_absorb(&a,23,1,1)==1 && a.ward_left==1);
    assert(kz_ward_absorb(&a,24,2,1)==1 && !a.ward_left);
    assert(kz_ward_absorb(&a,25,7,1)==7);
    assert(kz_ward_apply(&a,30,255) && a.ward_amount==5);
    assert(kz_ward_absorb(&a,750,7,1)==7 && !a.ward_left);
    assert(kz_ward_apply(&a,UINT_MAX-3,10));
    assert(kz_ward_absorb(&a,0,3,1)==2);
    assert(kz_bless_apply(&b,20,35) && kz_bless_bonus(&b,21,1)==2);
    assert(!kz_bless_apply(&b,22,20) && kz_bless_bonus(&b,22,1)==2);
    assert(!kz_bless_bonus(&b,22,0) && !kz_bless_bonus(&b,500,1));
    assert(kz_bless_apply(&b,500,20) && kz_bless_bonus(&b,500,1)==1);
    puts("PRIEST_BUFF_RULES_OK: three hits, timed expiry, INT cap, no stacking, isolated actors");
}
