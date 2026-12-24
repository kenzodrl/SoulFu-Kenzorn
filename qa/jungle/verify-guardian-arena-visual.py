"""Native-only visual inspection of exact Ancient Root Guardian in approved arena."""
from pathlib import Path
import sys,json,hashlib,subprocess
from sfpipe import native,sdf,ddd,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
# Exact approved room geometry and all original records, not a new map branch.
old='6d0e01a877ed1e28a1d398634fa516019834af42'
for stem in ['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 p='datadir/'+stem+'.SRF';assert src.read(stem+'.SRF')==subprocess.check_output(['git','show',old+':'+p]),stem
for file,expected in [('JROOTBOS.DDD','429e9f7a0f5a7d10ab259db9553dbde7922f5f74'),('JROOTCOL.PCX','e05b6ce9c1db465c6f779105ccd1bf10eeb1716b')]:
 data=src.read(file);assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected,(file,'not exact approved boss art')
m=ddd.decode(src.read('JROOTBOS.DDD'),'JROOTBOS');ddd.check(m,'JROOTBOS');shape=m.shapes[0]
print('approved exact DDD',len(shape.verts),shape.triangles,m.unit,shape.verts.min(0)*m.unit,shape.verts.max(0)*m.unit)
stem='JUNGBOS1';first=room_preview.orders(src,stem+'.SRF',out/'room',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'state {out}/room-before.state',f'guardianvisual 0 5 -8 -7 16384 {out}/guardian-placement.txt',f'state {out}/guardian-visual.state',
  'eye 0 -30 25 0 1 5',f'view {out}/guardian-gameplay',
  'eye -19 -24 17 0 3 6',f'view {out}/guardian-close',
  'eye 0 -80 77 0 0 2',f'view {out}/guardian-overview',
  'eye 14 -20 20 0 4 6',f'view {out}/guardian-side-context','guardianface 49152','eye 0 -30 25 0 1 5',f'view {out}/guardian-opposite-facing-check'],(1024,768))
for path in out.glob('*.raw'):
 im=native.picture(path.with_suffix('')).convert('RGB');im.save(path.with_suffix('.png'))
state=(out/'guardian-visual.state').read_text();before=(out/'room-before.state').read_text()
assert any(x.startswith('character CPLAYER ') for x in state.splitlines()) and any(x.startswith('character CCRATE at 0.0000 5.0000') for x in state.splitlines())
assert not any(x.startswith('character CELCHEST ') and 'subtype 192' in x for x in state.splitlines())
assert before.splitlines()[0]==state.splitlines()[0],'heightmap/collision changed'
print((out/'guardian-placement.txt').read_text());print('PASS approved room bytes, exact boss model/texture; no permanent actor placement or reward gating modifications')
(out/'native-guardian-arena.json').write_text(json.dumps(dict(room=stem,room_sha256=hashlib.sha256(src.read(stem+'.SRF')).hexdigest(),guardian_sha256=hashlib.sha256(src.read('JROOTBOS.DDD')).hexdigest(),texture_sha256=hashlib.sha256(src.read('JROOTCOL.PCX')).hexdigest(),mesh_bounds=[(shape.verts.min(0)*m.unit).tolist(),(shape.verts.max(0)*m.unit).tolist()],visual_only=True),indent=2))
