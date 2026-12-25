"""Preview-only native region screenshots, no production edits, no audio output."""
from pathlib import Path
import sys,json,math
import numpy as np
from sfpipe import sdf,srf,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
regions=[
 ('02-Cellar',1,1,['CELLR003','CELLR007']),
 ('03-Sewers',2,2,['SEWER004','SEWER010']),
 ('04-Forest',11,3,['JUNGLE00','JUNGLE01']),
 ('05-Caves',3,4,['CAVES003','CAVES008']),
 ('09-Upper-Dungeon',4,5,['UPPER004','UPPER010']),
 ('10-Lower-Dungeon',5,6,['LOWER004','LOWER008']),
 ('11-Dwarven-Mines',6,7,['MINES003','MINES009']),
 ('12-Abyss',7,8,['ABYSS004','ABYSS010']),
]
reports=[]
for label,area,level,rooms in regions:
 for stem in rooms:
  r=srf.decode(src.read(stem+'.SRF'),stem)
  v=r.verts/256.0; water=r.water['level']
  # Prefer authored floor waypoints and nearby actors to center a typical play view.
  way=r.waypoints/256.0
  actors=[np.array(o.place)/256.0 for g in r.groups for o in g if o.kind=='character' and o.name.startswith(('CRANDOM','CJP','CRAT','CSNAKE'))]
  bounds=v[[i for i,f in r.walls],:2];mid=np.median(bounds,axis=0)
  center=np.median(np.array(actors),axis=0)[:2] if actors else mid
  # Compute authored top ground at candidate points. Reject submerged and roof-level steps.
  triangles=np.concatenate([v[r.tris[i][:,:,0]] for i in range(30) if r.blocks(i) and len(r.tris[i])],axis=0)
  def floor(xy):
   a,b,c=triangles[:,0,:],triangles[:,1,:],triangles[:,2,:]
   ab=b-a;ac=c-a;ap=xy-a[:,:2]
   det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
   nz=np.abs(det)>1e-8
   uu=np.divide(ap[:,0]*ac[:,1]-ap[:,1]*ac[:,0],det,out=np.zeros_like(det),where=nz)
   vv=np.divide(ab[:,0]*ap[:,1]-ab[:,1]*ap[:,0],det,out=np.zeros_like(det),where=nz)
   mask=nz&(uu>=-1e-6)&(vv>=-1e-6)&(uu+vv<=1+1e-6)
   if not np.any(mask):return -100.0
   return float(np.max((a[:,2]+uu*ab[:,2]+vv*ac[:,2])[mask]))
  candidates=[p for p in way if floor(p)>max(water+.2,-20)]
  if not candidates:candidates=[p for p in way if floor(p)>-20]
  if not candidates:candidates=[mid]
  score=lambda p:float(np.linalg.norm(p-center))+.15*abs(floor(p))
  p=min(candidates,key=score);x,y=map(float,p);z=floor(p)
  # Native room receives its original area/level, all authored doors in editor view.
  # Actor is a native CPLAYER with native geometry and pose; room enemies are normal spawn objects.
  prefix=out/f'{label}-{stem}'
  flags=4 if area==11 else 0
  cmds=[f'room {stem} WALLSET0 0 0 17 {flags} {area} {level} all',f'mobplacementhero {x:.3f} {y:.3f} 0','tick 3',f'eye {x-18:.3f} {y-26:.3f} {z+24:.3f} {x:.3f} {y+2:.3f} {z+1.0:.3f}',f'view {prefix}']
  native.run(root/'sfpreview',src.path,cmds,(1000,750),timeout=180)
  native.picture(prefix).convert('RGB').save(str(prefix)+'.png')
  reports.append(dict(region=label,room=stem,room_label=r.label,area=area,level=level,hero=[x,y,z],camera=cmds[-2],triangles=r.triangles()))
  print(reports[-1],flush=True)
(out/'native-catalog.json').write_text(json.dumps(reports,indent=2))
