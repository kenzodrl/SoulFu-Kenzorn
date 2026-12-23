#ifndef KZ_DRUID_FORM_H
#define KZ_DRUID_FORM_H
enum { KZ_BEAR_SWIPE_CONTACT=14, KZ_BEAR_SLAM_CONTACT=23, KZ_BEAR_SWIPE_COOLDOWN=34, KZ_BEAR_SLAM_COOLDOWN=46, KZ_BEAR_SWIPE_BONUS=2 };
enum { KZ_HUMAN=0, KZ_WOLF=1, KZ_SPIDER=2, KZ_BEAR=3, KZ_BAT=4, KZ_DRACO=5 };
enum { KZ_WOLF_STR=13, KZ_SPIDER_STR=20, KZ_BEAR_STR=25, KZ_BAT_STR=35, KZ_DRACO_STR=45, KZ_SHAPE_HOLD=12, KZ_SHAPE_RECOVER=180 };
static inline int kz_shape_allowed(int form, unsigned strength) {
    return form==KZ_HUMAN || (form==KZ_WOLF && strength>=KZ_WOLF_STR) ||
        (form==KZ_SPIDER && strength>=KZ_SPIDER_STR) ||
        (form==KZ_BEAR && strength>=KZ_BEAR_STR) ||
        (form==KZ_BAT && strength>=KZ_BAT_STR) || (form==KZ_DRACO && strength>=KZ_DRACO_STR);
}
static inline unsigned kz_shape_damage(int form, unsigned strength) {
    return ((form==KZ_BEAR || form==KZ_DRACO)?3u:form==KZ_WOLF?2u:1u)+(strength>50u?50u:strength)/10u;
}
// Natural attacks penetrate only the portion of positive armor above four.
// STR grants one point per ten, capped at five. Weaknesses and ordinary armor
// retain their native signed behavior.
static inline unsigned kz_shape_pierce(unsigned strength,int resistance) {
    if(resistance<=4)return 0;
    const unsigned budget=(strength>50u?50u:strength)/10u;
    const unsigned excess=(unsigned)(resistance-4);
    return budget<excess?budget:excess;
}
#endif
