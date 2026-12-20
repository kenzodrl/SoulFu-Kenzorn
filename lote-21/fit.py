"""Install G'nome geometry on the existing renderer, after the progression pass."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lote-19'))
from forge import attach,parts
from hats import HATS,GLASS,hat
from weapons import hand,flask,burner_socket
from vehicles import tank_body,turret,copter,hog,engine,repeater
data=Path(sys.argv[1])/'datadir'

def replace(name,old,new):
    p=data/(name+'.SRC')
    s=p.read_text('latin1')
    assert s.count(old)==1,(name,old)
    p.write_text(s.replace(old,new),'latin1')

def between(name,start,stop,new):
    s=(data/(name+'.SRC')).read_text('latin1')
    a=s.index(start)
    b=s.index(stop,a+len(start))
    replace(name,s[a:b],new)

def mount(slot,model,indent=4,materials=('DSTEEL','GOLD','DBRONZE','NCYAN')):
    args=[model+'.RDY']+[v+'.RGB' for v in materials]
    lines=[]
    for i,arg in enumerate(args):
        key='FILE' if i==0 else 'TEX'+str(i-1)
        field='MODEL_'+slot+'_'+key if slot!='grip' else 'grip+'+str(i*4)
        lines.append(' '*indent+f'ModelAssign(self+{field}, "FILE:{arg}")')
    field='MODEL_'+slot+'_COLOR' if slot!='grip' else 'grip+20'
    lines.append(' '*indent+f'ModelAssign(self+{field}, WHITE)')
    return '\n'.join(lines)+'\n'

for i,name in enumerate(HATS,1):
    attach(data,'PLRHAT1',name,lambda frame:hat(i))
for base,name,builder,uv in [
    ('TANKE','KZBOILER',tank_body,1),('TANKETOP','KZSIEGE',turret,None),
    ('TANKEGON','KZRECON',lambda pose:turret(pose,True),None),
    ('COPTER','KZSKIFF',copter,1),('HHOGBODY','KZBOAR',hog,None),
    ('HHOGNGIN','KZSTEAM',engine,None),('MINIGON','KZBOLT',repeater,None),
    ('FLAMERB','KZFLASK',flask,None)]:
    attach(data,base,name,builder,uv)
for model in ['KZPISTOL','KZFIRE','KZSNIPER','KZBAZOOK']:
    raw=hand(model)
    original=(data/'GONNE.DDD').read_bytes()
    assert raw[-87:]==original[-87:] and raw[:12]==original[:12]
    if model=='KZFIRE':
        raw=burner_socket(raw,(data/'FLAMER.DDD').read_bytes())
    assert len(list(parts(raw)))==3
    (data/(model+'.DDD')).write_bytes(raw)

# Keep the player's own head, expression and hair color. Occupy the hair
# slot only while a learned, eligible workshop design is selected.
between('CPLAYER','  // Give the character a head...', '  if(helm_type >= ITEM_HELM_1',
        '  // Give the character a head...\n')
cap='  if(self.class == CLASS_GNOME)\n    hat_type = KZGEAR.Hat(self)\n'
for i,(name,light) in enumerate(zip(HATS,GLASS),1):
    cap+=f'    if(hat_type == {i})\n'+mount('HAIR',name,6,('DSTEEL','GOLD','DBRONZE',light))
between('CPLAYER','  if(self.class == CLASS_GNOME)\n    if(KZGEAR.Hat(self) == 1)','  // Give the character a chest and arms...',cap+'\n')
# Attach a pressure hull only to allied and neutral machines. Keep enemy colors.
block='  if(!impish)\n'+mount('BASE','KZBOILER',4,('DSTEEL','BRONZE','TANKE','NCYAN'))
block+='    if(subtype == 0)\n'+mount('MOUTH','KZSIEGE',6)+'    else\n'+mount('MOUTH','KZRECON',6,('DSTEEL','GOLD','DGOLD','NCYAN'))
replace('CTANKE','  // Impish Tanke',block+'\n  // Impish Tanke')
between('CCOPTER','  ModelAssign(self+MODEL_BASE_FILE, "FILE:COPTER.RDY")','//-----------------------------------------------------------------------',mount('BASE','KZSKIFF',2,('DSTEEL','GOLD','DUCTFAN','NCYAN'))+'\n')
between('CMINIGON','  ModelAssign(self+MODEL_BASE_FILE, "FILE:MINIGON.RDY")','//-----------------------------------------------------------------------',mount('BASE','KZBOLT',2)+'\n')
replace('CKART','  ModelAssign(self+MODEL_MOUTH_FILE, "FILE:KARTTIRE.RDY")',
        '  if(subtype == 1)\n'+mount('CHEST','KZBOAR',4,('DSTEEL','GOLD','WOODSHIN','NCYAN'))+mount('PADS','KZSTEAM')+
        '    tire_color = "FILE:DSTEEL.RGB"\n    hubcap_color = "FILE:GOLD.RGB"\n  ModelAssign(self+MODEL_MOUTH_FILE, "FILE:KARTTIRE.RDY")')
guns=''
for weapon,name in [('ITEM_GONNE','KZPISTOL'),('132','KZSNIPER'),('133','KZBAZOOK')]:
    guns+=f'    if(self.eqright == {weapon} && self.class == CLASS_GNOME)\n'+mount('grip',name,6)
between('IGONNE','    if(self.eqright == 132)','//-----------------------------------------------------------------------',guns+'\n')
burner=('DSTEEL','BRONZE','DGOLD','NYELLOW')
for old,name in [('FLAMER','KZFIRE'),('FLAMERB','KZFLASK')]:
    start='    ModelAssign(self+grip, "FILE:'+old+'.RDY")'
    text=(data/'IFLAMER.SRC').read_text('latin1').split(start)[1].split('\n\n')[0]
    replace('IFLAMER',start+text,start+text+'\n    if(self.class == CLASS_GNOME)\n'+mount('grip',name,6,burner))

# Assign each design its own inventory or radial selection art. Leave
# all shared suit, helmet and elemental overlays available to other items.
for i,element in [(15,'OICE'),(16,'OFIRE')]:
    replace('ITEMREG',f'"FILE:=IGONNE.RGB", "FILE:={element}.RGB"',f'"FILE:=KI{i}.RGB", NULL')
for i,name in enumerate(['ITINKER','IAMMO','IGONNE','IGRON','IFLAMER']):
    replace('ITEMREG',f'FILE:={name}.RGB',f'FILE:=KI{i}.RGB')
icons=''.join(f'          if(expression == {i})\n            child.image = "FILE:=KB{n}.RGB"\n'
              for i,n in enumerate([0,9,10,11,12,13,14,15,16]))
between('ITINKER','          child.image = "FILE:=ITINKER.RGB"','          return TRUE',icons)
for i,name in enumerate(['AMM','GON','GRO','FLA','TAN','HOG','REC','COP'],1):
    replace('ITINKER',f'FILE:=TINK{name}.RGB',f'FILE:=KB{i}.RGB')
for script,number in [('PGRON',3),('PGONNE',17)]:
    replace(script,'FILE:=GRON0.RGB',f'FILE:=KP{number}.RGB')
