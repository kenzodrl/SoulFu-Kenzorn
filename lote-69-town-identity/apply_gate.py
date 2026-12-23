"""Hide only the visual model of the legacy already-open doors in TOWN000.
Actual character, trigger, lock state, event and transition remain intact."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'datadir/CDOOR.SRC'
raw=p.read_bytes()
sep=b'\r\n' if b'\r\n' in raw else b'\n'
if b'\x00' in raw:sep=b'\x00'
old=b'  self.alpha = temp'+sep+b'  self.timer = 1'
new=sep.join([b'  // Town gatehouses carry their own physical arch; keep the door trigger.',b'  if((self.eqcol01>>6) == OPEN_DOOR && SystemGet(SYS_MAPROOM, MAPGEN.GetCurrentRoom(), MAP_ROOM_SRF) == "FILE:TOWN000.SRF")',b'    self.alpha = 0',b'  else',b'    self.alpha = temp',b'  self.timer = 1'])
assert raw.count(old)==1
p.write_bytes(raw.replace(old,new))
print('Town-only open door visual hidden; logic and locked doors untouched')
