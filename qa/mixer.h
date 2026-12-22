// Only the mixer phase uses SDL's dummy output. Pause its real-time
// callback and drive the same callback with known buffers, on one thread.
static void qa_audio_reset(void) {
    sound_reset_channels();
    memset(sound_buffer,0,sizeof sound_buffer);
    sound_buffer_read=0;
    sound_buffer_advancement=0;
    sound_flip_pan=FALSE;
    main_volume=master_music_volume=master_sfx_volume=255;
    music_mode=MUSIC_STOP;
}
static unsigned char *qa_raw(const char *name,int type) {
    unsigned char *entry=sdf_find_filetype((char*)name,type);
    if(!entry) exit(261);
    return sdf_index_get_data(entry);
}
static void qa_mixer(FILE *trace) {
    static const char *scores[]={"AIRSHIP","BOSS","CAVES","CUTSCENE","DESERT","DUNGEON","EVILNITE","FOREST",
        "GAMEOVER","GOODNITE","HOUSE","MINES","MOUNTAIN","PALACE","SPOOKY","TOWN","VICTORY"};
    fprintf(trace,"AUDIO SDL status=%d driver=%s\n",SDL_GetAudioStatus(),SDL_GetCurrentAudioDriver()?SDL_GetCurrentAudioDriver():"none");fflush(trace);
    if(SDL_GetAudioStatus()!=SDL_AUDIO_PLAYING) exit(262);
    SDL_PauseAudio(1);
    short data[SDL_BUFFER_SIZE];
    int previous=0;
    for(int x=0;x<=64*32768;x++) {
        int y=kz_limit_sample(x);
        if(y<previous || y>=32767 || kz_limit_sample(-x)!=-y || (x<=24576 && y!=x)) exit(282);
        previous=y;
    }
    fprintf(trace,"PASS smooth limiter on full 64-channel amplitude range\n");fflush(trace);
    int total=0;
    for(int i=0;i<17;i++) {
        qa_audio_reset();
        play_music(qa_raw(scores[i],SDF_FILE_IS_MUS),0,MUSIC_ONCE);
        if(!music_num_note || music_mode!=MUSIC_ONCE) exit(263);
        for(int j=0;j<music_num_instrument;j++) if(!music_instrument_table[j]) exit(264);
        if(i==2 && music_instrument_table[1]!=qa_raw("-FLUTEB",SDF_FILE_IS_RAW)) exit(265);
        total+=music_num_note;
        int frames=0,peak=0;
        for(int j=0;j<120;j++) {
            fill_music();
            fill_sound_buffer();
            copy_sound_buffer_to_sdl(NULL,(Uint8*)data,sizeof data);
            for(int k=0;k<SDL_BUFFER_SIZE;k++) {
                int value=abs((int)data[k]);
                if(value>peak) peak=value;
                if(value) frames++;
            }
        }
        fprintf(trace,"MIX %s notes=%d nonzero=%d peak=%d\n",scores[i],music_num_note,frames,peak);fflush(trace);
        if(!frames || !peak || peak>=32767) exit(266);
    }
    if(total!=6349) exit(267);
    qa_audio_reset();
    unsigned char *click=qa_raw("-BUTTON",SDF_FILE_IS_RAW);
    for(int i=0;i<16;i++) play_sound(0,click,180,0,256,NULL);
    if(unused_channel_count!=MAX_CHANNEL-1) exit(268);
    fill_sound_buffer();
    int left=0,right=0;
    for(int i=0;i<5;i++) {
        copy_sound_buffer_to_sdl(NULL,(Uint8*)data,sizeof data);
        for(int k=0;k<SDL_BUFFER_SIZE;k+=2) {
            left+=abs((int)data[k]); right+=abs((int)data[k+1]);
        }
    }
    if(!left || right) exit(269);
    qa_audio_reset();
    play_sound(0,click,180,0,256,NULL);
    play_sound(0,click,180,255,256,NULL);
    play_sound(0,click,180,255,270,NULL);
    play_sound(0,click,150,255,270,NULL);
    play_sound(0,click,150,255,0,NULL);
    if(unused_channel_count!=MAX_CHANNEL-4) exit(270);
    qa_audio_reset();
    main_volume=0;
    play_sound(0,qa_raw("-GNOME05",SDF_FILE_IS_RAW),230,128,256,NULL);
    fill_sound_buffer();
    for(int i=0;i<6;i++) {
        copy_sound_buffer_to_sdl(NULL,(Uint8*)data,sizeof data);
        for(int k=0;k<SDL_BUFFER_SIZE;k++) if(data[k]) exit(271);
    }
    qa_audio_reset();
    fprintf(trace,"PASS 17 score starts, instrument lookup, stereo output, duplicate suppression, pitch, gain and mute\n");fflush(trace);
}
