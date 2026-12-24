"""Thirteen additional native jungle rooms, visual-only authored map templates.
The five approved rooms remain unchanged. No new campaign links, items, AI or boss
scripts. Authoring uses current native material/forest/crease helpers.
"""
import math,random,copy,json
import numpy as np
from jungle_tree_species import paint_tree
from jungle_architecture_cleanup import clean_architecture
from jungle_organic_ground import organic_ground
from jungle_room_domain import ear_triangles, clip_face, area_xy, contains, segments, signed_area
SPECS=json.loads("[{\"stem\":\"JUNGLE00\",\"title\":\"Jungle Canopy Path\",\"style\":\"circlepath\",\"shape\":\"circular\",\"ref\":\"ABYSS013\",\"poly\":[[-13,-36],[13,-36],[27,-29],[37,-16],[40,5],[34,23],[19,35],[-13,36],[-30,26],[-39,7],[-36,-17],[-27,-29]],\"doors\":{\"S\":0,\"E\":3,\"N\":6},\"paths\":[[\"S\",[-3,-18],[0,0],[2,18],\"N\"],[[0,0],[20,-3],\"E\"]],\"enemies\":[[-8,-13],[8,-6],[-9,12],[13,9],[3,18]],\"actorNames\":[\"CSNAKE\",\"CGRUBBUG\",\"CTRANCH\",\"CSNAKE\",\"CGRUBBUG\"],\"landmark\":\"circular forest meadow and high rocky hillside stair\",\"w\":79,\"h\":72},{\"stem\":\"JUNGLE01\",\"title\":\"Jungle Broken Terraces\",\"style\":\"terracesT\",\"shape\":\"T\",\"ref\":\"LOWER006\",\"poly\":[[-18,-40],[18,-40],[18,-5],[43,-5],[43,29],[30,34],[-30,34],[-43,29],[-43,-5],[-18,-5]],\"doors\":{\"S\":0,\"N\":5,\"W\":7},\"paths\":[[\"S\",[0,-23],[0,-3],[0,12],[0,23],\"N\"],[\"W\",[-26,12],[0,12]]],\"enemies\":[[-8,-19],[8,-13],[-20,9],[3,20],[24,17]],\"actorNames\":[\"CTRANCH\",\"CSNAKE\",\"CGRUBBUG\",\"CTRANCH\",\"CBAT\"],\"landmark\":\"large T-shaped ancient elevated ruins and crossbar courts\",\"w\":86,\"h\":74},{\"stem\":\"JUNGLE02\",\"title\":\"Jungle River Crossing\",\"style\":\"rivercorr\",\"shape\":\"elongated rectangle\",\"ref\":\"CELLR005\",\"poly\":[[-58,-17],[-50,-22],[50,-22],[59,-16],[59,16],[49,22],[-49,22],[-58,17]],\"doors\":{\"W\":7,\"E\":3},\"paths\":[[\"W\",[-32,0],[-13,0],[13,0],[32,0],\"E\"]],\"enemies\":[[-24,-9],[-18,10],[19,9],[25,-7]],\"actorNames\":[\"CSNAKE\",\"CGRUBBUG\",\"CBAT\",\"CSNAKE\"],\"landmark\":\"long rectangular river valley with broad dry banks and stone bridge\",\"w\":117,\"h\":44},{\"stem\":\"JUNGLE03\",\"title\":\"Jungle Temple Court\",\"style\":\"templeL\",\"shape\":\"L\",\"ref\":\"SEWER005\",\"poly\":[[-30,-34],[5,-34],[5,-4],[35,-4],[35,29],[28,36],[-30,36]],\"doors\":{\"S\":0,\"E\":3,\"N\":5},\"paths\":[[\"S\",[-8,-18],[0,2],[12,12],[12,23],[3,28],\"N\"],[[12,12],[24,12],\"E\"]],\"enemies\":[[-7,-15],[7,4],[1,21],[11,25],[23,14]],\"actorNames\":[\"CTRANCH\",\"CSNAKE\",\"CGRUBBUG\",\"CTRANCH\",\"CBAT\"],\"landmark\":\"L-shaped temple court, lagoon in one wing, broad stone terrace and side route\",\"w\":65,\"h\":70},{\"stem\":\"JUNGLE04\",\"title\":\"Jungle Cascade Gorge\",\"w\":72,\"h\":103,\"doors\":{\"W\":11,\"E\":4,\"N\":8},\"paths\":[[\"W\",[-21,4],[-13,0],[13,0],[22,6],\"E\"],[[-21,4],[-20,27],\"N\"]],\"style\":\"gorge\",\"enemies\":[[-22,-12],[-25,12],[20,-10],[19,14],[-19,24]],\"landmark\":\"deep meandering river, stone bridge, massive steep banks\",\"shape\":\"vertical canyon\",\"ref\":\"CAVES003\",\"poly\":[[-28,-50],[28,-50],[36,-30],[28,-14],[34,0],[29,18],[22,20],[34,42],[26,53],[-27,53],[-36,35],[-29,18],[-34,-1],[-30,-20],[-36,-37]]},{\"stem\":\"JUNGLE05\",\"title\":\"Jungle Flooded Ruins\",\"w\":85,\"h\":79,\"doors\":{\"S\":1,\"N\":8,\"W\":10},\"paths\":[[\"S\",[-10,-18],[-10,0],[-12,18],\"N\"],[\"W\",[-25,13],[-10,0]],[[-10,0],[4,0],[15,0]]],\"style\":\"flood\",\"enemies\":[[-20,-17],[-10,-11],[-22,11],[-10,18],[12,-21]],\"landmark\":\"ancient drowned court, optional island causeway, genuine lagoon\",\"shape\":\"irregular kidney\",\"ref\":\"CAVES010\",\"poly\":[[-36,-33],[-18,-40],[13,-37],[30,-29],[39,-10],[33,5],[42,19],[31,32],[10,39],[-18,37],[-36,25],[-43,5],[-38,-12]]},{\"stem\":\"JUNGLE06\",\"title\":\"Jungle Fallen Giant\",\"w\":128,\"h\":39,\"doors\":{\"W\":13,\"E\":6},\"paths\":[[\"W\",[-34,0],[-13,-4],[13,-4],[35,0],\"E\"]],\"style\":\"log\",\"enemies\":[[-23,-13],[-18,3],[-24,16],[22,-13],[21,8]],\"landmark\":\"great fallen trunk as broad walkable bridge over dark ravine\",\"shape\":\"very long corridor\",\"ref\":\"LOWER013\",\"poly\":[[-63,-12],[-51,-18],[-25,-15],[-5,-19],[20,-17],[42,-12],[61,-15],[64,10],[50,17],[22,14],[1,19],[-23,16],[-46,20],[-64,12]]},{\"stem\":\"JUNGLE07\",\"title\":\"Jungle Rocky Switchbacks\",\"w\":74,\"h\":87,\"doors\":{\"S\":0,\"N\":8,\"E\":5},\"paths\":[[\"S\",[-13,-25],[-8,-9],[12,3],[15,22],\"N\"],[[12,3],[23,7],\"E\"]],\"style\":\"switch\",\"enemies\":[[-15,-17],[-12,-4],[5,2],[16,13],[24,-7]],\"landmark\":\"winding high trail and steep sculpted rock shoulders\",\"shape\":\"serpentine switchback\",\"ref\":\"SEWER006\",\"poly\":[[-27,-44],[10,-44],[17,-34],[10,-16],[30,-12],[37,3],[25,17],[34,30],[25,43],[-8,43],[-18,30],[-8,16],[-29,11],[-37,-3],[-24,-16],[-33,-30]]},{\"stem\":\"JUNGLE08\",\"title\":\"Jungle Sacred Canopy\",\"w\":88,\"h\":84,\"doors\":{\"S\":0,\"E\":3,\"N\":6,\"W\":9},\"paths\":[[\"S\",[-5,-20],[0,0],[0,22],\"N\"],[\"W\",[-21,0],[0,0],[21,0],\"E\"]],\"style\":\"canopy\",\"enemies\":[[-13,-14],[7,-9],[-19,4],[13,13],[25,-4]],\"landmark\":\"giant buttress-rooted tree and spacious divided clearing\",\"shape\":\"cross-shaped glade\",\"ref\":\"LOWER006\",\"poly\":[[-15,-42],[15,-42],[15,-16],[44,-16],[44,16],[15,16],[15,42],[-15,42],[-15,16],[-44,16],[-44,-16],[-15,-16]]},{\"stem\":\"JUNGLE09\",\"title\":\"Jungle Root Labyrinth\",\"w\":112,\"h\":84,\"doors\":{\"S\":0,\"N\":15,\"W\":21,\"E\":9},\"paths\":[[\"S\",[0,-26],[0,-10],[0,13],[0,28],\"N\"],[\"W\",[-36,16],[-18,13],[0,13],[18,13],[36,16],\"E\"]],\"style\":\"roots\",\"enemies\":[[-11,-17],[-15,-6],[0,4],[17,12],[22,-5]],\"landmark\":\"massive natural root corridors with open combat courts\",\"shape\":\"three joined forest courts\",\"ref\":\"LOWER006\",\"poly\":[[-18,-42],[18,-42],[24,-33],[24,-18],[11,-11],[11,1],[25,4],[30,0],[50,0],[56,8],[56,26],[48,33],[29,33],[23,25],[11,24],[11,42],[-11,42],[-11,24],[-23,25],[-29,33],[-48,33],[-56,26],[-56,8],[-50,0],[-30,0],[-25,4],[-11,1],[-11,-11],[-24,-18],[-24,-33]]},{\"stem\":\"JUNGLE10\",\"title\":\"Jungle Forgotten Court\",\"w\":58,\"h\":54,\"doors\":{\"S\":1,\"N\":5,\"W\":7},\"paths\":[[\"S\",[0,-13],[0,0],[4,15],\"N\"],[\"W\",[-17,0],[0,0]]],\"style\":\"court\",\"enemies\":[[-13,-14],[6,-12],[-18,5],[8,9],[3,22]],\"landmark\":\"asymmetric fallen temple, broad court and raised ruined wings\",\"shape\":\"small square court\",\"ref\":\"SEWER004\",\"poly\":[[-29,-22],[-24,-27],[24,-27],[29,-22],[29,23],[24,27],[-24,27],[-29,22]]},{\"stem\":\"JUNGLE11\",\"title\":\"Jungle River Fork\",\"w\":99,\"h\":78,\"doors\":{\"W\":16,\"E\":7,\"N\":12},\"paths\":[[\"W\",[-22,-8],[0,-8],[23,-8],\"E\"],[[23,-8],[22,14],[0,14],[0,23],\"N\"]],\"style\":\"fork\",\"enemies\":[[-24,-13],[-20,13],[24,-11],[22,19],[0,24]],\"landmark\":\"two actual branching streams, island and multiple wide crossings\",\"shape\":\"irregular fork valley\",\"ref\":\"CAVES014\",\"poly\":[[-48,-21],[-34,-31],[-16,-26],[-6,-40],[17,-40],[27,-24],[43,-30],[51,-14],[45,2],[36,8],[45,26],[29,36],[8,30],[-8,38],[-24,32],[-31,12],[-48,10]]},{\"stem\":\"JUNGLE12\",\"title\":\"Jungle Ravine Crossing\",\"w\":77,\"h\":82,\"doors\":{\"S\":0,\"N\":9,\"E\":5},\"paths\":[[\"S\",[-10,-20],[-10,0],[-10,20],\"N\"],[[-10,-20],[5,-20],[24,-16],[29,-3],\"E\"]],\"style\":\"ravine\",\"enemies\":[[-18,-20],[10,-18],[-20,15],[-8,20],[23,-7]],\"landmark\":\"deep rock cleft with long supported stone traverse\",\"shape\":\"angled ravine\",\"ref\":\"CAVES013\",\"poly\":[[-30,-40],[5,-40],[20,-29],[31,-21],[36,-11],[39,3],[29,16],[15,20],[21,36],[6,42],[-22,40],[-31,27],[-24,12],[-38,1],[-35,-19]]}]")
def repair_shore_materials(r,paths):
    # Classify exposed pond-bed triangles by actual quantized elevation.
    # Their physical vertices, UVs, native water and all other room data stay exact.
    water=r.water["level"]
    def pathdist(x,y):
        best=1.e10
        for chain in paths:
            for a,b in zip(chain,chain[1:]):
                dx,dy=b[0]-a[0],b[1]-a[1];t=min(1.,max(0.,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
                best=min(best,math.hypot(x-a[0]-t*dx,y-a[1]-t*dy))
        return best
    moved={7:[],8:[],19:[]};keep=[];fully_dry=0
    for t in r.tris[20]:
        p=r.verts[t[:,0]].astype(float)/256.
        if p[:,2].max()<=water:
            keep.append(t);continue
        if p[:,2].min()>water:fully_dry+=1
        if p[:,2].min()>water+.7:
            cx,cy=p[:,:2].mean(0);slot=8 if pathdist(cx,cy)<4.75 else 7
        else:
            slot=19 # moist bank or partially underwater face: sand
        moved[slot].append(t)
    r.tris[20]=np.asarray(keep,dtype=np.int64).reshape(-1,3,2)
    for slot,ts in moved.items():
        if ts:r.tris[slot]=np.concatenate((r.tris[slot],np.asarray(ts,dtype=np.int64)),axis=0)
    return dict(moved={str(k):len(v)for k,v in moved.items()},fully_dry=fully_dry,retained=len(keep),level=water)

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
    domain=[tuple(p)for p in cfg["poly"]];ears=ear_triangles(domain)
    xmin=min(p[0]for p in domain);xmax=max(p[0]for p in domain);ymin=min(p[1]for p in domain);ymax=max(p[1]for p in domain)
    NX=max(8,int(math.ceil((xmax-xmin)/5.2)));NY=max(8,int(math.ceil((ymax-ymin)/5.2)))
    xs=np.linspace(xmin,xmax,NX+1);ys=np.linspace(ymin,ymax,NY+1)
    def door_pos(side):
        i=doors[side];a=domain[i];b=domain[(i+1)%len(domain)]
        return ((a[0]+b[0])/2,(a[1]+b[1])/2)
    paths=[[door_pos(p) if isinstance(p,str) else tuple(p) for p in chain]for chain in cfg["paths"]]
    def segdist(x,y,a,b):
        p=np.asarray([x,y]);u=np.asarray(a);v=np.asarray(b)-u;t=np.clip(np.dot(p-u,v)/max(.001,np.dot(v,v)),0,1)
        return float(np.linalg.norm(p-u-v*t))
    def pathdist(x,y):return min(segdist(x,y,a,b)for chain in paths for a,b in zip(chain,chain[1:]))
    def gate_dist(x,y):return min(math.hypot(x-door_pos(s)[0],y-door_pos(s)[1])for s in doors)
    def mound(x,y,cx,cy,rx,ry,h):return h*math.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    hills={
       "circlepath":[(-21,-16,11,12,8.6),(20,15,10,12,8.7),(-18,18,11,10,4.9),(22,-22,10,9,6.8)],
       "terracesT":[(-33,23,9,10,6.8),(32,16,9,11,6.8),(-13,-29,7,9,4.5),(14,-24,7,9,5.1)],
       "rivercorr":[(-42,-12,12,8,6.8),(39,13,12,8,8.7),(-25,14,9,7,5.0),(28,-13,10,7,6.8)],
       "templeL":[(-24,23,8,10,7.1),(27,22,7,8,7.8),(-22,-23,8,8,4.0),(27,2,8,6,4.2)],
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
        if style in ("gorge","rivercorr"):return abs(x-(2.7*math.sin(y/11)+1.0*math.cos(y/5)))/6.2
        if style=="templeL":return math.hypot((x+20)/9.5,(y+17)/12.1)
        if style=="flood":
            # Relict reservoir rather than a circular pond. The original native
            # basins UPPER000 and TOWN002 use long opposing banks with short bevels.
            # Retain minor skew and terrain relief, not a perfect tiled rectangle.
            sx=(x-15.0-.035*(y-3.0))/14.3
            sy=(y-3.0+.025*(x-15.0))/20.0
            qx,qy=abs(sx),abs(sy)
            return max(qx,qy,(qx+qy)/1.82)
        if style=="fork":
            if y<0:return abs(x-2.5*math.sin(y/11))/5.4
            return min(abs(x-(3.0+min(y,32)*.50)),abs(x+(3.0+min(y,32)*.44)))/4.4
        if style=="shrine":return math.hypot((x-13)/8.7,(y+10)/9.4)
        if style=="canopy":return math.hypot((x-9)/6.8,(y+28)/7.5)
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
        if style=="terracesT" and y>-3:d=min(d,max(0,math.hypot(x*.65,(y-10)*.93)-18))
        if style=="templeL" and y>0:d=min(d,max(0,math.hypot(x*.77,(y-14)*.90)-15))
        if style=="shrine":d=min(d,max(0,math.hypot(x,y)-10))
        f=float(np.clip((d-4.6)/7.1,0,1));z=base+f*sum(mound(x,y,*h) for h in hills)
        # Sculpted rock gorge or water basin, never simply painted water.
        wd=water_dist(x,y);rd=ravine_dist(x,y)
        if wd<1.55:
            a=float(np.clip((wd-.60)/.88,0,1));z=(-5.9+.9*math.sin(x*.13+y*.12))*(1-a)+z*a
        if rd<1.50:
            a=float(np.clip((rd-.60)/.90,0,1));z=(-6.0+.8*math.sin(y*.16+x*.13))*(1-a)+z*a
        # Dry/level native door approaches; previous door dimensions kept.
        blend=float(np.clip((gate_dist(x,y)-9.2)/9.0,0,1))
        return .20+(z-.20)*blend
    def vert(i,j):
        x=float(xs[i]);y=float(ys[j])
        # Grid warps only are internal; clipped domain, not the sampling rectangle, is the real room.
        if i not in (0,NX):x+=.46*math.sin(j*.91+i*.7+k)
        if j not in (0,NY):y+=.42*math.sin(i*.71-j*.91+k)
        return (x,y,land(x,y))
    pts=[[vert(i,j)for i in range(NX+1)]for j in range(NY+1)]
    earbounds=[(t,np.min(t,axis=0),np.max(t,axis=0))for t in ears]
    floor_area=0.0
    for j in range(NY):
      for i in range(NX):
        cell=[pts[j][i],pts[j][i+1],pts[j+1][i+1],pts[j+1][i]]
        for inds in ((0,1,2),(0,2,3)):
            p=[cell[a]for a in inds];lo=np.min(np.asarray(p)[:,:2],axis=0);hi=np.max(np.asarray(p)[:,:2],axis=0)
            for ear,elo,ehi in earbounds:
                if np.any(hi<elo) or np.any(ehi<lo):continue
                piece=clip_face(p,ear)
                if len(piece)<3 or area_xy(piece)<.001:continue
                x=float(np.mean(piece,axis=0)[0]);y=float(np.mean(piece,axis=0)[1]);wd=water_dist(x,y);rd=ravine_dist(x,y);d=pathdist(x,y);slot=7
                if wd<.90:slot=20
                elif wd<1.5:slot=19
                elif d<4.75:slot=8
                elif rd<1.2 or max(v[2]for v in p)-min(v[2]for v in p)>3.0:slot=6
                if style in ("court","terracesT","templeL") and wd>1.44:
                    if style=="terracesT" and y>-5 and abs(x)<30:slot=9
                    elif style=="templeL" and y>0 and abs(x)<21:slot=9
                    elif style=="court" and abs(x)<14 and abs(y)<16:slot=9
                for a_ in range(1,len(piece)-1):
                    tri=[tuple(piece[0]),tuple(piece[a_]),tuple(piece[a_+1])]
                    qi=np.rint(np.asarray(tri)*256).astype(np.int64);a0=qi[1]-qi[0];b0=qi[2]-qi[0]
                    if int(a0[0])*int(b0[1])-int(a0[1])*int(b0[0])==0:continue
                    floor(slot,tri,11.5 if slot==6 else 4.4 if slot==9 else 3.8)
                    floor_area+=area_xy(tri)
    assert abs(floor_area-signed_area(domain))<.02*signed_area(domain),(stem,floor_area,signed_area(domain))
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
    # Physically cut the original quantized terrain beneath the complete mountain stair footprint.
    # This is a mesh partition, not a decal or a floor overlaid on an intersecting slope.
    stair_cut=None
    if k==0:
        xa,xb=-22.2,-10.5;ya,yb=-22.55,-18.45
        stair_cut=(xa,xb,ya,yb)
        def clip_pair(poly,axis,t,sg):
            inside=[];outside=[]
            for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                ia=sg*(a[axis]-t)>=-1e-9;ib=sg*(b[axis]-t)>=-1e-9
                (inside if ia else outside).append(a)
                if ia!=ib:
                    w=(t-a[axis])/(b[axis]-a[axis]);p=a+(b-a)*w;p[axis]=t
                    inside.append(p);outside.append(p)
            return inside,outside
        for slot in (6,7,8,9,19,20):
            orig=B.t[slot];B.t[slot]=[]
            for tri in orig:
                poly=[np.array([*(c/256 for c in B.v[v]),*(c/256 for c in B.uv[u])],float) for v,u in tri]
                if max(p[0] for p in poly)<xa or min(p[0] for p in poly)>xb or max(p[1] for p in poly)<ya or min(p[1] for p in poly)>yb:
                    B.t[slot].append(tri);continue
                remain=poly
                # Retain only the disjoint outer pieces; discard the final central polygon.
                for axis,t,sg in [(0,xa,1),(0,xb,-1),(1,ya,1),(1,yb,-1)]:
                    if len(remain)<3:break
                    remain,outer=clip_pair(remain,axis,t,sg)
                    for j in range(1,len(outer)-1):
                        p=[outer[0],outer[j],outer[j+1]]
                        B.tri(slot,[tuple(a[:3]) for a in p],[tuple(a[3:]) for a in p])
    def mountain_stair():
        xa,xb,ya,yb=stair_cut;yc=(ya+yb)/2
        z0=ground(xb,yc)[0];z1=ground(xa,yc)[0]
        n=max(14,math.ceil(abs(z1-z0)/.47))
        def cuts(axis,t,lo,hi):
            a=[lo,hi]
            for tri in gt:
                for p,q_ in zip(tri,np.roll(tri,-1,axis=0)):
                    if abs(p[axis]-q_[axis])<1e-8:continue
                    f=(t-p[axis])/(q_[axis]-p[axis])
                    if 0<f<1:
                        val=p[1-axis]+(q_[1-axis]-p[1-axis])*f
                        if lo<val<hi:a.append(val)
            return sorted(set(round(c,7) for c in a))
        def retain_y(y,left,right,top):
            xx=cuts(1,y,left,right)
            for a,b in zip(xx,xx[1:]):
                u=ground(a,y)[0];v=ground(b,y)[0]
                face=[(a,y,u),(b,y,v),(b,y,top),(a,y,top)];uv=[(a/6,u/6),(b/6,v/6),(b/6,top/6),(a/6,top/6)]
                if (y>yc)==(top>(u+v)/2):face=face[::-1];uv=uv[::-1]
                q(6,face,uv)
        def retain_x(x,top):
            yy=cuts(0,x,ya,yb)
            for a,b in zip(yy,yy[1:]):
                u=ground(x,a)[0];v=ground(x,b)[0]
                face=[(x,a,u),(x,b,v),(x,b,top),(x,a,top)];uv=[(a/6,u/6),(b/6,v/6),(b/6,top/6),(a/6,top/6)]
                if (x<xb)==(top>(u+v)/2):face=face[::-1];uv=uv[::-1]
                q(6,face,uv)
        for i in range(n):
            start=xb+(xa-xb)*i/n;end=xb+(xa-xb)*(i+1)/n
            previous=z0+(z1-z0)*i/n;top=z0+(z1-z0)*(i+1)/n
            floor(10,[(end,ya,top),(start,ya,top),(start,yb,top),(end,yb,top)],2.6)
            q(26,[(start,ya,previous),(start,yb,previous),(start,yb,top),(start,ya,top)],[(0,previous/2.5),((yb-ya)/3,previous/2.5),((yb-ya)/3,top/2.5),(0,top/2.5)])
            for y in (ya,yb):retain_y(y,end,start,top)
        retain_x(xb,z0);retain_x(xa,z1)
    water=r.water["level"]
    if style in ("gorge","rivercorr","flood","fork","canopy","templeL"):
        for t in gt:
            poly=[]
            for a,b in zip(t,np.roll(t,-1,axis=0)):
                ia=a[2]<water;ib=b[2]<water
                if ia:poly.append((a[0],a[1],water))
                if ia!=ib:
                    p=a+(b-a)*(water-a[2])/(b[2]-a[2]);poly.append((p[0],p[1],water))
            for j in range(1,len(poly)-1):floor(31,[poly[0],poly[j],poly[j+1]],5.2)
    # Native walls follow the actual nonrectangular domain. Every flagged door is
    # an actual segment of that same limit, never a black panel detached from terrain.
    chain=[];gi=[]
    for A,D,flag,side in segments(domain,doors,5.35):
        x,y=D;g=ground(x,y);z=g[0] if g else land(x,y)
        if flag==5 or any(math.dist(D,door_pos(t))<9.1 for t in doors):z=.20
        chain.append(((x,y,z),flag,side))
        if flag==5:gi.append(len(chain)-1)
    r.walls=[(B.vi(p),f)for p,f,s in chain]
    # The minimap is the actual nonconvex polygon tessellation, not a rectangular fan.
    r.minimap=np.array([[B.vi((x,y,land(x,y)))for x,y in ear]for ear in ears],int)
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
        return g and g[0]>-.6 and all(ground(x+math.cos(j*math.tau/8)*rad*.90,y+math.sin(j*math.tau/8)*rad*.90) is not None for j in range(8)) and pathdist(x,y)>rad+4.3 and all(math.hypot(x-a,y-b)>rad+c+.30 for a,b,c in solid)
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
    if style=="circlepath":
        mountain_stair()
        for x,y,rx,ry,h in [(-18,-7,3.8,3.0,5.0),(17,18,4.5,3.8,6.3),(-22,16,3.6,2.8,4.7),(22,-20,3.9,3.1,4.8)]:boulder(x,y,rx,ry,h)
        tree(-18,12,19.4,6.0,2900,True)
        fallen((17,-17),(23,-14),.85)
    elif style=="terracesT":
        platform(17,17,22,18,6.0);platform(19,24,14,8,9.0,6.0)
        stair((14,0),(14,8),ground(14,0)[0],6.0,7.7,15)
        stair((19,13),(19,20),6.0,9.0,6.8,10)
        arch(19,25,9.0,7.4,5.6)
        platform(-21,20,15,10,3.0);stair((-21,30),(-21,25),ground(-21,30)[0],3.0,5.5,10)
        lowwall((-35,20),(-35,28),.1,3.5);lowwall((-30,29),(-18,29),.0,3.1)
        for x,y in [(-21,-2),(25,6),(-33,7)]:pillar(x,y,ground(x,y)[0],4.0,1.4)
    elif style=="rivercorr":
        bridge((-14,0),(14,0),8.6)
        for x,y,rx,ry,h in [(-35,12,4.8,3.8,5.9),(31,12,4.6,3.4,5.7),(-28,-13,4.3,3.2,4.9),(37,-12,4.4,3.0,5.3)]:boulder(x,y,rx,ry,h)
        for yy in (-13,13):
            for x in (-4.8,-1.4,2.0,5.4):
                g=ground(x,yy)
                if g and g[0]<water:rod(28,(x,yy,water-.6),(x+.2,yy,water+.15),1.25,1.18,8)
    elif style=="templeL":
        platform(-14,16,22,16,5.3);platform(-17,23,12.5,8,8.0,5.3)
        stair((-12,0),(-12,8),ground(-12,0)[0],5.3,7.0,14)
        stair((-17,14),(-17,19),5.3,8.0,5.8,8)
        arch(-17,24,8.0,6.6,5.5)
        lowwall((-27,1),(-27,13),.1,3.4);lowwall((-26,29),(-17,31),.3,2.8)
        for x,y in [(-25,5),(25,5),(24,24)]:pillar(x,y,ground(x,y)[0],4.1,1.5)
        for x,y in [(-23,-9),(25,17),(-24,31)]:boulder(x,y,3.0,2.8,3.8)
    elif style=="gorge":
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
        tree(-9,10,25.0,8.5,2020,True)
        for x,y in [(-13,12),(-14,6),(-5,14)]:
            g=ground(x,y)
            if g:rod(12,(-9,10,ground(-9,10)[0]+4.0),(x,y,g[0]+.06),1.2,.14,8)
        boulder(-20,-12,4.5,3.2,4.9);boulder(21,12,4.0,3.7,4.8)
    elif style=="roots":
        for x,y,h,sp,se in [(-43,26,23,7.3,2302),(43,26,21,6.8,2303),(-14,-30,21,6.4,2304),(14,-30,22,6.6,2300)]:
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
    # Sample the actual authored upward surfaces as the native heightmap will,
    # including raised ruin floors and bridges, rather than spawning below them.
    support_tris=[]
    for slot in (4,6,7,8,9,10,11,12,19,20,22,26,27,28):
      for t in B.t[slot]:
        p=np.array([B.v[v] for v,u in t],float)/256.
        if np.cross(p[1]-p[0],p[2]-p[0])[2]>.00002:support_tris.append(p)
    st=np.asarray(support_tris,float);sa=st[:,0];su=st[:,1,:2]-sa[:,:2];sv=st[:,2,:2]-sa[:,:2];sd=su[:,0]*sv[:,1]-su[:,1]*sv[:,0]
    def top_floor(x,y):
        d=np.array([x,y])-sa[:,:2]
        with np.errstate(invalid="ignore",divide="ignore"):
            b=(d[:,0]*sv[:,1]-d[:,1]*sv[:,0])/sd;c=(su[:,0]*d[:,1]-su[:,1]*d[:,0])/sd
        ok=(b>=-1e-7)&(c>=-1e-7)&(b+c<=1.0000001)&(sd>1e-8);ix=np.flatnonzero(ok)
        if not len(ix):return None
        return float(np.max(sa[ix,2]+b[ix]*(st[ix,1,2]-sa[ix,2])+c[ix]*(st[ix,2,2]-sa[ix,2])))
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
        p=valid[0];g=ground(*p);top=top_floor(*p);enemies.append(p)
        assert top is not None and top<14.5,(stem,i,p,top)
        actor=cfg.get("actorNames",["CSNAKE","CGRUBBUG","CTRANCH","CBAT","CSNAKE"])[i] if "actorNames" in cfg else ["CSNAKE","CGRUBBUG","CTRANCH","CBAT","CSNAKE"][(i+k)%5]
        r.groups[0].append(srf.Thing((actor+".RUN").encode().ljust(13,b'\0'),244+(i%3==2),1,(i*53+k*19)%256,tuple(round(c*256)for c in (*p,top+.045))))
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
    r._cleanup=clean_architecture(B,[10,27,9,26,4,6]);r=B.finish();r._species_counts=treecounts;r._domain_area=signed_area(domain);r._terrain_area=floor_area
    for i,t in enumerate(r.tris):
        if not len(t) and i>6:r.names[i]=b'\0'*8;r.flags[i]=0
    if style=="gorge":r._shore_materials=repair_shore_materials(r,paths)
    assert len(gi)==len(doors) and len(r.walls)<128 and r.triangles()<60000 and len(r.verts)<60000
    return r
