"""Compile the patched game XP function with an isolated callback counter."""
import sys,subprocess,tempfile
from pathlib import Path
tree=Path(sys.argv[1]).resolve()
d=tree/'datadir'
def get(file):
    return (d/file).read_text('latin1')
assert '#define KZ_VISITED                2' in get('DEFINE.TXT')
assert not any('EXPERIENCE_VIRTUE_DILLIGENCE, -' in f.read_text('latin1') for f in d.glob('*.SRC'))
assert 'KZ_VISITED' in get('MAPGEN.SRC') and 'KZ_VISITED' not in get('IMAPPING.SRC')
assert '60*merchant' in get('WSTATUS.SRC')
for name in ('CCHEST','CCHESTA'):
    s=get(name+'.SRC')
    assert s.index('if(GiveItemToCharacter(target, item))') < s.index('EXPERIENCE_GIVE, 15, FALSE') < s.index('MapObjectDefeated()',s.index('EXPERIENCE_GIVE, 15, FALSE'))
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'xp'
    subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-fno-sanitize-recover=all','-I',str(tree/'source'),
                    str(Path(__file__).with_name('xp.c')),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
