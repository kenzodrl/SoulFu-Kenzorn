// Compile against the actual patched experience function, not a duplicate.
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
    (void)script;(void)which;(void)p;events++;
}
#include "experi.c"
int main(void) {
    unsigned char *p=main_character_data[0], *other=main_character_data[1];
    unsigned char before[256],other_before[256];unsigned short xp;
    int tested=0;
    for(int c=0;c<9;c++)for(int l=1;l<=10;l++)for(int unspent=0;unspent<=5;unspent++) {
        memset(p,0x2a,256);memset(other,0x5a,256);
        p[204]=c;p[73]=l;p[74]=unspent;p[78]=TEAM_GOOD;
        // Deliberately mark a valid rider. Reset must never redirect.
        p[106]=1;p[107]=0;
        xp=level_experience_needed[l-1]+(l<10?17:0);
        memcpy(p+70,&xp,2);memcpy(before,p,256);memcpy(other_before,other,256);
        unsigned short base=level_experience_needed[l-1];
        assert(experience_function_character(0,EXPERIENCE_GET_LEVEL_BASE,0,0)==base);
        assert(!memcmp(p,before,256));
        assert(experience_function_character(0,EXPERIENCE_RESET_PROGRESS,0,1)==base);
        memcpy(before+70,&base,2);
        assert(!memcmp(p,before,256) && !memcmp(other,other_before,256) && events==0);
        assert(experience_function_character(0,EXPERIENCE_RESET_PROGRESS,0,0)==base);
        assert(!memcmp(p,before,256));
        tested++;
    }
    p[73]=0;memcpy(before,p,256);
    assert(experience_function_character(0,EXPERIENCE_RESET_PROGRESS,0,0)==65535);
    assert(!memcmp(p,before,256));
    printf("PASS death XP floor, every class/level/unspent stat combination (%d), no other byte changed\n",tested);
    return 0;
}
