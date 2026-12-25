"""Run native MAPGEN, native doors, saves and export its real SoulFu minimap geometry."""
from pathlib import Path
from collections import defaultdict
import sys,subprocess,math,re
from sfpipe import native,sdf
from PIL import Image,ImageDraw,ImageFont

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
archive=sdf.open_source(root/'datafile.sdf').path
base='22c0d0ba627e01c59003dcff52132657b75cd02a'
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
assert {p for p in changed if p.startswith(('datadir/','source/'))}=={'source/kz_forest_campaign.h','source/map.c'},changed
print('PASS exact all assets, prior SFX, music, scripts, shops, quest, gates and save loader unchanged')

def invoke(cmd,files=(),size=(64,48),timeout=1800):
    try:native.run(root/'sfpreview',archive,['room ELFTWN0 WALLSET0 0 0 17 36 11 3 all',cmd],size,timeout=timeout)
    finally:
        for p in files:
            if p.exists():print(p.read_text(),flush=True)

# The genuine MAPGEN seed setup plus focused generation on its real Sewer prefix.
stats=[]
for party,n in ((1,86),(2,85),(4,85)):
    p=out/f'campaign-graph-party{party}.txt'
    invoke(f'campaigngraph {party} {n} {p}',(p,))
    s=p.read_text();assert s.count('FULL party=')==4 and s.count('FOCUSED party=')==n and 'PASS native full MAPGEN' in s
    for line in s.splitlines():
        if not line.startswith(('FULL ','FOCUSED ','FALLBACK ')):continue
        record=dict(re.findall(r'(\w+)=(-?\d+)',line))
        assert record['citydist']=='5' and record['citydegree']=='1' and int(record['cycles'])>=2
        stats.append((line.split()[0],party,int(record['citydist']),int(record['cycles']),int(record['junctions']),int(record['exitdist'])))
assert sum(x[0]=='FOCUSED' for x in stats)==256 and sum(x[0]=='FULL' for x in stats)==12 and sum(x[0]=='FALLBACK' for x in stats)==3
print('PASS 256 actual focused seeds, 12 full campaigns, 3 non-linear bounded fallbacks; every city leaf and two native circuits')

# Actual native generated room route: enter/leave/re-enter one bridge, real boss
# gates, three core drops / deposits, native save and return to the true Caves.
p=out/'native-forest'
r=Path(str(p)+'-route.txt')
invoke(f'campaignroute 142 {p}',(r,),size=(1000,750))
assert 'PASS native city leaf' in r.read_text() and 'PASS same reciprocal native door' in r.read_text() and 'PASS actual generated campaign' in r.read_text()
for name in ('city-arrival','jaguar-active','jaguar-victory','guardian-awake','shrine','caves'):
    native.picture(Path(str(p)+'-'+name)).convert('RGB').save(Path(str(p)+'-'+name+'.png'))
v=out/'legacy-save-compatibility.txt';invoke(f'campaignlegacy {v}',(v,))
assert 'PASS native KZS1' in v.read_text() and 'PASS native KZS2' in v.read_text()
v=out/'legacy-kzs3-forest.txt';invoke(f'explorelegacy3 {v}',(v,))
assert 'PASS preceding native KZS3' in v.read_text()

# The diagrams are drawn from runtime-exported native minimap triangles and
# wall endpoints, with preserved proportions and north-up orientation.
def draw_map(prefix,seed,party):
    nodes={};tris=defaultdict(list);walls={};edges=[]
    def xy_pairs(values):return list(zip(values[::2],values[1::2]))
    for line in Path(str(prefix)+'-shape.txt').read_text().splitlines():
        t=line.split();kind=t[0]
        if kind=='ROOM':
            i=int(t[1]);nodes[i]={'name':t[2],'x':float(t[3]),'y':float(t[4]),'rot':int(t[5]),'level':int(t[6]),'flags':int(t[7])}
        elif kind=='TRI':tris[int(t[1])].append(xy_pairs(list(map(float,t[2:]))))
        elif kind=='WALL':walls[int(t[1])]=xy_pairs(list(map(float,t[2:])))
        elif kind=='EDGE':edges.append((int(t[1]),int(t[2]),int(t[3]),int(t[4]),tuple(map(float,t[5:7])),tuple(map(float,t[7:9]))))
    assert len(nodes)==20 and len(walls)==20 and len(tris)==20
    assert len(edges) in (21,22),(seed,len(edges))
    city=next(i for i,n in nodes.items() if n['name']=='ELFTWN0')
    ce=[e for e in edges if city in e[:2]]
    assert len(ce)==1 and (ce[0][2] if ce[0][0]==city else ce[0][3])==13
    # Validate exact native graph-vs-shape edge endpoints/ids.
    graph={int(t[0]):list(map(int,t[6:])) for t in (l.split() for l in Path(str(prefix)+'-graph.txt').read_text().splitlines())}
    assert {(min(i,j),max(i,j)) for i,ps in graph.items() for j in ps}=={(a,b) for a,b,*_ in edges}
    gpoints=[point for group in tris.values() for tri in group for point in tri]+[point for group in walls.values() for point in group]
    gpoints += [p for e in edges for p in e[-2:]]
    xmin=min(p[0] for p in gpoints);xmax=max(p[0] for p in gpoints)
    ymin=min(p[1] for p in gpoints);ymax=max(p[1] for p in gpoints)
    dx=xmax-xmin;dy=ymax-ymin;scale=2180/max(dx,dy,1)
    W=max(1200,int(dx*scale+210));H=max(1060,int(dy*scale+330))
    xpad=(W-dx*scale)/2;ytop=145+(H-330-dy*scale)/2
    def pos(p):return (xpad+(p[0]-xmin)*scale,ytop+(ymax-p[1])*scale)
    bg='#191613';ink='#F4E7CA';gold='#AA8F05';line='#B6A241';dark='#58491D'
    im=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(im)
    title=ImageFont.load_default(size=32);reg=ImageFont.load_default(size=20);small=ImageFont.load_default(size=16)
    d.text((35,24),f'FOREST  |  MINIMAPA NATIVO  |  SEED {seed}',font=title,fill=ink)
    metric=dict(re.findall(r'(\w+)=(-?\d+)',Path(str(prefix)+'-report.txt').read_text()))
    d.text((35,74),f'{party} jogador(es)   •   {metric["cycles"]} circuitos   •   {metric["junctions"]} bifurcações   •   cidade a {metric["citydist"]} passagens de Sewers',font=reg,fill='#CBBF9E')
    # Native doors use their actual mapped wall centers, never node-centre lines.
    for a,b,wa,wb,ad,bd in edges:d.line([pos(ad),pos(bd)],fill=line,width=6)
    named={'SEWERST0':('SEWERS','#98AEB4'),'ELFTWN0':('CIDADE DOS ELFOS','#90D7AF'),'JUNGBOS0':('JAGUAR','#F49E74'),'JUNGBOS1':('GUARDIÃO','#F49E74'),'JUNGSHRN':('SANTUÁRIO','#DDD2B1'),'JUNGCAV0':('GRUTA','#DDD2B1'),'CAVES000':('CAVES','#98AEB4')}
    cores={'JUNGLE01':'CORE 1','JUNGLE03':'CORE 2','JUNGLE10':'CORE 3'}
    for i,n in nodes.items():
        name=n['name'];label,color=named.get(name,(cores.get(name,name.replace('JUNGLE','SALA ')), '#BFEA8C' if name in cores else '#E5CB74'))
        fill=gold if name not in named and name not in cores else '#8D7640'
        for tri in tris[i]:d.polygon([pos(p) for p in tri],fill=fill)
        outline=[pos(p) for p in walls[i]];d.line(outline+[outline[0]],fill=color,width=4 if name in named or name in cores else 2)
    for a,b,wa,wb,ad,bd in edges:
        for point in (ad,bd):
            x,y=pos(point);d.rectangle((x-4,y-4,x+4,y+4),fill='#FFE1A2',outline=dark,width=1)
    for i,n in nodes.items():
        name=n['name'];label,color=named.get(name,(cores.get(name,name.replace('JUNGLE','SALA ')),'#BFEA8C' if name in cores else '#E5CB74'))
        x,y=pos((n['x'],n['y']));bbox=d.textbbox((0,0),label,font=small)
        w=bbox[2]-bbox[0];h=bbox[3]-bbox[1]
        # Label just outside the actual room outline, not over its doorways.
        y=max(pos(q)[1] for q in walls[i])+8
        d.rounded_rectangle((x-w/2-5,y-3,x+w/2+5,y+h+4),radius=3,fill=bg)
        d.text((x,y),label,font=small,fill=color,anchor='mt')
    d.line((35,H-112,W-35,H-112),fill='#54452C',width=2)
    d.text((35,H-92),'Dourado: área explorável  |  Verde: cidade / núcleos  |  Laranja: chefes  |  Quadrado: porta real conectada',font=small,fill='#D3C6A2')
    d.text((35,H-55),'Forma, posição, rotação e portas exportadas diretamente do minimapa SRF e do grafo MAPGEN em execução.',font=small,fill='#D3C6A2')
    im.save(Path(str(prefix)+'-minimapa.png'),optimize=True)

for seed,party in [(142,2),(918,1),(4571,4)]:
    p=out/f'forest-seed-{seed}'
    invoke(f'exploremap {seed} {party} {p}',(Path(str(p)+'-report.txt'),))
    draw_map(p,seed,party)
# Human-readable aggregate without any invented generation measurements.
counts={n:sum(x[3]==n for x in stats if x[0]=='FOCUSED') for n in (2,3)}
summary=f'PASS 256 focused native seeds + 12 full campaigns + 3 fallbacks. Every city degree 1, 5 crossings from Sewers; mandatory path bypasses city. Circuits 2/3: {counts[2]}/{counts[3]} focused seeds. Junctions range {min(x[4] for x in stats)}–{max(x[4] for x in stats)}. KZS1/2 and preceding KZS3 saved graph preserved. Native route, one bridge, dry town respawn, bosses and 3 cores all passed.'
(out/'exploration-summary.txt').write_text(summary+'\n')
print(summary)
