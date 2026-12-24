// Offline native room-object authoring; no runtime or campaign code.
import {readFileSync,writeFileSync} from 'node:fs';
function roomInfo(a){
 let d=new DataView(a.buffer),offsets=Array.from({length:14},(_,i)=>d.getUint32(40+4*i)),p=offsets[0]+2;
 let V=Array.from({length:d.getUint16(offsets[0])},(_,i)=>[d.getInt16(p+6*i)/256,d.getInt16(p+6*i+2)/256,d.getInt16(p+6*i+4)/256]);
 p=offsets[2];let T=Array.from({length:32},()=>[]);for(let s=0;s<32;s++){let n=d.getUint16(p);p+=2;for(let i=0;i<n;i++){T[s].push([d.getUint16(p),d.getUint16(p+4),d.getUint16(p+8)]);p+=12}}
 let f=offsets[4],flags=Array.from(a.slice(f,f+32)),names=Array.from({length:32},(_,i)=>String.fromCharCode(...a.slice(f+32+i*8,f+40+i*8)).replace(/\0/g,""));
 p=offsets[3];let nw=d.getUint16(p);p+=2;let walls=[];for(let i=0;i<nw;i++,p+=3)walls.push([V[d.getUint16(p)],d.getUint8(p+2)]);
 p=offsets[6];let n=a[p];p+=2;let way=[];for(let i=0;i<n;i++,p+=4)way.push([d.getInt16(p)/256,d.getInt16(p+2)/256]);p+=n*n;let nl=d.getUint16(p);p+=2;let links=[];for(let i=0;i<nl;i++,p+=2)links.push([way[a[p]],way[a[p+1]]]);
 p=offsets[9];let g=d.getUint16(p);p+=2;let groups=[];for(let i=0;i<g;i++){let n=d.getUint16(p);p+=2;let o=[];for(let j=0;j<n;j++,p+=22)o.push({name:String.fromCharCode(...a.slice(p,p+13)).split("\0")[0],detail:a[p+13],team:a[p+14],facing:a[p+15],pos:[d.getInt16(p+16)/256,d.getInt16(p+18)/256,d.getInt16(p+20)/256]});groups.push(o)}
 if(p!==a.length)throw Error("room structure");
 return {a,d,offsets,V,T,flags,names,walls,way,links,groups,water:a[34]*100/255-50}
}
function dist(x,y,a,b){let dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/Math.max(.001,dx*dx+dy*dy)));return Math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)}
function placeInRoom(a,spec,plan){
 let r=roomInfo(a),city=spec.role==="city",boss=spec.role==="boss-arena",grotto=spec.role==="transition",S=4,grid=new Map(),frameSlots=new Set(spec.frame_slots);
 const propAllowed=new Set(city?[0,1,2,6,17]:[7,8,9,19,27,4]);
 const navAllowed=new Set(city?[0,1,2,3,4,5,6,7,17,18,22]:[4,6,7,8,9,10,19,20,26,27]);
 for(let s=0;s<30;s++)if(!(r.flags[s]&2))for(let ids of r.T[s]){
   let [q,b,c]=ids.map(i=>r.V[i]),ux=b[0]-q[0],uy=b[1]-q[1],vx=c[0]-q[0],vy=c[1]-q[1],D=ux*vy-uy*vx;
   if(Math.abs(D)<1e-7)continue;let t={q,uz:b[2]-q[2],vz:c[2]-q[2],ux,uy,vx,vy,D,s};
   for(let X=Math.floor(Math.min(q[0],b[0],c[0])/S);X<=Math.floor(Math.max(q[0],b[0],c[0])/S);X++)
    for(let Y=Math.floor(Math.min(q[1],b[1],c[1])/S);Y<=Math.floor(Math.max(q[1],b[1],c[1])/S);Y++){let k=X+","+Y;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(t)}
 }
 function surface(x,y){
  let ar=grid.get(Math.floor(x/S)+","+Math.floor(y/S))||[],best=null;
  for(let t of ar){let ax=x-t.q[0],ay=y-t.q[1],u=(ax*t.vy-ay*t.vx)/t.D,v=(t.ux*ay-t.uy*ax)/t.D;if(u>=-.001&&v>=-.001&&u+v<=1.001){let z=t.q[2]+u*t.uz+v*t.vz;if(!best||z>best.z+.005||(Math.abs(z-best.z)<.005&&propAllowed.has(t.s)))best={z,s:t.s}}}
  return best;
 }
 let edges=r.walls.map((q,i)=>[r.walls[(i+r.walls.length-1)%r.walls.length][0],q[0]]),gates=r.walls.flatMap((q,i)=>((q[1]&15)===5)?[[(q[0][0]+r.walls[(i+r.walls.length-1)%r.walls.length][0][0])/2,(q[0][1]+r.walls[(i+r.walls.length-1)%r.walls.length][0][1])/2]]:[]);if(city)gates=[[-6,-52.6],[13,52.2]];
 let path=spec.paths?spec.paths.flatMap(c=>c.slice(1).map((p,i)=>[c[i],p])):r.links;
 let pathDist=(x,y)=>Math.min(...path.map(([a,b])=>dist(x,y,a,b))),edgeDist=(x,y)=>Math.min(...edges.map(([a,b])=>dist(x,y,a,b))),gateDist=(x,y)=>Math.min(...gates.map(([gx,gy])=>Math.hypot(x-gx,y-gy)));
 let step=1.25,minx=Math.floor(Math.min(...r.walls.map(x=>x[0][0]))/step),maxx=Math.ceil(Math.max(...r.walls.map(x=>x[0][0]))/step),miny=Math.floor(Math.min(...r.walls.map(x=>x[0][1]))/step),maxy=Math.ceil(Math.max(...r.walls.map(x=>x[0][1]))/step);
 let walk=new Map(),seeds=[];
 for(let i=minx;i<=maxx;i++)for(let j=miny;j<=maxy;j++){let x=i*step,y=j*step,h=surface(x,y);if(!h||h.z<r.water+.22||!navAllowed.has(h.s)||edgeDist(x,y)<1.0)continue;let k=i+","+j,p={x,y,z:h.z,s:h.s,i,j,pd:pathDist(x,y),ed:edgeDist(x,y),gd:gateDist(x,y)};walk.set(k,p);if(p.pd<1.75)seeds.push(p)}
 // Height-connected candidates reachable from actual native waypoints without
 // requiring a jump over terrain or a passage through any solid rock/trunk.
 let visited=new Set(),queue=seeds.map(p=>[p,0]);for(let [p] of queue)visited.add(p.i+","+p.j);
 for(let q=0;q<queue.length;q++){let [p,L]=queue[q];if(L>=20)continue;for(let [di,dj] of [[1,0],[-1,0],[0,1],[0,-1]]){let k=(p.i+di)+","+(p.j+dj),b=walk.get(k);if(b&&!visited.has(k)&&Math.abs(p.z-b.z)<=1.0){visited.add(k);queue.push([b,L+step]);}}}
 let actors=r.groups[0].map(o=>o.pos),candidates=[];
 for(let k of visited){let p=walk.get(k);if(!propAllowed.has(p.s)||p.ed<4.0||p.gd<9.0||p.pd>17)continue;
  if(boss&&Math.hypot(p.x,p.y)<23)continue;
  if(city&&p.pd<3.7)continue;
  let actor=Math.min(...actors.map(q=>Math.hypot(p.x-q[0],p.y-q[1])));if(actor<3.7)continue;
  let ok=true,lo=p.z,hi=p.z;
  for(let i=0;i<8;i++){let ang=i*Math.PI/4,h=surface(p.x+1.85*Math.cos(ang),p.y+1.85*Math.sin(ang));if(!h||!navAllowed.has(h.s)||h.z<r.water+.22){ok=false;break}lo=Math.min(lo,h.z);hi=Math.max(hi,h.z)}
  if(!ok||hi-lo>.82)continue;
  let nearSolid=0;for(let i=0;i<8;i++){let ang=i*Math.PI/4,h=surface(p.x+3.2*Math.cos(ang),p.y+3.2*Math.sin(ang));if(!h||!navAllowed.has(h.s)||Math.abs(h.z-p.z)>1.7)nearSolid++;}
  candidates.push({...p,actor,rough:hi-lo,nearSolid});
 }
 let chosen=[],names=plan.props,anchors=plan.anchors;
 function choose(name,detail,anchor,kind){
   let preferredPd=kind==="special"?6.5:kind==="chest"?7.5:6.3;
   let minPd=city?4.0:5.0;
   // Special chest in the flooded island is at the optional dead-end, not on
   // a mandatory through path. Other props stay outside the main circulation.
   if(kind==="special"&&spec.stem==="JUNGLE05")minPd=2.3;
   let cand=candidates.filter(p=>p.pd>=minPd&&chosen.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>=3.9));
   if(!cand.length)cand=candidates.filter(p=>p.pd>=4.35&&chosen.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>=3.9));
   if(!cand.length)throw Error("not enough clear props "+spec.stem+" "+name+" candidate="+candidates.length);
   function score(p){
      let d=Math.hypot(p.x-anchor[0],p.y-anchor[1]),noise=(Math.sin(p.x*4.31+p.y*3.91+chosen.length*5.31+spec.stem.charCodeAt(spec.stem.length-1))*0.5+.5)*.85;
      let nearer=kind==="special"&&spec.stem==="JUNGLE05"?1.6:1.;
      let wallReward=Math.min(2,p.nearSolid*.45);
      return nearer*d+.72*Math.abs(p.pd-preferredPd)+p.rough*2+noise-wallReward+(p.ed<5?1.5:0);
   }
   cand.sort((a,b)=>score(a)-score(b));let p=cand[0];
   let yaw=0;
   // Face nearest actual navigable centerline; native object facing byte uses
   // its original 256-step orientation and room_spawn_all applies its rotation.
   let best=Infinity,target=anchor;
   for(let [a,b] of path){let dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((p.x-a[0])*dx+(p.y-a[1])*dy)/Math.max(.001,dx*dx+dy*dy))),c=[a[0]+dx*t,a[1]+dy*t],D=Math.hypot(c[0]-p.x,c[1]-p.y);if(D<best){best=D;target=c}}
   yaw=((Math.round(Math.atan2(target[1]-p.y,target[0]-p.x)*256/(2*Math.PI))%256)+256)%256;
   let pos=[p.x,p.y,Math.round((p.z+.055)*256)/256];
   chosen.push({...p,name,detail,team:0,facing:yaw,pos,kind,anchor});
 }
 // Anchor groups near landmark shoulders. Chest placements get first choice:
 // they are the valuable interactables, then smaller breakables compose clusters.
 if(plan.special)for(let i=0;i<plan.special.length;i++)choose("CELCHEST.RUN",plan.special[i],plan.specialAnchor||anchors[(i+1)%anchors.length],"special");
 for(let i=0;i<plan.chests.length;i++)choose("CELCHEST.RUN",plan.chests[i],anchors[(i+1)%anchors.length],"chest");
 for(let i=0;i<names.length;i++)choose(names[i]+".RUN",240,anchors[i%anchors.length],"breakable");
 let traps=[];
 for(let tr of plan.reserved||[]){
  let cand=candidates.filter(p=>p.pd>=10.5&&p.gd>=14.5&&p.ed>=5.0&&p.actor>=10.3&&chosen.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>=3.5)&&traps.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>=20));
  if(!cand.length)cand=candidates.filter(p=>p.pd>=9.5&&p.gd>=14.5&&p.ed>=5&&p.actor>=8&&chosen.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>=3.5)&&traps.every(q=>Math.hypot(p.x-q.x,p.y-q.y)>=20));
  if(!cand.length)throw Error("no optional direct trap pocket "+spec.stem);
  cand.sort((a,b)=>Math.hypot(a.x-tr.anchor[0],a.y-tr.anchor[1])-Math.hypot(b.x-tr.anchor[0],b.y-tr.anchor[1]));let p=cand[0];
  traps.push({...p,theme:tr.theme,pos:[p.x,p.y,Math.round((p.z+.055)*256)/256],kind:"reserved",anchor:tr.anchor});
 }
 return {placements:chosen,reserved:traps,candidateCount:candidates.length,walkCount:visited.size,room:r};
}
function appendObjects(a,placements){
 let r=roomInfo(a);if(r.groups.length!==1)throw Error("expected one authored forest group");
 let n=r.groups[0].length;if(n+placements.length>60)throw Error("native object ID limit");
 let out=new Uint8Array(a.length+placements.length*22);out.set(a);let dv=new DataView(out.buffer),p=a.length;dv.setUint16(r.offsets[9]+2,n+placements.length);
 for(let o of placements){if(o.name.length>12)throw Error("actor name");for(let i=0;i<o.name.length;i++)out[p+i]=o.name.charCodeAt(i);out[p+13]=o.detail;out[p+14]=o.team;out[p+15]=o.facing;for(let i=0;i<3;i++)dv.setInt16(p+16+i*2,Math.round(o.pos[i]*256));p+=22;}
 return out;
}
let [input,output,stem,manifestPath,planPath]=process.argv.slice(2);if(!input||!output||input===output)throw Error("separate inputs required");let manifest=JSON.parse(readFileSync(manifestPath)),plan=JSON.parse(readFileSync(planPath))[stem],spec=manifest.rooms.find(s=>s.stem===stem);let a=Uint8Array.from(readFileSync(input)),x=placeInRoom(a,spec,plan);for(let q of spec.placement_adjustments||[]){Object.assign(x.placements[q.index],{pos:q.to,facing:q.facing});}
 // Keep the previously approved island anchor, geometry and probability; only reward subtype changes.
 for(let i=0;i<x.placements.length;i++){if(spec.props[i]?.optional_island_reward){x.placements[i].detail=spec.props[i].detail;x.placements[i].kind="chest";}}
 for(let q of spec.themed_traps||[])x.placements.push(q);
 writeFileSync(output,appendObjects(a,x.placements));console.log(JSON.stringify({stem,props:x.placements.length,reserved:x.reserved.length}));
