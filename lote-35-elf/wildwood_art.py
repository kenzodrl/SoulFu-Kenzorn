"""Produce native Wildwood art from the stock left-hand rig and indexed format."""
from math import sin, tau
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

data = Path(sys.argv[1]) / 'datadir'
def plus(a,b): return tuple(x+y for x,y in zip(a,b))
def scale(a,k): return tuple(x*k for x in a)
def vec(a,b): return plus(a,scale(b,-1))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def unit(a): return scale(a,1/(dot(a,a)**0.5))
def cross(a,b):
    x,y,z=a
    r,s,t=b
    return y*t-z*s,z*r-x*t,x*s-y*r

def forked_bow(stock):
    assert unpack_from('>HHBBH4B', stock) == (4, 0xbfff, 0, 3, 3, 0, 1, 2, 3)
    out = bytearray(stock[:12])
    off = 12
    for pose, expected in enumerate(((70,39),(70,41),(80,56))):
        nv,nuv,nj,nb = unpack_from('>4H', stock, off)
        assert (nv,nuv) == expected and (nj,nb) == (2,1)
        off += 8
        v = [stock[off+9*i:off+9*(i+1)] for i in range(nv)]
        off += nv*9
        uv = [stock[off+4*i:off+4*(i+1)] for i in range(nuv)]
        off += nuv*4
        layers = []
        for mat in range(4):
            enabled = stock[off]
            off += 1
            if not enabled:
                layers.append((b'',[]))
                continue
            assert enabled == 1
            mode,alpha,ntri = unpack_from('>BBH',stock,off)
            off += 4
            tri = [list(unpack_from('>6H',stock,off+12*i)) for i in range(ntri)]
            assert all(0 <= p < nv and 0 <= t < nuv for face in tri for p,t in zip(face[::2],face[1::2]))
            layers.append((bytes([enabled,mode,alpha]),tri))
            off += ntri*12
        stock_bones = stock[off:off+7]
        off += 7
        # Match both animated limbs, not the string or arrow material. Add
        # living-wood forks with six emerald leaves, and a chunky golden grip.
        limb0 = tuple(range(17))
        limb1 = tuple(range(17,34)) if pose < 2 else tuple(range(41,48))+tuple(range(60,70))
        axial = (.94,0,.34) if pose==0 else (0,0,1)
        facing = (-.34,0,.94) if pose==0 else (-1,0,0)
        depth = (0,1,0)
        material, tris = layers[0]
        assert material
        def textel(x,y):
            uv.append(pack('>hh',x,y))
            return len(uv)-1
        bark,edge,leaf,vein,metal=(textel(*p) for p in ((16,16),(16,32),(32,16),(32,32),(48,16)))
        def vtx(p):
            v.append(pack('>hhh3B',*(round(x) for x in p),0,0,63))
            return len(v)-1
        def tri(a,b,c,t):
            tris.append([a,t,b,t,c,t])
        def mesh_leaf(root, direction, length, width, accent):
            d = unit(direction)
            side = unit(cross(d,depth))
            bottom = vtx(root)
            left = vtx(plus(root,plus(scale(d,length*.40),scale(side,width))))
            point = vtx(plus(root,scale(d,length)))
            right = vtx(plus(root,plus(scale(d,length*.45),scale(side,-width))))
            spine = plus(root,scale(d,length*.44))
            fore = vtx(plus(spine,scale(depth,width*.43)))
            back = vtx(plus(spine,scale(depth,-width*.43)))
            for i,(u,w) in enumerate(((bottom,left),(left,point),(point,right),(right,bottom))):
                tri(u,w,fore,accent if i%2 else vein)
                tri(w,u,back,accent)
        def tube(points,radii):
            prev = None
            for i,(pos,radius) in enumerate(zip(points,radii)):
                d = unit(vec(points[min(len(points)-1,i+1)],points[max(0,i-1)]))
                left = unit(cross(d,depth))
                ring = [vtx(plus(pos,scale(x,radius))) for x in (depth,left,scale(depth,-1),scale(left,-1))]
                if prev:
                    for j in range(4):
                        k=(j+1)%4
                        tri(prev[j],prev[k],ring[k],bark if j%2 else edge)
                        tri(prev[j],ring[k],ring[j],bark if j%2 else edge)
                else:
                    tri(ring[0],ring[2],ring[1],edge);tri(ring[0],ring[3],ring[2],edge)
                prev=ring
            tri(ring[0],ring[1],ring[2],bark);tri(ring[0],ring[2],ring[3],bark)
        for indexes in (limb0,limb1):
            pts = [unpack_from('>3h',v[i]) for i in indexes]
            sign = 1 if sum(dot(p,axial) for p in pts)>len(pts)*1800 else -1
            direction = scale(axial,sign)
            projected=sorted(pts,key=lambda p: dot(p,direction))
            center=lambda q: tuple(sum(row[k] for row in q)/len(q) for k in range(3))
            root=center(projected[6:10])
            mid=plus(root,plus(scale(direction,1850),scale(facing,1150)))
            flare=plus(mid,plus(scale(direction,1550),scale(facing,1800)))
            tip=plus(flare,plus(scale(direction,1700),scale(facing,470)))
            tube([root,mid,flare,tip],[620,530,380,90])
            mesh_leaf(mid,plus(direction,scale(facing,1.15)),2700,720,leaf)
            mesh_leaf(flare,plus(direction,scale(facing,.76)),2750,900,leaf)
            mesh_leaf(flare,plus(scale(direction,-.28),facing),2100,620,leaf)
        grip = (1040,1320,2200) if pose==0 else (0,0,1540)
        for sgn in (1,-1):
            mesh_leaf(plus(grip,scale(facing,1100)),plus(facing,scale(axial,.7*sgn)),2310,820,metal)
        out += pack('>4H',len(v),len(uv),nj,nb)
        out += b''.join(v)+b''.join(uv)
        for flags,faces in layers:
            if not flags:
                out += bytes([0])
                continue
            out += flags+pack('>H',len(faces))
            out += b''.join(pack('>6H',*f) for f in faces)
        out += stock_bones
    assert off < len(stock)
    out += stock[off:]
    return out

stock=(data/'LBOW.DDD').read_bytes()
model=forked_bow(stock)
assert len(model)>1.5*len(stock)
(data/'KZWILDBW.DDD').write_bytes(model)

# Exact 64px inventory tile derived from the approved Wildwood reference.
# The model and its material use their own assets.
from base64 import b64decode
stock_icon = b64decode(
    "CgUBCAAAAAA/AD8AZABkAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP///////////////////////////////wABQAABAEAA"
    "QAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/AAD/AADDAMHaweXC58Hl"
    "wdrCAMHaw+fB2OAAwdLC5cHowefB1wDB2cHlxOfB0sIAwgDB5sHuwfPB6sH0werB7sHwwe/B6sH2wfXB6MHawdfeAMHSwdjB"
    "8MH5wenB5sHnwvHB8sH3wfPB9cHzwdrB2ADCAMHwwel6K1u9wdHB1sHgrHgqg8H+wfHB9ML4wfzB98LywfHB98H7wfjB/MH4"
    "wfvB+ML3wvvC+MH7wfnB8sL0w/jB+cH0wf2XKoC9wtbB0cHMgDs6mcH4wdIAwgDB7sHpSggRKEXCUk8RBVa7t8W5v8HFvrm7"
    "w7nEu8S5wrvBxsHFv8W5u4xJvbhQWFJFTxEOl8H4wgDCAMHnwfavKE8RwggFwggNEQTCAcMFBBEpEcMFwgEFCA0IwwEEBQ1Q"
    "KBEBwgUEBUCswePB/pIFwggNUimOwd7B7sHZAMIAweTB7sHWVhEINzoSwirCOys3whI7NyoSE8I7wjcSKjdHSjs3whLCNzsP"
    "KgsqOxIOSrbB0prB7JIqOjcJDVLBxMHoweTCAMMAwe/B1nVFCoSznqCzwcOyqbTCnLXBwK6ho6XCwKicqMLCwcPBwrWfnLLB"
    "wLScpKOys56Pv8H+Tj3B7K+etYw3EVzBzMHxwwDDAMHuweGBEQpWwp+wqJ6dorHCnbDBwLzBw63CnqGnpaehn6WfosKnqMKe"
    "oK/BwcHAsa2Gwpo9TsHtwcKnpFwKDmnBy8HowwDDAMHuweJ4EQVPn7HB28HDoJygwcLCw8LHwdPB3cHOwcHBxsHTwcfBw8LC"
    "sJ21wsPB28HHwcXBwcHGwdPBx8HGvU2GwdI9OT3B1cHswcKkVwgNacHcwfTB0sIAwgDB5sHquEURBFuosMHcwcyRjpW8wcXB"
    "xMTMwcvExL3BxMHBwsDBwcHEvcHEv8HEv8HOwdbB4sHjwdGawf6JPTg8h8H+s6dhCQhFkMHNwdrCAMIAwfDB6WDCEQl6qKfB"
    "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"
    "wwDEAMH0vlYKesKgwc+TPyIPe0s2hl4UwyY1RkR8weKNwczB68HegGDCZnLCZsJoZ8JlwmtvcICswdWtooU3SbfB88HZwwDE"
    "AMH5vlUKeqiwwcuTPyZ7SzaGVBQkwiY/wkZZfsHQj4qOwc2FYGZnYcJnZGvCZHHDb3CArMHVs6aEN0m3wfPB2cMAxADB8b5J"
    "B1KjscHQkzSDTTaGew8jwiQ+REZZYMHKq3iBvMHigGNnwmFoYWtqZGVxwmtvdH6swdCzpGkJOrbB9sHYwwDEAMHxvlUJVqWx"
    "wf69eUs2gl4UJCYWP8JGWVy/weKOeKvB7MHgfmBiZ8Rha2PCZWxjbnB+rMHVs6ZzBDq3wfXB2cMAxADB+b5KCnqywdvC0og2"
    "glQUJCMiP8JGWXXBzMHijneKwdTB4oVgZmFmw2HCZMJqa2RjZXF+rMHPsKd9Ckm3wfXB5MMAxADB9L5VN3qzwd+IPcH6tzMW"
    "JBYUP1FEWX69we2RaYHBy8HthWDCZ2FnYWdlZGVqY8NrZW9+rMHHoqmEN0m3wfTB2cMAxADB8cHMczpWrcHbwcjCPcHShw8m"
    "NUZEfJCUweHB7JB3iq/B7MHQfmVyw2hhaGtkbsNjwmtkbX6swcCfpn86VrzB8MHZwwDEAMH0wcRWC1vBw8Hbwcg9OE69wl6E"
    "lYu9wezB1cHMi1CBwc7B7cHhhWNyYWdoZ2hnZGprY2xuamtkdICswcWuqXMOVbnB78QAxADB8sHJwkrBwcHZmolOPYnB4cHQ"
    "wdTC3sLMkFopH1Crwf7B1pF1ZWbEaGRlZGPCamNsa2pkdIC4wdXBwKl3C0m3wfLB2MMAxADB6sHNrMHjwf6JwjhOrYqOwniK"
    "jndYUSlXd4rB0MHVhFxyaGVnwmjCZMJrY2pramxqa2R1gLjB3LCcUA1Jt8HzxADEAMHmwe3B5pqJwjk4TI6EeHd4WlDCV8Ja"
    "r8HBwePB3YBcdW5xcnB2csRxcG9sbcJsbWh0gLjB1bOoXAs6mcHqwdjDAMIAweTB58H6wf7B58ROiJHB3cH+wdXBwZOHjoqB"
    "q8Hfwf7B4L+Fan3KdnXIdnWArMHGwsCACzq3wf7B7sHYwgDCAMHlweq+mL3B/sH6msHIwePB7b2+wf7B2T2IwdzB1MHdwe3B"
    "1biLXHR1dHBsdMNxwnRwdMJ1dHDEdHZwfrbBwaKmdxFSi5nBysHowdkAwgDB58HqesJFhMHfwuPB7MHLkLvB2cKJwcjB3MHj"
    "weLBzJBcdn/CfcV/w33Lf35/gLjBwaGpijooSUCYwfnB1wDCAMHowfZiwhELhLWywdTB0MHiwd+XmsHIwerB4cHVvcKRxJaV"
    "xpaVwpHClsKqlsKqrKuWlcKRv8HdrqaFN8IRKJjB+sHYAMIAweXB66tFEQldwqfB3cH6wf7ChsHpwezB48HVwsTBxcHGwcXB"
    "xsHEwcbDxcPBwcvBxMLBwcTBwcHOwcvBz8HOw8/BxLyrr8HUwd+ypn0KDkCFwczB88HZAMIAweTB6sHieBEEUp+ywf7B43tL"
    "msHjwdvBwsHHw9zB1MHOwc/C3MLbwce0pcHCwcfB28LcwdPBzsHGwd3B38HcwdPC28HHtZ6uwcPBx7WkWAgNacHUwfPB2MIA"
    "wwDB7sHhiigJUp20wclLPJnB3MHAp6SxwcDBw8HHr8KgsLG0sKCfnaWosLSwoqGgwcbB08HBs6ihsq7Cnae0pqRpCQ5cwdDB"
    "58MAwwDB8cHWfkUOfLSOwjbB0sHbqbTCnLXBwbGppJ2xsqejprXBwsHDtbKfo7C1qZzCqbPBwqOcsLSpwcKyop+1jDcRacHM"
    "wfDDAMIAweTB7sHeXBEJOlUUwf8Pg1lRSkVBU11EKSdbe0w7QErCXXpdTDtAVF1eQkEpSlTCRcJKWXpMO0ldSQkNUsHPwejB"
    "5MIAwgDB58HzvVBPEcIIBQgEDREExQECDRAMBcUBBQ0ExQEGJ8INAQXDAQQRDsIEwgUIDU8plcHhwfHB2ADCAMHowfd9KE8o"
    "RVLCT8IRXJWSjMSSlq+Vw5KMksSVksKMw5Kvq5iSlcOSlX3CEUVPUk8oTyhAt8H5wdgAwgDB58HzSgUpq8HMwcTB1JFPAV3B"
    "/cH3wvzB98H5wfrB98HywffB+8H3wfrC/ML7wfnC98T8wfnB8cH3wfbB+cH3wfvB/MH1wf2HAU+Pwc/By8HJuFLCB5fB7cHX"
    "AMIAweXB87qTtsHgwfXB9MH1wc2rjJnB5sHYwdLC18HSwwDB0cMAwdLB18IAwdLEAMHXwdLCAMHSwwDB0sHRwdLB6bqHq8HL"
    "wfnB88H3weG4k5fBzcHowdkAwgDB18HawfnB/cH6we7B5ADB0sHuwfTB/cH7wdjgAMHSwfXB/cH4we/B2QDB2MHuwfbB/cH8"
    "wfHB18IAxwDB0ukAwtLFAMHSwdcAwdLB18MA/wAADP8A//zXIPPQMOzHMOvGHe7FF/O8M+a+KOi9FN29G9W8HNy3He6wLOSw"
    "GN2uG9ylR9+lL96kFdarIdekNNWgRNWgKNOdQ9GeQ9GeQtGdQ9CeRNCeQtCdRNCdQ9CdQtWdOdCeQNCdQdCdQNKcQ9GcQdCc"
    "QtKcP9WbJ9aWHdSNIM2yKM2hJc+dRc+dRM6dRc+dQ8+dQs+dQc+cQ82ZQsyXQ82ZOb+9nMSuIXPVcUC4SMOhHMKZJqyfXVWe"
    "U8mUPMaPOsiTHceOHsGKNcCJOMGJKceJFL+IKbuLObeGM7uQF7GJGZmPgp2LPI6MgzmNOM6CEsx8Fb6CKr6AELWBLKh9L7CA"
    "E697EcJyF7ZvFa90GbFqGqZ0HKZqEp97IZ5yJ55sGp5pEpxoEZtoEZ9nEJ1nEZxnEJtnEZtnEJtnD7JmEp9mEJ5mEZ5mD55l"
    "EJ1mEJ1lEZ1lD5xmD5pmD6JkEZxkD5tjD5pjDaJhEqBYE5Z3P5N3FZJsJpRjGZViDpRfEZVfC5JcD5NZEoZ2UIhkH4dcFYZX"
    "E3ZwT3RbJVVlMipsKY5SE31SF3RTFXJOF39IE4A/DXBHFG1AD2dPEGZKGGVGFWRADWM8C1dEFlc7D0k/FCdCGv8A/54tAYws"
    "A4gxA4grAn4wBIArA30oApYkAYUhAYAkAn8gAXskAnUlAncdAWI3C1o1DFY2DGcuB2wlAlcqB20hA2cfAmAgA1YfA2caAlkY"
    "AU43DkY2DUswCT82Cjk0EDouC0YoCT0mCzUpDDUkDEwdAz0dBUsWAT8VAjQgCDQbBjMYBTMTAiIrESgiDCYeCi4aBisaBx0a"
    "CS0XBCkXBCUXBRgWDg8XEiwUAycUBCEUBRkUBw8UEAsTDwoTDAYSDTkOAiUOAx0QBRoPBhsKAhAPCBELBA8IAw4DAAgQDAMR"
    "CgUOCQIQCgENCgUKBgELCAUGBAUCAQIBAQAPCgANCgAMCQALCwAKCwAKBwAJCgAICQAIBgAHCgAFCgAHBwAFBQAECgADBwAA"
    "BAAAAOzchg=="
)
assert stock_icon[:4] == bytes([10, 5, 1, 8]) and stock_icon[-769] == 12
(data/'=IWILD.PCX').write_bytes(stock_icon)

side = 64
header = bytearray(128)
header[:4] = bytes([10,5,1,8])
pack_into('<6H', header, 4, 0,0,side-1,side-1,side,side)
header[65] = 1
pack_into('<2H', header, 66, side, 1)
pix = bytearray()
for y in range(side):
    for x in range(side):
        wav = sin(tau * (y / 16 + .18 * sin(tau * x / 64)))
        v = (32 if (x // 8) % 4 == 2 else 12) + round(5*wav)
        if y < 12:
            if x < 6: v = 42 if y < 6 else 43
            elif x < 10: v = 44 if y < 6 else 45
            elif x < 15: v = 46
        pix.append(v)
palette = bytearray(768)
for i in range(1,64):
    k = i % 20
    rgb = (42+3*k,64+3*k,24+2*k) if i < 24 else (94+3*k,78+3*k,27+2*k)
    palette[3*i:3*i+3] = bytes(rgb)
for i,rgb in {42:(119,79,43),43:(166,113,68),44:(61,158,88),45:(165,224,118),46:(205,148,57)}.items():
    palette[3*i:3*i+3]=bytes(rgb)
(data / 'KZWILD.PCX').write_bytes(header + pix + bytes([12]) + palette)
print('ELF_WILDWOOD art: forked living-wood geometry, gold grip and 64px inventory icon')
