"""Fix legacy skybox edge sampling without touching other materials."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'source/display.c'
raw=p.read_bytes()
newline=b'\r\n' if b'\r\n' in raw else b'\n'
s=raw.decode('latin1').replace('\r\n','\n')
start=s.index('if(strncmp(filename, "SKYBOX",6) == 0) {')
end=s.index('    } else {',start)
block=s[start:end]
assert block.count('GL_CLAMP);')==2
# GL_CLAMP_TO_EDGE is part of core OpenGL 1.2, supported by the SDL renderer.
new=block.replace('GL_CLAMP);','0x812F /* GL_CLAMP_TO_EDGE */);')
s=s[:start]+new+s[end:]
assert s.count('char skbx[6];')==1
s=s.replace('char skbx[6];','char skbx[7];')
assert s.count('&skbx,&numsky,&numtex')==1
s=s.replace('&skbx,&numsky,&numtex','skbx,&numsky,&numtex')
p.write_bytes(s.encode('latin1').replace(b'\n',newline))
