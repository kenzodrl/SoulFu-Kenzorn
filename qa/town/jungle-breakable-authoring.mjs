/* Native low-poly jungle breakable concept geometry. No room/gameplay edits.
 * Generate independent DDDs from the native CRATE static skeleton/frames,
 * retaining the original animation layout. Palette is authored directly into
 * the indexed PCX; no external artwork. In-game preview uses explicit texture.
 */
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
function authorBreakables(crateBytes){
 const palette=[[22,17,11],[49,31,17],[87,54,27],[126,79,41],[164,112,63],[194,146,88],[109,62,29],[58,68,28],[89,108,42],[124,145,66],[188,155,92],[112,84,45],[25,21,16],[105,49,28],[167,78,45],[205,117,68],[132,61,35],[218,173,113],[46,90,73],[91,139,99],[56,61,45],[94,103,72],[126,135,103],[158,165,131],[34,40,28],[76,101,47],[149,104,52],[238,202,148],[61,40,21],[148,160,77],[75,48,29],[112,118,95]];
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
 const m0=new Mesh();
 // Forest crate: actual individual planks, substantial corner posts and native-style vine strap.
 m0.box(0,0,.14,2.32,2.25,2.26,[1,2,2,2,2,2]);
 let wood=[3,4,3,2], z=.23;
 for(let k=0;k<4;k++){let p=-.87+k*.58;let col=wood[k];m0.box(p,-1.14,z,.535,.14,2.09,[2,4,col,2,col,2]);m0.box(p,1.14,z,.535,.14,2.09,[2,4,col,2,col,2]);m0.box(-1.19,p,z,.14,.535,2.09,[2,4,2,col,2,col]);m0.box(1.19,p,z,.14,.535,2.09,[2,4,2,col,2,col]);}
 for(let k=0;k<4;k++){let p=-.87+k*.58;m0.box(p,0,2.38,.535,2.34,.17,[2,wood[k],3,2,3,2]);}
 for(let x of [-1.23,1.23])for(let y of [-1.19,1.19])m0.box(x,y,.09,.30,.30,2.53,[1,5,3,4,3,4]);
 for(let zz of [.13,2.18]){
  for(let y of [-1.23,1.23])m0.box(0,y,zz,2.76,.28,.32,[2,4,3,2,3,2]);
  for(let x of [-1.26,1.26])m0.box(x,0,zz,.28,2.26,.32,[2,4,2,3,2,3]);
 }
 // Vine lash on the front, no generic polished metal. Side rope wraps the complete upper cross section.
 m0.tube([[-1.09,-1.39,.46],[-.62,-1.40,.87],[-.02,-1.41,1.33],[.59,-1.40,1.79],[1.05,-1.39,2.12]],.086,[7,8,9,8,7,8],6);
 m0.tube([[1.06,-1.39,.45],[.56,-1.40,.88],[0,-1.43,1.33],[-.58,-1.40,1.78],[-1.08,-1.39,2.11]],.078,[7,8,9,8,7,8],6);
 m0.tube([[-1.35,-1.27,2.34],[-1.35,1.26,2.34],[1.35,1.26,2.34],[1.35,-1.27,2.34],[-1.35,-1.27,2.34]],.075,[7,8,9,8,7,8],6);
 m0.rod([-.10,-1.45,1.24],[.11,-1.46,1.41],.11,.085,[8,9,7],6);
 // Complete the lash on the opposite side as well, physically tied around the crate rather than painted.
 m0.tube([[-1.05,1.39,.46],[-.55,1.40,.88],[0,1.42,1.33],[.56,1.40,1.78],[1.06,1.39,2.11]],.086,[7,8,9,8,7,8],6);
 m0.tube([[1.06,1.39,.46],[.55,1.40,.88],[0,1.43,1.33],[-.55,1.40,1.78],[-1.06,1.39,2.11]],.078,[7,8,9,8,7,8],6);
 m0.rod([-.1,1.45,1.24],[.11,1.46,1.41],.11,.085,[8,9,7],6);
 m0.tube([[1.39,-1.09,.48],[1.40,-.58,.88],[1.42,0,1.34],[1.40,.59,1.79],[1.39,1.09,2.1]],.073,[7,8,9,8,7,8],6);
 m0.tube([[-1.39,-1.09,.48],[-1.40,-.58,.88],[-1.42,0,1.34],[-1.40,.59,1.79],[-1.39,1.09,2.1]],.073,[7,8,9,8,7,8],6);

 // Small attached leaves shaped as broad low-poly wedges rather than painted smudges.
 m0.tri([.53,-1.43,1.75],[.76,-1.45,1.91],[.65,-1.46,1.63],9);
 m0.tri([-.55,-1.42,.85],[-.79,-1.45,.75],[-.74,-1.46,.99],9);

 const m1=new Mesh(), n=12, phase=Math.PI/12, profile=[[.11,.88],[.26,1.00],[.75,1.15],[1.55,1.25],[2.45,1.15],[2.94,1.00],[3.08,.88]];
 // Polygonal timber staves with dark narrow seams and restrained highlights.
 for(let j=0;j<profile.length-1;j++)for(let k=0;k<n;k++){let [za,ra]=profile[j],[zb,rb]=profile[j+1],a=phase+k*2*Math.PI/n,b=phase+(k+1)*2*Math.PI/n;
   const p=(r,z,a)=>[r*Math.cos(a),r*Math.sin(a),z];
   const col=[3,4,2,3,6,4,3,4,2,3,4,6][k],gap=.021;
   m1.quad(p(ra,za,a+gap),p(ra,za,b-gap),p(rb,zb,b-gap),p(rb,zb,a+gap),col);
   m1.quad(p(ra*.96,za,b-gap),p(ra*.96,za,b+gap),p(rb*.96,zb,b+gap),p(rb*.96,zb,b-gap),1);
 }
 m1.disk(.11,.88,n,2,false,phase);m1.disk(3.08,.88,n,3,true,phase);
 // Raised rope rings around the natural barrel curvature, fiber lashing rather than metal.
 for(let [zz,r] of [[.46,1.085],[1.57,1.25],[2.69,1.08]]){
   m1.lathe([[zz-.105,r],[zz-.087,r+.075],[zz+.087,r+.075],[zz+.105,r]],n,(j,k)=>j===1?[7,8,10,8][k%4]:j===0?11:9,phase);
 }
 // Slightly recessed round lid with real top plank seams.
 for(let x of [-.42,0,.42]){let y=Math.sqrt(.84*.84-x*x);m1.box(x,0,3.083,.028,y*2,.022,1);}
 m1.lathe([[3.075,.87],[3.12,.93],[3.20,.93],[3.20,.82]],n,(j,k)=>j===1?4:3,phase);
 m1.rod([0,-1.28,1.50],[.18,-1.29,1.67],.095,.075,[10,8,11],6);

 const m2=new Mesh(), t=12, th=Math.PI/12;
 let clay=[[.09,.55],[.15,.74],[.45,1.05],[.92,1.18],[1.35,1.12],[1.66,.91],[1.85,.65],[1.96,.66],[2.04,.79],[2.19,.79],[2.27,.73],[2.27,.55],[2.15,.49],[1.83,.49],[1.42,.62]];
 // Earthenware, actual hollow mouth, painted symbolic geometric stripe.
 m2.lathe(clay,t,(j,k)=>{
  if(j===3)return k%2?[17,18]:[18,17]; // broad light/dark painted triangle band
  if(j===2)return [14,14,15,16][k%4];
  if(j===4)return [13,14,15][k%3];
  if(j>=10)return [12,13,16][Math.min(j-10,2)];
  if(j===8||j===9)return [15,14][k%2];
  return [14,15,14,16][k%4];
 },th);
 m2.disk(.09,.55,t,13,false,th);m2.disk(1.42,.62,t,12,true,th);
 // Narrow fine clay bands frame the handpainted decorative area.
 m2.lathe([[.89,1.185],[.95,1.19]],t,13,th);m2.lathe([[1.34,1.126],[1.41,1.093]],t,13,th);
 m2.lathe([[.16,.76],[.24,.81]],t,16,th);

 const m3=new Mesh(),u=10,ph=Math.PI/10;
 let stone=[[.08,.53],[.19,.68],[.32,.68],[.42,.60],[.73,.79],[1.25,1.01],[1.75,.98],[2.09,.76],[2.28,.60],[2.35,.71],[2.51,.71],[2.58,.62],[2.58,.42],[2.42,.39],[2.17,.46],[1.92,.55]];
 m3.lathe(stone,u,(j,k)=>{
  if(j===0||j===1||j===8||j===9)return [21,22,23,22][k%4];
  if(j===5)return k%2?[19,21]:[21,19];
  if(j>=11)return [20,24,20,20][Math.min(j-11,3)];
  return [21,22,31,22,23][k%5];
 },ph);
 m3.disk(.08,.53,u,20,false,ph);m3.disk(1.92,.55,u,24,true,ph);
 // Carved bands and base rings signal a hollow fragile container, not a generic boulder.
 m3.lathe([[1.19,1.003],[1.28,1.026]],u,20,ph);
 m3.lathe([[1.71,1.01],[1.78,.98]],u,20,ph);
 m3.lathe([[.22,.70],[.31,.70]],u,25,ph);
 // Fine crack follows the front radial facets. Embedded dark groove, not floating geometry.
 const xyz=(ang,r,z)=>[Math.cos(ang)*r,Math.sin(ang)*r,z];
 m3.tube([xyz(-1.54,.96,.99),xyz(-1.50,1.025,1.28),xyz(-1.64,1.018,1.46),xyz(-1.54,1.000,1.71),xyz(-1.57,.94,1.83)],.024,24,5);
 m3.rod(xyz(-1.64,1.018,1.46),xyz(-1.85,1.018,1.52),.024,.013,24,5);

 // Native rubble meshes preserve all original CRATE skeleton/frame bytes. Their ground-bound
 // fragments reuse the same palette and thickness as the intact forest vessels.
 const rubble={};
 function plank(mesh,x,y,z,len,width,ang,col){
  const c=Math.cos(ang),s=Math.sin(ang);
  const p=(a,b,h)=>[x+a*c-b*s,y+a*s+b*c,z+h];
  const q=[p(-len/2,-width/2,0),p(len/2,-width/2,0),p(len/2,width/2,0),p(-len/2,width/2,0),p(-len/2,-width/2,.14),p(len/2,-width/2,.17),p(len/2,width/2,.15),p(-len/2,width/2,.13)];
  mesh.quad(q[0],q[3],q[2],q[1],2);mesh.quad(q[4],q[5],q[6],q[7],col);
  for(let i=0;i<4;i++){let j=(i+1)%4;mesh.quad(q[i],q[j],q[j+4],q[i+4],2);}
 }
 const cr=new Mesh();
 for(const [x,y,z,l,w,a,c] of [[-.72,-.55,.06,1.9,.42,.48,3],[.45,.3,.08,1.73,.46,-.5,4],[.79,-.65,.08,1.62,.4,1.1,3],[-.65,.58,.08,1.51,.34,-1.05,4],[.21,.69,.25,1.63,.27,.28,3],[-.10,-.87,.28,1.22,.23,-.17,5]])plank(cr,x,y,z,l,w,a,c);
 cr.tube([[-.98,-1.1,.13],[-.4,-.6,.27],[.15,-.38,.29],[.82,.23,.18]],.075,[7,8,9,8],6);
 rubble.ELCRATBK=cr.encode();
 const br=new Mesh();
 for(const [x,y,z,l,w,a,c] of [[-.81,-.51,.06,1.64,.44,.66,3],[.49,.42,.1,1.8,.44,-.7,4],[.7,-.64,.13,1.45,.4,.8,3],[-.74,.64,.09,1.38,.32,-.93,4],[.28,.72,.21,1.47,.4,.13,6]])plank(br,x,y,z,l,w,a,c);
 br.disk(.11,.65,10,2,true);br.tube([[-1.0,-.35,.16],[-.7,-.96,.14],[.08,-1.16,.15],[.84,-.66,.24]],.077,[7,8,10,8],6);
 rubble.ELBARBK=br.encode();
 function shard(mesh,x,y,z,ang,scale,colors){
   const c=Math.cos(ang),s=Math.sin(ang),p=(a,b,h)=>[x+scale*(a*c-b*s),y+scale*(a*s+b*c),z+scale*h];
   let v=[p(-.53,-.21,.05),p(.48,-.15,.18),p(.31,.35,.4),p(-.26,.43,.30),p(-.51,-.26,0),p(.49,-.20,.09),p(.39,.32,.31),p(-.25,.39,.22)];
   mesh.quad(v[0],v[1],v[2],v[3],colors[0],colors[1]);mesh.quad(v[7],v[6],v[5],v[4],colors[2]);
   for(let i=0;i<4;i++){let j=(i+1)%4;mesh.quad(v[i+4],v[j+4],v[j],v[i],colors[2])}
 }
 for(const [name,colors] of [["ELCLAYBK",[14,15,13]],["ELURNBK",[22,21,20]]]){
   const m=new Mesh();[[.66,.22,.09,.55,1.02],[-.7,-.33,.06,-1.1,.92],[.19,-.72,.04,2.1,.91],[-.1,.68,.06,.4,1.1],[-.52,.57,.18,-.3,.75],[.58,-.47,.19,1.2,.66]].forEach(i=>shard(m,...i,colors));
   m.disk(.07,.40,9,colors[2],true);rubble[name]=m.encode()
 }
 const ch=new Mesh();
 for(const [x,y,z,l,w,a,c] of [[-.63,-.5,.08,1.75,.42,.55,7],[.5,.39,.07,1.83,.43,-.6,8],[.73,-.62,.08,1.55,.35,1.15,7],[-.64,.55,.08,1.4,.34,-.95,8],[.17,.68,.24,1.42,.3,.3,9]])plank(ch,x,y,z,l,w,a,c);
 ch.box(.24,-.28,.22,.36,.25,.12,[2,10,11,11,11,11]);
 ch.tube([[-1.0,-.7,.12],[-.45,-.35,.18],[.20,.01,.27],[.76,.55,.12]],.067,[7,8,9,8],6);
 rubble.ELCHSTBK=ch.encode();
 function pcx(){
  let w=128,h=128,head=Array(128).fill(0);head[0]=10;head[1]=5;head[2]=1;head[3]=8;head[8]=127;head[10]=127;head[12]=128;head[14]=128;head[65]=1;head[66]=128;head[68]=1;
  const out=head;for(let y=0;y<h;y++)for(let k=0;k<32;k++)out.push(0xc4,k);
  out.push(12);for(let i=0;i<256;i++)out.push(...(palette[i]||[0,0,0]));return Uint8Array.from(out)
 }
 return {rubble,models:{ELCRATE:m0.encode(),ELBARREL:m1.encode(),ELCLAY:m2.encode(),ELURN:m3.encode()},atlas:pcx(),stats:{ELCRATE:[m0.p.length,m0.t.length],ELBARREL:[m1.p.length,m1.t.length],ELCLAY:[m2.p.length,m2.t.length],ELURN:[m3.p.length,m3.t.length]}}
}
const datadir=process.argv[2]||'datadir';
const out=process.argv[3]||'breakable-output';
mkdirSync(out,{recursive:true});
const m=authorBreakables(readFileSync(join(datadir,'CRATE.DDD')));
for(const [name,bytes] of Object.entries({...m.models,...m.rubble}))writeFileSync(join(out,name+'.DDD'),bytes);
writeFileSync(join(out,'ELBRKCOL.PCX'),m.atlas);
console.log(m.stats);
