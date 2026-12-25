from pathlib import Path
p=Path('tools/asset-pipeline/native/preview.c');s=p.read_text()
a='static void sf_preview(void) {'
assert s.count(a)==1
s=s.replace(a,Path('qa/desert-sand-spirit/scene.h').read_text()+'\n'+a,1)
b='        } else if(sscanf(line,"bosstrial %d %d %15s %1023s",'
assert s.count(b)==1
s=s.replace(b,'        } else if(sscanf(line,"spiritstage %1023s",word[0])==1) {\n            spirit_stage(word[0]);\n'+b,1)
p.write_text(s)
