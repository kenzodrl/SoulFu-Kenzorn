/* Private renderer fixture: use the exact native map records, native SRF
   minimap triangles, native wall centers and current map transforms.
   No simulated world coordinates or unsigned path invented for the picture. */
static void sf_exploration_dump_shape(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write map geometry",path);
 int first=sf_campaign_id("SEWERST0"),last=sf_campaign_id("JUNGCAV0")+1;
 for(int i=first;i<=last;i++){
   unsigned char *r=map_room_data[i],*srf=model_slot_get_ptr(r),name[9]={0};
   kz_name(r,name,SDF_FILE_IS_SRF);
   float x=((int)kz_tame_u16(r+4)-32768)*10.f,y=((int)kz_tame_u16(r+6)-32768)*10.f,z=0.f;
   unsigned short rot=kz_tame_u16(r+8);
   float angle=rot*(2.f*PI/65536.f),sine=sinf(angle),cosine=cosf(angle),temp_xyz[3],vertex_xyz[3];
   unsigned char *vertex_data=srf+sdf_read_unsigned_int(srf+SRF_VERTEX_OFFSET)+2;
   unsigned char *minimap=srf+sdf_read_unsigned_int(srf+SRF_MINIMAP_OFFSET);
   unsigned int triangles=sdf_read_unsigned_short(minimap);minimap+=2;
   unsigned char *wall=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);
   unsigned int nw=sdf_read_unsigned_short(wall);wall+=2;
   fprintf(f,"ROOM %d %s %.3f %.3f %u %u %u\n",i,name,x,y,rot,r[12],r[13]);
   /* Exactly the vertex transform used by native room_draw_srf and map collision. */
   for(unsigned t=0;t<triangles;t++){
     fprintf(f,"TRI %d",i);
     for(int k=0;k<3;k++){
       unsigned short m=sdf_read_unsigned_short(minimap+6*t+2*k);
       room_draw_srf_vertex_helper(m);
       fprintf(f," %.3f %.3f",vertex_xyz[0],vertex_xyz[1]);
     }
     fputc('\n',f);
   }
   fprintf(f,"WALL %d",i);
   for(unsigned t=0;t<nw;t++){
     unsigned short m=sdf_read_unsigned_short(wall+3*t);
     room_draw_srf_vertex_helper(m);
     fprintf(f," %.3f %.3f",vertex_xyz[0],vertex_xyz[1]);
   }
   fputc('\n',f);
   for(int k=0;k<5;k++){
     int peer=kz_tame_u16(r+14+2*k);
     if(peer<=i||peer>last||peer<first)continue;
     unsigned char *b=map_room_data[peer],*bsrf=model_slot_get_ptr(b);
     int reverse=sf_campaign_slot(peer,i);
     float a_xyz[3]={x,y,0.f},b_xyz[3]={((int)kz_tame_u16(b+4)-32768)*10.f,((int)kz_tame_u16(b+6)-32768)*10.f,0.f};
     float ad[3],bd[3];
     room_find_wall_center(srf,rot,r[24+k],ad,a_xyz,0.f);
     room_find_wall_center(bsrf,kz_tame_u16(b+8),b[24+reverse],bd,b_xyz,0.f);
     fprintf(f,"EDGE %d %d %u %u %.3f %.3f %.3f %.3f\n",i,peer,r[24+k],b[24+reverse],ad[0],ad[1],bd[0],bd[1]);
   }
 }
 fclose(f);
}
static void sf_exploration_map(unsigned int seed,int party,const char *prefix){
 char path[1200];master_music_volume=0;
 sf_campaign_party(party);sf_campaign_setup(seed,"MAPGEN");
 snprintf(path,sizeof path,"%s-report.txt",prefix);
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write map report",path);
 fprintf(f,"NATIVE MAPGEN seed=%u party=%d ",seed,party);
 sf_campaign_validate(TRUE,party,f);fclose(f);
 snprintf(path,sizeof path,"%s-graph.txt",prefix);sf_campaign_dump_graph(path);
 snprintf(path,sizeof path,"%s-shape.txt",prefix);sf_exploration_dump_shape(path);
}
/* The preceding production header is copied byte-for-byte under private names
   for this CI only. MAPGEN invokes it through the same native dispatch on demand.
   Loading an actual old KZS3 campaign uses the normal, new loader unchanged. */
static void sf_exploration_legacy3(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("legacy KZS3 report",path);
 sf_campaign_party(2);
 kz_test_old_forest_generation=1;
 sf_campaign_setup(142,"MAPGEN");
 kz_test_old_forest_generation=0;
 int city=sf_campaign_id("ELFTWN0"),stair=sf_campaign_id("SEWERST0");
 if(city!=stair+1||sf_campaign_degree(city)!=2)sf_fail("preceding native KZS3 graph was not the original two-door city","legacy3");
 int last=sf_campaign_id("JUNGCAV0"),cave=sf_campaign_id("CAVES000"),edges=0,junctions=0;
 for(int i=city;i<=last;i++){
   if(sf_campaign_degree(i)>=3)junctions++;
   for(int k=0;k<5;k++){int peer=kz_tame_u16(map_room_data[i]+14+2*k);if(peer>i&&peer<=last)edges++;}
 }
 fprintf(f,"BASELINE seed=142 party=2 citydist=%d citydegree=%d cycles=%d junctions=%d exitdist=%d\n",sf_campaign_distance(stair,city,-1),sf_campaign_degree(city),edges-18+1,junctions,sf_campaign_distance(stair,cave,-1));
 sf_core_clear();intptr_t args[1]={city};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,args);
 sf_campaign_spawn_players(2);
 static unsigned char graph[255][40];unsigned short count=num_map_room;
 memcpy(graph,map_room_data,count*40);
 sf_core_save_restore(3);
 if(num_map_room!=count||memcmp(graph,map_room_data,count*40)||map_current_room!=city||sf_campaign_degree(city)!=2)
   sf_fail("existing KZS3 graph remodeled on load","legacy3");
 fprintf(f,"PASS preceding native KZS3 Forest world %u rooms, city still original degree 2 at entry; graph saved and loaded byte-identical\n",count);
 fclose(f);
}
