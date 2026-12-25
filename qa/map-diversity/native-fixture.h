/* QA only: print complete graph records after the real MAPGEN.Setup callback. */
static void sf_mapdiversity(int start,int samples,const char *path) {
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write audit graph",path);
 sf_campaign_party(1);master_music_volume=0;
 unsigned char *gen=sf_find("MAPGEN",SDF_FILE_IS_RUN);
 if(!gen)sf_fail("native MAPGEN missing",path);
 fprintf(f,"DOMAIN %u %u\n",max_random,and_random);fflush(f);
 for(int t=0;t<samples;t++){
   unsigned seed=(unsigned)(71+(start+t)*509)&65535u;
   fprintf(f,"START %u\n",seed);fflush(f);
   main_video_frame=seed;map_current_room=0;map_clear();
   fast_run_script(gen,FAST_FUNCTION_SETUP,mainbuffer);
   fprintf(f,"BEGIN %u %u\n",seed,num_map_room);fflush(f);
   if(num_map_room==0||num_map_room>255){fprintf(f,"FAILED %u empty_or_invalid\n",seed);fflush(f);continue;}
   for(int i=0;i<num_map_room;i++){
     unsigned char *r=map_room_data[i],name[9]={0};
     if(!kz_name(r,name,SDF_FILE_IS_SRF))sf_fail("native SRF lookup failed",path);
     fprintf(f,"ROOM %d %u %s %u %u %u\n",i,r[31],name,kz_tame_u16(r+8),r[12],r[13]);
     for(int d=0;d<5;d++){
       int peer=kz_tame_u16(r+14+2*d);
       if(peer==65535)continue;
       if(peer<0||peer>=num_map_room||peer==i)sf_fail("invalid door peer",path);
       int rev=-1;for(int k=0;k<5;k++)if(kz_tame_u16(map_room_data[peer]+14+2*k)==i){if(rev>=0)sf_fail("duplicate reciprocal door",path);rev=k;}
       if(rev<0)sf_fail("non-reciprocal native door",path);
       if(i<peer)fprintf(f,"EDGE %d %d %u %u\n",i,peer,r[24+d],map_room_data[peer][24+rev]);
     }
   }
   fprintf(f,"END %u\n",seed);fflush(f);
   if(t==0){
       unsigned short count=num_map_room;static unsigned char snap[255][40];memcpy(snap,map_room_data,count*40);
       main_video_frame=seed;map_current_room=0;map_clear();fast_run_script(gen,FAST_FUNCTION_SETUP,mainbuffer);
       if(num_map_room!=count||memcmp(snap,map_room_data,count*40))sf_fail("seed failed deterministic replay",path);
       fprintf(f,"REPLAY %u identical\n",seed);fflush(f);
   }
 }
 fclose(f);
}
