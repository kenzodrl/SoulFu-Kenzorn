"""Eight graybox native SRF shapes. Authoring only, not game runtime."""
import math,json,copy
import numpy as np
from sfpipe import srf
from jungle_room_domain import ear_triangles,clip_face,area_xy,contains,segments,signed_area
class Mesh:
    def __init__(self): self.v=[];self.uv=[];self.t=[[] for _ in range(32)];self.vm={};self.um={}
    def vertex(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
        return self.vm[q]
    def tex(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.um:self.um[q]=len(self.uv);self.uv.append(q)
        return self.um[q]
    def tri(self,slot,p,uv=None):
        vi=[self.vertex(x) for x in p]
        if len(set(vi))<3:return
        q=np.array([self.v[v] for v in vi],np.int64)
        if not np.any(np.cross(q[1]-q[0],q[2]-q[0])):return
        if uv is None:uv=[(x[0]/12,x[1]/12) for x in p]
        self.t[slot].append([(v,self.tex(u)) for v,u in zip(vi,uv)])
    def quad(self,slot,p,uv=None):
        if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
        for I in [(0,1,2),(0,2,3)]:self.tri(slot,[p[i] for i in I],[uv[i] for i in I])
def smooth(t):
    t=max(0.,min(1.,float(t)));return t*t*(3.-2.*t)
def distseg(x,y,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];k=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-a[0]-k*dx,y-a[1]-k*dy),k
def room(cfg):
    P=[tuple(p) for p in cfg['poly']]; ears=ear_triangles(P);D=cfg['doors'];mesh=Mesh()
    gates={s:tuple((np.array(P[i])+np.array(P[(i+1)%len(P)]))/2) for s,i in D.items()}
    paths=[[tuple((*gates[p],0)) if isinstance(p,str) else tuple(p) for p in path] for path in cfg['paths']]
    for path in paths:
        for a,b in zip(path,path[1:]):
            assert math.dist(a[:2],b[:2])>0
            for k in np.linspace(.02,.98,50):
                x,y=(np.array(a[:2])*(1-k)+np.array(b[:2])*k)
                assert contains((x,y),P),(cfg['stem'],'route outside footprint',a,b,x,y)
    pairs=[(a,b) for path in paths for a,b in zip(path,path[1:])]
    boundary=list(zip(P,P[1:]+P[:1]))
    def gd(x,y):return min(math.hypot(x-p[0],y-p[1]) for p in gates.values())
    def nearest(x,y):
        d,k,a,b=min((*distseg(x,y,a,b),a,b) for a,b in pairs)
        return d,a[2]*(1-k)+b[2]*k
    def height(x,y):
        d,z=nearest(x,y)
        # Terrain ridges and dry bowls, never steepen the primary routes.
        bg=.28+.55*math.sin(x/13.)*math.cos(y/10.)
        if cfg['stem']=='DESERT03':
            q=math.hypot(x/31,y/29);bg=-5.7+8*smooth((q-.35)/.72)+6.5*math.exp(-((x-10)/8)**2-((y-3)/8)**2)
        if cfg['stem']=='DESERT04':bg+=5.0*smooth((y+8)/19)
        if cfg['stem']=='DESERT09':bg-=4.5*math.exp(-((x+4)/22)**2-((y+10)/18)**2)
        if cfg['stem']=='DESERT07':bg-=2.2*math.exp(-((x+7)/30)**2-((y+3)/11)**2)
        bg+=sum(h*math.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2) for cx,cy,rx,ry,h in cfg['hills'])
        ed=min(distseg(x,y,a,b)[0] for a,b in boundary)
        # low rocky ridges at the cut-away edges, varying height naturally
        bg+= (5.2+1.1*math.sin(x/7+y/11))*(1-smooth(ed/7.0))
        if 'open_area' in cfg:
            cx,cy,rx,ry=cfg['open_area'];q=math.hypot((x-cx)/rx,(y-cy)/ry)
            flat=1-smooth((q-.70)/.35)
            target=5*smooth((y+7)/17) if cfg['stem']=='DESBOSS0' else 4.5*(1-smooth((q-.20)/.45)) if cfg['stem']=='DESTOWN0' else 0.
            bg=bg*(1-flat)+target*flat
        z=z+(bg-z)*smooth((d-3.6)/6.8)
        return z*smooth((gd(x,y)-6.3)/8.2)
    xs=np.linspace(min(p[0] for p in P),max(p[0] for p in P),int(math.ceil((max(p[0] for p in P)-min(p[0] for p in P))/3.0))+1)
    ys=np.linspace(min(p[1] for p in P),max(p[1] for p in P),int(math.ceil((max(p[1] for p in P)-min(p[1] for p in P))/3.0))+1)
    st=cfg.get('stairs',{'x0':-10.,'x1':-2.,'y0':-7.,'y1':10.,'rise':5.,'count':8} if cfg['stem']=='DESERT04' else None)
    stair=st is not None
    if stair:
        sx0,sx1,sy0,sy1,rise,count=(st[k] for k in ('x0','x1','y0','y1','rise','count'))
        step_edges=np.linspace(sy0,sy1,count+1)
        xs=np.unique(np.r_[xs,sx0,sx1]);ys=np.unique(np.r_[ys,step_edges])
    def step_z(y):return float((np.clip(np.searchsorted(step_edges,y,side='right')-1,0,count-1)+1)*rise/count)
    ears_info=[(ear,np.min(ear,axis=0),np.max(ear,axis=0)) for ear in ears]
    floor_area=0;heights=[]
    for iy in range(len(ys)-1):
      for ix in range(len(xs)-1):
        x0,x1=xs[ix:ix+2];y0,y1=ys[iy:iy+2];mx=(x0+x1)/2;my=(y0+y1)/2
        staircell=stair and sx0<=mx<=sx1 and sy0<=my<=sy1
        corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        z=step_z(my) if staircell else None
        V=[(x,y,z if staircell else height(x,y)) for x,y in corners]
        for ids in [(0,1,2),(0,2,3)]:
            p=np.array([V[i] for i in ids]);lo=p[:,:2].min(axis=0);hi=p[:,:2].max(axis=0)
            for ear,elo,ehi in ears_info:
                if np.any(hi<elo) or np.any(ehi<lo):continue
                piece=clip_face(p,ear)
                if len(piece)<3 or area_xy(piece)<.001:continue
                cx,cy,_=np.mean(piece,axis=0);d,h=nearest(cx,cy)
                # Sand routes, stone for rocky slopes and the ruin's platforms.
                grade=max(v[2] for v in p)-min(v[2] for v in p)
                slot=9 if staircell or (cfg['stem'] in ['DESERT03','DESERT04','DESERT06','DESBOSS0','DESTOWN0','DESSHRN0'] and h>1.7 and d<5.5) else 8 if d>6 and (grade>1.0 or height(cx,cy)>5.0) else 7
                for n in range(1,len(piece)-1):
                    tri=[tuple(piece[0]),tuple(piece[n]),tuple(piece[n+1])]
                    mesh.tri(slot,tri)
                    floor_area+=area_xy(tri);heights.extend(p[2] for p in tri)
    assert abs(floor_area-signed_area(P))<.006*signed_area(P),(cfg['stem'],floor_area,signed_area(P))
    if stair:
        for k,y in enumerate(step_edges[:-1]):
            z0=k*rise/count;z1=(k+1)*rise/count
            mesh.quad(10,[(sx0,y,z0),(sx1,y,z0),(sx1,y,z1),(sx0,y,z1)])
            # Close both lateral side gaps from stair tread to continuous terrace grade.
            y1=step_edges[k+1]
            for x in [sx0,sx1]:
                mesh.quad(10,[(x,y,height(x,y)),(x,y1,height(x,y1)),(x,y1,z1),(x,y,z1)])
    chain=[];gate_data=[]
    for a,b,flag,label in segments(P,D,6.0):
        z=0 if flag==5 or gd(*b)<6.3 else height(*b)
        chain.append(((b[0],b[1],z),flag,label))
    walls=[(mesh.vertex(p),flag) for p,flag,label in chain]
    # A clipped floor plus downward stone skirt: no exterior walkable ribbons.
    # Native wall flag 5 remains the real opening; portal geometry is visual-only.
    for i,(b,flag,label) in enumerate(chain):
        a=chain[i-1][0];d=np.asarray(b[:2])-a[:2];L=float(np.linalg.norm(d));u=d/L;n=np.array([-u[1],u[0]])
        if flag!=5:
            mesh.quad(11,[(a[0],a[1],min(-4,a[2]-2)),(b[0],b[1],min(-4,b[2]-2)),b,a])
            continue
        m=(np.asarray(a[:2])+b[:2])/2
        gate_data.append({'label':label,'center':list(m),'inward':list(n),'wall':i,'span':L})
        def pos(dx,dy,z):return tuple(m+u*dx+n*dy)+(z,)
        # Actual segment remains passable: a compact black recess and low-poly
        # rectangular stone lintel/pillars are NOHEIGHT, no hidden terrain here.
        opening=5.0
        black=[pos(-opening,0,-.06),pos(opening,0,-.06),pos(opening,0,6.0),pos(-opening,0,6.0)]
        mesh.quad(25,black[::-1])
        # graybox stone frame exactly intersects the black recess on sides/top.
        def block(x0,x1,z0,z1):
            a=[pos(x0,0,z0),pos(x1,0,z0),pos(x1,0,z1),pos(x0,0,z1)]
            b=[pos(x0,-1.1,z0),pos(x1,-1.1,z0),pos(x1,-1.1,z1),pos(x0,-1.1,z1)]
            mesh.quad(12,a[::-1]);mesh.quad(12,[a[3],a[2],b[2],b[3]])
            mesh.quad(12,[a[0],a[3],b[3],b[0]]);mesh.quad(12,[a[1],b[1],b[2],a[2]])
        block(-L/2,-opening,-.08,6.9);block(opening,L/2,-.08,6.9);block(-opening,opening,6.0,6.9)
    minimap=np.asarray([[mesh.vertex((x,y,height(x,y))) for x,y in ear] for ear in ears],int)
    way=[];links=[]
    for path in paths:
        ids=[]
        for x,y,z in path:
            # Waypoints at portal center are moved 1.0 foot inward, not off-map.
            p=(round(float(x),4),round(float(y),4))
            for g in gate_data:
                if math.dist(p,g['center'])<.01:p=tuple(np.array(p)+np.array(g['inward'])*1.0)
            if p not in way:way.append(p)
            ids.append(way.index(p))
        for a,b in zip(ids,ids[1:]):
            if a!=b and (a,b) not in links and (b,a) not in links:links.append((a,b))
    wp=np.rint(np.asarray(way)*256).astype(int)
    routes=srf.build_routes(wp,links)
    names=['MPSAND','MPFL00A','MPFL00A','MPFL00A','','','','MPSAND','MPFL00A','MPFL00A','MPFL00A','MPFL00A','MPFL00A']+['']*19
    names[25]='GBLACK'
    flags=[13,43,43,43,0,0,0,5,5,5,1,35,35]+[0]*19;flags[25]=35
    r=srf.Room(title=cfg['title'].encode().ljust(32,b'\0'),head=bytes([255,0,0,0,0,0,0,0]),
        verts=np.array(mesh.v,int),uvs=np.array(mesh.uv,int),
        tris=[np.asarray(t,int).reshape(-1,3,2) for t in mesh.t],walls=walls,flags=flags,
        names=[s.encode().ljust(8,b'\0') for s in names],waypoints=wp,routes=routes,links=links,
        minimap=minimap,groups=[[]])
    assert len(r.walls)<128 and len(gate_data)==len(D) and len(r.verts)<65535
    srf.check(r,cfg['stem'])
    assert srf.encode(srf.decode(srf.encode(r),cfg['stem']))==srf.encode(r)
    zmin,zmax=min(heights),max(heights)
    return r,{'kind':cfg.get('kind','common'),'stem':cfg['stem'],'title':cfg['title'],'pt':cfg['pt'],'desc':cfg['desc'],'doors':gate_data,'width':max(x for x,y in P)-min(x for x,y in P),'length':max(y for x,y in P)-min(y for x,y in P),'area':floor_area,'floor_min':zmin,'floor_max':zmax,'triangles':r.triangles(),'waypoints':len(wp),'links':len(links),'paths':paths}


if __name__=='__main__':
    from pathlib import Path
    import sys,hashlib
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
    for cfg in json.loads(Path(__file__).with_name('basic-layout-specs.json').read_text()):
        r,meta=room(cfg);raw=srf.encode(r);(dest/(cfg['stem']+'.SRF')).write_bytes(raw);print(cfg['stem'],hashlib.sha256(raw).hexdigest(),meta)
