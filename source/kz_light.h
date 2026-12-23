// Ambient fill for shaded stone and warm highlights for the outdoor town.
// Use the existing light value so the original painted textures and lighting
// gradients remain intact. Skip the outline pass and transparent materials.
static int kz_town_light;
static unsigned char kz_light_byte(int channel) {
    return channel<0 ? 0 : channel>255 ? 255 : (unsigned char)channel;
}
static void kz_daylight(unsigned char *out, int value) {
    // Linear shade/highlight mix, with a neutral pivot at 168.
    int shade = value<168 ? (value*(168-value))/640 : 0;
    int sun = value>168 ? (value-168) : 0;
    out[0]=kz_light_byte(value+sun/7-shade/3);
    out[1]=kz_light_byte(value+shade/3);
    out[2]=kz_light_byte(value+shade-sun/6);
}
