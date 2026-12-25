import {readFileSync,writeFileSync} from 'node:fs';
/* Death-only articulated disassembly: duplicate each original bone only for
 * its debris component. Nondeath fronts/joints/bind transforms are exact
 * copies; no original vertices, UVs, materials or action poses are changed.
 * All boulders and root fragments become rigid body groups on release. */
function breakGuardian(raw,parts,groups){
 const U=.0006,d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength),nv=d.getUint16(12),nu=d.getUint16(14),nj=d.getUint16(16),nb=d.getUint16(18),nf=d.getUint16(6);
 if(nv!==3751||nj!==34||nb!==17||nf!==430)throw Error("exact approved animation plus stomp required");
 let V=Array.from({length:nv},(_,i)=>[0,1,2].map(k=>d.getInt16(20+i*9+2*k)*U)),oldBind=V.map((_,i)=>[raw[20+i*9+6],raw[20+i*9+7],raw[20+i*9+8]]);
 let rig=20+nv*9+nu*4;for(let l=0;l<4;l++){let mode=raw[rig++];if(mode)rig+=4+d.getUint16(rig+2)*12}
 let at=rig+nj+nb*5,old=[];
 for(let i=0;i<nf;i++){
  let hdr=Array.from(raw.slice(at,at+7));at+=7;
  let f=Array.from({length:nb},()=>{let r=[d.getInt16(at),d.getInt16(at+2),d.getInt16(at+4)];at+=6;return r});
  let j=Array.from({length:nj},()=>{let r=[d.getInt16(at),d.getInt16(at+2),d.getInt16(at+4)];at+=6;return r});
  let shadow=Array.from(raw.slice(at,at+4));at+=4;if(shadow.some(x=>x))throw Error("no shadows");
  old.push({hdr,f,j,shadow})
 }
 if(at!==raw.length)throw Error("unexpected animation bytes");
 const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,k)=>a.map(x=>x*k),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-9,norm(a))),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],clip=(x,a,b)=>Math.max(a,Math.min(x,b)),smooth=t=>{t=clip(t,0,1);return t*t*(3-2*t)},lerp=(a,b,t)=>add(mul(a,1-t),mul(b,t));
 const I=[[1,0,0],[0,1,0],[0,0,1]],mv=(M,v)=>M.map(r=>dot(r,v)),mm=(A,B)=>A.map(r=>[0,1,2].map(j=>r.reduce((s,x,k)=>s+x*B[k][j],0))),transpose=M=>[0,1,2].map(i=>M.map(r=>r[i]));
 const rot=(axis,angle)=>{let [x,y,z]=unit(axis),c=Math.cos(angle),s=Math.sin(angle),q=1-c;return [[c+x*x*q,x*y*q-z*s,x*z*q+y*s],[y*x*q+z*s,c+y*y*q,y*z*q-x*s],[z*x*q-y*s,z*y*q+x*s,c+z*z*q]]};
 const basis=(a,b,f)=>{let z=unit(sub(b,a)),y=unit(sub(f,mul(z,dot(f,z)))),x=unit(cross(y,z));return transpose([x,y,z])};
 const RJ=old[0].j.map(x=>mul(x,U)),RF=old[0].f.map(x=>mul(x,1/32767)),RB=Array.from({length:nb},(_,b)=>basis(RJ[2*b],RJ[2*b+1],RF[b]));
 const SM=old.map(f=>{let J=f.j.map(x=>mul(x,U)),F=f.f.map(x=>mul(x,1/32767));return {J,F,T:F.map((x,b)=>mm(basis(J[2*b],J[2*b+1],x),transpose(RB[b])))}}); 
 const posed=(i,frame)=>{let s=SM[frame],[b,c,w]=oldBind[i],a=add(s.J[2*b],mv(s.T[b],sub(V[i],RJ[2*b]))),z=add(s.J[2*c],mv(s.T[c],sub(V[i],RJ[2*c])));return lerp(z,a,(w&127)/127)};
 let owner=Array(nv).fill(16);groups.forEach((ps,g)=>ps.forEach(p=>parts[p].ids.forEach(i=>owner[i]=g)));
 const map=new Map,dups=[],get=(g,b)=>{let key=g+":"+b;if(!map.has(key)){map.set(key,nb+dups.length);dups.push([g,b])}return map.get(key)};
 const binds=oldBind.map(([a,b,w],i)=>[get(owner[i],a),get(owner[i],b),w]);
 const nBones=nb+dups.length,nJoints=2*nBones;if(nJoints>255)throw Error("native joint bound");
 // Explicit debris destinations: massive body stones form the central
 // ruins, head/shoulders/limbs separate at the outskirts, loosened roots
 // settle nearby. These are local visual offsets, not persistent objects.
 const targets=[
 [0,.4],[-3.0,.1],[3.0,.1],[-3.3,4.0],[3.3,4.0],
 [-3.9,2.6],[-5.0,-.6],[3.9,2.6],[5.0,-.6],
 [0,-2.4],[.1,-5.7],[-.1,-9.0],[-3.5,-3.0],[3.5,-3.0],[-1.9,2.1],[1.9,2.1],
 [1.0,-.9],[-3.8,-5.3],[3.8,-5.3],[-.6,3.7],[.6,-3.2],[-3.0,-8.0],[2.6,-10.0],
 [-6.0,-6.1],[-7.4,-2.8],[-8.0,1.0],[-7.4,4.5],[-6.7,-3.9],[-8.0,3.0],
 [6.0,-6.1],[7.4,-2.8],[8.0,1.0],[7.4,4.5],[6.7,-3.9],[8.0,3.0],
 [0,-7.3],[-5.8,-8.3],[5.8,-8.3],[-2.2,-5.5],[2.2,-5.5],[-3.9,-5.4],[4.5,-4.3],[4.4,-7.9]];
 const rootGroups=new Set([5,6,7,8,17,18,19,20,27,28,33,34,35,36,37,38,39,40,41,42]);
 const major=new Set([0,1,2,3,4,9,10,11,12,13,14,15,16,21,22,23,24,25,26,29,30,31,32]);
 let debris=groups.map((ps,g)=>{
  let ids=[];for(let i=0;i<nv;i++)if(owner[i]===g)ids.push(i);
  // Tendons go slack first; core drops, followed by shoulders, limbs and torso.
  let release=rootGroups.has(g)?7+(g%5)*2:g===16?12:g<5?20+(g%4):16+(g%7)*2;
  let src=215+release,pts=ids.map(i=>posed(i,src)),center=mul(pts.reduce(add,[0,0,0]),1/pts.length),local=pts.map(p=>sub(p,center));
  let axis=unit([.80+.12*Math.sin(g*2.1),.29*Math.cos(g*1.7),.25*Math.sin(g*.8)]);
  let angle=(g%2?-1:1)*(.64+.48*(g%5)/4);
  if(rootGroups.has(g)){
   // Longest real branch direction settles horizontally rather than leaving
   // tall upright roots when the colossus has already fallen apart.
   let longest=[0,0,1],len=0;for(let a of local)for(let b of local){let r=sub(b,a),D=dot(r,r);if(D>len){len=D;longest=r}}
   let l=unit(longest),h=unit([l[0],l[1],0]);if(norm(h)<.1)h=[0,1,0];let cr=cross(l,h);axis=norm(cr)>.0001?unit(cr):[1,0,0];angle=Math.acos(clip(dot(l,h),-1,1));
  }
  if(g===22){axis=unit([1,.23,.06]);angle=1.3;}
  if(g===16){axis=[1,0,0];angle=2.75;} // face the jade away, do not alter its texture
  let finalR=rot(axis,angle),finalPts=local.map(p=>mv(finalR,p)),radius=Math.max(...finalPts.map(p=>Math.hypot(p[0],p[1])))*.67;
  return {g,release,src,ids,local,center,axis,angle,target:targets[g].slice(),radius}
 });
 // Keep massive stone pieces distinct. Loose roots may rest across boulders.
 for(let loop=0;loop<18;loop++)for(let i=0;i<debris.length;i++)for(let j=i+1;j<debris.length;j++){
  let a=debris[i],b=debris[j];if(!major.has(i)||!major.has(j))continue;let dx=b.target[0]-a.target[0],dy=b.target[1]-a.target[1],D=Math.hypot(dx,dy)||.01,need=a.radius+b.radius-.15;if(D<need){let m=.5*(need-D),ux=dx/D,uy=dy/D;a.target[0]-=m*ux;a.target[1]-=m*uy;b.target[0]+=m*ux;b.target[1]+=m*uy}
 }
 const deathCount=90;
 for(let g of debris){
  let firstContact=-1;g.motion=[];
  for(let t=0;t<deathCount;t++){
   if(t<=g.release){g.motion.push(null);continue}
   let k=t-g.release;
   // Rotation eases into rest; horizontal momentum damps toward an explicit
   // clearing, gravity accelerates each detached piece down to its own floor.
   let q=clip(k/42,0,1),rr=smooth(clip(k/35,0,1)),M=rot(g.axis,g.angle*rr);
   let ease=1-(1-q)*(1-q),x=g.center[0]+ease*(g.target[0]-g.center[0]),y=g.center[1]+ease*(g.target[1]-g.center[1]);
   let rotated=g.local.map(p=>mv(M,p)),floor=.024-Math.min(...rotated.map(p=>p[2])),z=g.center[2]-(.5*.040*k*k)+.035*k;
   if(z<=floor&&firstContact<0)firstContact=k;
   if(firstContact>=0){let e=k-firstContact,bounce=e<22?.36*Math.exp(-e*.13)*Math.sin(Math.PI*e/7)**2:0;z=floor+bounce;}
   let near=[x,y,z];g.motion.push({M,near,minZ:Math.min(...rotated.map(p=>p[2]))+z,maxZ:Math.max(...rotated.map(p=>p[2]))+z});
  }
  g.firstContact=firstContact;let last=g.motion.at(-1);g.finalPoints=g.local.map(p=>add(last.near,mv(last.M,p)));
 }
 let header=Array.from(raw.slice(0,rig));header[16]=0;header[17]=nJoints;header[18]=0;header[19]=nBones;
 let newCount=nf-64+deathCount;header[6]=newCount>>8;header[7]=newCount&255;
 for(let i=0;i<nv;i++){let a=20+i*9;header[a+6]=binds[i][0];header[a+7]=binds[i][1];header[a+8]=binds[i][2]}
 let out=header;for(let i=0;i<nJoints;i++)out.push(5);for(let b=0;b<nBones;b++)out.push(0,0,b*2,0,b*2+1);
 const u16=(a,x)=>{x=Math.round(x);if(Math.abs(x)>32767)throw Error("joint overflow "+x);a.push((x>>8)&255,x&255)};
 function emit(frame,deathT=null,ko=false){
  let base=old[frame],hdr=base.hdr.slice(),Fs=base.f.map(x=>x.slice()),Js=base.j.map(x=>x.slice());
  if(deathT!==null){hdr[0]=ko?7:6;hdr[1]=0;}
  for(let [g,b] of dups){
   let k=debris[g],z=deathT===null?null:k.motion[deathT];
   if(!z){Fs.push(base.f[b].slice());Js.push(base.j[2*b].slice(),base.j[2*b+1].slice())}
   else{let rel=SM[k.src];Fs.push(mv(z.M,rel.F[b]).map(x=>Math.round(clip(x,-1,1)*32767)));for(let c=0;c<2;c++)Js.push(add(z.near,mv(z.M,sub(rel.J[2*b+c],k.center))).map(x=>Math.round(x/U)))}
  }
  out.push(...hdr);for(let f of Fs)for(let x of f)u16(out,x);for(let j of Js)for(let x of j)u16(out,x);out.push(0,0,0,0)
 }
 for(let i=0;i<215;i++)emit(i);
 for(let t=0;t<deathCount;t++)emit(215+Math.min(t,63),t);
 emit(279,deathCount-1,true);
 for(let i=280;i<nf;i++)emit(i);
 const all=debris.flatMap(x=>x.finalPoints),min=[0,1,2].map(k=>Math.min(...all.map(p=>p[k]))),max=[0,1,2].map(k=>Math.max(...all.map(p=>p[k])));
 return {data:Uint8Array.from(out),report:{groups:debris.length,oldBones:nb,bones:nBones,joints:nJoints,original_non_death_frames:nf-65,deathCount,newCount,min,max,groupsFinal:debris.map(g=>({id:g.g,release:g.release,contact:g.firstContact,center:g.motion.at(-1).near,minZ:g.motion.at(-1).minZ,maxZ:g.motion.at(-1).maxZ}))}};
}

const result=breakGuardian(readFileSync(process.argv[2]),JSON.parse(readFileSync("qa/jungle/root-guardian-boss-parts.json","utf8")),JSON.parse(readFileSync("qa/jungle/root-guardian-boss-debris-groups.json","utf8")));
writeFileSync(process.argv[3],result.data);console.log(JSON.stringify(result.report));
