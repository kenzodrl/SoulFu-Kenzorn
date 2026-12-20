"""Check the extracted file actually shipped to Windows."""
from pathlib import Path
import sys

data = Path(sys.argv[1])
version = Path(__file__).with_name('VERSION').read_text().strip()
src = {p.stem for p in data.glob('*.SRC')}
run = {p.stem for p in data.glob('*.RUN') if p.stat().st_size}
assert src == run and len(run) == 260, (len(src), len(run), src ^ run)
assert len(list(data.glob('*.SRF'))) == 146
assert len(list(data.glob('*.DDD'))) == 275
assert len(list(data.glob('KZ*.JPG'))) == 20
for name, token in [('WMAIN', 'SoulFu: Kenzorn v' + version), ('WSAVE', 'Overwrite?'),
                    ('CSQUIRE', 'STANDARD.KZJUMP'), ('STANDARD', 'KZJUMP'),
                    ('WCONTROL', 'R-Stick'), ('WCONTROL', 'DPadL'),
                    ('WSCREEN', 'FILE:KZINTRO.RUN'), ('WLOADER', 'KZSKIN.PANEL')]:
    assert token.encode() in (data / (name + '.RUN')).read_bytes(), (name, token)
print(f'Kenzorn {version}: 260 script pairs, 20 menu tiles, 146 rooms, 275 models')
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
                                   ('ITINKER','KB',range(17),32),
                                   ('PGRON','KP',[3],32),('PGONNE','KP',[17],32)]:
    for number in numbers:
        key=f'={prefix}{number}'
        icon=(data/(key+'.PCX')).read_bytes()
        assert icon[:4]==bytes([10,5,1,8]) and icon[8:12]==bytes([side-1,0,side-1,0])
        assert icon[-769]==12 and len(set(icon[-768:]))>12
        for ext in ['RUN','SRC']:
            assert (key+'.RGB').encode() in (data/(script+'.'+ext)).read_bytes(), (key,ext)
for script,models in {
    'CPLAYER':'KZLAMP KZDOWSER KZMONO KZSMITH KZWINGS KZCROWN',
    'IGONNE':'KZPISTOL KZSNIPER KZBAZOOK','IFLAMER':'KZFIRE KZFLASK',
    'CTANKE':'KZBOILER KZSIEGE KZRECON','CCOPTER':'KZSKIFF',
    'CKART':'KZBOAR KZSTEAM','CMINIGON':'KZBOLT'}.items():
    for model in models.split():
        assert (data/(model+'.DDD')).is_file()
        for ext in ['RUN','SRC']:
            assert (model+'.RDY').encode() in (data/(script+'.'+ext)).read_bytes(), (model,ext)
print('Workshop: verified 18 mechanical models and 26 icons/projectiles including script links')
