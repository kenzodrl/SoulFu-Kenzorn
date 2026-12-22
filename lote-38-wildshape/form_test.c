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
    for(unsigned s=0;s<=70;s++)for(int r=-12;r<=20;r++){
        const unsigned p=kz_shape_pierce(s,r);
        assert(p<=5 && p<=s/10);
        if(r<=4)assert(p==0);
        else assert(p<=(unsigned)(r-4));
    }
    assert(kz_shape_pierce(50,10)==5);
    assert(kz_shape_pierce(50,6)==2);
    assert(kz_shape_pierce(50,8)==4);
    assert(kz_shape_pierce(35,10)==3);
    puts("PASS Wildshape five form gates, STR scaling, bounded damage and armor penetration");
}
