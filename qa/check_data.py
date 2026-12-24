"""Check the extracted file actually shipped to Windows."""
from pathlib import Path
import sys, json, hashlib

data = Path(sys.argv[1])
version = Path(__file__).with_name('VERSION').read_text().strip()
src = {p.stem for p in data.glob('*.SRC')}
run = {p.stem for p in data.glob('*.RUN') if p.stat().st_size}
assert src == run and len(run) == 295, (len(src), len(run), src ^ run)
assert {'KZBAG','KZPRIEST','KZPRITES','KZPBOLT','KZPSANC','KZPGLOW','KZTAME','KZDRUID','KZDWEB','KZDFIRE','KZDAIR','KZDBEARF','KZDSHIFT'} <= run
assert {'=KPBOLT.PCX','=KPSANC.PCX','=KPWARD.PCX','=KPCLNS.PCX','=KPBLES.PCX','=KPCONS.PCX','=KPLOCK.PCX','=KPFRAME.PCX','=KPFOCUS.PCX','=KPWGLO.PCX','=KPBGLO.PCX'} <= {p.name for p in data.glob('*.PCX')}
assert len(list(data.glob('*.SRF'))) == 146
assert (data/'KZWILDBW.DDD').is_file() and (data/'KZWILD.PCX').is_file() and (data/'=IWILD.PCX').is_file()
assert (data/'=ITAME.PCX').is_file()
assert len(list(data.glob('*.DDD'))) == 328
assert len(list(data.glob('KZ*.JPG'))) == 47
for name, token in [('WMAIN', 'SoulFu: Kenzorn v' + version), ('WSAVE', 'Overwrite?'),
                    ('CSQUIRE', 'STANDARD.KZJUMP'), ('STANDARD', 'KZJUMP'),
                    ('WCONTROL', 'R-Stick'), ('WCONTROL', 'DPadL'),
                    ('WSCREEN', 'FILE:KZINTRO.RUN'), ('WLOADER', 'KZSKIN.PANEL')]:
    assert token.encode() in (data / (name + '.RUN')).read_bytes(), (name, token)
print(f'Kenzorn {version}: 295 script pairs, 47 Kenzorn JPGs, 146 rooms, 328 models')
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
bear_payload=json.loads((Path(__file__).resolve().parent/'fixtures/druid/bear-polish-hashes.json').read_text())
assert int.from_bytes(bear[12:14],"big")==576
assert int.from_bytes(bear[6:8],"big")==342 and bear[5]==1
assert int.from_bytes(bear[16:18],"big")==30 and int.from_bytes(bear[18:20],"big")==22
guardian_payload=json.loads((Path(__file__).resolve().parent/'fixtures/druid/guardian-hashes.json').read_text())
strike_payload=json.loads((Path(__file__).resolve().parent/'fixtures/druid/bear-strike-hashes.json').read_text())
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


# Exact experimentally approved town geometry; stable main remains separate.
assert hashlib.sha256((data/'TOWN000.SRF').read_bytes()).hexdigest()=='e526a407e53975da434df51a394ef9b23c6fe3138dbc54ca34c84c08db4f89eb'
for name in ('CNKGRDN','CNKSMTH','CNKMARK','CNKELF','CNKELDR','CNKFARM','CNKTRAV','CNKGRDS','CNKMANL','CNKMANC','CNKARMOR','KZTALK'):
    assert name in src and name in run, name
print('PASS exact refined town and compiled resident scripts')

for name, sha in [('KZSMBONE.DDD','493b276679ba3d46dc18c28db43c0b594f1e69059f60fc37dc52b96d60d0c49c'),('KZRDBONE.DDD','86502120953932a6c9a361b6282e8478e84d73b972d27d2417b82820297fe806'),('KZBOOKPR.DDD','6fd0041dbf03a54ee378b6192bcd78a0d2a352cc8e1cef9e5ec9ef8e99e5cd47')]:
    assert hashlib.sha256((data/name).read_bytes()).hexdigest()==sha, name

# Integrated preview: all three exact approved SRF payloads, never a mixed layout.
for name, sha in {
    'CAVESTN0.SRF':'f0b5754633153eab5cdc18c079cad7a877637feac4372aa2aadb3cbb2494b8c9',
    'MINESTN0.SRF':'7729798bdabbb360ea107b8f921813c26a865c8f0bf2d330c93f6fa4996d7b66',
}.items():
    assert hashlib.sha256((data/name).read_bytes()).hexdigest()==sha, name
for name in ('CGNWORK', 'CGNARMR', 'PGNVENT', 'CDWFTOWN'):
    assert name in src and name in run, name
assert all((data/(model+'.DDD')).exists() for model in ('GNPLUMP','GNPTUNI','GNPLEGS'))
print('PASS exact initial, Gnome and Dwarf town rooms and compiled resident scripts')
