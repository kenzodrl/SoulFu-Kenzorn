import {readFileSync,writeFileSync} from 'node:fs';
/* Forest-only shadows: preserve every byte of the native mesh, UVs,
 * animation frame, rig and action data except shadow table/layer records.
 * SHADOW.TXT index0 = original SHADCIR.RGB, index1 = SHADBOX.RGB. */
const settings={
 ELCRATE:[1.65,1.70,155],ELBARREL:[1.42,1.47,148],ELCLAY:[1.23,1.23,132],ELURN:[1.10,1.13,132],
 ELCHEST:[1.60,1.60,152],ELCHSPC:[1.55,1.60,152],ELCHBASE:[1.60,1.60,152],
 ELCRATBK:[1.58,1.45,106],ELBARBK:[1.55,1.40,106],ELCLAYBK:[1.20,1.20,94],ELURNBK:[1.20,1.20,94],ELCHSTBK:[1.48,1.42,105]
};
function fix(raw,name){
 let [rx,ry,alpha]=settings[name],out=Uint8Array.from(raw),d=new DataView(out.buffer),p=0;
 const u8=()=>d.getUint8(p++),u16=()=>{let v=d.getUint16(p);p+=2;return v};
 let scale=u16(),flags=u16(),pad=u8(),ns=u8(),nf=u16(),unit=scale/20000;
 let tex=[u8(),u8(),u8(),u8()];if(tex[0]!==1)throw Error(name+" was expected to inherit SHADBOX");
 out[8]=0;let sh=[];
 for(let s=0;s<ns;s++){let nv=u16(),nt=u16(),nj=u16(),nb=u16();p+=nv*9+nt*4;for(let i=0;i<4;i++){let mode=u8();if(mode){p+=2;let n=u16();p+=n*12}}p+=nj+nb*5;sh.push({nj,nb})}
 let before=[];
 for(let i=0;i<nf;i++){p+=2;let b=u8();p+=4+sh[b].nb*6+sh[b].nj*6;
  for(let l=0;l<4;l++){let at=p,a=u8();if(!a)continue;if(l!==0)throw Error(name+" unexpected active shadow layer");
   let q=Array.from({length:4},(_,k)=>[d.getInt16(p+k*4)*unit,d.getInt16(p+k*4+2)*unit]);
   const cx=q.reduce((s,x)=>s+x[0],0)/4,cy=q.reduce((s,x)=>s+x[1],0)/4;
   const hx=Math.max(...q.map(x=>Math.abs(x[0]-cx))),hy=Math.max(...q.map(x=>Math.abs(x[1]-cy)));
   // Preserve original animated shadow centroid/skew but adapt the extent
   // to the actual object. Keep alpha variation if a source frame fades.
   let base=name==="ELCHBASE"||name==="ELCHEST"||name==="ELCHSPC"?192:240;
   out[at]=Math.max(1,Math.min(255,Math.round(a*alpha/base)));
   for(let k=0;k<4;k++){d.setInt16(p+k*4,Math.round((cx+(q[k][0]-cx)*rx/hx)/unit));d.setInt16(p+k*4+2,Math.round((cy+(q[k][1]-cy)*ry/hy)/unit));}
   if(i===0)before={sourceAlpha:a,sourceTexture:tex[0],sourceExtent:[hx*2,hy*2],targetAlpha:out[at],targetTexture:0,targetExtent:[rx*2,ry*2]};
   p+=16;
  }}
 if(p!==raw.length||out.length!==raw.length)throw Error("native frame parse "+name);
 return {data:out,report:{name,frames:nf,...before}}
}

const result=fix(readFileSync(process.argv[2]),process.argv[3]);writeFileSync(process.argv[4],result.data);console.log(JSON.stringify(result.report));
