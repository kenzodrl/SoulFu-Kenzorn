"""Read native MAPGEN graph rows; simulate only abstract desert topology.
No mapgen or game logic changes. Coordinates, collisions and geometry not simulated."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys,random,itertools,statistics,csv,hashlib
from sfpipe import sdf,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
# Single process avoids repeated initialization; native generator creates fresh worlds.
raw=out/'native-graphs.txt'
try:
 native.run(root/'sfpreview',src.path,['room ELFTWN0 WALLSET0 0 0 17 36 11 3 all',f'mapdiversity 0 128 {raw}'],(64,48),timeout=2200)
finally:
 if raw.exists(): print('Native graph rows written:',len(raw.read_text().splitlines()),flush=True)
areas={0:'Castle Town',1:'Cellar',2:'Sewers',11:'Forest',3:'Caves',4:'Upper Dungeon',5:'Lower Dungeon',6:'Dwarven Mines',7:'Abyss I'}
def graphrows(p):
 worlds={};failed=[];replays=[];domain=None
 for line in p.read_text().splitlines():
  f=line.split();k=f[0]
  if k=='DOMAIN':domain=list(map(int,f[1:]))
  elif k=='START':pass
  elif k=='BEGIN':seed,size=map(int,f[1:]);nodes={};edges=[]
  elif k=='ROOM':
   i,area,name,rotation,level,flags=f[1:];nodes[int(i)]=(int(area),name,int(rotation),int(level),int(flags))
  elif k=='EDGE':edges.append(tuple(map(int,f[1:])))
  elif k=='END':
   assert int(f[1])==seed and len(nodes)==size and seed not in worlds
   worlds[seed]=(nodes,edges)
  elif k=='FAILED':failed.append(int(f[1]))
  elif k=='REPLAY':replays.append(int(f[1]))
  else:raise ValueError(line)
 return worlds,failed,replays,domain
worlds,failed,replays,domain=graphrows(raw)
assert len(worlds)+len(failed)==128
assert domain==[4096,4095],domain
assert replays
def connected(nodes,edges):
 if not nodes:return 0
 adj=defaultdict(set)
 for u,v,*_ in edges:adj[u].add(v);adj[v].add(u)
 seen=set();components=0
 for u in nodes:
  if u in seen:continue
  components+=1;q=[u];seen.add(u)
  while q:
   for v in adj[q.pop()]:
    if v not in seen:seen.add(v);q.append(v)
 return components
def digest(value):
 return hashlib.sha256(json.dumps(value,separators=(',',':')).encode()).hexdigest()
def graphmetrics(nodes,edges,group):
 # Sorted node label multiset and unordered label-pair edge multiset; repeated
 # SRF names remain multiplicities, making this conservative (not graph isomorphism).
 inside={i:r for i,r in nodes.items() if r[0]==group}
 internal=[e for e in edges if e[0] in inside and e[1] in inside]
 labels=sorted(r[1] for r in inside.values())
 pairs=sorted(tuple(sorted((inside[u][1],inside[v][1]))) for u,v,*_ in internal)
 topo=digest([labels,pairs])
 orientations=sorted((r[1],r[2]) for r in inside.values())
 rotation=digest([labels,pairs,orientations])
 all_degree=Counter(x for e in edges for x in e[:2])
 comps=connected(inside,internal)
 return dict(rooms=len(inside),templates=len(set(labels)),edges=len(internal),components=comps,cycles=len(internal)-len(inside)+comps,
             ends=sum(all_degree[i]==1 for i in inside),branches=sum(all_degree[i]>=3 for i in inside),
             topology=topo,rotation=rotation)
records=[];incomplete=[]
for seed,(nodes,edges) in worlds.items():
 assert len({(e[0],e[1]) for e in edges})==len(edges) and connected(nodes,edges)==1
 if not any(r[1]=='BOSS000' for r in nodes.values()):incomplete.append(seed);continue
 for group,name in areas.items():
  m=graphmetrics(nodes,edges,group);assert m['rooms']>0
  records.append(dict(seed=seed,region=name,**m))
# Use the same successful complete-world set for every native region.
valid=len(worlds)-len(incomplete)
assert valid>=100,dict(valid=valid,failed=failed,incomplete=incomplete)
# Desert: 22 real SRF door socket counts. Two sockets reserved for region boundaries.
d=json.loads(Path('qa/map-diversity/desert-port-audit.json').read_text())
caps={r['stem']:len(r['doors']) for r in d['rooms']}
assert len(caps)==22 and sum(caps.values())==54
assert all(x['flag']==5 for r in d['rooms'] for x in r['doors'])
assert all([x['wall'] for x in r['doors']]==r['manifest_doors'] for r in d['rooms'])
leaves=sorted(n for n,c in caps.items() if c==1)
common=[n for n,c in caps.items() if n.startswith('DESERT') and c>=2]
assert len(common)==13 and len(leaves)==6
# Prototype: three phases, two boss vertices as mandatory cuts; city leaf
# between bosses, shrine after second; no bypass. Start and end external
# pseudo-nodes each consume one matching real room socket. All 22 templates
# included once. Extra simple edges only inside a phase, beyond a spanning tree.
def prototype(seed,target):
 rng=random.Random(seed)
 for attempt in range(5000):
  c=common[:];rng.shuffle(c);i=rng.randrange(3,7);j=rng.randrange(i+3,len(c)-1)
  groups=[c[:i],c[i:j],c[j:]]
  line=groups[0]+['DESBOSS0']+groups[1]+['DESBOSS1']+groups[2]+['DESEXIT0']
  edges={tuple(sorted(e)) for e in zip(line,line[1:])}
  rem=caps.copy()
  for u,v in edges:rem[u]-=1;rem[v]-=1
  rem[line[0]]-=1;rem['DESEXIT0']-=1
  if min(rem.values())<0:continue
  def attach(leaf,choices):
   choices=[x for x in choices if rem[x]>0]
   if not choices:return False
   v=rng.choice(choices);edges.add(tuple(sorted((leaf,v))));rem[v]-=1;rem[leaf]-=1;return True
  if not attach('DESTOWN0',groups[1]) or not attach('DESSHRN0',groups[2]):continue
  rest=[x for x in leaves if x not in ('DESTOWN0','DESSHRN0')];rng.shuffle(rest)
  if not all(attach(n,c) for n in rest):continue
  count=0
  while count<target:
   possible=[(u,v) for group in groups for u,v in itertools.combinations(sorted(group),2) if rem[u]>0 and rem[v]>0 and (u,v) not in edges]
   if not possible:break
   u,v=rng.choice(possible);edges.add((u,v));rem[u]-=1;rem[v]-=1;count+=1
  if count!=target:continue
  assert len(edges)==21+target
  return sorted(edges),line[0]
 raise RuntimeError(f'prototype cannot find {target} loops, seed {seed}')
ds=[]
for i,seed in enumerate(sorted(set(worlds)-set(incomplete))):
 target=3+i%3
 edges,entry=prototype(seed,target)
 names=sorted(caps)
 deg=Counter(x for e in edges for x in e);deg[entry]+=1;deg['DESEXIT0']+=1
 assert all(deg[n]<=caps[n] for n in names) and deg['DESTOWN0']==deg['DESSHRN0']==1 and deg['DESBOSS0']==deg['DESBOSS1']==2
 # Check actual cut property of prototype by graph reachability.
 for boss in ('DESBOSS0','DESBOSS1'):
  assert connected(set(names)-{boss},[e for e in edges if boss not in e])==2
 ds.append(dict(seed=seed,region='Desert (abstract prototype)',rooms=22,templates=22,edges=len(edges),components=1,cycles=len(edges)-21,ends=sum(deg[n]==1 for n in names),branches=sum(deg[n]>=3 for n in names),topology=digest([names,edges]),rotation='',entry=entry))
with (out/'native-regions.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
with (out/'desert-prototype.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(ds[0]));w.writeheader();w.writerows(ds)
def rangemean(rows,key):
 v=[r[key] for r in rows]
 return f'{min(v)}..{max(v)} (avg {statistics.mean(v):.2f})'
summary=[]
for name in list(areas.values())+['Desert (abstract prototype)']:
 rows=ds if name.endswith('prototype)') else [x for x in records if x['region']==name]
 summary.append(dict(region=name,samples=len(rows),topologies=len({x['topology'] for x in rows}),rotated_layouts=len({x['rotation'] for x in rows}) if rows[0]['rotation'] else None,
                   rooms=rangemean(rows,'rooms'),templates=rangemean(rows,'templates'),edges=rangemean(rows,'edges'),cycles=rangemean(rows,'cycles'),ends=rangemean(rows,'ends'),branches=rangemean(rows,'branches')))
report=dict(requested_seeds=128,complete_native_worlds=valid,failed=failed,incomplete=incomplete,domain=domain,deterministic_replay=replays,regions=summary,
    desert_capacity=54,desert_external_sockets=2,max_desert_edges=26,max_desert_cycles=5,prototype_note='Abstract labeled connectivity only; never run in game.')
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
table=['Region | sampled | distinct connections | connections + rotations | rooms | cycles | junctions | dead ends','---|---:|---:|---:|---|---|---|---']
for x in summary:table.append(f"{x['region']} | {x['samples']} | {x['topologies']} | {x['rotated_layouts'] if x['rotated_layouts'] is not None else 'not simulated'} | {x['rooms']} | {x['cycles']} | {x['branches']} | {x['ends']}")
(out/'summary.md').write_text('\n'.join(table)+'\n')
print(json.dumps(report,indent=2),flush=True)
