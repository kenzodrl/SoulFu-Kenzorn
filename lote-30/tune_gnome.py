"""Adjust the two advanced workshop weapons in the generated game scripts."""
import sys
from pathlib import Path


def one(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected a unique game-script anchor: {old!r}")
    return source.replace(old, new, 1)


def apply(root):
    data = root / "datadir"
    gear = data / "KZGEAR.SRC"
    rounds = data / "PGONNE.SRC"
    g = gear.read_text("latin1")
    p = rounds.read_text("latin1")
    g = one(g, "int Blast(int shot)\n  int i, victim, prior, hits\n",
            """// Record a capped rating from the Gnome at projectile release.
int AdvancedTraining(int actor, int threshold)
  int steps
  if(actor)
    if(actor.class == CLASS_GNOME && actor.int >= threshold)
      steps = (actor.int-threshold)/5
      if(steps > 4)
        steps = 4
      return steps
  return 0

// The starter Gonne never calls this. Preserve signed weaknesses.
int SniperPierce(int defense, int mastery)
  int floor, cap
  floor = 4-mastery
  cap = 5+mastery
  if(defense <= floor || defense >= 128)
    return 0
  if(defense > floor+cap)
    return cap
  return defense-floor

int BlastEligible(int shot, int victim, int i, float radius)
  if(victim)
    if(i != shot.owner && victim.hits && victim.team != TEAM_NEUTRAL && victim.team != shot.team)
      if(!victim.intimer && Near(shot, victim, radius))
        return TRUE
  return FALSE

int Blast(int shot)
  int i, victim, prior, hits, skill, count, bonus
  float radius
""")
    g = one(g, """  hits = 0
  i = 0
  while(i < MAX_CHARACTER)
    victim = FindByIndex(i)
    if(victim)
      if(i != shot.owner && victim.hits && victim.team != TEAM_NEUTRAL && victim.team != shot.team)
        if(!victim.intimer && Near(shot, victim, 7.0))
          shot.target = i
          DamageTarget(DAMAGE_FIRE, 6+Pierce(victim.deffire, 3), 1)
          hits++
    i++
""", """  hits = 0
  skill = shot.misc5
  radius = 7.0+(skill*0.5)
  bonus = 0
  if(skill)
    count = 0
    i = 0
    while(i < MAX_CHARACTER && count < 2)
      victim = FindByIndex(i)
      if(BlastEligible(shot, victim, i, radius))
        count++
      i++
    if(count >= 2)
      bonus = skill

  i = 0
  while(i < MAX_CHARACTER)
    victim = FindByIndex(i)
    if(BlastEligible(shot, victim, i, radius))
      shot.target = i
      DamageTarget(DAMAGE_FIRE, 6+bonus+Pierce(victim.deffire, 3), 1)
      hits++
    else
      // Wooden crates are neutral but use the ordinary damage/break event.
      // Never count scenery towards the group damage bonus.
      if(victim && i != shot.owner)
        if(victim.team == TEAM_NEUTRAL && victim.hits && !victim.intimer)
          if(SystemGet(SYS_CHARACTERSCRIPTFILE, 0, i) == "FILE:CCRATE.RUN")
            if(Near(shot, victim, radius))
              shot.target = i
              DamageTarget(DAMAGE_FIRE, 6, 1)
    i++
""")
    p = one(p, "KZGEAR.Pierce(armored.defedge, 5)", "KZGEAR.SniperPierce(armored.defedge, self.misc5)")
    # misc5 was the bone attachment offset. Only overwrite it after release
    # (the script has removed PART_STUCK_ON) and only for these two rounds.
    p = one(p, '    if(self.misc7 == 132)\n      self.image = "FILE:LITEGONN.RGB"',
            '    if(self.misc7 == 132)\n      self.misc5 = KZGEAR.AdvancedTraining(FindOwner(), 30)\n      self.image = "FILE:LITEGONN.RGB"')
    # Anchor to the release parameters, not to a texture name replaced by the art pass.
    rocket_release = "      self.evtimer = 46\n      self.colsize = 0.6"
    p = one(p, rocket_release,
            "      self.misc5 = KZGEAR.AdvancedTraining(FindOwner(), 35)\n"
            + rocket_release)
    gear.write_text(g, "latin1")
    rounds.write_text(p, "latin1")
    print("Applied capped Gnome-only progression to Sniper and Bazooka impacts")


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
