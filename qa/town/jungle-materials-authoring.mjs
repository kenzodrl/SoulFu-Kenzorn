/* Vector-native authoring reference for SoulFu jungle material artwork.
 * No bitmap input: independently drawn repeating vector motifs, sampled palette
 * from the previously approved authored materials. Output is the canonical JPG
 * exported from these SVGs at 128x128 by ImageMagick (not at game runtime).
 * Keep approved ELRGRASS/ELRNAT and silhouettes/UVs untouched.
 */
import { mkdirSync, writeFileSync, unlinkSync } from 'node:fs';
import { join } from 'node:path';
import { execFileSync } from 'node:child_process';
const SIZE=128;
const out=process.argv[2]||'material-output';
mkdirSync(out,{recursive:true});
const random=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
const c=(rgb)=>'#'+rgb.map(x=>Math.round(Math.max(0,Math.min(255,x))).toString(16).padStart(2,'0')).join('');
const shift=(rgb,d)=>rgb.map(x=>x+d);
const mix=(a,b,v)=>a.map((x,i)=>x+(b[i]-x)*v);
const choose=(a,r)=>a[Math.floor(r()*a.length)];
const f=x=>Number(x.toFixed(2));
function path(points, round=.22) {
 const n=points.length, near=(p,q,t)=>[p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t];
 let d='';
 for(let i=0;i<n;i++){
  const p=points[i], a=near(p,points[(i+n-1)%n],round), b=near(p,points[(i+1)%n],round);
  d+=(i?'L':'M')+f(a[0])+' '+f(a[1])+' Q'+f(p[0])+' '+f(p[1])+' '+f(b[0])+' '+f(b[1])+' ';
 }
 return d+'Z';
}
function poly(points,color,stroke='none',width=1,round=.22) { return `<path d="${path(points,round)}" fill="${color}" stroke="${stroke}" stroke-width="${width}" stroke-linejoin="round"/>`; }
function line(points,color,width=1,opacity=1){return `<polyline points="${points.map(p=>p.map(f).join(',')).join(' ')}" fill="none" stroke="${color}" stroke-linecap="round" stroke-linejoin="round" stroke-width="${width}" opacity="${opacity}"/>`;}
function wrap(s){let a='';for(const x of [-128,0,128])for(const y of [-128,0,128])a+=`<g transform="translate(${x} ${y})">${s}</g>`;return a;}
function oval(x,y,rx,ry,r,n=8){return Array.from({length:n},(_,i)=>{const a=i*2*Math.PI/n, v=.86+r()*.22;return[x+Math.cos(a)*rx*v,y+Math.sin(a)*ry*v]});}
function stoneFace(points,face,dark,highlight,shadow,detail=1) {
 const n=points.length;
 let b=poly(points,c(face),c(dark),1.35,.2);
 // The light follows the same top-left direction in every repeating tile.
 let cx=points.reduce((s,p)=>s+p[0],0)/n,cy=points.reduce((s,p)=>s+p[1],0)/n;
 let inset=points.map(p=>[cx+(p[0]-cx)*.82,cy+(p[1]-cy)*.82]);
 // Angled polygon bevel; visible but not glossy or photoreal.
 let top=inset.filter(p=>p[1]<cy+.2);
 if(top.length>1)b+=line(top.sort((a,b)=>a[0]-b[0]),c(highlight),detail,.66);
 let bot=inset.filter(p=>p[1]>cy+.2);
 if(bot.length>1)b+=line(bot.sort((a,b)=>a[0]-b[0]),c(shadow),detail,.63);
 return b;
}
function dirtPath() {
 const r=random(63527), bg=[95,73,43];let s='';
 // Limited broad bound-earth color variation, no photographic granular layer.
 for(let i=0;i<22;i++){
  let x=r()*128,y=r()*128, rx=5+r()*11,ry=3+r()*5, delta=choose([-8,-4,4,8],r);
  s+=wrap(poly(oval(x,y,rx,ry,r,7),c(shift(bg,delta)),'none',1,.32));
 }
 // Broadly separated, individually drawn natural pebbles on compacted soil.
 const pts=[];
 for(let i=0;i<395&&pts.length<72;i++){
  let x=r()*128,y=r()*128,rx=1.7+r()*2.6,ry=1.35+r()*2.15;
  if(pts.some(p=>Math.hypot(Math.min(Math.abs(x-p.x),128-Math.abs(x-p.x)),Math.min(Math.abs(y-p.y),128-Math.abs(y-p.y)))<rx+p.rx+.65))continue;
  pts.push({x,y,rx,ry});
  let color=choose([[127,99,58],[112,87,50],[138,108,65],[100,77,46],[120,96,58]],r);
  s+=wrap(stoneFace(oval(x,y,rx,ry,r,7),color,[66,48,29],shift(color,25),shift(color,-19),.65));
 }
 return [bg,s];
}
function cut(poly, nx, ny, limit) {
 let out=[];
 for(let i=0;i<poly.length;i++){
  let a=poly[i],b=poly[(i+1)%poly.length],da=a[0]*nx+a[1]*ny-limit,db=b[0]*nx+b[1]*ny-limit;
  if(da<=0)out.push(a);
  if((da<0)!=(db<0)){let t=da/(da-db);out.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]);}
 }
 return out;
}
function paving(){
 const r=random(431887),bg=[57,58,40],palette=[[102,101,73],[123,119,86],[98,100,70],[130,125,91],[95,100,69],[110,110,78],[119,118,84]];
 let s='',n=10, step=128/n, sites=[];
 for(let j=0;j<n;j++)for(let i=0;i<n;i++)
  sites.push({x:(i+.5)*step+(r()-.5)*step*.70,y:(j+.5)*step+(r()-.5)*step*.68, color:shift(choose(palette,r),Math.round(r()*14)-7)});
 for(const a of sites){
  let p=[[a.x-step*2,a.y-step*2],[a.x+step*2,a.y-step*2],[a.x+step*2,a.y+step*2],[a.x-step*2,a.y+step*2]];
  for(const b of sites)for(const ox of [-128,0,128])for(const oy of [-128,0,128]){
   const dx=b.x+ox-a.x,dy=b.y+oy-a.y;
   if(dx*dx+dy*dy<.01||Math.abs(dx)>step*3||Math.abs(dy)>step*3)continue;
   p=cut(p,dx,dy,a.x*dx+a.y*dy+(dx*dx+dy*dy)/2);
  }
  let shrink=.875+r()*.055;
  p=p.map(b=>[a.x+(b[0]-a.x)*shrink,a.y+(b[1]-a.y)*shrink]);
  let block=poly(p,c(a.color),c([52,52,35]),.78,.28);
  // Hand-painted bevel top and bottom; a smaller inlaid plane adds volume.
  let top=p.filter(q=>q[1]<a.y-.8).sort((x,y)=>x[0]-y[0]).map(q=>[a.x+(q[0]-a.x)*.83,a.y+(q[1]-a.y)*.80]);
  let bottom=p.filter(q=>q[1]>a.y+.8).sort((x,y)=>x[0]-y[0]).map(q=>[a.x+(q[0]-a.x)*.86,a.y+(q[1]-a.y)*.84]);
  if(top.length>1)block+=line(top,c(shift(a.color,36)),1.1,.72);
  if(bottom.length>1)block+=line(bottom,c(shift(a.color,-27)),.85,.80);
  s+=wrap(block);
 }
 return [bg,s];
}
function masonry(theme){
 const r=random(1283),bg=theme.mortar;let s='';
 let rows=8, h=128/rows;
 // Equal wrapped widths each row; randomized joints are offset with alternating stagger.
 for(let j=0;j<rows;j++){
  const n=6, raw=Array.from({length:n},()=>12+r()*16), total=raw.reduce((a,b)=>a+b,0);
  let x=(j%2)*10+r()*6, y=j*h;
  for(let i=0;i<n;i++){
   let w=128*raw[i]/total, l=x+.65, t=y+.56, rr=x+w-.65, bb=y+h-.56;
   let points=[[l+1.4+r()*1.6,t+.15],[l+w*.52,t+(r()-.45)*1.25],[rr-1.2-r()*1.9,t+(r()-.5)*1.1],[rr-.15,t+2.3],[rr+(r()-.5)*.7,t+h*.55],[rr-.4,bb-1.8],[rr-2.1,bb],[l+w*.47,bb+(r()-.5)*.95],[l+1.8,bb-.1],[l+.05,bb-2.1],[l+(r()-.5)*.5,t+h*.51],[l+.3,t+2.0]];
   let face=shift(choose(theme.colors,r),Math.round(r()*14)-7);
   let block=poly(points,c(face),c(theme.seam),.82,.25);
   // Large faceted top plane and lower material bevel, without pixel noise.
   block+=poly([[l+2,t+2],[rr-2.3,t+1.5],[rr-3.2,t+3.8],[l+3.0,t+4.2]],c(shift(face,18)),'none',1,.23);
   block+=poly([[l+2.2,bb-3.6],[rr-2.4,bb-3.1],[rr-3,bb-1.2],[l+3,bb-1.1]],c(shift(face,-16)),'none',1,.2);
   block+=line([[l+2.3,bb-3],[l+1.8,t+3],[l+3.5,t+1.9],[rr-3,t+2]],c(shift(face,27)),1.00,.78);
   block+=line([[l+3,bb-1.8],[rr-3,bb-1.7],[rr-1.8,bb-3.5],[rr-1.6,t+3.6]],c(shift(face,-23)),.85,.77);
   if((i+j*2)%4===2||theme.moss&&r()<.57){
    const px=l+2+r()*Math.max(4,w*.25),py=(j%2)?bb-3.5:t+2.8;
    const p=[[px,py],[px+w*.2,py-1.3],[px+w*.34,py+.8],[px+w*.31,py+3.2],[px+w*.08,py+2.1]];
    block+=poly(p,c(mix(face,theme.green,.45)),'none',1,.28);
   }
   s+=wrap(block); x+=w;
  }
 }
 return [bg,s];
}
const themes={
 ELRSTONE:{mortar:[75,68,49],seam:[65,58,42],colors:[[126,117,87],[137,126,93],[117,110,83],[145,134,97],[129,120,91]],green:[86,104,57],moss:false},
 ELRMOSS:{mortar:[51,61,35],seam:[42,54,31],colors:[[87,101,60],[96,108,65],[80,95,55],[106,119,73],[91,104,60]],green:[63,88,37],moss:true},
 ELRCAP:{mortar:[81,78,53],seam:[70,68,47],colors:[[139,132,99],[149,143,107],[125,124,93],[159,149,113],[134,131,98]],green:[85,104,60],moss:false},
};
function emit(name, [bg,s]) {
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128"><rect width="128" height="128" fill="${c(bg)}"/>${s}</svg>\n`;
 const input=join(out,name+'.svg'), output=join(out,name+'.JPG');
 writeFileSync(input,svg);
 const png=join(out,name+'.png'); execFileSync('inkscape',[input,'--export-type=png','--export-width=128','--export-height=128','--export-filename='+png]); execFileSync('magick',[png,'-alpha','remove','-alpha','off','-sampling-factor','4:4:4','-quality','95',output]);unlinkSync(png);
}
emit('ELRPATH',dirtPath());emit('ELRPAVE',paving());
for(const [name,style] of Object.entries(themes))emit(name,masonry(style));
