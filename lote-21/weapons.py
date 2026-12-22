"""Clockwork hand weapons. Keep the original three hand poses and attack times."""
from forge import Forge, X,Y,Z, IRON, BRASS, WOOD, ARC
from models import Mesh, sniper, bazooka
from struct import pack, unpack_from

def fittings(name):
    m=Forge()
    if name=='KZSNIPER':
        m.cog((.09,-.18,0),(0,-1,0),.25,.06,6)
        m.pipe((1.11,0,.48),(1.17,0,.48),.155,ARC,n=8)
        for x in (1.58,1.86,2.14):
            m.pipe((x,0,0),(x+.12,0,0),.145,ARC,n=8)
        m.pipe((-.42,0,.50),(-.42,0,.75),.065,BRASS,n=5)
        m.box((2.95,0,.18),(.11,.08,.15),BRASS)
    elif name=='KZBAZOOK':
        for s in [-1,1]:
            m.pipe((-.29,s*.38,.18),(1.88,s*.38,.18),.072,BRASS,n=6)
            m.cog((.25,s*.34,.16),(0,s,0),.31,.10,6)
        m.pipe((1.44,0,.16),(1.62,0,.16),.40,ARC,n=10)
        m.pipe((-1.34,0,.16),(-1.30,0,.16),.32,IRON,n=8)
    elif name=='KZFIRE':
        # Burner bell and an amber alchemical pressure tank with a heat gauge.
        m.spin((0,0,0),X,[(-.64,.22,IRON),(-.54,.29,BRASS),(.31,.29,WOOD),(.49,.32,BRASS),
            (.70,.19,IRON),(1.32,.17,IRON),(1.60,.39,BRASS),(1.68,.40,IRON),
            (1.70,.26,BRASS),(1.50,.21,IRON)],ARC)
        m.box((0,0,-.23),(.25,.24,.52),WOOD)
        m.pipe((.02,0,.21),(.02,0,.40),.16,BRASS)
        m.jewel((.02,0,.59),.245,.57)
        for s in [-1,1]:
            m.pipe((.20,s*.22,0),(1.40,s*.22,0),.081,BRASS,n=6)
    else:
        # Short, flared blunderbuss with a pilot crystal and a clock spring.
        m.spin((0,0,0),X,[(-.90,.23,BRASS),(-.74,.21,WOOD),(-.31,.14,WOOD),
            (-.12,.25,BRASS),(.54,.26,IRON),(.62,.24,BRASS),(1.14,.19,WOOD),
            (1.32,.27,BRASS),(1.84,.36,IRON),(2.17,.49,IRON),(2.31,.49,BRASS),
            (2.31,.34,BRASS),(2,.28,IRON)],IRON)
        m.box((-.12,0,-.22),(.26,.23,.53),WOOD)
        m.cog((.19,-.22,0),(0,-1,0),.32,.07,7)
        m.pipe((.3,0,.18),(.3,0,.32),.15,BRASS)
        m.jewel((.3,0,.42),.19,.36)
    return m

def hand(name):
    mesh={'KZSNIPER':sniper,'KZBAZOOK':bazooka}.get(name,Mesh)()
    # Reserve the final layer for luminous glass. Old metal bands go on brass.
    mesh.layers[1].extend(mesh.layers[3])
    mesh.layers[3]=[]
    extra=fittings(name)
    start=len(mesh.xyz)
    # A compact Gonne and a bell that ends at the stock pilot flame.
    if name=='KZPISTOL':
        extra.vertices=[(x*.69,y*.77,z*.77) for x,y,z in extra.vertices]
    if name=='KZFIRE':
        extra.vertices=[(x*1.245,y,z) for x,y,z in extra.vertices]
    mesh.xyz+=extra.vertices
    for i,layer in enumerate(extra.palette):
        mesh.layers[i].extend(tuple(t+start for t in tri) for tri in layer)
    raw=mesh.encode()
    return raw

def flask(_):
    m=Forge()
    m.spin((-.10,.2,0),Z,[(0,.38,IRON),(.16,.52,BRASS),(.34,.49,IRON),
           (1.18,.49,WOOD),(1.32,.51,BRASS),(1.55,.26,IRON),(1.67,.27,BRASS)],ARC)
    m.dial((-.54,.2,.80),(-1,0,0),.29)
    return m


def burner_socket(model,flamer):
    # The original pilot light samples a point between the two joints of
    # the deployed Flamer. Preserve that exact bone in the new scale.
    src=unpack_from('>H',flamer)[0]
    dest=unpack_from('>H',model)[0]
    frame=unpack_from('>3B2h3h6h4B',flamer,len(flamer)-58)
    assert frame[2]==1 and frame[-4:]==(0,0,0,0)
    bones=[round(v*src/dest) for v in frame[8:14]]
    scaled=pack('>3B2h3h6h4B',*frame[:8],*bones,*frame[-4:])
    return model[:-58]+scaled+model[-29:]
