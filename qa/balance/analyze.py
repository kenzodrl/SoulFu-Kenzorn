"""Verify the matched Windows class matrix and summarize observed medians."""
import itertools
import math
import statistics
import sys
from pathlib import Path

CLASSES = ("Soldier", "Wizard", "Healer", "Gnome", "Elf", "Mystic", "Dwarf", "Hubbin")
LEVELS = (1, 5, 10)
MATCH = ("weapon", "str", "dex", "int", "mana", "ammo", "enemy_hp", "enemies", "foe")


def read(root):
    rows = {}
    for tier in LEVELS:
        for line in (root / f"progress{tier}.log").read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if not line.startswith("PROGRESSION "):
                continue
            row = dict(part.split("=", 1) for part in line.split()[1:])
            level, seed, party = map(int, (row["level"], row["seed"], row["party"]))
            key = (level, row["class"], seed, party)
            if level != tier or key in rows:
                raise ValueError(f"Unexpected or duplicate trial {key}")
            kill, foes, tick, first, dealt = map(int, (row["kills"], row["enemies"], row["ticks"],
                                                       row["first"], row["damage"]))
            if not (0 <= kill <= foes and 1 <= tick <= 375 and 0 <= first <= tick):
                raise ValueError(f"Impossible encounter result {key}")
            if foes != (2 if tier == 5 else 1) or dealt < 0 or bool(dealt) != bool(first):
                raise ValueError(f"Invalid damage/roster {key}")
            for name in ("walk", "p2_walk", "enemy_move"):
                d = float(row[name])
                if not math.isfinite(d) or d < 0:
                    raise ValueError(f"Invalid travel: {key}, {name}")
            if party == 1 and any(float(row[k]) for k in ("p2_hp", "p2_hurt", "p2_ammo_spent", "p2_walk")):
                raise ValueError(f"Solo contains companion evidence {key}")
            rows[key] = row
    expected = set(itertools.product(LEVELS, CLASSES, range(3), (1, 2)))
    if rows.keys() != expected:
        raise ValueError(f"Matrix incomplete; missing={expected - rows.keys()}, extra={rows.keys() - expected}")
    for tier, cls, seed in itertools.product(LEVELS, CLASSES, range(3)):
        one, two = (rows[tier, cls, seed, n] for n in (1, 2))
        mismatch = [k for k in MATCH if one[k] != two[k]]
        if mismatch:
            raise ValueError(f"Unmatched solo and duo starts: {(tier, cls, seed)} {mismatch}")
    for tier, party in itertools.product(LEVELS, (1, 2)):
        group = [r for (lv, _, _, ps), r in rows.items() if lv == tier and ps == party]
        if not any(float(r["enemy_move"]) > 0.25 for r in group):
            raise ValueError(f"Opponents did not move: {(tier, party)}")
        if not any(int(r["damage"]) for r in group):
            raise ValueError(f"No attack landed: {(tier, party)}")
    return rows


def summary(root, rows):
    lines = [
        "# Class progression baseline",
        "",
        f"Commit: `{(root / 'BUILD-COMMIT.txt').read_text().strip()}`. {len(rows)} native-engine trials.",
        "Three matched starts per level, class and party size. A duo always adds a Soldier.",
        "",
        "Damage and kills are team results. Survival and received damage elsewhere are P1's.",
        "Survived means alive at the end of a maximum 375-tick encounter, not necessarily victorious.",
        "The fixtures isolate basic attacks with starter gear. No support spell rotations, hats, vehicles,",
        "healing-item use, XP routes, human input or full campaign are measured.",
        "",
        "| Level | Class | Median damage solo / duo | Median P1 HP lost solo / duo | P1 survived solo / duo (of 3) | Team clears solo / duo (of 3) |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for level, cls in itertools.product(LEVELS, CLASSES):
        groups = [[rows[level, cls, seed, party] for seed in range(3)] for party in (1, 2)]
        def pair(f):
            return " / ".join(str(f(g)) for g in groups)
        damage = pair(lambda g: statistics.median(int(r["damage"]) for r in g))
        incoming = pair(lambda g: statistics.median(int(r["p1_hurt"]) for r in g))
        survive = pair(lambda g: sum(int(r["p1_hp"]) > 0 for r in g))
        clear = pair(lambda g: sum(r["kills"] == r["enemies"] for r in g))
        lines.append(f"| {level} | {cls} | {damage} | {incoming} | {survive} | {clear} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "summary.md").write_text(summary(root, read(root)), encoding="utf-8")
