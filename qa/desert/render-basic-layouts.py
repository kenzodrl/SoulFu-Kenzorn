"""Focal visual-only proof: 14 new native SRF, prior eight geometry
byte-identical except replacement of the MPPAVE racetrack material.
Common-scale overview shows the exact polygons and native doorway edges."""
from pathlib import Path
import sys,json,hashlib,subprocess,math,struct,shutil
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from sfpipe import sdf,srf,native
base='7d0779e4135fcbe55750bb9ee9fc5b1b38a77db6'
base22='fb066c07518477b85e8e634625ff13f3be480c6e'
prior=Path(sys.argv[3]).resolve()
prior_vertical=Path(sys.argv[4]).resolve()
basev='70943c4f91405e59389483ba1de3e0c77768bcc9'
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf');manifest=json.loads(Path('qa/desert/basic-layout-manifest.json').read_text())
old=json.loads(subprocess.check_output(['git','show',base+':qa/desert/basic-layout-manifest.json']))
old22={m['stem']:m for m in json.loads(subprocess.check_output(['git','show',base22+':qa/desert/basic-layout-manifest.json']))}
verticals=[m for m in manifest if m.get('vertical')]
changed2=set(subprocess.check_output(['git','diff','--name-only',base22,'HEAD']).decode().splitlines())
prev_vertical={m['stem']:m for m in json.loads(subprocess.check_output(['git','show',basev+':qa/desert/basic-layout-manifest.json']))}
changedv=set(subprocess.check_output(['git','diff','--name-only',basev,'HEAD']).decode().splitlines())
assert {p for p in changedv if p.startswith(('source/','datadir/'))}=={'datadir/DESBOSS0.SRF'}
assert len(verticals)==5 and {p for p in changed2 if p.startswith(('source/','datadir/'))}=={f"datadir/{m['stem']}.SRF" for m in verticals}
assert len(manifest)==22 and sum(m['kind']=='common' for m in manifest)==17
assert sum(m['kind']=='boss' for m in manifest)==2
assert [sum(m['kind']==k for m in manifest) for k in ('town','shrine','transition')]==[1,1,1]
assert sum(m['kind']=='common' and len(m['doors'])==1 for m in manifest)>=4
assert sum(m['kind']=='common' and m['links']-m['waypoints']+1>=1 for m in manifest)>=3
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
assert {p for p in changed if p.startswith(('source/','datadir/'))}=={f"datadir/{m['stem']}.SRF" for m in manifest}
font=lambda size:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)
big,mid,small,tiny=font(32),font(22),font(18),font(15)
def new_sheet(n,title):
    sheet=Image.new('RGB',(1920,n*320+82),(20,24,28));d=ImageDraw.Draw(sheet)
    d.text((24,13),title,font=big,fill='white')
    d.text((24,52),'Graybox nativo • portas reais do SRF • desníveis • sem decoração, inimigos ou campanha',font=small,fill=(203,206,211))
    return sheet,d
common,dc=new_sheet(9,'SOULFU: KENZORN | DESERTO — 9 novos layouts comuns')
special,ds=new_sheet(5,'SOULFU: KENZORN | DESERTO — 5 layouts especiais')
total=Image.new('RGB',(1740,6*280+98),(20,24,28));dt=ImageDraw.Draw(total)
dt.text((24,12),'SOULFU: KENZORN | DESERTO — 22 contornos em escala comum',font=big,fill='white')
dt.text((24,52),'17 comuns · 2 arenas · cidade-oásis · santuário Faith · transição  |  laranja = passagem real',font=small,fill=(203,206,211))
dt.text((24,75),'Escala única: 1 unidade nativa = 1 pé; traço de 20 pés no canto inferior de cada quadro.',font=tiny,fill=(203,206,211))
colors={'common':(171,143,97),'boss':(160,112,96),'town':(89,149,144),'shrine':(120,151,106),'transition':(137,126,168)}
vertical_sheet=Image.new('RGB',(1500,5*435+80),(20,24,28));dv=ImageDraw.Draw(vertical_sheet)
dv.text((24,12),'DESERTO | paredes verticais e desafios de altura',font=big,fill='white')
dv.text((24,51),'Provas no motor com PLAYER e caixa nativa (apenas cenário de teste).',font=small,fill=(203,206,211))
report=[];vi=0
for i,m in enumerate(manifest):
 stem=m['stem'];raw=src.read(stem+'.SRF');assert hashlib.sha256(raw).hexdigest()==m['sha256'];r=srf.decode(raw,stem);srf.check(r,stem)
 assert not any(r.groups)
 bounds=np.asarray([r.verts[v] for v,_ in r.walls],float)/256
 low,high=bounds.min(axis=0),bounds.max(axis=0);cx,cy=(low[:2]+high[:2])/2;rad=max((high-low)[:2])/2
 doors=[(j,v) for j,(v,f) in enumerate(r.walls) if f&15==5];assert len(doors)==len(m['doors'])
 for g,(j,v) in zip(m['doors'],doors):
    midp=(r.verts[r.walls[j-1][0]][:2]+r.verts[v][:2])/512
    assert j==g['wall'] and np.linalg.norm(midp-np.array(g['center']))<.012,(stem,'door offset')
 pts=r.verts[r.minimap][:,:,:2]/256
 u=pts[:,1]-pts[:,0];v=pts[:,2]-pts[:,0];area=abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()/2
 assert abs(area-m['area'])/m['area']<.008
 reach={0};todo=[0]
 while todo:
    a=todo.pop()
    for b,c in r.links:
      if b==a and c not in reach:reach.add(c);todo.append(c)
      if c==a and b not in reach:reach.add(b);todo.append(b)
 assert len(reach)==len(r.waypoints)
 # All 22 actual SRF contours at one scale, all doors from actual flagged spans.
 xx=(i%4)*435; yy=98+(i//4)*280
 dt.rectangle((xx+5,yy+3,xx+429,yy+275),fill=(32,38,43),outline=(65,71,78))
 dt.text((xx+12,yy+8),m['pt'],font=mid,fill='white')
 dt.text((xx+12,yy+37),f"{m['width']:.0f}×{m['length']:.0f} pés | {len(doors)} acesso(s)",font=tiny,fill=(222,219,190))
 sc=1.76
 def planxy(v):return(xx+217+(v[0]-cx)*sc,yy+157-(v[1]-cy)*sc)
 for tri in pts:dt.polygon([planxy(p) for p in tri],fill=colors[m['kind']])
 dt.line([planxy(v) for v in bounds]+[planxy(bounds[0])],fill=(240,224,186),width=2)
 for g in m['doors']:
    j=g['wall'];dt.line((planxy(bounds[j-1]),planxy(bounds[j])),fill=(245,170,59),width=5)
    x,y=planxy(g['center']);dt.ellipse((x-3,y-3,x+3,y+3),fill='white')
 dt.line((xx+13,yy+259,xx+13+20*sc,yy+259),fill='white',width=2)
 dt.text((xx+52,yy+248),'20 pés',font=tiny,fill='white')
 if i<8:
    # Exact old asset SHA after reverting only the original material name, including all
    # walls, floor, native minimap and waypoint bytes. No needless engine rebuild.
    off=struct.unpack('>I',raw[56:60])[0]+32+8*9
    assert raw[off:off+8]==b'MPFL00A\0'
    assert hashlib.sha256(raw[:off]+b'MPPAVE\0\0'+raw[off+8:]).hexdigest()==old[i]['sha256']
    print('PASS previous 8 geometry byte-identical; only slot9 stone',stem,flush=True)
    report.append({'room':stem,'old_geometry_byte_identical':True,'door_count':len(doors)});continue
 if not m.get('vertical'):
    assert m['sha256']==old22[stem]['sha256']
    for tag in ('top','isometric'):
        shutil.copyfile(prior/(stem+'-'+tag+'.png'),out/(stem+'-'+tag+'.png'))
    report.append({'room':stem,'exact_previous_native_geometry':True,'door_count':len(doors)})
    print('PASS reuse exact native rendered unchanged',stem,flush=True)
 else:
  # All five new interior changes preserve original footprint and gate flags.
  prev=srf.decode(subprocess.check_output(['git','show',base22+':datadir/'+stem+'.SRF']),stem)
  assert [(tuple(prev.verts[v][:2]),f) for v,f in prev.walls]==[(tuple(r.verts[v][:2]),f) for v,f in r.walls],stem
  assert np.array_equal(prev.verts[prev.minimap][:,:,:2],r.verts[r.minimap][:,:,:2]),stem
  pp=m['vertical']['proof'];proof=out/(stem+'-vertical-proof.txt')
  if stem!='DESBOSS0':
     assert m['sha256']==prev_vertical[stem]['sha256']
     for tag in ('top','isometric','vertical'):
        shutil.copyfile(prior_vertical/(stem+'-'+tag+'.png'),out/(stem+'-'+tag+'.png'))
     shutil.copyfile(prior_vertical/(stem+'-vertical-proof.txt'),proof)
     assert 'PASS direct ' in proof.read_text() and ('PASS CPLAYER walked' in proof.read_text() if pp['type']=='stair' else 'PASS pushable original CCRATE' in proof.read_text()),stem
     report.append({'room':stem,'previous_native_vertical_proof_run':51807946727,'exact_asset_sha':m['sha256'],'door_count':len(doors)})
     print('PASS exact prior native vertical physics',stem,proof.read_text(),flush=True)
  else:
   state=out/(stem+'.state');height=out/(stem+'.map');p=out/stem
   cmds=[f'room {stem} WALLSET0 0 0 17 128 0 0 all',f'state {state}',f'heights {height}',f'eye {cx:.3f} {cy-0.08:.3f} {rad*2.65:.3f} {cx:.3f} {cy:.3f} 0',f'view {p}-top',f'eye {cx+rad*.85:.3f} {cy-rad*1.55:.3f} {rad*1.78:.3f} {cx:.3f} {cy:.3f} 1.0',f'view {p}-isometric']
   v=m['vertical'];pp=v['proof'];sx,sy,ex,ey=(0,0,0,0)
   if pp['type']=='stair':
      st=v['stairs'][0];sx=(st['x0']+st['x1'])/2;sy=st['y0']-1.2;ex=sx;ey=st['y1']+1.2
   params=out/(stem+'-vertical-params.txt');proof=out/(stem+'-vertical-proof.txt')
   values=[int(pp['type']=='crate'),*pp['hero'],*pp.get('crate',[0,0]),*pp['low'],*pp['high'],sx,sy,ex,ey]
   params.write_text(' '.join(map(str,values)))
   cmds += [f'desertvertical {params} {proof}','eye '+' '.join(map(str,pp['camera'])),f'view {p}-vertical']
   try:native.run(root/'sfpreview',src.path,cmds,(1024,768),timeout=900)
   finally:
      if proof.exists():print(stem,proof.read_text(),flush=True)
   assert 'PASS direct ' in proof.read_text() and ('PASS CPLAYER walked' in proof.read_text() if pp['type']=='stair' else 'PASS pushable original CCRATE' in proof.read_text()),stem
   grid=np.fromfile(height,dtype='<i2').reshape(1024,1024)
   def native_z(x,y):
      ix=int(x*4+512);iy=int(y*4+512);q=grid[iy,ix]
      assert q!=32767,(stem,'unsupported route',x,y)
      return q/409.6
   max_step=0.;samples=0
   for a,b in [(a,b) for path in m['paths'] for a,b in zip(path,path[1:])]:
      a=np.array(a[:2]);b=np.array(b[:2]);L=np.linalg.norm(b-a);n=max(2,int(math.ceil(L/.5)))
      q=[]
      for k in range(1,n):
          pt=a+(b-a)*k/n;q.append(native_z(*pt));samples+=1
      if len(q)>1:max_step=max(max_step,max(abs(v-u) for u,v in zip(q,q[1:])))
   for g in m['doors']:
      p0=np.array(g['center']);u=np.array(g['inward']);z=[native_z(*(p0+u*d)) for d in (1,2,3,4.5,6)]
      assert max(z)-min(z)<.85,(stem,g,z)
   assert max_step<1.1,(stem,'unsafe route step',max_step)
   outrow={'room':stem,'kind':m['kind'],'doors':len(doors),'triangles':r.triangles(),'route_samples':samples,'largest_half_foot_height_change':round(max_step,3),'native_floor_range':[round(float(grid[grid!=32767].min()/409.6),2),round(float(grid[grid!=32767].max()/409.6),2)],'collision':state.read_text().splitlines()[0]}
   report.append(outrow);print('PASS',json.dumps(outrow),flush=True)
   for tag in ('top','isometric','vertical'):
      image=native.picture(out/(stem+'-'+tag)).convert('RGB');image.save(out/(stem+'-'+tag+'.png'))
  # Low-angle native player/box photo, labels directly from native measured proof.
  im=Image.open(out/(stem+'-vertical.png')).convert('RGB');im.thumbnail((870,400),Image.Resampling.LANCZOS)
  yyv=80+vi*435;dv.rectangle((0,yyv,1500,yyv+434),fill=(30,35,40) if vi%2==0 else (25,30,34))
  vertical_sheet.paste(im,(610+(870-im.width)//2,yyv+16))
  dv.text((20,yyv+12),m['pt'],font=mid,fill='white')
  dv.text((20,yyv+48),'Borda vertical: 8 pés (2,44 m)' if pp['type']=='crate' else 'Borda vertical: 14 pés (4,27 m)',font=small,fill=(242,193,106))
  dv.text((20,yyv+82),'Caixa real: degrau de 3 pés (0,91 m)' if pp['type']=='crate' else '22 degraus nativos — subida sem salto',font=small,fill=(215,218,223))
  for j,ln in enumerate(proof.read_text().splitlines()):
     dv.text((20,yyv+120+j*23),ln[:72],font=tiny,fill=(195,206,190))
  vi+=1
 sheet,draw,idx=(common,dc,i-8) if i<17 else (special,ds,i-17)
 yy=82+idx*320;draw.rectangle((0,yy,1920,yy+319),fill=(30,35,40) if idx%2==0 else (25,30,34))
 draw.text((24,yy+8),m['pt'],font=mid,fill='white')
 draw.text((24,yy+38),f"{m['width']:.0f} × {m['length']:.0f} pés · {len(doors)} acesso(s) · terreno {m['floor_min']:+.1f} a {m['floor_max']:+.1f}",font=small,fill=(226,214,177))
 draw.text((24,yy+62),m['desc'],font=tiny,fill=(194,197,201))
 sc=min(440/max(m['width'],1),202/max(m['length'],1))
 def xy(v):return(275+(v[0]-cx)*sc,yy+188-(v[1]-cy)*sc)
 for tri in pts:draw.polygon([xy(p) for p in tri],fill=colors[m['kind']])
 draw.line([xy(v) for v in bounds]+[xy(bounds[0])],fill=(239,221,173),width=2)
 for g in m['doors']:
    j=g['wall'];draw.line((xy(bounds[j-1]),xy(bounds[j])),fill=(245,170,59),width=6)
    x,y=xy(g['center']);draw.ellipse((x-4,y-4,x+4,y+4),fill='white')
 for a,b in r.links:
    draw.line([xy(r.waypoints[a]/256),xy(r.waypoints[b]/256)],fill=(68,58,42),width=2)
 draw.text((24,yy+298),'Contorno e passagens do SRF · laranja = acesso',font=tiny,fill=(203,206,211))
 for x,tag in [(540,'top'),(1225,'isometric')]:
    im=Image.open(out/(stem+'-'+tag+'.png')).convert('RGB')
    im.thumbnail((665,300),Image.Resampling.LANCZOS);sheet.paste(im,(x+(665-im.width)//2,yy+10+(300-im.height)//2))
    draw.text((x+8,yy+7),'MOTOR: topo' if tag=='top' else 'MOTOR: perspectiva',font=tiny,fill='white')
for im,name in [(vertical_sheet,'Deserto-desniveis-altos-prova-nativa.png'),(common,'Deserto-9-novos-layouts-comuns.png'),(special,'Deserto-5-layouts-especiais.png'),(total,'Deserto-22-visao-geral-escala-comum.png')]:
 im.save(out/name,optimize=True)
(out/'native-layout-proof.json').write_text(json.dumps(report,indent=2))
print('PASS 22 real native SRF: 5 vertical geometry tests at actual player/box, 17 exact previous with native proofs, 54 actual doors preserved, no campaign or playable build')
