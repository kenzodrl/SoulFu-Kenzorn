
"""Replace only approved DESERT15 visual wall, gate and rock meshes; approved stairs and all collision remain."""
import copy,math,json,random,collections
import numpy as np
from sfpipe import srf
from jungle_room_domain import contains
def refine(before,style,marks,cfg,original):
    r=copy.deepcopy(before);B=StyleMesh(r)
    removed={}
    for sl in range(32):
      keys=collections.Counter(tuple(tuple(map(int,v))for v in t)for a,b in [('wall_start','gate_start'),('gate_start','rock_start'),('rock_start','rock_end')]for t in style.tris[sl][marks[a][sl]:marks[b][sl]])
      if not keys:continue
      keep=[];n=0
      for t in B.t[sl]:
        k=tuple(t)
        if keys[k]>0:keys[k]-=1;n+=1
        else:keep.append(t)
      assert not any(keys.values()),(sl,keys)
      B.t[sl]=keep;removed[sl]=n
    r.names[21]=b'DSCLIF\0\0';r.flags[21]=2
    r.names[24]=b'DSRCK2\0\0';r.flags[24]=2
    r.names[27]=b'DSRCK3\0\0';r.flags[27]=2
    # The visual data is fully isolated from the native physical vertices.
    # StyleMesh copies all indices, uses a new map for new art.
    poly=[tuple(p)for p in cfg['poly']]
    ring=[np.array(before.verts[v],float)/256 for v,f in before.walls];flags=[f&15 for v,f in before.walls]
    N=len(ring);rng=random.Random(19271)
    # Construct discrete irregular cliff masses, not one smooth undulating
    # curtain. Shared profiles meet precisely, different geology at bends.
    anchors=[rng.uniform(15,28)for _ in range((N+2)//3+1)]
    profiles=[];arcs=[0.]
    for i,p in enumerate(ring):
      d0=p[:2]-ring[i-1][:2];d1=ring[(i+1)%N][:2]-p[:2]
      out=np.array([d0[1],-d0[0]])/np.linalg.norm(d0)+np.array([d1[1],-d1[0]])/np.linalg.norm(d1);out/=np.linalg.norm(out)
      grp=i//3;alpha=(i%3)/3.
      h=anchors[grp]*(1-alpha)+anchors[grp+1]*alpha+rng.uniform(-2.7,2.7)
      ztop=max(p[2]+10.5,min(30.5,h+p[2]*.22))
      if flags[i]==5 or flags[(i+1)%N]==5:ztop=max(ztop,18.0)
      # stepped angular sediment tiers. Different widths/offsets per strata
      # produce projecting shoulders and inset fissures at each mass.
      offsets=[-.72,.85+rng.uniform(-.8,.85),.3+rng.uniform(-.7,1.2),2.3+rng.uniform(-.4,1.1),1.5+rng.uniform(-.6,.8),3.8+rng.uniform(-1,1.2)]
      frac=[0.,.19+rng.uniform(-.03,.04),.39+rng.uniform(-.04,.05),.58+rng.uniform(-.04,.04),.78+rng.uniform(-.04,.05),1.]
      zs=[p[2]-.75]+[p[2]+(ztop-p[2])*v for v in frac[1:]]
      inn=[tuple(p[:2]+out*o)+(float(z),)for o,z in zip(offsets,zs)]
      # Broken thick cap ridge with a second ridge and low outside buttress.
      ridge=tuple(p[:2]+out*(6.1+rng.uniform(-1.1,1.5)))+(ztop+rng.uniform(-2.0,1.8),)
      far=tuple(p[:2]+out*(9.2+rng.uniform(-1.0,1.1)))+(ztop-rng.uniform(2.,5.5),)
      profiles.append((inn,ridge,far,out))
      if i:arcs.append(arcs[-1]+math.dist(ring[i-1][:2],p[:2]))
    def face(slot,p,uv=None,normal=None):
      if normal is not None and np.dot(np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0]),normal)<0:
        p=p[::-1];uv=None if uv is None else uv[::-1]
      B.quad(slot,p,uv)
    def ink(a,b,d=(0,0,.13)):
      a=np.asarray(a,float);b=np.asarray(b,float);d=np.asarray(d,float)
      q=[tuple(a),tuple(b),tuple(b+d),tuple(a+d)]
      B.quad(20,q);B.quad(20,q[::-1])
    def side_uv(p,span=18,scale=14,offset=0):
      a=np.asarray(p);d=np.ptp(a[:,:2],axis=0);ax=int(d[1]>d[0])
      return [(v[ax]/span+offset,v[2]/scale)for v in p]
    def cap_uv(p,scale=13):return[(v[0]/scale,v[1]/scale)for v in p]
    wall_count=0
    for i in range(N):
      j=(i-1)%N
      if flags[i]==5:continue
      a,ar,af,oa=profiles[j];b,br,bf,ob=profiles[i];A=arcs[j];L=math.dist(ring[j][:2],ring[i][:2])
      inward=-np.asarray(oa+ob)
      for k in range(5):
        q=[a[k],b[k],b[k+1],a[k+1]]
        uv=[(A/19.,q[0][2]/15.),((A+L)/19.,q[1][2]/15.),((A+L)/19.,q[2][2]/15.),(A/19.,q[3][2]/15.)]
        slot=24 if ((i//3+k)%7==0 or (i//4+k)%11==5) else 21
        face(slot,q,uv,(*inward,0.))
      # Broad fractured cap, varied top and depth instead of repeating
      # narrow flat ribbon.
      q=[a[-1],b[-1],br,ar];face(27,q,cap_uv(q),(0,0,1))
      q=[ar,br,bf,af];face(27,q,cap_uv(q),(0,0,1))
      q=[af,bf,(bf[0],bf[1],ring[i][2]-3),(af[0],af[1],ring[j][2]-3)]
      face(24,q,side_uv(q,23,18),(*(oa+ob),0.))
      # Ink only crest lines (not every tessellated surface diagonal).
      ink(a[-1],b[-1],(0,0,.16))
      if i%3==0:ink(ar,br,(0,0,.12))
      wall_count+=1
    # True black aperture fitted to a fully three-dimensional irregular
    # sandstone fissure. Door object itself still exists at native center.
    gates=[]
    for i in range(N):
      if flags[i]!=5:continue
      j=(i-1)%N;P,Q=ring[j],ring[i];u=Q[:2]-P[:2];L=np.linalg.norm(u);u/=L;n=np.array([-u[1],u[0]]);m=(P[:2]+Q[:2])*.5
      a,ar,af,oa=profiles[j];b,br,bf,ob=profiles[i]
      def W(x,y,z):return tuple(m+u*x+n*y)+(float(z),)
      # Native opening keeps 12.0+ feet of width, a shoulder and a rugged crown.
      ap=[(-6.05,-.10),(6.05,-.10),(6.05,5.9),(4.55,7.65),(.8,8.75),(-3.8,8.35),(-5.9,6.05)]
      front=[W(x,.45,z)for x,z in ap];back=[W(x,-1.65,z)for x,z in ap]
      ctr=W(0,-1.65,3.8)
      for k in range(7):
        tri=[ctr,back[k],back[(k+1)%7]];B.tri(20,tri);B.tri(20,tri[::-1])
      # Outer contour begins on the actual shared cliff profiles, extends to
      # an irregular multi-piece rock crown. No void above or beside arch.
      outer=[a[0],b[0],b[2],b[-1],W(.45,-.1,max(a[-1][2],b[-1][2])+1.8),a[-1],a[2]]
      outer_back=[tuple(np.asarray(v)+np.array([-n[0]*5.0,-n[1]*5.0,-.18]))for v in outer]
      rear=[W(x,-4.8,z)for x,z in ap]
      for k in range(1,7):
        h=(k+1)%7
        # Front faceted jamb/crown. One offset shoulder on crown distinguishes
        # each gate from same stock masonry silhouette.
        q=[front[k],front[h],outer[h],outer[k]]
        face(21 if k in (1,3,5) else 24,q,side_uv(q,14,13,(i%7)*.11),(*n,0.))
        # Deep inward tunnel returns; front-to-back connects exact black edges.
        q=[front[k],front[h],back[h],back[k]]
        B.quad(24,q,side_uv(q,11,12));B.quad(24,q[::-1],side_uv(q[::-1],11,12))
        # Exterior face and cap between actual adjoining canyon walls.
        q=[rear[k],rear[h],outer_back[h],outer_back[k]]
        face(21,q,side_uv(q,17,14),(-n[0],-n[1],0.))
        q=[outer[k],outer[h],outer_back[h],outer_back[k]]
        B.quad(27,q,cap_uv(q));B.quad(27,q[::-1],cap_uv(q[::-1]))
        # Deliberately black edge within exact aperture, not an extra border slab.
        a0=np.asarray(front[k]);b0=np.asarray(front[h]);d=np.asarray(W(0,.45,4.0))-(a0+b0)/2.;d/=max(np.linalg.norm(d),.1)
        ink(a0,b0,d*.12)
      # Every endpoint profile is connected for all 5 strata at both sides,
      # filling the irregular wedges behind the jambs.
      for side,prof,outward in [(-1,a,oa),(1,b,ob)]:
        for k in range(5):
          q=[prof[k],prof[k+1],tuple(np.asarray(prof[k+1])+[-n[0]*5,-n[1]*5,-.18]),tuple(np.asarray(prof[k])+[-n[0]*5,-n[1]*5,-.18])]
          B.quad(21,q,side_uv(q));B.quad(21,q[::-1],side_uv(q[::-1]))
      gates.append(dict(wall=i,center=list(m),span=float(L),opening_width=12.1,opening_height=8.75))
    # Actual terrain heights under every rock foot. Same original collision,
    # but a rock base is fitted at each vertex so nothing floats on a slope.
    gt=np.array([original.verts[t[:,0]]/256. for sl in (7,8,9)for t in original.tris[sl]if np.cross(original.verts[t[1,0]]-original.verts[t[0,0]],original.verts[t[2,0]]-original.verts[t[0,0]])[2]>0])
    ga=gt[:,0];gu=gt[:,1,:2]-ga[:,:2];gv=gt[:,2,:2]-ga[:,:2];det=gu[:,0]*gv[:,1]-gu[:,1]*gv[:,0]
    def hgt(x,y):
      p=np.array([x,y])-ga[:,:2]
      with np.errstate(divide='ignore',invalid='ignore'):
        a=(p[:,0]*gv[:,1]-p[:,1]*gv[:,0])/det;b=(gu[:,0]*p[:,1]-gu[:,1]*p[:,0])/det
      good=(a>=-1e-6)&(b>=-1e-6)&(a+b<=1.000001)
      return float(np.max(ga[good,2]+a[good]*(gt[good,1,2]-ga[good,2])+b[good]*(gt[good,2,2]-ga[good,2])))if np.any(good)else None
    # Four distinct rock profiles: low split slab, tilted monolith,
    # broad rectangular mesa, and compound faulted block. Each is a
    # deliberately irregular set of angular vertices (no rotational barrel).
    shapes=[
      [(-.98,-.44),(-.54,-.94),(.51,-.84),(1.,-.19),(.62,.72),(-.47,1.)],
      [(-.9,-.65),(.48,-.92),(1.,-.28),(.67,.76),(-.54,.87),(-1.,.1)],
      [(-1,-.55),(-.68,-.92),(.67,-.78),(1,.38),(.3,.98),(-.73,.6),(-1,.12)],
      [(-.86,-.78),(.32,-.99),(1,-.48),(.86,.55),(.06,1.),(-.7,.68),(-1,-.08)]
    ]
    specs=[(-34,-23,5.2,4.0,7.8,2),(-25,-29,4.5,3.7,6.5,0),(-35,2,3.5,3.0,5.8,1),(-24,28,3.6,3.0,6.1,3),(40,19,3.4,2.8,6.8,1),(32,-27,4.7,3.7,5.5,0),(36,4,3.2,3.1,5.9,2),(-6,-31,3.3,2.8,4.7,3)]
    rock_info=[]
    for k,(x,y,rx,ry,h,typ)in enumerate(specs):
      cx,cy=x,y;z=hgt(x,y);assert z is not None
      rot=rng.uniform(-.72,.72);cs,sn=math.cos(rot),math.sin(rot);shape=shapes[typ]
      def xy(px,py):
        xx=cx+px*rx*cs-py*ry*sn;yy=cy+px*rx*sn+py*ry*cs;return xx,yy
      def layer(scale,shiftx,shifty,level,rough):
        ans=[]
        for w,(a,b)in enumerate(shape):
          p=xy(a*scale+shiftx,b*scale+shifty)
          zz=z+h*level+rough*h*(rng.random()-.5)
          ans.append((*p,zz))
        return ans
      base=[]
      for a,b in shape:
        xx,yy=xy(a*.95,b*.95);assert contains((xx,yy),poly)
        g=hgt(xx,yy);base.append((xx,yy,(z if g is None else g)-.2))
      if typ==0: # natural low split slab, very broad and lopsided
        mid=layer(1.0,.02,0,.28,.16);top=layer(.82,.13,-.08,.57,.30);ridge=layer(.57,.10,.03,.68,.34)
      elif typ==1: # angled fractured upright; high uneven spine
        mid=layer(.82,.13,.02,.43,.23);top=layer(.55,.29,.04,.91,.34);ridge=layer(.24,.30,-.10,1.,.27)
      elif typ==2: # broad high mesa with projecting broken ledge
        mid=layer(1.0,-.05,.05,.39,.16);top=layer(.93,.09,.06,.74,.16);ridge=layer(.73,-.1,.09,.91,.31)
      else: # faulted stack, asymmetric top with clear shelf
        mid=layer(1.02,.03,0,.31,.22);top=layer(.66,-.21,.12,.63,.22);ridge=layer(.46,-.30,.03,.91,.32)
      n=len(base)
      for li,(lower,higher)in enumerate([(base,mid),(mid,top),(top,ridge)]):
        for j in range(n):
          jj=(j+1)%n;q=[lower[j],lower[jj],higher[jj],higher[j]]
          slot=21 if typ in (1,2)and li!=1 else 24
          direction=np.asarray(q).mean(axis=0)-np.array([x,y,z]);direction[2]=0
          face(slot,q,side_uv(q,11+typ*3,9+typ*2,k*.19),direction)
          # Distinct selected hard fracture sides, no grid of parasitic lines.
          if li==2 and (j==k%n or j==(k+2)%n):ink(higher[j],higher[jj],(0,0,.10))
      center=(x+(ridge[0][0]-x)*.15,y+(ridge[1][1]-y)*.15,max(p[2]for p in ridge)+.15)
      for j in range(n):
        q=[ridge[j],ridge[(j+1)%n],center]
        if np.cross(np.array(q[1])-q[0],np.array(q[2])-q[0])[2]<0:q=q[::-1]
        B.tri(27,q,cap_uv(q,10.+typ*2))
        ink(ridge[j],ridge[(j+1)%n],(0,0,.10))
      rock_info.append(dict(family=['split-slab','tilted-monolith','fractured-mesa','faulted-stack'][typ],x=x,y=y,base=z,height=h))
    # No other texture or geometry changed; in particular all native floor,
    # 14-riser stair blocks, sidewalls, outlines, props and routes remain.
    r=B.finish();srf.check(r,'DESERT15');assert r.triangles()<58000 and len(r.verts)<65535
    return r,dict(removed=removed,wall_spans=wall_count,gates=gates,rock_families=rock_info,triangles=r.triangles(),vertices=len(r.verts))

if __name__=='__main__':
 from pathlib import Path
 import sys,importlib.util
 sys.path.insert(0,str(Path('qa/town').resolve()))
 sp=importlib.util.spec_from_file_location('canyon',Path(__file__).with_name('canyon-style-author.py'));mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);StyleMesh=mod.StyleMesh
 before,style,gray=[srf.decode(Path(x).read_bytes(),x)for x in sys.argv[1:4]]
 m=json.loads(Path(__file__).with_name('rock-refinement-manifest.json').read_text());cfg=next(p for p in json.loads(Path(__file__).with_name('basic-layout-specs.json').read_text())if p['stem']=='DESERT15')
 r,detail=refine(before,style,m['marks'],cfg,gray);Path(sys.argv[4]).write_bytes(srf.encode(r));print(json.dumps(detail))
