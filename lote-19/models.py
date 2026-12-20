"""Build two rigid, three-pose weapons for SoulFu's original DDD renderer."""
from collections import Counter
from math import cos, sin, tau, sqrt
from pathlib import Path
from struct import pack
import sys

# Grip pivot and forward axis measured at the hand and muzzle in the
# character's idle and shooting poses. The last two frames share a pose.
REST=((.144,-.052,.122),(-1.466,-.365,1.946))
AIM= ((-.040,-.035,.825),(-.260,-.264,2.435))
def unit(a):
    size=sqrt(sum(x*x for x in a))
    return tuple(x/size for x in a)
def cross(a,b):
    x,y,z=a
    r,s,t=b
    return (y*t-z*s,z*r-x*t,x*s-y*r)

class Mesh:
    def __init__(self):
        self.xyz=[]
        self.layers=[[] for i in range(4)]

    def lathe(self,profile,cap,*,height=0,sides=8,flat=1):
        """Sweep a chain of elliptical rings along the bore, with closed ends."""
        prev=None
        for x,r,m in profile:
            base=len(self.xyz)
            for j in range(sides):
                a=tau*(j+.5)/sides
                self.xyz.append((x,r*cos(a),height+flat*r*sin(a)))
            if prev is None:
                for j in range(1,sides-1):
                    self.layers[m].append((base,base+j+1,base+j))
            else:
                for j in range(sides):
                    k=(j+1)%sides
                    self.layers[m].extend([(prev+j,prev+k,base+k),(prev+j,base+k,base+j)])
            prev=base
        for j in range(1,sides-1):
            self.layers[cap].append((base,base+j,base+j+1))

    def box(self,x0,x1,width,z0,z1,material):
        self.lathe([(x0,width*.707107,material),(x1,width*.707107,material)],
                   material,height=(z0+z1)*.5,sides=4,flat=(z1-z0)/width)

    def pose(self,origin,axis):
        f=unit(axis)
        u=unit(cross(f,(-.22,1,0)))
        side=cross(u,f)
        n=len(self.xyz)
        assert 0<n<512
        data=bytearray(pack('>4H',n,n,2,1))
        points=[]
        for x,y,z in self.xyz:
            p=tuple(round(5000*(origin[i]+x*f[i]+y*side[i]+z*u[i])) for i in range(3))
            data+=pack('>hhhBBB',*p,0,0,127)
            points.append(p)
        # All four materials use the renderer's environment coordinates.
        for x,y,z in self.xyz:
            data+=pack('>hh',round(128+26*x),round(128+84*z))
        edges=Counter()
        for layer in self.layers:
            assert layer
            data+=pack('>BBBH',1,8,255,len(layer))
            for a,b,c in layer:
                ab=[t-s for s,t in zip(points[a],points[b])]
                ac=[t-s for s,t in zip(points[a],points[c])]
                assert any(cross(ab,ac))
                edges.update([(a,b),(b,c),(c,a)])
                data+=pack('>6H',a,a,b,b,c,c)
        assert all(v==1 and edges[b,a]==1 for (a,b),v in edges.items())
        # Two noncolliding joints and one rigid bone from joint zero to one.
        return data+pack('>3B2H',0,0,0,0,1)

    def encode(self):
        raw=bytearray(pack('>HHBBH4B',4,0xbfff,0,3,3,0,1,2,3))
        for pose in (REST,AIM,AIM):
            raw+=self.pose(*pose)
        # One frame per pose in the engine's right-hand coordinate system.
        for i in range(3):
            raw+=pack('>3B2h3h6h4B',0,0,i,0,0,0,32764,441,-1705,0,5100,2223,0,5100,0,0,0,0)
        return raw

def sniper():
    # Dark steel barrel, flared brake, wooden butt and raised brass scope.
    m=Mesh()
    m.lathe([(-1.45,.245,0),(-1.35,.245,0),(-1.28,.236,2),(-.92,.21,2),
             (-.46,.14,2),(-.32,.19,1),(.48,.19,1),(.56,.23,3),(1.29,.20,2),
             (1.37,.19,3),(1.41,.116,3),(2.96,.116,0),(3.01,.183,1),
             (3.28,.183,0),(3.34,.15,3),(3.34,.09,3),(3.22,.08,0)],0)
    m.box(-.24,.05,.24,-.54,.02,2)
    m.box(-.18,.71,.145,.12,.43,0)
    m.lathe([(-.54,.17,0),(-.43,.17,3),(-.35,.127,0),(.73,.127,0),
             (.85,.21,3),(1.06,.21,0),(1.12,.21,3),(1.12,.15,3)],1,height=.48)
    return m

def bazooka():
    # A short load chamber with a vented rear bell, raised sight and recessed muzzle.
    m=Mesh()
    m.lathe([(-1.31,.46,0),(-1.18,.46,3),(-.89,.31,1),(-.66,.31,0),
             (-.60,.39,3),(-.48,.39,3),(-.44,.35,1),(.62,.35,2),
             (.68,.40,3),(.83,.40,3),(.90,.37,0),(1.88,.37,1),
             (2.14,.55,0),(2.22,.57,3),(2.47,.57,1),(2.56,.54,3),
             (2.56,.407,3),(2.39,.393,0),(2.10,.32,0)],0,height=.16,sides=10)
    m.box(-.24,.09,.26,-.62,-.04,2)
    m.box(.73,1.03,.23,-.60,.00,0)
    m.box(-.09,.22,.16,.44,.76,1)
    m.box(-.14,.28,.22,.70,.84,3)
    return m

if __name__=='__main__':
    root=Path(sys.argv[1])/'datadir'
    for name,model in [('KZSNIPER',sniper()),('KZBAZOOK',bazooka())]:
        (root/(name+'.DDD')).write_bytes(model.encode())
        print(name,len(model.xyz),'vertices',sum(map(len,model.layers)),'triangles per pose')
    script=root/'IGONNE.SRC'
    s=script.read_text('latin1')
    a=s.index('    if(self.eqright == 132)')
    b=s.index('//-----',a)
    for kind,model,finish in [(132,'KZSNIPER','STEEL'),(133,'KZBAZOOK','BRONZE')]:
        s0=f'    if(self.eqright == {kind})\n'
        for i,name in enumerate([model,'DBLACK',finish,'WOODSHIN','GOLD']):
            ext='RGB' if i else 'RDY'
            assert (root/(name+('.JPG' if i else '.DDD'))).is_file()
            s0+=f'      ModelAssign(self+grip+{i*4}, "FILE:{name}.{ext}")\n'
        if kind==132:
            new=s0
        else:
            new+=s0
    script.write_text(s[:a]+new+'\n\n'+s[b:],'latin1')
