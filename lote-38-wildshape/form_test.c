#include "form.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    assert(!kz_shape_allowed(KZ_WOLF,12));
    assert(kz_shape_allowed(KZ_WOLF,13));
    assert(!kz_shape_allowed(KZ_SPIDER,19));
    assert(kz_shape_allowed(KZ_SPIDER,20));
    assert(kz_shape_allowed(KZ_HUMAN,0));
    assert(!kz_shape_allowed(KZ_BEAR,24));
    assert(kz_shape_allowed(KZ_BEAR,25));
    assert(!kz_shape_allowed(4,50));
    for(unsigned s=10;s<=50;s+=10){
        assert(kz_shape_damage(KZ_WOLF,s)==2+s/10);
        assert(kz_shape_damage(KZ_SPIDER,s)==1+s/10);
    }
    assert(kz_shape_damage(KZ_WOLF,255)==7);
    puts("PASS Wildshape three form gates, STR scaling and bounded damage");
}
