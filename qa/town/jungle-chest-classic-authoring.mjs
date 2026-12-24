/* Native chest concept authoring. Preserve the original SoulFu CHESTNRM
 * shape, skeletal binding, triangle order and lighting artwork exactly;
 * only change the base-material layer's UV references to the corresponding
 * original painted shadow-map triangles. The color underpainting is drawn
 * separately as an authored SVG, never modifying the original raster.
 */
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
function classicChest(original){const src=new Uint8Array(original),d=new DataView(src.buffer),base=new Uint8Array(src),tint=new Uint8Array(src);let i=12;const nv=d.getUint16(i),nu=d.getUint16(i+2);i+=8+nv*9+nu*4;const layers=[];for(let l=0;l<4;l++){let start=i,m=src[i++];if(!m){layers.push({start,mode:0});continue}let flag=i,n=d.getUint16(i+2);i+=4;let rows=[];for(let k=0;k<n;k++){let row=[];for(let j=0;j<3;j++){row.push({vertex:d.getUint16(i),uv:d.getUint16(i+2),offset:i+2});i+=4}rows.push(row)}layers.push({start,mode:m,flag,rows})}
 let key=t=>t.map(x=>x.vertex).sort((a,b)=>a-b).join(",");let shadow=new Map(layers[1].rows.map(r=>[key(r),r]));
 let dd=new DataView(base.buffer);
 // Keep original geometry/triangle order, all original UV values and shadow
 // artwork, only address the corresponding native shadow-map UV for the
 // independently authored color underpainting in the base layer.
 base[layers[0].flag]=16;
 tint[layers[0].flag]=26;
 for(let row of layers[0].rows){let r=shadow.get(key(row));if(!r)throw Error("base face has no exact shadow face");for(let v of row){let match=r.find(q=>q.vertex===v.vertex);if(!match)throw Error("vertex");dd.setUint16(v.offset,match.uv)}}
 return {paint:base,tint}
}
const datadir=process.argv[2]||'datadir',out=process.argv[3]||'chest-classic-output';
mkdirSync(out,{recursive:true});
const m=classicChest(readFileSync(join(datadir,'CHESTNRM.DDD')));
writeFileSync(join(out,'ELCHEST.DDD'),m.paint);
writeFileSync(join(out,'ELCHREF.DDD'),m.tint);
const svg="<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"64\" height=\"64\" viewBox=\"0 0 64 64\">\n<defs>\n <linearGradient id=\"wood\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\".28\"><stop stop-color=\"#c09a5b\"/><stop offset=\".25\" stop-color=\"#d8ad6a\"/><stop offset=\".55\" stop-color=\"#e5b978\"/><stop offset=\".82\" stop-color=\"#caa061\"/><stop offset=\"1\" stop-color=\"#b98b4a\"/></linearGradient>\n <pattern id=\"vine\" x=\"0\" y=\"0\" width=\"7\" height=\"12\" patternUnits=\"userSpaceOnUse\">\n  <rect width=\"7\" height=\"12\" fill=\"#3e4227\"/>\n  <!-- Hand-painted overlapping vegetal fibres, two paths crossing like a plait. -->\n  <path d=\"M-1,-1 Q2,1 4,4 Q6,7 8,8 L7,11 Q4,10 2,7 Q0,4 -1,3 Z\" fill=\"#8d8e50\" stroke=\"#333a23\" stroke-width=\".67\" stroke-linejoin=\"round\"/>\n  <path d=\"M8,-1 Q5,1 2,4 Q0,7 -1,8 L0,11 Q3,10 5,7 Q7,4 8,3 Z\" fill=\"#a39556\" stroke=\"#3d3b22\" stroke-width=\".65\" stroke-linejoin=\"round\"/>\n  <path d=\"M-1,9 Q2,11 4,14 Q6,17 8,18 L7,21 Q4,20 2,17 Q0,14 -1,13Z\" fill=\"#8d8e50\" stroke=\"#333a23\" stroke-width=\".67\" stroke-linejoin=\"round\"/>\n  <path d=\"M8,9 Q5,11 2,14 Q0,17 -1,18 L0,21 Q3,20 5,17 Q7,14 8,13Z\" fill=\"#a39556\" stroke=\"#3d3b22\" stroke-width=\".65\" stroke-linejoin=\"round\"/>\n  <path d=\"M1.1,1.0 Q4.1,3.4 5.9,6.4 M5.8,1.4 Q3.3,3.1 1.1,6.0\" fill=\"none\" stroke=\"#c2ad6d\" stroke-width=\".65\" stroke-linecap=\"round\" opacity=\".8\"/>\n </pattern>\n <radialGradient id=\"interior\" cx=\".5\" cy=\".44\" r=\".7\"><stop stop-color=\"#c09654\"/><stop offset=\".55\" stop-color=\"#aa7c43\"/><stop offset=\"1\" stop-color=\"#8a602e\"/></radialGradient>\n <radialGradient id=\"side\" cx=\".42\" cy=\".45\" r=\".74\"><stop stop-color=\"#d6ab67\"/><stop offset=\".48\" stop-color=\"#c19452\"/><stop offset=\"1\" stop-color=\"#99703a\"/></radialGradient>\n</defs>\n<!-- Canonical MPSHADCH painted shadow remains a separate original native layer.\n     This independently authored diffuse underpainting follows that texture's\n     existing atlas: long planks, woven dark plant-fibre edge strips and end panels. -->\n<rect width=\"64\" height=\"64\" fill=\"url(#wood)\"/>\n<g><rect x=\"0\" y=\"0\" width=\"6.8\" height=\"64\" fill=\"url(#vine)\"/><path d=\"M.35 0V64 M6.45 0V64\" stroke=\"#343923\" stroke-width=\".7\" fill=\"none\"/></g>\n<g transform=\"translate(32.3 0) scale(1.1 1)\"><rect width=\"7\" height=\"64\" fill=\"url(#vine)\"/><path d=\"M.35 0V64 M6.65 0V64\" stroke=\"#343923\" stroke-width=\".7\" fill=\"none\"/></g>\n<rect x=\"40\" y=\"0\" width=\"24\" height=\"28\" fill=\"url(#interior)\"/>\n<rect x=\"40\" y=\"28\" width=\"24\" height=\"36\" fill=\"url(#side)\"/>\n<!-- Subtle broad, softly varied wooden plank glazes under the real original ink lines. -->\n<path d=\"M8,4 Q20,5 31,3 L31,7 Q18,9 8,7Z\" fill=\"#f1c482\" opacity=\".17\"/>\n<path d=\"M8,19 Q20,17 31,19 L31,22 Q19,24 8,21Z\" fill=\"#9b6e35\" opacity=\".18\"/>\n<path d=\"M8,35 Q20,34 31,36 L31,40 Q17,41 8,39Z\" fill=\"#f1c482\" opacity=\".17\"/>\n<path d=\"M8,52 Q17,50 31,51 L31,55 Q19,56 8,55Z\" fill=\"#90612e\" opacity=\".14\"/>\n</svg>";
const path=join(out,'ELCHMAT.svg'),png=join(out,'ELCHMAT.png');
writeFileSync(path,svg);
execFileSync('inkscape',[path,'--export-type=png','--export-width=64','--export-height=64','--export-filename='+png]);
execFileSync('magick',[png,'-alpha','remove','-alpha','off','-sampling-factor','4:4:4','-quality','95',join(out,'ELCHMAT.JPG')]);
