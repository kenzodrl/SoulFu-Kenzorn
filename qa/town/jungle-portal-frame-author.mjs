// Native SRF authoring utility. No runtime or campaign changes.
import {readFileSync,writeFileSync} from 'node:fs';
function appendFrame(a,city=false){
const d=new DataView(a.buffer);const offsets=Array.from({length:14},(_,i)=>d.getUint32(40+4*i));let p=offsets[0]+2;const V=Array.from({length:d.getUint16(offsets[0])},(_,i)=>[d.getInt16(p+6*i),d.getInt16(p+6*i+2),d.getInt16(p+6*i+4)]);p=offsets[1]+2;const U=Array.from({length:d.getUint16(offsets[1])},(_,i)=>[d.getInt16(p+4*i),d.getInt16(p+4*i+2)]);p=offsets[2];const T=Array.from({length:32},()=>[]);for(let s=0;s<32;s++){let n=d.getUint16(p);p+=2;for(let i=0;i<n;i++){T[s].push(Array.from({length:6},(_,j)=>d.getUint16(p+j*2)));p+=12}}if(p!==offsets[3]||T[24].length||T[23].length)throw Error("slot unavailable");
let vw=offsets[3],walls=Array.from({length:d.getUint16(vw)},(_,i)=>[d.getUint16(vw+2+3*i),d.getUint8(vw+4+3*i)]),gates=[];for(let i=0;i<walls.length;i++){if((walls[i][1]&15)!==5)continue;let A=V[walls[(i+walls.length-1)%walls.length][0]].map(x=>x/256),B=V[walls[i][0]].map(x=>x/256),m=A.map((x,j)=>(x+B[j])/2),L=Math.hypot(B[0]-A[0],B[1]-A[1]),u=[(B[0]-A[0])/L,(B[1]-A[1])/L];gates.push({m,u,n:[-u[1],u[0]]})}
let vm=new Map(V.map((x,i)=>[x.join(","),i])),uvm=new Map(U.map((x,i)=>[x.join(","),i]));function idx(ar,map,val){let x=val.map(x=>Math.round(x*256)),k=x.join(",");if(map.has(k))return map.get(k);let i=ar.length;ar.push(x);map.set(k,i);return i}
T[25]=[];let geom=0;for(let {m,u,n} of gates){
 let I=[[-5.72,-.30],[5.72,-.30],[5.56,3.62],[5.25,5.46],[3.72,7.44],[.20,8.48],[-3.62,7.44],[-5.20,5.42],[-5.56,3.57]];
 let O=[[-8.45,-.30],[8.45,-.30],[8.55,3.95],[8.45,7.70],[5.33,10.95],[.28,11.55],[-5.35,10.91],[-8.25,7.75],[-8.5,3.82]];
 function P(x,z,dep){return [m[0]+u[0]*x+n[0]*dep,m[1]+u[1]*x+n[1]*dep,m[2]+z]}
 let A=I.map(([x,z],i)=>P(x,z,[.08,.08,-.20,-.20,-.22,-.30,-.23,-.20,-.18][i]));
 let B=I.map(([x,z],i)=>P(x*.92,z<0?z:z*.94,-2.42));
 let M=I.map(([x,z],i)=>P(x*.62+O[i][0]*.38,z*.62+O[i][1]*.38,[-.20,-.19,-.1,-.18,-.20,-.1,-.17,-.11,-.15][i]));
 let C=O.map(([x,z],i)=>P(x,z,[-.3,-.3,-.37,-.4,-.3,-.45,-.3,-.4,-.37][i]));
 let D=O.map(([x,z])=>P(x,z,-2.52));
 function tri(s,x,y,z){let t=[];for(let v of [x,y,z]){let uu=(v[0]-m[0])*u[0]+(v[1]-m[1])*u[1],vv=v[2]-m[2];t.push(idx(V,vm,v),idx(U,uvm,[uu/6.1,vv/5.6]));}if(new Set([t[0],t[2],t[4]]).size===3){T[s].push(t);geom++}}
 function quad(s,a,b,c,d,reverse=false){if(reverse){tri(s,a,c,b);tri(s,a,d,c)}else{tri(s,a,b,c);tri(s,a,c,d)}}
 // Front lip is organic bevel, continuous sides and crown from actual rooted bank.
 // Skip lower opening's edge, not a crossbar at floor. Inner tunnel returns and outer hull seal the silhouette.
 for(let i=1;i<I.length;i++){let j=(i+1)%I.length;
   quad(23,A[i],A[j],M[j],M[i],false);
   quad(23,M[i],M[j],C[j],C[i],false);
   quad(25,A[i],B[i],B[j],A[j],false);
   quad(23,C[i],C[j],D[j],D[i],false);
   quad(23,B[i],D[i],D[j],B[j],false);
 }

 // Matte inner tunnel is a closed, continuous shadow volume. The rear face
 // fits slightly behind the real branches; the returns cover side/top gaps
 // and a dark threshold bridges the actual physical trail edge, not a dirt ribbon.
 for(let i=0;i<I.length;i++){let j=(i+1)%I.length;tri(25,P(0,3.75,-2.42),B[j],B[i]);}
 quad(25,A[0],B[0],B[1],A[1],false);
 // Four separately twisted rooted living trunks. Each has a faceted tube, taper,
 // branch bends, longitudinal bark grain and clear individual foreground silhouette.
 function tube(K,seed){
   const nside=8;let rings=[],uvs=[],dist=0;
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
      for(let j=0;j<3;j++)t.push(idx(V,vm,vv[j]),idx(U,uvm,uu[j]));if(new Set([t[0],t[2],t[4]]).size===3){T[24].push(t);geom++}
   }
   for(let i=0;i<rings.length-1;i++)for(let j=0;j<nside;j++){
      let h=(j+1)%nside,a=rings[i][j],b=rings[i][h],c=rings[i+1][h],d=rings[i+1][j],center=P((K[i][0]+K[i+1][0])/2,(K[i][1]+K[i+1][1])/2,(K[i][2]+K[i+1][2])/2);
      let A=uvs[i][j],B=h===0?[1.6,uvs[i][h][1]]:uvs[i][h],C=h===0?[1.6,uvs[i+1][h][1]]:uvs[i+1][h],D=uvs[i+1][j];
      nativeTri([a,b,c],[A,B,C],center);nativeTri([a,c,d],[A,C,D],center)
   }
   for(let k of [0,K.length-1]){let [x,z,dep]=K[k],c=P(x,z,dep);for(let j=0;j<nside;j++){let h=(j+1)%nside;nativeTri([rings[k][j],rings[k][h],c],[[0,0],[1,0],[.5,1]],P(x,z+(k===0?.1:-.1),dep))}}
 }
 tube([[-7.35,-.60,1.54,2.12,1.9],[-7.05,2.35,1.86,2.03,1.78],[-6.65,4.8,1.95,1.9,1.7],[-5.20,6.70,1.98,1.65,1.45],[-3.35,8.05,1.8,1.49,1.27],[-.50,9.08,1.3,1.14,1.05],[1.65,10.25,.53,.37,.43]],151);
 tube([[7.30,-.60,1.37,2.17,1.88],[6.78,2.84,1.65,1.94,1.7],[6.23,5.11,2.12,1.84,1.57],[4.85,7.10,2.18,1.56,1.37],[2.55,8.57,1.8,1.37,1.31],[-.35,9.55,1.18,.99,1.07],[-3.75,10.35,.45,.40,.42]],263);
 tube([[-9.2,-.55,.7,1.63,1.42],[-8.85,2.6,.42,1.35,1.32],[-8.30,5.5,.18,1.08,1.06],[-8.63,8.2,-.32,.85,.91],[-7.33,10.8,-.65,.48,.56]],379);
 tube([[9.35,-.45,.4,1.63,1.41],[9.15,2.95,.30,1.51,1.25],[8.47,5.4,.28,1.16,1.16],[8.95,8.53,-.12,.82,.82],[7.8,11.2,-.6,.38,.47]],491);
 for(let sg of [-1,1]){
    tube([[sg*7.35,1.8,1.75,1.18,1.1],[sg*8.65,.80,2.85,1.02,.89],[sg*10.25,-.28,3.6,.22,.33]],570+sg);
    tube([[sg*7.35,1.74,1.4,.94,.83],[sg*6.45,.57,3.02,.71,.66],[sg*5.05,-.27,4.0,.17,.26]],620+sg);
 }
 function shrub(x,z,dep,rx,rz,ry,seed){
   const A=[],B=[],C=[],N=7;
   for(let j=0;j<N;j++){let t=j*Math.PI*2/N+seed*.41,w=1+.14*Math.sin(seed+j*1.56);A.push(P(x+rx*.66*Math.cos(t)*w,z-rz*.56,dep+ry*.66*Math.sin(t)*w));B.push(P(x+rx*Math.cos(t)*w,z+.04*Math.sin(j*2.4),dep+ry*Math.sin(t)*w));C.push(P(x+.12+rx*.62*Math.cos(t+.1)*w,z+rz*.70,dep+ry*.54*Math.sin(t+.1)*w))}
   for(let i=0;i<N;i++){let j=(i+1)%N;quad(23,A[i],A[j],B[j],B[i],false);quad(23,B[i],B[j],C[j],C[i],false);tri(23,C[i],C[j],P(x+.15,z+rz,dep+.03));tri(23,A[j],A[i],P(x,z-rz*.70,dep))}
 }
 for(let sg of [-1,1]){
   shrub(sg*8.5,1.84,2.65,2.3,1.8,1.8,5+sg);shrub(sg*6.9,1.13,3.05,1.45,1.25,1.24,11+sg);
   shrub(sg*7.75,5.45,.64,1.88,1.69,1.36,17+sg);shrub(sg*5.85,8.78,1.07,2.35,1.44,1.88,23+sg)
 }
 shrub(-2.8,10.08,1.25,2.62,1.59,1.71,38);shrub(2.0,10.82,.86,2.78,1.65,1.99,41);
 // Recessed wall covers aperture behind frame, so no exterior sky can be seen.
}
let parts={};function pack(arr,count=true){let b=new Uint8Array((count?2:0)+2*arr.flat().length),v=new DataView(b.buffer);let k=0;if(count){v.setUint16(0,arr.length);k=2}for(let x of arr.flat()){v.setUint16(k,x&65535);k+=2}return b}
parts[0]=pack(V);parts[1]=pack(U);let tt=T.map(t=>pack(t)),tn=tt.reduce((x,y)=>x+y.length,0);parts[2]=new Uint8Array(tn);p=0;for(let b of tt){parts[2].set(b,p);p+=b.length}
parts[3]=a.slice(offsets[3],offsets[4]);parts[4]=a.slice(offsets[4],offsets[6]);for(let [slot,name] of [[24,"ELRBARK"],[23,"ELRLEAF2"]]){parts[4][slot]=34;for(let i=0;i<8;i++)parts[4][32+slot*8+i]=i<name.length?name.charCodeAt(i):0;}
for(let i of [6,7,8,9]){let j=i+1;while(j<11&&!offsets[j])j++;parts[i]=a.slice(offsets[i],j<11?offsets[j]:a.length)}
let N=96+Object.values(parts).reduce((x,y)=>x+y.length,0),b=new Uint8Array(N);b.set(a.slice(0,96));let h=new DataView(b.buffer);p=96;for(let i of [0,1,2,3,4,6,7,8,9]){h.setUint32(40+4*i,p);b.set(parts[i],p);p+=parts[i].length}return {b,geom,verts:V.length,tri:T.reduce((x,y)=>x+y.length,0),gates:gates.length}
}
let [input,output]=process.argv.slice(2);if(!input||!output||input===output)throw Error("input and separate output required");let {b,geom,verts,tri,gates}=appendFrame(Uint8Array.from(readFileSync(input)));writeFileSync(output,b);console.log({geom,verts,tri,gates});
