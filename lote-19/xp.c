// Minimal game globals for the production experience function.
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MAX_CHARACTER 2
#define TEAM_GOOD 2
#define EVENT_LEVEL_UP 7
#define FAST_FUNCTION_EVENT 1
static unsigned char main_character_on[2]={1,1}, paying_customer=1;
static _Alignas(8) unsigned char main_character_data[2][256];
static char main_character_script_name[2][8]={"CPLAYER","CPLAYER"};
static unsigned char *current_object_data, *main_character_script_start[2];
static unsigned short current_object_item;
static int events;
static void fast_run_script(unsigned char *script,int which,unsigned char *p) {
    (void)script;
    assert(which==FAST_FUNCTION_EVENT && p[67]==EVENT_LEVEL_UP);
    events++;
}
#include "experi.c"
int main(void) {
    unsigned char *p=main_character_data[0];
    int num=0;
    for(int cls=0;cls<9;cls++) for(int badges=0;badges<32;badges++)
    for(int iq=0;iq<=50;iq++) for(int level=1;level<10;level++) {
        memset(p,0,256);
        p[106]=255;p[78]=TEAM_GOOD;p[204]=cls;p[73]=level;p[88]=iq;
        for(int i=0;i<5;i++) p[89+i]=(badges&(1<<i))?255:0;
        events=0;
        assert(experience_function_character(0,EXPERIENCE_GET_NEEDED,1,1)==level_experience_needed[level]);
        experience_function_character(0,EXPERIENCE_GIVE,50,1);
        unsigned short xp;memcpy(&xp,p+70,2);
        assert(xp==35+iq && !events);
        experience_function_character(0,EXPERIENCE_GIVE,32767,1);
        memcpy(&xp,p+70,2);
        assert(p[73]==level+1 && p[74]==5 && events==1 && xp==level_experience_needed[level]);
        if(level==9){
            experience_function_character(0,EXPERIENCE_GIVE,32767,1);
            assert(p[73]==10 && p[74]==5 && events==1);
        }
        num++;
    }
    // Druid XP ranges from 74 to 82 per 100 base at starting INT 2..6.
    // Check both direct and team awards, plus the non-player curve.
    for (int direct=0; direct<=1; direct++) {
        for (int iq=2; iq<=6; iq++) {
            memset(p,0,256);
            p[106]=255;p[78]=TEAM_GOOD;p[204]=8;p[73]=5;p[88]=iq;
            experience_function_character(0,EXPERIENCE_GIVE,100,direct);
            unsigned short earned;memcpy(&earned,p+70,2);
            assert(earned==2*(35+iq));
        }
        memset(p,0,256);
        p[106]=255;p[78]=TEAM_GOOD;p[204]=9;p[73]=5;p[88]=5;
        experience_function_character(0,EXPERIENCE_GIVE,100,direct);
        unsigned short earned;memcpy(&earned,p+70,2);
        assert(earned==60);
        memset(p,0,256);
        p[106]=255;p[78]=TEAM_GOOD;p[204]=8;p[73]=5;p[88]=5;
        memcpy(main_character_script_name[0],"COMPANIO",8);
        experience_function_character(0,EXPERIENCE_GIVE,100,direct);
        memcpy(&earned,p+70,2);
        assert(earned==60);
        memcpy(main_character_script_name[0],"CPLAYER",8);
    }
    printf("PASS Druid direct/team XP and unchanged non-player curve\n");
    printf("PASS %d XP combinations with 0-5 honors across 9 classes, 51 INT values and 9 level transitions\n",num);
}
