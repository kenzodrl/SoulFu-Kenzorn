"""Thirteen additional native jungle rooms, visual-only authored map templates.
The five approved rooms remain unchanged. No new campaign links, items, AI or boss
scripts. Authoring uses current native material/forest/crease helpers.
"""
import math,random,copy,json
import numpy as np
from jungle_tree_species import paint_tree
from jungle_architecture_cleanup import clean_architecture
from jungle_organic_ground import organic_ground
SPECS=json.loads("[{\"stem\":\"JUNGLE04\",\"title\":\"Jungle Cascade Gorge\",\"w\":82,\"h\":64,\"doors\":{\"W\":[5,9],\"E\":[5,9],\"N\":[2,6]},\"paths\":[[\"W\",[-21,0],[0,0],[21,0],\"E\"],[[-21,0],[-21,16],\"N\"]],\"style\":\"gorge\",\"enemies\":[[-22,-12],[-25,12],[20,-10],[19,14],[-19,24]],\"landmark\":\"deep meandering river, stone bridge, massive steep banks\"},{\"stem\":\"JUNGLE05\",\"title\":\"Jungle Flooded Ruins\",\"w\":70,\"h\":72,\"doors\":{\"S\":[3,7],\"N\":[3,7],\"W\":[5,9]},\"paths\":[[\"S\",[-10,-18],[-10,0],[-12,18],\"N\"],[\"W\",[-22,0],[-10,0]],[[-10,0],[4,0],[15,0]]],\"style\":\"flood\",\"enemies\":[[-20,-17],[-10,-11],[-22,11],[-10,18],[12,-21]],\"landmark\":\"ancient drowned court, optional island causeway, genuine lagoon\"},{\"stem\":\"JUNGLE06\",\"title\":\"Jungle Fallen Giant\",\"w\":80,\"h\":58,\"doors\":{\"W\":[5,9],\"E\":[5,9]},\"paths\":[[\"W\",[-20,-4],[0,-4],[20,-4],\"E\"]],\"style\":\"log\",\"enemies\":[[-23,-13],[-18,3],[-24,16],[22,-13],[21,8]],\"landmark\":\"great fallen trunk as broad walkable bridge over dark ravine\"},{\"stem\":\"JUNGLE07\",\"title\":\"Jungle Rocky Switchbacks\",\"w\":70,\"h\":78,\"doors\":{\"S\":[3,7],\"N\":[7,11],\"E\":[5,9]},\"paths\":[[\"S\",[-17,-20],[-14,-6],[9,1],[17,16],\"N\"],[[9,1],[20,0],\"E\"]],\"style\":\"switch\",\"enemies\":[[-15,-17],[-12,-4],[5,2],[16,13],[24,-7]],\"landmark\":\"winding high trail and steep sculpted rock shoulders\"},{\"stem\":\"JUNGLE08\",\"title\":\"Jungle Sacred Canopy\",\"w\":76,\"h\":68,\"doors\":{\"S\":[5,9],\"N\":[5,9],\"W\":[5,9],\"E\":[5,9]},\"paths\":[[\"S\",[-3,-16],[4,0],[8,17],\"N\"],[\"W\",[-18,0],[4,0],[20,0],\"E\"]],\"style\":\"canopy\",\"enemies\":[[-13,-14],[7,-9],[-19,4],[13,13],[25,-4]],\"landmark\":\"giant buttress-rooted tree and spacious divided clearing\"},{\"stem\":\"JUNGLE09\",\"title\":\"Jungle Root Labyrinth\",\"w\":78,\"h\":70,\"doors\":{\"S\":[5,9],\"N\":[5,9],\"W\":[5,9],\"E\":[5,9]},\"paths\":[[\"S\",[-5,-18],[-12,-6],[0,5],[13,17],\"N\"],[\"W\",[-20,-3],[-12,-6]],[[0,5],[20,5],\"E\"]],\"style\":\"roots\",\"enemies\":[[-11,-17],[-15,-6],[0,4],[17,12],[22,-5]],\"landmark\":\"massive natural root corridors with open combat courts\"},{\"stem\":\"JUNGLE10\",\"title\":\"Jungle Forgotten Court\",\"w\":72,\"h\":66,\"doors\":{\"S\":[5,9],\"N\":[5,9],\"W\":[5,9]},\"paths\":[[\"S\",[0,-16],[0,0],[4,17],\"N\"],[\"W\",[-19,0],[0,0]]],\"style\":\"court\",\"enemies\":[[-13,-14],[6,-12],[-18,5],[8,9],[3,22]],\"landmark\":\"asymmetric fallen temple, broad court and raised ruined wings\"},{\"stem\":\"JUNGLE11\",\"title\":\"Jungle River Fork\",\"w\":84,\"h\":68,\"doors\":{\"W\":[4,8],\"E\":[4,8],\"N\":[5,9]},\"paths\":[[\"W\",[-22,-8],[0,-8],[23,-8],\"E\"],[[23,-8],[22,14],[0,14],[0,23],\"N\"]],\"style\":\"fork\",\"enemies\":[[-24,-13],[-20,13],[24,-11],[22,19],[0,24]],\"landmark\":\"two actual branching streams, island and multiple wide crossings\"},{\"stem\":\"JUNGLE12\",\"title\":\"Jungle Ravine Crossing\",\"w\":74,\"h\":76,\"doors\":{\"S\":[3,7],\"N\":[3,7],\"E\":[5,9]},\"paths\":[[\"S\",[-10,-20],[-10,0],[-10,20],\"N\"],[[-10,-20],[15,-18],[23,0],\"E\"]],\"style\":\"ravine\",\"enemies\":[[-18,-20],[10,-18],[-20,15],[-8,20],[23,-7]],\"landmark\":\"deep rock cleft with long supported stone traverse\"},{\"stem\":\"JUNGBOS0\",\"title\":\"Jungle Withered Root Arena\",\"w\":90,\"h\":84,\"doors\":{\"S\":[5,9],\"N\":[5,9]},\"paths\":[[\"S\",[0,-24],[0,0],[0,23],\"N\"]],\"style\":\"bossroot\",\"enemies\":[],\"landmark\":\"open ancient root arena, giant broken roots and high forest walls\"},{\"stem\":\"JUNGBOS1\",\"title\":\"Jungle Sentinel Courtyard\",\"w\":90,\"h\":82,\"doors\":{\"S\":[5,9],\"N\":[5,9]},\"paths\":[[\"S\",[0,-24],[0,0],[0,24],\"N\"]],\"style\":\"bossstone\",\"enemies\":[],\"landmark\":\"monumental guardian temple and open broad stone arena\"},{\"stem\":\"JUNGSHRN\",\"title\":\"Jungle Compassion Shrine\",\"w\":60,\"h\":56,\"doors\":{\"S\":[5,9],\"N\":[5,9]},\"paths\":[[\"S\",[0,-16],[0,0],[0,17],\"N\"]],\"style\":\"shrine\",\"enemies\":[],\"landmark\":\"peaceful sacred tree, spring, moss shrine and offerings\"},{\"stem\":\"JUNGCAV0\",\"title\":\"Jungle Grotto Passage\",\"w\":66,\"h\":62,\"doors\":{\"S\":[5,9],\"N\":[5,9]},\"paths\":[[\"S\",[-3,-16],[0,0],[3,17],\"N\"]],\"style\":\"grotto\",\"enemies\":[],\"landmark\":\"forest narrows organically into rock grotto leading onward\"}]")
class Edit:
    def __init__(self,room):
        self.room=room;self.v=list(map(tuple,room.verts));self.uv=list(map(tuple,room.uvs))
        self.t=[list(map(tuple,x)) for x in room.tris]
        self.vm={v:i for i,v in enumerate(self.v)};self.um={v:i for i,v in enumerate(self.uv)}
    def vi(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
        return self.vm[q]
    def ui(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.um:self.um[q]=len(self.uv);self.uv.append(q)
        return self.um[q]
    def tri(self,s,p,uv):
        if np.linalg.norm(np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0]))<.0001:return
        self.t[s].append(tuple((self.vi(x),self.ui(y)) for x,y in zip(p,uv)))
    def quad(self,s,p,uv=None,double=False):
        if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
        for k in [(0,1,2),(0,2,3)]:
            self.tri(s,[p[i] for i in k],[uv[i] for i in k])
            if double:self.tri(s,[p[i] for i in k[::-1]],[uv[i] for i in k[::-1]])
    def finish(self):
        self.room.verts=np.asarray(self.v,np.int64);self.room.uvs=np.asarray(self.uv,np.int64)
        self.room.tris=[np.asarray(x,np.int64).reshape(-1,3,2) for x in self.t]
        return self.room

def create_region_room(template,srf,k):
    cfg=SPECS[k];stem=cfg["stem"];W,H=cfg["w"],cfg["h"];style=cfg["style"];doors=cfg["doors"];rng=random.Random(18113+k*221)
    r=copy.deepcopy(template);r.title=cfg["title"].encode().ljust(32,b'\0')
    r.head=bytes([255,0,124,0,0,0,0,0]);r.verts=np.zeros((0,3),int);r.uvs=np.zeros((0,2),int)
    r.tris=[np.zeros((0,3,2),int)for _ in range(32)];r.walls=[];r.groups=[[]];r.minimap=np.zeros((0,3),int);r.bridges=(255,b'')
    names=['ELRPATH','ELRSTONE','ELRCAP','ELRSTONE','ELRMOSS','ELRCAP','ELRNAT','ELRGRASS','ELRPATH','ELRPAVE','ELRSTAIR','ELRBARK','ELRROOT','ELRLEAF','ELRLEAF2','ELRLEAF3','ELRLEAF4','ELRVINE','ELRJADE','ELRSAND','ELRPOND','ELRDARK','ELRWOOD','ELRGLYPH','ELRGOLD','ELRBLACK','','','ELRNAT','','WATER','WATER']
    r.names=[s.encode().ljust(8,b'\0') for s in names];r.flags=[13,43,43,43,1,1,1,5,5,5,1,0,0,34,34,34,35,35,34,5,5,1,0,0,0,35,0,0,0,0,3,7]
    if style=="grotto":r.names[24]=b'ELRNAT\0\0';r.flags[24]=34 # overhead rock shell is NOHEIGHT, native door stays under it
    B=Edit(r);solid=[];treecounts=[0]*5
    def q(s,p,uv=None,double=False):B.quad(s,p,uv,double)
    def tr(s,p,uv=None):B.tri(s,p,uv or [(0,0),(1,0),(.5,1)])
    def floor(s,p,scale=3.8):
        if np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0])[2]<0:p=p[::-1]
        uv=[(x[0]/scale,x[1]/scale)for x in p]
        if len(p)==3:tr(s,p,uv)
        else:q(s,p,uv)
    def ring(x,y,z,rx,ry,n=9,phase=0,rough=0):
        return [(x+math.cos(phase+math.tau*i/n)*rx*(1+rough*math.sin(i*2.67)),y+math.sin(phase+math.tau*i/n)*ry*(1+rough*math.sin(i*1.79)),z)for i in range(n)]
    def shell(s,lo,hi,uvx=1,uvy=1):
        for i in range(len(lo)):
            j=(i+1)%len(lo);q(s,[lo[i],lo[j],hi[j],hi[i]],[(0,0),(uvx,0),(uvx,uvy),(0,uvy)])
    def disk(s,rr,c,scale=3.6):
        for i in range(len(rr)):floor(s,[rr[i],rr[(i+1)%len(rr)],c],scale)
    def rod(s,a,b,r1,r2,n=6):
        a=np.asarray(a,float);b=np.asarray(b,float);d=b-a
        if np.linalg.norm(d)<.04:return
        d/=np.linalg.norm(d);u=np.cross(d,[0,0,1])
        if np.linalg.norm(u)<.01:u=np.cross(d,[0,1,0])
        u/=np.linalg.norm(u);v=np.cross(d,u)
        lo=[tuple(a+r1*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for i in range(n)]
        hi=[tuple(b+r2*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for i in range(n)]
        shell(s,lo,hi,1,max(1,np.linalg.norm(b-a)/3))
    NX=14;NY=14;xs=np.linspace(-W/2,W/2,NX+1);ys=np.linspace(-H/2,H/2,NY+1)
    def door_pos(side):
        l,h=doors[side]
        if side in ("S","N"):return (float((xs[l]+xs[h])/2),float(ys[0 if side=="S" else -1]))
        return (float(xs[0 if side=="W" else -1]),float((ys[l]+ys[h])/2))
    paths=[[door_pos(p) if isinstance(p,str) else tuple(p) for p in chain]for chain in cfg["paths"]]
    def segdist(x,y,a,b):
        p=np.asarray([x,y]);u=np.asarray(a);v=np.asarray(b)-u;t=np.clip(np.dot(p-u,v)/max(.001,np.dot(v,v)),0,1)
        return float(np.linalg.norm(p-u-v*t))
    def pathdist(x,y):return min(segdist(x,y,a,b)for chain in paths for a,b in zip(chain,chain[1:]))
    def gate_dist(x,y):return min(math.hypot(x-door_pos(s)[0],y-door_pos(s)[1])for s in doors)
    def mound(x,y,cx,cy,rx,ry,h):return h*math.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    hills={
       "gorge":[(-26,-18,11,12,8.5),(26,16,12,13,9.2),(-26,22,10,10,6.0),(28,-19,10,10,6.7)],
       "flood":[(-26,-24,8,11,6.1),(24,25,11,10,8.0),(-25,25,9,11,5.9),(30,-25,8,8,5.0)],
       "log":[(-27,-19,11,10,8.3),(27,20,11,9,9.3),(-26,19,10,9,6.7),(26,-19,10,8,6.0)],
       "switch":[(-24,-14,9,14,10.9),(21,-18,10,12,8.6),(24,23,10,11,11.3),(-23,24,12,9,9.9)],
       "canopy":[(-25,-21,11,12,5.6),(23,25,9,10,8.5),(-23,19,10,11,7.4),(24,-21,10,8,6.4)],
       "roots":[(-24,-23,11,12,7.7),(-24,19,10,12,7.8),(26,18,11,10,9.0),(21,-21,11,11,7.0),(1,18,8,7,4.5)],
       "court":[(-24,22,9,10,5.2),(25,18,9,10,7.7),(-27,-19,7,8,4.8),(24,-20,9,9,6.6)],
       "fork":[(-30,20,10,12,8.1),(32,22,9,10,8.0),(-29,-22,11,10,8.0),(30,-23,9,12,6.7)],
       "ravine":[(-24,-25,10,11,8.6),(22,-22,10,11,8.5),(-24,24,9,11,7.9),(24,22,10,10,8.9)],
       "bossroot":[(-34,-24,12,11,7.7),(33,-25,12,11,7.5),(-34,27,12,10,9.4),(33,28,12,11,9.0)],
       "bossstone":[(-32,-26,12,12,5.3),(33,-25,11,12,5.9),(-34,27,12,12,8.6),(34,26,11,11,8.0)],
       "shrine":[(-22,-20,8,9,5.5),(22,19,7,9,6.3),(-21,20,8,8,4.7),(22,-19,7,8,5.4)],
       "grotto":[(-23,-17,10,12,5.9),(20,-18,9,11,6.6),(-23,20,10,10,10.7),(23,20,10,10,10.7)]
    }[style]
    def water_dist(x,y):
        if style=="gorge":return abs(x-(2.7*math.sin(y/11)+1.0*math.cos(y/5)))/6.2
        if style=="flood":return math.hypot((x-15)/16.0,(y-3)/24.0)
        if style=="fork":
            if y<0:return abs(x-2.5*math.sin(y/11))/5.4
            return min(abs(x-(3.0+min(y,32)*.50)),abs(x+(3.0+min(y,32)*.44)))/4.4
        if style=="shrine":return math.hypot((x-13)/8.7,(y+10)/9.4)
        if style=="canopy":return math.hypot((x-22)/8.3,(y+17)/8.8)
        return 99.
    def ravine_dist(x,y):
        if style=="log":return abs(x-2.1*math.sin(y/13))/5.8
        if style=="ravine":return abs(y-2.2*math.sin(x/15))/7.4 if x<21 else 99.
        return 99.
    def land(x,y):
        d=pathdist(x,y);base=.26+.18*math.sin(x*.15)*math.cos(y*.12)
        if style=="switch":base=.25+4.6*math.exp(-((y-1)/24)**2)
        if style in ("bossroot","bossstone"):
            d=min(d,max(0,math.hypot(x/1.05,y/1.0)-24.0))
        if style=="court":d=min(d,max(0,math.hypot(x*.82,y*.95)-13))
        if style=="shrine":d=min(d,max(0,math.hypot(x,y)-10))
        f=float(np.clip((d-4.6)/7.1,0,1));z=base+f*sum(mound(x,y,*h) for h in hills)
        # Sculpted rock gorge or water basin, never simply painted water.
        wd=water_dist(x,y);rd=ravine_dist(x,y)
        if wd<1.55:
            a=float(np.clip((wd-.60)/.88,0,1));z=(-5.9+.9*math.sin(x*.13+y*.12))*(1-a)+z*a
        if rd<1.50:
            a=float(np.clip((rd-.60)/.90,0,1));z=(-6.0+.8*math.sin(y*.16+x*.13))*(1-a)+z*a
        # Dry/level native door approaches; previous door dimensions kept.
        blend=float(np.clip((gate_dist(x,y)-7.5)/9.0,0,1))
        return .20+(z-.20)*blend
    def vert(i,j):
        x=float(xs[i]);y=float(ys[j])
        gate=(j==0 and "S" in doors and doors["S"][0]<=i<=doors["S"][1]) or (j==NY and "N" in doors and doors["N"][0]<=i<=doors["N"][1]) or (i==0 and "W" in doors and doors["W"][0]<=j<=doors["W"][1]) or (i==NX and "E" in doors and doors["E"][0]<=j<=doors["E"][1])
        if not gate:
            if i in (0,NX):x+=(1 if i==NX else -1)*(1.1+1.4*math.sin(j*1.07+k))
            else:x+=.65*math.sin(j*.91+i*.70+k)
            if j in (0,NY):y+=(1 if j==NY else -1)*(1.1+1.2*math.sin(i*.99+k))
            else:y+=.57*math.sin(i*.71-j*.91+k)
        return (x,y,.20 if gate else land(x,y))
    pts=[[vert(i,j)for i in range(NX+1)]for j in range(NY+1)]
    for j in range(NY):
      for i in range(NX):
        p=[pts[j][i],pts[j][i+1],pts[j+1][i+1],pts[j+1][i]];x=sum(v[0]for v in p)/4;y=sum(v[1]for v in p)/4
        wd=water_dist(x,y);rd=ravine_dist(x,y);d=pathdist(x,y);s=7
        if wd<.90:s=20
        elif wd<1.5:s=19
        elif d<4.75:s=8
        elif rd<1.2 or max(v[2]for v in p)-min(v[2]for v in p)>3.2:s=6
        if style in ("court","bossstone","shrine") and wd>1.4 and abs(x)<(26 if style=="bossstone" else 14) and abs(y)<(27 if style=="bossstone" else 16):s=9
        if style=="bossroot" and math.hypot(x,y)<23 and s==7:s=8
        floor(s,p,11.5 if s==6 else 4.4 if s==9 else 3.8)
    gt=[];gs=[]
    for s in (6,7,8,9,19,20):
        for t in B.t[s]:gt.append([[x/256 for x in B.v[v]]for v,u in t]);gs.append(s)
    gt=np.asarray(gt,float);gs=np.asarray(gs,int);ga=gt[:,0];gu=gt[:,1,:2]-ga[:,:2];gv=gt[:,2,:2]-ga[:,:2];gd=gu[:,0]*gv[:,1]-gu[:,1]*gv[:,0]
    def ground(x,y):
        a=np.asarray([x,y])-ga[:,:2]
        with np.errstate(invalid="ignore",divide="ignore"):
            b=(a[:,0]*gv[:,1]-a[:,1]*gv[:,0])/gd;c=(gu[:,0]*a[:,1]-gu[:,1]*a[:,0])/gd
        good=(b>=-1e-7)&(c>=-1e-7)&(b+c<=1.0000001)&(abs(gd)>1e-8);ix=np.flatnonzero(good)
        if not len(ix):return None
        i=ix[0];return float(ga[i,2]+b[i]*(gt[i,1,2]-ga[i,2])+c[i]*(gt[i,2,2]-ga[i,2])),int(gs[i])
    r._organic=organic_ground(B,(6,7,8,9,19,20),{6:11.5,7:3.8,8:3.8,9:4.4,19:3.8,20:3.8},{8},{9},{6},{20})
    water=r.water["level"]
    if style in ("gorge","flood","fork","shrine","canopy"):
        for t in gt:
            poly=[]
            for a,b in zip(t,np.roll(t,-1,axis=0)):
                ia=a[2]<water;ib=b[2]<water
                if ia:poly.append((a[0],a[1],water))
                if ia!=ib:
                    p=a+(b-a)*(water-a[2])/(b[2]-a[2]);poly.append((p[0],p[1],water))
            for j in range(1,len(poly)-1):floor(31,[poly[0],poly[j],poly[j+1]],5.2)
    # Actual, straight native flag-5 spans, not painted doors or teleporters.
    chain=[];gi=[]
    for side,indices in [("S",[(i,0)for i in range(NX+1)]),("E",[(NX,j)for j in range(1,NY+1)]),("N",[(i,NY)for i in range(NX-1,-1,-1)]),("W",[(0,j)for j in range(NY-1,0,-1)])]:
        for xidx,yidx in indices:
            idx=xidx if side in ("S","N") else yidx;spec=doors.get(side)
            if spec and spec[0]<idx<spec[1]:continue
            fin=spec and idx==(spec[1] if side in ("S","E") else spec[0])
            chain.append((pts[yidx][xidx],5 if fin else 2,side))
            if fin:gi.append(len(chain)-1)
    r.walls=[(B.vi(p),f)for p,f,s in chain]
    r.minimap=np.array([[B.vi((0,0,.2)),B.vi(chain[i][0]),B.vi(chain[(i+1)%len(chain)][0])]for i in range(len(chain))],int)
    gates=[]
    for i in gi:
        a=np.array(chain[i-1][0]);b=np.array(chain[i][0]);u=(b[:2]-a[:2])/np.linalg.norm(b[:2]-a[:2]);inside=np.array([-u[1],u[0]]);m=(a+b)*.5
        gates.append((m,u,inside,chain[i][2]))
        # The black is just the recessed dark interior of a compact opening, not a billboard.
        rocky=style=="grotto" and chain[i][2]=="N"
        def P(x,z):
            xy=m[:2]+u*x-inside*2.40
            if z<0:
                # Bring only the bottom of the recessed mask to the exact physical
                # trail limit. No exterior floor ribbon or skybox slit below it.
                A=np.round(a[:2]*256)/256;D=np.round(b[:2]*256)/256;q0=D-A
                n=np.array([-q0[1],q0[0]])/np.linalg.norm(q0)
                xy=np.round(xy*256)/256;mid=(A+D)*.5
                xy=xy+n*(.08-np.dot(xy-mid,n))
            return tuple(xy)+(m[2]+z,)
        poly=([P(-5.2,-.48),P(5.2,-.48),P(4.95,6.5),P(3.6,8.3),P(.2,9.15),P(-3.1,8.5),P(-4.9,6.7)] if rocky else [P(-4.85,-.45),P(4.85,-.45),P(4.6,4.9),P(3.6,6.3),P(.35,7.12),P(-2.75,6.65),P(-4.55,5.30)])
        for j in range(7):tr(25,[P(0,3.2),poly[(j+1)%7],poly[j]])
    def canopy(x,y,z,rx,ry,h,seed):
        n=8;phase=seed*.63;a=ring(x,y,z-h*.34,rx*.54,ry*.57,n,phase,.16);b=ring(x,y,z,rx,ry,n,phase,.15);c=ring(x+.13,y-.10,z+h*.74,rx*.66,ry*.67,n,phase,.15)
        for lo,hi in [(a,b),(b,c)]:
            for i in range(n):
                j=(i+1)%n;q(13 if (i+seed)%3 else 14,[lo[i],lo[j],hi[j],hi[i]])
        for i in range(n):tr(14,[c[i],c[(i+1)%n],(x+.10,y,z+h)])
    def cover_ok(x,y,rad):
        g=ground(x,y)
        return g and g[0]>-.6 and pathdist(x,y)>rad+4.3 and all(math.hypot(x-a,y-b)>rad+c+.30 for a,b,c in solid)
    def boulder(x,y,rx,ry,h,force=False):
        at=ground(x,y)
        if not at or (not force and not cover_ok(x,y,max(rx,ry))):return
        z=at[0]-.09;ss=[ground(x+math.cos(i*math.tau/8)*rx*.8,y+math.sin(i*math.tau/8)*ry*.8)for i in range(8)]
        zz=min([z]+[p[0]-.08 for p in ss if p]);n=7;phase=rng.random()*math.tau
        a=ring(x,y,zz,rx*.84,ry*.81,n,phase,.14);b=ring(x+.12,y,z+h*.43,rx,ry,n,phase,.19);c=ring(x-.17,y+.12,z+h,rx*.48,ry*.55,n,phase,.12)
        for lo,hi in [(a,b),(b,c)]:
            for j in range(n):
                l=(j+1)%n;u=math.dist(lo[j],lo[l])/7;v=math.dist(lo[j],hi[j])/7
                q(28,[lo[j],lo[l],hi[l],hi[j]],[(0,0),(u,0),(u,v),(0,v)])
        disk(28,c,(x,y,z+h+.05),7)
        solid.append((x,y,max(rx,ry)))
    def tree(x,y,h,sp,seed,forced=False,wall=False):
        g=ground(x,y);rad=h*.09
        if not g or g[0]<-.45:return False
        if not forced and not cover_ok(x,y,rad*1.85):return False
        kind=seed%5;treecounts[kind]+=1
        paint_tree(x,y,g[0]-.06,h,sp,seed,kind,(11,12,13,14,15,16,17),(q,tr,rod,shell,disk,ring),ground,rad,wall,False)
        solid.append((x,y,rad*1.75));return True
    # Full closed forest belt, organically irregular real banks and overlapping canopies.
    rooted_rim=[];water_rim=[]
    for i,(b,flag,side) in enumerate(chain):
        if flag==5:continue
        a=np.array(chain[i-1][0]);b=np.array(b);d=b[:2]-a[:2];L=np.linalg.norm(d);u=d/L;inside=np.array([-u[1],u[0]]);mid=(a[:2]+b[:2])*.5
        if any(np.linalg.norm(mid-g[0][:2])<8.9 for g in gates):continue
        p=mid+inside*1.15;g=ground(*p)
        if not g or g[0]<-.55:
            if g and g[0]<water:water_rim.append((mid[0],mid[1],i,float(inside[0]),float(inside[1])))
            continue
        if style=="grotto" and p[1]>H*.16:
            boulder(p[0],p[1],3.5+(i%3)*.6,3.2,10.4+(i%4)*.8,True)
            if i%3==0:tree(*p,15.5,4.7,901+i+k*31,True,True)
            continue
        Ht=13.0+(i*7%6)*.98
        if tree(p[0],p[1],Ht,4.55+(i%3)*.35,601+i*17+k*63,True,True):rooted_rim.append((p[0],p[1],g[0],Ht))
        canopy(mid[0]-inside[0]*.4,mid[1]-inside[1]*.4,g[0]+3.7,3.6,3.15,2.4,810+i*19)
    # Every river-mouth canopy is attached to the nearest actual dry-bank tree; no floating leaf volumes.
    for x,y,i,ix,iy in water_rim:
        if not rooted_rim:continue
        ax,ay,az,ah=min(rooted_rim,key=lambda a:math.hypot(a[0]-x,a[1]-y))
        if math.hypot(ax-x,ay-y)>14:continue
        end=(x,y,max(10.0,az+ah*.72));rod(11,(ax,ay,az+ah*.55),end,.49,.13,6)
        canopy(*end,4.7,4.1,2.5,710+i+k*61)
        lower=(x-ix*1.35,y-iy*1.35,max(5.1,az+2.9));rod(11,(ax,ay,az+ah*.31),lower,.43,.12,6)
        canopy(*lower,4.9,4.3,2.15,750+i+k*61)
    for j,(m,u,inside,side) in enumerate(gates):
        for sg in (-1,1):
            p=m[:2]+u*sg*(7.6 if style=="grotto" and side=="N" else 7.2)+inside*.95;g=ground(*p);z=g[0] if g else .2
            if style=="grotto" and side=="N":
                boulder(*p,4.5,3.9,10.8,True);boulder(*(p+u*sg*1.8),5.0,4.7,12.6,True)
                e=tuple(m[:2]+u*sg*2.6-inside*.3)+(12.6,)
                rod(24,(p[0],p[1],z+8.9),e,2.5,1.9,7)
                continue
            # Portal trees omit inward buttress roots; add explicit supported roots toward the forest.
            h=15.2+(j+sg)%3;se=1700+k*73+j*11+sg
            if g:
                kind=se%5;treecounts[kind]+=1
                paint_tree(p[0],p[1],z-.05,h,4.45,se,kind,(11,12,13,14,15,16,17),(q,tr,rod,shell,disk,ring),ground,h*.085,True,True)
                solid.append((p[0],p[1],h*.10))
            for along in (0.1,1.7):
                rr=p+u*sg*(1.5+along)+inside*(.7+along*.22);hit=ground(*rr)
                if hit:rod(12,(p[0],p[1],z+1.7),(rr[0],rr[1],hit[0]+.03),.56,.06,6)
            e=tuple(m[:2]+u*sg*2.35-inside*.35)+(m[2]+12.5,)
            rod(11,(p[0],p[1],z+10.25),e,.60,.17,7)
            # Low, supported branching eave and irregular side returns hide the mask edges.
            e2=tuple(m[:2]+u*sg*1.8-inside*.40)+(m[2]+8.8,)
            rod(11,(p[0],p[1],z+6.8),e2,.48,.13,7)
            c=m[:2]+u*sg*5.85-inside*.72
            rod(11,(p[0],p[1],z+3.7),(c[0],c[1],m[2]+4.4),.27,.09,5)
            canopy(c[0],c[1],m[2]+5.45,2.15,1.75,1.6,1800+k*74+j*11+sg)
            canopy(c[0]+u[0]*sg*.15,c[1]+u[1]*sg*.15,m[2]+2.55,1.85,1.55,1.4,1900+k*71+j*11+sg)
        if style=="grotto" and side=="N":
            # Supported irregular broad crown of the two actual rock jambs, above all player headroom.
            a=tuple(m[:2]-u*3.6-inside*.35)+(m[2]+12.1,);b=tuple(m[:2]+u*3.6-inside*.35)+(m[2]+12.4,)
            rod(24,a,b,2.12,2.3,7)
        if style!="grotto" or side!="N":
            canopy(m[0],m[1],m[2]+12.5,5.9,3.8,2.6,2000+k*73+j)
            canopy(m[0]-inside[0]*.75,m[1]-inside[1]*.75,m[2]+8.12,5.45,2.85,2.1,2100+k*70+j)
    # Actual sealed monolithic stone forms and bridge surfaces. Native architecture line shell disabled.
    def box(s,x,y,z,dx,dy,h,top=27):
        a=(x-dx/2,y-dy/2,z);b=(x+dx/2,y-dy/2,z);c=(x+dx/2,y+dy/2,z);d=(x-dx/2,y+dy/2,z)
        e,f,g,j=[(p[0],p[1],z+h)for p in (a,b,c,d)]
        for p in [(a,b,f,e),(b,c,g,f),(c,d,j,g),(d,a,e,j)]:q(s,p,[(0,0),(math.dist(p[0],p[1])/3,0),(math.dist(p[0],p[1])/3,h/2.5),(0,h/2.5)])
        floor(top,[e,f,g,j],3.4)
    def platform(x,y,dx,dy,top,base=None):
        c=min(dx,dy)*.095;poly=[(x-dx/2+c,y-dy/2),(x+dx/2-c,y-dy/2),(x+dx/2,y-dy/2+c),(x+dx/2,y+dy/2-c),(x+dx/2-c,y+dy/2),(x-dx/2+c,y+dy/2),(x-dx/2,y+dy/2-c),(x-dx/2,y-dy/2+c)]
        lo=[];hi=[]
        for p in poly:
            g=ground(*p);lo.append((*p,min(g[0]-.10 if g else -.4,base if base is not None else top-.3)));hi.append((*p,top))
        for i in range(len(poly)):
            j=(i+1)%len(poly);q(4 if i%3==0 else 26,[lo[i],lo[j],hi[j],hi[i]],[(0,lo[i][2]/2.5),(math.dist(poly[i],poly[j])/3,lo[j][2]/2.5),(math.dist(poly[i],poly[j])/3,top/2.5),(0,top/2.5)])
        disk(9,hi,(x,y,top),4.3);solid.append((x,y,min(dx,dy)*.44))
    def stair(a,b,z1,z2,width,n=10):
        a=np.array(a,float);b=np.array(b,float);d=(b-a)/np.linalg.norm(b-a);right=np.array([d[1],-d[0]])*width/2
        def pt(p,z):return tuple(p)+(z,)
        def base(p):
            g=ground(*p);return min(z1,z2,g[0] if g else -.1)-.08
        for i in range(n):
            u=a+(b-a)*i/n;v=a+(b-a)*(i+1)/n;prev=z1+(z2-z1)*i/n;top=z1+(z2-z1)*(i+1)/n
            ul,ur=u-right,u+right;vl,vr=v-right,v+right
            floor(10,[pt(ul,top),pt(ur,top),pt(vr,top),pt(vl,top)],2.6)
            lo,hi=sorted((prev,top));p=[pt(ul,lo),pt(ur,lo),pt(ur,hi),pt(ul,hi)]
            if z2<z1:p=p[::-1]
            q(26,p,[(0,lo/2.5),(width/3,lo/2.5),(width/3,hi/2.5),(0,hi/2.5)])
            for sg,a1,b1 in [(1,ur,vr),(-1,ul,vl)]:
                p=[pt(a1,base(a1)),pt(b1,base(b1)),pt(b1,top),pt(a1,top)]
                if sg<0:p=p[::-1]
                q(4,p,[(0,base(a1)/2.5),(math.dist(a1,b1)/3,base(b1)/2.5),(math.dist(a1,b1)/3,top/2.5),(0,top/2.5)])
    def bridge(a,b,w=8.0,log=False,z_start=None,z_end=None):
        a=np.array(a,float);b=np.array(b,float);d=b-a;L=np.linalg.norm(d);u=d/L;v=np.array([-u[1],u[0]])*w/2
        ga=ground(*a);gb=ground(*b);za=(ga[0] if ga else .2)+.14 if z_start is None else z_start;zb=(gb[0] if gb else .2)+.14 if z_end is None else z_end;N=max(12,int(L/1.5))
        def z(t):return za+(zb-za)*t+1.25*math.sin(math.pi*t)
        for i in range(N):
            A=a+d*i/N;D=a+d*(i+1)/N;z0,z1=z(i/N),z((i+1)/N)
            floor(22 if log else 10,[tuple(A-v)+(z0,),tuple(D-v)+(z1,),tuple(D+v)+(z1,),tuple(A+v)+(z0,)],3.2 if log else 2.6)
            for sg in [-1,1]:
                p0=A+v*sg;p1=D+v*sg
                base0=z0-(2.2 if log else .72);base1=z1-(2.2 if log else .72)
                face=[tuple(p0)+(base0,),tuple(p1)+(base1,),tuple(p1)+(z1,),tuple(p0)+(z0,)]
                if sg>0:face=face[::-1]
                q(11 if log else 26,face,[(i*.45,0),((i+1)*.45,0),((i+1)*.45,1),(i*.45,1)])
                if not log and i%4==0:box(4,p0[0]-.08*v[0]*sg,p0[1]-.08*v[1]*sg,z0+.03,.44,.44,.58,27)
            if log:
                # Rounded bark underside is attached to the broad solid flattened walkable top.
                for sg in (-1,1):
                    q(11,[tuple(A+v*sg)+(z0-2.2,),tuple(D+v*sg)+(z1-2.2,),tuple(D+v*sg*.45)+(z1-3.2,),tuple(A+v*sg*.45)+(z0-3.2,)])
        if log:
            for p,zv,direction in [(a,za,-u),(b,zb,u)]:
                end=tuple(p)+(zv-1.35,)
                rod(22,tuple(np.array(end)-np.array([direction[0],direction[1],0])*.2),end,w*.46,w*.43,10)
                for j in (-1,1):
                    p0=tuple(p+v*j*.84)+(zv-1.0,);p1=tuple(p+v*j*1.20-direction*2.5)+(zv+.2,)
                    rod(11,p0,p1,.7,.09,6)
    def pillar(x,y,z,h=4.6,w=1.6):
        box(4,x,y,z,w*1.22,w*1.25,.40,27);box(26,x,y,z+.40,w,w,h-.72,4);box(27,x,y,z+h-.32,w*1.18,w*1.20,.32,27)
        solid.append((x,y,w*.75))
    def arch(x,y,z,w=8.0,h=5.5):
        for sg in (-1,1):pillar(x+sg*(w*.5+.8),y,z,h,1.55)
        box(26,x,y,z+h,w+3.2,1.95,.8,27);box(27,x,y,z+h+.8,w+1.6,1.73,.29,4)
    def lowwall(a,b,z,h,w=1.3):
        a=np.asarray(a,float);b=np.asarray(b,float);d=b-a;u=d/np.linalg.norm(d);v=np.asarray([-u[1],u[0]])*w/2
        g0=ground(*a);g1=ground(*b);l0=min(z,g0[0]-.05 if g0 else z);l1=min(z,g1[0]-.05 if g1 else z);top=z+h
        p=[tuple(a-v)+(l0,),tuple(b-v)+(l1,),tuple(b+v)+(l1,),tuple(a+v)+(l0,)]
        t=[tuple(a-v)+(top,),tuple(b-v)+(top,),tuple(b+v)+(top,),tuple(a+v)+(top,)]
        for i in range(4):
            j=(i+1)%4;q(4 if i%2 else 26,[p[i],p[j],t[j],t[i]],[(0,p[i][2]/2.5),(math.dist(p[i][:2],p[j][:2])/3,p[j][2]/2.5),(math.dist(p[i][:2],p[j][:2])/3,top/2.5),(0,top/2.5)])
        floor(27,t,3.3)
    def fern(x,y,scale,seed):
        g=ground(x,y)
        if not g or g[0]<-.35 or g[1] not in (6,7,19) or pathdist(x,y)<4.9:return
        p=np.asarray([x,y,g[0]-.015]);rn=random.Random(seed)
        for i in range(6):
            a=i*math.tau/6+rn.uniform(-.14,.14);u=np.asarray([math.cos(a),math.sin(a),0]);v=np.asarray([-u[1],u[0],0]);m=p+u*.58*scale+[0,0,scale*.79];e=p+u*scale+[0,0,.27*scale]
            q(16,[tuple(p),tuple(m+v*.24*scale),tuple(e),tuple(m-v*.24*scale)],double=True)
    def fallen(a,b,rad):
        p=ground(*a);q_=ground(*b)
        if not p or not q_ or min(p[0],q_[0])<-.2 or min(pathdist(*a),pathdist(*b))<rad+4.3:return
        aa=(*a,p[0]+rad*.72);bb=(*b,q_[0]+rad*.74);rod(11,aa,bb,rad,rad*.82,10)
        axis=np.asarray(bb)-aa;axis/=np.linalg.norm(axis)
        for end,sg,rr in [(aa,-1,rad),(bb,1,rad*.82)]:
            P=np.asarray(end);rod(22,tuple(P-axis*.045*sg),tuple(P+axis*.045*sg),rr,rr,10)
    # Thirteen deliberate visual layouts. Primary pathways never depend on a class-specific jump.
    if style=="gorge":
        bridge((-13,0),(13,0),8.8)
        for x,y,rx,ry,h in [(-13,19,4.7,3.7,6.4),(15,21,4.5,3.8,7.5),(16,-17,4.4,3.9,6.3),(-24,-16,3.9,3.6,5.6)]:boulder(x,y,rx,ry,h)
        # Rugged source end with falling-stream-like stone ledges around the submerged gorge.
        for x,y in [(-11,26),(10,27),(-10,-25),(11,-25)]:boulder(x,y,4.0,3.0,6.0)
        # Actual shaded river source; avoid a fictitious static waterfall billboard.
    elif style=="flood":
        # Dry western causeway, separate island ruin across actual lagoon.
        platform(15,0,11,9,1.45,-3.5);bridge((-10,0),(9.5,0),7.4,z_end=1.45)
        arch(15,3,1.45,5.5,4.7)
        for x,y,w,h in [(20,-7,1.5,3.1),(10,10,1.8,2.8),(24,9,1.6,3.7)]:pillar(x,y,water-.4,h,w)
        lowwall((17,-12),(25,-8),water-.45,3.4,1.5)
        lowwall((-22,16),(-22,24),0.1,3.1);boulder(-23,-22,4.4,3.2,4.6)
    elif style=="log":
        bridge((-13,-4),(13,-4),8.6,True)
        for x,y,rx,ry,h in [(-12,18,4.5,3.4,6),(13,16,4,3.6,6),(-23,-18,3.9,3.2,5.4),(22,17,4.2,3.1,5.7)]:boulder(x,y,rx,ry,h)
        fallen((-29,13),(-24,19),1.0)
    elif style=="switch":
        for x,y,rx,ry,h in [(-24,-7,4.3,3.5,6.8),(19,-12,4.6,3.8,7.5),(-23,15,5.1,3.8,8),(24,23,4.3,3.5,6.5),(1,-19,3.6,3.1,4.9)]:boulder(x,y,rx,ry,h)
        fallen((-22,19),(-18,24),1.0)
    elif style=="canopy":
        tree(-15,14,25.0,8.5,2020,True)
        for x,y in [(-18,16),(-21,10),(-10,18)]:
            g=ground(x,y)
            if g:rod(12,(-15,14,ground(-15,14)[0]+4.0),(x,y,g[0]+.06),1.2,.14,8)
        boulder(-20,-12,4.5,3.2,4.9);boulder(21,12,4.0,3.7,4.8)
    elif style=="roots":
        for x,y,h,sp,se in [(-22,12,23,7.3,2302),(17,-15,21,6.8,2303),(-20,-22,21,6.4,2304),(19,24,22,6.6,2300)]:
            if tree(x,y,h,sp,se,True):
                z=ground(x,y)[0];end=(x+(-1 if x>0 else 1)*4.5,y+2.9)
                g=ground(*end)
                if g and pathdist(*end)>4.6:rod(12,(x,y,z+4.8),(*end,g[0]+.05),1.2,.18,8)
        boulder(-20,18,3.5,3.3,4.8);boulder(21,-20,4.2,3.1,4.9)
        fallen((-25,-15),(-22,-11),.95)
    elif style=="court":
        platform(17,15,20,16,4.7);stair((12,-1),(12,7),ground(12,-1)[0],4.7,7.5,13);arch(17,17,4.7,7.4,5.7)
        platform(-17,17,11,10,2.7);stair((-7,17),(-11.5,17),ground(-7,17)[0],2.7,4.2,9)
        for x,y in [(-17,-10),(17,-12),(-18,6),(22,-4)]:pillar(x,y,ground(x,y)[0],4.2,1.5)
        lowwall((-24,-11),(-24,-2),.1,3.2);lowwall((21,-13),(27,-13),.1,2.9)
    elif style=="fork":
        bridge((-13,-8),(13,-8),8.4)
        bridge((22,14),(3,14),8.2)
        for x,y,rx,ry,h in [(-28,19,4.2,3.5,5.8),(28,-22,3.9,3.5,5.2),(-24,-20,3.8,3.2,5.1)]:boulder(x,y,rx,ry,h)
        lowwall((-25,20),(-19,24),ground(-25,20)[0],2.4)
    elif style=="ravine":
        bridge((-10,-14),(-10,14),8.6)
        for x,y in [(-25,11),(10,12),(-24,-11),(9,-11)]:boulder(x,y,4.7,3.9,6.4)
        for x,y in [(-19,-24),(18,24),(-23,24)]:boulder(x,y,3.8,3.2,5.1)
    elif style=="bossroot":
        # Huge open arena and two giant gnarled guardians at its perimeter, no combat actor yet.
        for x,y,se in [(-27,15,2400),(27,14,2402),(-29,-18,2403),(29,-18,2404)]:
            if tree(x,y,25.0,8.9,se,True):
                z=ground(x,y)[0];tip=(x+(-1 if x>0 else 1)*6.5,y-2.6);g=ground(*tip)
                if g:rod(12,(x,y,z+5.3),(*tip,g[0]+.06),1.4,.17,8)
        for x,y in [(-27,-3),(27,-3),(-20,26),(20,26)]:boulder(x,y,4.3,3.7,5.7)
        # Broken ancient rim stones set widely apart, not a modern symmetric arena.
        for a in np.linspace(.15,math.pi-.2,9):
            x=math.cos(a)*21;y=math.sin(a)*24;g=ground(x,y)
            if g and pathdist(x,y)>5.3:pillar(x,y,g[0],2.1+(int(a*7)%3)*.42,1.55)
    elif style=="bossstone":
        # Open courtyard with side monuments, central exit aisle remains uninterrupted.
        for sg in (-1,1):
            x=sg*19;platform(x,22,20,18,6.0);stair((x,6),(x,13),ground(x,6)[0],6.0,8.5,13);arch(x,24,6.0,8.0,6.5)
            for xx in (x-5,x+5):pillar(xx,29,6.0,8.2,2.4)
            lowwall((sg*30,-18),(sg*30,10),.15,4.0,1.8)
            for yy in (-12,3):pillar(sg*26,yy,ground(sg*26,yy)[0],5.4,2.0)
        for x,y in [(-27,-29),(28,-29)]:boulder(x,y,4.5,3.6,4.9)
    elif style=="shrine":
        tree(-13,10,21.5,7.2,2500,True)
        platform(-11,12,14,10,2.5);stair((-7,0),(-7,7),ground(-7,0)[0],2.5,5.6,11);box(4,-11,12,2.5,4.9,3.6,1.10,27)
        for i in range(6):
            a=.18+i*math.tau/6;x=-11+math.cos(a)*4.6;y=12+math.sin(a)*3.5;g=ground(x,y)
            if abs(x+5)>1.5:boulder(x,y,.8,.7,1.2,True)
        for x,y in [(-18,-10),(-9,20),(20,8)]:boulder(x,y,2.9,2.6,3.2)
        # No virtue/combat/quest actor; purely peaceful visual sanctuary.
    else:
        # Forest fades into natural stone cave mouth toward the northern exit.
        for x,y,rx,ry,h in [(-19,12,5.5,5.2,8.1),(18,12,5.2,4.7,8.8),(-15,22,5.7,4.6,11),(14,24,5.6,5.0,10),(-17,-18,4,3.2,4.9),(19,-16,4.5,3.4,5.6)]:boulder(x,y,rx,ry,h)
        for x,y in [(-13,24),(13,24)]:boulder(x,y,5.7,4.2,9.6,True)
    # Native rooted interior vegetation and genuine natural cover, away from main paths.
    for i in range(36):
        x=rng.uniform(-W*.39,W*.39);y=rng.uniform(-H*.39,H*.39)
        if style in ("bossroot","bossstone") and math.hypot(x,y)<25:continue
        if style=="grotto" and y>H*.11:continue
        if i<18:tree(x,y,12.8+rng.random()*5.4,3.8+rng.random()*1.5,3200+k*109+i)
        elif i<27:boulder(x,y,1.5+rng.random()*1.25,1.25+rng.random()*.85,1.2+rng.random()*1.55)
    for i in range(110):
        x=rng.uniform(-W*.44,W*.44);y=rng.uniform(-H*.44,H*.44)
        if style in ("bossroot","bossstone") and math.hypot(x,y)<25:continue
        fern(x,y,.72+rng.random()*.53,4400+k*131+i)
    # Shared animated native actor examples are placed only on dry, supported clear terrain.
    enemies=[]
    candidates=[(x,y)for chain_ in paths for x,y in chain_ if abs(x)<W*.39 and abs(y)<H*.39]
    for i,(x,y) in enumerate(cfg["enemies"]):
        valid=[]
        for dx,dy in [(0,0),(2,0),(-2,0),(0,2),(0,-2),(3,2),(-3,2),(3,-2),(-3,-2)]:
            p=(x+dx,y+dy);g=ground(*p)
            if g and g[0]>-.3 and gate_dist(*p)>5 and all(math.hypot(p[0]-a,p[1]-b)>rr+1.2 for a,b,rr in solid) and all(math.dist(p,q)>3 for q in enemies):valid.append(p)
        if not valid:
            valid=[p for p in candidates if (g:=ground(*p)) and g[0]>-.3 and all(math.hypot(p[0]-a,p[1]-b)>rr+1 for a,b,rr in solid) and all(math.dist(p,q)>3 for q in enemies)]
        assert valid,(stem,i,x,y)
        p=valid[0];g=ground(*p);enemies.append(p)
        actor=["CSNAKE","CGRUBBUG","CTRANCH","CBAT","CSNAKE"][(i+k)%5]
        r.groups[0].append(srf.Thing((actor+".RUN").encode().ljust(13,b'\0'),244+(i%3==2),1,(i*53+k*19)%256,tuple(round(c*256)for c in (*p,g[0]+.045))))
    # Native navigation placeholder routes (not campaign links).
    way=[];links=[]
    for chain_ in paths:
        ids=[]
        for p in chain_:
            p=tuple(round(float(c),3)for c in p)
            if p not in way:way.append(p)
            ids.append(way.index(p))
        for a,b in zip(ids,ids[1:]):
            if a!=b and (a,b) not in links and (b,a) not in links:links.append((a,b))
    N=len(way);adj=[[]for _ in range(N)]
    for a,b in links:adj[a].append(b);adj[b].append(a)
    routes=np.zeros((N,N),int)
    for a in range(N):
        routes[a,a]=a;seen={a};queue=[a]
        while queue:
            u=queue.pop(0)
            for v in adj[u]:
                if v in seen:continue
                seen.add(v);routes[a,v]=v if u==a else routes[a,u];queue.append(v)
        assert len(seen)==N,(stem,"disconnected placeholder path")
    r.waypoints=np.asarray([[round(x*256),round(y*256)]for x,y in way],int);r.links=links;r.routes=routes
    r.names[26]=b'ELRSTONE';r.names[27]=b'ELRCAP\0\0';r.flags[26]=r.flags[27]=1
    # Architecture uses real visible crease strokes; never an extruded black shell.
    for i in (4,6,9,10,26,27):r.flags[i]|=1
    r._cleanup=clean_architecture(B,[10,27,9,26,4,6]);r=B.finish();r._species_counts=treecounts
    for i,t in enumerate(r.tris):
        if not len(t) and i>6:r.names[i]=b'\0'*8;r.flags[i]=0
    assert len(gi)==len(doors) and len(r.walls)<128 and r.triangles()<60000 and len(r.verts)<60000
    return r
