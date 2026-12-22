"""Build player-sized, gravity-bound variants without modifying monster assets."""
from struct import pack_into, unpack_from

def write_forms(data, parts):
    for source, target, scale in (("BATANIM","KZDBAT",1.),("DRAGON","KZDDRACO",.63)):
        head,model,frames,shapes=parts((data/(source+".DDD")).read_bytes())
        assert len(shapes)==1
        model=bytearray(model)
        groups={a:[f for f in frames if f[0]==a] for a in {f[0] for f in frames}}
        keep=[f for f in frames if f[0] not in (1,2,10,11,20,21,22)]
        j,b=shapes[0]
        first=7+6*b
        def scaled(frame):
            f=bytearray(frame)
            for o in range(first,first+j*6,2):
                pack_into(">h",f,o,round(unpack_from(">h",f,o)[0]*scale))
            o=first+j*6
            for _ in range(4):
                if f[o]:
                    for q in range(o+1,o+17,2):
                        pack_into(">h",f,q,round(unpack_from(">h",f,q)[0]*scale))
                    o+=17
                else:
                    o+=1
            return f
        if scale!=1.:
            for v in range(unpack_from(">H",model,0)[0]):
                for o in (8+v*9,10+v*9,12+v*9):
                    pack_into(">h",model,o,round(unpack_from(">h",model,o)[0]*scale))
        def part(action, sequence):
            for frame in sequence:
                f=bytearray(frame)
                # No authored root displacement: only ordinary player movement.
                f[0]=action
                f[1]=0
                pack_into(">hh",f,3,0,(26 if source=="BATANIM" else 21) if action==2 else 0)
                keep.append(f)
        air=groups[21]
        idle=air[::2]
        run=air[::2] if source=="BATANIM" else groups[3]
        part(1,idle)
        part(2,run)
        if source=="DRAGON":
            part(10,groups[10])
            part(11,groups[11])
        else:
            # Both attacks reuse the stock articulated wing sweep at different phases.
            part(10,(air+air)[5:21])
            part(11,(air+air)[16:34])
        part(20,air[:3])
        part(21,air)
        part(22,air[-4:])
        assert keep[0][0]==0
        pack_into(">H",head,6,len(keep))
        raw=head+model+b"".join(map(scaled,keep))
        _,_,check,_=parts(raw)
        assert {0,1,2,6,7,10,11,20,21,22}<={f[0] for f in check}
        (data/(target+".DDD")).write_bytes(raw)
        print(f"{target}: {len(check)} validated native frames")
