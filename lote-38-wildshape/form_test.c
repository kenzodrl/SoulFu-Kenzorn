#include "form.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    const unsigned req[]={0,13,20,25,35,45};
    for(int f=0;f<=5;f++){
        for(unsigned s=0;s<=50;s++){
            assert(kz_shape_allowed(f,s)==(s>=req[f]));
        }
    }
    assert(!kz_shape_allowed(-1,50));
    assert(!kz_shape_allowed(6,50));
    for(unsigned s=0;s<=50;s++){
        assert(kz_shape_damage(KZ_WOLF,s)==2+s/10);
        assert(kz_shape_damage(KZ_SPIDER,s)==1+s/10);
        assert(kz_shape_damage(KZ_BEAR,s)==3+s/10);
        assert(kz_shape_damage(KZ_BAT,s)==1+s/10);
        assert(kz_shape_damage(KZ_DRACO,s)==3+s/10);
    }
    assert(kz_shape_damage(KZ_WOLF,255)==7);
    assert(kz_shape_damage(KZ_BAT,255)==6);
    assert(kz_shape_damage(KZ_DRACO,255)==8);
    puts("PASS Wildshape five form gates, STR scaling and bounded damage");
}
