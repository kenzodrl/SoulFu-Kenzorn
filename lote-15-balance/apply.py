"""Patch the original classic rules once, before script compilation."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
def change(file,before,after,count=1):
    f=root/file
    s=f.read_text(encoding='latin1')
    assert s.count(before)==count,(f,before,s.count(before))
    f.write_text(s.replace(before,after),encoding='latin1')

# Kenzorn uses the full eight-class rule table every time, including cold start.
change('datadir/WSTART.SRC','  // Start looped/distance sounds', '''  // Kenzorn uses the eight-class rules and five points per level.
  SystemSet(SYS_PAYINGCUSTOMER, 0, 0, TRUE)
  // Start looped/distance sounds''')
change('datadir/CPLAYER.SRC','  self.hits = self.hitsmax\n  self.mana = self.manamax', '''  // Keep extreme low rolls playable without raising a class ceiling.
  if(self.hitsmax < 5)
    self.hitsmax = 5
  self.hits = self.hitsmax
  self.mana = self.manamax''')
# XP scaling is damped for all nine playable classes. Pets retain their own curve.
p='source/experi.c'
change(p,'    unsigned char intelligence;','    unsigned char intelligence;\n    int gained;')
f=root/p
s=f.read_text()
a=s.index('                        intelligence = intelligence + 10;')
b=s.index('                        // Check for level ups...',a)
change(p,s[a:b],'''                        if(good_guy && character_data[204]<9 && !memcmp(main_character_script_name[character],"CPLAYER",8))
                        {
                            gained = ((int)experience_amount * (35 + intelligence) + 25) / 50;
                        }
                        else
                        {
                            gained = (int)experience_amount * (10 + intelligence) / 25;
                        }
                        if(affecting_single_character && !gained) gained = 1;
                        // The engine allows at most one level per award. Avoid 16-bit wrap.
                        gained += *((unsigned short*) (character_data+70));
                        if(gained > level_experience_needed[level]) gained=level_experience_needed[level];
                        *((unsigned short*) (character_data+70)) = (unsigned short)gained;

''')
p='datadir/ITINKER.SRC'
change(p,'int ChanceOfWorking(int expression, int intelligence)', 'int ChanceOfWorking(int expression, int intelligence, int profession, int rank)')
change(p,'ChanceOfWorking(expression, self.int)','ChanceOfWorking(expression, self.int, self.class, self.level)',2)
change(p,'  chance = 200 - ((chance - intelligence)*5)', '''  // A profession bonus must never unlock a blueprint.
  if(chance == 200)
    return 0
  chance = 200 - ((chance - intelligence)*5)''')
change(p,'  chance = chance>>1','''  chance = chance>>1
  if(profession == CLASS_GNOME && expression >= 5)
    chance = chance + 10
    if(rank >= 5)
      chance = chance + 5
    if(rank >= 8)
      chance = chance + 5''')
change(p,'        damage = DamageIfFailed(expression)','''        damage = DamageIfFailed(expression)
        if(self.class == CLASS_GNOME && expression >= 5)
          damage = expression''')
change(p,'            FixCharacterLocation(child)','''            if(expression == 8 && self.class == CLASS_GNOME)
              child.hitsmax = 12 + ((self.int-30)/5)
              if(child.hitsmax > 16)
                child.hitsmax = 16
              child.hits = child.hitsmax
            FixCharacterLocation(child)''')
p='datadir/IGONNE.SRC'
change(p,'int FrameEvent()', '''int KZHandling(int self)
  int bonus
  bonus = 0
  if(self.class == CLASS_GNOME && self.int > 15)
    bonus = (self.int-15)/2
    if(bonus > 10)
      bonus = 10
  return (self.dex+bonus)

int FrameEvent()''')
change(p,'  dex = self.dex','  dex = KZHandling(self)',2)
