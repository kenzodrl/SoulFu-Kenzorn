// Diagnostic executable only. Advance the room's own trap and lock scripts.
// The test provides contact, lethal hits, keys and selected timer callbacks.
// No actor, flag or timer on a gate is written by this fixture.
static int qa_controller(int i,const char *name){
    if(!main_particle_on[i])return 0;
    unsigned char *entry=sdf_find_filetype((char*)name,SDF_FILE_IS_RUN);
    return entry && main_particle_script_start[i]==sdf_index_get_data(entry);
}

static int qa_lock_visible(int i){
    unsigned char *p=main_character_data[i];
    return main_character_on[i] && p[82] && (p[78]==TEAM_MONSTER || p[78]==TEAM_EVIL)
        && !(kz_word(p+60)&CHAR_NO_COLLISION) && !qa_room_script("CCHEST",i);
}

static int qa_room_clear(FILE *log,int player,int door){
    unsigned char *d=main_character_data[door], *hero=main_character_data[player], room[9]={0};
    if(!kz_name(map_room_data[map_current_room],room,SDF_FILE_IS_SRF) ||
       !strcmp((char*)room,"BOSS000"))exit(460);
    int traps=0,hits=0,calls=0;
    for(int step=0;step<16;step++){
        // Trigger nonpersistent traps in range. Let the original code reserve
        // and release each encounter, including delayed spawns and portals.
        for(int i=0;i<MAX_PARTICLE;i++)if(qa_controller(i,"PTRAP")){
            unsigned char *p=main_particle_data[i];
            if(p[78]==TEAM_GOOD || p[75]==1 || p[75]==2 || p[75]==6)continue;
            memcpy(hero,p,12);memcpy(hero+12,hero,8);
            fast_run_script(main_particle_script_start[i],FAST_FUNCTION_REFRESH,p);
            traps++;
        }
        // Test the shutter before dealing damage, then again afterwards.
        for(int after=0;after<2;after++){
            if(after)for(int i=0;i<MAX_CHARACTER;i++)if(qa_lock_visible(i)){
                damage_character(i,DAMAGE_BASH,250,0,TEAM_GOOD);
                hits++;
            }
            for(int i=0;i<MAX_PARTICLE;i++)if(qa_controller(i,"PSHUTTER")){
                fast_run_script(main_particle_script_start[i],FAST_FUNCTION_REFRESH,main_particle_data[i]);
                calls++;
            }
            if(d[65]==ACTION_KNOCK_OUT_BEGIN)qa_event(d,FAST_FUNCTION_EVENT,EVENT_TIMER);
            if(d[66]==ACTION_KNOCK_OUT){
                fprintf(log,"SHUTTER room=%d name=%.8s calls=%d trap_refresh=%d hits=%d step=%d opened=1\n",
                        map_current_room,room,calls,traps,hits,step);
                fflush(log);
                return 1;
            }
        }
    }
    fprintf(log,"BLOCKED room=%d name=%.8s calls=%d trap_refresh=%d hits=%d\n",
            map_current_room,room,calls,traps,hits);
    for(int i=0;i<MAX_CHARACTER;i++)if(qa_lock_visible(i))
        fprintf(log,"ALIVE %.8s hp=%u action=%u\n",main_character_script_name[i],main_character_data[i][82],main_character_data[i][65]);
    for(int i=0;i<MAX_PARTICLE;i++)if(qa_controller(i,"PTRAP") || qa_controller(i,"PSPAWN"))
        fprintf(log,"DEVICE %d team=%u mode=%u\n",i,main_particle_data[i][78],main_particle_data[i][75]);
    fflush(log);
    return 0;
}
