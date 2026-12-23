static int qa_druid_shadow_assets(void) {
    kz_druid_shadow_prepare();
    const char* jewel[4]={"KZWLJWL","KZSPJWL","KZBTJWL","KZDRJWL"};
    const char* forms[7]={"KZDWOLF","KZDSPID","KZDBEAR","KZDBAT","KZDDRACO","PLAYER","WUFFBODY"};
    for(int i=0;i<4;i++) {
        unsigned char* p=kz_lookup((const KzByte*)jewel[i],SDF_FILE_IS_RDY);
        if(!p || !kz_druid_shadow_omits(p)) return 0;
    }
    for(int i=0;i<7;i++) {
        unsigned char* p=kz_lookup((const KzByte*)forms[i],SDF_FILE_IS_RDY);
        if(!p || kz_druid_shadow_omits(p)) return 0;
    }
    return 1;
}
