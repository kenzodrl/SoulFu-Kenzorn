/* Native original Ancient Root Guardian concept.  One static native rest rig;
   no behavior/AI/loot/map hooks.  Geometry and indexed painterly atlas authored
   here, independent of all legacy models and textures. */
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
function authorGuardian(crateBytes){
 const scale=12,unit=scale/20000;
 const baseColors=[
 [6,8,6],[111,119,101],[133,137,115],[87,105,82],
 [160,164,137],[68,80,64],[53,34,20],[102,67,35],
 [147,104,59],[39,76,31],[88,128,48],[15,79,43],
 [35,174,87],[168,229,70],[181,142,68],[12,10,6]
 ];
 const add=(a,b)=>a.map((x,k)=>x+b[k]),sub=(a,b)=>a.map((x,k)=>x-b[k]),mul=(a,s)=>a.map(x=>x*s),norm=a=>mul(a,1/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const u16=(o,v)=>o.push(v>>8&255,v&255),d=new DataView(crateBytes.buffer,crateBytes.byteOffset,crateBytes.byteLength);
 let at=12,nv=d.getUint16(at),nu=d.getUint16(at+2),nj=d.getUint16(at+4),nb=d.getUint16(at+6);at+=8+nv*9+nu*4;
 for(let l=0;l<4;l++){let mode=crateBytes[at++];if(mode)at+=4+d.getUint16(at+2)*12}
 const rigEnd=at+nj+nb*5,rig=crateBytes.slice(at,rigEnd),frames=crateBytes.slice(rigEnd);
 class Mesh{
  constructor(){this.p=[];this.uv=[];this.t=[];this.map=new Map;this.um=new Map;}
  vi(p){let q=p.map(v=>Math.round(v/unit));if(q.some(v=>Math.abs(v)>32767))throw Error("outside native coordinate range");let key=q.join(',');if(!this.map.has(key)){this.map.set(key,this.p.length);this.p.push(q)}return this.map.get(key)}
  tex(c,j,k=0){let y=[13,118,238][(j+k)%3],x=c*16+[4,12,7][j];let q=[x,y],s=q.join(',');if(!this.um.has(s)){this.um.set(s,this.uv.length);this.uv.push(q)}return this.um.get(s)}
  tri(a,b,c,color,variant=0){let v=[this.vi(a),this.vi(b),this.vi(c)];if(new Set(v).size!==3)return;this.t.push(v.map((i,j)=>[i,this.tex(color,j,variant)]))}
  quad(a,b,c,d,col,col2=col){this.tri(a,b,c,col);this.tri(a,c,d,col2,1)}
  // Black surface fissures sit directly on a triangular face, just offset
  // enough to avoid coplanar z-fighting. Draw the designed crack only, never
  // every tessellation diagonal.
  ink(a,b,n,width){
    let side=mul(norm(cross(n,norm(sub(b,a)))),width*.5),off=mul(n,.014);
    a=add(a,off);b=add(b,off);
    this.quad(sub(a,side),sub(b,side),add(b,side),add(a,side),0);
  }
  // A hewn rock asymmetrically bevels off corners, rather than a cuboid.
  stone(center,dimensions,cols=[1,2,3,4,5],seed=0,lean=[0,0]){
    const [rx,ry,h]=dimensions.map((v,k)=>k<2?v*.5:v),shape=[[-.69,-1],[.61,-1],[1,-.63],[1,.61],[.68,1],[-.61,1],[-1,.62],[-1,-.58]];
    let rings=[[-.5,.73],[-.33,1],[.30,.95],[.5,.68]].map(([z,s],j)=>shape.map(([x,y],i)=>{
     let f=1+.095*Math.sin(seed*1.1+i*2.1+j*.4);
     return [center[0]+rx*x*s*f+lean[0]*z,center[1]+ry*y*s*f+lean[1]*z,center[2]+h*z+(j===1||j===2?.07*h*Math.sin(i*2+seed):0)]}));
    const major=Math.min(...dimensions)>.78;
    const mix=(a,b,t)=>add(mul(a,1-t),mul(b,t));
    const faceCol=k=>k===4?cols[1]:k===3||k===5?cols[0]:k===0?cols[2]:k===1||k===7?cols[4]:cols[2];
    for(let j=0;j<3;j++)for(let k=0;k<8;k++){
      let n=(k+1)%8,a=rings[j][k],b=rings[j][n],c=rings[j+1][n],d=rings[j+1][k];
      // Stable face color: both triangles of one broad stone surface share
      // material, not checkerboard highlights. Beveled shoulders catch light.
      const color=j===0?cols[4]:j===2?cols[3]:faceCol(k);
      if(j!==1||!major){this.quad(a,b,c,d,color);continue;}
      // Thick graphic rim follows the actual upper/lower cut edges. Bands
      // replace portions of the original face: no overlaid tubes or wireframe.
      const frac=Math.min(.095,.065/Math.max(.45,dimensions[2]*.63));
      let loA=mix(a,d,frac),loB=mix(b,c,frac),hiA=mix(a,d,1-frac),hiB=mix(b,c,1-frac);
      this.quad(a,b,loB,loA,0);this.quad(hiA,hiB,c,d,0);
      // Painted vertical contour only at selected real outer/front edges.
      if(k===1||k===3||k===4||k===6){
       const sideFrac=Math.min(.14,.06/Math.max(.34,Math.hypot(...sub(loB,loA))));
       let loI=mix(loA,loB,1-sideFrac),hiI=mix(hiA,hiB,1-sideFrac);
       this.quad(loA,loI,hiI,hiA,color);this.quad(loI,loB,hiB,hiI,0);
      }else this.quad(loA,loB,hiB,hiA,color);
      // One irregular branchlike fissure on some large front-facing stone
      // slabs; all points are in a real native face, not on top of the core.
      if(k===4&&dimensions[0]>1.7&&dimensions[2]>1.2&&seed%3!==1){
       const nrm=norm(cross(sub(loB,loA),sub(hiB,loA)));
       let U=seed%2?.32:.57;
       let p0=mix(loA,loB,U),p1=add(add(mul(loA,.38),mul(loB,.26)),mul(hiB,.36)),p2=add(add(mul(loA,.21),mul(loB,.31)),mul(hiB,.48)),p3=add(add(mul(loA,.45),mul(loB,.10)),mul(hiB,.45));
       this.ink(p0,p1,nrm,.053);this.ink(p1,p2,nrm,.044);this.ink(p1,p3,nrm,.031);
      }
    }
    for(let i=1;i<7;i++){this.tri(rings[0][0],rings[0][i+1],rings[0][i],cols[0]);this.tri(rings[3][0],rings[3][i],rings[3][i+1],cols[3%cols.length]);}
  }
  // Roots use continuous tapering tubes, never detached rods. Radius can vary.
  branch(points,radii,colors=[6,7,8],n=7){
    let rings=points.map((p,k)=>{let axis=norm(sub(points[Math.min(points.length-1,k+1)],points[Math.max(0,k-1)])),u=norm(cross(axis,Math.abs(axis[2])>.85?[0,1,0]:[0,0,1])),v=cross(axis,u);
      return Array.from({length:n},(_,i)=>add(p,add(mul(u,radii[k]*Math.cos(i*2*Math.PI/n)),mul(v,radii[k]*Math.sin(i*2*Math.PI/n)))));});
    for(let k=0;k<rings.length-1;k++)for(let i=0;i<n;i++){
      let j=(i+1)%n,a=rings[k][i],b=rings[k][j],c=rings[k+1][j],d=rings[k+1][i],col=colors[i%colors.length];
      // Deliberate dark longitudinal bark creases, not a triangle wire grid.
      if((i===1||i===n-2)&&Math.min(radii[k],radii[k+1])>.11){
       let v=add(mul(a,.87),mul(b,.13)),w=add(mul(d,.87),mul(c,.13));
       this.quad(a,v,w,d,15);this.quad(v,b,c,w,col);
      }else this.quad(a,b,c,d,col);
    }
    for(let i=0;i<n;i++){let j=(i+1)%n;this.tri(points[0],rings[0][j],rings[0][i],colors[0]);this.tri(points.at(-1),rings.at(-1)[i],rings.at(-1)[j],colors[0])}
  }
  leaf(a,b,w,side=[0,1,0],c=10){
    let u=norm(cross(norm(sub(b,a)),side)),mid=mul(add(a,b),.5),l=add(mid,mul(u,w)),r=sub(mid,mul(u,w)),ridge=add(mid,mul(side,.15));
    this.tri(a,l,ridge,c);this.tri(l,b,ridge,9);this.tri(a,ridge,r,9);this.tri(ridge,b,r,c);
    this.tri(a,r,l,9);this.tri(l,r,b,9);
  }
  // Carved facial relief on front (+Y), thin but tangible raised/tapered stone.
  relief(poly,y,depth,cols){
    if(poly.reduce((a,p,i)=>a+p[0]*poly[(i+1)%poly.length][1]-poly[(i+1)%poly.length][0]*p[1],0)>0)poly=poly.slice().reverse();
    let f=poly.map(([x,z])=>[x,y,z]),back=f.map(p=>[p[0],p[1]-depth,p[2]]);
    // Polygon is clockwise viewed from +Y in the X/Z plane.
    for(let i=1;i<f.length-1;i++)this.tri(f[0],f[i],f[i+1],cols[0]);
    for(let i=0;i<f.length;i++){let j=(i+1)%f.length;this.quad(f[i],back[i],back[j],f[j],cols[1]);}
  }
  encode(){const o=Array.from(crateBytes.slice(0,12));o[0]=scale>>8;o[1]=scale&255;
    u16(o,this.p.length);u16(o,this.uv.length);u16(o,nj);u16(o,nb);
    for(let p of this.p){p.forEach(v=>u16(o,v));o.push(0,0,127);}
    for(let uv of this.uv)uv.forEach(v=>u16(o,v));
    o.push(1,16,255);u16(o,this.t.length);for(let t of this.t)for(let [v,u] of t){u16(o,v);u16(o,u)}
    o.push(0,0,0,...rig,...frames);return Uint8Array.from(o);
  }
 }
 const m=new Mesh();
 // Weight-bearing hips, broad foot slabs, angled roots gripping the ground.
 m.stone([0,-.12,3.75],[3.7,2.45,1.7],[1,3,2,4,5],2);
 for(let s of [-1,1]){
  let x=s*1.53,y=s*.18;
  m.stone([x,y,2.68],[2.15,2.2,2.38],[1,2,3,4,5],s+2,[s*.16,-.18]);
  m.stone([x+s*.18,y+.15,1.39],[2.12,2.24,1.85],[3,2,1,4,5],s+5,[s*.18,.12]);
  m.stone([x+s*.30,y+.56,.66],[2.62,3.35,1.30],[2,1,3,4,5],s+4,[s*.3,.2]);
  for(let j=0;j<3;j++)m.stone([x+s*.30+(j-1)*.76,y+1.92,.39],[.73,1.06,.75],[2,1,5,4,3],j+s+4);
  m.branch([[x-s*.52,y+.70,3.63],[x+s*.44,y+1.12,2.81],[x+s*.72,y+1.25,1.83],[x+s*.4,y+1.55,.66],[x+s*.99,y+2.32,.18]], [.25,.34,.34,.29,.07],[6,7,8,7,6],7);
  m.branch([[x+s*.5,y-.65,2.55],[x+s*.93,y-.70,1.42],[x+s*1.08,y-.35,.55],[x+s*1.57,y-.9,.10]],[.24,.31,.26,.045],[6,7,8],6);
  m.branch([[x+s*.12,y-.90,1.45],[x-s*.15,y-1.48,.64],[x-s*.56,y-2.05,.08]],[.22,.20,.035],[7,6,8],6);
 }
 // Asymmetric massive upper body and carved armor-like stone plates. Its belly
 // narrows; the huge shoulder span and fists make it a boss, not humanoid armor.
 m.stone([0,-.25,5.20],[4.35,3.3,2.60],[3,1,2,4,5],5,[.15,-.22]);
 m.stone([.12,-.24,7.15],[5.95,3.9,3.3],[1,3,2,4,5],7,[.31,.09]);
 m.stone([-.13,-.23,8.76],[4.50,3.15,1.20],[2,1,3,4,5],3,[-.12,.04]);
 // Pectoral/jagged collar slabs surrounding the dark carved opening.
 m.stone([-1.66,1.32,7.82],[2.17,1.35,1.55],[3,2,1,4,5],2,[-.32,.23]);
 m.stone([1.70,1.26,7.72],[2.12,1.35,1.48],[2,1,3,4,5],4,[.35,.11]);
 m.stone([-.92,1.25,5.92],[1.68,1.25,1.42],[1,2,3,4,5],8,[-.12,.17]);
 m.stone([1.07,1.23,5.85],[1.46,1.18,1.37],[2,3,1,4,5],3,[.18,.1]);
 // Living core: dark stone recess around a small irregular jade crystal,
 // bright but not emissive. Its tapered facets have independent silhouette.
 let shell=[[-.92,7.25],[-.79,7.78],[-.20,8.05],[.50,7.96],[.94,7.44],[.94,6.78],[.47,6.25],[-.26,6.20],[-.81,6.62]];
 // reverse order if needed: clockwise x/z polygon from viewer +Y.
 m.relief(shell.map(([x,z])=>[x*1.08,7.12+(z-7.12)*1.08]).reverse(),2.13,.48,[0,5]);
 let ring=[[-.56,7.24],[-.36,7.64],[.12,7.91],[.53,7.52],[.60,7.01],[.23,6.50],[-.31,6.67],[-.56,7.0]];
 const peak=[.04,2.76,7.28];for(let i=0;i<ring.length;i++){let j=(i+1)%ring.length;
  m.tri([ring[i][0],2.24,ring[i][1]],[ring[j][0],2.24,ring[j][1]],peak,[11,12,13,12,11,12,13,12][i]);
 }
 // Root tendrils cradle the gem and crawl onto both pectorals, then backside.
 m.branch([[-2.35,1.0,7.60],[-1.70,1.90,7.10],[-.95,2.34,6.73],[-.28,2.28,6.26],[.45,1.82,5.45],[.21,1.12,4.47]], [.42,.36,.28,.30,.27,.12],[6,7,8,7,6],7);
 m.branch([[2.46,1.15,8.35],[1.77,1.97,8.35],[1.00,2.28,7.84],[.54,2.33,7.68]], [.40,.31,.23,.055],[6,7,8],7);
 m.branch([[-.80,2.19,6.48],[-1.46,1.89,5.83],[-1.71,.99,5.02],[-1.84,-.22,4.56]], [.18,.20,.14,.07],[7,8,6],6);
 m.branch([[.65,1.82,5.46],[1.41,1.94,5.90],[2.44,1.28,6.4],[2.54,.32,7.24]], [.18,.23,.19,.07],[7,6,8],6);
 // Head: a bulky ancient carved mask rather than a robotic head. Crooked
 // eyebrows, asymmetrical jaw and luminous narrow eyes give a stern expression.
 m.stone([.03,.02,9.80],[3.15,2.92,2.55],[2,1,3,4,5],6,[.16,.05]);
 m.stone([.08,.42,8.92],[2.56,2.5,1.03],[3,2,1,4,5],2,[.12,.05]);
 m.stone([.04,.05,11.03],[2.68,2.32,.88],[2,3,1,4,5],4,[.33,-.17]);
 // cheekbones, broad brow, upper lids and angular trunklike nose.
 m.stone([-1.10,1.24,9.65],[.91,.83,1.02],[2,4,1,3,5],3,[-.36,.2]);
 m.stone([1.13,1.20,9.61],[.92,.81,1.08],[4,2,1,3,5],6,[.25,.14]);
 m.relief([[-1.28,10.42],[-.36,10.25],[-.16,10.08],[-.28,9.91],[-1.17,10.00]],1.63,.20,[0,5]);
 m.relief([[.24,10.10],[.44,10.30],[1.27,10.44],[1.26,10.02],[.49,9.89]],1.65,.21,[0,5]);
 m.relief([[-1.12,10.25],[-.30,10.11],[-.38,10.00],[-1.06,10.08]],1.71,.08,[13,11]);
 m.relief([[.36,10.09],[1.13,10.26],[1.08,10.08],[.48,10.01]],1.72,.08,[13,11]);
 m.relief([[-1.33,10.65],[-.18,10.33],[-.25,10.17],[-1.26,10.38]],1.83,.39,[2,5]);
 m.relief([[.18,10.35],[1.33,10.65],[1.29,10.38],[.24,10.19]],1.84,.40,[4,5]);
 m.stone([.04,1.46,9.79],[.60,1.15,.97],[2,4,1,3,5],3,[.12,-.1]);
 // Mouth carved as a dark downward grin with stone lower lip.
 m.relief([[-.78,9.35],[-.28,9.42],[.34,9.38],[.80,9.31],[.63,9.04],[-.60,9.02]],1.69,.19,[0,5]);
 m.relief([[-.77,9.10],[-.57,8.91],[.65,8.94],[.81,9.09],[.34,9.16],[-.37,9.15]],1.78,.33,[2,5]);
 m.stone([-.44,1.67,9.24],[.29,.23,.25],[4,2,1,4,5],3);
 m.stone([.42,1.65,9.24],[.31,.23,.24],[4,2,1,4,5],4);
 // Restrained ochre geometric paint motif, not copied from sacred artefacts.
 m.relief([[-.50,10.92],[.57,10.92],[.56,10.70],[-.07,10.70],[-.07,10.52],[-.41,10.52],[-.42,10.72],[-.50,10.72]],1.43,.06,[14,5]);
 m.relief([[-1.32,9.77],[-1.01,9.89],[-.95,9.70],[-1.23,9.58]],1.60,.06,[14,5]);
 m.relief([[.99,9.86],[1.26,9.78],[1.18,9.58],[.93,9.69]],1.58,.06,[14,5]);
 // Broad shoulders form broken stone outcrops. One arm is naturally more
 // crooked and lower, the other slightly forward, both carry powerful fists.
 for(let s of [-1,1]){
   const sy=s===-1?-.20:.40, dz=s===-1?.0:.35;
   m.stone([s*3.00,sy,8.08+dz],[2.92,3.0,2.38],[2,1,3,4,5],s+6,[s*.48,-.18]);
   m.stone([s*3.88,sy+.07,6.70+dz],[2.43,2.7,2.62],[1,3,2,4,5],s+7,[s*.28,.12]);
   m.stone([s*4.57,sy+.48,4.98+dz],[2.85,2.93,2.82],[3,2,1,4,5],s+8,[s*.47,.36]);
   m.stone([s*4.95,sy+.91,3.82+dz],[2.77,3.00,1.80],[1,2,3,4,5],s+9,[s*.3,.18]);
   // Three knuckles and a thumb remain distinct from welded arm boulders.
   for(let j=0;j<3;j++)m.stone([s*4.95+(j-1)*.80,sy+1.69,3.43+dz],[.77,1.35,1.15],[2,1,4,4,5],s+j+5);
   m.stone([s*4.12,sy+1.84,4.03+dz],[.97,1.25,1.10],[2,3,1,4,5],s+3);
   m.branch([[s*2.25,-.55,8.71+dz],[s*3.41,.68,8.76+dz],[s*3.92,1.56,7.65+dz],[s*4.04,1.90,6.39+dz],[s*5.14,1.46,5.23+dz],[s*5.89,1.35,4.36+dz],[s*5.62,1.39,3.75+dz]], [.40,.47,.35,.39,.38,.31,.08],[6,7,8,7,6],8);
   m.branch([[s*2.61,-1.12,8.39+dz],[s*3.96,-1.31,7.82+dz],[s*4.75,-.93,6.70+dz],[s*5.55,-.47,5.87+dz],[s*5.81,.57,5.1+dz]], [.44,.39,.35,.29,.055],[6,7,8],7);
   m.branch([[s*4.83,1.21,5.07+dz],[s*4.71,2.02,4.69+dz],[s*4.77,2.57,3.96+dz],[s*4.29,2.30,3.49+dz]], [.20,.25,.19,.045],[7,8,6],6);
   m.branch([[s*3.94,1.57,7.41+dz],[s*4.81,1.73,7.03+dz],[s*5.03,1.00,6.73+dz]], [.18,.16,.045],[6,8,7],6);
 }
 // A great gnarled trunk at the back ties stone slabs instead of floating
 // roots or metal plates. Visible broken branch stubs define silhouette.
 m.branch([[.0,-1.32,3.60],[.12,-1.95,5.14],[-.32,-2.23,6.70],[-.06,-2.22,8.30],[-.78,-1.90,10.03],[-1.65,-1.55,11.15],[-2.50,-.79,11.33]], [.58,.72,.75,.68,.58,.34,.065],[6,7,8,7,6],8);
 m.branch([[-.21,-2.03,7.13],[1.14,-2.67,8.20],[2.3,-2.21,9.15],[3.55,-1.84,9.52],[3.98,-1.07,10.69]], [.47,.49,.34,.25,.045],[6,7,8],7);
 m.branch([[-.47,-2.12,6.72],[-1.69,-2.54,7.24],[-2.74,-2.38,8.28],[-3.53,-1.87,9.35],[-4.17,-1.37,9.70]], [.47,.47,.36,.24,.04],[6,7,8],7);
 m.branch([[.04,-2.28,5.65],[1.14,-2.13,4.56],[1.75,-1.48,3.77],[2.22,-.92,2.92]],[.40,.36,.30,.09],[6,8,7],7);
 m.branch([[-.19,-2.0,5.60],[-1.19,-1.93,4.70],[-2.05,-1.14,3.76],[-2.31,-.45,2.79]],[.40,.38,.28,.08],[6,7,8],7);
 // Few deliberately asymmetrical leaf fans and living moss pads. All grow
 // from actual root joints and stone crevices, not decorative floating debris.
 for(let [a,ends] of [
 [[-1.78,-1.40,10.98],[[-2.93,-.65,11.72],[-1.86,-.05,11.89],[-2.45,-2.01,11.65]]],
 [[3.46,-1.68,9.60],[[4.62,-.76,10.40],[3.88,-2.16,10.71],[2.89,-.45,10.81]]],
 [[-3.58,-1.60,9.29],[[-4.61,-.54,9.86],[-4.18,-2.10,10.23]]],
 [[-3.6,1.25,8.44],[[-4.22,2.11,9.02],[-2.89,2.10,9.16]]],
 [[2.1,1.43,8.22],[[2.46,2.16,9.03],[1.17,2.12,8.79]]],
 [[-2.32,1.01,1.10],[[-2.72,2.05,1.40],[-3.19,1.39,1.69]]],
 [[2.69,1.28,1.09],[[3.57,1.51,1.61],[2.46,2.13,1.75]]]
 ])for(let b of ends)m.leaf(a,b,.30,[0,1,0],10);
 // Raised irregular moss nuggets rooted in crevices; not spheres or full
 // green armor. Soft, sparse lush accents over the stone facets.
 for(let [x,y,z,w,l,h,seed] of [[-1.72,1.52,8.22,.75,.39,.23,3],[1.5,1.41,8.17,.86,.42,.22,4],[-3.22,.48,9.0,1.00,.78,.32,5],[3.73,-.01,9.48,.89,.72,.27,2],[-5.34,.91,5.81,.82,.39,.3,6],[5.28,1.36,6.01,.92,.42,.27,7],[-1.20,1.42,5.18,.69,.37,.2,4],[1.30,-1.62,7.41,.82,.40,.24,5]]){
  m.stone([x,y,z],[w,l,h],[9,10,3,10,9],seed);
 }
 // Authored faux brushwork: stripe material atlas with faceted earthy hues,
 // asymmetrical stone flecks and flowing bark grain. No external image assets.
 function pcx(){
  const W=128,H=128,head=Array(128).fill(0);head[0]=10;head[1]=5;head[2]=1;head[3]=8;head[8]=W-1;head[10]=H-1;head[12]=W;head[14]=H;head[65]=1;head[66]=W;head[68]=1;
  let out=head;
  const palette=[];for(let i=0;i<16;i++)for(let j=0;j<8;j++){let k=[.82,.90,.96,1,1.025,1.05,1.09,1.15][j];palette.push(baseColors[i].map(v=>Math.min(255,Math.round(v*k))))}
  function pix(x,y){let c=x>>3,k=x&7;let seed=Math.sin(k*5.13+y*.73+c*3.23)*Math.sin(y*.29+k*1.8+c);let g=Math.sin(y*.19+Math.sin(k*.76+c)*2.2)+.32*seed;
   let shade=3+(g>.70?2:g<-.72?-1:0)+(seed>.70?1:0);
   if(c===6||c===7||c===8){let grain=Math.sin(k*2.6+Math.sin(y*.075+c)*1.2);shade=3+(grain>.55?2:grain<-.55?-2:0)+(seed>.7?1:0)}
   // Subtle brush variation on the large stone surfaces; explicit geometry
   // supplies the strong contour rather than the previous noisy streaks.
   if(c<=5&&c>0)shade=3+(seed>.63?1:seed<-.65?-1:0);
   if(c===0||c===15)shade=3;
   if(c===9||c===10)shade=3+(seed>.16?2:seed<-.2?-2:0);
   if(c===11||c===12||c===13)shade=3+(g>.20?2:g<-.7?-1:0);
   return c*8+Math.max(0,Math.min(7,shade))
  }
  for(let y=0;y<H;y++){let row=Array.from({length:W},(_,x)=>pix(x,y));for(let x=0;x<W;){let n=1;while(x+n<W&&row[x+n]===row[x]&&n<63)n++;if(n>1||row[x]>=192)out.push(192+n,row[x]);else out.push(row[x]);x+=n}}
  out.push(12);for(let i=0;i<256;i++)out.push(...(palette[i]||[0,0,0]));return Uint8Array.from(out);
 }
 if(m.t.length>10000||m.p.length>10000)throw Error("model too dense");
 return {ddd:m.encode(),pcx:pcx(),stats:{verts:m.p.length,triangles:m.t.length,scale,unit,bounds:[0,1,2].map(k=>[Math.min(...m.p.map(x=>x[k]))*unit,Math.max(...m.p.map(x=>x[k]))*unit])}};
}
const dir=process.argv[2]||'datadir',out=process.argv[3]||'guardian-output';mkdirSync(out,{recursive:true});const result=authorGuardian(readFileSync(join(dir,'CRATE.DDD')));writeFileSync(join(out,'JROOTBOS.DDD'),result.ddd);writeFileSync(join(out,'JROOTCOL.PCX'),result.pcx);console.log(result.stats);
