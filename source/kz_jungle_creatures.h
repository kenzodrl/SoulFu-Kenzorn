/* SoulFu Kenzorn forest native locomotion/pose hook.
 * Only CJPCENT and CJPDRAG, whose approved visual DDD offsets are zero.
 * Segment history is runtime-only, no serialized game or model format change.
 * For a Rust port the same path-sampling algorithm works on native world bones:
 * 61 bones/122 independent joints, groups 1+7*i, head feelers 57..60.
 */
#ifndef KZ_JUNGLE_CREATURES_H
#define KZ_JUNGLE_CREATURES_H
#define KZ_CENTI_TRAIL 128
typedef struct {
    float xy[KZ_CENTI_TRAIL][2];
    unsigned int count,latest;
    float root_x,root_y;
} kz_centi_trail;
static kz_centi_trail kz_centipede_trails[MAX_CHARACTER];

static int kz_jungle_actor(unsigned int i,const char *name) {
    return main_character_on[i] && !strncmp((const char*)main_character_script_name[i],name,8);
}
static void kz_jungle_reset_pose(unsigned int i) {
    kz_centipede_trails[i].count=0;
}
static void kz_jungle_locomotion(unsigned int i,unsigned char *c,float *velocity,int on_ground) {
    // Native collision/pathing and walk animation remain authoritative.
    // Give the exact approved zero-offset walk poses modest world movement,
    // never alter DDDs or any other original character.
    if(c[65]!=ACTION_WALK || !c[82]) return;
    float speed=0.f;
    if(kz_jungle_actor(i,"CJPCENT") && on_ground) speed=.165f;
    else if(kz_jungle_actor(i,"CJPDRAG") && ((*(unsigned short*)(c+60))&CHAR_HOVER_ON)) speed=.235f;
    if(speed>0.f) {
        velocity[0]=(*(float*)(c+120))*speed;
        velocity[1]=(*(float*)(c+124))*speed;
    }
}
static void kz_centi_seed(kz_centi_trail *h,float x,float y,float fx,float fy) {
    h->count=80;h->latest=79;
    for(unsigned int j=0;j<h->count;j++){
        float d=(float)(79-j)*.09f;
        h->xy[j][0]=x-fx*d;h->xy[j][1]=y-fy*d;
    }
}
static void kz_centi_sample(kz_centi_trail *h,float distance,float cx,float cy,float fx,float fy,float out[4]) {
    float ax=cx,ay=cy;
    out[0]=ax;out[1]=ay;out[2]=fx;out[3]=fy;
    for(unsigned int j=0;j<h->count;j++){
        unsigned int k=(h->latest+KZ_CENTI_TRAIL-j)%KZ_CENTI_TRAIL;
        float bx=h->xy[k][0],by=h->xy[k][1],dx=ax-bx,dy=ay-by;
        float len=sqrtf(dx*dx+dy*dy);
        if(len>.0001f){
            float ux=dx/len,uy=dy/len;
            if(distance<=len){
                out[0]=ax-ux*distance;out[1]=ay-uy*distance;out[2]=ux;out[3]=uy;return;
            }
            distance-=len;out[2]=ux;out[3]=uy;
        }
        ax=bx;ay=by;out[0]=ax;out[1]=ay;
    }
    out[0]-=out[2]*distance;out[1]-=out[3]*distance;
}
static void kz_centi_rotate_xy(float *xyz,float fx,float fy,float gx,float gy) {
    float forward=xyz[0]*fx+xyz[1]*fy;
    float right=xyz[0]*fy-xyz[1]*fx;
    xyz[0]=forward*gx+right*gy;
    xyz[1]=forward*gy-right*gx;
}
static void kz_jungle_centipede_pose(unsigned int i,unsigned char *c,unsigned char *world) {
    if(!kz_jungle_actor(i,"CJPCENT")){kz_jungle_reset_pose(i);return;}
    // Assert native base model identity before touching its known bone layout.
    unsigned char *entry=sdf_find_filetype("JGCENTI",SDF_FILE_IS_RDY);
    if(!entry||model_slot_get_ptr(c+256)!=sdf_index_get_data(entry))return;
    kz_centi_trail *h=kz_centipede_trails+i;
    float x=*(float*)c,y=*(float*)(c+4),fx=*(float*)(c+120),fy=*(float*)(c+124);
    float f=sqrtf(fx*fx+fy*fy);if(f<.1f)return;fx/=f;fy/=f;
    float hx=x+2.07f*fx,hy=y+2.07f*fy;
    if(!h->count || hypotf(x-h->root_x,y-h->root_y)>3.f) kz_centi_seed(h,hx,hy,fx,fy);
    h->root_x=x;h->root_y=y;
    float dx=hx-h->xy[h->latest][0],dy=hy-h->xy[h->latest][1];
    if(dx*dx+dy*dy>.0064f) {
        h->latest=(h->latest+1)%KZ_CENTI_TRAIL;
        h->xy[h->latest][0]=hx;h->xy[h->latest][1]=hy;
        if(h->count<KZ_CENTI_TRAIL)h->count++;
    }
    float paths[8][4];paths[0][0]=hx;paths[0][1]=hy;paths[0][2]=fx;paths[0][3]=fy;
    for(unsigned int s=1;s<8;s++)kz_centi_sample(h,.73f*s,hx,hy,fx,fy,paths[s]);
    float *bones=(float*)world,*joints=bones+61*6;
    float base_floor=room_heightmap_height(roombuffer,x,y);
    for(unsigned int b=0;b<61;b++){
        unsigned int s=(b>=1&&b<=56)?(b-1)/7:0;
        float *p=paths[s],yc=2.07f-.73f*s;
        float ox=x+fx*yc,oy=y+fy*yc;
        float dz=room_heightmap_height(roombuffer,p[0],p[1])-base_floor;
        if(dz>.8f)dz=.8f;if(dz<-.8f)dz=-.8f;
        kz_centi_rotate_xy(bones+b*6,fx,fy,p[2],p[3]);
        kz_centi_rotate_xy(bones+b*6+3,fx,fy,p[2],p[3]);
        for(unsigned int k=0;k<2;k++){
            float *v=joints+(b*2+k)*3;
            v[0]-=ox;v[1]-=oy;
            kz_centi_rotate_xy(v,fx,fy,p[2],p[3]);
            v[0]+=p[0];v[1]+=p[1];
            if(s)v[2]+=dz;
        }
    }
}
#endif
