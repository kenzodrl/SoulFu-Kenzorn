"""Build player-sized flight and distinct bite/ranged variants from the monster rigs."""
from struct import pack_into, unpack_from
from math import sin, cos, sqrt, pi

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
                elif action==10:
                    # A readable two-claw rake: rise and tuck both legs,
                    # brace/flare wings, thrust both feet down and forward,
                    # then recover. Bones are rotated with the new joints.
                    def curve(t,keys):
                        for (a,x),(b,y) in zip(keys,keys[1:]):
                            if a<=t<=b:
                                u=(t-a)/(b-a)
                                return x+(y-x)*(.5-.5*cos(pi*u))
                        return keys[-1][1]
                    wind=curve(index,[(0,0),(8,1),(13,0),(29,0)])
                    strike=curve(index,[(0,0),(8,0),(13,1),(17,.82),(23,.25),(29,0)])
                    old=[unpack_from(">hhh",f,first+6*k) for k in range(j)]
                    new=[]
                    # Lift the chest visibly, then snap the trunk forward.
                    for k,(x,y,z) in enumerate(old):
                        pitch=.24*wind-.27*strike
                        dy,dz=y+260,z-4100
                        yy=dy*cos(pitch)-dz*sin(pitch)-260
                        zz=dy*sin(pitch)+dz*cos(pitch)+4100
                        yy+=1000*strike-420*wind
                        zz+=850*wind-900*strike
                        # Wing brace: visible shoulder-to-wing-tip fold and rebound.
                        if k in (0,1,2,3,4,5,6,7):
                            w={0:.15,1:.15,2:.28,3:.28,4:.54,5:.54,6:1.,7:1.}[k]
                            x*=1.-w*(.21*wind+.25*strike)
                            yy-=w*(400*wind+1250*strike)
                            zz+=w*(1100*wind+600*strike)
                        new.append([x,yy,zz])
                    for hip,knee,foot,side in ((18,20,22,1),(19,21,23,-1)):
                        base=new[hip]
                        # Joint chains move together, with farthest travel in claws.
                        for k,w in ((knee,.55),(foot,1.)):
                            x,y,z=new[k]
                            dy,dz=y-base[1],z-base[2]
                            turn=-.48*wind+1.25*strike
                            new[k]=[x+side*w*(1350*wind-420*strike),
                                    base[1]+dy*cos(turn)-dz*sin(turn)+w*(420*wind+2050*strike),
                                    base[2]+dy*sin(turn)+dz*cos(turn)+w*(1400*wind-650*strike)]
                    new=[tuple(round(v) for v in xyz) for xyz in new]
                    for k,xyz in enumerate(new):
                        pack_into(">hhh",f,first+k*6,*xyz)
                    def norm(v):
                        size=sqrt(sum(x*x for x in v))
                        return tuple(x/max(size,1.) for x in v)
                    def diff(a,b):return tuple(x-y for x,y in zip(a,b))
                    def cross(a,b):
                        return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
                    for k in range(b):
                        lo,hi=unpack_from(">BHH",model,len(model)-b*5+5*k)[1:]
                        a1=norm(diff(old[hi],old[lo]));a2=norm(diff(new[hi],new[lo]))
                        v=cross(a1,a2);denom=1.+sum(x*y for x,y in zip(a1,a2))
                        if denom>.05 and any(v):
                            n=unpack_from(">hhh",frame,7+6*k)
                            u=cross(v,n);vv=cross(v,u)
                            pack_into(">hhh",f,7+6*k,*(max(-32768,min(32767,round(x+y+z/denom))) for x,y,z in zip(n,u,vv)))
                else:
                    # Ranged: draw the mouth back, then release the fireball.
                    for joint,w in ((8,.20),(9,.14),(14,.82),(15,1.),(16,.9),(17,.66)):
                        o=first+6*joint
                        x,y,z=unpack_from(">hhh",f,o)
                        y+=round(850*w*envelope)
                        if joint in (16,17):z-=round(1400*w*envelope)
                        if joint in (14,15):z+=round(640*w*envelope)
                        pack_into(">hhh",f,o,x,y,z)
                result.append(f)
            return result
        if source=="DRAGON":
            part(10,strike_frames(10,(air*4)[2:32],13))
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
        if source=="DRAGON":
            attack=[frame for frame in check if frame[0]==10]
            assert len(attack)==30
            span=lambda seq,k:max(p[k] for p in seq)-min(p[k] for p in seq)
            for joint in (22,23):
                claws=[unpack_from(">hhh",frame,first+joint*6) for frame in attack]
                assert span(claws,1)>3000 and span(claws,2)>1200
                assert claws[13][1]>claws[2][1]+1800
            chest=[unpack_from(">hhh",frame,first+10*6) for frame in attack]
            assert span(chest,2)>950
        (data/(target+".DDD")).write_bytes(raw)
        print(f"{target}: {len(check)} validated native frames")

