"""Tinker mounts. Sizes refer to asset coordinates, before rider attachment."""
from forge import Forge, X,Y,Z, IRON, BRASS, WOOD, ARC, sin,cos,tau

def tank_body(_):
    # Original animated belts occupy the WOOD slot. Shoulder plates, flywheels
    # and the pressure vessel are separate solids on the base joint.
    m=Forge()
    m.spin((0,-.23,0),Z,[(.44,1.48,IRON),(.70,1.76,BRASS),(1.72,1.87,IRON),
           (1.85,1.94,BRASS),(2.39,1.94,IRON),(2.55,1.80,BRASS),(2.69,1.53,IRON)],IRON,8,1.35)
    m.dial((0,2.04,1.55),Y,.61)
    for s in [-1,1]:
        m.pipe((s*.98,1.64,1.97),(s*.98,2.13,1.97),.28,BRASS,ARC)
        m.cog((s*2.78,.65,1.32),(s,0,0),.89,.115,9)
        m.pipe((s*2.62,-1.22,.92),(s*2.93,-1.22,.92),.50,IRON,BRASS)
        m.pipe((s*2.84,-1.22,.92),(s*2.97,-1.22,.92),.23,BRASS,IRON,6)
        m.box((s*2.18,.53,2.42),(1.29,2.78,.21),BRASS)
        for y in [-.52,.37,1.32]:
            m.pipe((s*2.5,y,2.51),(s*2.5,y,2.64),.12,IRON,n=6)
        m.pipe((s*1.10,-2.32,1.38),(s*1.10,-2.32,2.38),.32,BRASS)
    m.spin((0,-2.14,1.75),X,[(-1.4,.48,IRON),(-1.21,.57,BRASS),(-.97,.57,BRASS),
           (.97,.57,IRON),(1.21,.57,BRASS),(1.4,.48,BRASS)],IRON,8)
    return m

def turret(pose,recon=False):
    # Turret joint 1 has a 2.68 unit bind offset. Match the muzzle to the
    # stock firing callback and use the existing four recoil base poses.
    m=Forge(1)
    m.spin((0,0,0),Z,[(5.19,1.7,IRON),(5.40,2.0,BRASS),(5.55,2.06,BRASS),
           (6.31,2.06,WOOD),(6.48,2.13,BRASS),(6.58,2.07,BRASS),
           (7.05,1.49,IRON),(7.17,1.10,BRASS),(7.22,.85,IRON)],IRON,10)
    for s in [-1,1]:
        m.cog((s*1.9,-.17,6.07),(s,0,0),.66,.18,7)
        m.pipe((s*1.07,-1.04,6.18),(s*1.29,-1.92,6.32),.23,BRASS)
        m.boiler((s*1.22,-1.73,6.06),.35,(1.63 if recon else 2.45)+.18*s)
        m.dial((s*1.27,1.45,6.18),(s*.55,1,0),.29)
        m.pipe((s*1.16,.75,6.8),(s*1.26,1.01,7.20),.16,BRASS,n=6)
    m.box((0,-1.89,6.27),(1.95,.85,1.17),IRON)
    m.jewel((0,-2.35,6.43),.51,1.10)
    recoil=[0,.55,.32,.12][pose]
    pivot=(0,-recoil,6.17)
    m.pipe((0,.95,6.17),(0,2.12,6.17),.77,IRON,BRASS,n=10)
    if recon:
        # An orbiting cluster of three slender tubes.
        m.pipe((0,1.83-recoil,6.17),(0,3.48-recoil,6.17),.40,IRON,ARC)
        for n in range(3):
            a=tau*(n/3+pose/12)
            m.spin((.45*cos(a),-recoil,6.17+.45*sin(a)),Y,
                [(1.82,.24,IRON),(2.23,.26,BRASS),(3.55,.22,IRON),
                 (3.76,.265,BRASS),(3.87,.23,BRASS),(3.87,.15,IRON)],IRON,7)
        m.pipe((1.18,-.8,6.54),(1.55,-.75,8.26),.09,BRASS,n=6)
        m.jewel((1.55,-.75,8.26),.27,.76)
    else:
        m.spin(pivot,Y,[(1.78,.68,BRASS),(2.22,.65,BRASS),(2.35,.49,IRON),
            (2.79,.48,IRON),(2.91,.54,ARC),(3.09,.54,ARC),(3.51,.63,IRON),
            (3.63,.79,BRASS),(3.93,.79,BRASS),(4,.55,BRASS),(3.62,.49,IRON)],IRON,10)
        for s in [-1,1]:
            m.pipe((s*.57,2.08-recoil,6.41),(s*.57,3.60-recoil,6.41),.096,BRASS,n=6)
    return m

def copter(_):
    # The three animated propellers retain their texture coordinates. Build
    # the wooden hull, flared nacelles, ballast and fins around their hubs.
    m=Forge()
    m.spin((0,0,1.37),Y,[(-4.51,.20,BRASS),(-3.67,.34,IRON),(-2.12,.60,IRON),
        (-1.18,.91,BRASS),(.15,1.15,IRON),(1.8,1.22,IRON),(2.10,1.22,BRASS),
        (2.97,1.10,IRON),(3.27,.90,BRASS),(3.79,.51,IRON),(4.16,.095,BRASS)],BRASS,10,.64)
    m.dial((0,3.47,1.79),(0,.67,.74),.51)
    for s in [-1,1]:
        x=s*2.21
        m.spin((x,-1.41,0),Z,[(.77,1.17,IRON),(.89,1.32,BRASS),(1.09,1.33,BRASS),
               (1.63,1.48,IRON),(1.86,1.54,BRASS),(1.95,1.25,BRASS),(1.43,1.20,IRON)],IRON,12)
        m.pipe((x,-1.41,1.34),(x,-1.41,1.94),.26,BRASS,IRON)
        m.jewel((x,-1.41,2.04),.22,.49)
        m.pipe((s*.58,.52,1.38),(x,-.5,1.48),.24,BRASS)
        # Sled runners and their spring struts.
        m.pipe((s*.92,-2.23,.20),(s*.92,2.48,.20),.14,BRASS,n=6)
        for y in [-1.41,1.82]:
            m.pipe((s*.92,y,.20),(s*.61,y,1.31),.12,IRON,n=6)
        m.pipe((s*.92,2.40,.20),(s*.92,2.90,.73),.14,BRASS,n=6,tip=.055)
        m.boiler((s*.52,-2.48,1.31),.24,1.54)
        m.pipe((s*.43,-3.72,1.68),(s*1.42,-4.11,2.65),.34,BRASS,n=5,tip=.05)
        m.pipe((s*1.1,2.11,1.4),(s*1.58,1.22,1.87),.22,BRASS,n=6,tip=.05)
    m.pipe((0,-3.52,1.33),(0,-5.23,3.60),.23,BRASS,n=8)
    # A tail ring leaves both sides of the original rotating disc exposed.
    m.spin((0,-5.22,3.56),X,[(-.24,1.01,IRON),(-.38,1.16,BRASS),(.38,1.16,IRON),
           (.41,1.02,BRASS),(.05,.99,IRON)],IRON,12)
    for s in [-1,1]:
        m.pipe((0,-5.22,3.56),(s*.51,-5.22,3.56),.20,BRASS,ARC)
    return m

def hog(_):
    m=Forge(1)
    m.spin((0,0,1.66),Y,[(-2.74,.86,IRON),(-2.49,1.33,BRASS),(-1.98,1.48,WOOD),
           (1.1,1.48,WOOD),(1.44,1.43,BRASS),(2.38,1.28,IRON),(2.68,.92,BRASS)],
           WOOD,8,.47)
    m.box((0,-1.06,2.60),(1.83,.42,1.92),WOOD)
    for s in [-1,1]:
        m.box((s*1.23,0,2.37),(.22,3.88,.34),BRASS)
        m.pipe((s*1.05,-1.17,1.67),(s*1.05,-1.17,3.62),.12,IRON,n=6)
        for j in range(4):
            m.pipe((s*1.18,-.8+j*.76,2.35),(s*1.88,-1.16+j*.74,3.38-j*.08),
                   .26,BRASS,n=5,tip=.035)
        m.dial((s*.76,2.48,1.92),(s*.17,1,.08),.31)
    m.cog((0,2.64,1.70),Y,.59,.16)
    return m

def engine(_):
    m=Forge(1)
    m.spin((0,-2.12,2.38),X,[(-1.28,.39,IRON),(-1.08,.55,BRASS),(-.83,.54,BRASS),
           (.83,.54,WOOD),(1.08,.55,BRASS),(1.28,.39,IRON)],IRON)
    for s in [-1,1]:
        m.boiler((s*.79,-2.09,2.53),.26,1.58)
        m.pipe((s*.77,-2.16,2.14),(s*.8,-3.28,2.82),.22,IRON,ARC,n=7,tip=.32)
    m.jewel((0,-2.68,2.47),.29,.77)
    return m

def repeater(pose):
    m=Forge(1)
    m.spin((0,0,0),Z,[(.06,.56,IRON),(.38,.53,BRASS),(1.31,.26,IRON),
           (1.56,.57,BRASS),(1.98,.58,WOOD),(2.23,.38,IRON)],BRASS)
    for i in range(3):
        a=tau*(i/3+pose/12)
        m.spin((.39*cos(a),0,1.83+.39*sin(a)),Y,
               [(.26,.22,IRON),(.66,.26,BRASS),(2.16,.20,IRON),(2.46,.24,BRASS)],IRON,7)
    m.dial((.65,.18,1.85),X,.43)
    m.pipe((0,.34,1.82),(0,2.44,1.82),.19,BRASS,ARC)
    return m
