from pathlib import Path
p=Path('tools/asset-pipeline/native/preview.c');s=p.read_text()
anchor='static void sf_preview(void) {'
assert s.count(anchor)==1
s=s.replace(anchor,Path('qa/desert-mummy/scene.h').read_text()+'\n'+anchor,1)
anchor='        } else if(sscanf(line,"bosstrial %d %d %15s %1023s",'
assert s.count(anchor)==1
s=s.replace(anchor,'        } else if(sscanf(line,"mummystage %1023s",word[0])==1) {\n            mummy_stage(word[0]);\n'+anchor,1)
p.write_text(s)
