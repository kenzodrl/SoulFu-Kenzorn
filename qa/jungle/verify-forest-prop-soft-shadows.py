"""Forest prop shadow A/B: preserve gameplay and native art except
shadow records. Use actual native actors and the same room/camera."""
from pathlib import Path
import sys,subprocess,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True);src=sdf.open_source(root/'datafile.sdf')
base='c7c098276880770257d31930d71bd3d0e8e48835'
names=['ELCRATE','ELBARREL','ELCLAY','ELURN','ELCHEST','ELCHSPC','ELCHBASE','ELCRATBK','ELBARBK','ELCLAYBK','ELURNBK','ELCHSTBK']
report=[]
for n in names:
 oldn='CHEST' if n=='ELCHBASE' else n
 old=ddd.decode(subprocess.check_output(['git','show',base+':datadir/'+oldn+'.DDD']),oldn);new=ddd.decode(src.read(n+'.DDD'),n);ddd.check(new,n,known=old)
 assert len(old.frames)==len(new.frames) and len(old.shapes)==len(new.shapes)
 assert old.shadow_textures[0]==1 and new.shadow_textures[0]==0
 for a,b in zip(old.shapes,new.shapes):
  for field in ('verts','binds','weights','uvs','bone_joints','bone_ids','joint_sizes'):assert np.array_equal(getattr(a,field),getattr(b,field)),(n,field)
  for x,y in zip(a.layers,b.layers):assert x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris)
 for a,b in zip(old.frames,new.frames):
  assert a.action==b.action and a.events==b.events and a.base==b.base and np.array_equal(a.offset,b.offset) and np.array_equal(a.fronts,b.fronts) and np.array_equal(a.joints,b.joints)
  assert (a.shadows[0][0]>0)==(b.shadows[0][0]>0)
  if b.shadows[0][0]:assert 0<b.shadows[0][0]<a.shadows[0][0]
  for k in range(1,4):assert a.shadows[k][0]==b.shadows[k][0]
 report.append(dict(name=n,frames=len(new.frames),source_alpha=old.frames[0].shadows[0][0],new_alpha=new.frames[0].shadows[0][0],mesh_and_motion_exact=True))
for n in ['CRATE','BARREL','CHEST','CHESTNRM','CHESTSPC','CHESTBK']:
 assert src.read(n+'.DDD')==subprocess.check_output(['git','show',base+':datadir/'+n+'.DDD'])
for n in ['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert src.read(n+'.SRF')==subprocess.check_output(['git','show',base+':datadir/'+n+'.SRF'])
oldscript=subprocess.check_output(['git','show',base+':datadir/CCHEST.SRC']).decode('latin-1').replace('\r\n','\n')
actual=Path('datadir/CCHEST.SRC').read_text(encoding='latin-1')
assert actual==oldscript.replace('ModelAssign(self+MODEL_BASE_FILE, "FILE:CHEST.RDY")','ModelAssign(self+MODEL_BASE_FILE, "FILE:CHEST.RDY")\n  if(forest)\n    ModelAssign(self+MODEL_BASE_FILE, "FILE:ELCHBASE.RDY")')
first=room_preview.orders(src,'JUNGBOS1.SRF',out/'room',{},ticks=0)[0]
modes=[('before',0),('after',1),('off',2)]
orders=[first,f'propshadowstage {out}/native-prop-actors.txt','eye 1 -23 22 0 0 1.0']
for name,m in modes:orders += [f'propshadowmode {m}',f'view {out}/grid-{name}']
native.run(root/'sfpreview',src.path,orders,(1024,768),timeout=900)
# Existing arena prop on native terrain, unchanged camera/pose.
orders=[first,'eye -4 -15 10 -10 -21.25 .8']
for name,m in modes:orders += [f'propshadowmode {m}',f'view {out}/arena-urn-{name}']
native.run(root/'sfpreview',src.path,orders,(800,600),timeout=900)
def pic(n):return native.picture(out/n).convert('RGB')
for scene in ('grid','arena-urn'):
 pics=[pic(scene+'-'+name)for name,m in modes];arr=[np.asarray(x,np.int16)for x in pics]
 for im,(name,m)in zip(pics,modes):im.save(out/f'{scene}-{name}.png')
 # A/B/off need actual raster differences; after still casts a real shadow.
 old_delta=np.abs(arr[0]-arr[2]).mean(2);new_delta=np.abs(arr[1]-arr[2]).mean(2)
 assert (old_delta>3).sum()>20 and (new_delta>3).sum()>10,(scene,int((old_delta>3).sum()),int((new_delta>3).sum()))
 report.append(dict(scene=scene,old_shadow_pixels=int((old_delta>3).sum()),new_shadow_pixels=int((new_delta>3).sum()),old_darkening=float(old_delta.sum()),new_darkening=float(new_delta.sum())))
 assert new_delta.sum()<old_delta.sum()
 thumbs=[]
 for im in pics:
  im.thumbnail((640,480));thumbs.append(im)
 sheet=Image.new('RGB',(thumbs[0].width*3,thumbs[0].height+35),(36,40,43));draw=ImageDraw.Draw(sheet)
 for i,(im,label) in enumerate(zip(thumbs,['ANTES - sombra quadrada','DEPOIS - sombra circular suave','SEM SOMBRA (diagnostico)'])):
  sheet.paste(im,(i*im.width,35));draw.text((i*im.width+10,10),label,fill='white')
 sheet.save(out/f'{scene}-comparison.png')
(out/'native-forest-shadow-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
