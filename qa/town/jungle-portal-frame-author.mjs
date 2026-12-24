// Native SRF authoring utility. No runtime or campaign changes.
import {readFileSync,writeFileSync} from 'node:fs';
function appendFrame(a,city=false){
const d=new DataView(a.buffer);const offsets=Array.from({length:14},(_,i)=>d.getUint32(40+4*i));let p=offsets[0]+2;const V=Array.from({length:d.getUint16(offsets[0])},(_,i)=>[d.getInt16(p+6*i),d.getInt16(p+6*i+2),d.getInt16(p+6*i+4)]);p=offsets[1]+2;const U=Array.from({length:d.getUint16(offsets[1])},(_,i)=>[d.getInt16(p+4*i),d.getInt16(p+4*i+2)]);p=offsets[2];const T=Array.from({length:32},()=>[]);for(let s=0;s<32;s++){let n=d.getUint16(p);p+=2;for(let i=0;i<n;i++){T[s].push(Array.from({length:6},(_,j)=>d.getUint16(p+j*2)));p+=12}}if(p!==offsets[3]||T[29].length)throw Error("slot unavailable");
let vw=offsets[3],walls=Array.from({length:d.getUint16(vw)},(_,i)=>[d.getUint16(vw+2+3*i),d.getUint8(vw+4+3*i)]),gates=[];for(let i=0;i<walls.length;i++){if((walls[i][1]&15)!==5)continue;let A=V[walls[(i+walls.length-1)%walls.length][0]].map(x=>x/256),B=V[walls[i][0]].map(x=>x/256),m=A.map((x,j)=>(x+B[j])/2),L=Math.hypot(B[0]-A[0],B[1]-A[1]),u=[(B[0]-A[0])/L,(B[1]-A[1])/L];gates.push({m,u,n:[-u[1],u[0]]})}
let vm=new Map(V.map((x,i)=>[x.join(","),i])),uvm=new Map(U.map((x,i)=>[x.join(","),i]));function idx(ar,map,val){let x=val.map(x=>Math.round(x*256)),k=x.join(",");if(map.has(k))return map.get(k);let i=ar.length;ar.push(x);map.set(k,i);return i}
let geom=0;for(let {m,u,n} of gates){
 let I=[[-4.52,-.25],[4.52,-.25],[4.38,3.62],[4.06,5.14],[2.75,6.19],[.20,6.76],[-2.68,6.28],[-4.02,5.17],[-4.41,3.57]];
 let O=[[-9.20,-.30],[9.20,-.30],[9.05,3.95],[8.62,7.80],[5.95,11.48],[.28,12.50],[-5.92,11.45],[-8.65,7.75],[-9.05,3.82]];
 function P(x,z,dep){return [m[0]+u[0]*x+n[0]*dep,m[1]+u[1]*x+n[1]*dep,m[2]+z]}
 let A=I.map(([x,z],i)=>P(x,z,[.42,.42,.6,.65,.44,.34,.61,.82,.63][i]));
 let B=I.map(([x,z],i)=>P(x*.92,z<0?z:z*.94,-2.42));
 let M=I.map(([x,z],i)=>P(x*.62+O[i][0]*.38,z*.62+O[i][1]*.38,[1.2,1.35,1.55,1.7,1.1,.91,1.44,1.62,1.4][i]));
 let C=O.map(([x,z],i)=>P(x,z,[1.15,1.03,.73,.57,.15,-.45,.35,.66,.79][i]));
 let D=O.map(([x,z])=>P(x,z,-2.52));
 function tri(s,x,y,z){let t=[];for(let v of [x,y,z]){let uu=(v[0]-m[0])*u[0]+(v[1]-m[1])*u[1],vv=v[2]-m[2];t.push(idx(V,vm,v),idx(U,uvm,[uu/6.1,vv/5.6]));}if(new Set([t[0],t[2],t[4]]).size===3){T[s].push(t);geom++}}
 function quad(s,a,b,c,d,reverse=false){if(reverse){tri(s,a,c,b);tri(s,a,d,c)}else{tri(s,a,b,c);tri(s,a,c,d)}}
 // Front lip is organic bevel, continuous sides and crown from actual rooted bank.
 // Skip lower opening's edge, not a crossbar at floor. Inner tunnel returns and outer hull seal the silhouette.
 for(let i=1;i<I.length;i++){let j=(i+1)%I.length;
   quad(29,A[i],A[j],M[j],M[i],false);
   quad(29,M[i],M[j],C[j],C[i],false);
   quad(29,A[i],B[i],B[j],A[j],false);
   quad(29,C[i],C[j],D[j],D[i],false);
   quad(29,B[i],D[i],D[j],B[j],false);
 }
 // Recessed wall covers aperture behind frame, so no exterior sky can be seen.
}
let parts={};function pack(arr,count=true){let b=new Uint8Array((count?2:0)+2*arr.flat().length),v=new DataView(b.buffer);let k=0;if(count){v.setUint16(0,arr.length);k=2}for(let x of arr.flat()){v.setUint16(k,x&65535);k+=2}return b}
parts[0]=pack(V);parts[1]=pack(U);let tt=T.map(t=>pack(t)),tn=tt.reduce((x,y)=>x+y.length,0);parts[2]=new Uint8Array(tn);p=0;for(let b of tt){parts[2].set(b,p);p+=b.length}
parts[3]=a.slice(offsets[3],offsets[4]);parts[4]=a.slice(offsets[4],offsets[6]);parts[4][29]=34;const name="ELRBARK";for(let i=0;i<8;i++)parts[4][32+29*8+i]=i<name.length?name.charCodeAt(i):0;
for(let i of [6,7,8,9]){let j=i+1;while(j<11&&!offsets[j])j++;parts[i]=a.slice(offsets[i],j<11?offsets[j]:a.length)}
let N=96+Object.values(parts).reduce((x,y)=>x+y.length,0),b=new Uint8Array(N);b.set(a.slice(0,96));let h=new DataView(b.buffer);p=96;for(let i of [0,1,2,3,4,6,7,8,9]){h.setUint32(40+4*i,p);b.set(parts[i],p);p+=parts[i].length}return {b,geom,verts:V.length,tri:T.reduce((x,y)=>x+y.length,0),gates:gates.length}
}
let [input,output]=process.argv.slice(2);if(!input||!output||input===output)throw Error("input and separate output required");let {b,geom,verts,tri,gates}=appendFrame(Uint8Array.from(readFileSync(input)));writeFileSync(output,b);console.log({geom,verts,tri,gates});
