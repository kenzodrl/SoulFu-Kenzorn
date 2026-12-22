from struct import pack, unpack_from
from pathlib import Path
from cartoon_icons import write_cartoon_icons

def model_parts(raw):
    header = bytearray(raw[:12])
    shapes=[]
    offset=12
    for _ in range(raw[5]):
        verts,uv,joints,bones=unpack_from(">4H",raw,offset)
        shapes.append((joints,bones))
        offset+=8+9*verts+4*uv
        for _ in range(4):
            mode=raw[offset];offset+=1
            if mode:
                c=unpack_from(">H",raw,offset+2)[0]
                offset+=4+12*c
        offset+=joints+bones*5
    model=raw[12:offset]
    frames=[]
    for _ in range(unpack_from(">H",raw,6)[0]):
        start=offset
        joints,bones=shapes[raw[offset+2]]
        offset+=7+6*(joints+bones)
        for _ in range(4):
            offset+=1+16*bool(raw[offset])
        frames.append(raw[start:offset])
    assert offset==len(raw)
    return header, model, frames, shapes

def write_spears(data):
    data=Path(data)
    head,model,frames,shapes=model_parts((data/"TRIDENT.DDD").read_bytes())
    assert shapes==[(2,1)]*3 and len(frames)==3
    palette=bytes.fromhex("ff00ff 251d25 74442b b67845 e1a669 586372 acc0cc e7f2ee 365958 56a092 8dd4b1 ba8d42 eac776 3e2938")
    def pcx(pix,n):
        h=bytearray(128); h[:4]=bytes((10,5,1,8))
        h[8]=h[10]=n-1; h[12]=h[14]=72; h[65:69]=bytes((1,n,0,1))
        assert len(pix)==n*n and max(pix)<192
        return h+bytes(pix)+bytes((12,))+palette+bytes(768-len(palette))
    def inside(x,y,poly):
        return sum((a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]
                   for a,b in zip(poly,poly[1:]+poly[:1]))%2
    def raster(art,frame):
        pix=[]
        for y in range(32):
            for x in range(32):
                c=0
                if frame and 0<x<31 and 0<y<31:
                    c=1 if x in (1,30) or y in (1,30) else 11 if x in (2,29) or y in (2,29) else 13
                for color,poly in art:
                    if inside(x+.5,y+.5,poly): c=color
                pix.append(c)
        return pcx(pix,32)
    for late,name,icon in ((False,"KZSPEAR","KISPEAR"),(True,"KZLANCE","KILANCE")):
        vs=[]; fs=[]
        def solid(rings,colors):
            base=len(vs)
            for z,x,y in rings: vs.extend(((x,0,z),(0,y,z),(-x,0,z),(0,-y,z)))
            fs.extend(((base,base+2,base+1,colors[0]),(base,base+3,base+2,colors[0])))
            for r in range(len(rings)-1):
                i=base+4*r
                for k in range(4):
                    a,b=i+k,i+(k+1)%4
                    c=colors[k%len(colors)]
                    fs.extend(((a,b,a+4,c),(b,b+4,a+4,c)))
            i=base+4*(len(rings)-1)
            fs.extend(((i,i+1,i+2,colors[0]),(i,i+2,i+3,colors[0])))
        solid(((-8150,235,235),(-7200,395,395),(7250,365,365)),(2,3,4,2))
        solid(((-1400,410,410),(1750,410,410)),(13,2,3,2))
        metal=(8,9,10,9) if late else (5,6,7,6)
        collar=(11,12,12,11) if late else metal
        solid(((5300,420,420),(5940,740,620),(7290,620,410)),collar)
        if late:
            solid(((6450,1250,230),(7380,2450,380),(8180,1040,250)),collar)
            solid(((7100,530,285),(8400,1570,450),(10950,2200,350),(15300,12,12)),metal)
        else:
            solid(((6970,445,270),(8310,1190,395),(9950,970,290),(12950,12,12)),metal)
        assert len(vs)<256 and len(fs)<256
        uv=[(i%4*64+32,i//4*64+32) for i in range(16)]
        bone_tail=model[-7:]
        shape=bytearray(pack(">4H",len(vs),len(uv),2,1))
        for v in vs: shape.extend(pack(">hhhBBB",*v,0,0,127))
        for u in uv: shape.extend(pack(">HH",*u))
        shape.extend(pack(">BBBH",1,20,255,len(fs)))
        for a,b,c,m in fs: shape.extend(pack(">6H",a,m,b,m,c,m))
        shape.extend(bytes(3)+bone_tail)
        raw=head+shape*3+b"".join(frames)
        assert model_parts(raw)[3]==shapes
        (data/(name+".DDD")).write_bytes(raw)
        (data/(name+".PCX")).write_bytes(pcx([(y//16)*4+x//16 for y in range(64) for x in range(64)],64))
        art=[(1,((3,25),(18,10),(20,4),(29,2),(27,12),(21,15),(6,29),(3,28))),
             (3,((4,25),(20,10),(22,12),(6,27))),
             (metal[0],((17,12),(20,5),(28,3),(26,11),(20,14))),
             (metal[2],((19,11),(21,6),(28,3),(23,10))),
             (collar[1],((17,11),(21,15),(19,17),(15,13)))]
        if late:
            art[2]=(8,((17,12),(21,4),(29,2),(27,10),(24,13),(21,11),(20,15)))
            art += [(1,((16,8),(23,15),(20,18),(13,11))),
                    (12,((16,10),(21,15),(20,16),(15,11)))]
        (data/("="+icon+".PCX")).write_bytes(raster(art,True))
        tipw=10 if late else 6
        spear=[(1,((14,31),(13,14),(16-tipw,10),(16,0),(16+tipw,10),(19,14),(18,31))),
               (3,((15,30),(15,13),(17,13),(17,30))),
               (metal[0],((16-tipw+2,10),(16,2),(16+tipw-2,10),(16,13))),
               (metal[2],((16,2),(16,11),(16-tipw+2,10))),
               (collar[1],((12,12),(20,12),(18,15),(14,15)))]
        (data/("=KSFIRE"+str(2 if late else 1)+".PCX")).write_bytes(raster(spear,False))
    axe1=[
      (1,((4,26),(5,29),(8,30),(25,9),(26,6),(23,4),(20,6))),
      (3,((6,26),(7,28),(24,8),(23,6))),
      (1,((18,7),(14,7),(9,4),(5,4),(3,8),(3,14),(6,19),(10,20),(16,14),(20,13),(23,10),(22,6))),
      (6,((18,9),(14,9),(9,6),(6,6),(5,9),(5,14),(7,17),(10,18),(15,13),(19,12),(21,9),(21,8))),
      (7,((9,6),(6,6),(5,9),(5,14),(7,17),(10,18),(12,16),(8,15),(7,11))),
      (12,((19,8),(21,8),(20,10),(18,10)))]
    axe2=[
      (1,((3,25),(4,29),(8,31),(11,28),(27,10),(29,6),(27,3),(23,4),(20,6))),
      (4,((5,25),(6,28),(8,28),(26,8),(27,5),(24,6))),
      (11,((7,23),(9,25),(11,23),(9,21))),
      (11,((12,17),(14,19),(16,17),(14,15))),
      (1,((23,5),(29,7),(30,11),(27,16),(22,15),(18,14),(15,21),(10,23),(5,23),(2,19),(1,12),(2,7),(5,2),(8,2),(11,7),(15,8),(20,7))),
      (6,((23,7),(28,9),(28,11),(26,14),(22,13),(18,12),(16,14),(14,19),(10,21),(6,21),(4,18),(3,12),(4,8),(6,4),(8,6),(10,9),(15,10),(20,9))),
      (7,((6,4),(8,6),(6,10),(5,13),(6,17),(9,19),(13,18),(12,20),(10,21),(6,21),(4,18),(3,12),(4,8))),
      (12,((20,9),(23,8),(26,10),(24,12),(20,11))),
      (9,((21,9),(23,9),(22,11),(20,11)))]
    for i,art in enumerate((axe1,axe2),1):
        (data/("=KZAXE"+str(i)+".PCX")).write_bytes(raster(art,True))
        (data/("=KAFIRE"+str(i)+".PCX")).write_bytes(raster(art,False))
    write_cartoon_icons(data)
