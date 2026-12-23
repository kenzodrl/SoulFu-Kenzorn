"""Prepare an append-only town population patch using the reversible SRF reader."""
from pathlib import Path
import base64,hashlib,json,struct
import numpy as np
from sfpipe import sdf,srf,roomworld
p=Path(__file__).parent
src=sdf.open_source(p/'datafile.sdf')
raw=src.read('TOWN000.SRF');old=srf.decode(raw,'TOWN000.SRF');room=srf.decode(raw,'TOWN000.SRF')
assert srf.encode(old)==raw and len(room.groups)==1 and len(room.groups[0])==32
# Roles, safe home positions in unrotated SRF-space, facing (256 steps).
people=[(0,27,30,0,'Town Guard'),(1,-7,-18,64,'Blacksmith'),
        (2,8,-15,64,'Market Worker'),(3,-12,13,0,'Villager'),
        (4,-13,-8,32,'Town Elder'),(5,14,3,128,'Farmer'),
        (6,18,18,192,'Traveler'),(7,34,-14,128,'Town Guard')]
pieces,_=roomworld.assemble(src,old,'TOWN000.SRF')
grid=roomworld.heightmap(old,pieces).astype('int32')
new_records=[]
for role,x,y,facing,name in people:
    r=5 if role in (0,7) else (2 if role==1 else 4)
    q=grid[512+4*y-r*4:513+4*y+r*4,512+4*x-r*4:513+4*x+r*4]
    h=grid[512+4*y,512+4*x]
    assert abs(h)<200 and (abs(q-h)<300).all(),(name,x,y)
    z=max(0,round(h*256/409.6))
    t=srf.Thing(b'CVILLAGE.RUN\0',0xF0|(8+role),0,facing,(256*x,256*y,z))
    room.groups[0].append(t);new_records.append(t.pack())
data=srf.encode(room)
assert srf.encode(srf.decode(data,'TOWN000.SRF'))==data
assert [t.pack() for t in room.groups[0][:32]]==[t.pack() for t in old.groups[0]]
changes=srf.compare(old,room)
assert set(changes['gameplay'])=={'objects'} and not changes['visual'] and not changes['counts']
after_pieces,_=roomworld.assemble(src,room,'TOWN000.SRF')
assert np.array_equal(roomworld.heightmap(room,after_pieces),grid)
offset=struct.unpack_from('>I',raw,40+9*4)[0];assert len(raw)==offset+4+32*22
assert raw[:offset+2]+struct.pack('>H',40)+raw[offset+4:]+b''.join(new_records)==data
sha=lambda x:hashlib.sha256(x).hexdigest()
payload={'name':'TOWN000.SRF','before':sha(raw),'after':sha(data),'append_hex':b''.join(new_records).hex(),'object_offset':offset,'count_before':32,'count_after':40,'roles':people}
(p/'payload.json').write_text(json.dumps(payload,indent=2)+'\n');(p/'TOWN000-new.SRF').write_bytes(data)
print('NPCs:',len(people),'room collision/door/waypoint/textures unchanged; original records exact',payload['before'],payload['after'])
