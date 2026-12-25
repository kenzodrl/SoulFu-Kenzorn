"""Compare actual stock CWUFF displacement with the contact-preserving
visual-only Jaguar cadence. No fabricated claim of a Jaguar movement actor."""
from pathlib import Path
import sys,csv,json,hashlib
from PIL import Image,ImageDraw
from sfpipe import ddd,native,sdf,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True);src=sdf.open_source(root/'datafile.sdf')
jag=ddd.decode(src.read('JGJAGUAR.DDD'),'agile Jaguar');wuff=ddd.decode(src.read('WUFFANIM.DDD'),'original Wuff')
assert hashlib.sha256(src.read('JGJAGUAR.DDD')).hexdigest()=='00f1c8c6586f9bb531367403e1c4857dff6dc51c6bde0c751c9dcce8e0daf3ef'
assert all(int(f.offset[1])==60 for f in wuff.frames[2:38])
assert all(int(f.offset[1])==0 for f in jag.frames[21:41])
first=room_preview.orders(src,'CAVES000.SRF',out/'room',{},ticks=0)[0]
report=out/'wuff-jaguar-displacement.csv';orders=[first,f'comparewuff {report}']
for t in range(0,61):orders.append(f'comparestep {t} {report} {out}/native-{t:02d}')
native.run(root/'sfpreview',src.path,orders,(640,480),timeout=900)
rows=list(csv.DictReader(report.open()));assert len(rows)==61
D=lambda row,key:float(row[key])
assert all(int(r['wuffaction'])==2 for r in rows[2:]),[(r['tick'],r['wuffaction'])for r in rows]
assert all(abs(D(r,'wuffx')-D(rows[0],'wuffx'))<.16 for r in rows)
assert all(abs(D(r,'jagx')-D(rows[0],'jagx'))<.01 for r in rows)
assert all(D(r,'wuffdistance')>=D(rows[i-1],'wuffdistance')-.005 for i,r in enumerate(rows)if i)
assert len(set(r['wuffdex']for r in rows))==1
last=rows[-1];w=D(last,'wuffdistance');j=D(last,'jagdistance')
assert w>0.5 and abs(j-3.24)<.01
native_speed=(D(last,'wuffdistance')-D(rows[10],'wuffdistance'))/50
summary=dict(ticks=60,wuff_dex=int(last['wuffdex']),wuff_distance=w,jaguar_preview_distance=j,wuff_units_per_tick=w/60,wuff_steady_units_per_tick=native_speed,jaguar_preview_units_per_tick=j/60,ratio_jaguar_to_wuff=j/w,wuff_native_frame_offsets_raw=60,jaguar_native_frame_offsets_raw=0,wuff_original_native_actor=True,jaguar_passive_staging=True,no_jaguar_ai_or_gameplay_speed_claim=True)
(out/'wuff-jaguar-summary.json').write_text(json.dumps(summary,indent=2))
# Text in Portuguese overlays only measured values from the real native trace.
pics=[]
for t in range(0,61,2):
 im=native.picture(out/f'native-{t:02d}').convert('RGB');im.thumbnail((480,360))
 bg=Image.new('RGB',(480,412),(37,41,47));bg.paste(im,(0,38));d=ImageDraw.Draw(bg)
 r=rows[t]
 d.text((8,5),f"Quadro {t:02d} / 60   -   mesma sala e tempo",fill='white')
 d.text((8,21),f"Wuff original: {D(r,'wuffdistance'):.2f} u     Jaguar previsto: {D(r,'jagdistance'):.2f} u",fill='white')
 d.text((8,400),"Wuff: motor real | Jaguar: deslocamento visual, sem IA",fill='white')
 pics.append(bg.quantize(colors=96))
 if t in (0,30,60):bg.save(out/f'comparison-tick-{t:02d}.png')
pics[0].save(out/'wuff-jaguar-native-comparison.gif',save_all=True,append_images=pics[1:],duration=[66]*(len(pics)-1)+[600],loop=0,optimize=True)
print(json.dumps(summary))
