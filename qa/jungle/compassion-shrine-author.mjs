// Offline native SRF authoring: one guaranteed record 0, no geometry edits.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const src=readFileSync(process.argv[2]),off=src.readUInt32BE(76);
if(src.length!==off+4||src.readUInt16BE(off)!==1||src.readUInt16BE(off+2)!==0)
  throw Error('expected exact single empty object group');
if(createHash('sha256').update(src).digest('hex')!=='b7a02c4a237a698d5d6330716cae5a18f50fd0b9345c006741349d52456fb88f')
  throw Error('unexpected source shrine');
const out=Buffer.alloc(src.length+22);src.copy(out);out.writeUInt16BE(1,off+2);
out.write('CJSHRINE.RUN',src.length,'ascii');
out[src.length+13]=244; // guaranteed, native subtype 0
out.writeInt16BE(-11*256,src.length+16);
out.writeInt16BE(12*256,src.length+18);
out.writeInt16BE(952,src.length+20); // exact stone altar top 3.6015625 + 0.1171875
writeFileSync(process.argv[3],out);
console.log(createHash('sha256').update(out).digest('hex'));
