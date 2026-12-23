"""Kenzorn split-screen integration for the Claude NPC runtime.
Apply engine hooks after lote-54, and runtime adaptation before npc build.
The authoring tool then hashes and compiles the adapted runtime itself.
"""
from pathlib import Path
import sys
def edit(path,old,new):
 raw=path.read_bytes();crlf=b'\r\n' in raw
 s=raw.decode('latin1').replace('\r\n','\n')
 assert s.count(old)==1,(path,old,s.count(old))
 s=s.replace(old,new)
 path.write_bytes((s.replace('\n','\r\n') if crlf else s).encode('latin1'))
def engine(root):
 root=Path(root)
 edit(root/'source/kz_split.h','    if(script==kz_split_script("WSTATUS")) return win[16]<MAX_LOCAL_PLAYER ? win[16] : -1;','    if(script==kz_split_script("WSTATUS") || script==kz_split_script("KZTALK")) return win[16]<MAX_LOCAL_PLAYER ? win[16] : -1;')
 edit(root/'source/kz_nav.h','KZ_GET_ARRANGE, KZ_GET_HEIGHT };','KZ_GET_ARRANGE, KZ_GET_HEIGHT, KZ_GET_SPLIT };')
 edit(root/'source/kz_nav.h','        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));','        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));\n        case KZ_GET_SPLIT: return kz_split_view(key&(MAX_LOCAL_PLAYER-1)) != NULL;')
 edit(root/'datadir/DEFINE.TXT','#define UI_HEIGHT                  20\n','#define UI_HEIGHT                  20\n#define UI_SPLIT                   21\n')
def runtime(root):
 path=Path(root)/'sfpipe/npc_runtime/KZTALK.SRC'
 old='''  self.x = panel.x
  self.y = 262.0
  if(n > 2)
    i = NumBefore(self)
    self.x = (wide*0.25)
    if(i&1)
      self.x = (wide*0.75)
    if(i < 2)
      self.y = 130.0
  if(n > 1)
    wide = wide*0.5
'''
 new='''  self.x = panel.x
  self.y = 262.0
  if(SystemGet(SYS_UINAV, UI_SPLIT, player))
    self.x = wide*0.5
    self.y = SystemGet(SYS_UINAV, UI_HEIGHT, player)-38.0
  else
    if(n > 2)
      i = NumBefore(self)
      self.x = (wide*0.25)
      if(i&1)
        self.x = (wide*0.75)
      if(i < 2)
        self.y = 130.0
    if(n > 1)
      wide = wide*0.5
'''
 edit(path,old,new)
if __name__=='__main__': {'engine':engine,'runtime':runtime}[sys.argv[1]](sys.argv[2])
