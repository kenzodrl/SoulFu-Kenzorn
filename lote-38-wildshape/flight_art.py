"""Build player-sized flight and distinct bite/ranged variants from the monster rigs."""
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
        def strike_frames(action,sequence,contact):
            result=[]
            for index,frame in enumerate(sequence):
                f=bytearray(frame)
                # Use the authored native wing/neck motion. Exaggerate the
                # strike silhouette around the engine's real contact frame,
                # with a distinct recoil after releasing the projectile.
                envelope=max(0., 1.-abs(index-contact)/(contact+3.))
                if source=="BATANIM":
                    for joint in range(j):
                        o=first+6*joint
                        x,y,z=unpack_from(">hhh",f,o)
                        if action==10:
                            if joint in (0,1,2): y+=round((1900 if joint==0 else 1150)*envelope);z-=round(750*envelope)
                            if 3<=joint<=8: x=round(x*(1-.18*envelope));y+=round(900*envelope)
                        else:
                            if joint in (0,1,2): y+=round((900 if joint==0 else 340)*envelope);z+=round((1300 if joint==0 else 620)*envelope)
                            if 3<=joint<=8: x=round(x*(1+.09*envelope));z+=round(500*envelope)
                        pack_into(">hhh",f,o,x,y,z)
                else:
                    for joint,w in ((8,.20),(9,.14),(14,.82),(15,1.),(16,.9),(17,.66)):
                        o=first+6*joint
                        x,y,z=unpack_from(">hhh",f,o)
                        y+=round((1800 if action==10 else 850)*w*envelope)
                        if action==11 and joint in (16,17):z-=round(1400*w*envelope)
                        if action==11 and joint in (14,15):z+=round(640*w*envelope)
                        pack_into(">hhh",f,o,x,y,z)
                result.append(f)
            return result
        if source=="DRAGON":
            part(10,strike_frames(10,groups[10],6))
            part(11,strike_frames(11,groups[11],6))
        else:
            # One whole-body bite and a different wide-wing sonic cast.
            part(10,strike_frames(10,(air+air)[5:21],4))
            part(11,strike_frames(11,(air+air)[16:34],5))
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

