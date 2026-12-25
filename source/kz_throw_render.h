// Render the four thrown weapons with their equipped RDY geometry/materials.
// Keep the native particle for hit and lifetime logic; only replace its draw.
static unsigned char *kz_thrown_resource(char *name, int type) {
    unsigned char *entry=sdf_find_filetype(name,type);
    return entry?sdf_index_get_data(entry):NULL;
}
// Lookup once per game frame. Most particles are not weapons; don't scan
// the entire SDF index for every dust/spark particle drawn.
static unsigned char *kz_thrown_script(void) {
    static unsigned char *script;
    static unsigned int frame;
    static unsigned char initialized;
    if(!initialized || frame!=main_game_frame){
        script=kz_thrown_resource("KZPTHROW",SDF_FILE_IS_RUN);
        frame=main_game_frame;initialized=1;
    }
    return script;
}
static int kz_throw_visual_assets(unsigned item,unsigned char **model,unsigned char **tex) {
    char *model_name, *texture_name;
    if(item==1584 || item==1592) {
        model_name=item==1584?"FHSPEAR":"FHHATCH";
        tex[0]=tex[1]=tex[2]=tex[3]=kz_thrown_resource(model_name,SDF_FILE_IS_RGB);
    } else if(item==30 || item==31) {
        model_name=item==31?"BAXE":"HATCHET";
        texture_name=item==31?"RED":"ORANGE";
        tex[0]=kz_thrown_resource("STEEL",SDF_FILE_IS_RGB);
        tex[1]=kz_thrown_resource("=PICK",SDF_FILE_IS_RGB);
        tex[2]=kz_thrown_resource("LITESWIP",SDF_FILE_IS_RGB);
        tex[3]=kz_thrown_resource(texture_name,SDF_FILE_IS_RGB);
    } else if(item==32 || item==4) {
        model_name=item==4?"KZLANCE":"KZSPEAR";
        tex[0]=kz_thrown_resource(model_name,SDF_FILE_IS_RGB);
        tex[1]=tex[2]=tex[3]=kz_thrown_resource("WHITE",SDF_FILE_IS_RGB);
    } else return 0;
    *model=kz_thrown_resource(model_name,SDF_FILE_IS_RDY);
    tex[4]=(unsigned char*)(uintptr_t)0xffffff;
    return *model && tex[0] && tex[1] && tex[2] && tex[3];
}
// The flight direction is captured once on the first physics tick. The
// particle's three unused misc bytes hold heading (u16) and pitch (degrees
// biased by 128, zero before initialization). No save/layout changes.
static float kz_throw_angle(const unsigned char *p) {
    const float *v=(const float*)(p+24);
    unsigned short heading;
    if(p[70])memcpy(&heading,p+68,2);
    else if(v[0]*v[0]+v[1]*v[1]>0.000001f)
        return atan2f(v[1],v[0]);
    else memcpy(&heading,p+56,2);
    return (float)heading*(2.0f*PI/65536.0f);
}
static int kz_throw_pitch_target(const unsigned char *p) {
    const float *v=(const float*)(p+24);
    if(p[73]>=3)return 0;
    int pitch=(int)(atan2f(v[2],sqrtf(v[0]*v[0]+v[1]*v[1]))*180.0f/PI);
    // A thrown spear never flips upright when its horizontal velocity
    // approaches zero. Its shaft stays within a shallow flight plane.
    if(pitch>28)pitch=28;
    if(pitch< -28)pitch=-28;
    return pitch;
}
static void kz_throw_pose_tick(unsigned char *p,unsigned item) {
    const int axe=item==30 || item==31 || item==1592;
    if(!axe && item!=32 && item!=4 && item!=1584)return;
    if(!p[70]) {
        float yaw=kz_throw_angle(p);
        unsigned short heading=(unsigned short)(int)(yaw*65536.0f/(2.0f*PI));
        memcpy(p+68,&heading,2);
        p[70]=(unsigned char)(128+(axe?0:kz_throw_pitch_target(p)));
    }
    if(!axe) {
        int pitch=(int)p[70]-128, target=kz_throw_pitch_target(p);
        int delta=target-pitch;
        if(delta>3)delta=3;
        if(delta< -3)delta=-3;
        p[70]=(unsigned char)(128+pitch+delta);
        // Carry some forward momentum after impact, gently slowing as
        // gravity takes over. The fixed yaw avoids the old 90-degree snap.
        if(p[73]==2) {
            float *v=(float*)(p+24);
            v[0]*=0.76f;v[1]*=0.76f;
        }
    }
}
static void kz_throw_visual_matrix(const unsigned char *p,unsigned item,float m[12]) {
    const float *pos=(const float*)p;
    float yaw=kz_throw_angle(p),fx=cosf(yaw),fy=sinf(yaw);
    const int axe=item==30 || item==31 || item==1592;
    float horizontal,vertical;
    if(axe) {
        unsigned short phase;memcpy(&phase,p+56,2);
        float roll=(float)phase*(2.0f*PI/65536.0f);
        horizontal=sinf(roll);vertical=cosf(roll);
    } else {
        float pitch=(float)(p[70]?(int)p[70]-128:kz_throw_pitch_target(p))*PI/180.0f;
        horizontal=cosf(pitch);vertical=sinf(pitch);
    }
    // DDD HATCHET/BAXE are broad in LOCAL X/Z and thin in Y. A spin
    // around local X was edge-on ("sideways"). Keep local Y fixed
    // transverse; sweep the blade's X/Z plane along the throw direction.
    // Spears use the same proper-handed basis without the spinning phase.
    m[0]=-vertical*fx; m[1]=-vertical*fy; m[2]=horizontal;
    m[3]=fy; m[4]=-fx; m[5]=0;
    m[6]=horizontal*fx; m[7]=horizontal*fy; m[8]=vertical;
    m[9]=pos[0];m[10]=pos[1];m[11]=pos[2];
}
// The native hand-bone matrix can have non-unit scale along the grip.
// Reuse its three column lengths so a projectile has precisely the same
// scale as the held model, including different character body sizes.
static void kz_throw_grip_scale(const unsigned char *p,float m[12]) {
    unsigned short owner;memcpy(&owner,p+76,2);
    if(owner>=MAX_CHARACTER || !main_character_on[owner] ||
       !temp_character_bone_frame[owner] || p[71]>1)return;
    unsigned char *actor=main_character_data[owner];
    unsigned char *base=model_slot_get_ptr(actor+256);
    if(!base)return;
    float saved[12];unsigned char bones[8];
    memcpy(saved,script_matrix,sizeof saved);
    memcpy(bones,temp_character_bone_number,sizeof bones);
    render_fill_temp_character_bone_number(base);
    const unsigned bone=temp_character_bone_number[1+p[71]];
    if(bone<255){
        script_matrix_good_bone(bone,temp_character_bone_frame[owner],actor);
        for(int i=0;i<3;i++){
            const float *v=script_matrix+3*i;
            float scale=sqrtf(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);
            if(scale>0.01f && scale<4.0f)for(int d=0;d<3;d++)m[3*i+d]*=scale;
        }
    }
    memcpy(script_matrix,saved,sizeof saved);
    memcpy(temp_character_bone_number,bones,sizeof bones);
}
// Keep the lowest transformed point of the spear above the terrain
// throughout flight AND landing, rather than snapping its centre upward
// when the script changes state. Bounds are conservative native DDD
// extents after its 4/20000 coordinate scale, before the hand scale.
static void kz_throw_floor_clearance(unsigned item,float m[12]) {
    const float half_width=item==4?0.49f:0.238f;
    const float tip=item==4?3.06f:2.59f;
    float lowest=(m[8]<0.0f?tip:-1.63f)*m[8] -
                 fabsf(m[2])*half_width - fabsf(m[5])*0.124f;
    const float floor=room_heightmap_height(roombuffer,m[9],m[10])+0.06f;
    if(m[11]+lowest<floor)m[11]=floor-lowest;
}
static int kz_throw_draw_3d(unsigned char *p) {
    if(!kz_item_record(p,main_particle_data[0],PARTICLE_SIZE,MAX_PARTICLE))return 0;
    unsigned index=(unsigned)(((uintptr_t)p-(uintptr_t)main_particle_data[0])/PARTICLE_SIZE);
    const unsigned char *script=kz_thrown_script();
    if(!script || main_particle_script_start[index]!=script)return 0;
    unsigned item=kz_item_get(p,KZ_SHOT_THROWN);
    if(!p[79])return 1;
    unsigned char *model=NULL,*tex[5];
    if(!kz_throw_visual_assets(item,&model,tex))return 0;
    float m[12];kz_throw_visual_matrix(p,item,m);kz_throw_grip_scale(p,m);
    // Same native axe asset/material, with a modest 18% reduction in
    // flight only. Spears retain their original held dimensions.
    if(item==30 || item==31 || item==1592){for(int d=0;d<9;d++)m[d]*=0.82f;}
    else kz_throw_floor_clearance(item,m);
    unsigned char *old=onscreen_joint_character_data;
    unsigned char old_active=onscreen_joint_active;
    onscreen_joint_character_data=p;
    onscreen_joint_active=FALSE;
    display_cull_on();display_zbuffer_write_on();display_blend_off();
    render_generate_model_world_data(model,1,m,fourthbuffer);
    render_rdy(model,1,WIN_3D_MODEL,tex,255,fourthbuffer,0,0);
    display_depth_scene();display_texture_on();
    display_cull_off();display_zbuffer_write_off();display_blend_trans();
    onscreen_joint_character_data=old;onscreen_joint_active=old_active;
    return 1;
}
