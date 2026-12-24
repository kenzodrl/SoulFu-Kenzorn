"""Check script references against the packaged audio. Optional offline full decode."""
from pathlib import Path
from collections import Counter
import sys,re,subprocess,hashlib
root=Path(sys.argv[1])
src='\n'.join(re.sub(r'//[^\n]*','',p.read_text(encoding='latin1')) for p in root.glob('*.SRC'))
clips=sorted(root.glob('*.OGG'))
music=sorted(root.glob('*.MUS'))
assert clips and music
for ext,assets in (('RAW',clips),('MUS',music)):
    refs=Counter(re.findall(r'FILE:([^"\s]+)\.'+ext+r'\b',src))
    missing=set(refs)-{p.stem for p in assets}
    print(ext,len(assets),'assets,',len(refs),'literal names,',sum(refs.values()),'uses, missing',sorted(missing))
    assert not missing
    assert all(p.stat().st_size for p in assets)
for p in clips: assert p.read_bytes().startswith(b'OggS'),p
hashes=Counter(hashlib.sha256(p.read_bytes()).digest() for p in clips)
print(len(clips)-len(hashes),'byte-identical extra clips')
if '--decode' in sys.argv:
    silent=[]
    for p in clips:
        data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(p),'-map','0:a:0','-f','s16le','-'])
        assert data,p
        if not any(data): silent.append(p.name)
    print('Decoded',len(clips),'clips, all-zero PCM:',silent)
