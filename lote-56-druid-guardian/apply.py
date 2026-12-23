"""Install only the dedicated Druid appearance assets; never edit enemy models."""
from pathlib import Path
import base64,hashlib,json,zlib,sys
HERE=Path(__file__).parent
def sha(b): return hashlib.sha256(b).hexdigest()
def apply(tree, reverse=False):
    root=Path(tree); data=root/'datadir' if (root/'datadir').is_dir() else root
    manifest=json.loads((HERE/'payload.json').read_text())
    staged={}
    remove=[]
    for name, entry in manifest.items():
        p=data/name
        before=entry['before']
        target=entry['after'] if not reverse else before
        expected=before if not reverse else entry['after']
        if expected is None: assert not p.exists(), f"{name}: already in base"
        else: assert p.is_file() and sha(p.read_bytes())==expected, f"{name}: expected exact source asset"
        raw=zlib.decompress(base64.b64decode(entry['reverse_zlib'] if reverse and entry['mode']=='replace' else entry['zlib']))
        if entry['mode']=='xor':
            prev=p.read_bytes(); assert len(prev)==len(raw)
            raw=bytes(x^y for x,y in zip(prev,raw))
        if entry['mode']=='splice-xor':
            oldpart='after' if reverse else 'before'
            newpart='before' if reverse else 'after'
            prev=p.read_bytes()[entry['prefix_'+oldpart+'_size']:]
            assert len(prev)==len(raw)
            prefix=zlib.decompress(base64.b64decode(entry['prefix_'+newpart]))
            raw=prefix+bytes(x^y for x,y in zip(prev,raw))
        if target is None:
            remove.append(p);continue
        assert sha(raw)==target,name
        staged[p]=raw
    p=data/'CPLAYER.SRC';raw=p.read_bytes(); sep=b'\0' if b'\0' in raw else b'\n'
    edits={
       '        ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDWOLF.RDY")': [
        '        ModelAssign(self+MODEL_CHEST_FILE, "FILE:KZDWFBOD.RDY")',
        '        ModelAssign(self+MODEL_CHEST_TEX0, "FILE:KZWLFUR.RGB")',
        '        ModelAssign(self+MODEL_CHEST_TEX1, "FILE:KZWLMANE.RGB")',
        '        ModelAssign(self+MODEL_PADS_FILE, "FILE:KZWLJWL.RDY")',
        '        ModelAssign(self+MODEL_PADS_TEX0, "FILE:KZJEWEL.RGB")',
        '        ModelAssign(self+MODEL_PADS_COLOR, WHITE)'],
       '            ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDSPID.RDY")': [
        '            ModelAssign(self+MODEL_BASE_TEX0, "FILE:KZSPBARK.RGB")',
        '            ModelAssign(self+MODEL_BASE_TEX1, "FILE:KZSPGOLD.RGB")',
        '            ModelAssign(self+MODEL_PADS_FILE, "FILE:KZSPJWL.RDY")',
        '            ModelAssign(self+MODEL_PADS_TEX0, "FILE:KZJEWEL.RGB")',
        '            ModelAssign(self+MODEL_PADS_COLOR, WHITE)'],
       '              ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDBAT.RDY")': [
        '              ModelAssign(self+MODEL_CHEST_FILE, "FILE:KZDBTBOD.RDY")',
        '              ModelAssign(self+MODEL_CHEST_TEX0, "FILE:KZBTSLAT.RGB")',
        '              ModelAssign(self+MODEL_CHEST_TEX1, "FILE:KZBTGOLD.RGB")',
        '              ModelAssign(self+MODEL_CHEST_COLOR, 6921034)',
        '              ModelAssign(self+MODEL_PADS_FILE, "FILE:KZBTJWL.RDY")',
        '              ModelAssign(self+MODEL_PADS_TEX0, "FILE:KZJEWEL.RGB")',
        '              ModelAssign(self+MODEL_PADS_COLOR, WHITE)'],
       '              ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDDRACO.RDY")': [
        '              ModelAssign(self+MODEL_BASE_TEX0, "FILE:KZDRJADE.RGB")',
        '              ModelAssign(self+MODEL_BASE_TEX1, "FILE:KZDRIVRY.RGB")',
        '              ModelAssign(self+MODEL_BASE_COLOR, 12687708)',
        '              ModelAssign(self+MODEL_PADS_FILE, "FILE:KZDRJWL.RDY")',
        '              ModelAssign(self+MODEL_PADS_TEX0, "FILE:KZJEWEL.RGB")',
        '              ModelAssign(self+MODEL_PADS_COLOR, WHITE)']
    }
    for anchor, lines in edits.items():
        key=anchor.encode('ascii')
        expanded=sep.join([key]+[l.encode('ascii') for l in lines])
        old,new=(expanded,key) if reverse else (key,expanded)
        assert raw.count(old)==1, f'ModelSetup anchor changed: {anchor}'
        raw=raw.replace(old,new)
    staged[p]=raw
    for p,b in staged.items(): p.write_bytes(b)
    for p in remove: p.unlink()
    print('Wildshape: dedicated models and materials installed; guardian Bear included')
if __name__=='__main__': apply(sys.argv[1], '--reverse' in sys.argv[2:])
