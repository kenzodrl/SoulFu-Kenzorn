"""Geometry and real map object checks for the consolidated experimental town."""
import math,sys
from collections import Counter
import numpy as np
from scipy.ndimage import label,distance_transform_edt
from sfpipe import sdf,srf,roomworld,assembly
archive=sdf.open_source(sys.argv[1])
room=srf.decode(archive.read('TOWN000.SRF'),'TOWN000.SRF')
objects=[t for g in room.groups for t in g]
counts=Counter(t.name for t in objects)
for name,count in {'PSHOP.RUN':6,'CCRATE.RUN':6,'CBARREL.RUN':4,'CCHEST.RUN':1,'CNKMANL.RUN':1,'CNKMANC.RUN':1,'KZINTABL.DDD':2,'CROWBOAT.RUN':1}.items():
    assert counts[name]==count,(name,counts[name],count)
residents={'CNKSMTH.RUN':(-35.57,-23.40),'CNKMARK.RUN':(-15,-43),'CNKFARM.RUN':(58,15),'CNKGRDN.RUN':(53,55),'CNKGRDS.RUN':(52,-32),'CNKELF.RUN':(-46,21),'CNKELDR.RUN':(13,7),'CNKTRAV.RUN':(0,39),'CNKARMOR.RUN':(36,-32)}
for name,(x,y) in residents.items():
    matches=[o for o in objects if o.name==name]
    assert len(matches)==1 and tuple(matches[0].place[:2])==(round(x*256),round(y*256)),(name,matches)
print('PASS 9 anchored residents, 4 merchants, 2 recruitment points, original crates/barrels/chest, mannequins and boat')
parts,missing=roomworld.assemble(archive,room,'TOWN000.SRF')
assert not missing,missing
grid=roomworld.heightmap(room,parts)
assert room.water['type']==0 and abs(room.water['level']+.980392)<.01
assert float(grid[round(66*4)+512,round(-48*4)+512])/409.6 < -5.8
walk=(grid!=32767)&(grid>=-410)&(grid<=820)
clear=distance_transform_edt(walk)/4
cc,num=label(walk&(clear>=1.5))
l=cc[416,472]
assert l and cc[512,512]==l and clear[512,512]>5
assert abs(float(grid[512,512])/409.6)<.15
for x,y in [(-7,42.35),(5.1,43),(-19.1,43),(-21,56.5),(7,56.5)]:
    row,col=round(y*4)+512,round(x*4)+512
    assert .8<=float(grid[row,col])/409.6<=1.1 and cc[row,col]==l,(x,y)
for y,z in [(38.75,.30),(39.85,.60),(41.2,.90)]:
    assert abs(float(grid[round(y*4)+512,round(-7*4)+512])/409.6-z)<.16
print('PASS native deep lake, dry open respawn plaza and connected walkable tavern deck/stairs')
door_spots={0:(-8,-47,.24),1:(-52.05,-16,.37),2:(30,-32.5,.24),3:(-48,15,2.15),14:(5.1,38,0),15:(-19.1,38,0)}
for kind,(x,y,z) in door_spots.items():
    marker=[o for o in objects if o.name=='PSHOP.RUN' and o.detail&15==kind]
    assert len(marker)==1 and marker[0].place==tuple(round(v*256) for v in (x,y,z)),(kind,marker)
    row,col=round(y*4)+512,round(x*4)+512
    assert abs(float(grid[row,col])/409.6-z)<.2,(kind,x,y,z,grid[row,col])
for kind,merchant in ((0,'CNKMARK.RUN'),(1,'CNKSMTH.RUN'),(2,'CNKARMOR.RUN'),(3,'CNKELF.RUN')):
    x,y,_=door_spots[kind];u,v=residents[merchant]
    assert math.hypot(x-u,y-v)>3.5
assert 'KZBOOKPR.DDD' in archive
print('PASS four real front-door triggers, two front-facing inn signs, distinct merchant posts and book prop')

# The 320 stone arch surface triangles now face the public side of each
# facade and down into the traversable vault rather than inside the solid.
p=room.verts[room.tris[25][:,:,0]].astype(float)/256
normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
verified=set()
for gate in (3,7):
    a,c=[room.verts[j,:2].astype(float)/256 for j in [gate-1,gate]]
    t=(c-a)/np.linalg.norm(c-a); o=np.array([t[1],-t[0]]); center=(a+c)/2
    half=min(7.2,np.linalg.norm(c-a)/2-.8)
    px=(p[:,:,:2]-center)@t; py=(p[:,:,:2]-center)@o;pz=p[:,:,2]
    base=(abs(px)<half+.01).all(1)&(pz.min(1)>8)
    for y in (-4.6,4.6,-4.88,4.88):
        ids=np.where((abs(py-y)<.01).all(1)&base)[0]
        assert len(ids)==32 and np.all((normal[ids,:2]@o)*y>0),(gate,y,len(ids))
        verified.update(ids)
    ids=np.where((abs(abs(py)-4.6)<.01).all(1)&(np.ptp(py,axis=1)>9)&base&(pz.max(1)<14.2))[0]
    assert len(ids)==32 and (normal[ids,2]<0).all(),(gate,len(ids))
    verified.update(ids)
assert len(verified)==320 and room.flags[25]&srf.FLAGS['NOHEIGHT']
print('PASS outward-facing textured arch facades and downward-facing vaults on both gates; unchanged collision slot')

# Clean forge patio and the connected approach.
for x,y,z in [(-52.05,-16,.32),(-40,-16,.32),(-36,-19,.32),(-45,-13.25,.21)]:
    row,col=round(y*4)+512,round(x*4)+512
    assert abs(float(grid[row,col])/409.6-z)<.23,(x,y,z,grid[row,col])
for ob in objects:
    if ob.name=='PFLUFF.RUN':
        x,y,z=np.array(ob.place)/256
        row,col=round(y*4)+512,round(x*4)+512
        assert abs(z-float(grid[row,col])/409.6-1.40)<.5,(ob.place,grid[row,col])
assert all(n in archive for n in ('KZSMBONE.DDD','KZRDBONE.DDD','KZBOOKPR.DDD'))
print('PASS clean forge approach, grounded flowers and dedicated stationary native rigs')
