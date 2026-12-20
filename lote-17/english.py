"""Retain numeric phrase IDs. English is the only edited locale."""
from pathlib import Path
import re,struct,sys,json
root=Path(sys.argv[1])
p=root/'ENGLISH.LAN'
src=p.read_bytes()
count=struct.unpack_from('>I',src)[0]
offset=struct.unpack_from('>'+str(count)+'I',src,4)
assert count==475 and offset[0]==4+4*count
rows={}
for i in range(1,count):
    start=offset[i-1]
    stop=src.index(b'\0',start)
    assert stop+1==offset[i] or (i==count-1 and stop==offset[i])
    rows[i]=src[start:stop].decode('latin1')
fix={73:('Dilligence:','Diligence:'),79:('Badge of Dilligence','Badge of Diligence'),474:('Ex Pharoh','Ex Pharaoh')}
if '--prepare' in sys.argv:
    for i,(old,new) in fix.items():
        assert rows[i]==old
        rows[i]=new
    # The original compiler includes the end sentinel in the phrase count.
    # Terminate it so a request for the final ID yields a bounded empty string.
    data=bytearray(4+4*count)
    struct.pack_into('>I',data,0,count)
    for i in range(1,count+1):
        struct.pack_into('>I',data,i*4,len(data))
        data.extend(rows.get(i,'').encode('latin1')+b'\0')
    p.write_bytes(data)
else:
    assert src[offset[-1]:]==b'\0'
    assert all(rows[i]==new for i,(old,new) in fix.items())
    srcs='\n'.join(re.sub(r'//.*','',f.read_text('latin1')) for f in root.glob('*.SRC'))
    ids=set(map(int,re.findall(r'StringLanguage\((\d+)\)',srcs)))
    assert all(rows.get(i) for i in ids if i)
    print('English:',len(rows),'phrase slots,',len(ids),'literal IDs and trailing terminator checked')
    if '--catalog' in sys.argv:
        output=Path(sys.argv[sys.argv.index('--catalog')+1])
        output.write_text(json.dumps([dict(id=i,en=s,pt_BR='') for i,s in rows.items()],ensure_ascii=False,indent=2)+'\n',encoding='utf8')
