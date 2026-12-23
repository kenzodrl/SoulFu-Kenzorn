"""Bound the existing 100-entry scoreboard without changing its format."""
from pathlib import Path
import sys
path=Path(sys.argv[1])/'datadir'/'WHISCORE.SRC'
raw=path.read_bytes()
sep=b'\0' if b'\0' in raw else (b'\r\n' if b'\r\n' in raw else b'\n')
s=raw.decode('latin-1').replace(sep.decode('latin-1'),'\n')
edits=[
('#define MAX_HISCORE 100','#define MAX_HISCORE 100\n#define HISCORE_FILE_MIN 2384'),
('  if(openfile)\n    openfile = openfile+384','  if(openfile && FileOpen("CONFIG.DAT", FILE_SIZE) >= HISCORE_FILE_MIN)\n    openfile = openfile+384\n  else\n    openfile = NULL'),
('    if(scorefile)\n      scorefile = scorefile+384','    if(scorefile && FileOpen("CONFIG.DAT", FILE_SIZE) >= HISCORE_FILE_MIN)\n      scorefile = scorefile+384',2),
('      // Add a null entry on the last one...\n      i = 0','      // The loop exits at 100; the last real index is 99.\n      entry = MAX_HISCORE-1\n      i = 0'),
('      current = MAX_HISCORE\n      while(current > entry)\n        current--\n        i = 0','      current = MAX_HISCORE-1\n      while(current > entry)\n        i = 0'),
('          FileWriteByte(scorefile, (current*20)+i, temp)\n          i++\n      // Add the new entry','          FileWriteByte(scorefile, (current*20)+i, temp)\n          i++\n        current--\n      // Add the new entry'),
('    if(scorefile && !StringCompare(target.name, "Test"))','    if(scorefile && FileOpen("CONFIG.DAT", FILE_SIZE) >= HISCORE_FILE_MIN && !StringCompare(target.name, "Test"))'),
('          i++\n          InsertEntry(target, target_score, i)\n          return TRUE','          i++\n          if(i >= MAX_HISCORE)\n            return FALSE\n          InsertEntry(target, target_score, i)\n          return TRUE'),
]
for old,new,*count in edits:
 assert s.count(old)==(count[0] if count else 1),old
 s=s.replace(old,new)
path.write_bytes(s.replace('\n',sep.decode('latin-1')).encode('latin-1'))
print("Highscore: 100 rows bounded, short CONFIG.DAT rejected")
