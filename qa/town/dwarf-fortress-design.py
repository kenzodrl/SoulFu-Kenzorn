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
    for slot,name in ((1,"DWFROCK"),(2,"MPCP08D"),(3,"DWFROCK")):
        mat(slot,name,old.flags[slot])
    for slot,name,flag in ((STONE,"DWFSTON",0),(CAP,"DWFCAP",0),(DARK,"DWFDARK",0),
        (TRIM,"DWFTRIM",3),(PAVE,"DWFCOUR",1),(BLACK,"DWFBLCK",3),
        (SIGN,"DWFSIGN",3),(GLOW,"DWFLAMP",3),(BRONZE,"DWFBRNZ",0),(IRON,"DWFIRON",0),
        (21,"DWFSTON",0),(25,"DWFWOOD",2),(26,"DWFIRON",0),(27,"DWFBRNZ",0)):
        mat(slot,name,flag)
    # UV scales follow native stone blocks. For sloped and vertical
    # cuts, use real length so faces never stretch into huge rectangles.
    def uvquad(slot,p,uv=None,double=False):
        if uv is None:
            a=np.asarray(p[0]);d=np.asarray(p[1])-a;e=np.asarray(p[-1])-a
            scale=12. if slot in (STONE,CAP,DARK) else 8.
            du=np.linalg.norm(d)/scale;dv=np.linalg.norm(e)/scale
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
    def aperture(F,half,vertical,crownz,d,top,w,black=False,lettering=False):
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
                    if lettering and q==head and pp is a:continue
                    u=[(q[j][0]/8,q[j][1]/8) for j in (0,i,i+1)]
                    B.tri(STONE,[pp[j] for j in (0,i,i+1)],u)
                    B.tri(STONE,[pp[j] for j in (i+1,i,0)],u[::-1])
            for i in range(len(q)):
                j=(i+1)%len(q);uvquad(STONE,[a[i],a[j],b[j],b[i]],double=True)
        for q in (left,right,head):prism(q)
        if lettering:engraved_header(F,-w/2,w/2,crownz,top)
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

    # Every outer masonry foundation follows the original DRY inner lip
    # of the molten moat. Nothing projects beyond the native island.
    # Native vertices 195..288 are the unbroken dry polygon CCW.
    center=np.asarray((5.,1.))
    dry=old.verts[np.arange(195,289,3),:2]/256.
    def insetpoint(p,dist):
        v=center-np.asarray(p);return np.asarray(p)+v/np.linalg.norm(v)*dist
    def lerp(a,b,t):return a+(b-a)*t
    def quadcell(a,b,outer,inner):
        return [insetpoint(a,outer),insetpoint(b,outer),insetpoint(b,inner),insetpoint(a,inner)]
    def cell(a,b,outer,inner,h0,h1,wall=STONE,top=CAP):
        poly(W,[tuple(p) for p in quadcell(a,b,outer,inner)],h0,h1,wall,top)
    def edgeparts(a,b):
        # Wall cut only at actual opposing original rail axes. Door
        # stone mass connects both shoulders, preserving the whole rail.
        if (a[1]>35 and b[1]>35) or (a[1]<-35 and b[1]<-35):
            c=5.4 if a[1]>0 else 7.5;lo,hi=c-9.8,c+9.8
            ts=[0.,1.]
            if abs(b[0]-a[0])>1e-6:
                for k in (lo,hi):
                    t=(k-a[0])/(b[0]-a[0])
                    if 0<t<1:ts.append(t)
            ts=sorted(ts)
            return [(lerp(a,b,u),lerp(a,b,v)) for u,v in zip(ts,ts[1:])
                    if not lo<(lerp(a,b,(u+v)/2.))[0]<hi]
        return [(a,b)]
    edges=[]
    for i,a in enumerate(dry):
        b=dry[(i+1)%len(dry)]
        for aa,bb in edgeparts(a,b):
            edges.append((aa,bb))
            # Grounded retaining wall, shaped plan and broad real solid
            # parapet crown; note every footprint starts inside the lip.
            cell(aa,bb,.16,5.7,0,14.0,STONE,CAP)
            cell(aa,bb,.08,6.25,0,1.35,DARK,CAP)
            cell(aa,bb,.12,6.1,3.1,3.55,TRIM,CAP)
            cell(aa,bb,.12,6.1,11.5,12.05,TRIM,CAP)
            cell(aa,bb,.12,6.28,13.40,14.0,DARK,CAP)
            # Wall walk roof is continuous, with a low carved edge and
            # staggered battlements above the original moat.
            cell(aa,bb,.2,1.4,14.0,15.25,DARK,CAP)
            l=np.linalg.norm(bb-aa)
            n=max(1,int(l/4.2))
            for k in range(n):
                u=(k+.09)/n;v=(k+.51)/n
                cell(lerp(aa,bb,u),lerp(aa,bb,v),.23,1.60,15.25,17.0,STONE,CAP)
    # Different silhouettes emerge from the same masonry, rather than
    # pasted house prefabs. Carved vertical gemstone accents and
    # geometric gold-inlaid friezes belong to the fantasy Dwarves.
    ENGR=24
    mat(ENGR,"DWFENGR",3)
    def frieze(F,x0,x1,y,z,h=.85):
        p=[F.P(x0,y,z),F.P(x1,y,z),F.P(x1,y,z+h),F.P(x0,y,z+h)]
        uvquad(ENGR,p,[(0,1),((x1-x0)/4,1),((x1-x0)/4,0),(0,0)],True)
    def pilaster(F,x,y,w,d,h,base=0):
        box(F,x-w*.68,y-d,x+w*.68,y+.07,base,base+1.0,DARK,CAP)
        box(F,x-w*.52,y-d*.82,x+w*.52,y+.06,base+1.0,h-2.8,STONE,CAP)
        box(F,x-w*.67,y-d*.99,x+w*.67,y+.08,h-2.8,h-1.7,DARK,CAP)
        crown(F,x-w*.73,y-d*1.07,x+w*.73,y+.11,h-1.7,h,.32,DARK,CAP)
        frieze(F,x-w*.60,x+w*.60,y-d*1.02,h-2.6,.65)
    def slit(F,x,y,z,w,h,slot=GLOW):
        # Deep-black reveal frame around the luminous slit.
        box(F,x-w*.67,y-.14,x+w*.67,y+.10,z-.12,z+h+.12,DARK,CAP)
        inset(F,x,y-.159,z,w,h,slot)
    def shield(F,x,y,z,w,h):
        # A stylized stone/metal carved ancestral dwarf crest: hexagonal
        # face, angular frame and gold stripe. Pure decor.
        q=[(-.5,0),(.5,0),(.58,.6),(.32,1),(-.32,1),(-.58,.6)]
        for j in range(1,len(q)-1):
            p=[F.P(x+q[i][0]*w,y,z+q[i][1]*h)for i in (0,j,j+1)]
            B.tri(BRONZE,p,[(q[i][0]+.5,1-q[i][1])for i in (0,j,j+1)])
            B.tri(BRONZE,p[::-1],[(q[i][0]+.5,1-q[i][1])for i in (j+1,j,0)])
        inset(F,x,y-.025,z+.16*h,.23*w,.68*h,DARK)
    # Negative lettering cut into the gate lintel: the front stone face
    # is rebuilt around the glyph strokes, with recessed bottoms and
    # bevelled sidewalls. There is no separate sign or overlay.
    def engraved_header(F,x0,x1,z0,z1):
        glyphs={
          'F':["11111","10000","10000","11110","10000","10000","10000"],
          'O':["01110","11011","10001","10001","10001","11011","01110"],
          'R':["11110","10001","10001","11110","10100","10010","10001"],
          'T':["11111","00100","00100","00100","00100","00100","00100"],
          'E':["11111","10000","10000","11110","10000","10000","11111"],
          'S':["01111","10000","10000","01110","00001","00001","11110"]}
        rows=["0".join(glyphs[c][j] for c in "FORTRESS")[::-1]for j in range(7)]
        dx=.285;dz=.43;L=len(rows[0])*dx;left=-L/2;bottom=13.72
        def stoneface(a,b,c,d,y=0,slot=STONE):
            p=[F.P(a,y,c),F.P(b,y,c),F.P(b,y,d),F.P(a,y,d)]
            uvquad(slot,p,[(a/8,c/8),(b/8,c/8),(b/8,d/8),(a/8,d/8)],True)
        stoneface(x0,x1,z0,bottom)
        stoneface(x0,x1,bottom+7*dz,z1)
        stoneface(x0,left,bottom,bottom+7*dz);stoneface(left+L,x1,bottom,bottom+7*dz)
        for j,row in enumerate(rows):
            z=bottom+(6-j)*dz
            for i,c in enumerate(row):
                a=left+i*dx;b=a+dx
                if c=='0':stoneface(a,b,z,z+dz);continue
                stoneface(a,b,z,z+dz,.16,23)
                # Side faces only where stone borders a cut, not hidden
                # seams between adjoining cells of the same letter.
                for edge,visible in [
                  ((a,z,a,z+dz),i==0 or row[i-1]=='0'),
                  ((b,z,b,z+dz),i==len(row)-1 or row[i+1]=='0'),
                  ((a,z,b,z),j==6 or rows[j+1][i]=='0'),
                  ((a,z+dz,b,z+dz),j==0 or rows[j-1][i]=='0')]:
                    if visible:
                        u,v,p,q=edge
                        uvquad(CAP,[F.P(u,0,v),F.P(p,0,q),F.P(p,.16,q),F.P(u,.16,v)],double=True)
    def gate(F,name,high):
        # Epic recessed chamfered vault above native rails, ascending
        # shoulders and huge carved crest. Twin gatehouses rise from
        # the curtain wall; no closed gate is added to existing travel.
        aperture(F,6.25,8.25,12.0,7.4,19.2,21.0,False,True)
        for side in (-1,1):
            x=side*8.9
            box(F,x-2.1,.02,x+2.1,7.5,0,18.7,DARK,CAP)
            band(F,x-2.20,-.09,x+2.20,7.5,2.1,.60)
            pilaster(F,x,0,1.75,1.15,18.35)
            crown(F,x-2.1,.05,x+2.1,7.6,18.7,21.3,.58,STONE,CAP)
            box(F,x-1.52,.66,x+1.52,6.93,21.3,high-3.0,STONE,CAP)
            band(F,x-1.69,.49,x+1.69,7.10,high-5.7,.52)
            slit(F,x,.64,high-7.9,.95,2.0)
            crown(F,x-1.58,.60,x+1.58,7.,high-3.0,high-1.3,.36,DARK,CAP)
            box(F,x-1.22,.95,x+1.22,6.65,high-1.3,high,STONE,CAP)
            lamp(F,x*.84,-.12,7.0,.65)
        box(F,-5.4,.03,5.4,7.4,19.2,21.0,DARK,CAP)
        crown(F,-5.4,.03,5.4,7.4,21.0,24.2,.85,STONE,CAP)
        box(F,-4.15,.88,4.15,6.55,24.2,27.7,STONE,CAP)
        crown(F,-4.15,.88,4.15,6.55,27.7,29.9,.73,DARK,CAP)
        shield(F,0,.83,24.7,3.25,2.25)
        frieze(F,-6.1,6.1,-.06,18.2,.70)
        rear=Frame(F.P(0,7.4,0)[0],F.P(0,7.4,0)[1],(-F.nx,-F.ny))
        for x in (-8.3,8.3):lamp(rear,x,-.01,6.2,.62)
        frieze(rear,-6.0,6.0,-.05,18.1,.78)
    # Start slightly inland so bases are supported by exact original
    # polygon rather than the lava. Wall shoulders overlap vault sides.
    gate(Frame(7.5,-36.25,(0,-1)),4,31.3)
    gate(Frame(5.4,36.20,(0,1)),4,29.7)
    shops=[]
    def shop(F,w,d,idx,variation):
        # A genuine black chamfered threshold and bulky stone lintel;
        # marker radius and portal center are exactly the prior candidate.
        h=12.75
        aperture(F,2.7,4.3,6.0,1.15,h,w,True)
        box(F,-w/2,1.175,w/2,d,0,h,STONE,CAP)
        for x in (-w*.38,w*.38):
            pilaster(F,x,0,1.65,1.05,h)
            lamp(F,x*.90,-.18,5.1,.48)
        band(F,-w/2-.03,-.10,w/2+.03,d,h-.68,.68,DARK)
        frieze(F,-w*.45,w*.45,-.18,10.68,.78)
        plaque(F,0,8.0,min(w-3.1,7.6),1.85,idx)
        # Stepped individual profiles. Broad stone bases enter the
        # wall walk behind each store, and upper buildings sit on
        # connected foundations, not freestanding repeated houses.
        if variation==0: # supplies, broad terraced vaulted storehouse
            crown(F,-w/2,.04,w/2,d,12.75,15.3,.68,STONE,CAP)
            box(F,-w*.37,1.55,w*.32,d-.5,15.3,23.9,STONE,CAP)
            for x in (-w*.23,0,w*.19):
                slit(F,x,1.5,18.2,.75,2.5)
            frieze(F,-w*.36,w*.31,1.40,22.1,.78)
            crown(F,-w*.37,1.55,w*.32,d-.5,23.9,26.5,.82,DARK,CAP)
            box(F,-w*.28,2.35,w*.23,d-1.3,26.5,28.3,STONE,CAP)
            parapet(F,-w*.26,2.35,w*.21,d-1.4,28.3,"front",3.2)
        elif variation==1: # weapons, high asymmetric tower, huge forge-like buttress
            box(F,-w*.44,1.25,w*.43,d-.36,12.75,19.1,STONE,CAP)
            slit(F,-w*.22,1.2,15.6,1.1,2.30)
            crown(F,-w*.44,1.25,w*.43,d-.36,19.1,21.85,.75,DARK,CAP)
            box(F,-w*.13,2.15,w*.37,d-.95,21.85,30.7,STONE,CAP)
            for x in (w*.01,w*.23):slit(F,x,2.12,25.3,.60,2.5)
            frieze(F,-w*.13,w*.37,2.06,29.1,.75)
            crown(F,-w*.13,2.15,w*.37,d-.95,30.7,33.3,.58,DARK,CAP)
            box(F,-w*.04,2.73,w*.28,d-1.53,33.3,35.0,STONE,CAP)
        elif variation==2: # armor, great symmetrical stepped armory
            crown(F,-w/2,.03,w/2,d,12.75,16.4,.62,STONE,CAP)
            box(F,-w*.36,1.4,w*.36,d-.7,16.4,26.9,STONE,CAP)
            for x in (-w*.21,w*.21):slit(F,x,1.36,20.,.82,3.2)
            shield(F,0,1.335,20.2,2.6,2.9)
            frieze(F,-w*.36,w*.36,1.28,25.1,.80)
            crown(F,-w*.36,1.4,w*.36,d-.7,26.9,29.7,.9,DARK,CAP)
            crown(F,-w*.27,2.3,w*.27,d-1.6,29.7,31.8,.65,STONE,CAP)
        elif variation==3: # recruit, asymmetric watch gallery and carved square keep
            box(F,-w*.45,1.0,w*.45,d-.50,12.75,18.8,STONE,CAP)
            for x in (-w*.23,w*.23):slit(F,x,.94,15.1,1.10,2.55)
            frieze(F,-w*.45,w*.45,.92,17.3,.75)
            parapet(F,-w*.44,1.0,w*.44,d-.53,18.8,"front",2.5)
            box(F,-w*.43,2.05,-w*.06,d-.90,18.8,28.8,DARK,CAP)
            slit(F,-w*.245,2.02,24.5,.7,2.4)
            crown(F,-w*.43,2.05,-w*.06,d-.9,28.8,31.2,.48,STONE,CAP)
            box(F,-w*.38,2.55,-w*.11,d-1.39,31.2,32.8,STONE,CAP)
        shops.append((idx,F.cx,F.cy))
    shop(Frame(-23.,27.8,(1,0)),11.8,10.45,0,0)
    shop(Frame(35.,28.95,(-1,0)),11.4,7.65,1,1)
    shop(Frame(35.,-29.5,(-1,0)),10.3,10.1,2,2)
    shop(Frame(-23.,-29.5,(1,0)),10.3,12.6,3,3)

    # WEST: a huge ancestral foundry carved into the same wall foot.
    # Broad monumental pilasters, ember bays and thick stepped crown.
    Forge=Frame(-25.8,0,(1,0))
    box(Forge,-15.6,1.3,15.6,9.25,0,14.0,STONE,CAP)
    for x,w in [(-10.0,5.0),(0.,6.7),(10.0,5.0)]:
        Q=Frame(*Forge.P(x,0,0)[:2],(1,0))
        aperture(Q,w*.39,4.35,6.8,1.25,14.,w+1.55,True)
        inset(Q,0,1.225,1.0,w*.62,4.15,GLOW)
        # Visible flame beyond the geometric voussoirs.
        lamp(Q,-w*.52,-.07,7.1,.43);lamp(Q,w*.52,-.07,7.1,.43)
    for x in (-14.8,-5.8,5.8,14.8):pilaster(Forge,x,0,1.8,1.45,14.)
    frieze(Forge,-15.2,15.2,-.17,12.60,.8)
    band(Forge,-15.9,-.1,15.9,9.3,13.32,.68,DARK)
    parapet(Forge,-15.6,0,15.6,9.25,14.0,"front",4.2)
    # Central vaulted foundry clerestory set back from accessible
    # gallery. Two stout vented tower stacks each have actual mass.
    box(Forge,-5.25,3.45,5.25,9.,14.,21.1,STONE,CAP)
    for x in (-3.15,0,3.15):slit(Forge,x,3.37,17.1,.83,2.6)
    frieze(Forge,-5.25,5.25,3.31,19.95,.7)
    crown(Forge,-5.25,3.45,5.25,9.,21.1,23.95,.82,DARK,CAP)
    for x,H,d0,d1 in [(-10.8,34.5,3.0,9.1),(10.4,29.1,3.,9.0)]:
        box(Forge,x-3.1,d0,x+3.1,d1,14.,H-4.0,STONE,CAP)
        for yy in (x-1.38,x+1.38):slit(Forge,yy,d0-.06,H-9.4,.79,3.0)
        frieze(Forge,x-3.12,x+3.12,d0-.12,H-5.1,.75)
        crown(Forge,x-3.1,d0,x+3.1,d1,H-4.0,H-1.5,.63,DARK,CAP)
        box(Forge,x-2.45,d0+.64,x+2.45,d1-.64,H-1.5,H,STONE,CAP)
        for xx in (x-1.32,x+1.32):slit(Forge,xx,d0+.60,H-1.25,.56,.85,BLACK)
    plaque(Forge,0,9.2,7.6,1.82,5)

    # EAST: grand medieval guild/assembly hall with colonnade and a
    # central tower connected into the limestone ring.
    Hall=Frame(34.,0,(-1,0))
    box(Hall,-15.0,1.25,15.,8.45,0,14.,STONE,CAP)
    aperture(Hall,4.45,6.1,8.6,1.2,14.,12.6,True)
    for x in (-10.5,10.5):
        Q=Frame(*Hall.P(x,0,0)[:2],(-1,0))
        aperture(Q,2.4,4.15,6.0,1.15,14.,8.9,True)
        slit(Q,0,-.07,8.9,.89,2.5)
    for x in (-14.3,-6.9,6.9,14.3):pilaster(Hall,x,0,1.72,1.15,14.)
    frieze(Hall,-14.75,14.75,-.18,12.62,.83)
    band(Hall,-15.15,-.12,15.15,8.48,13.35,.65,DARK)
    parapet(Hall,-15.,.05,15.,8.45,14.,"front",4.)
    # Set-back lower flanks connect into two different vertical keeps.
    for x0,x1,H in [(-14.65,-6.5,27.3),(6.7,14.65,25.1)]:
        box(Hall,x0,3.65,x1,8.23,14.,H-2.7,STONE,CAP)
        for x in (x0+2.15,x1-2.15):slit(Hall,x,3.60,H-7.6,.64,2.8)
        frieze(Hall,x0,x1,3.55,H-4.1,.7)
        crown(Hall,x0,3.65,x1,8.23,H-2.7,H,.69,DARK,CAP)
    box(Hall,-5.9,3.1,5.9,8.4,14.,29.0,STONE,CAP)
    for x in (-3.65,0,3.65):slit(Hall,x,3.05,21.2,1.05,4.)
    pilaster(Hall,-4.8,3.1,1.65,.63,29.0,14.)
    pilaster(Hall,4.8,3.1,1.65,.63,29.0,14.)
    frieze(Hall,-5.9,5.9,2.98,27.4,.86)
    crown(Hall,-5.9,3.10,5.9,8.4,29.0,32.6,.77,DARK,CAP)
    box(Hall,-5.05,3.92,5.05,7.57,32.6,35.2,STONE,CAP)
    crown(Hall,-5.05,3.92,5.05,7.57,35.2,38.15,.70,DARK,CAP)
    shield(Hall,0,3.86,33.1,3.35,1.65)
    plaque(Hall,0,10.4,7.8,1.85,6)

    # Sculpted Dwarf ancestor statues. Angular stone helmets, broad
    # shoulders, layered beard, blocky boots, no new NPC or mechanics.
    # They sit on supported plinths attached to the guild's pilasters.
    def relief(F,x,y,z,w,h,outline,matl,thick=.5):
        q=[F.P(x+u*w,y,z+v*h) for u,v in outline]
        r=[F.P(x+u*w,y+thick,z+v*h) for u,v in outline]
        for j in range(1,len(q)-1):
            ids=(0,j,j+1);uv=[(outline[i][0]+.5,1-outline[i][1])for i in ids]
            B.tri(matl,[q[i]for i in ids],uv)
            B.tri(matl,[q[i]for i in ids[::-1]],uv[::-1])
        for j in range(len(q)):
            k=(j+1)%len(q);uvquad(matl,[q[j],q[k],r[k],r[j]],double=True)
    def ancestor(F,x,y):
        box(F,x-2.2,y-2.65,x+2.2,y+.10,0,1.1,DARK,CAP)
        crown(F,x-2.2,y-2.65,x+2.2,y+.10,1.1,1.65,.24,TRIM,CAP)
        for k in (-.93,.93):
            box(F,x+k-.73,y-2.02,x+k+.73,y-.02,1.65,3.85,DARK,CAP)
            box(F,x+k-.84,y-2.20,x+k+.84,y-.12,1.65,2.25,CAP,CAP)
        # Connected chest, shoulders, arms and belt cut in stone.
        relief(F,x,y-1.45,3.85,4.5,4.15,[(-.34,0),(.34,0),(.5,.72),(.31,1),(-.31,1),(-.5,.72)],CAP,1.4)
        for k in (-1,1):
            box(F,x+k*1.75-.52,y-1.86,x+k*1.75+.52,y-.08,3.65,6.96,STONE,CAP)
            box(F,x+k*1.80-.60,y-2.00,x+k*1.80+.60,y-.12,3.35,4.12,DARK,CAP)
        box(F,x-1.43,y-1.80,x+1.43,y-.06,4.14,4.58,TRIM,CAP)
        # Face/hood, helmet shoulder, separate angular beard and brow.
        relief(F,x,y-1.74,7.45,2.84,2.96,[(-.42,0),(.42,0),(.5,.60),(.34,.90),(0,1),(-.34,.90),(-.5,.60)],STONE,.95)
        relief(F,x,y-2.03,8.92,3.08,1.32,[(-.5,0),(.5,0),(.44,.63),(.24,1),(-.24,1),(-.44,.63)],CAP,.94)
        relief(F,x,y-2.09,6.05,2.32,2.35,[(-.44,1),(.44,1),(.46,.69),(.29,.35),(0,0),(-.29,.35),(-.46,.69)],DARK,.44)
        for k in (-.57,.57):inset(F,x+k,y-2.12,8.38,.45,.19,BLACK)
        box(F,x-.22,y-2.26,x+.22,y-1.75,8.04,8.54,CAP,CAP)
        # Carved bronze belt buckle and beard seam.
        inset(F,x,y-1.82,4.25,.71,.27,BRONZE)
        inset(F,x,y-2.115,6.55,.16,1.30,TRIM)
    for x in (-6.92,6.92):ancestor(Hall,x,-.95)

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
    # End-bay switchbacks, with solid platforms that align with the
    # perimeter-linked 14-ft galleries. Keep storefront thresholds clear.
    stair(26.5,30.,12.8,23.0,7.,18,True)
    world(26.5,23.,34.0,24.25,0,7.,STONE,CAP)
    stair(30.5,34.,12.8,23.,7.,18,False,7.)
    world(30.5,10.8,34.3,12.8,0,14.,STONE,CAP)
    world(26.5,24.0,34.,24.25,7.,7.8,DARK,CAP)
    stair(-20.2,-16.7,-24.,-13.1,7.,18,False)
    world(-24.1,-25.2,-16.7,-24.,0,7.,STONE,CAP)
    stair(-24.1,-20.7,-24.,-13.1,7.,18,True,7.)
    world(-26.4,-13.1,-20.7,-11.8,0,14.,STONE,CAP)
    world(-24.1,-25.2,-16.7,-24.95,7.,7.8,DARK,CAP)
    # One continuous worked-stone courtyard throughout the interior
    # of the fortress. The native ground and rail collision geometry
    # are byte-identical below; the visual paving has a slight height
    # (+0.285 native units), with a shallow stone bevel to the exact
    # original railway bed (+0.203125). Nothing intrudes on the rails.
    PAVE_Z=.285
    RAIL_Z=.203125
    BORDER=.70
    def area2(poly):
        return float(sum(np.cross(np.asarray(a),np.asarray(b)) for a,b in zip(poly,poly[1:]+poly[:1])))
    def ccw(poly):
        poly=[np.asarray(p,dtype=float) for p in poly]
        return poly if area2(poly)>0 else poly[::-1]
    def clean(poly):
        result=[]
        for p in poly:
            if not result or np.linalg.norm(p-result[-1])>.00001:result.append(p)
        if len(result)>1 and np.linalg.norm(result[0]-result[-1])<.00001:result.pop()
        return result if len(result)>=3 and abs(area2(result))>.00002 else []
    def halfplane(poly,a,b,inside=True):
        if not poly:return []
        e=np.asarray(b)-a
        def sd(p):return float(e[0]*(p[1]-a[1])-e[1]*(p[0]-a[0]))*(1 if inside else -1)
        out=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            vp,vq=sd(p),sd(q);pin=vp>=-1.e-7;qin=vq>=-1.e-7
            if pin:out.append(p)
            if pin!=qin:
                t=vp/(vp-vq)
                out.append(p+(q-p)*t)
        return clean(out)
    def intersect(poly,clip):
        remaining=poly
        for a,b in zip(clip,clip[1:]+clip[:1]):
            remaining=halfplane(remaining,a,b,True)
            if not remaining:break
        return remaining
    def difference(poly,clip):
        # Subtract one convex bed segment by decomposing the
        # surrounding part into convex fragments; the fragments
        # meet at identical boundaries and need no overlay patches.
        remaining=poly;out=[]
        for a,b in zip(clip,clip[1:]+clip[:1]):
            q=halfplane(remaining,a,b,False)
            if q:out.append(q)
            remaining=halfplane(remaining,a,b,True)
            if not remaining:break
        return out
    # Native rail shoulders, taken directly from room vertices rather
    # than an approximated path. Both sides widen horizontally by the
    # same width, following the original curving centre alignment.
    rails_l=old.verts[np.arange(24,135,10),:2]/256.
    rails_r=old.verts[np.arange(25,136,10),:2]/256.
    normal=rails_r-rails_l;normal/=np.linalg.norm(normal,axis=1)[:,None]
    edge_l=rails_l-normal*BORDER;edge_r=rails_r+normal*BORDER
    railcorr=[ccw([edge_l[k],edge_r[k],edge_r[k+1],edge_l[k+1]]) for k in range(len(rails_l)-1)]
    dry_id={int(i) for i in np.arange(195,289,3)}
    def supported_xy(index):
        p=old.verts[index,:2]/256.
        if int(index) in dry_id:
            delta=center-p
            return p+delta/np.linalg.norm(delta)*.025
        return p
    def paver_uv(p):return (.083*p[0]+.018*p[1],.084*p[1]-.017*p[0])
    def pave_poly(poly,z,slot=PAVE):
        if not poly:return
        p=[(float(q[0]),float(q[1]),float(z(q) if callable(z) else z))for q in poly]
        for k in range(1,len(p)-1):
            ids=(0,k,k+1);B.tri(slot,[p[i] for i in ids],[paver_uv(p[i]) for i in ids])
    # The exact native dry inner mesh (not the external dry ring nor
    # the lava) provides all support. Hairline seams between original
    # triangles are avoided because neighbouring vertices coincide.
    yard=[]
    for tri in old.tris[0][49:81]:
        q=ccw([supported_xy(int(j))for j in tri[:,0]]);yard.append(q)
        parts=[q]
        for c in railcorr:
            nxt=[]
            for p in parts:
                if not intersect(p,c):nxt.append(p)
                else:nxt.extend(difference(p,c))
            parts=nxt
        for p in parts:pave_poly(p,FLOOR+PAVE_Z)
    # The rail bed remains fully visible at original elevation.
    # A continuous stone bevel borders it on both sides; the bevel
    # connects to the pavement rather than isolated sidewalk strips.
    for inner,outer in ((rails_l,edge_l),(rails_r,edge_r)):
        for k in range(len(inner)-1):
            a,b=inner[k],inner[k+1]
            aa,bb=outer[k],outer[k+1]
            q=ccw([a,b,bb,aa]);v=b-a;den=float(np.linalg.norm(v))
            n=(aa-a+bb-b)*.5
            def edge_height(p):
                d=abs(float(v[0]*(p[1]-a[1])-v[1]*(p[0]-a[0])))/den
                # Small subtle change in level, no vertical step or
                # added obstacle near the original rail corridor.
                f=min(1.,max(0.,d/BORDER))
                return FLOOR+RAIL_Z+(PAVE_Z-RAIL_Z)*f
            for y in yard:
                clip=intersect(q,y)
                if clip:pave_poly(clip,edge_height,CAP)
    # Continue the same paved stone material across the original
    # elevated central platform without moving chests or respawn.
    for tri in old.tris[0][81:]:
        p=old.verts[tri[:,0]]/256.
        B.tri(PAVE,[tuple(q+np.array((0,0,.018)))for q in p],
              [paver_uv(q)for q in p])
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

    # Natural cavern envelope. Retain the original cave wall chain
    # and rock/magma lip. The only authored exterior geometry is a
    # rough asymmetric rock lining, occasional boulders, and a few
    # ancestral faces genuinely projecting from the living rock.
    ROCK,GROUND,CUT,HEWN=18,19,23,29
    mat(ROCK,"DWFROCK",0);mat(GROUND,"DWFGRND",0);mat(CUT,"DWFCUT",0);mat(HEWN,"DWFHEWN",0)
    outer=np.asarray([old.verts[i][:2]/256. for i,_ in old.walls])
    molten=old.verts[np.arange(291,388,3),:2]/256.
    def inside_polygon(poly,p):
        x,y=p
        return sum((a[1]>y)!=(b[1]>y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0] for a,b in zip(poly,np.roll(poly,-1,axis=0)))%2==1
    def on_ring(p):return inside_polygon(outer,p) and not inside_polygon(molten,p)
    def depth_at(F,x,desired,margin=1.20):
        for d in np.arange(desired,.18,-.22):
            if on_ring(F.P(x,-d-margin,0)[:2]):return float(d)
        return .12
    def naturalface(F,pts,slot=ROCK,scale=11.0):
        # Rock texture projected consistently along the strata rather
        # than repeated with a different origin for each small facet.
        p=[F.P(x,-d,z) for x,d,z in pts]
        if slot==ROCK:
            # Coherent large-scale period in each cliff sector, with
            # distinct orientation and phase per natural rock face.
            # UVs are applied continuously across each connected
            # section, not randomized on each tiny triangle.
            angle=math.atan2(F.ny,F.nx)
            fold=.23*math.sin(angle*1.7+.45)+.10*math.cos((F.cx+F.cy)*.095)
            co,si=math.cos(fold),math.sin(fold)
            period=36.+7.*math.sin(F.cx*.091+F.cy*.062)
            phase_u=(F.cx*.032+F.cy*.017)*.83
            phase_v=(F.cx*.011-F.cy*.027)*.76
            uv=[((co*x-si*z+.19*d)/period+phase_u,
                 (si*x+co*z+.14*d)/(period*.96)+phase_v) for x,d,z in pts]
        else:uv=[(x/scale+.05*z/scale,z/scale) for x,d,z in pts]
        for i in range(1,len(p)-1):
            ids=(0,i,i+1)
            if slot==HEWN:
                # Native room has flat lighting. Encode sculptural
                # facets in four tonal bands of the same hewn stone,
                # so the volumetric relief is legible without paint.
                a,b,c=(np.asarray(pts[j],float)for j in ids)
                n=np.cross(b-a,c-a);normal=np.linalg.norm(n)
                if normal>1e-6:n/=normal
                if n[1]<0:n=-n
                v=float(np.dot(n,np.array((-.45,.55,.70))))
                band=max(0,min(3,int((v+.5)*2.65)))
                vv=(band+.50)/4.
                us=[(.1+((pts[j][0]/scale+.08*pts[j][2]/scale)% .78),vv+.016*((pts[j][2]/scale)%1.)) for j in ids]
            else:us=[uv[j]for j in ids]
            B.tri(slot,[p[j]for j in ids],us)
            B.tri(slot,[p[j]for j in ids[::-1]],us[::-1])
    # Outer dry floor overlay (native triangles 0..48) is deliberately
    # below the rail - native collision/rail/moat triangles untouched.
    # No box-shaped flooring or masonry skirt.
    for tri in old.tris[0][:49]:
        q=old.verts[tri[:,0]]/256.;centerq=q.mean(axis=0)
        # Inset each triangle by sub-pixel clearance from exact edge,
        # retaining the original dry ring's continuous silhouette.
        p=[tuple(v*.998+centerq*.002+np.array((0,0,.022))) for v in q]
        B.tri(GROUND,p,[(.027*x+.011*y,.029*y-.010*x) for x,y,z in p])
    rng=np.random.default_rng(74091)
    def rock_strata(F,xl,xr,i,carved=False):
        span=xr-xl
        ns=max(3,int(span/3.9))
        xs=np.linspace(xl,xr,ns+1)
        for j in range(1,len(xs)-1):
            xs[j]+=rng.uniform(-.65,.65)
        # Tall uneven grooves and rock shelves. Different basal
        # footprints, fractured chamfered crowns and overhangs, never
        # a regular masonry-panel or vertical repeating pilaster.
        cols=[]
        for j,x in enumerate(xs):
            H=float(rng.uniform(23.0,32.5))
            prof=[0.,float(rng.uniform(3.0,7.0)),float(rng.uniform(9.0,13.5)),float(rng.uniform(17.,21.0)),H]
            push=[rng.uniform(.24,1.0),rng.uniform(.55,2.7),rng.uniform(.35,2.85),rng.uniform(.45,2.65),rng.uniform(.13,1.7)]
            if carved and abs(x-(xl+xr)*.5)<span*.36:push=[min(t,1.35) for t in push]
            if j in (0,len(xs)-1):push=[min(t,.50) for t in push]
            col=[]
            for z,d in zip(prof,push):col.append((float(x),depth_at(F,x,float(d)),z))
            cols.append(col)
        for j in range(len(cols)-1):
            a,b=cols[j],cols[j+1]
            for k in range(4):
                # Silhouette tessellation with differing diagonal
                # fractured slopes, not extruded square columns.
                if (i+j+k)%2:naturalface(F,[a[k],b[k],a[k+1]]);naturalface(F,[b[k],b[k+1],a[k+1]])
                else:naturalface(F,[a[k],b[k],b[k+1]]);naturalface(F,[a[k],b[k+1],a[k+1]])
            # Continuous wedge at the top ties into native wall plane.
            naturalface(F,[a[-1],b[-1],(b[-1][0],.04,b[-1][2]+.4),(a[-1][0],.04,a[-1][2]+.48)])
        for a in (cols[0],cols[-1]):
            for k in range(4):naturalface(F,[a[k],a[k+1],(a[k+1][0],.04,a[k+1][2]),(a[k][0],.04,a[k][2])])
    # Sculpted boulders or rock spurs with asymmetric faceted sides
    # attached to native rock. Low foot and high rugged crest.
    def rock_mass(F,x,z,w,h,d,variant=0):
        steps=7
        angles=np.arange(steps)*2*math.pi/steps+variant*.27
        rr=rng.uniform(.77,1.20,steps)
        rings=[]
        for k,(height,mult,offset) in enumerate([(0.,.78,0.),(.29,1.00,.10),(.70,.84,-.12),(1.,.25,.13)]):
            q=[]
            for j,t in enumerate(angles):
                xx=x+offset*w+w*.5*math.cos(t)*rr[j]*mult
                # All depth values remain safely on outer dry ring.
                dd=max(.05,(.48+.40*math.sin(t)*mult)*d)
                dd=depth_at(F,xx,dd,.85)
                q.append((float(xx),float(dd),z+h*height+rng.uniform(-.06,.06)*h if k not in (0,3) else z+h*height))
            rings.append(q)
        for k in range(3):
            for j in range(steps):
                j2=(j+1)%steps;naturalface(F,[rings[k][j],rings[k][j2],rings[k+1][j2],rings[k+1][j]])
        naturalface(F,rings[-1],ROCK,9.)
    def ellipsoid(F,x,z,w,h,d,front,scale=9.,slot=ROCK,n=8,phase=0.0):
        # Rounded low-poly carved volume with true relief depth and
        # bevelled broad planes. Back extends into the cave rock.
        rings=[]
        n=min(n,8)
        for r,hh in [(0.45,0.),(1.,.36),(.78,.76),(.19,1.)]:
            ring=[]
            for j in range(n):
                t=2*math.pi*j/n+phase
                px=x+w*.5*r*math.cos(t)
                dd=max(.09,front-d*.48+d*.49*r*math.sin(t))
                dd=depth_at(F,px,dd,.70)
                ring.append((px,dd,z+h*hh))
            rings.append(ring)
        for i in range(len(rings)-1):
            for j in range(n):
                k=(j+1)%n;naturalface(F,[rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],slot,scale)
        naturalface(F,rings[-1],slot,scale)
    def facial_wedge(F,x,z,w,h,d,variant=0,slot=ROCK):
        # Angular nose, ledged stone brow, sharp beard ridge with
        # a faceted protruding tip; no decals or blocky flat ink.
        q=[(x-w*.5,d*.81,z),(x+w*.5,d*.81,z),(x+w*.34,d*.82,z+h),
           (x-w*.34,d*.82,z+h)]
        peak=(x+w*.05*variant,d,z+h*.43)
        for j in range(4):naturalface(F,[q[j],q[(j+1)%4],peak],slot,7.)
    def carved_ancestor(F,x,w,h,D,variant):
        # The Dwarf elder is hewn from the same rock as the supporting
        # buttress: rounded skull, massive sloping cheeks, faceted
        # nose, deep-set eyes, tapering beard and broad shoulders.
        # Vary tall and broad silhouettes and beard ridge detail.
        w=min(w,11.8);h=min(h,17.5)
        f=D*.95
        # Rough lower pedestal blends straight into the rock and floor.
        rock_mass(F,x,0,w*1.08,h*.52,D,variant)
        ellipsoid(F,x,.05,w*.70,h*.36,D*.87,f*.79,14.,HEWN,8,variant*.15)
        ellipsoid(F,x,h*.21,w,h*.39,D*.72,f*.88,14.,HEWN,9,variant*.11)
        # Skull and thick flanks visibly project out of the cavern.
        ellipsoid(F,x,h*.54,w*.67,h*.38,D*.76,f,14.,HEWN,10,variant*.18)
        # Tapered carved great beard. Four irregular rock-cut ridges
        # are rounded solid facets with their backs attached.
        # A continuous long pointed beard, with chunky angular
        # stone strands. The carved ridge tapers into the chest.
        beard=[(x-w*.32,f*.83,h*.66),(x-w*.28,f*.89,h*.44),
               (x-w*.12,f*.94,h*.30),(x,f*.95,h*.24),
               (x+w*.12,f*.94,h*.30),(x+w*.28,f*.89,h*.44),
               (x+w*.32,f*.83,h*.66)]
        ridge=(x,f*1.06,h*.49)
        for j in range(len(beard)-1):naturalface(F,[beard[j],beard[j+1],ridge],HEWN,12.)
        for k in (-1,0,1):
            off=k*w*.15
            zz=h*(.31+.05*abs(k))
            # Each of three visible beard ridges has a solid angular
            # crest and carved sloped sides, not a painted stripe.
            facial_wedge(F,x+off,zz,w*.13,h*(.29-.03*abs(k)),f*1.10,k,HEWN)
        for k in (-1,1):
            q=[(x,f*1.08,h*.62),(x+k*w*.24,f*.91,h*.56),(x+k*w*.30,f*.82,h*.60)]
            naturalface(F,q,HEWN,13.)
        for k in (-1,1):
            facial_wedge(F,x+k*w*.17,h*.677,w*.20,h*.052,f*.98,0,CUT)
            facial_wedge(F,x+k*w*.17,h*.72,w*.26,h*.065,f*1.04,k,HEWN)
            ellipsoid(F,x+k*w*.27,h*.585,w*.23,h*.19,D*.52,f*.91,12.,HEWN,7,k*.14)
        facial_wedge(F,x,h*.62,w*.17,h*.16,f*1.11,0,HEWN)
        # A chiseled crown of rock with asymmetric shoulders rather
        # than a separate painted helmet silhouette.
        if variant==1:
            rock_mass(F,x,h*.82,w*.52,h*.16,f*.90,3)
        elif variant==2:
            for k in (-1,1):
                rock_mass(F,x+k*w*.21,h*.80,w*.27,h*.20,f*.94,k)
        else:
            ellipsoid(F,x,h*.79,w*.70,h*.15,D*.70,f*.84,12.,HEWN,9,.25)
    # Preserve the exact native rail openings with a full 14-foot
    # clear band; irregular walls never cross the portal footprints.
    for i,a in enumerate(outer):
        b=outer[(i+1)%len(outer)]
        length=float(np.linalg.norm(b-a));delta=(b-a)/length;n=np.asarray((-delta[1],delta[0]))
        middle=(a+b)/2+n*.20;F=Frame(*middle,n)
        ranges=[(-length/2+.45,length/2-.45)]
        if i in (0,8):
            railx=7.65 if i==0 else 5.35
            loc=(railx-middle[0])/F.tx
            ranges=[(-length/2+.45,loc-7.4),(loc+7.4,length/2-.45)]
        for j,(xl,xr) in enumerate(ranges):
            span=xr-xl
            if span<2.2:continue
            is_carved=i in (0,3,6,9,12,15) and (i!=0 or j==0) and span>10
            rock_strata(F,xl,xr,i,is_carved)
            # Irregularly distributed rocky shoulders, never a row
            # of decorative framed panels.
            for frac in ((.18,.72) if span>20 else (.69,)):
                x=xl+span*frac;w=min(6.5,span*.28)
                D=min(depth_at(F,t,2.5) for t in np.linspace(x-w*.63,x+w*.63,8))
                if D>.50:rock_mass(F,x,0,w,rng.uniform(7,19),D,i+j)
            # A few giant ancestral reliefs, not a repeated façade.
            # The chosen broad wall segments have support and a
            # clear path in front of the total sculpted rock volume.
            if is_carved:
                x=(xl+xr)*.5;w=min(11.0,span*.76)
                D=min(depth_at(F,t,3.4,.85)for t in np.linspace(x-w*.62,x+w*.62,11))
                if D>=1.15:carved_ancestor(F,x,w,16.+(i%4)*.5,D,(i//3)%3)
    # No new objects or scripts; the only original wall appearance
    # changed is the outer auto-generated cavern envelope.
    room=B.finish()
    assert room.head==old.head and room.walls==old.walls
    for i in (0,4,5,14,15,28,31):assert np.array_equal(room.tris[i],old.tris[i])
    for i in range(26):
        if 4<=i<12:continue
        assert room.groups[0][i].pack()==old.groups[0][i].pack(),i
    assert len(room.groups[0])==36
    assert len(room.verts)<65535 and room.triangles()<28000
    assert np.array_equal(room.minimap,old.minimap)
    return room,dict(shops=shops,original_records=26,original_interactive_records_unchanged=8,native_decorative_replacements=8,residents=residents,triangles=room.triangles(),vertices=len(room.verts),moat_rails="exact native triangles")

from PIL import Image,ImageDraw,ImageOps,ImageEnhance,ImageFilter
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

def varied_rock(fetch,ground=False):
    # Periodic, domain-warped composite of original hand-drawn
    # SoulFu rock, fractured rubble and gravel. Each source retains
    # its own characteristic large contours; only monochrome strata
    # are harmonized. No arbitrary multicolored procedural noise.
    N=512
    v,u=np.mgrid[0:N,0:N].astype(np.float64)/N
    tau=2*np.pi
    def wave(a,b,p=0):return np.sin(tau*(a*u+b*v)+p)
    warp_u=.012*wave(1,2,.38)+.005*wave(3,-1,1.53)+.010*wave(1,0,2.1)
    warp_v=.012*wave(2,-1,1.08)+.005*wave(1,3,.47)+.008*wave(0,1,.72)
    U=u+warp_u;V=v+warp_v
    def sample(name,a,b,c,d,offx,offy):
        g=np.asarray(ImageOps.grayscale(fetch(name)),dtype=float)
        h,w=g.shape
        x=((a*U+b*V+offx)%1)*w;y=((c*U+d*V+offy)%1)*h
        i=np.floor(x).astype(np.int32);j=np.floor(y).astype(np.int32);dx=x-i;dy=y-j
        return g[j%h,i%w]*(1-dx)*(1-dy)+g[j%h,(i+1)%w]*dx*(1-dy)+g[(j+1)%h,i%w]*(1-dx)*dy+g[(j+1)%h,(i+1)%w]*dx*dy
    def ease(x):x=np.clip(x,0.,1.);return x*x*(3-2*x)
    strata=.52*wave(1,1,.5)+.24*wave(2,-1,1.1)+.18*wave(3,2,1.7)+.13*wave(1,-2,.2)
    patch=.62*wave(1,-1,1.47)+.28*wave(2,2,2.24)+.16*wave(3,-2,.95)
    mask=ease((strata+.21)/.43);mix=ease((patch-.04)/.55)
    if not ground:
        A=sample("MPWL08D",2,0,0,2,.13,.04)
        B=sample("MPWL08A",1,2,-2,1,.43,.61)
        C=sample("MPFL03A",2,-1,1,2,.86,.43)
        # Select whole coherent rock fabrics with gradual eroded
        # contacts. Secondary diagonal folds and rounded rubble
        # alternate across each large rock face.
        G=A*(1-mask)+B*mask
        G=G*(1-mix*.94)+C*mix*.94
        rgb=np.asarray(ImageOps.colorize(Image.fromarray(np.clip(G,0,255).astype("uint8")),(24,23,22),(156,146,131),(81,78,73),midpoint=118),dtype=float)
        light=1+.078*wave(1,-1,.38)+.041*wave(2,1,2.1)+.028*wave(3,-2,1.0)
    else:
        A=sample("MPFL03A",2,1,-1,2,.25,.41)
        B=sample("MPFL07A",3,1,-1,3,.49,.85)
        C=sample("MPFL00A",2,-1,1,2,.13,.77)
        G=A*(1-mask)+B*mask
        G=G*(1-mix*.70)+C*mix*.70
        rgb=np.asarray(ImageOps.colorize(Image.fromarray(np.clip(G,0,255).astype("uint8")),(29,25,23),(144,133,116),(80,72,61),midpoint=118),dtype=float)
        light=1+.065*wave(1,2,.5)+.04*wave(2,-1,1.83)
    return Image.fromarray(np.clip(rgb*light[:,:,None],0,255).astype("uint8"))

def materials():
    # Recolor authentic native SoulFu brick/cobble surfaces, retaining
    # drawn grout, contours, irregular highlights, and original assets.
    def tint(name,lo,hi,mid=None):
        gray=ImageOps.grayscale(img(name))
        if mid is None:return jpg(ImageOps.colorize(gray,lo,hi))
        return jpg(ImageOps.colorize(gray,lo,hi,mid,midpoint=118))
    t={}
    t["DWFSTON.JPG"]=tint("MPWL03A.JPG",(21,27,35),(180,181,169),(86,96,104))
    t["DWFCAP.JPG"]=tint("MPFL09A.JPG",(26,31,38),(162,165,155),(90,101,108))
    t["DWFDARK.JPG"]=tint("MPWL05A.JPG",(12,17,25),(126,136,144),(53,65,77))
    t["DWFTRIM.JPG"]=tint("MPWL04A.JPG",(33,29,22),(200,161,103),(120,94,57))
    t["DWFFLOR.JPG"]=tint("MPFL07A.JPG",(30,34,39),(164,163,147),(94,100,101))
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
    ornament=Image.new("RGB",(256,64),(37,46,57));o=ImageDraw.Draw(ornament)
    o.rectangle((0,1,255,62),outline=(12,18,27),width=5)
    o.line((0,8,255,8),fill=(176,134,64),width=3);o.line((0,55,255,55),fill=(171,132,64),width=3)
    for x in range(0,256,64):
        o.polygon([(x+2,32),(x+20,14),(x+42,14),(x+61,32),(x+42,50),(x+20,50)],outline=(186,145,70),width=4)
        o.line([(x+16,32),(x+31,17),(x+46,32),(x+31,47),(x+16,32)],fill=(106,83,47),width=3)
        o.rectangle((x+25,26,x+37,38),outline=(223,180,96),width=3)
    t["DWFENGR.JPG"]=jpg(ornament)
    t["DWFCOUR.JPG"]=tint("MPFL09A.JPG",(26,29,34),(171,167,154),(99,104,105))
    for name,is_ground in (("DWFROCK",False),("DWFGRND",True)):
        im=varied_rock(lambda n:img(n+".JPG"),is_ground)
        buf=io.BytesIO();im.save(buf,"JPEG",quality=94,subsampling=0)
        t[name+".JPG"]=buf.getvalue()
    hewn=ImageOps.grayscale(img("MPWL08D.JPG")).filter(ImageFilter.GaussianBlur(5))
    base=ImageOps.colorize(hewn,(42,40,37),(144,136,124),(91,87,79),midpoint=118).resize((256,64),Image.Resampling.LANCZOS)
    atlas=Image.new("RGB",(256,256))
    for k,factor in enumerate((.62,.83,1.04,1.26)):
        atlas.paste(ImageEnhance.Brightness(base).enhance(factor),(0,k*64))
    t["DWFHEWN.JPG"]=jpg(atlas)
    # Fine-grained, unjointed carved granite: stone reliefs should
    # not resemble individual little brick blocks. Deep incision
    # bottoms contrast against the original stone masonry.
    rng=np.random.default_rng(427)
    for name,rgb in [('DWFSCULP',(108,121,132)),('DWFCUT',(59,69,82))]:
        noise=rng.normal(0,2.7,(128,128))
        grain=rng.normal(0,1.7,(32,32))
        grain=np.asarray(Image.fromarray(grain.astype('float32')).resize((128,128),Image.Resampling.BICUBIC))
        a=np.clip(np.array(rgb)[None,None,:]+noise[:,:,None]+grain[:,:,None],0,255).astype('uint8')
        out=io.BytesIO();Image.fromarray(a).save(out,'JPEG',quality=94,subsampling=0)
        t[name+".JPG"]=out.getvalue()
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
