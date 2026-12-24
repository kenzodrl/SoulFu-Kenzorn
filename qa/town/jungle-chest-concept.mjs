/* Native chest concept. New chest skin uses the original CHESTNRM skeleton
 * and static boning frames without changing CHEST.DDD or its actual action
 * animation: bone 0 is body, bone 1 is lid. Uses the already approved forest
 * indexed material atlas, ELBRKCOL.PCX; no room or gameplay assignment.
 */
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
function authorChest(template){
 const d=new DataView(template.buffer,template.byteOffset,template.byteLength),scale=d.getUint16(0),unit=scale/20000;
 let i=12,nv=d.getUint16(i),nu=d.getUint16(i+2),nj=d.getUint16(i+4),nb=d.getUint16(i+6);i+=8+nv*9+nu*4;
 for(let l=0;l<4;l++){const mode=template[i++];if(mode){const n=d.getUint16(i+2);i+=4+n*12}}
 const rigEnd=i+nj+nb*5,tail=template.slice(i),u16=(a,v)=>a.push((v>>8)&255,v&255);
 let verts=[],bindings=[],vm=new Map,uvs=[],um=new Map,triangles=[];
 function vertex(p,b){let q=p.map(x=>Math.round(x/unit)),k=q.join(",")+":"+b;if(q.some(x=>Math.abs(x)>32767))throw Error("native coord out of bounds");if(!vm.has(k)){vm.set(k,verts.length);verts.push(q);bindings.push(b)}return vm.get(k)}
 function uv(color,c){let q=[8*color+4+(c===1?1:c===2?-1:0),c===0?88:c===1?120:152],k=q.join(",");if(!um.has(k)){um.set(k,uvs.length);uvs.push(q)}return um.get(k)}
 function tri(a,c,e,col,b){let v=[vertex(a,b),vertex(c,b),vertex(e,b)];if(new Set(v).size===3)triangles.push(v.map((x,j)=>[x,uv(col,j)]))}
 function quad(a,c,e,f,col,b,col2=col){tri(a,c,e,col,b);tri(a,e,f,col2,b)}
 function box(x,y,z,X,Y,Z,co,b){let a=x-X/2,q=y-Y/2,p=[[a,q,z],[a+X,q,z],[a+X,q+Y,z],[a,q+Y,z],[a,q,z+Z],[a+X,q,z+Z],[a+X,q+Y,z+Z],[a,q+Y,z+Z]];[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]].forEach((s,j)=>quad(...s.map(k=>p[k]),Array.isArray(co)?co[j]:co,b))}
 function frontFace(points,y,col,b){let a=0;for(let j=0;j<points.length;j++){let p=points[j],q=points[(j+1)%points.length];a+=p[0]*q[1]-q[0]*p[1]}if(a>0)points=points.slice().reverse();let ctr=[points.reduce((s,p)=>s+p[0],0)/points.length,y,points.reduce((s,p)=>s+p[1],0)/points.length];for(let j=0;j<points.length;j++){let [x,z]=points[j],[X,Z]=points[(j+1)%points.length];tri(ctr,[x,y,z],[X,y,Z],col,b)}}
 // Bone 0: hollow bottom constructed to the same original rim elevation/footprint.
 box(0,0,.12,2.55,2.46,.22,[2,2,3,3,3,3],0);
 box(0,-1.17,.30,2.45,.24,.79,[1,2,3,2,2,2],0);box(0,1.17,.30,2.45,.24,.79,[1,2,2,2,3,2],0);
 box(-1.18,0,.30,.24,2.17,.79,[1,2,2,2,2,3],0);box(1.18,0,.30,.24,2.17,.79,[1,2,2,3,2,2],0);
 // Front, rear and side faces are separate broad aged boards with silhouettes.
 for(let z of [.33,.58,.83]){
  let k=Math.round((z-.33)/.25),wood=[3,4,3][k];
  box(0,1.305,z,2.17,.105,.225,[2,5,2,2,wood,2],0);
  box(0,-1.305,z,2.17,.105,.225,[2,5,wood,2,2,2],0);
  box(-1.305,0,z,.105,2.12,.225,[2,5,2,2,2,wood],0);
  box(1.305,0,z,.105,2.12,.225,[2,5,2,wood,2,2],0);
 }
 // Stone shoes/vertical buttresses, rendered in olive and pale carved sandstone.
 for(let x of [-1.23,1.23])for(let y of [-1.23,1.23]){
   box(x,y,.11,.34,.36,.23,[20,23,21,22,21,22],0);
   box(x,y,.33,.245,.25,.64,[20,23,22,21,22,21],0);
   box(x,y,.96,.34,.35,.145,[20,23,21,22,21,22],0);
 }
 // Continuous wood rim supports opened lid without covering cavity.
 for(let y of [-1.235,1.235])box(0,y,1.015,2.58,.20,.105,[2,5,3,3,3,3],0);
 for(let x of [-1.24,1.24])box(x,0,1.015,.20,2.28,.105,[2,5,3,3,3,3],0);
 // Two carved diamond insets on the actual front stone buttresses.
 for(let x of [-1.23,1.23]){
  frontFace([[x,.47],[x+.088,.63],[x,.80],[x-.088,.63]],1.375,25,0);
  frontFace([[x,.55],[x+.039,.63],[x,.70],[x-.039,.63]],1.378,19,0);
 }
 // Bone 1: lid sits in original boning space and is driven by CHEST's frame 192.
 const arch=[[-1.34,6.645],[-1.39,7.150],[-1.14,7.780],[-.64,8.150],[0,8.385],[.64,8.150],[1.14,7.780],[1.39,7.150],[1.34,6.645]];
 const at=(x,p)=>[x,p[0],p[1]];
 function skin(x0,x1,arc,colors,b,rev=false){
   for(let j=0;j<arc.length-1;j++){let a=at(x0,arc[j]),c=at(x1,arc[j]),e=at(x1,arc[j+1]),f=at(x0,arc[j+1]);let col=Array.isArray(colors)?colors[j%colors.length]:colors; if(rev)quad(a,f,e,c,col,b);else quad(a,c,e,f,col,b)}
 }
 let back=arch.map(([y,z])=>[y*.984,z-.026]);skin(-1.397,1.397,back,2,1);
 let wood=[3,4,3,4,3,6];
 for(let k=0;k<6;k++){
   let x=-1.395+k*.465;skin(x+.012,x+.454,arch,[wood[k],wood[k],wood[k],wood[k],wood[k],wood[k],wood[k],wood[k]],1);
 }
 // The real hollow interior of the lid: curved shell only, not a filled dome.
 const inside=arch.map(([y,z])=>[y*.84,z-.17]);
 skin(-1.24,1.24,inside,[1,2,2,2,2,2,2,1],1,true);
 // Lid end panels (outer and inner), drawn polygonal and held on the original pivot.
 for(let sg of [-1,1]){
  let xo=sg*1.397,xi=sg*1.24,oc=[xo,0,6.83],ic=[xi,0,6.83];
  for(let j=0;j<arch.length-1;j++){
   let A=at(xo,arch[j]),B=at(xo,arch[j+1]),C=at(xi,inside[j]),D=at(xi,inside[j+1]);
   if(sg<0){tri(oc,A,B,3,1);tri(ic,D,C,2,1);quad(A,C,D,B,4,1);}
   else{tri(oc,B,A,3,1);tri(ic,C,D,2,1);quad(A,B,D,C,4,1);}
  }
  // At the hinge and latch edges the hollow inner shell ends at matching rim.
  quad(at(xo,arch[0]),at(xo,arch.at(-1)),at(xi,inside.at(-1)),at(xi,inside[0]),3,1);
 }
 for(let j of [0,arch.length-1]){
   const ao=at(-1.397,arch[j]),bo=at(1.397,arch[j]),ai=at(-1.24,inside[j]),bi=at(1.24,inside[j]);
   if(j===0)quad(ao,ai,bi,bo,3,1);else quad(ao,bo,bi,ai,3,1);
 }
 // Two carved stone bands follow the curved dome, with textured shade facets.
 let band=arch.map(([y,z],j)=>[y*1.025,z+(j===0||j===arch.length-1?.012:.065)]);
 for(let x of [-.98,.98]){
   skin(x-.15,x+.15,band,[21,22,23,22,23,22,21,21],1);
   for(let j=0;j<band.length-1;j++){
    quad(at(x-.15,arch[j]),at(x-.15,band[j]),at(x-.15,band[j+1]),at(x-.15,arch[j+1]),20,1);
    quad(at(x+.15,arch[j]),at(x+.15,arch[j+1]),at(x+.15,band[j+1]),at(x+.15,band[j]),20,1);
   }
   // Gold-brown pin at the front of the old stone fastening.
   box(x,1.431,6.89,.17,.075,.17,[20,23,21,22,25,22],1);
 }
 // Two rear hinge plates, left connected to each bone independently.
 for(let x of [-.90,.90]){
  box(x,-1.39,.86,.22,.16,.25,[20,23,21,21,21,21],0);
  box(x,-1.40,6.65,.22,.12,.24,[20,23,21,21,21,21],1);
 }
 // Recognizable old clasp: dark bronze frame on body, hasp on lid.
 box(0,1.408,.60,.64,.16,.50,[11,10,11,11,10,11],0);
 box(0,1.50,.665,.45,.065,.355,[11,17,11,10,26,10],0);
 frontFace([[-.08,.915],[-.105,.88],[-.074,.835],[-.045,.81],[-.069,.735],[.069,.735],[.045,.81],[.074,.835],[.105,.88],[.08,.915],[0,.945]],1.55,12,0);
 box(0,1.42,6.65,.36,.14,.59,[11,10,11,11,10,11],1);
 frontFace([[-.12,6.90],[0,7.10],[.12,6.90],[0,6.78]],1.506,17,1);
 // Tiny bronze rivets on the lock plate, at either side of the keyhole.
 for(let x of [-.19,.19])box(x,1.54,.848,.047,.042,.055,17,0);
 const out=Array.from(template.slice(0,12));
 u16(out,verts.length);u16(out,uvs.length);u16(out,nj);u16(out,nb);
 for(let k=0;k<verts.length;k++){verts[k].forEach(v=>u16(out,v));let b=bindings[k];out.push(b,b,63)}
 for(let q of uvs)q.forEach(v=>u16(out,v));
 out.push(1,16,255);u16(out,triangles.length);for(let t of triangles)for(let [v,u] of t){u16(out,v);u16(out,u)}out.push(0,0,0,...tail);
 return {bytes:Uint8Array.from(out),stats:{verts:verts.length,triangles:triangles.length,bones:[bindings.filter(x=>x===0).length,bindings.filter(x=>x===1).length]}}
}
const datadir=process.argv[2]||'datadir',out=process.argv[3]||'chest-concept-output';
mkdirSync(out,{recursive:true});
const m=authorChest(readFileSync(join(datadir,'CHESTNRM.DDD')));
writeFileSync(join(out,'ELCHEST.DDD'),m.bytes);
console.log(m.stats);
