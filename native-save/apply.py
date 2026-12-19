"""Wire versioned storage into the pinned VM after the Lote 6 patches."""
from pathlib import Path
import sys, shutil

root = Path(sys.argv[1])
source = root / 'source'
data = root / 'datadir'

def replace(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f'expected a single {old!r} in pinned sources')
    return s.replace(old,new)

def block(s, start, end, value):
    a=s.index(start)
    b=s.index(end,a)
    return replace(s,s[a:b],value)

for name in ('store.h','engine.h'):
    shutil.copyfile(Path(__file__).with_name(name),source/name)
vm = source/'runsrc.c'
s=vm.read_text(encoding='latin1')
s=block(s,'////Xuln\'s Saving System////\nFILE* savefile;', '//-------',
        '// Kenzorn storage based on Xuln\'s save fields\n#include "engine.h"\n\n')
s=replace(s,'    char *fullpath = NULL;\n','')
s=block(s,'                    case SYS_SAVE:',"                    ////End of Xuln",'''                    case SYS_SAVE:
                        kz_save_result = kz_save_game(j);
                        log_message("Kenzorn save slot %d success=%d", (int)j, kz_save_result);
                        break;
                    case SYS_LOAD:
                        if (!kz_load_game(j)) log_message("Kenzorn rejected slot %d", (int)j);
                        break;
''')
s=block(s,'                    case SYS_LOAD:\n                        // Check if a file','                    case SYS_SCREENPARAMS:', '''                    case SYS_SAVE:
                        i = kz_save_result;
                        break;
                    case SYS_LOAD:
                        i = k==2 ? kz_last_load : kz_prepare(j,k);
                        break;
''')
vm.write_text(s,encoding='latin1')

# Only change the embedded first-run profile. Preserve user-configured devices.
cfg=data/'CONFIG.DAT'
raw=bytearray(cfg.read_bytes())
assert raw[279]==2 and raw[256:260]==bytes.fromhex('0018000c')
raw[279]=1
cfg.write_bytes(raw)

save=data/'WSAVE.SRC'
s=save.read_text(encoding='latin1')
s=replace(s,'#define pending_slot','#define feedback self.stat15l\n#define pending_slot')
s=replace(s,'  slot_save = 0','  slot_save = 0\n  feedback = 0')
s=replace(s,'    button_one = 0\n  slot_save','    button_one = 0\n    feedback = 0\n  slot_save')
s=replace(s,'SystemGet(SYS_LOAD,slot_save+1,0)','SystemGet(SYS_LOAD,slot_save+1,1)')
s=replace(s,'          pending_slot = slot_save+1','          feedback = 0\n          pending_slot = slot_save+1')
s=replace(s,'''          SystemSet(SYS_SAVE,slot_save+1,0,0)
          ButtonSound()''','''          SystemSet(SYS_SAVE,slot_save+1,0,0)
          if(SystemGet(SYS_SAVE,slot_save+1,0))
            feedback = 1
            ButtonSound()
          else
            feedback = 2
            BuzzerSound()''')
s=replace(s,'  //Setup Slot','''  if(feedback == 1)
    WindowString(WHITE,1.0,12.0,"Saved")
  if(feedback == 2)
    WindowString(WHITE,1.0,12.0,"Save failed")
  //Setup Slot''')
save.write_text(s,encoding='latin1')
loader=data/'WLOADER.SRC'
s=loader.read_text(encoding='latin1')
s=replace(s,'  // Button actions','''  if(SystemGet(SYS_LOAD,slot_load+1,2) == 4)
    WindowString(WHITE,0.0,1.5,"Backup")
  // Button actions''')
loader.write_text(s,encoding='latin1')
