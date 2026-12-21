"""Modular headgear fits the stock head joint. Its eyes and mouth stay live."""
from forge import Forge,X,Y,Z,IRON,BRASS,ARC,WOOD,cos,sin,tau

HATS=['KZMAGNET','KZDOWSER','KZMONO','KZSMITH','KZGUARD','KZCROWN']
GLASS=['NCYAN','NCYAN','NCYAN','NYELLOW','NBLUE','NGREEN']

def hat(kind):
    m=Forge(1)
    c=(0,-.15,0)
    def helmet(profile,cap=IRON):
        m.spin(c,Z,profile,cap,10,1.09)
    if kind==1:
        # Wood and brass cap. A horseshoe yoke carries two crystal poles.
        helmet([(6.54,.81,WOOD),(6.66,.98,BRASS),(6.74,.84,IRON),
                (7.14,.72,WOOD),(7.34,.47,WOOD),(7.4,.31,BRASS)],BRASS)
        m.pipe((-.44,.14,7.28),(.44,.14,7.28),.155,BRASS,n=7)
        for s in [-1,1]:
            m.pipe((s*.4,.14,7.25),(s*.5,.14,7.5),.16,BRASS,n=7)
            m.pipe((s*.5,.14,7.46),(s*.5,.14,7.94),.155,IRON,n=7)
            m.pipe((s*.5,.14,7.83),(s*.5,.14,8.04),.185,BRASS,ARC,7)
            m.pipe((s*.5,.14,8.02),(s*.5,.14,8.12),.145,ARC,n=7)
            m.dial((s*.76,-.12,6.85),(s,0,0),.26,BRASS)
        m.jewel((0,.68,7.01),.22,.55)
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
        # Oak sallet with temple guards, raised brass ridge and a kite shield.
        helmet([(6.54,.9,WOOD),(6.65,.97,BRASS),(6.79,.93,IRON),
                (7.26,.81,WOOD),(7.41,.67,IRON),(7.68,.30,BRASS)],IRON)
        for s in [-1,1]:
            m.pipe((s*.82,-.12,6.89),(s*.91,-.10,6.18),.225,IRON,BRASS,6,.16)
            m.pipe((s*.81,-.1,6.86),(s*.17,-.1,7.65),.085,BRASS,n=6)
            m.pipe((s*.41,.71,7.36),(0,.95,6.64),.085,BRASS,n=6)
            m.pipe((s*.41,.71,7.36),(0,.74,7.53),.09,BRASS,n=6)
        m.pipe((0,.81,7.34),(0,.94,6.74),.37,IRON,BRASS,6,.04)
        m.jewel((0,1.07,7.17),.16,.44)
        m.pipe((0,-.45,7.64),(0,.34,7.64),.115,BRASS,n=6)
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
