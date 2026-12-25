from pathlib import Path
p=Path('tools/asset-pipeline/native/preview.c');s=p.read_text()
anchor='static void sf_preview(void) {'
assert s.count(anchor)==1
s=s.replace(anchor,Path('qa/desert-antlion/scene.h').read_text()+'\n'+anchor,1)
anchor='        } else if(sscanf(line,"bosstrial %d %d %15s %1023s",'
assert s.count(anchor)==1
s=s.replace(anchor,'        } else if(sscanf(line,"antlionstage %1023s",word[0])==1) {\n            antlion_stage(word[0]);\n'+anchor,1)
p.write_text(s)
