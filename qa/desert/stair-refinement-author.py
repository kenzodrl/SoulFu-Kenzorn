
"""Localized staircase author: preserve DESERT15 approved art outside 2 cut rectangles."""
import math,copy,json,random
import numpy as np
from sfpipe import srf
STAIRS=[dict(id='south',x0=14.,x1=26.,y0=-33.,y1=-7.,up=True,old_y0=-32.,old_y1=-9.),
        dict(id='north',x0=10.,x1=22.,y0=7.8,y1=33.,up=False,old_y0=13.,old_y1=31.)]
def patch(before,original):
    r=copy.deepcopy(before)
    verts=[tuple(map(int,v))for v in r.verts];uvs=[tuple(map(int,v))for v in r.uvs]
    faces=[[[tuple(map(int,k))for k in t]for t in slot]for slot in r.tris]
    # Separate quantized indices for actual height geometry and decorative skin.
    vm=[{},{}];um=[{},{}]
    for i,p in enumerate(verts[:len(original.verts)]):vm[0].setdefault(p,i)
    for i,p in enumerate(uvs[:len(original.uvs)]):um[0].setdefault(p,i)
    for i,p in enumerate(verts[len(original.verts):],len(original.verts)):vm[1].setdefault(p,i)
    for i,p in enumerate(uvs[len(original.uvs):],len(original.uvs)):um[1].setdefault(p,i)
    def vertex(p,vis):
      q=tuple(round(float(v)*256)for v in p)
      if q not in vm[vis]:vm[vis][q]=len(verts);verts.append(q)
      return vm[vis][q]
    def tex(p,vis):
      q=tuple(round(float(v)*256)for v in p)
      if q not in um[vis]:um[vis][q]=len(uvs);uvs.append(q)
      return um[vis][q]
    def tri(slot,p,uv=None):
      vis=int(slot>=13);q=[vertex(v,vis)for v in p]
      if len(set(q))<3:return
      pts=np.array([verts[k]for k in q],float)
      if not np.any(np.cross(pts[1]-pts[0],pts[2]-pts[0])):return
      if uv is None:uv=[(v[0]/10.,v[1]/10.)for v in p]
      faces[slot].append([(i,tex(u,vis))for i,u in zip(q,uv)])
    def quad(slot,p,uv=None):
      if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
      tri(slot,[p[i]for i in (0,1,2)],[uv[i]for i in (0,1,2)])
      tri(slot,[p[i]for i in (0,2,3)],[uv[i]for i in (0,2,3)])
    def polygon(slot,ps):
      for i in range(1,len(ps)-1):
        q=[ps[j]for j in (0,i,i+1)];tri(slot,[p[:3]for p in q],[p[3:]for p in q])
    def clip_plane(poly,axis,at,sign,inside=True):
      if not poly:return []
      def d(p):return sign*(p[axis]-at)
      def ok(p):return d(p)>=-1e-9 if inside else d(p)<=1e-9
      result=[]
      for a,b in zip(poly,poly[1:]+poly[:1]):
        ia,ib=ok(a),ok(b)
        if ia:result.append(a)
        if ia!=ib:
          da,db=d(a),d(b)
          if abs(da-db)>1e-10:result.append(a+(b-a)*(da/(da-db)))
      return result
    def subtract(poly,st):
      # Boundary faces coincident with cut rectangle are removed; outside
      # triangles remain unchanged unless a small portion crosses the cut.
      q=np.asarray(poly);lo=q[:,:2].min(axis=0);hi=q[:,:2].max(axis=0)
      if hi[0]<st['x0']-1e-9 or lo[0]>st['x1']+1e-9 or hi[1]<st['y0']-1e-9 or lo[1]>st['y1']+1e-9:return [poly]
      planes=[(0,st['x0'],1),(0,st['x1'],-1),(1,st['y0'],1),(1,st['y1'],-1)]
      remain=poly;out=[]
      for ax,at,sign in planes:
        if not remain:break
        ds=[sign*(p[ax]-at)for p in remain]
        if max(ds)<-1e-9:return out+[remain]
        if min(ds)>=-1e-9:continue
        ext=clip_plane(remain,ax,at,sign,False)
        if len(ext)>=3:out.append(ext)
        remain=clip_plane(remain,ax,at,sign,True)
      return out
    # Original generated vertical artwork prefix counts, excluding props.
    n15=n22=0
    for sl in (10,11):
      for t in original.tris[sl]:
        x,y,z=(original.verts[t[:,0]]/256.).mean(axis=0)
        if ((14-.1<=x<=26+.1 and -32-.1<=y<=-9+.1)or(10-.1<=x<=22+.1 and 13-.1<=y<=31+.1)):n22+=1
        else:n15+=1
    # Relocate only the authorized broken column; it is composed of sandstone
    # side layer 22 and cap layer 23. Move its complete original art together.
    shifted=0
    for sl in (22,23):
      begin=n22 if sl==22 else 0
      for i,t in enumerate(faces[sl]):
        if i<begin:continue
        pts=np.array([verts[v]for v,u in t],float)/256.
        if np.all((pts[:,0]>=8.4)&(pts[:,0]<=12.8)&(pts[:,1]>=7.3)&(pts[:,1]<=11.7)&(pts[:,2]>=13.8)&(pts[:,2]<=18.2)):
          faces[sl][i]=[(vertex((p[0],p[1]-4.8,p[2]),1),u)for p,(v,u)in zip(pts,t)];shifted+=1
    assert shifted>=20,shifted
    # Only authored physical terrain and its initial visible skin are cut.
    # All other art and native wall/door geometry stays byte-identical.
    prefix={7:len(faces[7]),8:len(faces[8]),9:len(faces[9]),10:len(faces[10]),
      13:len(faces[13]),14:len(faces[14]),15:n15,16:len(faces[16]),17:len(faces[17]),22:n22}
    counts={}
    for sl,n in prefix.items():
      prev=faces[sl];faces[sl]=[];changed=0
      for i,t in enumerate(prev[:n]):
        poly=[np.array([*(np.array(verts[v],float)/256),*(np.array(uvs[u],float)/256)])for v,u in t]
        ps=[poly]
        for st in STAIRS:
          ps=[piece for piece0 in ps for piece in subtract(piece0,st)]
        if len(ps)==1 and len(ps[0])==3 and all(np.array_equal(a,b)for a,b in zip(ps[0],poly)):faces[sl].append(t)
        else:
          changed+=1
          for piece in ps:polygon(sl,piece)
      faces[sl].extend(prev[n:]);counts[sl]=changed
    r.names[26]=b'DSSTEP\0\0';r.flags[26]=2
    def ink_quad(p):
      quad(20,p);quad(20,p[::-1])
    def side_tex(p):
      return [(v[1]/12.,v[2]/14.)for v in p]
    rng=random.Random(64311)
    for st in STAIRS:
      x0,x1,y0,y1,up=st['x0'],st['x1'],st['y0'],st['y1'],st['up']
      ys=np.linspace(y0,y1,15)
      for k,(ya,yb) in enumerate(zip(ys,ys[1:])):
        za=k+1 if up else 13-k;zp=k if up else 14-k
        front=ya;lo,hi=sorted((za,zp));p=[(x0,front,lo),(x1,front,lo),(x1,front,hi),(x0,front,hi)]
        quad(10,p if up else p[::-1])
        top=[(x0,ya,za),(x1,ya,za),(x1,yb,za),(x0,yb,za)]
        quad(9,top)
        # Dark mortar backing and 3 broad, individually dressed sandstone
        # blocks on each tread. Their visual seams stagger; the collision is flat.
        topbase=[(x,y,z+.012)for x,y,z in top];quad(20,topbase)
        # front riser masonry, backing very slightly towards the lower foot.
        ysft=-.018 if up else .018
        back=[(x,y+ysft,z)for x,y,z in p];quad(20,back if up else back[::-1])
        joints=[x0,x0+4+rng.uniform(-.55,.55),x0+8+rng.uniform(-.55,.55),x1]
        # Every tread uses original-style block proportion, with broad dark
        # seams and modest worn bevels. UV is one tile per block, no stretching.
        for j,(xl,xr) in enumerate(zip(joints,joints[1:])):
          gap=.065;xl+=gap if j else 0;xr-=gap if j<2 else 0
          fy=ya+.04;by=yb-.04;ch=.10+rng.random()*.07
          block=[(xl+ch,fy,za+.042),(xr-ch,fy,za+.042),(xr,fy+ch,za+.042),(xr,by-ch,za+.042),(xr-ch,by,za+.042),(xl+ch,by,za+.042),(xl,by-ch,za+.042),(xl,fy+ch,za+.042)]
          # winding counterclockwise, tessellate with per-block coordinates.
          for n in range(1,len(block)-1):
            bb=[block[i]for i in (0,n,n+1)];tri(26,bb,[((q[0]-xl)/(xr-xl),(q[1]-fy)/(by-fy))for q in bb])
          # Real block face: separate pronounced stone courses, dark gaps at
          # joins and compressed native-style risers (not a continuous UV sheet).
          ypos=front+(-.048 if up else .048);w=[(xl+.025,ypos,lo+.035),(xr-.025,ypos,lo+.035),(xr-.03,ypos,hi-.035),(xl+.03,ypos,hi-.035)]
          uv=[(0,0),(1,0),(1,1),(0,1)]
          quad(26,w if up else w[::-1],uv if up else uv[::-1])
        # Integration in the natural sandstone cliff: exact physical
        # lateral side follows the underside of staircase on either side and
        # blends into the adjacent upper shelf wherever it touches the plateau.
        cut=[ya]+[q for q in (-9.,13.)if ya<q<yb]+[yb]
        for aa,bb in zip(cut,cut[1:]):
          ext=14 if -9<(aa+bb)/2<13 else 0
          if abs(ext-za)<1e-8:continue
          zlo,zhi=sorted((ext,za))
          for x,sign in [(x0,-1),(x1,1)]:
            # Face the lower walkable side.
            normal=sign if za>ext else -sign
            side=[(x,aa,zlo),(x,bb,zlo),(x,bb,zhi),(x,aa,zhi)]
            if normal<0:side=side[::-1]
            quad(10,side)
            # Layered stones follow same palette and strata of shelf; no
            # tall perfectly smooth box, each course split in broad panels.
            off=normal*.035
            zcuts=sorted(set([zlo,zhi]+[float(z)for z in range(1,14)if zlo<z<zhi and z%2==0]))
            for z0,z1 in zip(zcuts,zcuts[1:]):
              q=[(x+off,aa,z0),(x+off,bb,z0),(x+off,bb,z1),(x+off,aa,z1)]
              if normal<0:q=q[::-1]
              quad(15,q,side_tex(q))
            # True ink line at the stair-side silhouette: real SoulFu-like
            # stair outline rather than a smooth solid wall.
            if za>ext:
              q=[(x+off,aa,za-.12),(x+off,bb,za-.12),(x+off,bb,za+.05),(x+off,aa,za+.05)]
              ink_quad(q)
        # A heavy dark line under each carved nosing (same color as native
        # outlines, slightly irregular through its 3 block spans).
        fy=front+(-.065 if up else .065)
        ink_quad([(x0,fy,hi-.085),(x1,fy,hi-.085),(x1,fy,hi+.035),(x0,fy,hi+.035)])
    r.verts=np.asarray(verts,int);r.uvs=np.asarray(uvs,int);r.tris=[np.asarray(t,int).reshape(-1,3,2)for t in faces]
    srf.check(r,'DESERT15');assert len(verts)<65535 and r.triangles()<58000
    return r,dict(stairs=STAIRS,changed_triangle_counts=counts,shifted_column_faces=shifted,old_triangles=before.triangles(),new_triangles=r.triangles(),old_vertices=len(before.verts),new_vertices=len(r.verts))

if __name__=='__main__':
 from pathlib import Path
 import sys
 original=srf.decode(Path(sys.argv[1]).read_bytes(),'gray');before=srf.decode(Path(sys.argv[2]).read_bytes(),'before');r,m=patch(before,original);Path(sys.argv[3]).write_bytes(srf.encode(r));print(json.dumps(m))
