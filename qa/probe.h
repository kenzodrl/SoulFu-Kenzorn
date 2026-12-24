#define KZ_COMPARE_LIGHT 1
static int qa_stone_pair;
#include "world.h"
#include "fixtures/keyroute.h"
#include "maps.h"
#include "special.h"
#include "retreat.h"
#include "arc.h"
#include "controls.h"
#include "companions.h"
// Included only in the Windows test executable. See qa/probe.sh.
// Uses the real compiled scripts, with injected key states and button callbacks.
// Byte positions follow DEFINE.TXT and the window script aliases.
static unsigned char *qa_window(char *name) {
    unsigned char *entry = sdf_find_filetype(name, SDF_FILE_IS_RUN);
    if (!entry) return NULL;
    for (int n=0; n<main_used_window_count; ++n) {
        int id = main_window_order[n];
        if (main_window_script_start[id] == sdf_index_get_data(entry))
            return main_window_data[id];
    }
    return NULL;
}

static void qa_image(const char *name) {
    int w = screen_x, h = screen_y;
    if (w<1 || h<1 || w>4096 || h>4096) return;
    SDL_Surface *s = SDL_CreateRGBSurfaceWithFormat(0,w,h,24,SDL_PIXELFORMAT_RGB24);
    if (!s) return;
    glPixelStorei(GL_PACK_ALIGNMENT,4);
    glReadPixels(0,0,w,h,GL_RGB,GL_UNSIGNED_BYTE,s->pixels);
    unsigned char *row = malloc(s->pitch);
    if (row) {
        for (int y=0; y<h/2; ++y) {
            unsigned char *a = (unsigned char*)s->pixels + y*s->pitch;
            unsigned char *b = (unsigned char*)s->pixels + (h-1-y)*s->pitch;
            memcpy(row,a,s->pitch); memcpy(a,b,s->pitch); memcpy(b,row,s->pitch);
        }
        free(row);
        SDL_SaveBMP(s,name);
    }
    SDL_FreeSurface(s);
}

static void qa_key(int scan) {
    window_key_pressed[scan] = TRUE;
    key_pressed[scan] = TRUE;
}

#include "wheel.h"
#include "books.h"
#include "balance.h"
#include "travel.h"
#include "abyss.h"
#include "doors.h"
#include "camera.h"
#include "field.h"
#include "motion.h"
#include "progression.h"
#include "shop.h"
#include "merchant.h"
#include "wizard_mana.h"
#include "priest.h"
#include "tame.h"
#include "druid.h"
#include "druid_shadow.h"
#include "fixtures/keyshop.h"
#include "mixer.h"
#include "workshop.h"
#include "gallery.h"
#include "utility.h"
#include "throwkit.h"
#include "endgame.h"
#include "items.h"
#include "nav.h"
#include "highscore.h"

static void qa_tick(void) {
    if(getenv("KZ_NAV_SCRIPT")) { qa_split_tick(); qa_nav(); return; }
    static int stage, frames, loading, recovering, damaged, travel, destination, resume, camera_test, shop_test;
    static int town_return, druid_new, druid_load, items, unknown;
    static int druid_jump_cycle, druid_airborne;
    static float druid_jump_floor;
    static unsigned ticks;
    static FILE *trace;
    static float start[2], base_height;
    static int gnome_test, vehicle, town_test,away_room,away_xp,away_diligence;
    static unsigned char expected[18];
    if (!trace) {
        if (!getenv("KZ_TEST_PROFILE") || !getenv("HOME") ||
            strcmp(getenv("HOME"),getenv("KZ_TEST_PROFILE"))) exit(90);
        trace = fopen("probe.log","w");
        if (!trace) exit(91);
        loading = getenv("KZ_RELOAD") != NULL;
        druid_new = loading && !strcmp(getenv("KZ_RELOAD"),"new-druid");
        druid_load = loading && !strcmp(getenv("KZ_RELOAD"),"load-druid");
        if(druid_new)loading=0;
        gnome_test = loading && !strcmp(getenv("KZ_RELOAD"),"gnome");
        if(loading && !strcmp(getenv("KZ_RELOAD"),"workshop")) gnome_test=2;
        if(loading && !strcmp(getenv("KZ_RELOAD"),"gallery")) gnome_test=3;
        if(loading && !strcmp(getenv("KZ_RELOAD"),"wheel")) gnome_test=4;
        if(gnome_test) loading=0;
        camera_test = loading && !strcmp(getenv("KZ_RELOAD"),"camera");
        if(loading && !strcmp(getenv("KZ_RELOAD"),"profile")) camera_test=2;
        if(camera_test) loading=0;
        town_test = loading && !strcmp(getenv("KZ_RELOAD"),"merchant");
        shop_test = loading && !strcmp(getenv("KZ_RELOAD"),"shop");
        resume = loading && !strcmp(getenv("KZ_RELOAD"),"resume");
        town_return = loading && (!strcmp(getenv("KZ_RELOAD"),"rematch") || !strcmp(getenv("KZ_RELOAD"),"cleared"));
        travel = loading && !strcmp(getenv("KZ_RELOAD"),"travel");
        recovering = loading && !strcmp(getenv("KZ_RELOAD"),"recover");
        damaged = loading && !strcmp(getenv("KZ_RELOAD"),"damaged");
        items = loading && !strncmp(getenv("KZ_RELOAD"),"items",5);
        // Same save, but a build that does not know its items: must be refused.
        if(items && !strcmp(getenv("KZ_RELOAD"),"items-unknown")) { items=0; unknown=damaged=1; }
    }
    unsigned char *menu = qa_window("WMAIN"), *fade = qa_window("WFADER");
    unsigned char *save = qa_window("WSAVE"), *loader = qa_window("WLOADER");
    int id = local_player_character[0];
    unsigned char *actor = id < MAX_CHARACTER && main_character_on[id] ? main_character_data[id] : NULL;
    int ready = play_game_active && actor && fade && qa_window("WSTATUS") && actor[82] &&
                map_current_room < num_map_room && !pause_active && player_device_controls_active[0];
    int move = player_device_button[0][PLAYER_DEVICE_BUTTON_MOVE_RIGHT] % MAX_KEY;
    int attack = player_device_button[0][PLAYER_DEVICE_BUTTON_RIGHT] % MAX_KEY;
    if (frames == 0 || frames % 100 == 0) {
        fprintf(trace,"stage=%d frames=%d tick=%u room=%d/%d player=%d action=%d hp=%d keyboard=%d active=%d windows:",
            stage,frames,main_game_frame,map_current_room,num_map_room,id,actor?actor[65]:-1,
            actor?actor[82]:-1,player_device_type[0],player_device_controls_active[0]);
        for(int i=0;i<main_used_window_count;i++) {
            unsigned char script[9]={0};
            obj_get_script_name(main_window_script_start[main_window_order[i]],script);
            fprintf(trace," %.8s",script);
        }
        fprintf(trace,"\n"); fflush(trace);
    }
    if (++frames > 1000) exit(92);
#define QA_NEXT(n,msg) do { fprintf(trace,"PASS %s\n",msg); fflush(trace); stage=n; frames=0; ticks=main_game_frame; } while(0)
    switch(stage) {
    case 0:
        if (qa_window("KZINTRO")) qa_key(SDL_SCANCODE_SPACE);
        if (menu && qa_window("WBUBBLE") && frames>2) {
            if (getenv("KZ_RELOAD") && !strcmp(getenv("KZ_RELOAD"),"mixer")) {
                qa_mixer(trace);
                QA_NEXT(30,"audio regression");
                break;
            }
            if (!loading && !camera_test && !gnome_test) qa_image("menu.bmp");
            if (camera_test!=2 && (player_device_type[0]!=PLAYER_DEVICE_KEYBOARD || !move || !attack)) exit(96);
            fprintf(trace,"shipped bindings move=%d attack=%d\n",move,attack);
            QA_NEXT(1,"main menu and character preview");
        }
        break;
    case 1: // Down, Enter: settings on first run, load on restart.
    case 3:
    case 5:
        if (menu) {
            int target = loading ? 2 : (stage==1 ? 4 : stage==3 ? 5 : 1);
            if (menu[48] != target) qa_key(SDL_SCANCODE_DOWN);
            else {
                if(camera_test && stage==3) qa_camera_attach();
                qa_key(SDL_SCANCODE_RETURN); QA_NEXT(loading?20:stage+1,"keyboard selection");
            }
        }
        break;
    case 2:
        if (qa_window("WSETTING") && !menu && frames>10) {
            qa_window("WSETTING")[25]=250; QA_NEXT(3,"settings opened");
        }
        break;
    case 4:
        if (qa_window("WCONTROL") && qa_window("WCLOSER") && !menu && frames>10) {
            if(camera_test==2) {
                qa_cam_bindings(trace,2);
                qa_cam_input(trace,1,-1,SDL_HAT_LEFT,1,0);
                qa_cam_input(trace,1,-1,SDL_HAT_CENTERED,0,0);
                QA_NEXT(30,"saved custom P2 controls reloaded from disk after restart");
                break;
            }
            if(camera_test) {
                qa_cam_check(trace);
                QA_NEXT(26,"virtual camera inputs and independent movement");
                break;
            }
            qa_window("WCLOSER")[17]=250; QA_NEXT(5,"controls opened");
        }
        break;
    case 26:
        if(frames>4) {
            qa_cam_reset_one(trace);
            QA_NEXT(27,"manual remaps for P2 and P3, camera responds to D-pad");
        }
        break;
    case 27:
        if(frames>6) {
            qa_cam_bindings(trace,2);
            qa_cam_input(trace,2,2,-25000,1,0);
            qa_cam_input(trace,2,2,0,0,0);
            qa_image("remap.bmp");
            QA_NEXT(30,"R-Stick restored P3 only and retained custom P2 mapping");
        }
        break;
    case 6:
        if (qa_window("WSPAWN") && qa_window("WLEAVE")) {
            if(qa_window("WSPAWN")[45]!=9 || !paying_customer) exit(238);
            unsigned short selection=druid_new ? (8<<8) : gnome_test ? (3<<8) : 0;
            memcpy(qa_window("WSPAWN")+38,&selection,2);
            QA_NEXT(7,"class selection");
        }
        break;
    case 7:
        if (frames>5 && qa_window("WLEAVE")) {
            if(druid_new && (!qa_window("WSPAWN") || qa_window("WSPAWN")[204]!=8))exit(621);
            qa_image(druid_new?"druid-choice.bmp":gnome_test?"gnome.bmp":"character.bmp");
            qa_window("WLEAVE")[16]=250; QA_NEXT(8,"start game callback");
        }
        break;
    case 8:
        if(druid_new && ready && main_game_frame-ticks>65) {
            fprintf(trace,"DRUID class=%u HP=%u STR=%u DEX=%u INT=%u mana=%u/%u right=%u body=%u\n",
                actor[204],actor[80],actor[86],actor[87],actor[88],actor[85],actor[83],actor[243],actor[247]);
            fflush(trace);
            // A roll of 22 HP is legal in CPLAYER's existing formula.
            if(actor[204]!=8 || actor[80]<13 || actor[80]>22 || actor[86]<13 || actor[86]>17 ||
               actor[87]<2 || actor[87]>6 || actor[88]<2 || actor[88]>6 || actor[83] || actor[84] ||
               actor[85] || actor[243]!=136 || actor[247]!=84 || actor[225]!=34 || actor[226]!=129)
                exit(622);
            if(!kz_lookup((const KzByte*)"=IDRUID",SDF_FILE_IS_RGB))exit(624);
            qa_image("druid-town.bmp");
            if(!qa_druid_shadow_assets()) exit(897);
            fprintf(trace,"PASS Wildshape jewelry shadows: only four cosmetic models omitted, all body meshes retained\n"); fflush(trace);
            qa_druid_forms(trace,id);
            qa_druid_bear(trace,id);
            qa_druid_late_gates(trace,id);
            qa_druid_armored(trace,id);
            qa_druid_world_interactions(trace,id);
            qa_druid_room_travel(trace,id);
            QA_NEXT(71,"ninth class started with STR, HP, low DEX and no mana");
            break;
        }
        if (gnome_test && ready && main_game_frame-ticks>65) {
            if(gnome_test==4){QA_NEXT(42,"single press radial wheel");break;}
            if(gnome_test==3){QA_NEXT(41,"separate gallery session");break;}
            if(gnome_test==2){
                actor[73]=5;actor[88]=25;
                QA_NEXT(34,"single wheel workshop");
                break;
            }
            vehicle=qa_gnome_build(trace,id,&base_height);
            QA_NEXT(31,"Gnome creation, XP and INT purchases, Copter at d20=7");
            break;
        }
        if (ready && main_game_frame-ticks>65 && actor[204]==0) {
            memcpy(start,actor,sizeof start);
            if(!getenv("KZ_RELOAD") && main_game_frame-ticks<220)break;
            qa_map(trace);
            if(!getenv("KZ_RELOAD")) { qa_highscore(trace,id); }
            qa_image("town.bmp");
            QA_NEXT(9,"living soldier and HUD");
        }
        break;
    case 9:
        if (ready) {
            float pos[2]; memcpy(pos,actor,sizeof pos);
            float dx=pos[0]-start[0], dy=pos[1]-start[1];
            if (dx*dx+dy*dy > 1.0f) {
                key_down[move]=FALSE; key_unpressed[move]=TRUE;
                fprintf(trace,"dx=%f dy=%f\n",dx,dy);
                QA_NEXT(10,"movement");
            } else key_down[move]=TRUE;
        }
        break;
    case 10:
        if (ready && main_game_frame-ticks>12) {
            key_pressed[attack]=key_down[attack]=TRUE;
            QA_NEXT(11,"right weapon input");
        }
        break;
    case 11:
        if (ready && actor[65]>=ACTION_BASH_LEFT && actor[65]<=ACTION_SLASH_RIGHT) {
            fprintf(trace,"action=%d\n",actor[65]);
            key_down[attack]=FALSE; key_unpressed[attack]=TRUE;
            QA_NEXT(12,"melee attack action");
        } else if (frames%20==0) key_pressed[attack]=TRUE;
        break;
    case 71:
        if(ready && main_game_frame-ticks>30 && kz_druid_stable(actor)){
            if(druid_jump_cycle==0 && actor[218]==KZ_BEAR)qa_image("druid-bear-retro.bmp");
            if(actor[218]==4)qa_image("druid-bat.bmp");
            if(actor[218]==5)qa_image("druid-draco.bmp");
            druid_jump_floor=kz_tame_float(actor+8);
            druid_airborne=0;
            if(!kz_druid_button(id,BUTTON_PRESS,2))exit(659);
            if(kz_druid_air_form(actor[218])){
                if(!kz_druid_in_flight(actor) || (kz_tame_u16(actor+60)&CHAR_GRAVITY_ON))exit(659);
            }else if(actor[65]!=ACTION_JUMP_BEGIN || !(kz_tame_u16(actor+60)&CHAR_FALL_ON))exit(659);
            QA_NEXT(72,"animal jump through the live engine");
        }
        break;
    case 72:
        if(ready){
            const int flying_form=kz_druid_air_form(actor[218]);
            if(!druid_airborne && kz_tame_float(actor+8)>druid_jump_floor+(flying_form?1.25f:.15f)){
                if(actor[218]==KZ_BEAR)qa_image("druid-bear-jump.bmp");
                if(actor[218]==KZ_BAT)qa_image("druid-bat-air.bmp");
                if(actor[218]==KZ_DRACO)qa_image("druid-draco-air.bmp");
                druid_airborne=1;
            }
            if(flying_form){
                if(kz_tame_float(actor+8)>druid_jump_floor+10.f)exit(751);
                if(druid_airborne==1 && main_game_frame-ticks>28 && kz_druid_stable(actor)){
                    if(!kz_druid_in_flight(actor))exit(752);
                    const unsigned before=actor[65];
                    if(!kz_druid_button(id,BUTTON_PRESS,1) || actor[65]==before)exit(753);
                    druid_airborne=2;
                    fprintf(trace,"PASS Wildshape launched ranged attack in actual flight form=%u\n",actor[218]);
                    fflush(trace);break;
                }
                if(druid_airborne==2 && kz_druid_stable(actor)){
                    if(!kz_druid_in_flight(actor) || !kz_druid_button(id,BUTTON_PRESS,2) ||
                       kz_druid_in_flight(actor) || !(kz_tame_u16(actor+60)&CHAR_GRAVITY_ON))exit(754);
                    druid_airborne=3;break;
                }
            }
            if((flying_form?druid_airborne==3:druid_airborne==1) && !kz_druid_in_flight(actor) && kz_druid_stable(actor)){
                if(kz_tame_u16(actor+60)&CHAR_FALL_ON)exit(660);
                const unsigned shape=actor[218];
                fprintf(trace,"PASS Wildshape live landing form=%u: recovered controls after real air time\n",shape);
                fflush(trace);
                const unsigned before=actor[65];
                if(!kz_druid_button(id,BUTTON_PRESS,1) || actor[65]==before)exit(661);
                if(++druid_jump_cycle>=5){
                    qa_druid_select(id,0.f);
                    if(actor[218])exit(665);
                    main_game_frame+=KZ_SHAPE_RECOVER;
                    // Exercise the actual held keyboard binding, not a synthetic
                    // one-frame press that the next physical input poll releases.
                    QA_NEXT(73,"all animal forms land and can attack");
                    break;
                }
                qa_druid_select(id,0.f);
                if(actor[218])exit(662);
                main_game_frame+=KZ_SHAPE_RECOVER;
                const unsigned next=druid_jump_cycle==1?1:druid_jump_cycle==2?2:druid_jump_cycle==3?4:5;
                const float dx=(next==1||next==4)?-.8f:.8f;
                qa_druid_select_xy(id,dx,next>=4?.8f:0.f,next);
                if(actor[218]!=next)exit(663);
                QA_NEXT(71,"next animal form");
            } else if(main_game_frame-ticks>250)exit(664);
        }
        break;
    case 73:
        if(ready && main_game_frame-ticks>5 && kz_druid_stable(actor)){
            const int shape_key=player_device_button[0][PLAYER_DEVICE_BUTTON_SPECIAL2]%MAX_KEY;
            if(!shape_key)exit(666);
            key_pressed[shape_key]=key_down[shape_key]=TRUE;
            QA_NEXT(74,"hold the mapped Wildshape key");
        }
        break;
    case 74:
        if(ready){
            const int shape_key=player_device_button[0][PLAYER_DEVICE_BUTTON_SPECIAL2]%MAX_KEY;
            key_down[shape_key]=TRUE;
            if(main_game_frame-ticks>KZ_SHAPE_HOLD+5){
                if(kz_druid_read(id,0)<0){
                    fprintf(trace,"WHEEL_LIVE_FAIL active=%u pending=%u action=%u flags=%u held=%u age=%u focus=%u\\n",
                        kz_druid_p[0].active,kz_druid_p[0].pending,actor[65],kz_tame_u16(actor+60),
                        key_down[shape_key],main_game_frame-kz_druid_p[0].pressed,kz_druid_p[0].focus);
                    fflush(trace);exit(666);
                }
                qa_image("druid-wheel-polish.bmp");
                key_down[shape_key]=FALSE; key_unpressed[shape_key]=TRUE;
                QA_NEXT(75,"release held Wildshape key neutrally");
            }
        }
        break;
    case 75:
        if(ready && main_game_frame-ticks>5){
            if(actor[218] || kz_druid_read(id,0)>=0 || kz_druid_p[0].pending)exit(667);
            QA_NEXT(12,"Wildshape wheel opened and cancelled without casting");
        }
        break;
    case 12:
        if (ready && main_game_frame-ticks>45 && (map_room_data[map_current_room][13]&MAP_ROOM_FLAG_TOWN)) {
            qa_key(SDL_SCANCODE_ESCAPE); QA_NEXT(13,"town pause request");
        }
        break;
    case 13:
        if (pause_active && fade && fade[17]) {
            fade[19]=250; QA_NEXT(14,"pause menu");
        }
        break;
    case 14:
        if (save && actor && frames>3) {
            expected[0]=actor[204]; expected[1]=actor[82];
            memcpy(expected+2,actor+144,16);
            FILE *f=fopen("expected.bin","wb");
            if (!f || fwrite(expected,1,sizeof expected,f)!=sizeof expected || fclose(f)) exit(93);
            save[16]=250; QA_NEXT(15,"save callback, first slot");
        }
        break;
    case 15:
        if (save && frames>4) {
            char *path=get_path_from_home("KZ1-1.DAT");
            FILE *f=path?fopen(path,"rb"):NULL;
            if (f) {
                fseek(f,0,SEEK_END); long bytes=ftell(f); fclose(f);
                fprintf(trace,"bytes=%ld\n",bytes);
                if (bytes==sizeof(KzGame) && kz_save_result) { save[16]=250; QA_NEXT(16,"save written"); }
            }
        }
        break;
    case 16:
        if (save && save[39]==1) {
            save[16]=250;
            QA_NEXT(17,"overwrite confirmation");
        }
        break;
    case 17:
        if (save && !save[39] && frames>3) {
            if (!kz_save_result) exit(97);
            KzGame *copy=malloc(sizeof *copy);
            if (!copy || kz_read(get_path_from_home("KZ1-1.DAT.bak"),copy,kz_resources)!=KZ_VALID) exit(98);
            free(copy);
            QA_NEXT(30,"verified previous save in backup");
        }
        break;
    case 20:
        if ((town_return || resume) && loader && qa_window("WLOAD") && frames>10) {
            loader[13]=1; // Second item of the slot list (stat00w >> 8).
            QA_NEXT(28,"select area save in slot 2");
        } else if (loader && damaged && frames>15) {
            if (qa_window("WLOAD") || play_game_active || kz_prepared_slot) exit(99);
            loader[16]=250; QA_NEXT(22,"invalid preview rejected");
        } else if (loader && qa_window("WLOAD") && frames>10) {
            if (kz_last_load!=(recovering?KZ_BACKUP:KZ_VALID)) exit(100);
            if(recovering) qa_image("recovery.bmp");
            loader[16]=250; QA_NEXT(21,"load preview after restart");
        }
        break;
    case 28:
        if(loader && loader[15]==1 && qa_window("WLOAD") && frames>8) {
            if(kz_last_load!=KZ_VALID || (town_return ? map_current_room!=0 : map_current_room==0)) exit(213);
            loader[16]=250;
            QA_NEXT(21,"area save preview after restart");
        }
        break;
    case 21:
        if (ready && !loader && main_game_frame-ticks>45) {
            FILE *f=fopen("expected.bin","rb");
            if (!f || fread(expected,1,sizeof expected,f)!=sizeof expected || fclose(f)) exit(94);
            if (actor[204]!=expected[0] || (!town_return && actor[82]!=expected[1]) || memcmp(actor+144,expected+2,16)) exit(95);
            if(druid_load){
                if(actor[204]!=8 || actor[83] || actor[84] || actor[85] || actor[218] || actor[243]!=136 ||
                   actor[247]!=84)exit(623);
                QA_NEXT(30,"ninth class survived a save and a clean restart");
                break;
            }
            if(items){
                if(strcmp(getenv("KZ_RELOAD"),"items-load")) qa_items(trace,id); else qa_items_load(trace,id);
                QA_NEXT(30,"high item session complete");
                break;
            }
            qa_map(trace);
            if(loading && !strcmp(getenv("KZ_RELOAD"),"utility")){
                qa_utility(trace,id);
                qa_throwkit(trace,id);
                QA_NEXT(30,"workshop utility session complete");
                break;
            }
            if(loading && (!strcmp(getenv("KZ_RELOAD"),"gnomearmor") ||
                           !strcmp(getenv("KZ_RELOAD"),"gnomepack") ||
                           !strcmp(getenv("KZ_RELOAD"),"gnome35armor") ||
                           !strcmp(getenv("KZ_RELOAD"),"gnome35pack"))){
                const char *phase=getenv("KZ_RELOAD");
                int tier=strstr(phase,"armor")?10:5;
                int mode=strstr(phase,"35")?4:3;
                qa_run_progression_trial(trace,id,tier,mode);
                QA_NEXT(30,"Gnome INT 50 session complete");
                break;
            }
            if(loading && (!strcmp(getenv("KZ_RELOAD"),"lategear") ||
                           !strcmp(getenv("KZ_RELOAD"),"duoroles"))){
                int mode=!strcmp(getenv("KZ_RELOAD"),"lategear")?1:2;
                qa_run_progression_trial(trace,id,10,mode);
                QA_NEXT(30,"focused class session complete");
                break;
            }
            if(loading && (!strcmp(getenv("KZ_RELOAD"),"priest-bal1") ||
                           !strcmp(getenv("KZ_RELOAD"),"priest-bal10"))){
                int tier=!strcmp(getenv("KZ_RELOAD"),"priest-bal1")?1:10;
                qa_run_progression_trial(trace,id,tier,7);
                QA_NEXT(30,"Priest balance session complete");
                break;
            }
            if(loading && !strncmp(getenv("KZ_RELOAD"),"progress",8)){
                const char *phase=getenv("KZ_RELOAD");
                int tier=!strcmp(phase,"progress1")?1:!strcmp(phase,"progress5")?5:
                         !strcmp(phase,"progress10")?10:0;
                if(!tier)exit(586);
                qa_run_progression_trial(trace,id,tier,0);
                QA_NEXT(30,"class progression session complete");
                break;
            }
            if(loading && !strncmp(getenv("KZ_RELOAD"),"endgame",7)){
                int layout=atoi(getenv("KZ_RELOAD")+7);
                if(layout<0 || layout>=6)exit(819);
                qa_endgame(trace,id,layout);
                QA_NEXT(30,"endgame balance session complete");
                break;
            }
            if(loading && !strcmp(getenv("KZ_RELOAD"),"motion")){
                qa_motion(trace,id);
                qa_throw_motion(trace,id);
                QA_NEXT(30,"moving encounter session complete");
                break;
            }
            if(loading && !strcmp(getenv("KZ_RELOAD"),"field")){
                QA_NEXT(44,"field comparisons and two pads");
                break;
            }
            if(loading && (town_return || !strcmp(getenv("KZ_RELOAD"),"retreat") || !strcmp(getenv("KZ_RELOAD"),"abyss"))){
                if(town_return) { QA_NEXT(43,"town reload from slot two"); }
                else {
                    qa_town_contact(id,0);
                    QA_NEXT(45,"general store before departure");
                }
                break;
            }
            if (resume) {
                FILE *area=fopen("away.bin","rb");
                if(!area || fgetc(area)!=map_current_room || fclose(area) || !map_current_room) exit(214);
                if(!(map_room_data[map_current_room][13]&2) || kz_word(actor+70)<1524 || actor[90]!=41) exit(335);
                qa_image("resumed.bmp");
                QA_NEXT(30,"area save restored room, identity, HP, map links and HUD after restart");
                break;
            }
            if (loading && !strcmp(getenv("KZ_RELOAD"),"priest")) {
                qa_priest_foundation(trace,id);
                QA_NEXT(30,"Priest foundation session complete");
                break;
            }
            if (loading && !strcmp(getenv("KZ_RELOAD"),"elf-tame")) {
                qa_tame_fixture(trace,id);
                QA_NEXT(30,"Elf Tame session complete");
                break;
            }
            if (loading && !strcmp(getenv("KZ_RELOAD"),"wizard-mana")) {
                qa_mana_respawn(trace,id);
                QA_NEXT(30,"Wizard mana session complete");
                break;
            }
            if (town_test) {
                qa_town_contact(id,0);
                QA_NEXT(32,"general store contact");
                break;
            }
            if (shop_test) {
                qa_shop_open(trace,id);
                QA_NEXT(29,"pet shop opened via PSHOP collision");
                break;
            }
            if (travel) {
                if(map_current_room!=0) exit(199);
                // Start the round-trip at level five without any honors.
                actor[73]=5;actor[88]=15;
                unsigned short xp=1500;
                memcpy(actor+70,&xp,2);memset(actor+89,0,5);
                actor[90]=40;
                destination=qa_passage(trace,id,-1);
                away_room=destination;
                away_xp=kz_word(actor+70);away_diligence=actor[90];
                fprintf(trace,"EXPLORE room=%d flags=%u level=%u xp=%d diligence=%d\n",destination,map_room_data[destination][13],actor[73],away_xp,away_diligence);
                fflush(trace);
                if(away_xp!=1500+24+3*map_room_data[destination][12] || away_diligence!=41 || !(map_room_data[destination][13]&2)) exit(334);
                QA_NEXT(24,"door collision left town");
                break;
            }
            if (recovering) {
                qa_tinker(trace,id); qa_special(trace,id); qa_controls(trace,id); qa_aim(trace,id);
            }
            QA_NEXT(recovering ? 30 : 23,"restored name, class, HP and HUD");
        }
        break;
    case 24:
    case 25:
        if (ready && main_game_frame-ticks>80) {
            float xyz[3]; memcpy(xyz,actor,12);
            if(map_current_room!=destination || !isfinite(xyz[0]) || !isfinite(xyz[1]) ||
                 !isfinite(xyz[2]) || actor[204]!=expected[0] || memcmp(actor+144,expected+2,16)) exit(200);
            if(stage==24){
                qa_image("outbound.bmp");
                qa_travel_save(trace,id);
                destination=qa_passage(trace,id,0);
                QA_NEXT(25,"reverse door callback");
            } else {
                if(map_current_room!=0) exit(201);
                qa_image("returned.bmp");
                int gate=qa_room_door(away_room);
                if(gate<0)exit(418);
                float threshold[3],front[2];
                memcpy(threshold,main_character_data[gate],12);memcpy(front,main_character_data[gate]+120,8);
                float inward=(xyz[0]-threshold[0])*front[0]+(xyz[1]-threshold[1])*front[1];
                fprintf(trace,"TOWN inward=%.2f hero_z=%.2f water=%.2f action=%u\n",inward,xyz[2],room_water_level,actor[65]);fflush(trace);
                if(inward<7 || xyz[2]<room_water_level-.25f || !actor[82])exit(419);
                fprintf(trace,"PASS return spawned on town side of bridge\n");
                if(kz_word(actor+70)!=away_xp || actor[90]!=away_diligence) exit(336);
                destination=qa_passage(trace,id,away_room);
                fprintf(trace,"REVISIT room=%d xp=%u diligence=%u\n",destination,kz_word(actor+70),actor[90]);fflush(trace);
                if(destination!=away_room || kz_word(actor+70)!=away_xp || actor[90]!=away_diligence) exit(337);
                QA_NEXT(37,"level 5 exploration and free backtracking without duplicate rewards");
            }
        }
        break;
    case 37:
        if(ready && main_game_frame-ticks>80) {
            destination=qa_passage(trace,id,0);
            QA_NEXT(38,"second return via an open door");
        }
        break;
    case 38:
        if(ready && main_game_frame-ticks>80) {
            if(map_current_room==0 && kz_word(actor+70)==away_xp && actor[90]==away_diligence){
                qa_classes(trace,id);
                qa_gonne(trace,id);
                qa_doors(trace,id);
                qa_chest_award(trace,id);
                QA_NEXT(30,"town round trip retained player identity and HUD");
            } else exit(338);
        }
        break;
    case 23:
        if(!actor) exit(190);
        if(qa_books(trace,actor)) {
            qa_companions(trace,id); qa_roster(trace,id); qa_retreat(trace,id); qa_arcs(trace,id);
            QA_NEXT(30,"item checks and creature callbacks");
        }
        break;
    case 22:
        if(frames>10) {
            if (!loader || play_game_active || qa_window("WSTATUS")) exit(101);
            QA_NEXT(30,"invalid save cannot enter game");
        }
        break;
    case 29:
        if(actor && frames>6) {
            qa_shop_buy(trace,id);
            QA_NEXT(30,"shop transaction checks");
        }
        break;
    case 31: {
        mouse_x=12;mouse_y=18;
        camera_rotation_xy[0]=4800; camera_rotation_xy[1]=3800;
        camera_distance=camera_to_distance=16.0f;
        unsigned char *v=main_character_data[vehicle];
        if(!main_character_on[vehicle] || !actor || kz_word(v+106)!=id) exit(239);
        qa_event(v,FAST_FUNCTION_BUTTONEVENT,0);
        if(main_game_frame-ticks>36) {
            float z; memcpy(&z,v+8,4);
            fprintf(trace,"FLIGHT z=%.2f to %.2f hp=%u\n",base_height,z,v[82]);fflush(trace);
            if(!isfinite(z) || z<base_height+.2f) exit(240);
            float axes[9],length[3]={0};
            memcpy(axes,actor+108,sizeof axes);
            for(int i=0;i<9;i++)length[i/3]+=axes[i]*axes[i];
            fprintf(trace,"RIDER bone=%d lengths squared=%.3f/%.3f/%.3f\n",actor[64],length[0],length[1],length[2]);fflush(trace);
            for(int i=0;i<3;i++)if(!isfinite(length[i]) || length[i]<.49f || length[i]>1.69f)exit(366);
            qa_image("flight.bmp");
            QA_NEXT(30,"mounted Copter gained altitude across gameplay ticks");
        }
        break;
    }
    case 32:
        if(actor && frames>6) {
            qa_image("general.bmp");
            qa_town_buy(trace,id);
            qa_recruit_board(trace,id);
            QA_NEXT(33,"merchant request checks");
        }
        break;
    case 33:
        if(frames>4) {
            qa_image("merchant.bmp");
            QA_NEXT(30,"town request state after reload");
        }
        break;
    case 34:
        if(actor && frames>6) {
            qa_rigs(trace,id);
            QA_NEXT(35,"collector equipped");
        }
        break;
    case 35:
        if(actor && frames>6){
            qa_image("collector.bmp");
            if(!kz_has_collector(actor))exit(329);
            qa_scan(trace,id);
            QA_NEXT(36,"scanner equipped");
        }
        break;
    case 36:
        if(actor && frames>2){
            qa_image("scanner.bmp");
            actor[73]=10;
            qa_gun_pose(trace,id,132);
            QA_NEXT(39,"Sniper mesh attached");
        }
        break;
    case 39:
        if(actor && frames>5){
            qa_image("sniper.bmp");
            qa_gun_pose(trace,id,133);
            QA_NEXT(40,"Bazooka mesh attached");
        }
        break;
    case 40:
        if(actor && frames>5){
            qa_image("bazooka.bmp");
            qa_guns(trace,id);
            qa_rig_effects(trace,id);
            QA_NEXT(30,"workshop complete");
        }
        break;
    case 45:
        if(actor && frames>6) {
            qa_key_purchase(trace,id);
            memcpy(start,actor,sizeof start);
            expected[0]=actor[190];
            QA_NEXT(46,"paid for route keys before departure");
        }
        break;
    case 46:
        if(actor){
            float pos[2];memcpy(pos,actor,sizeof pos);
            float x=pos[0]-start[0], y=pos[1]-start[1];
            unsigned char *status=qa_window("WSTATUS");
            if(!status || !actor[82] || map_current_room!=0 || actor[190]!=expected[0] || kz_word(actor+188))exit(555);
            if(!status[23] && x*x+y*y>4.f){
                key_down[move]=FALSE;key_unpressed[move]=TRUE;
                if(status[12] || status[13] || status[14] || status[15] || status[43] ||
                   status[29] || !player_device_controls_active[0])exit(556);
                fprintf(trace,"SHOPWALK dx=%.2f dy=%.2f keys=%u\n",x,y,actor[190]);
                QA_NEXT(43,"walked out of shop with HUD clear and keys retained");
            }else{
                if(frames>180)exit(557);
                key_down[move]=TRUE;
            }
        }
        break;
    case 44:
        if(actor && qa_pair(trace,id)) QA_NEXT(30,"field session complete");
        break;
    case 43:
        if(actor && qa_twin_session(trace,id)) QA_NEXT(30,"Abyss route complete");
        break;
    case 42:
        if(actor && qa_wheel_session(trace,id)) QA_NEXT(30,"wheel movement restored");
        break;
    case 41:
        if(actor && qa_gallery(trace,id)) QA_NEXT(30,"gallery attachments");
        break;
    case 30:
        if (unknown) {
            FILE *f=fopen(kz_path(1),"rb");
            if(!f || fseek(f,0,SEEK_END) || ftell(f)!=sizeof(KzGame) || fclose(f) || kz_version(kz_path(1))!=2)exit(826);
            fprintf(trace,"PASS save with unregistered items refused by the load menu and left on disk\n");
        } else if (damaged) qa_worlds(trace);
        fprintf(trace,"COMPLETE\n"); fclose(trace); quitgame=TRUE; break;
    }
#undef QA_NEXT
}

