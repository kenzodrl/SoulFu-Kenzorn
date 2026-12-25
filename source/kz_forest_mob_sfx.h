/* Per-native-character, audio-only transient state. No save fields, AI timers,
   gameplay flags or random draws. Generation distinguishes reused actor slots.
   The existing damage serial increments only for real HP loss. */
typedef struct {
    unsigned int generation, damage_serial, motion_at, motion_seen_at, hurt_at, lost_at, curl_at;
    float motion_x,motion_y;
    unsigned char motion_set,motion_seen,hurt_set,curl_set,alerted,lost,dead;
} KzForestMobSfx;
static KzForestMobSfx kz_mob_sfx[MAX_CHARACTER];

static int kz_mob_sfx_gate(unsigned id,unsigned cue){
    if(id>=MAX_CHARACTER||!main_character_on[id]||current_object_data!=main_character_data[id])return 0;
    const char *name=main_character_script_name[id];
    int cent=!strncmp(name,"CJPCENT",8),drag=!strncmp(name,"CJPDRAG",8),
        monkey=!strncmp(name,"CJPMONK",8),tatu=!strncmp(name,"CJPTATU",8),
        jag=!strncmp(name,"CJPJAG",8),plant=!strncmp(name,"CJPPLANT",8),golem=!strncmp(name,"CJPGOLEM",8);
    if(!(cent||drag||monkey||tatu||jag||plant||golem))return 0; /* no boss aliases */
    KzForestMobSfx *s=&kz_mob_sfx[id];
    if(s->generation!=kz_tame_generation[id]){
        memset(s,0,sizeof *s);s->generation=kz_tame_generation[id];
    }
    unsigned char *actor=main_character_data[id];
    unsigned now=main_game_frame;
    if(cue==5){ /* genuine terminal or pit removal, once per spawned instance */
        if(s->dead||(actor[82]&&actor[67]!=EVENT_FELL_IN_PIT))return 0;
        s->dead=1;return 1;
    }
    if(!actor[82]||s->dead)return 0;
    if(cue==4){ /* pain only on actual native HP decrease; no friendly/0 damage */
        unsigned int serial=kz_tame_damage_serial[id];
        if(tatu||serial==s->damage_serial)return 0;
        s->damage_serial=serial;
        if(s->hurt_set&&now-s->hurt_at<26)return 0;
        s->hurt_set=1;s->hurt_at=now;return 1;
    }
    if(cue==1){ /* one-shots, never permanent loops */
        unsigned interval=golem?32:cent?84:drag?92:tatu?88:0;
        if(!interval)return 0;
        float x=((float*)actor)[0],y=((float*)actor)[1];
        float dx=x-s->motion_x,dy=y-s->motion_y;
        int moving=s->motion_seen&&now-s->motion_seen_at<=12&&dx*dx+dy*dy>0.0004f;
        s->motion_seen=1;s->motion_seen_at=now;s->motion_x=x;s->motion_y=y;
        if(!moving||(s->motion_set&&now-s->motion_at<interval))return 0;
        s->motion_set=1;s->motion_at=now;return 1;
    }
    if(cue==2&&(monkey||jag)){ /* only after a live target was acquired */
        if(s->lost&&now-s->lost_at>=120)s->alerted=0;
        s->lost=0;
        if(s->alerted)return 0;
        s->alerted=1;return 1;
    }
    if(cue==3&&(monkey||jag)){ /* hysteresis prevents target-switch chatter */
        if(!s->lost){s->lost=1;s->lost_at=now;}
        return 0;
    }
    if(cue==6&&tatu){
        if(s->curl_set&&now-s->curl_at<36)return 0;
        s->curl_set=1;s->curl_at=now;return 1;
    }
    return 0;
}
