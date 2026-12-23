from sfpipe import sdf,srf,roomworld
import numpy as np,sys,math
a=sdf.open_source(sys.argv[1]);r=srf.decode(a.read('TOWN000.SRF'),'TOWN000.SRF')
assert r.texture(9)=='MPHSMD00' and r.blocks(9)
assert len(r.tris[9])==60, len(r.tris[9]) # six intact doors, ten faces each
pieces,missing=roomworld.assemble(a,r,'TOWN000.SRF');assert not missing
grid=roomworld.heightmap(r,pieces)
for x,y,w,d,ang in [(-58,-37,29,22,0),(-8,-61,32,23,0),(38,-51,27,23,0),(-63,15,27,25,90),(-7,59,25,20,180),(58,9,23,19,-90)]:
 a0=math.radians(ang);v=d/2-.42
 X=x+v*math.sin(a0);Y=y+v*math.cos(a0)
 hx=round(X*4)+512;hy=round(Y*4)+512
 # Roof is non-colliding; this top is on the solid black doorway plug.
 z=int(grid[hy,hx]);assert z>3*409.6 and z!=32767,(X,Y,z)
 print('PASS closed black doorway',round(X,2),round(Y,2),'height',round(z/409.6,2))
