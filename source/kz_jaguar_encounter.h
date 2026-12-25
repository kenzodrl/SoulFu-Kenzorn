/* Jaguar arena persistence: existing native room mask, no save schema change.
 * MAP_ROOM_DEFEATED_CHARACTER is the previously declared read parameter:
 * SYS_MAPROOM(room | objectNumber<<16, MAP_ROOM_DEFEATED_CHARACTER).
 * Only terminal CSOVJAG may invalidate the exact neutral gate record 11.
 */
#ifndef KZ_JAGUAR_ENCOUNTER_H
#define KZ_JAGUAR_ENCOUNTER_H
#define KZ_JAG_GATE_RECORD 11
#define KZ_JAG_SCRIPT_BOSS_DEFEAT 16 /* SSC DEFINE.TXT SCRIPT_BOSS_DEFEAT */
static int kz_jaguar_gate_name(unsigned short index) {
    return index<MAX_CHARACTER && main_character_on[index] &&
        !strncmp((const char*)main_character_script_name[index],"CJAGGAT",8);
}
static int kz_jaguar_mark_gate(unsigned short gate) {
    if(!kz_jaguar_gate_name(gate)||map_current_room>=num_map_room)return FALSE;
    unsigned char *e=sdf_find_filetype("JUNGBOS0",SDF_FILE_IS_SRF);
    if(!e||model_slot_get_ptr(map_room_data[map_current_room])!=sdf_index_get_data(e))return FALSE;
    if(main_character_data[gate][249]!=KZ_JAG_GATE_RECORD||main_character_data[gate][240]!=1)return FALSE;
    // Fail closed for any caller other than the terminal native boss itself.
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]==current_object_data){
        unsigned char *a=main_character_data[i];
        unsigned short timer;memcpy(&timer,a+166,2);
        if(strncmp((const char*)main_character_script_name[i],"CSOVJAG",8)||a[82]||
           !(a[205]&KZ_JAG_SCRIPT_BOSS_DEFEAT)||timer)return FALSE;
        map_room_data[map_current_room][32+(KZ_JAG_GATE_RECORD>>3)] |= 1u<<(KZ_JAG_GATE_RECORD&7);
        return TRUE;
    }
    return FALSE;
}
#endif
