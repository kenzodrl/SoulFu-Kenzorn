#!/usr/bin/env python3
"""Native Dwarf fortress visual study; no mission or gameplay implementation."""
import copy,math
import numpy as np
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

# Native MINESTN0 fortress study. All native floor/moat/rail triangles,
# original wall chain, flags for water, and interactive object data survive.
import copy,math
import numpy as np
FLOOR=-14.55859375
STONE,CAP,DARK,TRIM,PAVE,BLACK,SIGN,GLOW,BRONZE,IRON=6,7,8,9,10,11,12,13,16,17
class Frame:
    def __init__(self,cx,cy,n):
        self.cx,self.cy=cx,cy;self.nx,self.ny=n;self.tx,self.ty=-self.ny,self.nx
    def P(self,x,y,z):
        return (self.cx+self.tx*x-self.nx*y,self.cy+self.ty*x-self.ny*y,FLOOR+z)
def design(room,srf):
    old=copy.deepcopy(room);B=Edit(room)
    def mat(slot,name,flag):
        room.names[slot]=name.encode().ljust(8,b"\0");room.flags[slot]=flag
    # The native auto-generated outer cave masonry is a room-local
    # texture choice, not a shared texture edit.
    for slot,name in ((1,"DWFSTON"),(2,"DWFCAP"),(3,"DWFSTON")):
        mat(slot,name,old.flags[slot])
    for slot,name,flag in ((STONE,"DWFSTON",0),(CAP,"DWFCAP",0),(DARK,"DWFDARK",0),
        (TRIM,"DWFTRIM",3),(PAVE,"DWFFLOR",1),(BLACK,"DWFBLCK",3),
        (SIGN,"DWFSIGN",3),(GLOW,"DWFLAMP",3),(BRONZE,"DWFBRNZ",0),(IRON,"DWFIRON",0),
        (21,"DWFSTON",0),(25,"DWFWOOD",2),(26,"DWFIRON",0),(27,"DWFBRNZ",0)):
        mat(slot,name,flag)
    # UV scales follow native stone blocks. For sloped and vertical
    # cuts, use real length so faces never stretch into huge rectangles.
    def uvquad(slot,p,uv=None,double=False):
        if uv is None:
            a=np.asarray(p[0]);d=np.asarray(p[1])-a;e=np.asarray(p[-1])-a
            du=np.linalg.norm(d)/8.;dv=np.linalg.norm(e)/8.
            uv=[(0,0),(du,0),(du,dv),(0,dv)]
        B.quad(slot,p,uv,double)
    def poly(F,outline,z0,z1,wall=STONE,top=CAP,topface=True):
        # outline CCW, flat base and top.
        a=[F.P(x,y,z0) for x,y in outline];b=[F.P(x,y,z1) for x,y in outline]
        for i in range(len(a)):
            j=(i+1)%len(a);uvquad(wall,[a[i],a[j],b[j],b[i]])
        if topface:
            for i in range(1,len(b)-1):
                p=[b[0],b[i],b[i+1]];B.tri(top,p,[(u/8,v/8) for u,v,_ in p])
    def box(F,x0,y0,x1,y1,z0,z1,wall=STONE,top=CAP):
        assert x0<x1 and y0<y1 and z0<z1
        poly(F,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,wall,top)
    W=Frame(0,0,(0,-1))
    def world(x0,y0,x1,y1,z0,z1,wall=STONE,top=CAP):
        box(W,x0,y0,x1,y1,z0,z1,wall,top)
    def crown(F,x0,y0,x1,y1,z0,z1,inset=.75,wall=STONE,top=CAP):
        assert x1-x0>2*inset and y1-y0>2*inset
        lo=[F.P(x0,y0,z0),F.P(x1,y0,z0),F.P(x1,y1,z0),F.P(x0,y1,z0)]
        hi=[F.P(x0+inset,y0+inset,z1),F.P(x1-inset,y0+inset,z1),F.P(x1-inset,y1-inset,z1),F.P(x0+inset,y1-inset,z1)]
        for i in range(4):
            j=(i+1)%4;uvquad(wall,[lo[i],lo[j],hi[j],hi[i]])
        uvquad(top,hi,[(x/8,y/8) for x,y,z in hi])
    def band(F,x0,y0,x1,y1,z,h=.32,fl=TRIM):
        box(F,x0,y0,x1,y1,z,z+h,fl,CAP)
    def buttress(F,x,y,w,d,h):
        # Footing, beveled blade, angled top: integral heavy masonry.
        box(F,x-w/2,y-d,x+w/2,y+.08,0,.8,DARK,CAP)
        box(F,x-w*.42,y-d*.88,x+w*.42,y+.08,.8,h-1.2,STONE,CAP)
        crown(F,x-w*.44,y-d*.92,x+w*.44,y+.09,h-1.2,h,.28,TRIM,CAP)
    def inset(F,x,y,z,w,h,slot=BLACK,back=.04):
        q=[F.P(x-w/2,y,z),F.P(x+w/2,y,z),F.P(x+w/2,y,z+h),F.P(x-w/2,y,z+h)]
        uvquad(slot,q,[(1,1),(0,1),(0,0),(1,0)],True)
    def aperture(F,half,vertical,crownz,d,top,w,black=False):
        # Orthogonal stone arch with chamfered upper shoulders. Its
        # tunnel has a true geometrically clear open aperture.
        # x(z) = half up to vertical; taper toward half*0.48 at crown.
        p=half*.5
        left=[(-w/2,0),(-half,0),(-half,vertical),(-p,crownz),(-w/2,crownz)]
        right=[(half,0),(w/2,0),(w/2,crownz),(p,crownz),(half,vertical)]
        head=[(-w/2,crownz),(w/2,crownz),(w/2,top),(-w/2,top)]
        # Convex pieces as native prism. Use explicit triangulation,
        # same winding both faces, fully connected side quads.
        def prism(q):
            a=[F.P(x,0,z) for x,z in q];b=[F.P(x,d,z) for x,z in q]
            for i in range(1,len(q)-1):
                for pp in (a,b):
                    u=[(q[j][0]/8,q[j][1]/8) for j in (0,i,i+1)]
                    B.tri(STONE,[pp[j] for j in (0,i,i+1)],u)
                    B.tri(STONE,[pp[j] for j in (i+1,i,0)],u[::-1])
            for i in range(len(q)):
                j=(i+1)%len(q);uvquad(STONE,[a[i],a[j],b[j],b[i]],double=True)
        for q in (left,right,head):prism(q)
        if black:
            # Recess is actual inset shadow geometry, never a painted
            # black rectangle pasted over the front wall.
            q=[(-half,0),(half,0),(half,vertical),(p,crownz),(-p,crownz),(-half,vertical)]
            a=[F.P(x,d+.012,z+.008) for x,z in q]
            for i in range(1,len(q)-1):
                B.tri(BLACK,[a[j] for j in (0,i,i+1)],[(.5,.5)]*3)
                B.tri(BLACK,[a[j] for j in (i+1,i,0)],[(.5,.5)]*3)
        # Dark carved broad arch reveal with angular stone voussoirs.
        inner=[(-half,0),(-half,vertical),(-p,crownz),(p,crownz),(half,vertical),(half,0)]
        outer=[(-half-.5,0),(-half-.5,vertical+.17),(-p-.2,crownz+.55),(p+.2,crownz+.55),(half+.5,vertical+.17),(half+.5,0)]
        for i in range(5):
            q=[F.P(*[inner[i][0],-.035,inner[i][1]]),F.P(outer[i][0],-.035,outer[i][1]),F.P(outer[i+1][0],-.035,outer[i+1][1]),F.P(inner[i+1][0],-.035,inner[i+1][1])]
            uvquad(TRIM,q,double=True)
    def lamp(F,x,y,z,sz=.46):
        # Hammered bracket and amber lantern, not modern electrical
        # fixtures; top and bottom cap shelter glow.
        box(F,x-sz,y-.25,x+sz,y+.18,z-.38,z-.10,BRONZE,BRONZE)
        box(F,x-sz*.75,y-.19,x+sz*.75,y+.1,z-.10,z+.85,DARK,BRONZE)
        inset(F,x,y-.205,z-.04,sz*1.17,.75,GLOW)
        box(F,x-sz,y-.29,x+sz,y+.18,z+.85,z+1.04,BRONZE,BRONZE)
    def plaque(F,x,z,w,h,idx,y=-.18):
        # Native font and stock-specific inventory icon.
        box(F,x-w/2-.16,y-.10,x+w/2+.16,y+.21,z-h/2-.14,z+h/2+.14,DARK,BRONZE)
        u0=(idx%2)*.5+.009;u1=(idx%2)*.5+.491
        v0=(idx//2)*.25+.052;v1=(idx//2)*.25+.198
        p=[F.P(x-w/2,y-.115,z-h/2),F.P(x+w/2,y-.115,z-h/2),F.P(x+w/2,y-.115,z+h/2),F.P(x-w/2,y-.115,z+h/2)]
        uvquad(SIGN,p,[(u1,v1),(u0,v1),(u0,v0),(u1,v0)],True)
    def parapet(F,x0,y0,x1,y1,z,side="front",stride=3.3):
        # Low continuous retaining parapet and occasional high carved
        # blocks; top of walkable terrace supported by stone below.
        if side=="front":
            box(F,x0,y0,x1,y0+.54,z,z+.83,DARK,CAP)
            for x in np.arange(x0+.18,x1-1.02,stride):
                box(F,x,y0,x+1.0,y0+.8,z+.83,z+1.86,STONE,CAP)
        elif side=="left":
            box(F,x0,y0,x0+.54,y1,z,z+.83,DARK,CAP)
            for y in np.arange(y0+.12,y1-1.02,stride):
                box(F,x0,y,x0+.8,y+1.,z+.83,z+1.86,STONE,CAP)
    # Continuous interior stronghold perimeter on actual accessible
    # land, set well back from original molten moat's retaining lip.
    # Its only two open gaps are the original rail axes and portals.
    def wallrect(x0,y0,x1,y1,h=8.5):
        world(x0,y0,x1,y1,0,h,STONE,CAP)
        world(x0-.18,y0-.18,x1+.18,y1+.18,0,.7,DARK,CAP)
        world(x0-.20,y0-.20,x1+.20,y1+.20,h-.62,h,TRIM,CAP)
    # west/east continuous perimeter connects all four corner complexes.
    wallrect(-31.6,-35.3,-28.5,35.0,9.0)
    wallrect(40.1,-35.3,43.0,35.0,9.0)
    # The gates are broader than the entire actual rail envelope.
    southgate=7.5;northgate=5.4
    wallrect(-31.6,-35.3,southgate-10.1,-33.5,9.0)
    wallrect(southgate+10.1,-35.3,43.,-33.5,9.0)
    wallrect(-31.6,33.2,northgate-10.1,35.0,9.0)
    wallrect(northgate+10.1,33.2,43.,35.0,9.0)
    # Walkways have real solid decks, continuous side parapets and
    # carved pilasters on the internal faces. Heights vary by annex.
    for F,L in [(Frame(-28.5,-.2,(1,0)),64),(Frame(40.1,-.2,(-1,0)),64)]:
        for x in (-23,-14,-5,5,14,23):buttress(F,x,0,1.65,.68,7.1)
        parapet(F,-L/2,0,L/2,3.1,9.0,"front",4.25)
    def gate(F,name,high):
        # Facade, angular open vault, opposing rear, integral gate towers.
        aperture(F,5.7,6.8,10.0,5.4,14.0,20.4,False)
        for side in (-1,1):
            x=side*8.35
            box(F,x-1.85,-.26,x+1.85,5.8,0,12.7,DARK,CAP)
            band(F,x-2.0,-.44,x+2.0,6.0,1.0,.42)
            band(F,x-2.0,-.44,x+2.0,6.0,11.1,.45)
            crown(F,x-1.9,-.28,x+1.9,5.86,12.7,14.3,.55,STONE,CAP)
            box(F,x-1.37,.27,x+1.37,5.30,14.3,high,STONE,CAP)
            band(F,x-1.52,.12,x+1.52,5.45,high-.6,.6)
            parapet(F,x-1.32,.27,x+1.32,5.3,high,"front",2.2)
            lamp(F,x,0,4.6,.60)
            inset(F,x,.23,high-3.6,.65,1.8,BLACK)
        # A carved dwarven relief instead of a pitched-roof house.
        box(F,-4.4,-.12,4.4,5.6,14.,15.45,DARK,CAP)
        crown(F,-4.4,-.12,4.4,5.6,15.45,17.2,.8,STONE,CAP)
        box(F,-2.5,.5,2.5,5.0,17.2,18.6,STONE,CAP)
        plaque(F,0,12.2,6.2,1.7,name,y=-.30)
        # Bright lamps on the internal facade too, leaving the opening
        # physically tall and clear. Gate is open for existing travel.
        rear=Frame(F.P(0,5.4,0)[0],F.P(0,5.4,0)[1],(-F.nx,-F.ny))
        for x in (-6.8,6.8):lamp(rear,x,0,4.4,.46)
    gate(Frame(southgate,-35.25,(0,-1)),4,17.4)
    gate(Frame(northgate,34.35,(0,1)),4,16.2)
    # Four shop thresholds are within existing marker's 5-ft radius,
    # retain actual PSHOP height/stock/detail. Each is a separate mass
    # with different silhouette, all part of same continuous fortress.
    shops=[]
    def shop(F,w,d,h,idx,variation):
        aperture(F,2.70,3.8,5.65,1.15,h,w,True)
        box(F,-w/2,1.175,w/2,d,0,h,STONE,CAP)
        # Structural sandstone lower footing and a heavy carved lintel.
        for x in (-w*.40,w*.40):
            buttress(F,x,0,1.45,.75,h-.85)
            lamp(F,x*.78,-.13,4.2,.52)
        band(F,-w/2-.18,-.19,w/2+.18,d+.10,h-.72,.62)
        plaque(F,0,7.12,min(w-3.5,7.7),1.82,idx)
        # Same native material language, four different profiles, not
        # repetitive little peaked houses.
        if variation==0:
            crown(F,-w/2,-.03,w/2,d,h,h+1.9,.9,STONE,CAP)
            box(F,-w*.36,1.5,w*.18,d-.7,h+1.9,h+6.8,DARK,CAP)
            band(F,-w*.38,1.32,w*.2,d-.5,h+6.25,.55)
            parapet(F,-w*.33,1.5,w*.16,d-.8,h+6.8,"front",3.4)
            for x in (-w*.24,0):inset(F,x,1.46,h+3.0,.72,2.2,GLOW)
        elif variation==1:
            box(F,-w*.45,1.4,w*.45,d-.45,h,h+3.8,STONE,CAP)
            crown(F,-w*.45,1.4,w*.45,d-.45,h+3.8,h+5.5,.75,DARK,CAP)
            box(F,w*.13,2.4,w*.40,d-.75,h+5.5,h+10.1,STONE,CAP)
            crown(F,w*.13,2.4,w*.40,d-.75,h+10.1,h+11.3,.45,TRIM,CAP)
            for x in (-w*.28,0):inset(F,x,1.38,h+1.3,1.0,1.65,GLOW)
        elif variation==2:
            crown(F,-w/2,-.03,w/2,d,h,h+1.8,.65,STONE,CAP)
            box(F,-w*.28,1.6,w*.30,d-.8,h+1.8,h+7.3,STONE,CAP)
            band(F,-w*.30,1.42,w*.32,d-.6,h+6.75,.55)
            for x in (-w*.15,w*.15):inset(F,x,1.55,h+3.2,.78,2.6,GLOW)
            crown(F,-w*.28,1.6,w*.30,d-.8,h+7.3,h+8.8,.65,DARK,CAP)
        elif variation==3:
            box(F,-w*.45,1.0,w*.45,d-.35,h,h+2.8,STONE,CAP)
            parapet(F,-w*.45,1.0,w*.45,d-.4,h+2.8,"front",3.0)
            box(F,-w*.44,1.55,-w*.12,d-.7,h+2.8,h+8.2,DARK,CAP)
            crown(F,-w*.44,1.55,-w*.12,d-.7,h+8.2,h+9.4,.45,STONE,CAP)
            for x in (w*.03,w*.30):inset(F,x,.97,h+.6,.8,1.5,GLOW)
        shops.append((idx,F.cx,F.cy))
    shop(Frame(-23.,27.8,(1,0)),11.8,8.8,10.5,0,0)
    shop(Frame(35.,28.95,(-1,0)),11.4,8.0,11.0,1,1)
    shop(Frame(35.,-29.5,(-1,0)),10.3,8.0,10.3,2,2)
    shop(Frame(-23.,-29.5,(1,0)),10.3,8.8,10.4,3,3)
    # Massive western forge/ore-processing hall. Side bays open to
    # the interior work yard, rather than a row of miniature houses.
    Forge=Frame(-25.8,0,(1,0))
    box(Forge,-16.0,1.3,15.6,5.75,0,10.1,STONE,CAP)
    # Massive tripartite furnace fascia with inset amber windows.
    for x,w in [(-9.9,5.0),(0.0,6.5),(9.4,4.7)]:
        Q=Frame(Forge.P(x,0,0)[0],Forge.P(x,0,0)[1],(1,0))
        aperture(Q,w*.39,3.8,5.65,1.25,10.1,w+1.9,True)
        inset(Q,0,1.225,1.0,w*.62,3.3,GLOW)
        lamp(Q,-w*.50,-.04,5.2,.42);lamp(Q,w*.50,-.04,5.2,.42)
    for x in [-15.2,-5.6,5.25,15.0]:buttress(Forge,x,0,1.85,1.10,9.1)
    band(Forge,-16.2,-.20,15.8,6.0,9.5,.60)
    box(Forge,-16.,1.35,15.6,5.74,10.10,11.3,DARK,CAP)
    parapet(Forge,-13.6,1.35,15.6,5.74,11.3,"front",4.2)
    # Distinct carved stone furnace towers and taper caps.
    for x,d0,d1,H in [(-10.0,2.,5.55,18.3),(7.3,1.9,5.6,15.9)]:
        box(Forge,x-2.8,d0,x+2.8,d1,11.3,H-1.4,STONE,CAP)
        crown(Forge,x-2.8,d0,x+2.8,d1,H-1.4,H,.65,DARK,CAP)
        for dd in (-1.1,1.1):inset(Forge,x+dd,d0-.04,13.3,.65,1.6,GLOW)
    plaque(Forge,0.,7.5,7.0,1.6,5)
    # Eastern guild/assembly hall is lower, stepped to its wall-side
    # terrace. Its large open dark portals read as carved mountain stone.
    Hall=Frame(35.8,0,(-1,0))
    box(Hall,-15.3,1.2,15.3,7.15,0,8.65,STONE,CAP)
    aperture(Hall,3.45,4.8,6.5,1.1,8.65,13.0,True)
    for x in (-10.8,10.8):
        Q=Frame(Hall.P(x,0,0)[0],Hall.P(x,0,0)[1],(-1,0))
        aperture(Q,2.0,3.2,4.65,1.1,8.65,8.7,True)
        lamp(Q,0,-.07,5.45,.50)
    for x in (-14.4,-6.7,6.7,14.4):buttress(Hall,x,0,1.6,.9,7.7)
    band(Hall,-15.5,-.15,15.5,7.30,8.0,.65)
    box(Hall,-15.3,.4,15.3,7.1,8.65,9.3,DARK,CAP)
    parapet(Hall,-13.1,.35,15.3,7.1,9.3,"front",4.1)
    box(Hall,-6.2,2.15,7.8,7.1,9.3,14.9,STONE,CAP)
    crown(Hall,-6.2,2.15,7.8,7.1,14.9,16.9,.75,DARK,CAP)
    for x in (-3.8,.8,5.2):inset(Hall,x,2.12,11.0,.9,2.2,GLOW)
    plaque(Hall,0.,7.30,7.8,1.5,6)
    # Two substantial side stairways lead up onto the respective wall
    # terraces, preserving a broad open courtyard and original rail.
    # Each step is a solid supported masonry tread, no floating ramp.
    def stair(x0,x1,y0,y1,h,n,ascend=True,base=0.):
        ys=np.linspace(y0,y1,n+1)
        for k in range(n):
            top=base+(h*(k+1)/n if ascend else h*(n-k)/n)
            world(x0,ys[k],x1,ys[k+1],0,top,STONE,CAP)
        # continuous low side curbs stepped with the tread, no clipping.
        for k in range(n):
            top=base+(h*(k+1)/n if ascend else h*(n-k)/n)
            for x in (x0,x1-.25):world(x,ys[k],x+.25,ys[k+1],top,top+.32,DARK,CAP)
    # Compact switchbacks tucked at the ends, not across shop or
    # foundry/guild façades. Two flights with a genuine shared landing.
    stair(27.55,31.05,15.1,23.0,4.65,11,True)
    world(27.55,23.0,35.45,24.15,0,4.65,STONE,CAP)
    stair(31.65,35.45,15.1,23.0,4.65,11,False,4.65)
    world(31.65,13.1,36.5,15.1,0,9.3,STONE,CAP)
    world(27.55,23.9,35.45,24.15,4.65,5.32,DARK,CAP)
    stair(-20.65,-17.15,-23.5,-15.5,5.65,13,False)
    world(-24.60,-24.65,-17.15,-23.5,0,5.65,STONE,CAP)
    stair(-24.60,-21.25,-23.5,-15.5,5.65,13,True,5.65)
    world(-27.5,-15.5,-21.25,-13.6,0,11.3,STONE,CAP)
    world(-24.60,-24.65,-17.15,-24.40,5.65,6.35,DARK,CAP)
    # Low native courtyard paving collars; avoid changing the rail mesh
    # or original chest plinth. Floor slot 0 remains byte-identical.
    for x0,y0,x1,y1 in [(-23,-24,-8,24),(22,-24,28,25),(-7,-31,1.0,-9),(-7,10,0.0,30)]:
        p=[W.P(x0,y0,.035),W.P(x1,y0,.035),W.P(x1,y1,.035),W.P(x0,y1,.035)]
        uvquad(PAVE,p,[(x/10,y/10) for x,y,z in p])
    # Workshop props: wide low stone anvil and ingot table, carved ore
    # bins and coal pile. They live off rail and don't masquerade as
    # loot-enabled chests. Original four CCHEST records untouched.
    def anvil(x,y):
        world(x-1.0,y-.75,x+1.0,y+.75,0,.55,DARK,IRON)
        world(x-.62,y-.48,x+.62,y+.48,.55,1.65,IRON,IRON)
        world(x-1.25,y-.7,x+1.25,y+.7,1.65,2.04,IRON,IRON)
        poly(W,[(x+1.25,y-.60),(x+2.55,y),(x+1.25,y+.60)],1.73,2.03,IRON,IRON)
    anvil(-17.8,-6.0)
    # Ore slab and chunky bronze/steel ore shapes, no additional drops.
    for x,y in [(-20.0,11.5),(25.3,9.0),(25.7,25.0)]:
        world(x-1.9,y-1.5,x+1.9,y+1.5,0,.34,DARK,CAP)
        for dx,dy,h in [(-.95,-.5,.85),(.38,-.67,1.15),(-.15,.55,1.35),(1.0,.65,.70)]:
            crown(W,x+dx-.55,y+dy-.46,x+dx+.55,y+dy+.46,.34,.34+h,.24,BRONZE,IRON)
    # Native decorative props occupy same eight object indices as the
    # removed purple WALL/HOUSE prefabs. All other records and indexes
    # including the four original chests and PSHOPs remain exactly.
    def model(name,slot0,slot1,x,y,z=0,facing=0):
        return srf.Thing(name.encode().ljust(13,b"\0"),((slot0-16)<<4)|(slot1-16),0,facing,
              (round(x*256),round(y*256),round((FLOOR+z)*256)))
    props=[
        model("PILLAR02.DDD",21,20,-1.0,-25.9),model("PILLAR02.DDD",21,20,16.0,-25.9),
        model("PILLAR02.DDD",21,20,-3.0,25.1),model("PILLAR02.DDD",21,20,14.1,25.1),
        model("MINEKT00.DDD",26,27,23.0,15.4,-1.25,0),
        model("HOIST00.DDD",25,26,-16.0,7.0,0,0),
        model("TABLE00.DDD",25,25,-14.4,20.0),
        model("TABLE00.DDD",25,25,25.5,-18.0),
    ]
    room.groups[0][4:12]=props
    # Optional local purely visual resident actors. They use native
    # CLASS_DWARF model/equipment, no drops/dialogue/interaction/attacks.
    residents=[
      (0,-4.5,-27.5,0,64),(0,18.8,-27.5,0,64),
      (1,-18.0,-9.1,0,64),(2,24.0,20.0,0,192),
      (3,-14.4,24.1,0,192),(4,25.5,-22.5,0,64),
      (5,-14.3,-26.8,0,128),(6,24.0,-3.7,0,64),
      (0,-6.5,27.0,0,192),(0,17.5,27.0,0,192)]
    for role,x,y,z,face in residents:
        room.groups[0].append(srf.Thing(b"CDWFTOWN.RUN".ljust(13,b"\0"),248+role,2,face,
                    (round(x*256),round(y*256),round((FLOOR+z)*256))))
    room=B.finish()
    assert room.head==old.head and room.walls==old.walls
    for i in (0,4,5,14,15,28,31):assert np.array_equal(room.tris[i],old.tris[i])
    for i in range(26):
        if 4<=i<12:continue
        assert room.groups[0][i].pack()==old.groups[0][i].pack(),i
    assert len(room.groups[0])==36
    assert len(room.verts)<65535 and room.triangles()<18000
    assert np.array_equal(room.minimap,old.minimap)
    return room,dict(shops=shops,original_records=26,original_interactive_records_unchanged=8,native_decorative_replacements=8,residents=residents,triangles=room.triangles(),vertices=len(room.verts),moat_rails="exact native triangles")

from PIL import Image,ImageDraw,ImageOps,ImageEnhance
import numpy as np,io,math
def img(name):return Image.open(io.BytesIO(archive.read(name))).convert("RGBA")
def jpg(im):
 b=io.BytesIO();im.convert("RGB").save(b,"JPEG",quality=96,subsampling=0);return b.getvalue()
def native(name):
 im=img(name+".PCX");px=np.array(im)
 px[(px[:,:,0]>225)&(px[:,:,1]<35)&(px[:,:,2]>225),3]=0
 return Image.fromarray(px,"RGBA")
font=None
def title(im,txt,cx,cy,w,h=27,step=18):
 glyphs=[]
 for ch in txt:
  cp=ord(ch);x=(cp%16)*16;y=(cp//16)*16
  glyphs.append(font.crop((x,y,x+16,y+16)).resize((step+1,h),Image.Resampling.NEAREST))
 x=int(cx-(len(glyphs)*step+1)/2);y=int(cy-h/2)
 for i,g in enumerate(glyphs):im.alpha_composite(g,(x+i*step,y))

def materials():
    # Recolor authentic native SoulFu brick/cobble surfaces, retaining
    # drawn grout, contours, irregular highlights, and original assets.
    def tint(name,lo,hi,mid=None):
        gray=ImageOps.grayscale(img(name))
        if mid is None:return jpg(ImageOps.colorize(gray,lo,hi))
        return jpg(ImageOps.colorize(gray,lo,hi,mid,midpoint=118))
    t={}
    t["DWFSTON.JPG"]=tint("MPWL03A.JPG",(28,27,25),(194,177,148),(103,94,83))
    t["DWFCAP.JPG"]=tint("MPFL09A.JPG",(31,29,26),(167,153,129),(96,86,72))
    t["DWFDARK.JPG"]=tint("MPWL05A.JPG",(22,20,18),(131,114,90),(69,60,49))
    t["DWFTRIM.JPG"]=tint("MPWL04A.JPG",(29,24,19),(194,158,103),(111,85,55))
    t["DWFFLOR.JPG"]=tint("MPFL07A.JPG",(38,34,30),(164,151,127),(101,91,78))
    t["DWFBRNZ.JPG"]=tint("MPFL07A.JPG",(35,23,15),(225,174,90),(139,90,45))
    t["DWFIRON.JPG"]=tint("DSTEEL.JPG",(25,25,24),(194,195,186),(88,95,94))
    t["DWFWOOD.JPG"]=tint("KZSMWOOD.JPG",(35,21,12),(144,102,59),(85,54,31))
    t["DWFBLCK.JPG"]=jpg(Image.new("RGB",(64,64),(2,2,2)))
    # Native flame artwork appears behind dark carved recesses/lanterns.
    f=img("FIRE2.JPG").resize((128,128),Image.Resampling.NEAREST)
    t["DWFLAMP.JPG"]=jpg(f)
    im=Image.new("RGBA",(512,512),(30,23,17,255));d=ImageDraw.Draw(im)
    labels=["SUPPLIES","WEAPONS","ARMOR","RECRUIT","FORTRESS","FOUNDRY","HALL","MINES"]
    icons=["=IHEAL","=IPICK","=IBODY4","=IDHUMAN","=IHELM4","=IHAMMER","=IGOLD","=IPICK"]
    accents=[(94,117,76),(164,90,47),(94,125,151),(128,92,104),(175,133,61),(179,90,37),(113,113,96),(106,84,58)]
    stone=Image.open(io.BytesIO(t["DWFDARK.JPG"])).convert("RGBA").resize((248,76),Image.Resampling.BILINEAR)
    for i,(label,icon,col) in enumerate(zip(labels,icons,accents)):
        x=(i%2)*256;y=(i//2)*128
        im.alpha_composite(stone,(x+4,y+26))
        d.rounded_rectangle((x+4,y+26,x+251,y+101),5,outline=(18,15,13),width=5)
        d.rounded_rectangle((x+9,y+31,x+246,y+96),4,outline=(210,160,83),width=3)
        d.rounded_rectangle((x+14,y+36,x+241,y+91),3,outline=col,width=2)
        ico=native(icon).resize((54,54),Image.Resampling.NEAREST)
        im.alpha_composite(ico,(x+16,y+37))
        d.line((x+77,y+36,x+77,y+91),fill=(174,136,76),width=2)
        title(im,label,x+159,y+64,160,28,17 if len(label)>7 else 18)
        for xx in (x+13,x+242):
            for yy in (y+33,y+94):d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=(103,71,36),outline=(20,15,13))
    t["DWFSIGN.JPG"]=jpg(im)
    return t


def main():
    import argparse,hashlib,json
    from pathlib import Path
    from sfpipe import sdf,srf
    parser=argparse.ArgumentParser(description="Reproduce isolated Dwarf native fortress concept from exact original map and textures")
    parser.add_argument("--source",required=True);parser.add_argument("--out",required=True);parser.add_argument("--texture-source",help="Optional authorized earlier native asset folder/SDF containing approved KZSMWOOD.JPG")
    args=parser.parse_args()
    global archive,font
    archive=sdf.open_source(args.source)
    raw=archive.read("MINESTN0.SRF")
    if args.texture_source:archive=sdf.open_source(args.texture_source)
    font=native("=ASCII")
    assert hashlib.sha256(raw).hexdigest()=="27eea88daf5df7fdbd5fce49ece3012cdb91f260d3d20345a1b1ba75a70d5217"
    old=srf.decode(raw,"MINESTN0.SRF")
    room,stats=design(old,srf)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/"MINESTN0.SRF").write_bytes(srf.encode(room))
    for name,data in materials().items():(out/name).write_bytes(data)
    print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
