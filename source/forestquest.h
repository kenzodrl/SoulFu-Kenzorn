// Explicit shared campaign quest state. No inventory, door flags, virtue,
// actor slot or room object bit is reused for these three unique cores.
#ifndef KZ_FOREST_QUEST_H
#define KZ_FOREST_QUEST_H
#include <stdint.h>
typedef struct {
    uint8_t stage[3]; // 0 guardian alive, 1 dropped, 2 collected, 3 deposited
    uint8_t awakened; // 0 dormant, 1 awakened, 2 defeated (terminal)
} KzForestQuest;
enum { KZ_CORE_ALIVE=0,KZ_CORE_DROPPED=1,KZ_CORE_COLLECTED=2,KZ_CORE_DEPOSITED=3 };
static inline int kz_forest_complete(const KzForestQuest *q) {
    return q->stage[0]==KZ_CORE_DEPOSITED && q->stage[1]==KZ_CORE_DEPOSITED && q->stage[2]==KZ_CORE_DEPOSITED;
}
static inline int kz_forest_valid(const KzForestQuest *q) {
    return q->stage[0]<=3 && q->stage[1]<=3 && q->stage[2]<=3 &&
           q->awakened<=2 && (!q->awakened || kz_forest_complete(q));
}
// JUNGSHRN previously had no records. Old visited masks end in 11;
// only the new explicit 01 signature qualifies, and only after defeat.
static inline int kz_forest_compassion_mark(const KzForestQuest *q,uint8_t mask) {
    return (mask&3)==1 && q->awakened==2 && kz_forest_complete(q);
}
static inline int kz_forest_advance(KzForestQuest *q,int id,int to) {
    if(id<0||id>2||to<1||to>3||q->stage[id]+1!=to)return 0;
    q->stage[id]=(uint8_t)to;return 1;
}
#endif
