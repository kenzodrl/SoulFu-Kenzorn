function roomInfo(a){
 let d=new DataView(a.buffer),offsets=Array.from({length:14},(_,i)=>d.getUint32(40+4*i)),p=offsets[0]+2;
 let V=Array.from({length:d.getUint16(offsets[0])},(_,i)=>[d.getInt16(p+6*i)/256,d.getInt16(p+6*i+2)/256,d.getInt16(p+6*i+4)/256]);
 p=offsets[2];let T=Array.from({length:32},()=>[]);for(let s=0;s<32;s++){let n=d.getUint16(p);p+=2;for(let i=0;i<n;i++){T[s].push([d.getUint16(p),d.getUint16(p+4),d.getUint16(p+8)]);p+=12}}
 let f=offsets[4],flags=Array.from(a.slice(f,f+32)),names=Array.from({length:32},(_,i)=>String.fromCharCode(...a.slice(f+32+i*8,f+40+i*8)).replace(/\0/g,""));
 p=offsets[3];let nw=d.getUint16(p);p+=2;let walls=[];for(let i=0;i<nw;i++,p+=3)walls.push([V[d.getUint16(p)],d.getUint8(p+2)]);
 p=offsets[6];let n=a[p];p+=2;let way=[];for(let i=0;i<n;i++,p+=4)way.push([d.getInt16(p)/256,d.getInt16(p+2)/256]);p+=n*n;let nl=d.getUint16(p);p+=2;let links=[];for(let i=0;i<nl;i++,p+=2)links.push([way[a[p]],way[a[p+1]]]);
 p=offsets[9];let g=d.getUint16(p);p+=2;let groups=[];for(let i=0;i<g;i++){let n=d.getUint16(p);p+=2;let o=[];for(let j=0;j<n;j++,p+=22)o.push({name:String.fromCharCode(...a.slice(p,p+13)).split("\0")[0],detail:a[p+13],team:a[p+14],facing:a[p+15],pos:[d.getInt16(p+16)/256,d.getInt16(p+18)/256,d.getInt16(p+20)/256]});groups.push(o)}
 if(p!==a.length)throw Error("room structure");
 return {a,d,offsets,V,T,flags,names,walls,way,links,groups,water:a[34]*100/255-50}
}
function dist(x,y,a,b){let dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/Math.max(.001,dx*dx+dy*dy)));return Math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)}

// Only object records change. Keep prior loot/trap byte offsets unchanged.
function apply(a,room){
 const r=roomInfo(a),n=r.groups[0].length,oldn=room.originalMobs;
 if(room.points.length<oldn||r.groups.length!==1||r.groups[0].slice(0,oldn).some(x=>!x.team))throw Error("unexpected approved room record topology");
 const o=new Uint8Array(a.length+(room.points.length-oldn)*22);o.set(a);const d=new DataView(o.buffer);d.setUint16(r.offsets[9]+2,n+room.points.length-oldn);
 for(let p of room.points){let at=r.offsets[9]+4+22*p.recordIndex;o.fill(0,at,at+22);for(let i=0;i<p.name.length;i++)o[at+i]=p.name.charCodeAt(i);o[at+13]=p.detail;o[at+14]=p.activeCombat?1:0;o[at+15]=p.facing;for(let i=0;i<3;i++)d.setInt16(at+16+2*i,Math.round(p.pos[i]*256));}
 return o;
}
import {readFileSync,writeFileSync} from 'node:fs';
let [src,dst,stem,plan]=process.argv.slice(2);
if(src===dst)throw Error('must use separate inputs');
let room=JSON.parse(readFileSync(plan)).rooms.find(r=>r.stem===stem);
writeFileSync(dst,apply(Uint8Array.from(readFileSync(src)),room));
