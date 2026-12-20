"""Modular headgear fits the stock head joint. Its eyes and mouth stay live."""
from forge import Forge,X,Y,Z,IRON,BRASS,ARC,WOOD,cos,sin,tau

HATS=['KZLAMP','KZDOWSER','KZMONO','KZSMITH','KZWINGS','KZCROWN']
GLASS=['CYELLOW','NCYAN','NCYAN','NYELLOW','NBLUE','NGREEN']

def hat(kind):
    m=Forge(1)
    c=(0,-.15,0)
    def helmet(profile,cap=IRON):
        m.spin(c,Z,profile,cap,10,1.09)
    if kind==1:
        # Brass miner's dome, a cage lantern and two protective ribs.
        helmet([(6.54,.86,WOOD),(6.64,1.00,BRASS),(6.74,.84,BRASS),(6.96,.83,IRON),
                (7.28,.66,WOOD),(7.49,.32,WOOD),(7.55,.20,BRASS)],BRASS)
        m.dial((0,.76,7.04),Y,.45)
        for side in [-1,1]:
            m.pipe((side*.22,.86,6.72),(side*.22,.86,7.35),.045,BRASS,n=5)
            m.pipe((side*.81,-.12,6.71),(side*.22,-.12,7.51),.086,BRASS,n=5)
    elif kind==2:
        # A diviner's fork and crystal compass above a short pointed cap.
        helmet([(6.55,.77,IRON),(6.67,1.10,WOOD),(6.73,.85,BRASS),(6.94,.77,IRON),
                (7.21,.67,WOOD),(7.55,.39,WOOD),(7.64,.36,BRASS),(8.01,.07,IRON)],BRASS)
        m.dial((0,.67,7.05),Y,.32)
        for s in [-1,1]:
            m.pipe((s*.56,-.12,6.94),(s*1.12,-.12,7.37),.10,BRASS,n=6)
            m.pipe((s*1.1,-.12,7.3),(s*1.16,-.12,7.98),.075,BRASS,n=6)
            m.jewel((s*1.16,-.12,8.05),.21,.56)
    elif kind==3:
        # Scope on one eye, offset cheek mount and stovepipe hat.
        helmet([(6.62,1.09,IRON),(6.72,1.06,BRASS),(6.75,.81,IRON),(6.99,.78,WOOD),
                (7.05,.79,BRASS),(7.84,.85,IRON),(7.93,.89,BRASS)],WOOD)
        m.pipe((.39,.57,6.55),(.39,.68,7.09),.105,BRASS,n=6)
        m.spin((.37,.53,6.48),Y,[(0,.26,IRON),(.18,.29,BRASS),(.49,.22,WOOD),
            (.72,.32,IRON),(.86,.32,BRASS),(.86,.23,BRASS)],ARC)
        m.cog((-.78,-.14,7.37),(-1,0,0),.38,.08,6)
    elif kind==4:
        # Riveted cap with mismatched exhaust stacks and a winding wheel.
        helmet([(6.53,.8,WOOD),(6.63,.92,BRASS),(6.92,.85,IRON),(7.04,.84,BRASS),
                (7.37,.73,WOOD),(7.47,.64,IRON)],BRASS)
        m.cog((0,.68,7.1),Y,.46,.12,8)
        for s in [-1,1]:
            m.boiler((s*.48,-.39,7.32),.20,.77+.19*s)
            m.pipe((s*.70,-.10,6.45),(s*.90,-.10,6.45),.245,BRASS,IRON)
    elif kind==5:
        # Winged aviator hood and round flight goggles.
        helmet([(6.54,.82,WOOD),(6.86,.86,WOOD),(7.02,.89,BRASS),(7.32,.73,WOOD),
                (7.57,.27,WOOD)],IRON)
        for s in [-1,1]:
            m.dial((s*.37,.66,6.86),(s*.21,1,.12),.34)
            m.pipe((s*.69,-.10,6.54),(s*.92,-.10,6.54),.32,IRON,BRASS,8)
            for j in range(3):
                m.pipe((s*.77,-.20,6.89+j*.13),(s*(1.21+.17*j),-.55,7.05+.34*j),
                       .145,BRASS,n=5,tip=.03)
    else:
        # Open circlet of service crystals, with a larger central gem.
        helmet([(6.57,.83,BRASS),(6.74,.91,BRASS),(7.02,.88,IRON),(7.23,.92,BRASS),
                (7.44,.54,WOOD)],WOOD)
        for i in range(6):
            a=tau*i/6
            m.pipe((.74*sin(a),.80*cos(a)-.15,7.11),(.98*sin(a),1.03*cos(a)-.15,7.82),
                   .22,BRASS,n=5,tip=.075)
            m.jewel((.98*sin(a),1.03*cos(a)-.15,7.85),.12,.30)
        m.jewel((0,-.15,7.76),.39,1.16)
        m.dial((0,.80,6.95),Y,.26)
    return m
