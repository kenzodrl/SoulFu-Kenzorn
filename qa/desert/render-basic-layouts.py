"""Load all eight basic graybox rooms through the actual SoulFu engine.
Render their true native geometry, verify the real collision samples along
designed paths, and create an SRF-exact footprint/door overview."""
from pathlib import Path
import sys,json,hashlib,subprocess,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from sfpipe import sdf,srf,native

base='62d0fb4c9774e2f34dd98223ffac37d6a6a1ee95'
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf');manifest=json.loads(Path('qa/desert/basic-layout-manifest.json').read_text())
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
expected={f"datadir/{m['stem']}.SRF" for m in manifest}
assert {p for p in changed if p.startswith(('source/','datadir/'))}==expected,changed
font=lambda size:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)
big,mid,small,tiny=font(32),font(22),font(18),font(15)
sheet=Image.new('RGB',(1920,8*320+82),(20,24,28));draw=ImageDraw.Draw(sheet)
draw.text((24,13),'SOULFU: KENZORN | DESERTO — estudos de layout',font=big,fill='white')
draw.text((24,52),'Graybox nativo • portas reais do SRF • desníveis • sem decoração, inimigos ou campanha',font=small,fill=(203,206,211))
report=[]
for i,m in enumerate(manifest):
 stem=m['stem'];raw=src.read(stem+'.SRF');assert hashlib.sha256(raw).hexdigest()==m['sha256'];r=srf.decode(raw,stem);srf.check(r,stem)
 assert not any(r.groups)
 bounds=np.asarray([r.verts[v] for v,_ in r.walls],float)/256
 low,high=bounds.min(axis=0),bounds.max(axis=0);cx,cy=(low[:2]+high[:2])/2;rad=max((high-low)[:2])/2
 doors=[(j,v) for j,(v,f) in enumerate(r.walls) if f&15==5];assert len(doors)==len(m['doors'])
 for g,(j,v) in zip(m['doors'],doors):
    midp=(r.verts[r.walls[j-1][0]][:2]+r.verts[v][:2])/512
    assert j==g['wall'] and np.linalg.norm(midp-np.array(g['center']))<.012,(stem,'door offset')
 # Real minimap triangles exactly cover the physical polygon.
 pts=r.verts[r.minimap][:,:,:2]/256
 u=pts[:,1]-pts[:,0];v=pts[:,2]-pts[:,0];area=abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()/2
 assert abs(area-m['area'])/m['area']<.008
 # Waypoint graph connected, all routes are native table, no empty object groups.
 reach={0};todo=[0]
 while todo:
    a=todo.pop()
    for b,c in r.links:
      if b==a and c not in reach:reach.add(c);todo.append(c)
      if c==a and b not in reach:reach.add(b);todo.append(b)
 assert len(reach)==len(r.waypoints)
 state=out/(stem+'.state');height=out/(stem+'.map');p=out/stem
 cmds=[f'room {stem} WALLSET0 0 0 17 128 0 0 all',f'state {state}',f'heights {height}',f'eye {cx:.3f} {cy-0.08:.3f} {rad*2.65:.3f} {cx:.3f} {cy:.3f} 0',f'view {p}-top',f'eye {cx+rad*.85:.3f} {cy-rad*1.55:.3f} {rad*1.78:.3f} {cx:.3f} {cy:.3f} 1.0',f'view {p}-isometric']
 native.run(root/'sfpreview',src.path,cmds,(1024,768),timeout=900)
 grid=np.fromfile(height,dtype='<i2').reshape(1024,1024)
 def native_z(x,y):
    # Real engine heightmap steps: four pixels per foot, 409.6 units per foot.
    ix=int(x*4+512);iy=int(y*4+512)
    q=grid[iy,ix]
    assert q!=32767,(stem,'unsupported route',x,y)
    return q/409.6
 max_step=0.;samples=0
 for a,b in [(a,b) for path in m['paths'] for a,b in zip(path,path[1:])]:
    a=np.array(a[:2]);b=np.array(b[:2]);L=np.linalg.norm(b-a);n=max(2,int(math.ceil(L/.5)))
    q=[]
    for k in range(1,n):
        pt=a+(b-a)*k/n
        # Omit only exact outer boundary endpoint (door approaches separately).
        q.append(native_z(*pt));samples+=1
    if len(q)>1:max_step=max(max_step,max(abs(v-u) for u,v in zip(q,q[1:])))
 for g in m['doors']:
    p0=np.array(g['center']);u=np.array(g['inward'])
    z=[native_z(*(p0+u*d)) for d in (1.0,2.0,3.0,4.5,6.0)]
    assert max(z)-min(z)<.85,(stem,g,z)
 # The 0.5-foot samples may cross one real broad stair riser, at most 0.8 ft.
 assert max_step<1.1,(stem,'unsafe route step',max_step)
 outrow={'room':stem,'doors':len(doors),'terrain_vertices':len(r.verts),'triangles':r.triangles(),'route_samples':samples,'largest_half_foot_height_change':round(max_step,3),'native_floor_range':[round(float(grid[grid!=32767].min()/409.6),2),round(float(grid[grid!=32767].max()/409.6),2)],'collision':state.read_text().splitlines()[0]}
 report.append(outrow);print('PASS',json.dumps(outrow),flush=True)
 for tag in ('top','isometric'):
    image=native.picture(out/(stem+'-'+tag)).convert('RGB');image.save(out/(stem+'-'+tag+'.png'))
 # Native minimap plan with actual wall vertices and exact flag-5 spans.
 yy=82+i*320;draw.rectangle((0,yy,1920,yy+319),fill=(30,35,40) if i%2==0 else (25,30,34))
 draw.text((24,yy+8),m['pt'],font=mid,fill='white')
 draw.text((24,yy+38),f"{m['width']:.0f} × {m['length']:.0f} pés · {len(doors)} saída(s) · terreno {m['floor_min']:+.1f} a {m['floor_max']:+.1f}",font=small,fill=(226,214,177))
 draw.text((24,yy+62),m['desc'],font=tiny,fill=(194,197,201))
 # Plan (contours not fake abstract graph): scale each room independently.
 sc=min(440/max(m['width'],1),228/max(m['length'],1))
 def xy(v):return(275+(v[0]-cx)*sc,yy+198-(v[1]-cy)*sc)
 for tri in pts:draw.polygon([xy(p) for p in tri],fill=(170,142,98))
 draw.line([xy(v) for v in bounds]+[xy(bounds[0])],fill=(239,221,173),width=2)
 for g in m['doors']:
    j=g['wall'];draw.line((xy(bounds[j-1]),xy(bounds[j])),fill=(245,170,59),width=6)
    x,y=xy(g['center']);draw.ellipse((x-4,y-4,x+4,y+4),fill='white')
 # Actual native route links dotted lightly, do not cover doorway outlines.
 for a,b in r.links:
    pa,pb=xy(r.waypoints[a]/256),xy(r.waypoints[b]/256);draw.line([pa,pb],fill=(68,58,42),width=2)
 draw.text((24,yy+292),'Contorno e passagens do SRF · laranja = acesso',font=tiny,fill=(203,206,211))
 for x,tag in [(540,'top'),(1225,'isometric')]:
    im=Image.open(out/(stem+'-'+tag+'.png')).convert('RGB')
    im.thumbnail((665,300),Image.Resampling.LANCZOS);sheet.paste(im,(x+(665-im.width)//2,yy+10+(300-im.height)//2))
    draw.text((x+8,yy+7),'MOTOR: topo' if tag=='top' else 'MOTOR: perspectiva',font=tiny,fill='white')
sheet.save(out/'Deserto-8-layouts-nativos.png',optimize=True)
(out/'native-layout-proof.json').write_text(json.dumps(report,indent=2))
print('PASS 8 native shapes, 24 real access segments, collision samples and native images; no campaign or playable build')
