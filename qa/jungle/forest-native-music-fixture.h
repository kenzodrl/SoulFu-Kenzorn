/* Music-only private native fixture. SDL is paused; callback samples are
   checked in memory only for the four supplied PCM recordings.
   Legacy MUS requests are intercepted by the CI test wrapper, never sounded. */
static void sf_music_expect(int id,const char *label,FILE *f){
 if(kz_pcm_music_current.id!=id||!kz_pcm_music_current.data||
    kz_pcm_music_current.mode!=MUSIC_PLAY||music_mode!=MUSIC_STOP)
   sf_fail("wrong/duplicated native Forest stream",label);
 fprintf(f,"PASS %s track=%s cursor=%u\n",label,kz_pcm_music_names[id-1],kz_pcm_music_current.pos);fflush(f);
}
static void sf_music_legacy_expect(const char *name,const char *label,FILE *f){
 if(kz_pcm_music_current.id||strcmp(kz_qa_legacy_music,name)){
   fprintf(f,"FAIL %s expected=%s actual=%s PCM id=%d\n",label,name,kz_qa_legacy_music,kz_pcm_music_current.id);fflush(f);
   sf_fail("wrong original MUS request or Forest stream left active",label);
 }
 fprintf(f,"PASS %s legacy=%s (no playback)\n",label,kz_qa_legacy_music);fflush(f);
}
static void sf_music_select_room(int cur,int next){
 intptr_t args[2]={cur,next};sf_core_call("PGAMEMUS","MUSIC",NULL,2,args);
}
static void sf_music_callback(unsigned frames,signed short *out){
 copy_sound_buffer_to_sdl(NULL,(Uint8*)out,(int)(frames*4u));
}
static int sf_music_scaled(int v){return (v*255)>>8;}
static void sf_music_assets(const char *path){
 SDL_PauseAudio(1);main_volume=255;kz_music_set_volume(255);
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write","music assets");
 for(int i=0;i<4;i++){
   const char *name=kz_pcm_music_names[i];unsigned char *raw=sf_find((char*)name,SDF_FILE_IS_RAW);
   unsigned int count=*((unsigned int*)raw);
   if(count!=3969000u||kz_pcm_music_id(raw)!=i+1)sf_fail("native stereo RAW sample count not 90 seconds at 22050",name);
   const signed short *samples=(const signed short*)(raw+4);
   int peak=0;long long squares=0,stereo_delta=0;
   for(unsigned int p=0;p<count;p++){
      int v=samples[p],abs_v=v<0?-v:v;if(abs_v>peak)peak=abs_v;squares+=(long long)v*v;
      if(!(p&1u))stereo_delta+=abs(v-samples[p+1]);
   }
   if(peak<=1000||peak>=32767||squares==0||stereo_delta==0)sf_fail("decoded PCM silent, clipped or lost stereo",name);
   sound_reset_channels();memset(sound_buffer,0,sizeof sound_buffer);sound_buffer_read=sound_buffer_advancement=0;
   // The existing single global mixer is used, with the only new stream.
   play_music(raw,0,MUSIC_PLAY);sf_music_expect(i+1,"native RAW selection",f);
   signed short output[2];
   sf_music_callback(1,output);
   if(output[0]||output[1]||kz_pcm_music_current.pos!=2)sf_fail("20ms launch fade not native stereo",name);
   kz_pcm_music_fade=0;memset(&kz_pcm_music_fading,0,sizeof kz_pcm_music_fading);
   kz_pcm_music_current.pos=10000;
   sf_music_callback(1,output);
   if(output[0]!=sf_music_scaled(samples[10000])||output[1]!=sf_music_scaled(samples[10001])||kz_pcm_music_current.pos!=10002)
      sf_fail("PCM channel order or native device rate changed",name);
   // A same-track request must keep cursor (normal room transition/re-entry).
   for(int j=0;j<4;j++)play_music(raw,0,MUSIC_PLAY);
   if(kz_pcm_music_current.pos!=10002||kz_pcm_music_fade)sf_fail("same music restarted",name);
   // No click at wrap: last pair blends to the actual start-overlap endpoint.
   kz_pcm_music_current.pos=count-2;
   sf_music_callback(1,output);
   if(kz_pcm_music_current.pos!=KZ_PCM_LOOP_SAMPLES||
      output[0]!=sf_music_scaled(samples[KZ_PCM_LOOP_SAMPLES-2])||output[1]!=sf_music_scaled(samples[KZ_PCM_LOOP_SAMPLES-1]))
      sf_fail("PCM loop boundary invalid",name);
   sf_music_callback(1,output);
   if(output[0]!=sf_music_scaled(samples[KZ_PCM_LOOP_SAMPLES])||output[1]!=sf_music_scaled(samples[KZ_PCM_LOOP_SAMPLES+1]))
      sf_fail("loop continuation wrong",name);
   unsigned int pos=kz_pcm_music_current.pos;
   kz_music_set_volume(0);sf_music_callback(1,output);
   if(output[0]||output[1]||kz_pcm_music_current.pos!=pos+2)sf_fail("music mute leaked or restarted playhead",name);
   kz_music_set_volume(128);sf_music_callback(1,output);
   if(output[0]!=((samples[pos+2]*128)>>8)||output[1]!=((samples[pos+3]*128)>>8))sf_fail("master music volume not obeyed",name);
   kz_music_set_volume(255);
   fprintf(f,"PASS %s stereo 22050Hz 90s, %u samples peak %d rms %.1f, native 5ms loop, unchanged cursor/mute/volume\n",name,count,peak,sqrt((double)squares/count));fflush(f);
 }
 sound_reset_channels();memset(sound_buffer,0,sizeof sound_buffer);sound_buffer_read=0;
 // Establish test-only queued buffers and two channel ownership tags; no
 // generated waveform or legacy note is played. Only the tracker is cut.
 channel_active[0]=channel_active[1]=TRUE;unused_channel_count=MAX_CHANNEL-2;
 for(int i=0;i<MAX_CHANNEL-2;i++)unused_channel[i]=i+2;
 kz_tracker_channel[0]=FALSE;kz_tracker_channel[1]=TRUE;
 sound_buffer[0]=47;kz_tracker_buffer[0]=29;kz_tracker_buffer[KZ_PCM_SWAP_SAMPLES]=23;
 play_music(sf_find("FREXPLOR",SDF_FILE_IS_RAW),0,MUSIC_PLAY);
 if(!channel_active[0]||channel_active[1]||unused_channel_count!=MAX_CHANNEL-1||
    sound_buffer[0]!=47||kz_tracker_buffer[0]!=29||kz_tracker_buffer[KZ_PCM_SWAP_SAMPLES])
    sf_fail("Forest PCM transition cut or remixed SFX","tracker ownership");
 fprintf(f,"PASS tracker-only cutoff preserves queued positional SFX; no duplicate channel consumed\n");
 sound_reset_channels();memset(sound_buffer,0,sizeof sound_buffer);
 fclose(f);
}

static void sf_music_native_route(const char *path){
 SDL_PauseAudio(1);kz_music_set_volume(255);
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write","music state");
 sf_campaign_party(2);sf_campaign_setup(142,"MAPGEN");
 int stair=sf_campaign_id("SEWERST0"),city=sf_campaign_id("ELFTWN0"),jag=sf_campaign_id("JUNGBOS0");
 int root=sf_campaign_id("JUNGBOS1"),shrine=sf_campaign_id("JUNGSHRN"),transition=sf_campaign_id("JUNGCAV0"),caves=sf_campaign_id("CAVES000");
 sf_core_clear();intptr_t args[1]={stair};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,args);
 sf_campaign_spawn_players(2);
 sf_music_select_room(stair,stair);sf_music_legacy_expect("FOREST","Sewers original",f);
 sf_campaign_step(stair+1,TRUE,f);sf_music_expect(1,"real entry from Sewers",f);
 signed short pair[2];sf_music_callback(1,pair);
 unsigned int cursor=kz_pcm_music_current.pos;
 sf_campaign_step(stair+2,TRUE,f);sf_music_expect(1,"ordinary-room transition",f);
 if(kz_pcm_music_current.pos!=cursor)sf_fail("exploration restarted on real room doorway","music");
 sf_campaign_route_to(city,f);sf_music_expect(2,"city only",f);
 sf_music_callback(1,pair);cursor=kz_pcm_music_current.pos;
 sf_music_select_room(city,city);sf_music_expect(2,"same city reload selection",f);
 if(kz_pcm_music_current.pos!=cursor)sf_fail("same city music restarted","music");
 int parent=kz_tame_u16(map_room_data[city]+14);
 sf_campaign_step(parent,TRUE,f);sf_music_expect(1,"city exit to exploration",f);
 sf_campaign_route_to(jag,f);sf_music_expect(1,"Jaguar room before reveal",f);
 sf_jhero=sf_core_hero(0);sf_jother=sf_core_hero(1);
 sf_jag_trigger_real();sf_music_expect(3,"actual Jaguar reveal",f);
 sf_music_callback(1,pair);cursor=kz_pcm_music_current.pos;
 // Same single shared music stream in co-op and repeat requests.
 for(int n=0;n<4;n++)sf_music_select_room(jag,jag);
 if(kz_pcm_music_current.pos!=cursor)sf_fail("duplicate co-op music restarted Jaguar","music");
 int back=sf_campaign_side(jag,FALSE),forward=sf_campaign_side(jag,TRUE);
 sf_campaign_step(back,TRUE,f);sf_music_expect(1,"retreat from encounter",f);
 sf_campaign_step(jag,TRUE,f);sf_music_expect(1,"re-entry before new reveal",f);
 sf_jhero=sf_core_hero(0);sf_jother=sf_core_hero(1);
 sf_jag_trigger_real();sf_music_expect(3,"new actual reveal after retreat",f);
 sf_jag_wait_intro();
 global_attacker=local_player_character[0];global_attack_spin=0;
 damage_character(sf_hazard_index(sf_jag),DAMAGE_EDGE,255,0,TEAM_GOOD);
 if(sf_jag[82]||sf_jag_mask())sf_fail("Jaguar lethal not pending terminal","music");
 sf_music_expect(3,"lethal blow until terminal",f);
 sf_tick(415);
 if(!sf_jag_mask())sf_fail("native terminal Jaguar reward never authorized","music");
 sf_music_expect(1,"Jaguar terminal defeat",f);
 sf_campaign_step(back,TRUE,f);sf_campaign_step(jag,TRUE,f);sf_music_expect(1,"defeated Jaguar re-entry",f);
 sf_campaign_step(forward,TRUE,f);sf_music_expect(1,"post Jaguar exploration",f);

 // The original core pickup system has already been validated; stage only
 // collected core prerequisite in this focused music fixture. All three
 // deposits/awakening/terminal callbacks are the real SSC/native events.
 for(int i=0;i<3;i++)kz_forest_quest.stage[i]=KZ_CORE_COLLECTED;
 sf_campaign_route_to(root,f);sf_music_expect(1,"dormant Guardian room",f);
 sf_core_deposit(0);sf_music_expect(1,"first actual altar",f);
 sf_core_deposit(1);sf_music_expect(1,"second actual altar",f);
 sf_core_deposit(2);sf_music_expect(4,"third authenticated altar awakens boss",f);
 sf_core_safe_heroes(0,-18);sf_tick(110);
 unsigned char *boss=sf_core_find("CJROOTBS",-1);if(!boss||boss[78]!=TEAM_MONSTER||!boss[82])sf_fail("native awakening failed","music");
 global_attacker=local_player_character[0];global_attack_spin=32768;
 damage_character(sf_hazard_index(boss),DAMAGE_BASH,255,0,TEAM_GOOD);
 if(boss[82]||kz_forest_read(6,0))sf_fail("Guardian lethal not pending terminal","music");
 sf_music_expect(4,"Guardian lethal until terminal",f);
 for(int n=0;n<115&&!kz_forest_read(6,0);n++)sf_tick(1);
 if(!kz_forest_read(6,0))sf_fail("native Guardian terminal missing","music");
 sf_music_expect(1,"Guardian terminal defeat",f);
 sf_campaign_step(shrine,TRUE,f);sf_music_expect(1,"Compassion shrine exploration",f);
 sf_campaign_step(transition,TRUE,f);sf_music_expect(1,"exit Grotto exploration",f);
 sf_campaign_step(caves,TRUE,f);sf_music_legacy_expect("MINES","original Caves after Forest",f);
 fclose(f);
}
static void sf_music_old_world(const char *path){
 SDL_PauseAudio(1);FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write","music old");
 sf_campaign_party(1);sf_campaign_setup(2017,"KZOLDMAP");
 for(int i=0;i<num_map_room;i++)if(map_room_data[i][31]==11)sf_fail("legacy world acquired Forest","music");
 int cave=sf_campaign_id("CAVES000"),gnome=sf_campaign_id("CAVESTN0"),sewer=sf_campaign_id("SEWERST0");
 sf_music_select_room(cave,cave);sf_music_legacy_expect("MINES","original no-Forest Caves",f);
 sf_music_select_room(gnome,gnome);sf_music_legacy_expect("TOWN","original gnome town",f);
 sf_music_select_room(sewer,sewer);sf_music_legacy_expect("FOREST","original Sewers no-Forest",f);
 sf_music_select_room(0,0);sf_music_legacy_expect("CUTSCENE","original Castle",f);
 fclose(f);
}
