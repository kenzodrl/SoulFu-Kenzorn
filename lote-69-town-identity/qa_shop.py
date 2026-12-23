"""Extend private test driver to use existing map shop particles, never create fake counters."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='    if(!strcmp(word,"hop") || !strcmp(word,"meet")) {'
assert s.count(a)==1
s=s.replace(a,'''    if(!strcmp(word,"shopmeet")) {
        int kind=0, found=0;
        if(sscanf(rest,"%d %d",&p,&kind)!=2 || !qa_nav_hero(p)) qa_nav_fail("bad actual shop",rest);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        unsigned char *h=qa_nav_hero(p);
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==kind) {
            float at[3]; memcpy(at,main_particle_data[i],12);at[2]-=8.3f; // actual shop particle sits 8.65ft above floor
            memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
            fprintf(qa_nav_log,"ACTUAL SHOP type=%d x=%.2f y=%.2f z=%.2f\\n",kind,at[0],at[1],at[2]);found++;
        }
        if(found!=1) qa_nav_fail("expected one existing map shop",rest);
        return 1;
    }
'''+a)
p.write_text(s)
