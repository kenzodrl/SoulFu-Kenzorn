// Warm vertex fill around active headlamps, sampled once per frame.
// Pick the strongest nearby lamp, so co-op cannot wash out the scene.
static float kz_lamps[4][3];
static int kz_lamp_count;
static void kz_lamp_vertex(unsigned char *rgb, const unsigned char *vertex) {
    float xyz[3],power=0;
    memcpy(xyz,vertex,sizeof xyz);
    for(int i=0;i<kz_lamp_count;i++){
        float x=xyz[0]-kz_lamps[i][0],y=xyz[1]-kz_lamps[i][1],z=xyz[2]-kz_lamps[i][2];
        float value=1.0f-(x*x+y*y+z*z)/144.0f;
        if(value>power) power=value;
    }
    if(power>0) {
        rgb[0]=kz_light_byte(rgb[0]+(int)(power*86));
        rgb[1]=kz_light_byte(rgb[1]+(int)(power*64));
        rgb[2]=kz_light_byte(rgb[2]+(int)(power*31));
    }
}
