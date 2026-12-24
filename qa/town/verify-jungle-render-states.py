from pathlib import Path
import sys
p=Path(sys.argv[1])
expected_z=[[3.14453125,4.02734375,1.83984375,5.57421875,2.29296875],[-0.18359375,0.17578125,0.30859375,6.14453125,9.24609375],[0.90234375,1.25,2.2890625,0.265625],[-0.0625,0.4375,0.34765625,5.4453125,0.3515625]]
for label,stem,monsters,doors in [('canopy','JUNGLE00',5,3),('terraces','JUNGLE01',5,3),('river','JUNGLE02',4,2),('temple','JUNGLE03',5,3)]:
 lines=(p/label/(stem+'-game.state')).read_text().splitlines()
 assert 'skybox 2' in lines,(stem,'native skybox selector')
 chars=[l for l in lines if l.startswith('character ')];enemy=[l for l in chars if l.split()[1] in ('CSNAKE','CGRUBBUG','CTRANCH','CBAT','CROACHIE')]
 gate=[l for l in chars if l.split()[1]=='CDOOR']
 assert len(enemy)==monsters,(stem,enemy)
 assert len(gate)==doors,(stem,gate)
 assert all(abs(float(l.split()[5])-.2)<1.0 for l in gate),(stem,gate)
 assert all(-1.5<float(l.split()[5])<12.0 for l in enemy),(stem,enemy)
 q=int(stem[-1])
 assert all(abs(float(l.split()[5])-expected_z[q][int(l.split()[-1])])<1.0 for l in enemy),(stem,enemy,expected_z[q])
 print(stem, str(len(enemy))+' actual native enemies',str(len(gate))+' door actors')
 for l in gate:print(l)

assert 'skybox 2' in (p/'city'/'ELFTWN0-game.state').read_text().splitlines()
