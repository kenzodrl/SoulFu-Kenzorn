/* Native stereo PCM music for the four supplied Forest recordings.
   Legacy MUS sequencing is not replaced. Its notes are mixed separately so
   a Forest switch does not stop or clear any queued positional SFX.
   The four known RAW payloads are decoded by the normal OGG loader at 22050Hz
   stereo interleaved. Other RAW files remain ordinary mono effects. */
#ifndef KZ_PCM_MUSIC_H
#define KZ_PCM_MUSIC_H
#define KZ_PCM_SWAP_FRAMES 441u /* 20ms device-rate transition */
#define KZ_PCM_LOOP_FRAMES 110u /* 5ms loop seam, user PCM samples only */
#define KZ_PCM_SWAP_SAMPLES (KZ_PCM_SWAP_FRAMES*2u)
#define KZ_PCM_LOOP_SAMPLES (KZ_PCM_LOOP_FRAMES*2u)
typedef struct {
    const signed short *data;
    unsigned int count,pos;
    unsigned char id,mode;
} KzPcmMusic;
static const char *kz_pcm_music_names[4]={"FREXPLOR","ELFRUINS","JAGMUSIC","ROOTMUS"};
static KzPcmMusic kz_pcm_music_current, kz_pcm_music_fading;
static unsigned int kz_pcm_music_fade;
static signed int kz_tracker_buffer[SOUND_BUFFER_SIZE];
static unsigned char kz_tracker_channel[MAX_CHANNEL], kz_tracker_note_active;
static int kz_music_audio_ready;

static void kz_music_lock(void){if(kz_music_audio_ready)SDL_LockAudio();}
static void kz_music_unlock(void){if(kz_music_audio_ready)SDL_UnlockAudio();}
static void kz_music_set_volume(unsigned char volume){
    kz_music_lock();master_music_volume=volume;kz_music_unlock();
}
static int kz_pcm_music_id(unsigned char *raw){
    if(!raw)return 0;
    for(int n=0;n<4;n++){
        unsigned char *e=sdf_find_filetype((char*)kz_pcm_music_names[n],SDF_FILE_IS_RAW);
        if(e&&sdf_index_get_data(e)==raw){
            unsigned int count=*((unsigned int*)raw);
            unsigned int size=sdf_read_unsigned_int(e+4)&0x00ffffffu;
            if(count>=KZ_PCM_LOOP_SAMPLES*2u && !(count&1u) && count<0x007fffffu && size==count*2u+4u)
                return n+1;
            log_message("ERROR: Invalid supplied Forest stereo RAW %s",kz_pcm_music_names[n]);
            return -1;
        }
    }
    return 0;
}
/* Never copy, transpose or synthesize a melody. At the loop boundary a tiny
   overlap blends only the last and first native stereo samples of this asset.
   Both L/R use identical frame weights. The next sample follows the overlap. */
static int kz_pcm_music_track_sample(KzPcmMusic *t){
    if(!t->data||!t->count||t->pos>=t->count)return 0;
    unsigned int p=t->pos++;
    int v=t->data[p];
    if(t->mode==MUSIC_PLAY && p>=t->count-KZ_PCM_LOOP_SAMPLES){
        unsigned int off=p-(t->count-KZ_PCM_LOOP_SAMPLES);
        unsigned int w=off>>1;
        int start=t->data[off];
        v=(v*(int)(KZ_PCM_LOOP_FRAMES-1u-w)+start*(int)w)/(int)(KZ_PCM_LOOP_FRAMES-1u);
    }
    if(t->pos==t->count){
        if(t->mode==MUSIC_PLAY)t->pos=KZ_PCM_LOOP_SAMPLES;
        else memset(t,0,sizeof *t);
    }
    return v;
}
/* Called from the SDL callback only (or the paused private QA renderer). */
static int kz_pcm_music_sample(void){
    if(!kz_pcm_music_current.data&&!kz_pcm_music_fade)return 0;
    int v=kz_pcm_music_track_sample(&kz_pcm_music_current);
    if(kz_pcm_music_fade){
        unsigned int remain=(kz_pcm_music_fade+1u)>>1;
        int old=kz_pcm_music_track_sample(&kz_pcm_music_fading);
        v=(v*(int)(KZ_PCM_SWAP_FRAMES-remain)+old*(int)remain)/(int)KZ_PCM_SWAP_FRAMES;
        if(--kz_pcm_music_fade==0)memset(&kz_pcm_music_fading,0,sizeof kz_pcm_music_fading);
    }
    if(master_music_volume<=2)return 0;
    return (v*(int)master_music_volume)>>8;
}
static void kz_pcm_music_clear_locked(void){
    memset(&kz_pcm_music_current,0,sizeof kz_pcm_music_current);
    memset(&kz_pcm_music_fading,0,sizeof kz_pcm_music_fading);
    kz_pcm_music_fade=0;
}
static void kz_pcm_music_leave(void){
    kz_music_lock();
    if(kz_pcm_music_current.data){
        kz_pcm_music_fading=kz_pcm_music_current;
        memset(&kz_pcm_music_current,0,sizeof kz_pcm_music_current);
        kz_pcm_music_fade=KZ_PCM_SWAP_SAMPLES;
    }
    kz_music_unlock();
}
/* Called under the SDL lock. Cut only tracker-origin channels; retain SFX,
   including the original roaring/impact cues. Smooth the already queued
   tracker samples over 20ms rather than interrupting a waveform abruptly. */
static void kz_tracker_cut_locked(void){
    for(int n=0;n<MAX_CHANNEL;n++)if(channel_active[n]&&kz_tracker_channel[n]){
        channel_active[n]=FALSE;
        if(unused_channel_count<MAX_CHANNEL)unused_channel[unused_channel_count++]=n;
    }
    unsigned short at=sound_buffer_read;
    for(unsigned int n=0;n<SOUND_BUFFER_SIZE;n++,at++){
        if(n<KZ_PCM_SWAP_SAMPLES)
            kz_tracker_buffer[at]=(int)(((long long)kz_tracker_buffer[at])*(KZ_PCM_SWAP_FRAMES-(n>>1))/KZ_PCM_SWAP_FRAMES);
        else kz_tracker_buffer[at]=0;
    }
}
static void kz_pcm_music_select(unsigned char *raw,int id,unsigned char mode){
    kz_music_lock();
    if(kz_pcm_music_current.id==id&&kz_pcm_music_current.mode==mode&&kz_pcm_music_current.data==(const signed short*)(raw+4)){
        kz_music_unlock();return; /* same room soundtrack never restarts */
    }
    kz_tracker_cut_locked();
    music_file_instrument=NULL;music_file_note=NULL;music_mode=MUSIC_STOP;
    kz_pcm_music_fading=kz_pcm_music_current;
    kz_pcm_music_current=(KzPcmMusic){(const signed short*)(raw+4),*((unsigned int*)raw),0,(unsigned char)id,mode};
    kz_pcm_music_fade=KZ_PCM_SWAP_SAMPLES;
    kz_music_unlock();
}
#endif
