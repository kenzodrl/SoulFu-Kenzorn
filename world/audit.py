"""Audit the final SDF against the room format and MAPGEN of the pinned engine."""
from pathlib import Path
from struct import unpack_from
import sys,re,collections

root=Path(sys.argv[1])
def script(name):
    return re.sub(r'//[^\n]*','',(root/(name+'.SRC')).read_text(encoding='latin1'))
def u16(data,pos): return unpack_from('>H',data,pos)[0]
def offset(data,pos): return unpack_from('>I',data,pos)[0]
def read_room(file):
    data=file.read_bytes()
    wall=offset(data,52)
    waypoint=offset(data,64)
    objects=offset(data,76)
    walls=u16(data,wall)
    doors=sum((data[wall+4+i*3]&15)>=3 for i in range(walls))
    groups=u16(data,objects)
    p=objects+2
    entries=[]
    for _ in range(groups):
        n=u16(data,p)
        p+=2
        for i in range(n):
            assert p+22<=len(data),file.name
            entries.append(data[p:p+12].split(b'\0',1)[0].decode('latin1'))
            p+=22
    return doors,data[waypoint],groups,entries

rooms={p.stem:read_room(p) for p in sorted(root.glob('*.SRF'))}
generated=set(re.findall(r'FILE:([A-Z0-9_]+)\.SRF',script('MAPGEN')))
assert not generated-rooms.keys(),generated-rooms.keys()
print(len(rooms),'room files,',len(generated),'literal generator references')
other='\n'.join(script(p.stem) for p in root.glob('*.SRC') if p.stem!='MAPGEN')
for name in sorted(rooms.keys()-generated):
    doors,waypoints,groups,entries=rooms[name]
    print(name,'candidate walls',doors,'waypoints',waypoints,'groups',groups,'objects',len(entries),
          'other script literal',name+'.SRF' in other, 'scripts',sorted({n for n in entries if '.RUN' in n}))
counts=collections.Counter(name for _,_,_,objects in rooms.values() for name in objects)
print('PFLUFF object names',[(n,c) for n,c in counts.items() if 'FLUFF' in n])
for name in ['CSNAKE','CWATCHER','COGRE','CCOPTER','CLUMPKIN','CDRAGON','CWHELP','CKITTEN','CRAT','CLIZZER','CWRAITHE','CZOMBI','CSKULTON']:
    text=script(name)
    assert (root/(name+'.RUN')).stat().st_size
    models=set(re.findall(r'FILE:([A-Z0-9_]+)\.RDY',text))
    missing=sorted(n for n in models if not (root/(n+'.DDD')).exists())
    print(name,'static spawns',counts[name+'.RUN']+counts[name+'.SRC'],'models',len(models),'missing',missing,
          'callbacks',','.join(re.findall(r'^int (Spawn|AIScript|ModelSetup|Event|FrameEvent)\(',text,re.M)))
