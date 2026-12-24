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
  vi(p){let q=p.map((v,k)=>Math.round((k===2?Math.max(.01,v):v)/unit));if(q.some(v=>Math.abs(v)>32767))throw Error("outside native coordinate range");let key=q.join(',');if(!this.map.has(key)){this.map.set(key,this.p.length);this.p.push(q)}return this.map.get(key)}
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
  // Irregular monolithic boulders with independently sculpted profiles.
  // Each ring has a different phase skew, silhouette and lean; the shapes
  // are not identical beveled boxes. Dark cut lines follow selected real
  // edges, while broad uninterrupted stone facets remain readable.
  rock(center,dim,seed=0,profile=[.64,.99,.91,.63],lean=[0,0],colors=[1,2,3,4,5],n=8){
    const [rx,ry,h]=dim.map((v,k)=>k<2?v*.5:v),levels=[-.5,-.27,.21,.5];
    const phase=(seed%7)*.13;let rings=levels.map((z,j)=>Array.from({length:n},(_,i)=>{
      let a=phase+i*2*Math.PI/n+.12*Math.sin(i*1.9+seed)+.065*Math.sin(j*1.67+i);
      let f=profile[j]*(1+.13*Math.sin(seed*1.27+i*2.17)+.07*Math.sin(j*1.6+i*.8));
      let zz=z+(j===0||j===3?.04:.095)*Math.sin(i*1.81+seed+j*.6);
      return [center[0]+rx*Math.cos(a)*f+lean[0]*z,center[1]+ry*Math.sin(a)*f+lean[1]*z,center[2]+h*zz];
    }));
    const mix=(a,b,t)=>add(mul(a,1-t),mul(b,t)),major=Math.min(...dim)>.90;
    for(let j=0;j<3;j++)for(let i=0;i<n;i++){
      let k=(i+1)%n,a=rings[j][i],b=rings[j][k],c=rings[j+1][k],d=rings[j+1][i];
      let facing=(a[1]+b[1]+c[1]+d[1])*.25-center[1];
      let col=j===2?colors[3]:j===0?colors[4]:facing>ry*.25?colors[1]:colors[(i+seed)%3];
      // A few deliberately asymmetric dark bevel seams and chisel-cut
      // fissures. Lines partition surface faces rather than floating.
      if(major&&j===1&&((i+seed)%3===0||facing>ry*.43)){
        let f=Math.min(.12,.085/Math.max(.5,h*.48)),lo=mix(a,d,f),lb=mix(b,c,f);
        this.quad(a,b,lb,lo,0);this.quad(lo,lb,c,d,col);
        if(facing>ry*.35&&dim[0]>1.7&&seed%2===0){
          let nrm=norm(cross(sub(lb,lo),sub(c,lo)));
          let p0=mix(lo,lb,.43),p1=add(add(mul(lo,.39),mul(lb,.26)),mul(c,.35));
          let p2=add(add(mul(lo,.24),mul(lb,.34)),mul(c,.42));
          this.ink(p0,p1,nrm,.055);this.ink(p1,p2,nrm,.042);
        }
      }else if(major&&j===1&&(i+seed)%4===1){
        let f=Math.min(.14,.075/Math.max(.4,Math.hypot(...sub(b,a)))),ab=mix(a,b,f),dc=mix(d,c,f);
        this.quad(a,ab,dc,d,0);this.quad(ab,b,c,dc,col);
      }else this.quad(a,b,c,d,col);
    }
    for(let i=1;i<n-1;i++){this.tri(rings[0][0],rings[0][i+1],rings[0][i],colors[4]);this.tri(rings[3][0],rings[3][i],rings[3][i+1],colors[3]);}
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
 // Standing stone colossus, more like an ancient living ruin than a set of
 // articulated armour. Broad asymmetrical hunch, an embedded mask and roots
 // visibly bearing the weight between distinct irregular boulders.
 const ROCK=[1,2,3,4,5],MOSS=[3,1,2,4,5];
 const root=[6,7,8,7,6];
 // Pelvis and two massive planted stone legs. Root buttresses wrap and brace
 // the seams; their splayed tips lie on the same physical ground plane.
 m.rock([0,-.18,3.65],[3.6,2.8,2.28],4,[.76,.97,1,.53],[.24,.2],MOSS,9);
 m.rock([-1.58,.07,2.48],[2.40,2.6,3.06],1,[.70,1,.86,.60],[-.31,-.10],ROCK,8);
 m.rock([1.70,-.04,2.56],[2.28,2.5,3.02],6,[.72,.94,1,.57],[.50,.16],MOSS,9);
 m.rock([-1.91,.79,.75],[3.23,3.78,1.43],3,[.80,1,.85,.46],[-.34,.61],ROCK,9);
 m.rock([2.06,.53,.79],[3.22,3.66,1.50],8,[.81,1,.75,.53],[.34,.51],MOSS,8);
 for(let [x,y,z,seed] of [[-2.80,2.20,.38,1],[-1.94,2.37,.44,4],[-1.13,2.12,.34,7],[1.20,1.97,.39,6],[2.10,2.22,.42,3],[2.95,2.02,.35,5]])m.rock([x,y,z],[.90,1.31,.69],seed,[.75,1,.87,.50],[0,.30],ROCK,7);
 // Tendons from the hips to pointy toes branch organically at the ankles.
 for(let s of [-1,1]){
  let x=s*1.62;
  m.branch([[x-s*.64,-.45,4.05],[x+s*.27,.72,3.48],[x+s*.57,1.02,2.63],[x+s*.40,1.44,1.56],[x+s*.48,1.79,.73],[x+s*.70,2.36,.12]], [.39,.36,.46,.39,.31,.045],root,8);
  m.branch([[x+s*.37,1.45,1.54],[x+s*1.07,1.35,.92],[x+s*1.63,1.72,.10]],[.29,.27,.045],root,7);
  m.branch([[x+s*.22,1.73,.79],[x-s*.35,2.01,.48],[x-s*.78,2.64,.075]],[.22,.16,.025],root,7);
  m.branch([[x+s*.36,-.93,3.09],[x+s*.95,-1.14,2.00],[x+s*.99,-.52,1.03],[x+s*1.67,-.81,.13]],[.31,.35,.30,.041],root,7);
  m.branch([[x-.13,-1.18,1.81],[x-.32,-1.62,.81],[x-.78,-2.12,.08]],[.24,.22,.033],root,7);
 }
 // Huge hunch: one continuous chest/back mass, lower waist drawn in,
 // rather than repeated joint modules. Its shoulders use different geology.
 m.rock([.02,-.58,5.08],[4.54,3.67,3.0],9,[.58,.78,1,.72],[.23,.29],MOSS,9);
 m.rock([-.1,-.39,7.16],[6.45,4.45,4.0],2,[.66,.92,1,.69],[-.22,.34],ROCK,9);
 m.rock([-.38,-1.09,8.89],[5.67,4.40,3.11],7,[.74,.96,1,.56],[-.34,-.42],MOSS,8);
 // Fractured pectoral stones opening around the living cavity. Left and right
 // are not mirror copies, preserving a grown, weathered outline.
 m.rock([-1.82,1.22,7.68],[2.83,2.18,2.33],1,[.49,.93,1,.60],[-.54,.20],ROCK,8);
 m.rock([1.83,1.23,7.58],[2.62,2.08,2.04],8,[.63,1,.85,.44],[.45,.38],MOSS,7);
 m.rock([-.93,1.29,5.90],[1.81,1.99,1.64],6,[.71,1,.82,.47],[-.22,.33],ROCK,8);
 m.rock([1.05,1.26,5.75],[1.70,2.02,1.83],5,[.50,.86,1,.53],[.39,.32],MOSS,7);
 // Green living core in deep carved opening, surrounded by curved roots that
 // loop around its rim and fork into the shoulders. A dark fractured stone
 // socket makes the nucleus appear genuinely inset instead of a badge.
 let shell=[[-1.03,7.23],[-.94,7.87],[-.39,8.20],[.44,8.09],[1.08,7.69],[1.12,6.91],[.61,6.16],[-.29,6.02],[-.92,6.50]];
 m.relief(shell,2.40,.74,[0,5]);
 let gem=[[-.69,7.28],[-.43,7.75],[.02,8.00],[.58,7.64],[.72,7.08],[.28,6.43],[-.28,6.55],[-.63,6.90]];
 const gemPeak=[.06,2.98,7.22];
 for(let i=0;i<gem.length;i++){let j=(i+1)%gem.length;m.tri([gem[i][0],2.48,gem[i][1]],[gem[j][0],2.48,gem[j][1]],gemPeak,[11,12,13,12,11,12,13,12][i]);}
 // A thick contorted branch grows from the pelvis and curves around each side
 // of the core, then tapers or merges into the shoulders. All forks attach
 // at actual root coordinates; no cross-shaped straight pasted planks.
 const L=[[-.45,.77,4.27],[-1.51,1.60,5.10],[-1.61,2.18,6.06],[-1.24,2.63,6.83],[-1.32,2.73,7.52],[-1.83,2.32,8.15],[-2.50,1.36,8.72],[-3.17,.15,9.01]];
 m.branch(L,[.37,.46,.40,.35,.30,.35,.42,.21],root,8);
 const R=[[.47,.82,4.47],[1.33,1.66,5.25],[1.68,2.12,6.08],[1.40,2.68,6.67],[1.39,2.86,7.38],[1.78,2.39,7.98],[2.35,1.70,8.65],[3.17,.66,9.38]];
 m.branch(R,[.38,.45,.37,.36,.31,.34,.40,.23],root,8);
 m.branch([L[2],[-.88,2.62,6.17],[-.30,2.66,5.94],[.50,2.58,6.06],R[2]],[.24,.22,.26,.23,.15],root,7);
 m.branch([L[4],[-.70,2.72,7.96],[-.05,2.82,8.22],[.64,2.67,8.07],R[5]],[.18,.23,.23,.17,.11],root,7);
 m.branch([L[1],[-2.27,1.82,5.35],[-2.88,1.11,5.95],[-3.69,.93,6.32]],[.34,.28,.22,.065],root,7);
 m.branch([R[1],[2.04,1.77,5.10],[2.78,1.05,5.47],[3.56,.52,6.15]],[.32,.26,.19,.07],root,7);
 m.branch([L[5],[-2.01,2.78,7.77],[-2.38,2.99,7.08],[-2.76,2.30,6.62]],[.16,.20,.14,.04],root,6);
 m.branch([R[4],[1.97,2.65,7.22],[2.40,2.53,7.00],[2.77,2.13,7.18]],[.19,.20,.13,.045],root,6);
 // Head is sunk between asymmetric shoulders, leaning forward like a weathered
 // ancestral mask. Irregular jaw and cheeks, separate recessed eye sockets,
 // and a strong expressive brow (not an even helmet visor).
 m.rock([-.03,.43,9.20],[2.84,2.72,1.50],3,[.68,1,.87,.57],[.1,.50],ROCK,8);
 m.rock([.04,.89,10.45],[2.94,2.80,2.72],6,[.63,.91,1,.61],[.33,.46],MOSS,9);
 m.rock([-.13,1.44,9.48],[2.35,1.99,1.27],5,[.53,.94,1,.65],[-.22,.47],ROCK,8);
 // Broad, separate cheeks/temple stones are irregular natural recess shape.
 m.rock([-1.00,1.86,10.00],[.98,1.20,1.38],4,[.55,1,.83,.45],[-.35,.20],ROCK,7);
 m.rock([1.02,1.78,9.93],[1.10,1.10,1.54],9,[.69,.93,1,.39],[.44,.22],MOSS,7);
 // Deep dark eye sockets and short, uneven green eyes inside them.
 m.relief([[-1.10,10.67],[-.78,10.84],[-.31,10.68],[-.22,10.37],[-.54,10.21],[-1.04,10.30]],2.23,.37,[0,5]);
 m.relief([[.22,10.48],[.59,10.77],[1.14,10.70],[1.09,10.27],[.60,10.16],[.33,10.28]],2.25,.39,[0,5]);
 m.relief([[-.96,10.59],[-.42,10.47],[-.48,10.31],[-.89,10.37]],2.31,.13,[13,11]);
 m.relief([[.40,10.44],[.94,10.56],[.88,10.34],[.51,10.30]],2.32,.13,[13,11]);
 // Carved stone brows protrude from the rough skull as asymmetrical wedges.
 m.relief([[-1.27,10.97],[-.93,11.14],[-.53,10.95],[-.20,10.79],[-.27,10.55],[-1.10,10.77]],2.36,.48,[2,5]);
 m.relief([[.23,10.83],[.65,11.10],[1.28,10.91],[1.12,10.69],[.62,10.83],[.31,10.57]],2.39,.48,[2,5]);
 // Tapered prominent bridge of nose and wide carved jaw.
 m.rock([.05,2.07,10.04],[.71,1.29,1.23],2,[.80,1,.71,.45],[.13,.44],ROCK,7);
 m.relief([[-.86,9.79],[-.46,9.92],[.33,9.87],[.76,9.76],[.63,9.39],[-.57,9.27],[-.83,9.44]],2.30,.42,[0,5]);
 m.rock([-.17,2.03,9.25],[1.96,1.20,.67],9,[.53,1,.94,.77],[-.12,.25],ROCK,8);
 m.rock([-.47,2.25,9.67],[.36,.34,.36],3,[.52,1,.88,.68],[.1,.1],ROCK,6);
 m.rock([.40,2.26,9.63],[.30,.33,.31],5,[.68,1,.84,.58],[.1,.1],ROCK,6);
 // A little ancestral ochre marking in an abstract stair motif. Weathering
 // chips on it prevent the face reading as uniform metal visor.
 m.relief([[-.43,11.38],[.51,11.40],[.47,11.19],[.08,11.17],[.06,10.99],[-.25,10.98],[-.24,11.19],[-.43,11.17]],2.06,.10,[14,5]);
 m.relief([[-1.13,10.02],[-.84,10.03],[-.89,9.84],[-1.09,9.78]],2.15,.07,[14,5]);
 // LEFT: massive uneven shoulder and almost floor-scraping fist. The arm
 // is built from different boulder profiles, tied by a substantial root braid.
 m.rock([-3.28,-.57,9.18],[4.05,4.52,3.18],8,[.62,.93,1,.62],[-.63,-.40],ROCK,9);
 m.rock([-4.40,-.04,7.08],[2.83,3.35,3.28],3,[.56,1,.92,.59],[-.67,.41],MOSS,8);
 m.rock([-5.02,.62,4.90],[3.45,3.45,3.74],8,[.61,.97,1,.71],[-.57,.24],ROCK,9);
 m.rock([-5.08,1.21,2.96],[3.22,3.38,2.24],2,[.71,1,.83,.54],[-.28,.42],MOSS,8);
 for(let [x,y,z,seed] of [[-6.09,2.26,2.36,3],[-5.25,2.65,2.24,5],[-4.48,2.55,2.37,8]])m.rock([x,y,z],[1.08,1.59,1.27],seed,[.63,1,.88,.53],[-.16,.28],ROCK,7);
 m.rock([-3.94,2.08,3.08],[1.30,1.58,1.55],6,[.53,1,.83,.55],[.4,.28],ROCK,7);
 let La=[[-2.07,-1.51,8.95],[-3.22,-1.95,9.38],[-4.40,-1.49,8.82],[-4.83,-.33,8.15],[-4.57,1.34,7.36],[-4.78,1.94,6.14],[-5.50,1.51,5.24],[-6.23,.83,4.16],[-6.03,1.89,3.04]];
 m.branch(La,[.49,.57,.49,.46,.46,.41,.43,.38,.07],root,8);
 m.branch([La[3],[-5.52,.21,7.35],[-5.60,.80,6.35],[-5.44,1.52,5.27]],[.34,.37,.27,.23],root,7);
 m.branch([La[5],[-4.26,2.07,5.18],[-4.29,2.74,4.26],[-4.68,2.56,3.42]],[.28,.33,.30,.05],root,7);
 m.branch([La[7],[-6.06,-.29,3.67],[-5.57,-.77,3.13],[-5.17,-.41,2.47]],[.28,.32,.21,.055],root,7);
 // RIGHT: high broken-mesa shoulder, shorter bent arm with knuckles
 // forward. The left/right silhouettes are deliberately unlike each other.
 m.rock([3.07,-.51,9.45],[3.72,3.83,3.49],5,[.74,.93,1,.49],[.60,-.34],MOSS,8);
 m.rock([3.90,.14,7.63],[2.68,3.18,3.03],2,[.70,1,.85,.51],[.41,.39],ROCK,7);
 m.rock([4.76,1.08,5.91],[3.14,3.52,3.25],4,[.61,.95,1,.57],[.45,.65],MOSS,9);
 m.rock([5.18,2.02,4.44],[3.28,3.70,2.31],7,[.70,1,.87,.49],[.30,.29],ROCK,8);
 for(let [x,y,z,seed] of [[4.24,3.28,4.11,2],[5.17,3.56,4.0,8],[6.02,3.18,4.10,6]])m.rock([x,y,z],[1.09,1.46,1.23],seed,[.61,1,.88,.56],[.12,.40],ROCK,7);
 m.rock([3.93,2.67,4.92],[1.27,1.48,1.42],3,[.56,1,.89,.46],[-.23,.37],ROCK,7);
 let Ra=[[1.99,-1.38,9.40],[3.03,-1.79,10.01],[4.31,-.98,9.45],[4.74,.56,8.54],[4.56,1.78,7.53],[5.19,2.44,6.46],[5.87,2.41,5.54],[5.98,3.31,4.82]];
 m.branch(Ra,[.49,.52,.52,.46,.39,.46,.34,.055],root,8);
 m.branch([Ra[3],[5.45,.19,7.53],[5.68,.80,6.66],[5.37,1.81,5.71]],[.33,.37,.29,.11],root,7);
 m.branch([Ra[5],[4.58,2.78,5.97],[4.41,3.51,5.16],[4.62,3.59,4.51]],[.27,.32,.24,.055],root,7);
 m.branch([Ra[6],[6.51,1.72,5.36],[6.58,2.44,4.79],[6.19,2.79,4.10]],[.24,.23,.19,.05],root,7);
 // Ancient root trunk arches around the enormous back, anchoring stones
 // down into the hips and up through both shoulders. Fanning branches are
 // structural and visually continue into their smaller tendrils.
 let spine=[[.13,-.95,3.21],[.32,-2.02,4.65],[-.28,-2.62,6.08],[-.40,-2.78,7.59],[-.12,-2.63,8.93],[-.52,-2.13,10.22],[-1.12,-1.37,11.45],[-1.86,-.29,12.23],[-2.57,.00,12.36]];
 m.branch(spine,[.63,.76,.83,.83,.72,.59,.43,.25,.055],root,9);
 m.branch([spine[3],[-1.61,-2.95,8.32],[-2.61,-2.29,9.12],[-3.58,-1.88,10.35],[-4.13,-1.15,11.55],[-4.90,-.55,11.80]],[.57,.58,.49,.39,.25,.045],root,8);
 m.branch([spine[4],[1.55,-2.83,9.42],[2.75,-2.15,10.03],[3.89,-1.48,10.89],[4.32,-.34,11.82],[4.86,.17,11.53]],[.62,.55,.49,.34,.23,.045],root,8);
 m.branch([spine[2],[-1.70,-2.40,5.44],[-2.11,-1.66,4.56],[-2.28,-.80,3.64]],[.48,.43,.31,.09],root,7);
 m.branch([spine[2],[1.29,-2.32,5.38],[2.04,-1.54,4.63],[2.22,-.93,3.78]],[.44,.43,.33,.07],root,7);
 m.branch([spine[6],[-.57,-.68,11.65],[.05,.24,11.88],[.32,.79,12.04]],[.25,.23,.13,.035],root,7);
 // Sparse leaf clusters emerge from actual branch forks; weathered green-gray
 // moss pads partially coat rock joints, never an ornamental forest on its back.
 for(let [a,ends] of [
  [[-1.86,-.29,12.23],[[-2.88,.09,12.79],[-1.46,.54,12.89],[-2.51,-.83,12.63]]],
  [[-4.13,-1.15,11.55],[[-5.37,-.28,12.04],[-4.28,-2.10,12.02],[-3.80,-.06,12.36]]],
  [[4.32,-.34,11.82],[[5.36,.46,12.20],[4.29,-1.63,12.39],[3.72,.62,12.59]]],
  [[-2.50,1.36,8.72],[[-2.95,2.18,9.32],[-1.93,2.03,9.34]]],
  [[2.35,1.70,8.65],[[3.04,2.48,9.21],[1.86,2.45,9.22]]],
  [[-2.09,1.65,1.13],[[-3.06,2.19,1.64],[-2.16,2.46,1.77]]],
  [[2.32,1.79,1.09],[[3.53,1.88,1.60],[2.22,2.62,1.69]]]
 ])for(let b of ends)m.leaf(a,b,.27,[0,1,0],10);
 for(let [x,y,z,w,l,h,seed] of [[-3.47,.37,10.42,1.16,.80,.32,5],[3.50,.20,10.64,1.18,.82,.25,4],[-1.41,1.77,8.38,.79,.48,.22,3],[1.79,1.59,8.29,.85,.51,.26,8],[-5.16,1.39,5.98,.78,.52,.29,7],[5.27,1.80,6.90,1.02,.55,.27,2],[-1.56,1.63,4.73,.81,.57,.21,6],[2.04,-1.47,8.84,1.09,.65,.27,1]]){
   m.rock([x,y,z],[w,l,h],seed,[.54,.96,.82,.49],[.12,.08],[9,10,3,10,9],7);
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
