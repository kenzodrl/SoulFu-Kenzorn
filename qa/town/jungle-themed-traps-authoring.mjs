/* Native forest trap art: original CRATE skeleton for state models; authored palette, native texture, no external images. */
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
function authorForestTraps(crateBytes){
 const palette=[[22,26,14],[46,37,21],[77,50,24],[110,65,32],[144,93,49],[181,133,69],[98,82,36],[40,65,27],[65,91,38],[96,124,51],[143,157,70],[189,178,104],[46,47,32],[69,90,51],[100,118,66],[144,151,85],[97,56,36],[137,70,41],[178,86,50],[208,117,58],[236,161,76],[225,201,119],[122,45,40],[171,56,46],[211,86,53],[245,157,75],[113,146,91],[156,177,106],[185,200,134],[126,148,118],[80,108,74],[234,224,160]];
 const u16=(arr,v)=>{arr.push((v>>8)&255,v&255)}, h16=u16; const d=new DataView(crateBytes.buffer,crateBytes.byteOffset,crateBytes.byteLength);
 let i=12;const nv=d.getUint16(i),nu=d.getUint16(i+2),nj=d.getUint16(i+4),nb=d.getUint16(i+6);
 i+=8+nv*9+nu*4;
 for(let l=0;l<4;l++){const mode=crateBytes[i++];if(mode){const n=d.getUint16(i+2);i+=4+n*12}}
 const rigEnd=i+nj+nb*5, rig=crateBytes.slice(i,rigEnd),frames=crateBytes.slice(rigEnd);
 const scale=d.getUint16(0),unit=scale/20000;
 const add=(a,b)=>a.map((x,j)=>x+b[j]),sub=(a,b)=>a.map((x,j)=>x-b[j]),mul=(a,s)=>a.map(x=>x*s),normal=a=>mul(a,1/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 class Mesh{
  constructor(){this.p=[];this.vm=new Map;this.uv=[];this.um=new Map;this.t=[]}
  vertex(p){let q=p.map(x=>Math.round(x/unit));if(q.some(x=>Math.abs(x)>32767))throw Error("coordinate");let k=q.join(',');if(!this.vm.has(k)){this.vm.set(k,this.p.length);this.p.push(q)}return this.vm.get(k)}
  uvpoint(color,corner){let q=[8*color+4+(corner===1?1:corner===2?-1:0),corner===0?88:corner===1?120:152];let k=q.join(',');if(!this.um.has(k)){this.um.set(k,this.uv.length);this.uv.push(q)}return this.um.get(k)}
  tri(a,b,c,col){let v=[this.vertex(a),this.vertex(b),this.vertex(c)];if(new Set(v).size<3)return;this.t.push(v.map((q,k)=>[q,this.uvpoint(col,k)]))}
  quad(a,b,c,d,col,col2=col){this.tri(a,b,c,col);this.tri(a,c,d,col2)}
  box(x,y,z,X,Y,Z,colors){const k=[x-X/2,y-Y/2,z],s=[[k[0],k[1],z],[k[0]+X,k[1],z],[k[0]+X,k[1]+Y,z],[k[0],k[1]+Y,z],[k[0],k[1],z+Z],[k[0]+X,k[1],z+Z],[k[0]+X,k[1]+Y,z+Z],[k[0],k[1]+Y,z+Z]];let q=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]];q.forEach((a,i)=>this.quad(...a.map(j=>s[j]),Array.isArray(colors)?colors[i]:colors))}
  ring(z,r,n,phase=0,center=[0,0]){return Array.from({length:n},(_,i)=>[center[0]+Math.cos(i*2*Math.PI/n+phase)*r,center[1]+Math.sin(i*2*Math.PI/n+phase)*r,z])}
  lathe(profile,n,color,phase=0,center=[0,0]){let rings=profile.map(([z,r])=>this.ring(z,r,n,phase,center));for(let j=0;j<rings.length-1;j++)for(let k=0;k<n;k++){let t=(k+1)%n,c=typeof color==="function"?color(j,k):color;let cols=Array.isArray(c)?c:[c,c];this.quad(rings[j][k],rings[j][t],rings[j+1][t],rings[j+1][k],cols[0],cols[1])}return rings}
  disk(z,r,n,color,up=true,phase=0,center=[0,0]){let p=this.ring(z,r,n,phase,center),c=[center[0],center[1],z];for(let i=0;i<n;i++){let j=(i+1)%n;this.tri(c,p[up?i:j],p[up?j:i],color)}}
  rod(a,b,ra,rb,c,n=6){let axis=normal(sub(b,a)),t=normal(cross(axis,Math.abs(axis[2])>.80?[0,1,0]:[0,0,1])),u=cross(axis,t);const ring=(p,r)=>Array.from({length:n},(_,k)=>add(p,add(mul(t,r*Math.cos(k*Math.PI*2/n)),mul(u,r*Math.sin(k*Math.PI*2/n)))));let A=ring(a,ra),B=ring(b,rb);for(let j=0;j<n;j++){let k=(j+1)%n;let color=Array.isArray(c)?c[j%c.length]:c;this.quad(A[j],A[k],B[k],B[j],color);this.tri(a,A[k],A[j],color);this.tri(b,B[j],B[k],color)}}
  tube(points,r,c,n=6){
   const rings=points.map((p,k)=>{const tangent=normal(sub(points[Math.min(points.length-1,k+1)],points[Math.max(0,k-1)]));let t=normal(cross(tangent,Math.abs(tangent[2])>.80?[0,1,0]:[0,0,1])),u=cross(tangent,t);return Array.from({length:n},(_,j)=>add(p,add(mul(t,r*Math.cos(j*Math.PI*2/n)),mul(u,r*Math.sin(j*Math.PI*2/n)))))});
   const color=j=>Array.isArray(c)?c[j%c.length]:c;
   for(let k=0;k<rings.length-1;k++)for(let j=0;j<n;j++){let v=(j+1)%n;this.quad(rings[k][j],rings[k][v],rings[k+1][v],rings[k+1][j],color(j))}
   for(let j=0;j<n;j++){let v=(j+1)%n;this.tri(points[0],rings[0][v],rings[0][j],color(j));this.tri(points.at(-1),rings.at(-1)[j],rings.at(-1)[v],color(j))}
  }
  encode(){const out=Array.from(crateBytes.slice(0,12));u16(out,this.p.length);u16(out,this.uv.length);u16(out,nj);u16(out,nb);
   for(let p of this.p){p.forEach(v=>h16(out,v));out.push(0,0,127)}
   for(let uv of this.uv)uv.forEach(v=>h16(out,v));
   out.push(1,16,255);u16(out,this.t.length);for(let t of this.t)for(let [v,u] of t){u16(out,v);u16(out,u)}
   out.push(0,0,0,...rig,...frames);return Uint8Array.from(out)}
 }

 const models={};
 const leaf=(m,a,b,w,col,accent)=>{let axis=normal(sub(b,a)),side=normal(cross(axis,Math.abs(axis[2])>.9?[0,1,0]:[0,0,1]));let mid=add(mul(add(a,b),.5),[0,0,.13]),l=add(mid,mul(side,w)),r=add(mid,mul(side,-w));let crest=add(mid,[0,0,.16]);m.tri(a,l,crest,col);m.tri(l,b,crest,col);m.tri(a,crest,r,accent);m.tri(r,crest,b,accent);m.tri(a,r,b,7);m.tri(a,b,l,7)};
 const polar=(a,r,z)=>[Math.cos(a)*r,Math.sin(a)*r,z];
 const rootColors=[2,3,4,3,2,4],greens=[7,8,9,8,7,9];
 // Visible wooden root knot, low and clear in idle, rising crooked curved roots at alert,
 // and open cage shape at activation. Never put solid geometry across center at player head.
 for(let state=0;state<3;state++){
  const m=new Mesh(),n=5,phase=.18;
  // Dark gnarled root hub and distinct pale bud on one side.
  m.lathe([[.02,.32],[.14,.56],[.39,.40],[.55,.20]],7,(j,k)=>[2,3,4][k%3],.2);
  for(let k=0;k<n;k++){
   const a=phase+k*2*Math.PI/n;
   let pts=state===0?[polar(a+.30,.40,.30),polar(a+.33,.95,.22),polar(a+.13,1.55,.14),polar(a-.12,2.12,.09),polar(a+.10,2.42,.06)]:
   state===1?[polar(a+.30,.40,.35),polar(a+.27,1.02,.40),polar(a+.16,1.65,.37),polar(a-.16,2.08,.66),polar(a+.08,2.24,1.33)]:
   [polar(a+.30,.35,.33),polar(a+.38,1.12,.18),polar(a+.10,2.15,.44),polar(a-.16,2.28,1.82),polar(a+.11,1.65,2.62),polar(a+.25,1.28,2.48)];
   m.tube(pts,.145,rootColors,6);
   m.rod(pts.at(-2),pts.at(-1),.14,.055,state?[9,10,11,9]:rootColors,6);
   const side=polar(a+.65,1.55,.14);m.rod(pts[1],side,.11,.035,rootColors,5);
   leaf(m,side,polar(a+.80,1.86,.26),.22,9,8);
   // Root tendrils are connected, not floating disconnected props.
   m.tube([polar(a+.12,.65,.14),polar(a+.6,1.1,.09),polar(a+.91,1.7,.10)],.068,greens,5);
  }
  // Pale green thorn-like knot tips make the danger distinct from ordinary roots.
  m.lathe([[.43,.22],[.59,.23],[.78,.07]],5,(j,k)=>state?[10,11,9][k%3]:[8,9,7][k%3]);
  models["ELROOT"+state]=m.encode()
 }
 // The fungi are three asymmetrical broad cap mushrooms connected by a distinct
 // root-like mound, with painted gem-like spots and underside gills.
 function mushroom(m,cx,cy,z,h,r,angle,state){
  let center=[cx,cy],n=10;const base=.12,stemR=r*.23;
  m.lathe([[z,stemR*.73],[z+.14,stemR],[z+h*.75,stemR*.75],[z+h,stemR*.88]],n,(j,k)=>[21,15,11,14][k%4],angle,center);
  let capH=state===1?.62:state===2?.48:.42,rr=r*(state===1?1.13:state===2?1.03:1);
  let cap=[[z+h-.06,stemR*.75],[z+h+.04,rr*.82],[z+h+.16,rr],[z+h+capH*.66,rr*.84],[z+h+capH,rr*.38],[z+h+capH+.04,.04]];
  m.lathe(cap,n,(j,k)=>j===0?[12,13,14,14][k%4]:j===1?[16,17,18][k%3]:state===2?[13,26,14,27][k%4]:[17,18,19,18,20][k%5],angle,center);
  // Yellow-green irregular cap spots sit on the cap facets (raised low-poly dots).
  for(let k=0;k<5;k++){
   const a=angle+(k*2+.35)*2*Math.PI/n;
   const x=cx+rr*.66*Math.cos(a),y=cy+rr*.66*Math.sin(a),zz=z+h+capH*.79;
   m.lathe([[zz-.012,.10],[zz+.03,.12],[zz+.065,.07]],5,state?[27,28,31][k%3]:[21,20,11][k%3],a,[x,y]);
   if(state===2){
    // Visible separate opened spore pores (cloud proposed later, not baked into model).
    m.lathe([[z+h+.12,rr*.14],[z+h+.24,rr*.10],[z+h+.30,rr*.065]],5,27,a,[cx+rr*.94*Math.cos(a),cy+rr*.94*Math.sin(a)]);
   }
  }
 }
 for(let state=0;state<3;state++){
  const m=new Mesh();
  m.lathe([[.02,.52],[.10,1.28],[.23,1.15],[.31,.82]],9,(j,k)=>[7,8,13,9,7][k%5],.31);
  mushroom(m,-.45,.1,.2,1.06,.63,.2,state);
  mushroom(m,.43,.15,.16,.76,.49,.45,state);
  mushroom(m,.12,-.65,.12,.6,.38,.1,state);
  for(let k=0;k<5;k++){let a=.6+k*2*Math.PI/5;leaf(m,polar(a,.65,.20),polar(a+.22,1.23,.16),.20,8,9);}
  models["ELSPORE"+state]=m.encode()
 }
 // Spiny flower: distinct hooked red central bud. Telegraph petals separate,
 // then fan outward into pointed leaves; no unsupported projectile geometry.
 for(let state=0;state<3;state++){
  const m=new Mesh(),n=6,angle=Math.PI/6;
  m.lathe([[.02,.38],[.09,.73],[.23,.58],[.37,.30]],8,(j,k)=>[7,8,6,9][k%4],.1);
  m.lathe([[.28,.18],[.57,.23],[.87,.20],[1.04,.25]],8,(j,k)=>greens[k%6],.12);
  for(let k=0;k<6;k++){
   let a=angle+k*2*Math.PI/n;
   // basal foliage stays low and angular with serrated spine.
   leaf(m,polar(a,.22,.22),polar(a+.18,1.34,.38),.36,8,9);
   const p=polar(a+.10,.8,.44);m.rod(p,polar(a+.10,1.12,.65),.075,.016,[7,10,9],5);
   let petalA=polar(a,.22,.74),petalB=state===0?polar(a,.44,1.61):state===1?polar(a,.92,1.56):polar(a,1.48,1.06);
   let mid=add(mul(add(petalA,petalB),.5),polar(a,.20,.10));
   const side=[-Math.sin(a),Math.cos(a),0];let left=add(mid,mul(side,.27)),right=add(mid,mul(side,-.27)),crest=add(mid,polar(a,.14,.14));
   m.tri(petalA,left,crest,22);m.tri(left,petalB,crest,23);m.tri(petalA,crest,right,23);m.tri(crest,petalB,right,24);m.tri(petalA,right,petalB,16);m.tri(petalA,petalB,left,16);
   m.rod(petalB,add(petalB,polar(a,state===0?.15:.30,state===0?.18:.12)),.065,.008,[25,21,17],5);
  }
  // Central pollen/cone is revealed as the petals spread.
  let top=state===0?1.57:state===1?1.42:1.16;
  m.lathe([[.78,.22],[.86,.34],[top-.16,.32],[top,.08]],9,(j,k)=>state?[20,21,25,19][k%4]:[22,23,24][k%3],.22);
  models["ELTHRN"+state]=m.encode()
 }
 function pcx(){
   let w=128,h=128,head=Array(128).fill(0);head[0]=10;head[1]=5;head[2]=1;head[3]=8;head[8]=127;head[10]=127;head[12]=128;head[14]=128;head[65]=1;head[66]=128;head[68]=1;
   const out=head;for(let y=0;y<h;y++)for(let k=0;k<32;k++)out.push(0xc4,k);
   out.push(12);for(let i=0;i<256;i++)out.push(...(palette[i]||[0,0,0]));return Uint8Array.from(out)
 }

 // Sprite atlas uses the engine's magenta transparent key, near-black outline,
 // ochre-brown spine and short pale pointed end; native velocity-facing strip.
 function thornSprite(){
  const w=32,h=64,H=Array(128).fill(0);H[0]=10;H[1]=5;H[2]=1;H[3]=8;H[8]=w-1;H[10]=h-1;H[12]=w;H[14]=h;H[65]=1;H[66]=w;H[68]=1;
  const out=H,P=[[254,2,254],[2,2,2],[86,51,22],[159,99,39],[222,166,75],[249,216,125]];
  // Original velocity-aligned convention: pointed upper end, slight curved
  // taper and dark painted edge. Transparent negative space kept all around.
  for(let y=0;y<h;y++){
   for(let x=0;x<w;x++){
    let v=0;
    if(y>=5&&y<=58){
     const t=(y-5)/53,center=16+3*Math.sin(t*3.14),width=.85+7.4*Math.sin(t*3.14159)*Math.pow(t,.30),edge=Math.abs(x-center);
     if(edge<width)v=edge>width-1.6?1:edge<width*.22?5:x<center?4:3;
     if(y>46&&v>1)v=2+((x+y)%3===0?1:0);
    }
    out.push(v);
   }
  }
  out.push(12);for(let i=0;i<256;i++)out.push(...(P[i]||[0,0,0]));return Uint8Array.from(out);
 }
 return {models,atlas:pcx(),thornSprite:thornSprite()}
}

const datadir=process.argv[2]||'datadir',out=process.argv[3]||'trap-output';
mkdirSync(out,{recursive:true});const a=authorForestTraps(readFileSync(join(datadir,'CRATE.DDD')));
for(const [name,bytes] of Object.entries(a.models))writeFileSync(join(out,name+'.DDD'),bytes);
writeFileSync(join(out,'ELTRAPCL.PCX'),a.atlas);writeFileSync(join(out,'=ELTHRN.PCX'),a.thornSprite);
