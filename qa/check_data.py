"""Check the extracted file actually shipped to Windows."""
from pathlib import Path
import sys, json, hashlib

data = Path(sys.argv[1])
version = Path(__file__).with_name('VERSION').read_text().strip()
src = {p.stem for p in data.glob('*.SRC')}
run = {p.stem for p in data.glob('*.RUN') if p.stat().st_size}
assert src == run and len(run) == 288, (len(src), len(run), src ^ run)
assert {'CVILLAGE','KZBAG','KZPRIEST','KZPRITES','KZPBOLT','KZPSANC','KZPGLOW','KZTAME','KZDRUID','KZDWEB','KZDFIRE','KZDAIR','KZDBEARF','KZDSHIFT'} <= run
assert {'=KPBOLT.PCX','=KPSANC.PCX','=KPWARD.PCX','=KPCLNS.PCX','=KPBLES.PCX','=KPCONS.PCX','=KPLOCK.PCX','=KPFRAME.PCX','=KPFOCUS.PCX','=KPWGLO.PCX','=KPBGLO.PCX'} <= {p.name for p in data.glob('*.PCX')}
assert len(list(data.glob('*.SRF'))) == 146
assert (data/'KZWILDBW.DDD').is_file() and (data/'KZWILD.PCX').is_file() and (data/'=IWILD.PCX').is_file()
assert (data/'=ITAME.PCX').is_file()
assert len(list(data.glob('*.DDD'))) == 321
assert len(list(data.glob('KZ*.JPG'))) == 31
for name, token in [('WMAIN', 'SoulFu: Kenzorn v' + version), ('WSAVE', 'Overwrite?'),
                    ('CSQUIRE', 'STANDARD.KZJUMP'), ('STANDARD', 'KZJUMP'),
                    ('WCONTROL', 'R-Stick'), ('WCONTROL', 'DPadL'),
                    ('WSCREEN', 'FILE:KZINTRO.RUN'), ('WLOADER', 'KZSKIN.PANEL')]:
    assert token.encode() in (data / (name + '.RUN')).read_bytes(), (name, token)
print(f'Kenzorn {version}: 288 script pairs, 20 menu tiles, 11 town textures, 146 rooms, 321 models')
assert (data/'CONFIG.DAT').read_bytes()[279]==1
assert b'AutoAim(1.5, 0.15, self.spin' in (data/'IGONNE.SRC').read_bytes()
assert b'if((device>>8) != i)' in (data/'WCONTROL.SRC').read_bytes()

# Verify the shipped joystick camera defaults for each player.
for player in range(4):
    offset = 280 + 32 * player
    assert (data / 'CONFIG.DAT').read_bytes()[offset:offset+4] == bytes((25, 28, 24, 27))
# Both dedicated models must be present in the packaged SDF and referenced by the gun script.
for model in ('KZSNIPER','KZBAZOOK'):
    datafile=(data/(model+'.DDD')).read_bytes()
    assert datafile[5:8]==bytes([3,0,3]) and len(datafile)>1000
    assert (model+'.RDY').encode() in (data/'IGONNE.SRC').read_bytes()

# Inventory frames, radial icons and airborne projectiles in the shipped data.
for script,prefix,numbers,side in [('ITEMREG','KI',[0,1,2,3,4,15,16],64),
                                   ('ITINKER','KB',range(1,9),32),
                                   ('PGRON','KP',[3],32),('PGONNE','KP',[17],32)]:
    for number in numbers:
        key=f'={prefix}{number}'
        icon=(data/(key+'.PCX')).read_bytes()
        assert icon[:4]==bytes([10,5,1,8]) and icon[8:12]==bytes([side-1,0,side-1,0])
        assert icon[-769]==12 and len(set(icon[-768:]))>12
        for ext in ['RUN','SRC']:
            assert (key+'.RGB').encode() in (data/(script+'.'+ext)).read_bytes(), (key,ext)
for script,models in {
    'CPLAYER':'KZMAGNET KZDOWSER KZMONO KZSMITH KZGUARD KZCROWN',
    'IGONNE':'KZPISTOL KZSNIPER KZBAZOOK','IFLAMER':'KZFIRE KZFLASK',
    'CTANKE':'KZBOILER KZSIEGE KZRECON','CCOPTER':'KZSKIFF',
    'CKART':'KZBOAR KZSTEAM','CMINIGON':'KZBOLT'}.items():
    for model in models.split():
        assert (data/(model+'.DDD')).is_file()
        for ext in ['RUN','SRC']:
            assert (model+'.RDY').encode() in (data/(script+'.'+ext)).read_bytes(), (model,ext)
assert all((data/f'=KB{i}.PCX').is_file() for i in range(17))
assert b'FILE:=KB9.RGB' not in (data/'ITINKER.SRC').read_bytes()
print('Workshop: verified links for 18 mechanical models and 17 active classic sprites')

# All 16 directions have original, individually keyed and packaged icons.
wheel=(data/'KZWHEEL.RUN').read_bytes()
pictures=[str(n) for n in range(17)]+['LOCK','WORN','DONE','BAND','ON','NO','FACE']
assert len(list(data.glob('=RW*.PCX')))==len(pictures)
unique=set()
for key in pictures:
    icon=(data/f'=RW{key}.PCX').read_bytes()
    w=int.from_bytes(icon[8:10],'little')+1
    h=int.from_bytes(icon[10:12],'little')+1
    assert f'=RW{key}.RGB'.encode() in wheel
    assert len(icon)==128+w*h+769 and icon[128]==0 and icon[-768:-765]==b'\xff\x00\xff'
    assert max(icon[128:-769])<192
    unique.add(icon)
assert len(unique)==24
assert b'KZWHEEL.DRAW' in (data/'WSTATUS.RUN').read_bytes()
assert b'KZWHEEL.PLAN' in (data/'ITINKER.RUN').read_bytes()
assert b'Workshop open' not in (data/'KZGEAR.RUN').read_bytes()
print('Single-release Tinker wheel: 24 original keyed images and native draw/commit links')

for model in ("KZDWOLF","KZDSPID","KZDBEAR","KZDBAT","KZDDRACO"):
    assert (data/(model+".DDD")).is_file() and (model+".RDY").encode() in (data/"CPLAYER.RUN").read_bytes()

bear=(data/"KZDBEAR.DDD").read_bytes()
# The former >700 vertex check described the discarded Meshy sculpt.
# The heroic low-poly Bear has 576 vertices; demand its exact
# reviewed bytes as well as the native rig/frame identity.
bear_payload=json.loads((Path(__file__).resolve().parent.parent/'lote-55-bear-polish/payload.json').read_text())
assert int.from_bytes(bear[12:14],"big")==576
assert int.from_bytes(bear[6:8],"big")==342 and bear[5]==1
assert int.from_bytes(bear[16:18],"big")==30 and int.from_bytes(bear[18:20],"big")==22
guardian_payload=json.loads((Path(__file__).resolve().parent.parent/'lote-56-druid-guardian/payload.json').read_text())
strike_payload=json.loads((Path(__file__).resolve().parent.parent/'lote-65-bear-strike/payload.json').read_text())
assert strike_payload['before']==guardian_payload['KZDBEAR.DDD']['after']
assert hashlib.sha256(bear).hexdigest()==strike_payload['after']
for asset,meta in guardian_payload.items():
    assert hashlib.sha256((data/asset).read_bytes()).hexdigest()==(strike_payload['after'] if asset=='KZDBEAR.DDD' else meta['after']),asset
    token=asset[:-3]+('RDY' if asset.endswith('.DDD') else 'RGB')
    assert token.encode() in (data/'CPLAYER.RUN').read_bytes(),asset
# The native renderer treats "=" and "-" textures as color-keyed sprites.
# Bear fur uses the top-left palette swatch on solid triangles, not as a key.
bear_script=(data/"CPLAYER.RUN").read_bytes()
assert b"FILE:KZBEAR.RGB" in bear_script
assert b"=KZBEAR.RGB" not in bear_script and b"-KZBEAR.RGB" not in bear_script
bear_atlas=(data/"KZBEAR.PCX").read_bytes()
# Jewellery expands the former 64x64 atlas to 128x64 without reducing
# the original texels. Require format, expected dimensions, and exact new
# approved payload hash, with provenance to the previous bear atlas.
assert bear_atlas[0]==10 and bear_atlas[8:12]==bytes([127,0,63,0]) and bear_atlas[-769]==12
assert guardian_payload["KZBEAR.PCX"]["before"]==bear_payload["KZBEAR.PCX"]["after"]
assert hashlib.sha256(bear_atlas).hexdigest()==guardian_payload["KZBEAR.PCX"]["after"]
for name in ("KZWLFUR.PCX","KZSPBARK.PCX","KZBTSLAT.PCX","KZDRJADE.PCX","KZJEWEL.PCX"):
    atlas=(data/name).read_bytes()
    assert atlas[0]==10 and atlas[8:12]==bytes([63,0,63,0]) and atlas[-769]==12, name
    assert hashlib.sha256(atlas).hexdigest()==guardian_payload[name]["after"],name
assert not (data/"=KZBEAR.PCX").exists()

for name in ("KZWLJWL","KZSPJWL","KZBTJWL","KZDRJWL"):
    jewel=(data/(name+".DDD")).read_bytes()
    assert int.from_bytes(jewel[12:14],"big")==25 and int.from_bytes(jewel[6:8],"big")==1, name

# Wildshape wheel symbols use the same indexed size, keyed transparency and stock focus/lock system.
for sym in ("=KDWWOLF","=KDWSPID","=KDWBEAR","=KDWBAT","=KDWDRAC"):
    pcx=(data/(sym+".PCX")).read_bytes()
    assert pcx[0]==10 and pcx[8:12]==bytes((31,0,31,0))
    assert (sym+".RGB").encode() in (data/"KZDRUID.RUN").read_bytes()

# Druid frame is a separate native 128px texture; Priest stays six-slot.
frame=(data/"=KWFRAME.PCX").read_bytes()
assert frame[8:12]==bytes((127,0,127,0))
assert b"=KWFRAME.RGB" in (data/"KZDRUID.RUN").read_bytes()
assert b"=KPFRAME.RGB" in (data/"KZPRITES.RUN").read_bytes()
assert frame!=(data/"=KPFRAME.PCX").read_bytes()

for name in ("KZTHROW","KZPTHROW"):
    assert name in src and name in run
for name in ("KZSPEAR","KZLANCE"):
    assert (data/(name+".DDD")).is_file() and (data/(name+".PCX")).is_file()
    assert (name+".RDY").encode() in (data/"KZTHROW.RUN").read_bytes()
for name in ("=KZAXE1","=KZAXE2","=KISPEAR","=KILANCE"):
    assert (name+".RGB").encode() in (data/"ITEMREG.RUN").read_bytes()
    assert (data/(name+".PCX")).read_bytes()[8:12]==bytes((63,0,63,0))
for name in ("=KAFIRE1","=KAFIRE2","=KSFIRE1","=KSFIRE2"):
    assert (name+".RGB").encode() in (data/"KZPTHROW.RUN").read_bytes()
    assert (data/(name+".PCX")).read_bytes()[8:12]==bytes((31,0,31,0))
loot=(data/"RANDITEM.DAT").read_bytes()
for tier,items in ((3,(30,32)),(4,(30,32)),(5,(31,4)),(6,(31,4))):
    assert all(x in loot[(tier-1)*32:tier*32-4] for x in items)

# Population and deliberately rebuilt room: exact map-tool asset hashes.
pop=json.loads((Path(__file__).resolve().parent.parent/'lote-60-town-npcs/payload.json').read_text())
import base64,gzip
patchdir=Path(__file__).resolve().parent.parent/'lote-66-town-rebuild'
city=json.loads(gzip.decompress(base64.b64decode(''.join(p.read_text() for p in sorted(patchdir.glob('patch.b64.*'))),validate=True)))
assert city['sha256']==hashlib.sha256(json.dumps({k:v for k,v in city.items() if k!='sha256'},sort_keys=True).encode()).hexdigest()
assert len(city['files'])==18 and set(city['needs'])=={'collision','objects','walls','waypoints'}
assert [f['before']['sha256'] for f in city['files'] if f['name']=='TOWN000.SRF']==[pop['after']]
npcdir=Path(__file__).resolve().parent.parent/'lote-67-town-routines'
npcs=json.loads(gzip.decompress(base64.b64decode(''.join(p.read_text() for p in sorted(npcdir.glob('npcs.b64.*'))),validate=True)))
assert npcs['sha256']=='07040be879907ecbbadae73b4a8708d5ca8e48e6fec90c68fa7943fd839d496f'==hashlib.sha256(json.dumps({k:v for k,v in npcs.items() if k!='sha256'},sort_keys=True).encode()).hexdigest()
assert npcs['needs']==['objects'] and len(npcs['files'])==12
assert [f['before'] for f in npcs['files'] if f['name']=='TOWN000.SRF']==[f['after'] for f in city['files'] if f['name']=='TOWN000.SRF']
assert {'CNKGRDN','CNKSMTH','CNKMARK','CNKELF','CNKELDR','CNKFARM','CNKTRAV','CNKGRDS','KZNPC','KZTALK','KZFLAG'} <= run
refdir=Path(__file__).resolve().parent.parent/'lote-69-town-identity'
ref=json.loads(gzip.decompress(base64.b64decode(''.join(p.read_text() for p in sorted(refdir.glob('patch.b64.*'))),validate=True)))
assert ref['sha256']=='aef52d824eddfae60ac82686affcc20eb43856c0408dee545795f22af22c3f5f'==hashlib.sha256(json.dumps({k:v for k,v in ref.items() if k!='sha256'},sort_keys=True).encode()).hexdigest()
assert ref['needs']==['collision'] and len(ref['files'])==5
refined={f['name']:f for f in ref['files']}
assert set(refined)=={'TOWN000.SRF','KZPLAST.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTRUNK.JPG'}
for f in ref['files']:
    predecessor=next(g for g in (npcs if f['name']=='TOWN000.SRF' else city)['files'] if g['name']==f['name'])
    assert f['before']==predecessor['after'],f['name']
    raw=(data/f['name']).read_bytes()
    assert len(raw)==f['after']['bytes'] and hashlib.sha256(raw).hexdigest()==f['after']['sha256'],f['name']
assert (data/'KZROOF1.JPG').read_bytes()==(data/'MPROOF00.JPG').read_bytes()
assert b'if((self.eqcol01>>6) == OPEN_DOOR && SystemGet(SYS_MAPROOM, MAPGEN.GetCurrentRoom(), MAP_ROOM_SRF) == "FILE:TOWN000.SRF")' in (data/'CDOOR.SRC').read_bytes()
for f in npcs['files']:
    if f['name'] in refined:continue # Exact final replacement and predecessor checked above.
    raw=(data/f['name']).read_bytes()
    if f['name'].endswith('.SRC'):
        raw=raw.replace(b'\0',b'\n').replace(b'\r\n',b'\n')
        assert f['allowed']==[] and f['before'] is None
    assert len(raw)==f['after']['bytes'] and hashlib.sha256(raw).hexdigest()==f['after']['sha256'],f['name']
for f in city['files']:
    if f['name'] in refined:continue # Exact final refined bytes and predecessor checked above.
    raw=(data/f['name']).read_bytes()
    assert len(raw)==f['after']['bytes'] and hashlib.sha256(raw).hexdigest()==f['after']['sha256'],f['name']
for name,meta in pop['art'].items():
    assert hashlib.sha256((data/name).read_bytes()).hexdigest()==meta['sha256'],name
    token=name[:-3]+('RDY' if name.endswith('.DDD') else 'RGB')
    assert token.encode() in (data/'CVILLAGE.RUN').read_bytes(),name
