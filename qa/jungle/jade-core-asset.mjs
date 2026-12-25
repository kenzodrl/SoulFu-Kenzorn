import fs from 'node:fs';
function jadeCore(){
  // Faceted low-poly jade stone, painted with the approved guardian atlas.
  // Native DDD only; no bitmap/audio generation or gameplay code.
  const v=[],uv=[],tris=[],unit=8/20000,N=8,TAU=2*Math.PI;
  const q=(x,y,z)=>{v.push([Math.round(x/unit),Math.round(y/unit),Math.round(z/unit)]);return v.length-1};
  const bottom=q(0,0,.035),rings=[];
  for(const [r,z] of [[.29,.15],[.57,.44],[.43,.88]]){
    let ring=[];for(let i=0;i<N;i++){
      const a=TAU*i/N+Math.PI/8, rr=r*(1+.045*Math.sin(i*2.7));
      ring.push(q(rr*Math.cos(a),rr*Math.sin(a),z+(i%2?.014:-.014)));
    }rings.push(ring)
  }
  const tip=q(.015,-.012,1.24);
  function u(col,shade,s,t){let j=col*3+shade,cx=(j%16)*16+8,cy=Math.floor(j/16)*16+8;let p=[cx+s,cy+t],k=uv.findIndex(x=>x[0]===p[0]&&x[1]===p[1]);if(k<0){uv.push(p);k=uv.length-1}return k}
  function tri(a,b,c,col,shade){
    let A=v[a],B=v[b],C=v[c],d=B.map((x,i)=>x-A[i]),e=C.map((x,i)=>x-A[i]);
    let n=[d[1]*e[2]-d[2]*e[1],d[2]*e[0]-d[0]*e[2],d[0]*e[1]-d[1]*e[0]];
    let cc=A.map((x,i)=>(x+B[i]+C[i])/3-(i===2?.58/unit:0));
    if(n.reduce((z,x,i)=>z+x*cc[i],0)<0)[b,c]=[c,b];
    tris.push([[a,u(col,shade,-4,4)],[b,u(col,shade,4,3)],[c,u(col,shade,0,-4)]]);
  }
  for(let i=0;i<N;i++){
    let j=(i+1)%N,shade=(i===1||i===2)?2:(i===5||i===6?0:1);
    tri(bottom,rings[0][i],rings[0][j],5,shade);
    for(let r=0;r<2;r++){
      let col=r===0?5:4;
      tri(rings[r][i],rings[r][j],rings[r+1][j],col,shade);
      tri(rings[r][i],rings[r+1][j],rings[r+1][i],col,shade);
    }
    tri(rings[2][i],rings[2][j],tip,4,shade);
  }
  const out=[],b=x=>out.push(x&255),w=x=>{b(x>>8);b(x)};
  w(8);w(49151);b(0);b(1);w(2);for(let j=0;j<4;j++)b(0);
  w(v.length);w(uv.length);w(2);w(1);
  for(const p of v){p.forEach(w);b(0);b(0);b(127)}
  for(const p of uv)p.forEach(w);
  b(1);b(16);b(255);w(tris.length);for(const t of tris)for(const p of t)p.forEach(w);
  b(0);b(0);b(0);b(5);b(5);b(0);w(0);w(1);
  for(const action of [0,1]){
    b(action);b(0);b(0);w(0);w(0);
    w(0);w(-32767);w(0);
    w(0);w(0);w(2500);w(0);w(0);w(0);
    for(let j=0;j<4;j++)b(0);
  }
  return new Uint8Array(out);
}

if(!process.argv[2])throw Error('output DDD path required');
fs.writeFileSync(process.argv[2],jadeCore());
