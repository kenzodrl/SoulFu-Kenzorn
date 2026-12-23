"""Extend private test driver to use existing map shop particles, never create fake counters."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='    if(!strcmp(word,"hop") || !strcmp(word,"meet")) {'
assert s.count(a)==1
s=s.replace(a,'''    if(!strcmp(word,"innhelper")) {
        int row=0, found=0;char name[16]={0};
        if(sscanf(rest,"%d %15s %d",&p,name,&row)!=3 || !qa_nav_hero(p)) qa_nav_fail("bad inn helper",rest);
        unsigned char *entry=sdf_find_filetype(name,SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        unsigned short owner=local_player_character[p];
        for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && main_character_script_start[i]==run) {
            unsigned char *h=main_character_data[i];
            if(kz_word(h+76)==owner && h[78]==TEAM_GOOD && h[73]==1 && (h[240]>>7)==row) found++;
        }
        if(found!=1) qa_nav_fail("wrong helper purchased at inn",rest);
        fprintf(qa_nav_log,"PASS inn actual helper %s row=%d owner=%d\\n",name,row,owner);
        return 1;
    }
    if(!strcmp(word,"townrespawn")) {
        unsigned char *h=qa_nav_hero(0);float at[3];memcpy(at,h,12);
        if(hypotf(at[0],at[1])>4.f || fabsf(at[2])>.35f)
            qa_nav_fail("actual respawn did not land in open civic plaza",rest);
        fprintf(qa_nav_log,"PASS native open respawn plaza %.2f %.2f %.2f\\n",at[0],at[1],at[2]);
        return 1;
    }
    if(!strcmp(word,"lakeboat")) {
        unsigned char *entry=sdf_find_filetype("CROWBOAT",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        int found=0;
        for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && main_character_script_start[i]==run) {
            float at[3];memcpy(at,main_character_data[i],12);
            unsigned short flags=kz_word(main_character_data[i]+60);
            fprintf(qa_nav_log,"REAL ROWBOAT %.2f %.2f %.2f flags=%u water=%.2f\\n",at[0],at[1],at[2],flags,room_water_level);
            if(!(flags&CHAR_IN_WATER) || room_water_type!=WATER_TYPE_WATER) qa_nav_fail("rowboat not in native water",rest);
            found++;
        }
        if(found!=1) qa_nav_fail("expected one actual native rowboat",rest);
        fprintf(qa_nav_log,"PASS actual functional rowboat in water\\n");
        return 1;
    }
    if(!strcmp(word,"lakeapproach")) {
        unsigned char *h=qa_nav_hero(0);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        float c=0.f,sn=0.f;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==14) {
            float m[3];memcpy(m,main_particle_data[i],12);const float len=5.1f*5.1f+43.f*43.f;
            c=(5.1f*m[0]+43.f*m[1])/len;sn=(5.1f*m[1]-43.f*m[0])/len;
        }
        if(fabsf(c*c+sn*sn-1.f)>.02f) qa_nav_fail("cannot orient lake from real marker",rest);
        float at[3]={-49.5f*c-48.f*sn,-49.5f*sn+48.f*c,0.f};
        at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
        if(at[2]<room_water_level) qa_nav_fail("lake approach not dry bank",rest);
        memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
        camera_rotation_xy[X]=(unsigned short)(int)(atan2f(sn,-c)*65536.f/(2.f*3.14159265f));
        camera_rotation_add_xy[X]=0;
        fprintf(qa_nav_log,"LAKE APPROACH %.2f %.2f %.2f\\n",at[0],at[1],at[2]);
        return 1;
    }
    if(!strcmp(word,"lakeswimcheck")) {
        unsigned char *h=qa_nav_hero(0);float at[3];memcpy(at,h,12);
        unsigned short flags=kz_word(h+60);
        fprintf(qa_nav_log,"LAKE SWIM world %.2f %.2f %.2f flags=%u action=%u water=%.2f\\n",at[0],at[1],at[2],flags,h[65],room_water_level);
        if(!(flags&CHAR_IN_WATER) || room_water_type!=WATER_TYPE_WATER)
            qa_nav_fail("hero did not walk into native water",rest);
        fprintf(qa_nav_log,"PASS hero entered real lake from dry bank by normal movement\\n");
        return 1;
    }
    if(!strcmp(word,"innapproach")) {
        // The actual campaign loads TOWN000 rotated -135 degrees.
        // Locate this rotation from the real recruitment marker rather
        // than teleporting to the unrotated authoring coordinates.
        unsigned char *h=qa_nav_hero(0);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        float c=0.f, sn=0.f;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==14) {
            float m[3];memcpy(m,main_particle_data[i],12);
            const float len=5.1f*5.1f+43.f*43.f;
            c=(5.1f*m[0]+43.f*m[1])/len;
            sn=(5.1f*m[1]-43.f*m[0])/len;
        }
        if(fabsf(c*c+sn*sn-1.f)>.02f) qa_nav_fail("cannot orient inn from real marker",rest);
        float at[3]={-7.f*c-37.2f*sn,-7.f*sn+37.2f*c,0.f};
        at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
        memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
        camera_rotation_xy[X]=(unsigned short)(int)(atan2f(sn,-c)*65536.f/(2.f*3.14159265f));
        camera_rotation_add_xy[X]=0;
        fprintf(qa_nav_log,"INN APPROACH world %.2f %.2f %.2f camera=%u\\n",at[0],at[1],at[2],camera_rotation_xy[X]);
        return 1;
    }
    if(!strcmp(word,"innwalkcheck")) {
        unsigned char *h=qa_nav_hero(0);float at[3];memcpy(at,h,12);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        float c=0.f,sn=0.f;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==14) {
            float m[3];memcpy(m,main_particle_data[i],12);const float len=5.1f*5.1f+43.f*43.f;
            c=(5.1f*m[0]+43.f*m[1])/len;sn=(5.1f*m[1]-43.f*m[0])/len;
        }
        float lx=c*at[0]+sn*at[1],ly=-sn*at[0]+c*at[1];
        fprintf(qa_nav_log,"INN WALK world %.2f %.2f %.2f local %.2f %.2f\\n",at[0],at[1],at[2],lx,ly);
        if(fabsf(lx+7.f)>3.f || ly<40.65f || ly>47.f ||
           at[2]<.78f || at[2]>1.25f) qa_nav_fail("did not actually walk onto deck",rest);
        fprintf(qa_nav_log,"PASS walked onto real wood deck %.2f %.2f %.2f\\n",at[0],at[1],at[2]);
        return 1;
    }
    if(!strcmp(word,"shopmeet")) {
        int kind=0, found=0;
        if(sscanf(rest,"%d %d",&p,&kind)!=2 || !qa_nav_hero(p)) qa_nav_fail("bad actual shop",rest);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        unsigned char *h=qa_nav_hero(p);
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==kind) {
            float at[3]; memcpy(at,main_particle_data[i],12);if(kind!=14) at[2]-=8.3f; // recruitment is ground-level, others elevated
            memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
            fprintf(qa_nav_log,"ACTUAL SHOP type=%d x=%.2f y=%.2f z=%.2f\\n",kind,at[0],at[1],at[2]);found++;
        }
        if(found!=1) qa_nav_fail("expected one existing map shop",rest);
        return 1;
    }
'''+a)
p.write_text(s)
