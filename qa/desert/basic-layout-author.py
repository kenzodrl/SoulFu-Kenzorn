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
    vertical=cfg.get('vertical')
    features=[] if not vertical else [(dict(p),False) for p in vertical['plateaus']]+[(dict(p),True) for p in vertical['stairs']]
    def feature_at(x,y):
        for p,is_stair in features:
            if p['x0']-1e-6<=x<=p['x1']+1e-6 and p['y0']-1e-6<=y<=p['y1']+1e-6:
                if not is_stair:return p['z']
                k=max(0,min(p['count']-1,int((y-p['y0'])/(p['y1']-p['y0'])*p['count'])))
                return p['z0']+(k+1)*(p['z1']-p['z0'])/p['count']
        return None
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
        if vertical:
            bx0,bx1,by0,by1,bz=vertical['base']
            dist=math.hypot(max(bx0-x,0,x-bx1),max(by0-y,0,y-by1))
            z=bz+(z-bz)*smooth(dist/6.0)
        return z*smooth((gd(x,y)-6.3)/8.2)
    def boundary_height(x,y):
        q=feature_at(x,y)
        return height(x,y) if q is None else q
    xs=np.linspace(min(p[0] for p in P),max(p[0] for p in P),int(math.ceil((max(p[0] for p in P)-min(p[0] for p in P))/3.0))+1)
    ys=np.linspace(min(p[1] for p in P),max(p[1] for p in P),int(math.ceil((max(p[1] for p in P)-min(p[1] for p in P))/3.0))+1)
    st=cfg.get('stairs',{'x0':-10.,'x1':-2.,'y0':-7.,'y1':10.,'rise':5.,'count':8} if cfg['stem']=='DESERT04' else None)
    stair=st is not None
    if stair:
        sx0,sx1,sy0,sy1,rise,count=(st[k] for k in ('x0','x1','y0','y1','rise','count'))
        step_edges=np.linspace(sy0,sy1,count+1)
        xs=np.unique(np.r_[xs,sx0,sx1]);ys=np.unique(np.r_[ys,step_edges])
    def step_z(y):return float((np.clip(np.searchsorted(step_edges,y,side='right')-1,0,count-1)+1)*rise/count)
    if vertical:
        xs=np.unique(np.r_[xs,[max(xs[0],min(xs[-1],p[k])) for p,_ in features for k in ('x0','x1')]])
        yy=[]
        for p,is_stair in features:
            yy.extend(np.linspace(p['y0'],p['y1'],p['count']+1) if is_stair else [p['y0'],p['y1']])
        ys=np.unique(np.r_[ys,[max(ys[0],min(ys[-1],y)) for y in yy]])
    ears_info=[(ear,np.min(ear,axis=0),np.max(ear,axis=0)) for ear in ears]
    floor_area=0;heights=[];cells={}
    for iy in range(len(ys)-1):
      for ix in range(len(xs)-1):
        x0,x1=xs[ix:ix+2];y0,y1=ys[iy:iy+2];mx=(x0+x1)/2;my=(y0+y1)/2
        staircell=stair and sx0<=mx<=sx1 and sy0<=my<=sy1
        corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        z=step_z(my) if staircell else feature_at(mx,my) if vertical else None
        is_feature=z is not None
        V=[(x,y,z if is_feature else height(x,y)) for x,y in corners]
        if vertical:cells[ix,iy]=(V,is_feature)
        for ids in [(0,1,2),(0,2,3)]:
            p=np.array([V[i] for i in ids]);lo=p[:,:2].min(axis=0);hi=p[:,:2].max(axis=0)
            for ear,elo,ehi in ears_info:
                if np.any(hi<elo) or np.any(ehi<lo):continue
                piece=clip_face(p,ear)
                if len(piece)<3 or area_xy(piece)<.001:continue
                cx,cy,_=np.mean(piece,axis=0);d,h=nearest(cx,cy)
                # Sand routes, stone for rocky slopes and the ruin's platforms.
                grade=max(v[2] for v in p)-min(v[2] for v in p)
                slot=9 if is_feature or (cfg['stem'] in ['DESERT03','DESERT04','DESERT06','DESBOSS0','DESTOWN0','DESSHRN0'] and h>1.7 and d<5.5) else 8 if d>6 and (grade>1.0 or height(cx,cy)>5.0) else 7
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
    if vertical:
        # Partition the mesh at exact plateau and stair footprints. At every
        # discontinuous shared cell edge, insert a true vertical stone face.
        # Never overlay a second floor, never use an invisible collider.
        def clipped_edge(a,b):
            a=np.asarray(a,float);b=np.asarray(b,float);d=b-a;ts=[0.,1.]
            for p,q in boundary:
                p=np.asarray(p,float);q=np.asarray(q,float);e=q-p
                den=d[0]*e[1]-d[1]*e[0]
                if abs(den)<1e-9:continue
                f=p-a;t=(f[0]*e[1]-f[1]*e[0])/den;u=(f[0]*d[1]-f[1]*d[0])/den
                if 1e-7<t<1-1e-7 and -1e-7<=u<=1+1e-7:ts.append(float(t))
            ts=sorted(set(ts))
            for t0,t1 in zip(ts,ts[1:]):
                if contains(tuple(a+(t0+t1)*.5*d),P):yield t0,t1
        def join(A,B):
            # A and B have same XY, may have different Z. Shared edges only.
            if max(abs(a[2]-b[2]) for a,b in zip(A,B))<1e-6:return
            for t0,t1 in clipped_edge(A[0][:2],A[1][:2]):
                ap=[tuple(np.array(A[0])+t*(np.array(A[1])-A[0])) for t in (t0,t1)]
                bp=[tuple(np.array(B[0])+t*(np.array(B[1])-B[0])) for t in (t0,t1)]
                # Face the lower walkable side; no doubled/coincident wall polygons.
                vertical_edge=abs(ap[0][0]-ap[1][0])<1e-7
                low_a=sum(p[2] for p in ap)<sum(p[2] for p in bp)
                previous_reverse=(low_a==vertical_edge)
                wall=[ap[0],ap[1],bp[1],bp[0]]
                # Preserve the exact original face triangulation/UVs, reverse
                # only the winding when the prior face pointed uphill.
                if previous_reverse:wall=wall[::-1]
                uv=[(0,0),(1,0),(1,1),(0,1)]
                for ids in [(0,1,2),(0,2,3)]:
                    ids=ids[::-1] if previous_reverse!=vertical_edge else ids
                    mesh.tri(10,[wall[i] for i in ids],[uv[i] for i in ids])
        for (ix,iy),(V,f) in cells.items():
            if (ix+1,iy) in cells:
                W,g=cells[ix+1,iy]
                if f or g:join([V[1],V[2]],[W[0],W[3]])
            if (ix,iy+1) in cells:
                W,g=cells[ix,iy+1]
                if f or g:join([V[3],V[2]],[W[0],W[1]])
    chain=[];gate_data=[]
    for a,b,flag,label in segments(P,D,6.0):
        z=0 if flag==5 or gd(*b)<6.3 else boundary_height(*b)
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
    minimap=np.asarray([[mesh.vertex((x,y,boundary_height(x,y))) for x,y in ear] for ear in ears],int)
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
    return r,{'kind':cfg.get('kind','common'),'stem':cfg['stem'],'title':cfg['title'],'pt':cfg['pt'],'desc':cfg['desc'],'doors':gate_data,'width':max(x for x,y in P)-min(x for x,y in P),'length':max(y for x,y in P)-min(y for x,y in P),'area':floor_area,'floor_min':zmin,'floor_max':zmax,'triangles':r.triangles(),'waypoints':len(wp),'links':len(links),'paths':paths,'vertical':vertical}


if __name__=='__main__':
    from pathlib import Path
    import sys,hashlib
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
    for cfg in json.loads(Path(__file__).with_name('basic-layout-specs.json').read_text()):
        r,meta=room(cfg);raw=srf.encode(r);(dest/(cfg['stem']+'.SRF')).write_bytes(raw);print(cfg['stem'],hashlib.sha256(raw).hexdigest(),meta)
