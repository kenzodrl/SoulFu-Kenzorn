from pathlib import Path
import sys
p=Path(sys.argv[1])
expected_z=[[1.125,1.078,0.281,1.52,0.367],[0.02,0.18,0.254,2.645,2.645],[0.559,0.512,0.949,0.262],[0.035,-0.027,-0.047,2.645,0.504]]
for label,stem,monsters,doors in [('canopy','JUNGLE00',5,3),('terraces','JUNGLE01',5,3),('river','JUNGLE02',4,2),('temple','JUNGLE03',5,3)]:
 lines=(p/label/(stem+'-game.state')).read_text().splitlines()
 assert 'skybox 2' in lines,(stem,'native skybox selector')
 chars=[l for l in lines if l.startswith('character ')];enemy=[l for l in chars if l.split()[1] in ('CSNAKE','CGRUBBUG','CTRANCH','CBAT','CROACHIE')]
 gate=[l for l in chars if l.split()[1]=='CDOOR']
 assert len(enemy)==monsters,(stem,enemy)
 assert len(gate)==doors,(stem,gate)
 assert all(abs(float(l.split()[5])-.2)<1.0 for l in gate),(stem,gate)
 assert all(float(l.split()[5])<5.0 for l in enemy),(stem,enemy)
 q=int(stem[-1])
 assert all(abs(float(l.split()[5])-expected_z[q][int(l.split()[-1])])<.70 for l in enemy),(stem,enemy,expected_z[q])
 print(stem, str(len(enemy))+' actual native enemies',str(len(gate))+' door actors')
 for l in gate:print(l)

assert 'skybox 2' in (p/'city'/'ELFTWN0-game.state').read_text().splitlines()
