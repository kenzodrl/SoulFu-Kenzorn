"""Verify exact supplied OGG payloads and real PCM/SSC track selection.
No legacy MUS is played by this CI; the private native driver intercepts it."""
from pathlib import Path
import hashlib,subprocess,sys
from sfpipe import native,sdf
base='85cfe4e06c72a37905381d6f05f9fccdff7423cd'
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
audio={
 'datadir/FREXPLOR.OGG':'e93e5c584c6b3af7695b3d7b0063d8a9e342d9ad9644d6d8b9bd9df44da12ed9',
 'datadir/ELFRUINS.OGG':'105953ace89b829d42981764ffb93f43f258911a4bab97c863abbcc1fc51856e',
 'datadir/JAGMUSIC.OGG':'575ef2c2398a84f2f4e9cdbb22f4165ed8885fb9a78c7842305dcbce01b15bf4',
 'datadir/ROOTMUS.OGG':'15f4dfb5798a74ce20cc03bef71b754f6c4d79f1e6e049e80a2586c13a0e6c97',
}
for p,h in audio.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
expected=set(audio)|{'source/kz_pcm_music.h','source/sound.c','source/runsrc.c','datadir/PGAMEMUS.SRC','datadir/CJAGGAT.SRC','datadir/JAGARENA.SRC','datadir/CJALTAR.SRC','datadir/CJROOTBS.SRC'}
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
assert {p for p in changed if p.startswith(('source/','datadir/'))}==expected,changed
def original(path):return subprocess.check_output(['git','show',base+':'+path])
for path,indent in [('datadir/CJAGGAT.SRC',12),('datadir/JAGARENA.SRC',12),('datadir/CJALTAR.SRC',6),('datadir/CJROOTBS.SRC',4)]:
 hook=b' '*indent+b'PGAMEMUS.ForestMusic(MAPGEN.GetCurrentRoom())\n'
 data=Path(path).read_bytes();assert data.count(hook)==1 and data.replace(hook,b'')==original(path),path
# Old selector is byte-for-byte unchanged, both floor mapping and role logic.
old=original('datadir/PGAMEMUS.SRC').decode();new=Path('datadir/PGAMEMUS.SRC').read_text()
assert old.split('int Music(int cur_room',1)[0]==new.split('// Four supplied Forest recordings',1)[0]
assert old.split('  cur_level  = LegacyLevel(cur_room)',1)[1]==new.split('  cur_level  = LegacyLevel(cur_room)',1)[1]
assert b'kz_music_set_volume((unsigned char)m);' in Path('source/runsrc.c').read_bytes()
print('PASS 4 supplied OGGs byte-exact, old MUS selector and all original tracks, all SFX and quest/gameplay data unchanged')
archive=sdf.open_source(root/'datafile.sdf').path
for command,name in (('forestmusicassets','music-assets.txt'),('forestmusicroute','music-native-states.txt'),('forestmusicold','music-legacy.txt')):
 p=out/name
 try:
  native.run(root/'sfpreview',archive,['room ELFTWN0 WALLSET0 0 0 17 36 11 3 all',f'{command} {p}'],(64,48),timeout=1800)
 finally:
  if p.exists():print(p.read_text(),flush=True)
 assert 'PASS' in p.read_text(),name
assert (out/'music-assets.txt').read_text().count('native 5ms loop')==4
assert 'original Caves after Forest legacy=MINES' in (out/'music-native-states.txt').read_text()
assert 'original no-Forest Caves legacy=MINES' in (out/'music-legacy.txt').read_text()
print('PASS native stereo PCM decode, mixer, loop seam, mute, same-track identity; real reveal/altar/terminal/door states; original MUS requests inspected without playback')
