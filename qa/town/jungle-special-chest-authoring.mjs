/* Forest special treasure chest - exact original CHESTSPC mesh,
 * original shadow, silver lock and native rig; only the authored color
 * underpainting uses existing UV references of the shadow triangles.
 * No game logic or map assignment. */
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
const datadir=process.argv[2]||'datadir',out=process.argv[3]||'special-chest-concept-output';
mkdirSync(out,{recursive:true});
const m=classicChest(readFileSync(join(datadir,'CHESTSPC.DDD')));
writeFileSync(join(out,'ELCHSPC.DDD'),m.paint);
const svg="<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"64\" height=\"64\" viewBox=\"0 0 64 64\">\n<defs>\n <radialGradient id=\"jade\" cx=\".45\" cy=\".36\" r=\".85\"><stop stop-color=\"#bfd0a1\"/><stop offset=\".40\" stop-color=\"#98b68d\"/><stop offset=\".72\" stop-color=\"#789579\"/><stop offset=\"1\" stop-color=\"#536f58\"/></radialGradient>\n <linearGradient id=\"metal\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\"0\"><stop stop-color=\"#77643f\"/><stop offset=\".22\" stop-color=\"#b5a176\"/><stop offset=\".5\" stop-color=\"#d7c58b\"/><stop offset=\".8\" stop-color=\"#a99a67\"/><stop offset=\"1\" stop-color=\"#6c5e35\"/></linearGradient>\n <radialGradient id=\"inside\" cx=\".5\" cy=\".44\" r=\".76\"><stop stop-color=\"#9c754c\"/><stop offset=\".55\" stop-color=\"#755335\"/><stop offset=\"1\" stop-color=\"#503823\"/></radialGradient>\n <radialGradient id=\"side\" cx=\".45\" cy=\".4\" r=\".8\"><stop stop-color=\"#a8bc96\"/><stop offset=\".5\" stop-color=\"#829b77\"/><stop offset=\"1\" stop-color=\"#596e56\"/></radialGradient>\n</defs>\n<!-- Authorial color underpainting for the original MPSHADBX painted mask.\n     Retain its actual ink lines, silver special lock and matching vault silhouette. -->\n<rect width=\"64\" height=\"64\" fill=\"url(#jade)\"/>\n<rect x=\"0\" y=\"0\" width=\"6.4\" height=\"64\" fill=\"#7b7052\"/>\n<rect x=\"6.4\" y=\"0\" width=\"5.5\" height=\"64\" fill=\"url(#metal)\"/>\n<rect x=\"28.2\" y=\"0\" width=\"6.2\" height=\"64\" fill=\"url(#metal)\"/>\n<rect x=\"34.4\" y=\"0\" width=\"5.6\" height=\"64\" fill=\"#7f7354\"/>\n<rect x=\"40\" y=\"0\" width=\"24\" height=\"28\" fill=\"url(#inside)\"/>\n<rect x=\"40\" y=\"28\" width=\"24\" height=\"36\" fill=\"url(#side)\"/>\n<!-- Modest carved lozenge/leaf seals. Dark inset with a restrained painted bevel. -->\n<g stroke-linejoin=\"round\" stroke-linecap=\"round\">\n <path d=\"M20,13 L24.8,18 L20,23 L15.2,18 Z\" fill=\"#57745c\" stroke=\"#4a6048\" stroke-width=\".85\"/>\n <path d=\"M20,14.5 L23.4,18 L20,21.5 L16.6,18Z\" fill=\"#b0c698\" stroke=\"#91a97f\" stroke-width=\".52\"/>\n <path d=\"M20,15.1 Q23.1,17.5 20,21 Q17.3,19 20,15.1Z\" fill=\"#6e916c\" stroke=\"#587658\" stroke-width=\".46\"/>\n <path d=\"M20,38 L24.8,43 L20,48 L15.2,43 Z\" fill=\"#57745c\" stroke=\"#4a6048\" stroke-width=\".85\"/>\n <path d=\"M20,39.5 L23.4,43 L20,46.5 L16.6,43Z\" fill=\"#b0c698\" stroke=\"#91a97f\" stroke-width=\".52\"/>\n <path d=\"M20,40.1 Q23.1,42.5 20,46 Q17.3,44 20,40.1Z\" fill=\"#6e916c\" stroke=\"#587658\" stroke-width=\".46\"/>\n <path d=\"M52,39 L57,45 L52,51 L47,45Z\" fill=\"none\" stroke=\"#526a51\" stroke-width=\".95\"/>\n <path d=\"M52,41 Q56,44 52,49 Q48,46 52,41Z\" fill=\"#8fae82\" stroke=\"#6c8b66\" stroke-width=\".55\"/>\n</g>\n</svg>";
const path=join(out,'ELSPMAT.svg'),png=join(out,'ELSPMAT.png');
writeFileSync(path,svg);execFileSync('inkscape',[path,'--export-type=png','--export-width=64','--export-height=64','--export-filename='+png]);
execFileSync('magick',[png,'-alpha','remove','-alpha','off','-sampling-factor','4:4:4','-quality','95',join(out,'ELSPMAT.JPG')]);
