#include "rules.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    KzTameIdentity wuff={21,3}, recycled={22,3}, other={21,9};
    KzTameHold a={0}, b={0};
    KzTameWindow confirmation={0}, retry={0};
    assert(kz_tame_species("CRAT",0,0)==KZ_TAME_COMMON);
    assert(kz_tame_species("CRAT",128,0)==KZ_TAME_TOUGH);
    assert(kz_tame_species("CRAT",128,1)==KZ_TAME_NONE);
    assert(kz_tame_species("CRAT",143,0)==KZ_TAME_NONE);
    assert(kz_tame_species("CSNAKE",0,0)==KZ_TAME_COMMON);
    assert(kz_tame_species("CBAT",0,0)==KZ_TAME_COMMON);
    assert(kz_tame_species("CGRUBBUG",0,0)==KZ_TAME_COMMON);
    assert(kz_tame_species("CROACHIE",128,0)==KZ_TAME_LATE);
    assert(kz_tame_species("CTRANCH",192,0)==KZ_TAME_NONE);
    assert(kz_tame_species("CPORC",0,0)==KZ_TAME_NONE);
    assert(kz_tame_species("CLIZZER",0,0)==KZ_TAME_NONE);
    assert(kz_tame_species("CDRAGON",0,0)==KZ_TAME_NONE);
    assert(kz_tame_eligible(KZ_TAME_COMMON,1,0));
    assert(!kz_tame_eligible(KZ_TAME_NONE,50,50));
    assert(!kz_tame_eligible(KZ_TAME_TOUGH,4,50));
    assert(!kz_tame_eligible(KZ_TAME_TOUGH,5,19));
    assert(kz_tame_eligible(KZ_TAME_TOUGH,5,20));
    assert(!kz_tame_eligible(KZ_TAME_LATE,8,34));
    assert(kz_tame_eligible(KZ_TAME_LATE,8,35));

    kz_tame_start(&a,wuff,100,18);
    assert(kz_tame_update(&a,wuff,135,1,1,18,0,0,0)==KZ_TAME_WAIT);
    assert(kz_tame_update(&a,wuff,136,1,1,18,0,0,0)==KZ_TAME_READY);
    kz_tame_start(&a,wuff,300,1);
    assert(kz_tame_update(&a,wuff,336,1,1,1,0,0,0)==KZ_TAME_READY);

    kz_tame_start(&a,wuff,400,18);
    kz_tame_start(&b,other,400,14);
    assert(kz_tame_update(&a,wuff,436,1,1,18,1,0,0)==KZ_TAME_CANCEL);
    assert(kz_tame_update(&b,other,436,1,1,14,0,0,0)==KZ_TAME_READY);
    kz_tame_start(&a,wuff,500,18);
    assert(kz_tame_update(&a,wuff,536,1,0,18,0,1,1)==KZ_TAME_CANCEL);
    kz_tame_start(&a,wuff,600,18);
    assert(kz_tame_update(&a,recycled,636,1,1,18,0,1,1)==KZ_TAME_CANCEL);
    kz_tame_start(&a,wuff,700,18);
    assert(kz_tame_update(&a,wuff,736,0,1,18,0,1,1)==KZ_TAME_CANCEL);

    kz_tame_start(&a,wuff,800,18);
    assert(kz_tame_update(&a,wuff,836,1,1,18,0,1,0)==KZ_TAME_REPLACE);
    kz_tame_window_set(&confirmation,wuff,836);
    assert(kz_tame_window_has(&confirmation,wuff,900,KZ_TAME_CONFIRM));
    assert(!kz_tame_window_has(&confirmation,other,900,KZ_TAME_CONFIRM));
    assert(!kz_tame_window_has(&confirmation,wuff,1016,KZ_TAME_CONFIRM));
    kz_tame_start(&a,wuff,900,18);
    assert(kz_tame_update(&a,wuff,936,1,1,18,0,1,1)==KZ_TAME_READY);

    kz_tame_window_set(&retry,wuff,UINT32_MAX-5);
    assert(kz_tame_window_has(&retry,wuff,20,KZ_TAME_RETRY));
    assert(!kz_tame_window_has(&retry,recycled,20,KZ_TAME_RETRY));
    assert(!kz_tame_window_has(&retry,wuff,60,KZ_TAME_RETRY));
    assert(kz_tame_stat(12,10) < kz_tame_stat(12,40));
    assert(kz_tame_max_hp(14,1,14) < kz_tame_max_hp(14,8,35));
    puts("PASS Tame eligibility and full-health hold; cancellation, independent attempts, replacement and growth");
    return 0;
}
