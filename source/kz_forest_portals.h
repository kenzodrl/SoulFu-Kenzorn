/* Forest portal readiness. Runtime-only facade closure; maps, actors and tree ownership stay intact. */
#ifndef KZ_FOREST_PORTALS_H
#define KZ_FOREST_PORTALS_H
static const char *kz_forest_portal_titles[]={
    "The Verdant Ruins",
    "Jungle Canopy Path",
    "Jungle Broken Terraces",
    "Jungle River Crossing",
    "Jungle Temple Court",
    "Jungle Cascade Gorge",
    "Jungle Flooded Ruins",
    "Jungle Fallen Giant",
    "Jungle Rocky Switchbacks",
    "Jungle Sacred Canopy",
    "Jungle Root Labyrinth",
    "Jungle Forgotten Court",
    "Jungle River Fork",
    "Jungle Ravine Crossing",
    "Jungle Withered Root Arena",
    "Jungle Sentinel Courtyard",
    "Jungle Compassion Shrine",
    "Jungle Grotto Passage"
};
static int kz_forest_portal_room(const unsigned char *srf) {
    unsigned int i;
    for(i=0;i<sizeof(kz_forest_portal_titles)/sizeof(kz_forest_portal_titles[0]);i++)
        if(!memcmp(srf,kz_forest_portal_titles[i],strlen(kz_forest_portal_titles[i])+1)) return i+1;
    return 0;
}
typedef struct {
    float base[3],out[2],side[2],half,height,cap[9][3][3];
    unsigned char wall,leaf;
} KzForestPortal;
static KzForestPortal kz_closed_portals[5];
static unsigned int kz_closed_portal_count=0;
static int kz_portal_closure_enabled=1; /* explicit diagnostic toggle, defaults on */
static void kz_portal_srf_point(const unsigned char *v,unsigned short id,float sn,float cs,float *p) {
    const unsigned char *q=v+6*id;
    float x=(signed short)sdf_read_unsigned_short((unsigned char*)q)/256.f;
    float y=(signed short)sdf_read_unsigned_short((unsigned char*)q+2)/256.f;
    p[0]=x*cs-y*sn;p[1]=x*sn+y*cs;p[2]=(signed short)sdf_read_unsigned_short((unsigned char*)q+4)/256.f;
}
static void kz_forest_portals_prepare(unsigned char *srf,unsigned short rotation,unsigned char *selected) {
    unsigned char *v,*wall,*tri;unsigned int nv,nw,n,g,k,j,slot,best;
    float sn=sinf(rotation*(2.f*PI/65536.f)),cs=cosf(rotation*(2.f*PI/65536.f));
    int kind=kz_forest_portal_room(srf);
    kz_closed_portal_count=0;
    if(!kind || !selected) return; /* null = editor / all connections */
    v=srf+sdf_read_unsigned_int(srf+SRF_VERTEX_OFFSET);nv=sdf_read_unsigned_short(v);v+=2;
    wall=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);nw=sdf_read_unsigned_short(wall);wall+=2;
    tri=srf+sdf_read_unsigned_int(srf+SRF_TRIANGLE_OFFSET);
    slot=(kind==1?28:25);
    for(k=0;k<slot;k++) tri+=2+12*sdf_read_unsigned_short(tri);
    n=sdf_read_unsigned_short(tri);tri+=2;
    if(!n || n%27 || n>135) return;
    for(g=0;g<n/27;g++){
        unsigned char *t=tri+g*27*12;
        unsigned short a=sdf_read_unsigned_short(t),b=sdf_read_unsigned_short(t+15*12+8);
        unsigned short c=sdf_read_unsigned_short(t+4),d=sdf_read_unsigned_short(t+15*12+4);
        float p[3],q[3],r[3],u[3],dist,score=1e9f;
        KzForestPortal z={0};
        if(a>=nv||b>=nv||c>=nv||d>=nv)continue;
        kz_portal_srf_point(v,a,sn,cs,p);kz_portal_srf_point(v,b,sn,cs,q);
        kz_portal_srf_point(v,c,sn,cs,r);kz_portal_srf_point(v,d,sn,cs,u);
        for(k=0;k<3;k++)z.base[k]=(p[k]+q[k])*.5f;
        z.out[0]=(r[0]+u[0])*.5f-z.base[0];z.out[1]=(r[1]+u[1])*.5f-z.base[1];
        dist=hypotf(z.out[0],z.out[1]);if(dist<.5f)continue;
        z.out[0]/=dist;z.out[1]/=dist;z.side[0]=-z.out[1];z.side[1]=z.out[0];
        z.half=hypotf(q[0]-p[0],q[1]-p[1])*.5f;z.height=0;
        best=255;
        for(k=0;k<nw;k++){
            unsigned short wa=sdf_read_unsigned_short(wall+3*k),wb=sdf_read_unsigned_short(wall+3*((k+nw-1)%nw));
            if((wall[3*k+2]&15)<ROOM_WALL_FLAG_LOW_DOOR || wa>=nv || wb>=nv)continue;
            kz_portal_srf_point(v,wa,sn,cs,p);kz_portal_srf_point(v,wb,sn,cs,q);
            dist=hypotf((p[0]+q[0])*.5f-z.base[0],(p[1]+q[1])*.5f-z.base[1]);
            if(dist<score){score=dist;best=k;}
        }
        if(best>=255 || score>5.f)continue;
        for(k=0;k<5;k++)if(selected[k]==best)break;
        if(k<5)continue;
        z.wall=(unsigned char)best;z.leaf=(kind==1?11:14);
        for(k=0;k<9;k++)for(j=0;j<3;j++){
            unsigned short id=sdf_read_unsigned_short(t+(16+k)*12+j*4);
            if(id>=nv)break;
            kz_portal_srf_point(v,id,sn,cs,z.cap[k][j]);
            z.cap[k][j][0]-=.09f*z.out[0];z.cap[k][j][1]-=.09f*z.out[1];
            if(z.cap[k][j][2]-z.base[2]>z.height)z.height=z.cap[k][j][2]-z.base[2];
        }
        if(z.half>1.5f && z.height>2.f && kz_closed_portal_count<5)kz_closed_portals[kz_closed_portal_count++]=z;
    }
}
static void kz_portal_v(const KzForestPortal *p,float x,float y,float h,float s,float t) {
    float v[3]={p->base[0]+p->side[0]*x+p->out[0]*y,p->base[1]+p->side[1]*x+p->out[1]*y,p->base[2]+h};
    float uv[2]={s,t};display_texpos(uv);display_vertex(v);
}
/* Low-poly foliage lobes, using the same native leaf map as the surrounding forest. */
static void kz_portal_bush(const KzForestPortal *p,float x,float y,float h,float rw,float rd,float rh,int seed) {
    int i;unsigned char col[3];
    for(i=0;i<7;i++){
        float a=(i+seed*.21f)*2.f*PI/7.f,b=(i+1+seed*.21f)*2.f*PI/7.f;
        float va=1.f+.09f*sinf((i+seed)*2.36f),vb=1.f+.09f*sinf((i+1+seed)*2.36f);
        float rax=rw*cosf(a)*va,ray=rd*sinf(a)*va,rbx=rw*cosf(b)*vb,rby=rd*sinf(b)*vb;
        float za=.10f*rh*sinf(i*1.9f+seed),zb=.10f*rh*sinf((i+1)*1.9f+seed);
        unsigned char l=(unsigned char)(185+25*sinf(a+.8f));
        col[0]=l;col[1]=l;col[2]=(unsigned char)(l*.94f);
        display_color(col);display_start_fan();
        kz_portal_v(p,x+.12f*rw,y,h+rh,.5f,1.f);
        kz_portal_v(p,x+rax,y+ray,h+za,0.f,.5f);
        kz_portal_v(p,x+rbx,y+rby,h+zb,1.f,.5f);display_end();
        col[0]=l*3/4;col[1]=l*3/4;col[2]=l*2/3;
        display_color(col);display_start_fan();
        kz_portal_v(p,x,y,h-rh,.5f,0.f);
        kz_portal_v(p,x+rbx,y+rby,h+zb,1.f,.5f);
        kz_portal_v(p,x+rax,y+ray,h+za,0.f,.5f);display_end();
    }
}
static void kz_forest_portals_draw(unsigned char *texture_data) {
    unsigned int i,k,j;
    if(!kz_portal_closure_enabled || !kz_closed_portal_count)return;
    display_blend_off();display_zbuffer_on();display_texture_on();display_shade_on();
    glDisable(GL_CULL_FACE);
    for(i=0;i<kz_closed_portal_count;i++){
        const KzForestPortal *p=kz_closed_portals+i;
        unsigned char c[3]={112,130,103};
        display_pick_texture(*((unsigned int*)(texture_data+8*p->leaf)));
        display_color(c);
        /* Exact cap fills all black interior; foliage is volumetric in front of it. */
        for(k=0;k<9;k++){
            display_start_fan();
            for(j=0;j<3;j++){const float *q=p->cap[k][j];float uv[2]={(q[0]-p->base[0])*p->side[0]*.32f+(q[1]-p->base[1])*p->side[1]*.32f,(q[2]-p->base[2])*.32f};
                display_texpos(uv);display_vertex((float*)q);}
            display_end();
        }
        /* Interwoven leaf clusters with roots meeting the trail: no billboard black gap. */
        kz_portal_bush(p,-.60f*p->half,.35f,.25f*p->height,.50f*p->half,1.22f,.29f*p->height,3+i);
        kz_portal_bush(p,.56f*p->half,.40f,.28f*p->height,.51f*p->half,1.14f,.32f*p->height,7+i);
        kz_portal_bush(p,.00f,.52f,.20f*p->height,.54f*p->half,1.42f,.24f*p->height,11+i);
        kz_portal_bush(p,-.31f*p->half,.92f,.61f*p->height,.47f*p->half,.86f,.27f*p->height,13+i);
        kz_portal_bush(p,.34f*p->half,1.04f,.65f*p->height,.46f*p->half,.87f,.29f*p->height,17+i);
    }
    display_cull_on();
}
#endif
