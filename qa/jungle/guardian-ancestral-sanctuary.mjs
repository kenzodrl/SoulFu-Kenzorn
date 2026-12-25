import {readFileSync,writeFileSync} from 'node:fs';
/* Native JUNGBOS1 only: preserve every stored wall, door, waypoint, object,
 * tree/portal vertex and material outside the new arena. Partition the actual
 * floor triangles into a circular earthwork rather than coplanar overlays.
 * Three inert stone altars and monumental ruined south henge are visual only. */
function design(raw){
 const d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength),A=Array.from({length:14},(_,i)=>d.getUint32(40+4*i)),U=256;
 const V=Array.from({length:d.getUint16(A[0])},(_,i)=>[0,1,2].map(k=>d.getInt16(A[0]+2+i*6+k*2)));
 const UV=Array.from({length:d.getUint16(A[1])},(_,i)=>[0,1].map(k=>d.getInt16(A[1]+2+i*4+k*2)));
 let p=A[2],T=[];for(let s=0;s<32;s++){let n=d.getUint16(p);p+=2;T.push(Array.from({length:n},(_,i)=>[0,1,2].map(k=>[d.getUint16(p+i*12+k*4),d.getUint16(p+i*12+k*4+2)])));p+=n*12}
 if(p!==A[3]||V.length!==23338)throw Error("exact approved arena base required");
 const oldV=V.length,oldT=T.map(x=>x.length),Q=Array.from(raw.slice(A[4],A[6]));
 const VM=new Map(V.map((x,i)=>[x.join(),i])),UM=new Map(UV.map((x,i)=>[x.join(),i]));
 function name(s,n,f){Q[s]=f;for(let i=0;i<8;i++)Q[32+s*8+i]=i<n.length?n.charCodeAt(i):0;}
 name(18,"ELRJADE",35);name(19,"ELRJADE",5);name(20,"ELRCAP",5);name(22,"ELRSTONE",5);name(29,"ELRBLACK",35);
 const quant=p=>p.map(x=>Math.round(x*U)),vi=p=>{let a=quant(p),k=a.join();if(!VM.has(k)){VM.set(k,V.length);V.push(a)}return VM.get(k)},ui=p=>{let a=quant(p),k=a.join();if(!UM.has(k)){UM.set(k,UV.length);UV.push(a)}return UM.get(k)};
 const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-9,norm(a)));
 const area=(a,b,c)=>((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]));
 function tri(s,p,uv){let ids=p.map(vi);if(new Set(ids).size<3)return;let z=ids.map(i=>V[i]);if(norm(cross(sub(z[1],z[0]),sub(z[2],z[0])))<1)return;T[s].push(ids.map((v,i)=>[v,ui(uv[i])]));}
 function quad(s,p,uv=[[0,0],[1,0],[1,1],[0,1]]){tri(s,[p[0],p[1],p[2]],[uv[0],uv[1],uv[2]]);tri(s,[p[0],p[2],p[3]],[uv[0],uv[2],uv[3]]);}
 function floor(s,p,scale=3.5){if(area(p[0],p[1],p[2])<0)p=p.slice().reverse();let u=p.map(x=>[x[0]/scale,x[1]/scale]);for(let i=1;i<p.length-1;i++)tri(s,[p[0],p[i],p[i+1]],[u[0],u[i],u[i+1]])}
 const oldFloor=[];for(let s of [4,6,7,8,9,10,26,27,28])for(let t of T[s]){let a=t.map(x=>V[x[0]].map(y=>y/U));if(Math.abs(area(...a))>.005&&([7,8,9].includes(s)||area(...a)>0))oldFloor.push(a)}
 function ground(x,y){let z=-1000;for(let a of oldFloor){let [p,q,r]=a;if(x<Math.min(p[0],q[0],r[0])-.001||x>Math.max(p[0],q[0],r[0])+.001||y<Math.min(p[1],q[1],r[1])-.001||y>Math.max(p[1],q[1],r[1])+.001)continue;let s=area(p,q,r),b=area([x,y],q,r)/s,c=area(p,[x,y],r)/s,e=1-b-c;if(Math.min(b,c,e)>=-.0001)z=Math.max(z,b*p[2]+c*q[2]+e*r[2])}if(z<-900)throw Error("unsupported ground "+[x,y]);return z}
 function ring(cx,cy,z,rx,ry,n=24,phase=0,rough=0){return Array.from({length:n},(_,i)=>[cx+rx*Math.cos(phase+2*Math.PI*i/n)*(1+rough*Math.sin(i*2.17)),cy+ry*Math.sin(phase+2*Math.PI*i/n)*(1+rough*Math.cos(i*1.83)),z])}
 function disk(s,r,c,scale=3.4){for(let i=0;i<r.length;i++)floor(s,[r[i],r[(i+1)%r.length],c],scale)}
 function shell(s,l,h,scale=3.1){for(let i=0;i<l.length;i++){let j=(i+1)%l.length,w=norm(sub(l[j],l[i]))/scale,z=norm(sub(h[i],l[i]))/scale;quad(s,[l[i],l[j],h[j],h[i]],[[0,0],[w,0],[w,z],[0,z]])}}
 function split(poly,a,b){let ins=[],outs=[];for(let i=0;i<poly.length;i++){let p=poly[i],q=poly[(i+1)%poly.length],x=area(a,b,p),y=area(a,b,q),pi=x>=-1e-9,qi=y>=-1e-9;(pi?ins:outs).push(p);if(pi!==qi){let z=add(p,mul(sub(q,p),x/(x-y)));ins.push(z);outs.push(z)}}return [ins,outs]}
 function partition(poly,r){let inside=poly,out=[];for(let i=0;i<r.length&&inside.length>=3;i++){let [a,b]=split(inside,r[i],r[(i+1)%r.length]);if(b.length>=3)out.push(b);inside=a}return [inside.length>=3?inside:[],out]}
 function fan(s,poly,orig=false){for(let i=1;i<poly.length-1;i++){let p=[poly[0],poly[i],poly[i+1]];if(Math.abs(area(p[0],p[1],p[2]))<.0001)continue;if(area(p[0],p[1],p[2])<0)p.reverse();tri(s,p.map(x=>x.slice(0,3)),p.map(x=>orig?x.slice(3,5):[x[0]/3.9,x[1]/3.9]))}}
 // Nested convex irregular rings share exact ground interpolation; the old
 // terrain outside them is untouched and no top-surface overlap is introduced.
 const rings=[[29.0,22],[27.8,19],[27.35,20],[26.4,22],[25.6,9],[9.1,22],[8.7,19],[8.35,20],[6.9,9],[5.5,20],[5.2,9]].map(([r,s])=>({r:ring(0,-1.0,0,r,r*.94,40,.04,.018),s}));
 // slot assigned to outside of next ring, start with original material.
 let changed=0;let originals=[T[7],T[8],T[9]];for(let s of [7,8,9])T[s]=[];for(let s of [7,8,9]){let old=originals[s-7];for(let t of old){let poly=t.map(([v,u])=>[...V[v].map(x=>x/U),...UV[u].map(x=>x/U)]);if(poly.every(p=>Math.hypot(p[0],p[1]+1)>34)||poly.some(p=>p[2]>1.8)||Math.abs(area(poly[0],poly[1],poly[2]))<.001){T[s].push(t);continue}
   let keep=poly,slot=s,orig=true;
   // If no overlap with outer ring preserve original byte-exact triangle.
   let [in0,out0]=partition(keep,rings[0].r);if(!in0.length){T[s].push(t);continue}
   changed++;for(let p of out0)fan(s,p,true);keep=in0;slot=rings[0].s;orig=false;
   for(let R of rings.slice(1)){let [i,o]=partition(keep,R.r);for(let q of o)fan(slot,q);keep=i;slot=R.s;if(!keep.length)break}
   if(keep.length)fan(slot,keep)
 }}
 // The curved walls have irregular heights and real supported foundations.
 function tier(cx,cy,r,z0,z1,n=10,phase=0,top=27,side=26){
  let l=ring(cx,cy,z0,r,r,n,phase,.035),h=ring(cx,cy,z1,r*.92,r*.92,n,phase,.035);shell(side,l,h);disk(top,h,[cx,cy,z1],2.7);return h
 }
 function rod(a,b,r1,r2,n=7){
  let d=unit(sub(b,a)),u=unit(cross(d,Math.abs(d[2])>.9?[0,1,0]:[0,0,1])),v=cross(d,u);
  let radial=(p,r)=>Array.from({length:n},(_,i)=>add(p,add(mul(u,r*Math.cos(2*Math.PI*i/n)),mul(v,r*Math.sin(2*Math.PI*i/n)))));shell(12,radial(a,r1),radial(b,r2),2.7)
 }
 function stone(cx,cy,rx,ry,h,phase=0){
  let n=8,l=ring(cx,cy,0,rx,ry,n,phase,.07).map(p=>[p[0],p[1],ground(p[0],p[1])-.09]),base=Math.max(...l.map(p=>p[2])),a=ring(cx,cy,base+.38,rx*.92,ry*.92,n,phase,.09),b=ring(cx+.20,cy-.16,base+h*.83,rx*.76,ry*.77,n,phase,.11),c=ring(cx+.28,cy-.14,base+h,rx*.63,ry*.66,n,phase,.13);
  shell(26,l,a,3.1);shell(4,a,b,3.4);shell(26,b,c,3.2);disk(27,c,[cx+.28,cy-.14,base+h],3);
  // Black beveled band follows actual ledge, not extruded shell. Inset and
  // barely raised so no coplanar duplication/wall-height changes.
  for(let i=0;i<n;i++){let j=(i+1)%n,lo=lerp(a[i],b[i],.035),ln=lerp(a[j],b[j],.035),hi=lerp(a[i],b[i],.065),hn=lerp(a[j],b[j],.065);let f=unit(cross(sub(ln,lo),sub(hi,lo)));let off=mul(f,.025);quad(29,[add(lo,off),add(ln,off),add(hn,off),add(hi,off)])}
  return base+h
 }
 const lerp=(a,b,t)=>add(mul(a,1-t),mul(b,t));
 function arcwall(cx,cy,ra,rb,deg0,deg1,h,n){
  let pts=[];for(let i=0;i<=n;i++){let a=(deg0+(deg1-deg0)*i/n)*Math.PI/180;pts.push([cx+ra*Math.cos(a),cy+rb*Math.sin(a)])}
  for(let i=0;i<n;i++){let a=pts[i],b=pts[i+1],m=[(a[0]+b[0])/2,(a[1]+b[1])/2],d=unit([b[0]-a[0],b[1]-a[1]]),v=[-d[1]*1.0,d[0]*1.0],pol=[sub(a,v),sub(b,v),add(b,v),add(a,v)],lo=pol.map(p=>[...p,ground(...p)-.08]),z=Math.max(...lo.map(p=>p[2]))+h*(.84+.16*Math.cos(i*1.8)),hi=pol.map(p=>[...p,z]);shell(i%2?4:26,lo,hi);floor(27,hi,2.9);
   if(i%2===0){let root=[...m,z-.2],end=[m[0]*.88,m[1]*.88,ground(m[0]*.88,m[1]*.88)+.15];rod(root,lerp(root,end,.48),.58,.42);rod(lerp(root,end,.48),end,.42,.06)}
  }
 }
 // Enter between enormous ruined pillars, away from the central axis and
 // original prop sites. Curved outer rubble wings suggest an earthwork temple.
 const pillars=[[-8.5,-26.8,2.1,1.9,8.5,.12],[8.5,-26.8,2.15,1.9,7.3,.3],[-30.5,-22.8,2.45,2.1,6.8,.23],[31.3,-22.5,2.4,2.0,8.0,.1],[-33.4,-11.5,2.1,2.2,5.1,.38],[33.6,-11.2,2.2,2.0,5.8,.21]];
 for(let [x,y,rx,ry,h,p]of pillars){let z=stone(x,y,rx,ry,h,p),sg=Math.sign(x);let a=[x-sg*.9,y,z-.9],b=[x-sg*1.35,y-.65,z*.58],c=[x-sg*2.15,y-.10,ground(x-sg*2.15,y-.10)+.18];rod(a,b,.67,.45,8);rod(b,c,.45,.065,8);}
 arcwall(0,-1,34,33,192,223,3.2,4);arcwall(0,-1,34,33,317,348,3.6,4);
 // Monumental stepped shrine backs occupy the original north terraces,
 // behind their old arches. Separate worn silhouettes, same ancient masonry.
 function block(cx,cy,z,dx,dy,h,colour=26){
   let c=.24,ps=[[-dx/2+c,-dy/2],[dx/2-c,-dy/2],[dx/2,-dy/2+c],[dx/2,dy/2-c],[dx/2-c,dy/2],[-dx/2+c,dy/2],[-dx/2,dy/2-c],[-dx/2,-dy/2+c]];
   const l=ps.map(p=>[cx+p[0],cy+p[1],z]),t=ps.map(p=>[cx+p[0],cy+p[1],z+h]);shell(colour,l,t,3.1);disk(27,t,[cx,cy,z+h],3.0)
 }
 function temple(x,y,kind){
   block(x,y,6,9.0,4.6,2.9,26);block(x,y,8.9,9.3,4.7,.38,4);
   if(kind===0){block(x,y,9.28,7.4,3.8,2.35,26);block(x-.7,y,11.63,5.3,3.1,2.0,4);block(x-.7,y,13.63,5.7,3.25,.43,26)}
   else{block(x+.35,y,9.28,7.6,3.8,1.65,4);block(x+1.0,y,10.93,5.8,3.2,2.1,26);block(x+1.9,y,13.03,2.6,2.0,1.0,4)}
   let yfront=y-2.32;
   // A broad stone-carved diamond visibly identifies the sanctuary rather
   // than a fake dark door; an aged jade inset and black rim at its face.
   let a=[x,yfront,8.50],r=1.03,diamond=[[x-r,yfront-.025,a[2]],[x,yfront-.025,a[2]+r],[x+r,yfront-.025,a[2]],[x,yfront-.025,a[2]-r]];
   quad(29,diamond.slice().reverse(),[[.5,0],[1,.5],[.5,1],[0,.5]]);
   let d=diamond.map(p=>[a[0]+(p[0]-a[0])*.74,yfront-.045,a[2]+(p[2]-a[2])*.74]);quad(18,d.slice().reverse(),[[.5,0],[1,.5],[.5,1],[0,.5]]);
   let side=x<0?-1:1,root=[x+side*2.2,y+.6,13.0],r1=[x+side*3.7,y-.4,10.9],r2=[x+side*4.5,y-1.2,8.4],r3=[x+side*4.65,y-2.0,6.05];rod(root,r1,.61,.52,8);rod(r1,r2,.52,.41,8);rod(r2,r3,.41,.08,8)
 }
 temple(-19,28.25,0);temple(19,28.25,1);
 // Three compact ceremonial pedestals outside the central combat disk.
 // Their repeated jade core language ties each unique ruin to the same quest.
 const altarStartVertex=V.length,altarStartUV=UV.length,altarStartTriangles=T.map(x=>x.length);const altars=[];const arenaCenter=[0,-1],altarRadius=25;
 const altarSites=[210,330,90].map(d=>{let t=d*Math.PI/180;return [arenaCenter[0]+altarRadius*Math.cos(t),arenaCenter[1]+altarRadius*Math.sin(t),t]});
 // One shared top datum; the lower foundation alone conforms to the original terrain.
 const altarBase=Math.ceil((Math.max(...altarSites.flatMap(([x,y,t])=>ring(x,y,0,2.6,2.6,10,t,.025).map(p=>ground(p[0],p[1]))))+.26)*256)/256;
 function altar(id,x,y,angle){
  let R=2.6,zz=ground(x,y),foot=ring(x,y,0,R,R,10,angle,.025),lo=foot.map(p=>[p[0],p[1],ground(p[0],p[1])-.07]),base=altarBase;
  let a=ring(x,y,base,R*.95,R*.95,10,angle,.025);shell(26,lo,a);disk(27,a,[x,y,base],2.8);
  // upper steps are smaller and physically supported, with a dark stone lip
  let b=ring(x,y,base+.42,R*.82,R*.82,10,angle,.025),c=ring(x,y,base+.87,R*.69,R*.69,10,angle,.025);
  let inner0=ring(x,y,base,R*.82,R*.82,10,angle,.025);shell(4,inner0,b);disk(27,b,[x,y,base+.42],2.3);
  let inner1=ring(x,y,base+.42,R*.69,R*.69,10,angle,.025);shell(26,inner1,c);disk(27,c,[x,y,base+.87],2.3);
  // Three stone jaws cradle a hewn jade rhombus, each with a distinct
  // number of small side stones, roots and chipped masonry.
  const plinth0=ring(x,y,base+.87,1.28,1.28,8,angle,.025),plinth1=ring(x,y,base+1.62,1.42,1.42,8,angle,.025);shell(26,plinth0,plinth1,2.0);disk(27,plinth1,[x,y,base+1.62],2.0);
  const band0=ring(x,y,base+1.43,1.40,1.40,8,angle,.025),band1=ring(x,y,base+1.53,1.43,1.43,8,angle,.025);shell(29,band0,band1,2.0);
  const z=base+1.62,cr=ring(x,y,z+1.05,.87,.87,6,angle+.2,.06),peak=[x,y,z+2.65],bottom=[x,y,z+.18];
  for(let i=0;i<cr.length;i++){let j=(i+1)%cr.length;tri(18,[cr[i],cr[j],peak],[[0,0],[1,0],[.5,1]]);tri(18,[cr[j],cr[i],bottom],[[0,0],[1,0],[.5,1]])}
  for(let k=0;k<3;k++){let t=angle+2*Math.PI*k/3,px=x+Math.cos(t)*1.33,py=y+Math.sin(t)*1.33;
   let l=ring(px,py,z,.48,.48,6,t,.09),h=ring(px+Math.cos(t)*.10,py+Math.sin(t)*.10,z+1.10+.26*(k%2),.38,.38,6,t,.09);shell(26,l,h,2);disk(27,h,[px+Math.cos(t)*.10,py+Math.sin(t)*.10,h[0][2]],2)
   let br=[px,py,z+.55],mid=[x+Math.cos(t)*1.86,y+Math.sin(t)*1.86,base+.35],end=[x+Math.cos(t)*2.62,y+Math.sin(t)*2.62,ground(x+Math.cos(t)*2.62,y+Math.sin(t)*2.62)+.09];rod(br,mid,.36,.24,6);rod(mid,end,.24,.045,6)
  }
  altars.push({id,x,y,terrain:zz,base,crystal_z:z+2.65,approach:[x+Math.cos(angle+Math.PI)*3.6,y+Math.sin(angle+Math.PI)*3.6]})
 }
 altarSites.forEach(([x,y,t],i)=>altar(i+1,x,y,t));
 if(V.length>60000||T.reduce((s,t)=>s+t.length,0)>60000)throw Error("native geometry limit");
 function u16(out,x){out.push((x>>8)&255,x&255)}
 let vb=[],ub=[],tb=[];u16(vb,V.length);for(let v of V)for(let x of v)u16(vb,x);u16(ub,UV.length);for(let v of UV)for(let x of v)u16(ub,x);for(let a of T){u16(tb,a.length);for(let t of a)for(let c of t)for(let x of c)u16(tb,x)}
 let head=Array.from(raw.slice(0,96)),wall=Array.from(raw.slice(A[3],A[4])),tail=Array.from(raw.slice(A[6]));
 // Existing three guaranteed special reward chests only: move to the two
 // already walkable raised terraces. Keep type/detail/team and all other
 // object records bit-for-bit, no reward gating in this visual branch.
 const rewardSites=[[-19,19.5],[16.5,19.5],[21.5,19.5]],rewards=[];let op=A[9]-A[6],ng=(tail[op]<<8)|tail[op+1];op+=2;
 for(let g=0;g<ng;g++){let n=(tail[op]<<8)|tail[op+1];op+=2;for(let i=0;i<n;i++,op+=22){let name=String.fromCharCode(...tail.slice(op,op+13)).replace(/\0/g,"");if(name==="CELCHEST.RUN"&&tail[op+13]===247){
  let [x,y]=rewardSites[rewards.length],z=ground(x,y)+.012;if(Math.abs(z-6)>.08)throw Error("reward terrace not supported");
  tail[op+15]=192;let p=[x,y,z].map(v=>Math.round(v*256));for(let k=0;k<3;k++){tail[op+16+2*k]=(p[k]>>8)&255;tail[op+17+2*k]=p[k]&255}rewards.push({index:i,position:p.map(v=>v/256),facing:192,detail:247});
 }}}
 if(rewards.length!==3)throw Error("reward identity count");
 let offs=A.slice(),z=96;offs[0]=z;z+=vb.length;offs[1]=z;z+=ub.length;offs[2]=z;z+=tb.length;offs[3]=z;z+=wall.length;offs[4]=z;z+=Q.length;let shift=z-A[6];for(let i of [6,7,8,9])offs[i]+=shift;
 let hd=new DataView(Uint8Array.from(head).buffer);for(let i=0;i<14;i++)hd.setUint32(40+i*4,offs[i]);let out=new Uint8Array(z+tail.length),at=0;for(let b of [new Uint8Array(hd.buffer),vb,ub,tb,wall,Q,tail]){out.set(b,at);at+=b.length}
 return {data:out,report:{oldVertices:oldV,newVertices:V.length,oldTriangles:oldT.reduce((a,b)=>a+b,0),newTriangles:T.reduce((a,b)=>a+b.length,0),changedFloorTriangles:changed,altars,arenaCenter,altarRadius,altarBase,altarStartVertex,altarStartUV,altarStartTriangles,rewards,pillars,slotCounts:T.map(t=>t.length)}};
}

const r=design(readFileSync(process.argv[2]));writeFileSync(process.argv[3],r.data);console.log(JSON.stringify(r.report));
