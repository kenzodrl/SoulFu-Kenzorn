"""Raise the XP needed in each hero level without changing legacy save encoding.

The old cumulative floors serialize the *current level's base*. Keep them:
existing saves preserve the exact level and absolute within-level XP. The
next-level requirement is a separate goal, 10% higher in levels 1-3 and 15%
higher afterwards. A level-up still writes the existing floor of the next
level, so no save migration or re-randomization is needed. A dedicated score
getter reconstructs cumulative earned XP with the extra requirements.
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
 s=one(s,'#define MAX_EXPERIENCE_TYPE  9','#define MAX_EXPERIENCE_TYPE  10')
 s=one(s,'#define EXPERIENCE_RESET_PROGRESS      8','#define EXPERIENCE_RESET_PROGRESS      8\n#define EXPERIENCE_GET_SCORE_XP         9')
 marker='//-----------------------------------------------------------------------------------------------\nunsigned short experience_function_character'
 helpers='''// Save files retain the legacy level floor; only the goal changes.
static unsigned short kz_experience_goal(unsigned char level, int hero)
{
    unsigned short base = level_experience_needed[level-1];
    unsigned short span = level_experience_needed[level] - base;
    return base + span + (hero ? (span * (level <= 3 ? 10 : 15) + 50) / 100 : 0);
}

static int kz_xp_hero(unsigned short character, const unsigned char *data)
{
    return data[78] == TEAM_GOOD && data[204] < 9 &&
           !memcmp(main_character_script_name[character], "CPLAYER", 8);
}

// Scores use actual earned cumulative XP, not the encoding's level floors.
// For out-of-range legacy/debug values retain the old raw score behavior.
static unsigned short kz_experience_score(unsigned char level, unsigned short xp, int hero)
{
    if(!hero || level < 1 || level > MAX_LEVEL) return xp;
    if(xp < level_experience_needed[level-1] ||
       (level < MAX_LEVEL && xp > kz_experience_goal(level, 1)) ||
       (level == MAX_LEVEL && xp != level_experience_needed[MAX_LEVEL-1])) return xp;
    unsigned short extra = 0;
    for(unsigned char l=1; l<level; l++)
        extra += kz_experience_goal(l, 1) - level_experience_needed[l];
    return xp + extra;
}

'''
 s=one(s,marker,helpers+marker)
 s=one(s,'            if(experience_type == EXPERIENCE_GET_LEVEL_BASE ||','''            if(experience_type == EXPERIENCE_GET_SCORE_XP)
                return kz_experience_score(character_data[73],
                    *((unsigned short*) (character_data+70)), kz_xp_hero(character, character_data));
            if(experience_type == EXPERIENCE_GET_LEVEL_BASE ||''')
 s=one(s,'return level_experience_needed[level];','return kz_experience_goal(level, kz_xp_hero(character, character_data));')
 s=one(s,'if(gained > level_experience_needed[level]) gained=level_experience_needed[level];','''unsigned short goal = kz_experience_goal(level, kz_xp_hero(character, character_data));
                        if(gained > goal) gained=goal;''')
 s=one(s,'>= level_experience_needed[level])','>= goal)')
 return s
edit('source/experi.c',native)
edit('datadir/DEFINE.TXT',lambda s:one(s,'#define EXPERIENCE_RESET_PROGRESS      8','#define EXPERIENCE_RESET_PROGRESS      8\n#define EXPERIENCE_GET_SCORE_XP         9'))
edit('datadir/WHISCORE.SRC',lambda s:one(s,'      target_score = target.exp','      target_score = ExperienceFunction(target_index, EXPERIENCE_GET_SCORE_XP, 0, FALSE)'))
edit('datadir/WSTATUS.SRC',lambda s:one(s,'NumberString(binding.exp, -1, 53, 17, 1.0, 2.0)','NumberString(ExperienceFunction(self.binding, EXPERIENCE_GET_SCORE_XP, 0, FALSE), -1, 53, 17, 1.0, 2.0)'))
print('PASS XP requirements +10% early, +15% mid/end; legacy level floors and non-player progression retained')
