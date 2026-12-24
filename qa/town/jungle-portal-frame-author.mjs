// Native offline SRF authoring utility. No runtime/campaign changes.
import {readFileSync,writeFileSync} from 'node:fs';
function appendFrame(a,stem='JUNGLE00'){
const city=stem==='ELFTWN0',grotto=stem==='JUNGCAV0',dense=city||stem==='JUNGLE09',exact=stem==='JUNGLE00';const barkSlot=city?21:grotto?18:24,leafSlot=city?14:23,vineSlot=city?13:21,blackSlot=city?28:25;
const d=new DataView(a.buffer);const offsets=Array.from({length:14},(_,i)=>d.getUint32(40+4*i));let p=offsets[0]+2;const V=Array.from({length:d.getUint16(offsets[0])},(_,i)=>[d.getInt16(p+6*i),d.getInt16(p+6*i+2),d.getInt16(p+6*i+4)]);p=offsets[1]+2;const U=Array.from({length:d.getUint16(offsets[1])},(_,i)=>[d.getInt16(p+4*i),d.getInt16(p+4*i+2)]);p=offsets[2];const T=Array.from({length:32},()=>[]);for(let s=0;s<32;s++){let n=d.getUint16(p);p+=2;for(let i=0;i<n;i++){T[s].push(Array.from({length:6},(_,j)=>d.getUint16(p+j*2)));p+=12}}if(p!==offsets[3]||T[barkSlot].length||T[leafSlot].length||(!city&&T[vineSlot].length))throw Error('reserved portal slot unavailable '+stem);const originalVertices=V.length,originalSlots=Object.fromEntries([barkSlot,leafSlot,vineSlot,blackSlot].map(s=>[s,T[s].length]));
let vw=offsets[3],walls=Array.from({length:d.getUint16(vw)},(_,i)=>[d.getUint16(vw+2+3*i),d.getUint8(vw+4+3*i)]),gates=[];for(let i=0;i<walls.length;i++){if((walls[i][1]&15)!==5)continue;let A=V[walls[(i+walls.length-1)%walls.length][0]].map(x=>x/256),B=V[walls[i][0]].map(x=>x/256),m=A.map((x,j)=>(x+B[j])/2),L=Math.hypot(B[0]-A[0],B[1]-A[1]),u=[(B[0]-A[0])/L,(B[1]-A[1])/L];gates.push({m,u,n:[-u[1],u[0]]})}
if(city){
 // Reserved trails through the city forest, not native campaign CDOORs.
 let centers=[T[blackSlot][0][0],T[blackSlot][7][0]].map(i=>V[i].map(x=>x/256));
 gates=centers.map((p,i)=>({m:[p[0],p[1]+(i? -2.35:2.35),p[2]-3.2],u:[i?-1:1,0],n:[0,i?-1:1]}));
}
function cityGround(x,y){
 let best=-Infinity;
 for(let slot of [0,1,2,5,17,18,22])for(let t of T[slot]){
  let a=V[t[0]].map(q=>q/256),b=V[t[2]].map(q=>q/256),c=V[t[4]].map(q=>q/256);
  if(x<Math.min(a[0],b[0],c[0])-.001||x>Math.max(a[0],b[0],c[0])+.001||y<Math.min(a[1],b[1],c[1])-.001||y>Math.max(a[1],b[1],c[1])+.001)continue;
  let ux=b[0]-a[0],uy=b[1]-a[1],vx=c[0]-a[0],vy=c[1]-a[1],d=ux*vy-uy*vx;
  if(Math.abs(d)<1e-8)continue;let s=((x-a[0])*vy-(y-a[1])*vx)/d,t0=(ux*(y-a[1])-uy*(x-a[0]))/d;
  if(s>=-.001&&t0>=-.001&&s+t0<=1.001)best=Math.max(best,a[2]+s*(b[2]-a[2])+t0*(c[2]-a[2]));
 }return best;
}
let vm=new Map(V.map((x,i)=>[x.join(","),i])),uvm=new Map(U.map((x,i)=>[x.join(","),i]));function idx(ar,map,val){let x=val.map(x=>Math.round(x*256)),k=x.join(",");if(map.has(k))return map.get(k);let i=ar.length;ar.push(x);map.set(k,i);return i}
T[blackSlot]=[];let geom=0,gateno=0;for(let {m,u,n} of gates){
 const rock=grotto&&m[1]>0,seed=exact?0:(stem.split('').reduce((a,c)=>a*31+c.charCodeAt(0),7)%199+gateno++*41);
 let I=rock?[[-6.11,-.30],[6.11,-.30],[6.35,4.1],[6.51,7.5],[4.55,10.62],[.0,12.12],[-4.48,10.65],[-6.48,7.55],[-6.28,4.15]]:[[-5.72,-.30],[5.72,-.30],[5.56,3.62],[5.25,5.46],[3.72,7.44],[.20,8.48],[-3.62,7.44],[-5.20,5.42],[-5.56,3.57]];
 let O=[[-8.45,-.30],[8.45,-.30],[8.55,3.95],[8.45,7.70],[5.33,10.95],[.28,11.55],[-5.35,10.91],[-8.25,7.75],[-8.5,3.82]];
 function P(x,z,dep){if(!exact&&!rock){x=x*(.985+.027*Math.sin(seed*.41))+.32*Math.sin(seed*.17+z*.31)*Math.max(0,Math.min(z/3,1));if(z>0)z*=.985+.027*Math.cos(seed*.31)}return [m[0]+u[0]*x+n[0]*dep,m[1]+u[1]*x+n[1]*dep,m[2]+z]}
 let A=I.map(([x,z],i)=>P(x,z,[.08,.08,-.20,-.20,-.22,-.30,-.23,-.20,-.18][i]));
 let B=I.map(([x,z],i)=>P(x*(rock?1:.92),z<0?z:z*(rock?1:.94),-2.42));
 let M=I.map(([x,z],i)=>P(x*.62+O[i][0]*.38,z*.62+O[i][1]*.38,[-.20,-.19,-.1,-.18,-.20,-.1,-.17,-.11,-.15][i]));
 let C=O.map(([x,z],i)=>P(x,z,[-.3,-.3,-.37,-.4,-.3,-.45,-.3,-.4,-.37][i]));
 let D=O.map(([x,z])=>P(x,z,-2.52));
 function tri(s,x,y,z){let t=[];for(let v of [x,y,z]){let uu=(v[0]-m[0])*u[0]+(v[1]-m[1])*u[1],vv=v[2]-m[2];t.push(idx(V,vm,v),idx(U,uvm,[uu/6.1,vv/5.6]));}if(new Set([t[0],t[2],t[4]]).size===3){T[s].push(t);geom++}}
 function quad(s,a,b,c,d,reverse=false){if(reverse){tri(s,a,c,b);tri(s,a,d,c)}else{tri(s,a,b,c);tri(s,a,c,d)}}
 if(rock){
 // Preserve the existing sculpted rock jambs and crown. Only darken the deep,
 // closed interior behind them, filling the previous sky slit at the rock roof.
 for(let i=1;i<I.length;i++){let j=(i+1)%I.length;quad(blackSlot,A[i],B[i],B[j],A[j],false)}
 for(let i=0;i<I.length;i++){let j=(i+1)%I.length;tri(blackSlot,P(0,5.2,-2.42),B[j],B[i])}
 quad(blackSlot,A[0],B[0],B[1],A[1],false);continue;
 }
 // Front lip is organic bevel, continuous sides and crown from actual rooted bank.
 // Skip lower opening's edge, not a crossbar at floor. Inner tunnel returns and outer hull seal the silhouette.
 for(let i=1;i<I.length;i++){let j=(i+1)%I.length;
   quad(leafSlot,A[i],A[j],M[j],M[i],false);
   quad(leafSlot,M[i],M[j],C[j],C[i],false);
   quad(blackSlot,A[i],B[i],B[j],A[j],false);
   quad(leafSlot,C[i],C[j],D[j],D[i],false);
   quad(leafSlot,B[i],D[i],D[j],B[j],false);
 }

 // Matte inner tunnel is a closed, continuous shadow volume. The rear face
 // fits slightly behind the real branches; the returns cover side/top gaps
 // and a dark threshold bridges the actual physical trail edge, not a dirt ribbon.
 for(let i=0;i<I.length;i++){let j=(i+1)%I.length;tri(blackSlot,P(0,3.75,-2.42),B[j],B[i]);}
 quad(blackSlot,A[0],B[0],B[1],A[1],false);
 // Four separately twisted rooted living trunks. Each has a faceted tube, taper,
 // branch bends, longitudinal bark grain and clear individual foreground silhouette.
 function tube(K,branchSeed,slot=barkSlot){
   let seed=branchSeed+(exact?0:gateno*17+stem.charCodeAt(stem.length-1));
   if(city&&slot===barkSlot){K=K.map(q=>q.slice());for(let i=0;i<K.length;i++){let [x,z,dep]=K[i];if(z<.05){let p=P(x,z,dep),g=cityGround(p[0],p[1]);if(Number.isFinite(g))K[i][1]=Math.min(z,g-m[2]-.28);}}}
   const nside=exact?8:dense?6:7;let rings=[],uvs=[],dist=0;
   for(let i=0;i<K.length;i++){
      let [x,z,dep,r,rd]=K[i],a=K[Math.max(0,i-1)],b=K[Math.min(K.length-1,i+1)];
      let dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz)||1,tx=dz/len,tz=-dx/len;
      if(i)dist+=Math.hypot(x-K[i-1][0],z-K[i-1][1],dep-K[i-1][2]);
      let ring=[],uv=[];
      for(let j=0;j<nside;j++){let t=j*Math.PI*2/nside+.15*Math.sin(seed+i*.82),w=1+.13*Math.sin(seed+j*1.9+i*.45);
          let xx=x+tx*r*Math.cos(t)*w,zz=z+tz*r*Math.cos(t)*w,dd=dep+rd*Math.sin(t)*w;
          ring.push(P(xx,zz,dd));uv.push([j/nside*1.6,dist/5.5]);
      }rings.push(ring);uvs.push(uv)
   }
   function nativeTri(vv,uu,center){
      let t=[];let ab=vv[1].map((x,j)=>x-vv[0][j]),ac=vv[2].map((x,j)=>x-vv[0][j]),nrm=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]];
      let mid=vv[0].map((x,j)=>(x+vv[1][j]+vv[2][j])/3-center[j]);
      if(nrm.reduce((q,x,j)=>q+x*mid[j],0)<0){vv=[vv[0],vv[2],vv[1]];uu=[uu[0],uu[2],uu[1]]}
      for(let j=0;j<3;j++)t.push(idx(V,vm,vv[j]),idx(U,uvm,uu[j]));if(new Set([t[0],t[2],t[4]]).size===3){T[slot].push(t);geom++}
   }
   for(let i=0;i<rings.length-1;i++)for(let j=0;j<nside;j++){
      let h=(j+1)%nside,a=rings[i][j],b=rings[i][h],c=rings[i+1][h],d=rings[i+1][j],center=P((K[i][0]+K[i+1][0])/2,(K[i][1]+K[i+1][1])/2,(K[i][2]+K[i+1][2])/2);
      let A=uvs[i][j],B=h===0?[1.6,uvs[i][h][1]]:uvs[i][h],C=h===0?[1.6,uvs[i+1][h][1]]:uvs[i+1][h],D=uvs[i+1][j];
      nativeTri([a,b,c],[A,B,C],center);nativeTri([a,c,d],[A,C,D],center)
   }
   for(let k of [0,K.length-1]){let [x,z,dep]=K[k],c=P(x,z,dep);for(let j=0;j<nside;j++){let h=(j+1)%nside;nativeTri([rings[k][j],rings[k][h],c],[[0,0],[1,0],[.5,1]],P(x,z+(k===0?.1:-.1),dep))}}
 }
 const left=[[-7.35,-.60,1.54,2.12,1.9],[-7.05,2.35,1.86,2.03,1.78],[-6.65,4.8,1.95,1.9,1.7],[-5.20,6.70,1.98,1.65,1.45],[-3.35,8.05,1.8,1.49,1.27],[-.50,9.08,1.3,1.14,1.05],[1.65,10.25,.53,.37,.43]];tube(left,151);
 const right=[[7.30,-.60,1.37,2.17,1.88],[6.78,2.84,1.65,1.94,1.7],[6.23,5.11,2.12,1.84,1.57],[4.85,7.10,2.18,1.56,1.37],[2.55,8.57,1.8,1.37,1.31],[-.35,9.55,1.18,.99,1.07],[-3.75,10.35,.45,.40,.42]];tube(right,263);
 tube([[-9.2,-.55,.7,1.63,1.42],[-8.85,2.6,.42,1.35,1.32],[-8.30,5.5,.18,1.08,1.06],[-8.63,8.2,-.32,.85,.91],[-7.33,10.8,-.65,.48,.56]],379);
 tube([[9.35,-.45,.4,1.63,1.41],[9.15,2.95,.30,1.51,1.25],[8.47,5.4,.28,1.16,1.16],[8.95,8.53,-.12,.82,.82],[7.8,11.2,-.6,.38,.47]],491);
 for(let sg of [-1,1]){
    tube([[sg*7.35,1.8,1.75,1.18,1.1],[sg*8.65,.80,2.85,1.02,.89],[sg*10.25,-.28,3.6,.22,.33]],570+sg);
    tube([[sg*7.35,1.74,1.4,.94,.83],[sg*6.45,.57,3.02,.71,.66],[sg*5.05,-.27,4.0,.17,.26]],620+sg);
 }

 // Distinct asymmetrical branches cross over and intertwine with the main trunks.
 // The visible forked limbs weave above the aperture, never through the opening.
 tube([[-7.67,3.26,3.02,.65,.50],[-7.1,5.31,3.14,.56,.50],[-5.61,6.95,3.57,.48,.40],[-3.5,8.32,3.29,.48,.45],[-.95,9.0,2.87,.36,.31],[1.11,10.05,2.42,.16,.17],[2.10,11.26,1.52,.07,.09]],703);
 tube([[7.51,4.52,3.1,.59,.52],[6.20,6.46,3.48,.50,.45],[4.08,7.74,3.60,.47,.38],[1.6,8.64,3.37,.42,.33],[-.70,9.46,3.24,.33,.29],[-2.79,10.56,2.30,.14,.14],[-4.15,10.96,1.2,.07,.07]],727);
 tube([[-5.61,6.95,3.57,.33,.30],[-5.15,8.11,3.98,.25,.23],[-5.73,9.26,3.00,.14,.12],[-5.37,10.58,2.22,.06,.07]],741);
 tube([[4.08,7.74,3.60,.29,.26],[4.86,9.11,3.83,.25,.20],[4.38,10.56,2.63,.12,.11],[5.26,11.57,1.51,.045,.055]],751);
 tube([[-9.1,2.6,1.30,.42,.34],[-10.35,4.23,2.38,.34,.29],[-9.92,6.19,2.62,.22,.19],[-11.04,7.45,1.72,.08,.08]],767);
 tube([[9.0,3.55,1.38,.39,.32],[10.28,5.21,2.45,.28,.27],[9.78,6.76,2.46,.16,.14],[10.86,8.33,1.55,.06,.07]],781);
 function vineWrap(K,phase,turns,seed){
   let L=[],total=exact?25:dense?17:22;if(!exact){phase+=seed*.017+gateno*.31;turns*=.90+.16*Math.sin(seed*.31+gateno)}
   for(let i=0;i<=total;i++){
      let pos=.26+(K.length-1.65)*i/total,j=Math.min(K.length-2,Math.floor(pos)),f=pos-j;
      let a=K[j],b=K[j+1],c=a.map((v,k)=>v*(1-f)+b[k]*f),dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz)||1;
      let ang=phase+turns*Math.PI*2*i/total,rr=c[3]*(1.065+.05*Math.sin(i*.8+seed)),rd=c[4]*(1.07+.04*Math.cos(i*.92+seed));
      let x=c[0]+dz/len*rr*Math.cos(ang),z=c[1]-dx/len*rr*Math.cos(ang),dep=c[2]+rd*Math.sin(ang),th=.105+.038*Math.sin(i*.37+seed);
      L.push([x,z,dep,th,th]); 
   }tube(L,seed,vineSlot);return L;
 }
 let vineL=vineWrap(left,.6,1.7,819),vineR=vineWrap(right,2.2,1.35,833);
 // Hanging lianas attached to upper boughs and falling along their sides.
 tube([[-5.1,10.7,2.36,.16,.16],[-5.62,9.23,3.41,.14,.14],[-5.98,8.38,3.72,.12,.12],[-6.56,7.4,3.68,.105,.11],[-6.84,6.28,3.61,.08,.08],[-6.47,5.44,3.65,.045,.055]],859,vineSlot);
 tube([[4.68,11.11,2.2,.15,.15],[5.4,10.06,2.88,.13,.13],[5.92,8.70,3.08,.13,.12],[6.21,7.48,3.59,.09,.10],[6.86,6.49,3.46,.06,.07]],871,vineSlot);
 function shrub(x,z,dep,rx,rz,ry,seed){
   const A=[],B=[],C=[],N=7;
   for(let j=0;j<N;j++){let t=j*Math.PI*2/N+seed*.41,w=1+.14*Math.sin(seed+j*1.56);A.push(P(x+rx*.66*Math.cos(t)*w,z-rz*.56,dep+ry*.66*Math.sin(t)*w));B.push(P(x+rx*Math.cos(t)*w,z+.04*Math.sin(j*2.4),dep+ry*Math.sin(t)*w));C.push(P(x+.12+rx*.62*Math.cos(t+.1)*w,z+rz*.70,dep+ry*.54*Math.sin(t+.1)*w))}
   for(let i=0;i<N;i++){let j=(i+1)%N;quad(leafSlot,A[i],A[j],B[j],B[i],false);quad(leafSlot,B[i],B[j],C[j],C[i],false);tri(leafSlot,C[i],C[j],P(x+.15,z+rz,dep+.03));tri(leafSlot,A[j],A[i],P(x,z-rz*.70,dep))}
 }
 for(let sg of [-1,1]){
   shrub(sg*8.5,1.84,2.65,2.3,1.8,1.8,5+sg);shrub(sg*6.9,1.13,3.05,1.45,1.25,1.24,11+sg);
   shrub(sg*7.75,5.45,.64,1.88,1.69,1.36,17+sg);shrub(sg*5.85,8.78,1.07,2.35,1.44,1.88,23+sg)
 }
 for(let list of [vineL,vineR])for(let i of (exact?[4,10,17,22]:(dense?[.23,.62,.88]:[.16,.40,.68,.88]).map(f=>Math.floor((list.length-1)*f)))){
   let [x,z,dep]=list[i];shrub(x+(i%2?.19:-.18),z+.15,dep+.05,.30,.29,.21,917+i);
 }
 shrub(-2.8,10.08,1.25,2.62,1.59,1.71,38);shrub(2.0,10.82,.86,2.78,1.65,1.99,41);
 // Recessed wall covers aperture behind frame, so no exterior sky can be seen.
}
let parts={};function pack(arr,count=true){let b=new Uint8Array((count?2:0)+2*arr.flat().length),v=new DataView(b.buffer);let k=0;if(count){v.setUint16(0,arr.length);k=2}for(let x of arr.flat()){v.setUint16(k,x&65535);k+=2}return b}
parts[0]=pack(V);parts[1]=pack(U);let tt=T.map(t=>pack(t)),tn=tt.reduce((x,y)=>x+y.length,0);parts[2]=new Uint8Array(tn);p=0;for(let b of tt){parts[2].set(b,p);p+=b.length}
parts[3]=a.slice(offsets[3],offsets[4]);parts[4]=a.slice(offsets[4],offsets[6]);for(let [slot,name] of [[barkSlot,"ELRBARK"],[leafSlot,"ELRLEAF2"],[vineSlot,"ELRVINE"]]){if(city&&slot===vineSlot)continue;parts[4][slot]=34;for(let i=0;i<8;i++)parts[4][32+slot*8+i]=i<name.length?name.charCodeAt(i):0;}
for(let i of [6,7,8,9]){let j=i+1;while(j<11&&!offsets[j])j++;parts[i]=a.slice(offsets[i],j<11?offsets[j]:a.length)}
let N=96+Object.values(parts).reduce((x,y)=>x+y.length,0),b=new Uint8Array(N);b.set(a.slice(0,96));let h=new DataView(b.buffer);p=96;for(let i of [0,1,2,3,4,6,7,8,9]){h.setUint32(40+4*i,p);b.set(parts[i],p);p+=parts[i].length}return {b,geom,verts:V.length,tri:T.reduce((x,y)=>x+y.length,0),gates:gates.length,originalVertices,originalSlots,frameSlots:[barkSlot,leafSlot,vineSlot],blackFaces:T[blackSlot].length}
}
let [input,output,stem='JUNGLE00']=process.argv.slice(2);if(!input||!output||input===output)throw Error("input and separate output required");let {b,geom,verts,tri,gates,originalVertices,originalSlots,frameSlots,blackFaces}=appendFrame(Uint8Array.from(readFileSync(input)),stem);writeFileSync(output,b);console.log({stem,geom,verts,tri,gates,originalVertices,originalSlots,frameSlots,blackFaces});
