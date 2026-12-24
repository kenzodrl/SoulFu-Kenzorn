/* Render-only per-tree camera occlusion for authored jungle titles.
 * The JNGOCC metadata indexes real, unchanged native SRF vertices.
 * A camera segment intersects one of three height bands of each tree.
 * Only that tree's foliage/trunk strips are suppressed in this viewport.
 * Collision, shadow bake, navigation and gameplay objects never change.
 */
#ifndef KZ_JUNGLE_TREE_OCCLUSION_H
#define KZ_JUNGLE_TREE_OCCLUSION_H

static const unsigned char *kz_jungle_tree_owner = NULL;
static unsigned int kz_jungle_tree_vertex_count = 0;
static unsigned char kz_jungle_tree_hidden[256];
static unsigned char kz_jungle_tree_city = 0;
static unsigned int kz_jungle_tree_count = 0, kz_jungle_tree_hidden_count = 0;
/* Native preview toggles this only to take an exact before/after pair. */
static unsigned char kz_jungle_tree_occlusion_enabled = 1;

static const char *kz_jungle_tree_metadata_name(const unsigned char *data)
{
    static const char *titles[] = {
        "The Verdant Ruins","Jungle Canopy Path","Jungle Broken Terraces",
        "Jungle River Crossing","Jungle Temple Court","Jungle Cascade Gorge",
        "Jungle Flooded Ruins","Jungle Fallen Giant","Jungle Rocky Switchbacks",
        "Jungle Sacred Canopy","Jungle Root Labyrinth","Jungle Forgotten Court",
        "Jungle River Fork","Jungle Ravine Crossing","Jungle Withered Root Arena",
        "Jungle Sentinel Courtyard","Jungle Compassion Shrine","Jungle Grotto Passage"
    };
    static const char *names[] = {
        "JNGOCC00","JNGOCC01","JNGOCC02","JNGOCC03","JNGOCC04","JNGOCC05",
        "JNGOCC06","JNGOCC07","JNGOCC08","JNGOCC09","JNGOCC10","JNGOCC11",
        "JNGOCC12","JNGOCC13","JNGOCC14","JNGOCC15","JNGOCC16","JNGOCC17"
    };
    unsigned int i;
    for(i=0;i<sizeof(titles)/sizeof(titles[0]);i++) {
        size_t n=strlen(titles[i])+1;
        if(n<=32 && memcmp(data,titles[i],n)==0) {
            kz_jungle_tree_city=(i==0);
            return names[i];
        }
    }
    return NULL;
}
static float kz_jungle_tree_xyz(const unsigned char *verts, unsigned int id, int axis)
{
    float x;
    memcpy(&x,verts+id*26+axis*4,sizeof x);
    return x;
}
/* Segment vs capped vertical cylinder. The finite endpoint limit
 * explicitly excludes forest behind the camera's target. */
static int kz_jungle_tree_ray_hit(float cx,float cy,float zl,float zh,float radius)
{
    float dx=target_xyz[X]-camera_xyz[X],dy=target_xyz[Y]-camera_xyz[Y],dz=target_xyz[Z]-camera_xyz[Z];
    float px=camera_xyz[X]-cx,py=camera_xyz[Y]-cy;
    float a=dx*dx+dy*dy,b=px*dx+py*dy,c=px*px+py*py-radius*radius;
    float low=.015f,high=.975f,t0,t1,d;
    if(a<.00001f) {
        if(c>0.f) return 0;
    } else {
        d=b*b-a*c;
        if(d<0.f) return 0;
        d=sqrtf(d);t0=(-b-d)/a;t1=(-b+d)/a;
        if(t0>low) low=t0;
        if(t1<high) high=t1;
    }
    if(high<low) return 0;
    if(fabsf(dz)<.00001f) {
        if(camera_xyz[Z]<zl || camera_xyz[Z]>zh) return 0;
    } else {
        t0=(zl-camera_xyz[Z])/dz;t1=(zh-camera_xyz[Z])/dz;
        if(t0>t1){d=t0;t0=t1;t1=d;}
        if(t0>low) low=t0;
        if(t1<high) high=t1;
    }
    return high>=low;
}
/* Evaluate a tiny list of three vertical bounds per authored tree.
 * Centers are read from actual room vertices, so rotation and a
 * split-screen viewport's own camera are handled without global state
 * leaking across viewports. No per-frame full mesh clustering. */
static void kz_jungle_tree_prepare(unsigned char *data,const unsigned char *verts,unsigned int total)
{
    const char *name;
    unsigned char *index,*meta,*b;
    unsigned int bytes,n,g,k,i,idx[6],rad;
    float cx,cy,zl,zh,r;
    kz_jungle_tree_owner=NULL;kz_jungle_tree_vertex_count=0;
    kz_jungle_tree_count=0;kz_jungle_tree_hidden_count=0;
    memset(kz_jungle_tree_hidden,0,sizeof kz_jungle_tree_hidden);
    if(!kz_jungle_tree_occlusion_enabled) return;
    name=kz_jungle_tree_metadata_name(data);if(!name)return;
    index=sdf_find_filetype((char*)name,SDF_FILE_IS_DAT);if(!index)return;
    bytes=sdf_read_unsigned_int(index+4)&0x00FFFFFF;
    meta=sdf_index_get_data(index);
    if(!meta || bytes<8 || memcmp(meta,"JTO1",4)!=0)return;
    n=sdf_read_unsigned_short(meta+4);g=meta[6];
    if(!n || n>total || !g || g>254 || bytes!=8+42*g+n)return;
    kz_jungle_tree_owner=meta+8+42*g;
    kz_jungle_tree_vertex_count=n;kz_jungle_tree_count=g;
    for(i=0;i<g;i++) {
        for(k=0;k<3;k++) {
            unsigned int j;
            b=meta+8+i*42+k*14;
            for(j=0;j<6;j++) {idx[j]=sdf_read_unsigned_short(b+j*2);if(idx[j]>=n)break;}
            if(j!=6) continue;
            rad=sdf_read_unsigned_short(b+12);if(!rad)continue;
            cx=cy=0.f;
            for(j=0;j<4;j++){cx+=kz_jungle_tree_xyz(verts,idx[j],X);cy+=kz_jungle_tree_xyz(verts,idx[j],Y);}
            cx*=.25f;cy*=.25f;
            zl=kz_jungle_tree_xyz(verts,idx[4],Z)-.65f;
            zh=kz_jungle_tree_xyz(verts,idx[5],Z)+.65f;
            r=rad*(1.f/256.f)+.38f;
            if(kz_jungle_tree_ray_hit(cx,cy,zl,zh,r)) {
                kz_jungle_tree_hidden[i+1]=1;kz_jungle_tree_hidden_count++;break;
            }
        }
    }
    if(!kz_jungle_tree_hidden_count)kz_jungle_tree_owner=NULL;
}
static int kz_jungle_tree_texture(unsigned int texture)
{
    if(kz_jungle_tree_city) return ((texture>=8 && texture<=13) || texture==23);
    return texture>=11 && texture<=17;
}
static int kz_jungle_tree_vertex_hidden(unsigned int v)
{
    unsigned int group;
    if(!kz_jungle_tree_owner || v>=kz_jungle_tree_vertex_count)return 0;
    group=kz_jungle_tree_owner[v];
    return group>0 && group<=kz_jungle_tree_count && kz_jungle_tree_hidden[group];
}
/* 0 unmodified normal strip, 1 whole hidden strip, 2 mixed strip.
 * Geometry from non-tree texture slots is never suppressed. */
static int kz_jungle_tree_strip_state(unsigned int texture,unsigned int count,const unsigned char *p)
{
    unsigned int i,hidden=0;
    if(!kz_jungle_tree_owner || !kz_jungle_tree_texture(texture) || count<3)return 0;
    for(i=0;i<count;i++)if(kz_jungle_tree_vertex_hidden(*((const unsigned short*)(p+i*4))))hidden++;
    if(hidden==count)return 1;
    return hidden?2:0;
}
static int kz_jungle_tree_triangle_hidden(const unsigned char *p)
{
    return kz_jungle_tree_vertex_hidden(*((const unsigned short*)p)) &&
           kz_jungle_tree_vertex_hidden(*((const unsigned short*)(p+4))) &&
           kz_jungle_tree_vertex_hidden(*((const unsigned short*)(p+8)));
}
/* Rare mixed strips must not remove unrelated triangles. Draw the
 * remaining individual triangles with the original strip winding and
 * exact same native material/light/outline settings. */
static void kz_jungle_tree_draw_mixed(unsigned int count,const unsigned char *p,
        unsigned char *verts,unsigned char *texverts,unsigned char flags,int pass,float line_size)
{
    unsigned int i,k,index,v,t;
    unsigned char *data,*uv,light;
    float xyz[3];
    for(i=0;i+2<count;i++) {
        if(kz_jungle_tree_triangle_hidden(p+i*4))continue;
        display_start_fan();
        for(k=0;k<3;k++) {
            index=i+((i&1) && k<2 ? (1-k):k);
            v=*((const unsigned short*)(p+index*4));
            t=*((const unsigned short*)(p+index*4+2));
            data=verts+v*26;
            if(pass==2) {
                xyz[X]=*((float*)data)+(*((float*)(data+12)))*line_size;
                xyz[Y]=*((float*)(data+4))+(*((float*)(data+16)))*line_size;
                xyz[Z]=*((float*)(data+8))+(*((float*)(data+20)))*line_size;
                display_vertex(xyz);
            } else {
                uv=texverts+t*22;
                light=(flags & ROOM_TEXTURE_FLAG_SMOOTH) ? data[25] : ((data[25]*uv[21])>>8);
                if(pass==0) {
                    light=(flags & ROOM_TEXTURE_FLAG_PAPERDOLL) ? ((light+255)>>1):light;
                    if(kz_town_light && !(flags & ROOM_TEXTURE_FLAG_PAPERDOLL)) {
                        kz_daylight(color_temp,light);
                    } else if(kz_region && !(flags & ROOM_TEXTURE_FLAG_PAPERDOLL)) {
                        float height;
                        memcpy(&height,data+8,sizeof height);
                        kz_stone(color_temp,light,kz_region,room_water_type==WATER_TYPE_LAVA,height-room_water_level);
                    } else color_temp[0]=color_temp[1]=color_temp[2]=light;
                } else color_temp[0]=color_temp[1]=color_temp[2]=light;
                display_color(color_temp);
                display_texpos((float*)uv);
                display_vertex((float*)data);
            }
        }
        display_end();
    }
}
#endif
