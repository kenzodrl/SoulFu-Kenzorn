import {readFileSync,writeFileSync} from 'node:fs';
/* Native visual-only Ancient Root Guardian: exact approved boulders, UVs and
 * textures; articulated boulders remain rigid, only root tendons blend.
 * Porc gait and Skulton overhead contact supply native cadence references.
 * No damage/AI/events or persistent encounter. */
function author(raw,parts,porc,skul){
 const U=.0006, dv=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
 const nv=dv.getUint16(12),nu=dv.getUint16(14);if(nv!==3751)throw Error("approved model required");
 const v=Array.from({length:nv},(_,i)=>[0,1,2].map(k=>dv.getInt16(20+i*9+k*2)*U));
 let rigStart=20+nv*9+nu*4;for(let i=0;i<4;i++){let mode=raw[rigStart++];if(mode)rigStart+=4+dv.getUint16(rigStart+2)*12}
 const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,k)=>a.map(x=>x*k),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-9,norm(a))),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],clip=(x,a,b)=>Math.max(a,Math.min(x,b)),smooth=t=>{t=clip(t,0,1);return t*t*(3-2*t)},lerp=(a,b,t)=>add(mul(a,1-t),mul(b,t));
 const I=[[1,0,0],[0,1,0],[0,0,1]], mv=(M,v)=>M.map(r=>dot(r,v)),mm=(A,B)=>A.map(r=>[0,1,2].map(j=>r.reduce((s,x,k)=>s+x*B[k][j],0)));
 const rx=a=>{let c=Math.cos(a),s=Math.sin(a);return [[1,0,0],[0,c,-s],[0,s,c]]},ry=a=>{let c=Math.cos(a),s=Math.sin(a);return [[c,0,s],[0,1,0],[-s,0,c]]},rz=a=>{let c=Math.cos(a),s=Math.sin(a);return [[c,-s,0],[s,c,0],[0,0,1]]};
 const R=(x=0,y=0,z=0)=>mm(rz(z),mm(ry(y),rx(x)));
 function align(a,b){a=unit(a);b=unit(b);let c=dot(a,b),w=cross(a,b);if(c<-.9999){let z=unit(cross(a,Math.abs(a[0])<.85?[1,0,0]:[0,1,0]));return I.map((r,i)=>r.map((x,j)=>2*z[i]*z[j]-x))}let K=[[0,-w[2],w[1]],[w[2],0,-w[0]],[-w[1],w[0],0]],K2=mm(K,K);return I.map((r,i)=>r.map((x,j)=>x+K[i][j]+K2[i][j]/(1+c)))}
 const front=(a,b,f)=>{let d=unit(sub(b,a));return unit(sub(f,mul(d,dot(f,d))))};
 const B=[
 [[0,-.18,3.65],[0,-.18,4.5],-1], // pelvis
 [[0,-.35,4.35],[0,-.4,8.85],0], // trunk
 [[0,.42,9.17],[0,.79,11.2],1], // mask
 [[-3.28,-.57,9.18],[-4.58,.12,6.65],1],
 [[-4.58,.12,6.65],[-5.08,1.0,3.95],3],
 [[-5.08,1.0,3.95],[-5.10,2.05,2.22],4],
 [[3.07,-.51,9.45],[4.30,.53,7.06],1],
 [[4.30,.53,7.06],[5.17,1.97,5.14],6],
 [[5.17,1.97,5.14],[5.21,3.18,4.00],7],
 [[-1.48,-.1,3.65],[-1.76,.28,1.86],0],
 [[-1.76,.28,1.86],[-1.91,.70,.82],9],
 [[-1.91,.70,.82],[-1.94,2.0,.44],10],
 [[1.61,-.1,3.72],[1.82,.28,1.88],0],
 [[1.82,.28,1.88],[2.06,.64,.86],12],
 [[2.06,.64,.86],[2.10,1.98,.43],13],
 [[-3.28,-.57,9.18],[-4.75,-.56,9.02],1], // shoulder rock
 [[3.07,-.51,9.45],[4.43,-.46,9.05],1]];
 const F=B.map(([a,b])=>front(a,b,Math.abs(unit(sub(b,a))[1])<.86?[0,1,0]:[1,0,0]));
 const binds=Array.from({length:nv},()=>[1,1,127]),owners=Array(nv).fill(-1);
 const rigid=(p,b)=>{for(let i of parts[p].ids){binds[i]=[b,b,127];owners[i]=p}};
 const band=(i,b,c,t)=>{t=smooth(t);binds[i]=t<.001?[b,b,127]:t>.999?[c,c,127]:[c,b,Math.round(127*t)]};
 const legRoot=(p,s)=>{let u=s<0?9:12,l=u+1,f=u+2;for(let i of parts[p].ids){let z=v[i][2];if(z>3.12)band(i,u,0,(z-3.12)/1.0);else if(z>2.35)binds[i]=[u,u,127];else if(z>1.35)band(i,l,u,(z-1.35)/1.0);else if(z>.53)band(i,f,l,(z-.53)/.82);else binds[i]=[f,f,127];owners[i]=p}};
 const armRoot=(p,s)=>{let u=s<0?3:6,l=u+1,h=u+2,pad=s<0?15:16,el=B[l][0][2],wr=B[h][0][2];for(let i of parts[p].ids){let [x,y,z]=v[i];if(z>8.75&&Math.abs(x)<3.3)band(i,1,pad,(Math.abs(x)-2.0)/1.3);else if(z>el+.72)binds[i]=[u,u,127];else if(z>el-.72)band(i,l,u,(z-el+.72)/1.44);else if(z>wr+.65)binds[i]=[l,l,127];else if(z>wr-.65)band(i,h,l,(z-wr+.65)/1.3);else binds[i]=[h,h,127];owners[i]=p}};
 rigid(0,0);rigid(1,9);rigid(2,12);for(let p of [3,5,6,7,98,99])rigid(p,11);for(let p of [4,8,9,10,100,101])rigid(p,14);
 for(let p=11;p<=15;p++)legRoot(p,-1);for(let p=16;p<=20;p++)legRoot(p,1);
 for(let p=21;p<=36;p++)rigid(p,1);for(let p of [29,30,79,82,83])for(let i of parts[p].ids){let z=v[i][2];if(z<5.1)band(i,0,1,(z-3.7)/1.4)}
 for(let p=37;p<=54;p++)rigid(p,2);
 for(let p of [55,102])rigid(p,15);rigid(56,3);rigid(57,4);for(let p of [58,59,60,61,62])rigid(p,5);
 for(let p=63;p<=66;p++)armRoot(p,-1);
 for(let p of [67,103])rigid(p,16);rigid(68,6);rigid(69,7);for(let p of [70,71,72,73,74])rigid(p,8);
 for(let p=75;p<=78;p++)armRoot(p,1);
 for(let p=79;p<=97;p++)if(![79,82,83].includes(p))rigid(p,1);
 for(let p of [104,105,108,109])rigid(p,1);rigid(106,4);rigid(107,7);
 function donor(bytes,act,ids){
  let d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),at=12,ns=d.getUint8(5),nf=d.getUint16(6),scale=d.getUint16(0)/20000,sh=[];
  for(let i=0;i<ns;i++){let nv=d.getUint16(at),nu=d.getUint16(at+2),nj=d.getUint16(at+4),nb=d.getUint16(at+6);at+=8+nv*9+nu*4;for(let l=0;l<4;l++){let mode=d.getUint8(at++);if(mode)at+=4+d.getUint16(at+2)*12}at+=nj+nb*5;sh.push([nj,nb])}
  let rows=[],rest=null,events=[];
  for(let i=0;i<nf;i++){let a=d.getUint8(at),ev=d.getUint8(at+1),b=d.getUint8(at+2);at+=7+sh[b][1]*6;let j=Array.from({length:sh[b][0]},(_,k)=>[0,1,2].map(c=>d.getInt16(at+6*k+2*c)*scale));at+=sh[b][0]*6;for(let l=0;l<4;l++)if(d.getUint8(at++))at+=16;if(a===1&&!rest)rest=j;if(a===act){rows.push(ids.map(k=>j[k]));events.push(ev)}}
  return {rows:rows.map(r=>r.map((p,i)=>sub(p,rest[ids[i]]))),events}
 }
 const gait=donor(porc,2,[2,8,9,14,15]),strike=donor(skul,11,[4]);if(gait.rows.length!==24||strike.rows.length!==49||!(strike.events[17]&8))throw Error("native donor changed");
 const sample=(rows,t)=>{let s=clip(t,0,rows.length-1),i=Math.floor(s),j=Math.min(i+1,rows.length-1);return rows[i].map((v,k)=>lerp(v,rows[j][k],s-i))};
 const defs={idle:[1,24],walk:[2,48],slam:[10,64],sweep:[11,54],hurt:[3,24],collapse:[6,64],ko:[7,1],awaken:[31,96],stomp:[15,54]};
 let frames=[],report={parts:parts.length,vertices:nv,bones:B.length,rigid_vertices:binds.filter(x=>x[0]===x[1]).length,donor_porc_frames:24,donor_skulton_contact:17,actions:[]};
 const solve=(a,c,L1,L2,pole)=>{let d=unit(sub(c,a)),dist=clip(norm(sub(c,a)),Math.abs(L1-L2)+.004,L1+L2-.004);c=add(a,mul(d,dist));let x=(L1*L1-L2*L2+dist*dist)/(2*dist),height=Math.sqrt(Math.max(0,L1*L1-x*x)),g=sub(pole,mul(d,dot(pole,d)));return [add(add(a,mul(d,x)),mul(unit(g),height)),c]};
 const keys=(t,a)=>{for(let i=1;i<a.length;i++)if(t<=a[i][0]){let q=smooth((t-a[i-1][0])/(a[i][0]-a[i-1][0]));return a[i][1].map((x,j)=>a[i-1][1][j]+q*(x-a[i-1][1][j]))}return a.at(-1)[1]};
 function transform(kind,t,n){
  let q=n>1?t/(n-1):1, P=[],T=[],pitch=0,yaw=0,roll=0,drop=0,dy=0,dx=0,head=0,left=null,right=null,handL=0,handR=0,twL=0,twR=0,open=0,death=0,feet=[0,0],lift=[0,0],footx=[0,0];
  if(kind==="walk"){
   let d=sample(gait.rows,(t*24/n)%24);dx=d[0][0]*.46;drop=-.19+d[0][2]*.46;pitch=-.035;yaw=(d[2][1]-d[1][1])*.085;feet=[d[1][1]*1.22,d[2][1]*1.22];lift=[Math.max(0,d[1][2]-.02)*.8,Math.max(0,d[2][2]-.02)*.8];left=add(B[5][0],[d[3][0]*.1,d[3][1]*.64,d[3][2]*.36]);right=add(B[8][0],[d[4][0]*.1,d[4][1]*.64,d[4][2]*.36])
  }else if(kind==="slam"){
   // Long native-style windup, Skulton reference contact at frame 17/49.
   // The boss telegraph is longer: hold both stones overhead before a hard plunge.
   let a=keys(q,[[0,[0,0,0,0,0]],[.22,[.10,-.06,.55,.1,0]],[.45,[.14,-.16,1,0,0]],[.54,[.14,-.16,1,0,0]],[.69,[-.62,-.82,0,1,.6]],[.77,[-.57,-.78,0,1,.6]],[1,[0,0,0,0,0]]]);
   [pitch,drop,open,death,dy]=a;let native=sample(strike.rows,q*48)[0];head=-pitch*.24;
   left=lerp(B[5][0],[-3.9,1.45,14.15],open);right=lerp(B[8][0],[3.7,1.2,14.15],open);
   left=lerp(left,[-4.25,4.0,2.0],death);right=lerp(right,[3.85,4.2,3.05],death);
   handL=2.54*open-.12*death;handR=2.54*open-.12*death;twL=.12*open;twR=-.12*open;
   dy+=native[1]*.035
  }else if(kind==="sweep"){
   let a=keys(q,[[0,[0,0,0,0,0,0]],[.24,[.02,-.40,-.05,0,1,0]],[.40,[-.08,-.55,-.15,0,1,0]],[.58,[-.20,.48,-.35,.18,0,1]],[.70,[-.12,.43,-.25,.12,0,.8]],[1,[0,0,0,0,0,0]]]);
   let wind,hit;[pitch,yaw,drop,dy,wind,hit]=a;head=-pitch*.3;right=lerp(B[8][0],[7.05,1.85,7.7],wind);right=lerp(right,[.3,6.35,6.65],hit);handR=1.23*(wind+hit);twR=-.7*wind+.77*hit;left=lerp(B[5][0],[-4.65,2.3,5.3],wind+hit*.68);handL=.55*wind+.23*hit
  }else if(kind==="stomp"){
   // A foot clearly leaves the floor, weight over planted left foot,
   // deliberate telegraph, downward right-heel contact and recovery.
   let a=keys(q,[[0,[0,0,0,0,0,0,0]],[.22,[-.40,-.08,.055,-.10,.66,.22,.28]],[.44,[-.52,-.14,.10,-.15,1.68,.60,.80]],[.53,[-.52,-.14,.10,-.15,1.68,.60,.80]],[.66,[-.20,-.43,-.14,-.075,0,.55,.18]],[.74,[-.16,-.35,-.10,-.04,0,.55,.10]],[1,[0,0,0,0,0,0,0]]]);
   let balance;[dx,drop,pitch,roll,lift[1],feet[1],balance]=a;footx[1]=.14*balance;head=-pitch*.35;
   left=lerp(B[5][0],[-5.85,1.25,5.2],balance);right=lerp(B[8][0],[5.95,1.6,6.35],balance);handL=.40*balance;handR=.43*balance;
  }else if(kind==="hurt"){
   let h=Math.sin(Math.PI*q);pitch=.19*h;yaw=-.14*h;drop=-.10*h;dy=-.30*h;head=.12*h;
   left=lerp(B[5][0],[-5.4,2.2,4.7],h);right=lerp(B[8][0],[5.9,1.8,5.8],h);handL=.28*h;handR=.25*h
  }else if(kind==="collapse"||kind==="ko"){
   death=kind==="ko"?1:smooth(q);pitch=.13*Math.sin(Math.PI*death);drop=-.40*death;dy=-.5*death;head=-.20*death;
   left=lerp(B[5][0],[-6.0,1.5,4.2],death);right=lerp(B[8][0],[6.2,1.0,5.2],death);handL=.25*death;handR=.24*death
  }else if(kind==="awaken"){
   let a=keys(q,[[0,[-.68,-.62,-.40,0,1]],[.16,[-.68,-.62,-.40,0,1]],[.35,[-.48,-.50,-.31,0,.7]],[.62,[-.10,-.10,.05,.35,0]],[.80,[.10,.02,.10,.65,0]],[1,[0,0,0,0,0]]]);
   let slump;[pitch,drop,head,open,slump]=a;
   left=lerp(B[5][0],[-4.8,3.5,2.25],slump);right=lerp(B[8][0],[4.5,3.2,3.05],slump);
   left=lerp(left,[-5.9,1.7,6.0],open);right=lerp(right,[5.9,1.8,7.0],open);handL=.56*open;handR=.62*open;twL=-.20*open;twR=.20*open
  }else if(kind==="idle"){pitch=.014*Math.sin(q*2*Math.PI);head=-pitch*.4}
  // pelvis translation, rigid chest/face. Protect actual rest exactly.
  let pelvis=B[0][0],p0=add(pelvis,[dx,dy,drop]),pelR=R(0,0,yaw*.35),bodyR=R(pitch,roll,yaw);
  const bone=(b,rot,origin,target)=>{P[b]=add(target,mv(rot,sub(B[b][0],origin)));T[b]=rot};
  bone(0,pelR,pelvis,p0);bone(1,bodyR,pelvis,p0);
  const body=p=>add(p0,mv(bodyR,sub(p,pelvis)));
  const hip=p=>add(p0,mv(pelR,sub(p,pelvis)));
  bone(2,mm(bodyR,R(head)),B[2][0],body(B[2][0]));
  // Legs: fixed flat stone foot target, bent knee. No skin scaling.
  for(let i=0;i<2;i++){let u=i?12:9,l=u+1,f=u+2,H=hip(B[u][0]),K=B[l][0],A=B[f][0],L1=norm(sub(K,B[u][0])),L2=norm(sub(A,K)),tar=add(A,[footx[i],feet[i],lift[i]]);
   if(kind==="idle"){P[u]=B[u][0];P[l]=B[l][0];P[f]=B[f][0];T[u]=T[l]=T[f]=I}
   else {let [kn,ank]=solve(H,tar,L1,L2,[0,1,.08]);P[u]=H;P[l]=kn;P[f]=ank;T[u]=align(sub(K,B[u][0]),sub(kn,H));T[l]=align(sub(A,K),sub(ank,kn));T[f]=I;}
  }
  // Arms: two-bone solver and independent solid hands, shoulder pad turns
  // partway with upper arm to avoid the huge rock cutting into the head.
  for(let i=0;i<2;i++){let u=i?6:3,l=u+1,h=u+2,pad=i?16:15,S=body(B[u][0]),E=B[l][0],W=B[h][0],L1=norm(sub(E,B[u][0])),L2=norm(sub(W,E)),tar=i?right:left;
    let hand=i?handR:handL,tw=i?twR:twL;let target=tar?body(tar):body(W);
    if(kind==="slam"&&death>.2&&open<.3) target=lerp(target,tar,death);
    if(kind==="awaken"&&q<.35)target=lerp(target,tar,.45);
    let side=i?1:-1;let pole=unit(add(mv(bodyR,[side*.75,-.15,-.1]),[0,.10,0]));
    // If idle, maintain original arm chain exactly on torso.
    if(kind==="idle"||!tar){P[u]=S;P[l]=body(E);P[h]=body(W);T[u]=T[l]=T[h]=bodyR}
    else{
      for(let iteration=0;iteration<10;iteration++){
       let [el,wr]=solve(S,target,L1,L2,pole);P[u]=S;P[l]=el;P[h]=wr;T[u]=align(sub(E,B[u][0]),sub(el,S));T[l]=align(sub(W,E),sub(wr,el));T[h]=mm(bodyR,R(hand,0,tw));
       if(kind==='collapse'||kind==='ko')break;
       let lo=1e9;
       for(let j=0;j<nv;j++){let [b,c,w]=binds[j];if(b!==c||!([u,l,h].includes(b)))continue;let z=add(P[b],mv(T[b],sub(v[j],B[b][0])))[2];lo=Math.min(lo,z)}
       if(lo>=.012)break;target[2]+=(.012-lo)*1.02;
      }
    }
    P[pad]=S;let udir=unit(sub(P[l],P[u])),rest=unit(mv(bodyR,sub(E,B[u][0])));let desired=unit(lerp(rest,udir,.38));T[pad]=mm(align(rest,desired),bodyR)
  }
  if((kind==="collapse"||kind==="ko")&&death>0){let m=R(1.48*death,.16*death,0);for(let b=0;b<B.length;b++){P[b]=add(p0,mv(m,sub(P[b],p0)));T[b]=mm(m,T[b])}}
  // Pose native skinned points using exact rigid matrices; only tendons blend.
  function vertex(i){let [b,c,w]=binds[i],p=add(P[b],mv(T[b],sub(v[i],B[b][0]))),r=add(P[c],mv(T[c],sub(v[i],B[c][0])));return lerp(r,p,(w&127)/127)}
  let X=v.map((_,i)=>vertex(i)),lo=Math.min(...X.map(p=>p[2]));let correction=0;
  if(kind==="collapse"||kind==="ko")correction=.025-lo;else if(lo<.012)correction=.012-lo;
  if(correction){for(let p of P)p[2]+=correction;for(let p of X)p[2]+=correction}
  return {P,T,X,correction};
 }
 function emit(action,P,T){
  let f=[];const u16=x=>{if(!Number.isFinite(x))throw Error("nonfinite");f.push((x>>8)&255,x&255)};
  f.push(action,0,0,0,0,0,0);
  for(let b=0;b<B.length;b++){let g=mv(T[b],F[b]);for(let x of g)u16(Math.round(clip(x,-1,1)*32767))}
  for(let b=0;b<B.length;b++){let a=P[b],c=add(a,mv(T[b],sub(B[b][1],B[b][0])));for(let x of [...a,...c]){let j=Math.round(x/U);if(Math.abs(j)>32767)throw Error("bone coordinate overflow "+j);u16(j)}}
  f.push(0,0,0,0);frames.push(f)
 }
 const restP=B.map(b=>b[0].slice()),restT=B.map(()=>I);
 emit(0,restP,restT);
 for(let [name,[action,n]]of Object.entries(defs)){
  let start=frames.length,minZ=1e9,maxZ=-1e9,maxCorr=0,footBounds=[],hitBounds=[];
  for(let i=0;i<n;i++){
   let o=(name==="idle"&&i===0)?{P:restP,T:restT,X:v,correction:0}:transform(name,i,n);
   emit(action,o.P,o.T);minZ=Math.min(minZ,...o.X.map(x=>x[2]));maxZ=Math.max(maxZ,...o.X.map(x=>x[2]));maxCorr=Math.max(maxCorr,Math.abs(o.correction));
   const zOf=b=>Math.min(...o.X.filter((x,j)=>binds[j][0]===b&&binds[j][1]===b).map(p=>p[2]));
   footBounds.push([zOf(11),zOf(14)]);hitBounds.push([zOf(5),zOf(8)]);
  }
  report.actions.push({name,action,start,n,minZ,maxZ,maxCorr,footBounds,hitBounds});
 }
 let head=Array.from(raw.slice(0,rigStart));head[6]=frames.length>>8;head[7]=frames.length&255;head[16]=0;head[17]=B.length*2;head[18]=0;head[19]=B.length;
 for(let i=0;i<nv;i++){let a=20+9*i;head[a+6]=binds[i][0];head[a+7]=binds[i][1];head[a+8]=binds[i][2]}
 let out=head;for(let i=0;i<B.length*2;i++)out.push(5);
 for(let i=0;i<B.length;i++)out.push(0,0,2*i,0,2*i+1);
 for(let f of frames)out.push(...f);
 return {data:Uint8Array.from(out),report};
}

const result=author(readFileSync(process.argv[2]),JSON.parse(readFileSync("qa/jungle/root-guardian-boss-parts.json","utf8")),readFileSync("datadir/PORCANIM.DDD"),readFileSync("datadir/SKULANIM.DDD"));
writeFileSync(process.argv[3],result.data);
