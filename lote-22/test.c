// Input-only host tests. Windows exercises the full scripts and renderer.
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
enum {JOY_TOLERANCE=5000,MAX_LOCAL_PLAYER=4,MAX_CHARACTER=128,PLAYER_DEVICE_KEYBOARD=1,
      ACTION_STAND=1,ACTION_WALK=2,ACTION_JUMP=21,ACTION_DOUBLE=46,
      ACTION_SPECIAL_10=42,ACTION_SPECIAL_11=43,ACTION_SPECIAL_12=44};
static float virtual_x=400,mouse_x=12,mouse_y=12,player_device_xy[4][2];
static unsigned main_game_frame, pause_active;
static unsigned short local_player_character[4]={0,1,2,3};
static unsigned char main_character_data[128][512],main_character_on[128];
static unsigned char player_device_type[4], player_device_inventory_toggle[4];
static unsigned char player_device_button_pressed[4][4],player_device_button_unpressed[4][4];
#include "wheel.h"
static void ready(int p){
    unsigned char *c=main_character_data[p];
    main_character_on[p]=1;
    memset(c,0,512);
    c[204]=3;c[244]=7;c[82]=8;c[164]=255;c[165]=255;c[65]=1;
    player_device_type[p]=2;
    player_device_inventory_toggle[p]=pause_active=0;
}
static void quick_fixture(void){
    const int guns[]={8,132,133,1};
    const int sectors[]={1,5,6,0};
    memset(player_device_button_pressed,0,sizeof player_device_button_pressed);
    memset(player_device_button_unpressed,0,sizeof player_device_button_unpressed);
    memset(player_device_xy,0,sizeof player_device_xy);
    for(int p=0;p<4;p++){
        ready(p);
        unsigned char *c=main_character_data[p];
        c[243]=guns[p];
        int t=p&1?3:2;
        c[242+t]=7;
        player_device_type[p]=p==3?PLAYER_DEVICE_KEYBOARD:2;
        player_device_button_pressed[p][t]=1;
        assert(kz_wheel_input(p,c));
        player_device_button_pressed[p][t]=0;
        c[65]=ACTION_SPECIAL_11;
        assert(kz_wheel_read(p,0)==0);
    }
    for(int p=0;p<4;p++){
        player_device_button_pressed[p][1]=1;
        assert(kz_wheel_input(p,main_character_data[p]));
        assert(kz_wheel_read(p,0)==sectors[p] && kz_wheel_read(p,6)==4);
        assert(player_device_button_pressed[p][1]==(p==3));
        player_device_button_pressed[p][1]=0;
    }
    for(int p=3;p>=0;p--){
        unsigned char *c=main_character_data[p];
        int t=p&1?3:2;
        player_device_button_unpressed[p][t]=1;
        assert(kz_wheel_input(p,c));
        assert(kz_wheel_read(p,1)==sectors[p] && kz_wheel_read(p,1)==-1);
        player_device_button_unpressed[p][t]=0;
        player_device_button_unpressed[p][1]=1;
        assert(!kz_wheel_input(p,c));
        assert(player_device_button_unpressed[p][1]==(p==3));
        player_device_button_unpressed[p][1]=0;
    }
    // A deliberate wedge selection retains priority over attack.
    ready(0);
    unsigned char *c=main_character_data[0];
    c[243]=132;
    player_device_xy[0][1]=1;
    player_device_button_pressed[0][2]=player_device_button_pressed[0][1]=1;
    assert(kz_wheel_input(0,c) && kz_wheel_read(0,0)==9);
    assert(player_device_button_pressed[0][1]);
    player_device_button_pressed[0][1]=0;
    kz_wheel_clear(0);
    // Attacking before opening is unaffected. Simultaneous center press and
    // release is valid, but a pause cancels an armed quick recipe.
    ready(0);
    player_device_xy[0][1]=0;c[243]=133;
    player_device_button_pressed[0][2]=0;player_device_button_pressed[0][1]=1;
    assert(!kz_wheel_input(0,c) && player_device_button_pressed[0][1]);
    player_device_button_pressed[0][2]=player_device_button_unpressed[0][1]=1;
    assert(kz_wheel_input(0,c) && kz_wheel_read(0,0)==6);
    assert(!player_device_button_pressed[0][1] && !player_device_button_unpressed[0][1]);
    pause_active=1;
    assert(!kz_wheel_input(0,c) && kz_wheel_read(0,1)==-1);
    pause_active=0;
    puts("PASS quick ammo selection, attack isolation, neutral cancel and pause");
}
int main(void){
    for(int i=0;i<16;i++){
        float a=i*.3926990817f;
        for(int tilt=42;tilt<=100;tilt++){
            float x=sinf(a)*tilt*.01f, y=-cosf(a)*tilt*.01f;
            float h=copysignf(fmaxf(0,fabsf(x)*32768-JOY_TOLERANCE)/(32768-JOY_TOLERANCE),x);
            float v=copysignf(fmaxf(0,fabsf(y)*32768-JOY_TOLERANCE)/(32768-JOY_TOLERANCE),y);
            kz_wheel_aim(0,h,v,0);
            assert(kz_wheels[0].sector==i+1);
        }
        for(int j=-9;j<=9;j++){
            float t=a+j*.01745329252f;
            assert(kz_wheel_angle(sinf(t),-cosf(t),0)==i+1);
        }
        assert(kz_wheel_angle(.07f,.03f,i+1)==0);
        assert(kz_wheel_angle(sinf(a+.21f),-cosf(a+.21f),i+1)==i+1);
        assert(kz_wheel_angle(sinf(a+.24f),-cosf(a+.24f),i+1)==(i+1)%16+1);
    }
    for(int p=0;p<4;p++){
        ready(p);
        unsigned char *c=main_character_data[p];
        player_device_button_pressed[p][2]=1;
        assert(kz_wheel_input(p,c));
        c[65]=43;player_device_button_pressed[p][2]=0;
        player_device_xy[p][0]=sinf(p*.3926990817f);
        player_device_xy[p][1]=-cosf(p*.3926990817f);
        assert(kz_wheel_input(p,c) && kz_wheel_read(p,0)==p+1);
    }
    for(int p=0;p<4;p++){
        float x,y,u;kz_wheel_layout(p,&x,&y,&u);
        assert(x-13.5*u>=0 && x+13.5*u<=400 && y-16.3*u>=0 && y+16.45*u<=266);
        assert(kz_wheel_read(p,6)==4);
    }
    for(int p=0;p<4;p++){
        player_device_button_unpressed[p][2]=1;
        assert(kz_wheel_input(p,main_character_data[p]));
        assert(kz_wheel_read(p,1)==p+1 && kz_wheel_read(p,1)==-1);
        assert(!kz_wheel_input(p,main_character_data[p]));
    }
    ready(0);unsigned char *c=main_character_data[0];
    player_device_button_pressed[0][2]=1;player_device_button_unpressed[0][2]=0;
    player_device_type[0]=1;player_device_xy[0][0]=player_device_xy[0][1]=0;
    assert(kz_wheel_input(0,c));
    for(int j=1;j<=16;j++){
        kz_wheel_aim(0,1,0,1);assert(kz_wheel_read(0,0)==j);
        kz_wheel_aim(0,0,0,1);
    }
    kz_wheel_aim(0,0,1,1);assert(!kz_wheel_read(0,0));
    float cx,cy,unit;kz_wheel_layout(0,&cx,&cy,&unit);
    for(int j=1;j<=16;j++){
        mouse_x=cx+9.63f*unit*sinf((j-1)*.3926990817f);
        mouse_y=cy-9.63f*unit*cosf((j-1)*.3926990817f);
        kz_wheel_aim(0,0,0,1);assert(kz_wheel_read(0,0)==j);
    }
    mouse_x=cx+1;mouse_y=cy;kz_wheel_aim(0,0,0,1);
    assert(kz_wheel_read(0,1)==0 && kz_wheel_read(0,0)==-1);
    for(int j=0;j<7;j++){
        player_device_button_pressed[0][2]=1;player_device_button_unpressed[0][2]=0;
        ready(0);assert(kz_wheel_input(0,c)); c[65]=43;c[198]=4;c[199]=64;
        if(j==0)c[82]=0;
        if(j==1)c[244]=0;
        if(j==2)c[164]=c[165]=0;
        if(j==3)player_device_inventory_toggle[0]=1;
        if(j==4)pause_active=1;
        if(j==5)player_device_type[0]=0;
        if(j==6){
            player_device_button_unpressed[0][2]=1;
            assert(kz_wheel_input(0,c));
            assert(kz_wheel_input(0,c)); // no simulation between two renders
            main_game_frame++; // deliberately skip Unpressed
        }
        assert(!kz_wheel_input(0,c) && !kz_wheels[0].open && !c[198] && !c[199]);
    }
    quick_fixture();
    puts("PASS 16 sectors, seam stability, pointer, key steps, center, interruptions and four independent controllers");
}
