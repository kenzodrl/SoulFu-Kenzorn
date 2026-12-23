"""Keep Druid jewelry visible but out of the native stencil shadow volume.
The open decorative meshes are not watertight shadow casters. The animated
animal body and every original enemy/item retain their normal shadow. The
Bear is already handled by the native contact oval; do not change it.
"""
from pathlib import Path
import sys
path=Path(sys.argv[1])/'source'/'volume.c'
raw=path.read_bytes()
anchor=b'void volume_rdy_character_shadow(unsigned char* data, unsigned short frame, unsigned char* bone_frame_data)\n{'
assert raw.count(anchor)==1
insert=b'''// Four intentionally open decorative meshes. Resolve by native resource
// identity once per shadow pass; never disable the animal's base silhouette.
static unsigned char* kz_druid_jewel_shadow[4];
static void kz_druid_shadow_prepare(void) {
    const char* names[4]={"KZWLJWL","KZSPJWL","KZBTJWL","KZDRJWL"};
    for(int i=0;i<4;i++) {
        unsigned char* entry=sdf_find_filetype((char*)names[i],SDF_FILE_IS_RDY);
        kz_druid_jewel_shadow[i]=entry?sdf_index_get_data(entry):NULL;
    }
}
static int kz_druid_shadow_omits(const unsigned char* data) {
    if(!data) return 0;
    for(int i=0;i<4;i++) if(data==kz_druid_jewel_shadow[i]) return 1;
    return 0;
}
void volume_rdy_character_shadow(unsigned char* data, unsigned short frame, unsigned char* bone_frame_data)
{
    if(kz_druid_shadow_omits(data)) return;
'''
raw=raw.replace(anchor,insert)
anchor=b'    // Setup some basic display stuff...\n'
assert raw.count(anchor)==1
raw=raw.replace(anchor,b'    kz_druid_shadow_prepare();\n\n'+anchor)
path.write_bytes(raw)
print('Druid: four cosmetic jewelry meshes excluded from both stencil passes; animal shadows unchanged')
