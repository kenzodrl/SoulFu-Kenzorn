#ifndef KZ_TAME_RULES_H
#define KZ_TAME_RULES_H

#include <stdint.h>
#include <string.h>

enum { KZ_TAME_HOLD = 36, KZ_TAME_RETRY = 54, KZ_TAME_CONFIRM = 180 };
enum KzTameRank { KZ_TAME_NONE, KZ_TAME_COMMON, KZ_TAME_TOUGH, KZ_TAME_LATE };
enum KzTameResult { KZ_TAME_WAIT, KZ_TAME_CANCEL, KZ_TAME_READY, KZ_TAME_REPLACE };

typedef struct {
    uint32_t generation;
    uint16_t slot;
} KzTameIdentity;

typedef struct {
    KzTameIdentity target;
    uint32_t started;
    uint8_t active;
    uint8_t starting_hp;
} KzTameHold;

typedef struct {
    KzTameIdentity target;
    uint32_t started;
    uint8_t active;
} KzTameWindow;

static inline int kz_tame_equal(KzTameIdentity a, KzTameIdentity b) {
    return a.slot == b.slot && a.generation == b.generation;
}

/* Native monster scripts, not the legacy "eats tripe" flag. Lizzers and
 * Porcs are armed humanoids; Eye Bats are magical monsters. */
static inline enum KzTameRank kz_tame_species(const char *script, unsigned appearance,
                                             int boss_room) {
    const unsigned variant = appearance >> 6;
    if (!strncmp(script,"CRAT",8)) {
        if (variant == 2 && (boss_room || (appearance & 15) == 15)) return KZ_TAME_NONE;
        return variant >= 2 ? KZ_TAME_TOUGH : KZ_TAME_COMMON;
    }
    if (!strncmp(script,"CTRANCH",8))
        return variant == 3 ? KZ_TAME_NONE : variant == 2 ? KZ_TAME_LATE : KZ_TAME_TOUGH;
    if (!strncmp(script,"CWUFF",8) || !strncmp(script,"CSNAKE",8) ||
        !strncmp(script,"CBAT",8) || !strncmp(script,"CGRUBBUG",8) ||
        !strncmp(script,"CKITTEN",8))
        return variant >= 2 ? KZ_TAME_LATE : variant ? KZ_TAME_TOUGH : KZ_TAME_COMMON;
    if (!strncmp(script,"CGRUBMUM",8) || !strncmp(script,"CROACHIE",8))
        return variant >= 2 ? KZ_TAME_LATE : KZ_TAME_TOUGH;
    if (!strncmp(script,"CWHELP",8)) return KZ_TAME_LATE;
    return KZ_TAME_NONE;
}

static inline int kz_tame_eligible(enum KzTameRank rank, unsigned level, unsigned dex) {
    if (rank == KZ_TAME_COMMON) return 1;
    if (rank == KZ_TAME_TOUGH) return level >= 5 && dex >= 20;
    if (rank == KZ_TAME_LATE) return level >= 8 && dex >= 35;
    return 0;
}

/* Positive health is a safety check, not a capture threshold. */
static inline void kz_tame_start(KzTameHold *h, KzTameIdentity target, uint32_t now, uint8_t hp) {
    *h = (KzTameHold){target, now, hp != 0, hp};
}

static inline enum KzTameResult kz_tame_update(KzTameHold *h, KzTameIdentity target,
    uint32_t now, int held, int valid, uint8_t hp, int damaged, int occupied, int confirmed) {
    if (!h->active) return KZ_TAME_WAIT;
    if (!kz_tame_equal(h->target, target) || !held || !valid || !hp || damaged || hp < h->starting_hp) {
        h->active = 0;
        return KZ_TAME_CANCEL;
    }
    if ((uint32_t)(now - h->started) < KZ_TAME_HOLD) return KZ_TAME_WAIT;
    h->active = 0;
    return occupied && !confirmed ? KZ_TAME_REPLACE : KZ_TAME_READY;
}

static inline void kz_tame_window_set(KzTameWindow *w, KzTameIdentity target, uint32_t now) {
    *w = (KzTameWindow){target, now, 1};
}

static inline int kz_tame_window_has(const KzTameWindow *w, KzTameIdentity target,
                                    uint32_t now, uint32_t duration) {
    return w->active && kz_tame_equal(w->target, target) && (uint32_t)(now - w->started) < duration;
}

static inline unsigned kz_tame_cap(unsigned v, unsigned n) {
    return v < n ? v : n;
}

/* Calculate from the original animal's stats, never from an already buffed
 * value. Apply max HP without creating healing on ownership/stat changes. */
static inline unsigned kz_tame_max_hp(unsigned base, unsigned level, unsigned owner_hp) {
    return kz_tame_cap(base + kz_tame_cap(level, 10) + kz_tame_cap(owner_hp, 100) / 10, 100);
}
static inline unsigned kz_tame_stat(unsigned base, unsigned owner_stat) {
    return kz_tame_cap(base + kz_tame_cap(owner_stat, 50) / 4, 50);
}

#endif
