// Room vertices only. Keep the painted black point for pits and the white
// point at the brightest highlights. Menus, actors and water use other passes.
static unsigned char kz_region;
// map_add_room stores MAP_ROOM_AREA at 31. TWSET at 11 selects the
// wall model and is zero throughout the dungeon.
static unsigned char kz_room_region(const unsigned char *room, int outside_flag){
    int area=room[31];
    return room[12] && !(room[13]&outside_flag) && area>=1 && area<=7 ? area : 0;
}
static void kz_stone(unsigned char *rgb,int light,int area,int lava,float above_water){
    // The material set follows the room, including the far side of the
    // stairs. Mild midtones keep dark paths legible without filling pits.
    static const signed char tint[8][3]={
        {0,0,0},       // outdoors or unknown
        {14,5,-6},     // Cellar
        {-6,12,8},     // Sewers
        {-7,6,19},     // Caves
        {10,5,-2},     // Upper
        {4,-3,14},     // Lower
        {19,6,-9},     // Mines
        {-10,-2,23}    // Abyss
    };
    if(area<1 || area>7)area=0;
    int mid=light*(255-light);
    int ember=0;
    if(area && lava && above_water<8.0f && above_water>=-1.0f){
        if(above_water<0.f)above_water=0.f;
        ember=(int)((8.f-above_water)*4.f);
    }
    int mix[3]={tint[area][0]+ember,tint[area][1]+ember/3,tint[area][2]-ember/4};
    for(int j=0;j<3;j++)rgb[j]=kz_light_byte(light+((mix[j]*mid)/16256));
}
