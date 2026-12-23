"""Death penalty: drop only progress within the current level.

Called after the existing gameplay, item ID and UI patches.
"""
from pathlib import Path
import sys
tree=Path(sys.argv[1])
def edit(path,fn):
    p=tree/path
    s=p.read_text('latin1')
    t=fn(s)
    assert t!=s,path
    p.write_text(t,encoding='latin1')
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
def native(s):
    s=one(s,'#define MAX_EXPERIENCE_TYPE  8','#define MAX_EXPERIENCE_TYPE  9')
    s=one(s,'#define EXPERIENCE_VIRTUE_COURAGE      6','#define EXPERIENCE_VIRTUE_COURAGE      6\n#define EXPERIENCE_GET_LEVEL_BASE      7\n#define EXPERIENCE_RESET_PROGRESS      8')
    return one(s,'            // Check some stuff...\n            character_data = main_character_data[character];','''            // Check some stuff...
            character_data = main_character_data[character];
            // XP is cumulative in SoulFu. Reset to the threshold of the
            // level already earned, not numeric zero except at level 1.
            // Handle this before mount/rider routing: exactly this hero.
            if(experience_type == EXPERIENCE_GET_LEVEL_BASE ||
               experience_type == EXPERIENCE_RESET_PROGRESS)
            {
                level = character_data[73];
                if(level < 1 || level > MAX_LEVEL) return 65535;
                unsigned short base = level_experience_needed[level-1];
                if(experience_type == EXPERIENCE_RESET_PROGRESS)
                    *((unsigned short*) (character_data+70)) = base;
                return base;
            }''')
edit('source/experi.c',native)
edit('datadir/DEFINE.TXT',lambda s:one(s,'#define EXPERIENCE_VIRTUE_COURAGE      6','#define EXPERIENCE_VIRTUE_COURAGE      6\n#define EXPERIENCE_GET_LEVEL_BASE      7\n#define EXPERIENCE_RESET_PROGRESS      8'))
def status(s):
    a=s.index('int LoseLevels(')
    b=s.index('//----------------------------------------------------------------------',a)
    # This entire legacy routine removed levels, random attributes, random
    # bag items and now-invalid equipment. None of it applies to XP-only.
    assert 'RollDice' in s[a:b] and 'self.level--' in s[a:b]
    s=s[:a]+s[b:]
    old='''              else
                // Cost us half of our levels to respawn in town...
                // Also cost us some random items (if we actually lose a level)...
                LoseLevels(binding, binding.level>>1, 8)'''
    s=one(s,old,'''              // Only a real death clears progress, not initial spawn,
              // a loaded live hero or a transition. Whether town or one-up,
              // a trained character keeps all earned levels/stat points.
              if(binding.hits == 0)
                ExperienceFunction(self.binding, EXPERIENCE_RESET_PROGRESS, 0, FALSE)''')
    # The progression display should count XP within this level, not its
    # cumulative storage value, so the new penalty really reads 0 / next.
    s=one(s,'  int    statmax','  int    statmax, level_xp_base, level_xp_goal, level_xp_current')
    s=one(s,'      NumberString(binding.exp, ExperienceFunction(self.binding, EXPERIENCE_GET_NEEDED, 1, FALSE), 53, 17, 1.0, 2.0)','''      if(binding.level < 10)
        level_xp_base = ExperienceFunction(self.binding, EXPERIENCE_GET_LEVEL_BASE, 0, FALSE)
        level_xp_goal = ExperienceFunction(self.binding, EXPERIENCE_GET_NEEDED, 1, FALSE)
        level_xp_current = binding.exp - level_xp_base
        if(level_xp_current < 0)
          level_xp_current = 0
        NumberString(level_xp_current, level_xp_goal-level_xp_base, 53, 17, 1.0, 2.0)
      else
        NumberString(binding.exp, -1, 53, 17, 1.0, 2.0)''')
    assert 'LoseLevels(' not in s
    return s
edit('datadir/WSTATUS.SRC',status)
print('PASS native death policy retains level, stats and inventory; XP within level shown')
