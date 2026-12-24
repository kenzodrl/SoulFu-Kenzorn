"""Reusable low-poly native jungle tree species.

The authoring callbacks write actual SRF mesh triangles. All forms share the
approved bark/leaf material maps and use the caller's precise terrain sampler.
No runtime Python, sprites, external art or gameplay changes.
"""
import math
import random
import numpy as np

SPECIES=("emergent-ceiba","rainforest-laurel","old-twisted-tree","spreading-fig","understory-broadleaf","desert-palm")

def paint_tree(x,y,z,h,spread,seed,kind,slots,ops,ground,root_radius=None,wall=False,forced=False):
    q,tr,rod,shell,disk,ring=ops
    bark,root,leaf0,leaf1,leaf2,thin,vine=slots
    gen=random.Random(seed*17+4523)
    ang=gen.uniform(0,math.tau);ca,sa=math.cos(ang),math.sin(ang)
    rad=(h*.10 if root_radius is None else root_radius)
    def point(u,v,height):
        return (x+u*ca-v*sa,y+u*sa+v*ca,z+height)
    def trunk(nodes,radii,n=10):
        rings=[]
        for i,(p,r) in enumerate(zip(nodes,radii)):
            rings.append(ring(*p,r,r*(.83+.12*math.sin(i+seed)),n,.13+i*.24,.13))
        for lo,hi in zip(rings,rings[1:]):shell(bark,lo,hi,1,max(.85,h/8))
    def branch(a,b,c,r0,r1,r2,n=6):
        rod(bark,a,b,r0,r1,n);rod(bark,b,c,r1,r2,n)
    def roots(size=1.0,high=1.05,count=5,extent=None):
        if forced:return
        span=(1.73 if wall else 1.90) if extent is None else extent
        factor=span/1.90
        for i in range(count):
            a=ang+i*math.tau/count+gen.uniform(-.12,.12)
            dx,dy=math.cos(a),math.sin(a);xx=x+dx*rad*span;yy=y+dy*rad*span
            at=ground(xx,yy);zz=(at[0] if at else z)+.025
            # Actual supported middle buttress avoids long floating root ends on slopes.
            mx=x+dx*rad*1.22*factor;my=y+dy*rad*1.22*factor;g=ground(mx,my);mz=(g[0] if g else z)+rad*.32
            start=(x+dx*rad*.59*factor,y+dy*rad*.59*factor,z+rad*high)
            if high>1.35 and not wall:
                rod(root,start,(mx,my,mz),rad*.43*size,rad*.24*size,6)
                rod(root,(mx,my,mz),(xx,yy,zz),rad*.24*size,.045,6)
            else:rod(root,start,(xx,yy,zz),rad*.43*size,.045,6)
    def crown(cx,cy,cz,rx,ry,rz,phase,style="broad",seed2=0):
        # One closed, irregular organic leaf volume; no stack of identical discs.
        n=8 if wall else (10 if style=="umbrella" else 9)
        rng=random.Random(seed2+seed*19);off=rng.uniform(-.14,.14)
        rings=[]
        prof=[(-.56,.49),(-.17,1.0),(.46,.79),(.96,.27)]
        if style=="oval":prof=[(-.80,.42),(-.23,.91),(.42,.83),(1.0,.25)]
        if style=="umbrella":prof=[(-.55,.56),(-.04,1.0),(.52,.84),(.92,.22)]
        for k,(zv,rv) in enumerate(prof):
            pp=[]
            for i in range(n):
                a=phase+math.tau*i/n
                irregular=1+.15*math.sin(3*a+off+phase)+.085*math.cos(5*a+seed2*.39)
                px=cx+rx*rv*irregular*math.cos(a)+rx*.055*k*math.cos(phase+.8)
                py=cy+ry*rv*irregular*math.sin(a)-ry*.045*k*math.sin(phase+.2)
                pz=cz+rz*(zv+.10*math.sin(i*2.17+k*.7+phase))
                pp.append((px,py,pz))
            rings.append(pp)
        for k,(lo,hi) in enumerate(zip(rings,rings[1:])):
            for i in range(n):
                j=(i+1)%n
                # Shade an individual lobe consistently, not a striped/random colored canopy.
                phase_light=math.sin(phase+math.tau*i/n+.8)
                slot=leaf1 if k==2 or phase_light>.72 else leaf2 if k==0 and phase_light<-.30 else leaf0
                q(slot,[lo[i],lo[j],hi[j],hi[i]],[(0,0),(1,0),(1,1),(0,1)])
        c0=(cx,cy,cz-rz*.62);c1=(cx+rx*.12,cy-ry*.07,cz+rz*1.01)
        for i in range(n):
            j=(i+1)%n;tr(leaf2,[c0,rings[0][j],rings[0][i]]);tr(leaf1,[c1,rings[-1][i],rings[-1][j]])
    def hanging(a,length,seed2,thick=.043):
        # Thin nonblocking tendrils; actual tapered segments are attached to the living branch.
        rn=random.Random(seed2);p=a
        N=4 if length<3 else 6
        for i in range(1,N+1):
            s=i/N;new=(a[0]+.25*math.sin(seed2+s*4.2),a[1]+.13*math.cos(seed2+s*5.1),a[2]-length*s)
            rod(vine,p,new,thick,thick*.95,4)
            if i%2==0:
                side=-1 if (i+seed2)%3 else 1
                q(thin,[new,(new[0]+side*.17,new[1]-.05,new[2]+.12),(new[0]+side*.42,new[1]-.07,new[2]-.12),(new[0]+side*.19,new[1]-.05,new[2]-.24)],double=True)
            p=new

    if kind==5:
        # PALM (reserved for desert):: a completely different silhouette; slender curved segmented trunk
        # and drooping pinnate fronds with a visible rachis and separate blade tips.
        h*=1.13 if wall else 1.08
        nr=.43*rad;lean=rad*(1.0+gen.random()*.55)
        nodes=[point(0,0,0),point(lean*.12,rad*.10,h*.24),point(lean*.41,rad*.22,h*.49),point(lean*.74,rad*.36,h*.76),point(lean,rad*.49,h)]
        trunk(nodes,[nr*1.45,nr*.89,nr*.77,nr*.65,nr*.49],n=9)
        roots(.54,.64,4,.79)
        # A low collar of actual palm stem rings.
        for i in (1,2,3):
            p=nodes[i];up=(p[0],p[1],p[2]+.13)
            rod(bark,p,up,nr*.96,nr*.92,8)
        tip=np.array(nodes[-1],float);nf=6 if wall else 7
        for j in range(nf):
            a=ang+j*math.tau/nf+gen.uniform(-.12,.12)
            u=np.array([math.cos(a),math.sin(a),0.]);v=np.array([-u[1],u[0],0.])
            L=spread*gen.uniform(.93,1.25);drop=spread*gen.uniform(.33,.60);lift=spread*gen.uniform(.19,.37)
            seg=4 if wall else 5;centers=[]
            for k in range(seg+1):
                t=k/seg;centers.append(tip+u*L*t+np.array([0,0,lift*math.sin(math.pi*t)-drop*t*t]))
            # Three native low-poly stem sections; leaf blades supply the rest of the smooth curve.
            rod(vine,tuple(centers[0]),tuple(centers[seg//2]),.045,.035,4)
            rod(vine,tuple(centers[seg//2]),tuple(centers[-1]),.035,.019,4)
            for k in range(seg):
                a0=centers[k];b0=centers[k+1]
                t0=k/seg;t1=(k+1)/seg
                w0=L*.055*math.sin(math.pi*t0)**.65;w1=L*.055*math.sin(math.pi*t1)**.65
                q(thin,[tuple(a0-v*w0),tuple(b0-v*w1),tuple(b0+v*w1),tuple(a0+v*w0)],double=True)
                if k in (1,3) or (not wall and k==2):
                    t=(k+.15)/seg;leaflen=L*.23*math.sin(math.pi*t)**.68*(1-.18*t)
                    p=a0+(b0-a0)*.20;end=a0+(b0-a0)*.78
                    for sg in (-1,1):
                        m=p+v*sg*leaflen*.65+u*L*.075+np.array([0,0,-leaflen*.10])
                        tipleaf=p+v*sg*leaflen+u*L*.17+np.array([0,0,-leaflen*.31])
                        q(thin,[tuple(p),tuple(m),tuple(tipleaf),tuple(end)],double=True)
        return

    if kind==1:
        # Tall laurel: a stout straight rainforest trunk, high asymmetric branching,
        # dense domed crowns at ascending heights; expressly not a palm silhouette.
        h*=1.08; nodes=[point(0,0,0),point(rad*.1,rad*.12,h*.23),point(-rad*.17,rad*.18,h*.53),point(rad*.32,rad*.26,h*.83),point(rad*.51,rad*.19,h*.99)]
        trunk(nodes,[rad*1.24,rad*.88,rad*.62,rad*.38,rad*.15],9)
        roots(.89,1.20,5 if not wall else 4)
        for j in range(3):
            a=j*math.tau/3+.24; rr=spread*(.61+.11*j);hh=h*(.69+.105*j)
            m=point(math.cos(a)*rr*.40,math.sin(a)*rr*.40,hh-h*.12)
            e=point(math.cos(a)*rr,math.sin(a)*rr,hh)
            branch(nodes[2],m,e,rad*.33,rad*.17,rad*.075,6)
            crown(*e,spread*(.62-.04*j),spread*.52,spread*.60,ang+j*.81,"oval",86+j)
        crown(*nodes[-1],spread*.61,spread*.57,spread*.68,ang+.61,"oval",93)
        return

    if kind==0:
        # CEIBA emergent: broad, splayed sapopema roots, tall taper, umbrella-like clustered crown.
        base=point(0,0,0);p1=point(rad*.12,-rad*.12,h*.22);p2=point(rad*.26,rad*.10,h*.52);p3=point(-rad*.05,rad*.22,h*.79);p4=point(rad*.15,rad*.35,h*.96)
        trunk([base,p1,p2,p3,p4],[rad*1.56,rad*.91,rad*.66,rad*.40,rad*.19])
        roots(1.17,1.55,6 if not wall else 4)
        # Huge unequal boughs, broad separate leaf clusters with gaps in the silhouette.
        arms=3 if wall else 4
        for i in range(arms):
            a=i*math.tau/arms+.27;rr=spread*gen.uniform(.61,.85)
            e=point(math.cos(a)*rr,math.sin(a)*rr,h*gen.uniform(.76,.89))
            m=point(math.cos(a)*rr*.47,math.sin(a)*rr*.48,h*.62)
            branch(p2,m,e,rad*.40,rad*.23,rad*.08,7)
            crown(*e,spread*gen.uniform(.58,.72),spread*gen.uniform(.48,.62),spread*gen.uniform(.32,.45),ang+i*.72,"umbrella",15+i)
        crown(*p4,spread*.74,spread*.64,spread*.39,ang+.9,"umbrella",28)
        return

    if kind==2:
        # OLD TWISTED tree: sinuous trunk, asymmetric fork, uneven low/upper leaf lobes and actual hanging vines.
        bend=rad*gen.uniform(1.35,1.92)
        P=[point(0,0,0),point(-bend*.44,rad*.13,h*.22),point(bend*.32,-rad*.26,h*.43),point(bend*.67,rad*.13,h*.65),point(bend*.88,rad*.30,h*.89)]
        trunk(P,[rad*1.48,rad*.84,rad*.63,rad*.39,rad*.17])
        roots(.93,1.08,5 if not wall else 4)
        # One visibly extended asymmetrical limb and a smaller, separate fork.
        a=point(-spread*.72,spread*.23,h*.67);b=point(-spread*.31,spread*.13,h*.54)
        branch(P[2],b,a,rad*.40,rad*.24,rad*.11,7)
        crown(*a,spread*.63,spread*.49,spread*.34,ang+.4,"broad",34)
        a2=point(spread*.49,-spread*.38,h*.79);b2=point(spread*.14,-spread*.18,h*.63)
        branch(P[3],b2,a2,rad*.30,rad*.19,rad*.07,6)
        crown(*a2,spread*.46,spread*.41,spread*.47,ang+1.4,"oval",35)
        crown(*P[-1],spread*.54,spread*.44,spread*.51,ang+2.3,"broad",36)
        if not wall:
            hanging((a[0]+.3,a[1],a[2]-.35),h*.27,seed+72,.05)
            hanging((b[0],b[1],b[2]-.20),h*.20,seed+77,.045)
        return

    if kind==3:
        # FIG: two fused stems diverge, low horizontal wide canopy and aerial roots.
        base=point(0,0,0);p1=point(-rad*.21,rad*.16,h*.23)
        A=[point(-rad*.24,-rad*.13,0),p1,point(-rad*.69,rad*.24,h*.48),point(-rad*1.16,rad*.42,h*.75)]
        B=[point(rad*.27,rad*.08,0),point(rad*.32,-rad*.12,h*.26),point(rad*.72,-rad*.22,h*.53),point(rad*1.09,-rad*.41,h*.79)]
        trunk(A,[rad*1.07,rad*.64,rad*.43,rad*.14],9);trunk(B,[rad*.91,rad*.59,rad*.38,rad*.14],9)
        roots(.92,1.20,5 if not wall else 4)
        for i,(src,du,dv,hh) in enumerate([(A[2],-1,.16,.73),(B[2],1,-.14,.77),(B[2],.12,.72,.80),(A[2],-.20,-.58,.70)]):
            if wall and i==3:continue
            e=point(du*spread*.67,dv*spread*.85,h*hh);m=point(du*spread*.36,dv*spread*.42,h*.58)
            branch(src,m,e,rad*.26,rad*.15,rad*.075,6)
            crown(*e,spread*.59,spread*.49,spread*.30,ang+i*.85,"umbrella",49+i)
        crown(*point(0,0,h*.88),spread*.68,spread*.62,spread*.33,ang+.8,"umbrella",57)
        if not wall and not forced:
            # Aerial roots remain thin, nonblocking and inside the main rooted footprint.
            for i in (-1,1):
                p=point(i*rad*.96,rad*.35,h*.54);g=ground(p[0],p[1]);end=(p[0]+.14,p[1]-.08,(g[0] if g else z)+.02)
                rod(vine,p,end,.062,.040,4)
        return

    # UNDERSTORY broadleaf: slender stem, upright, elongated oval mass instead of layered tree umbrellas.
    P=[point(0,0,0),point(rad*.12,rad*.12,h*.22),point(-rad*.15,rad*.23,h*.53),point(rad*.10,rad*.34,h*.88)]
    trunk(P,[rad*.91,rad*.60,rad*.40,rad*.16],9)
    roots(.67,.79,4)
    for i in range(2 if wall else 3):
        a=ang+i*math.tau/3;rr=spread*.48
        e=point(math.cos(a)*rr,math.sin(a)*rr,h*(.63+.07*i));m=point(math.cos(a)*rr*.48,math.sin(a)*rr*.48,h*.54)
        branch(P[2],m,e,rad*.22,rad*.14,rad*.055,6)
        crown(*e,spread*.39,spread*.36,spread*.52,ang+i*.68,"oval",63+i)
    crown(*P[-1],spread*.50,spread*.47,spread*.89,ang+.11,"oval",69)
