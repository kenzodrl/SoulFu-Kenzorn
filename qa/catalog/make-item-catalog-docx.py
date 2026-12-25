"""Build editable Word catalog from exact native registry and captured asset files."""
from pathlib import Path
from collections import Counter
import sys,json,io,re,hashlib,zipfile,math
from PIL import Image
from docx import Document
from docx.shared import Inches,Pt,RGBColor,Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
data=json.loads((root/'catalog.json').read_text());R={int(k):v for k,v in data['records'].items()};T=data['tiers'];selected=data['selected'];extra=data['extra']
effects=json.loads(Path('qa/catalog/item-effects-pt.json').read_text())
spell_names=['MISSILE','POISON CLOUD','ANIMATE DEAD','ENTANGLE','DISENCHANT','KNOCK','FLAME WALL','LIGHTNING BOLT','TELEPORT','ENCHANT','MAPPING','LUCK','FIREBALL','ICE BALL','LEVITATE','PETRIFY','PORTAL','DEFLECT','FIRESTORM','HASTE','INVISIBILITY','MORPH','FLAME BRAND','ICE BRAND']
def title(i):
 if 232<=i<=255:return 'SPELL ORB ('+spell_names[i-232]+')'
 return re.sub(r'\s*\(NEED .*?\)$|\s*\((EDGE|BASH|FIRE|ICE|VOLT|ACID):.*?\)$','',R[i]['name']).replace('\b','®').strip()
def type_of(i):
 r=R[i];f=r['flags']
 if 232<=i<=255:return 'Orbe mágico'
 if i in (56,60,134):return 'Arco'
 if i in (48,52):return 'Escudo'
 if f&8:return 'Elmo'
 if f&16:return 'Torso'
 if f&32:return 'Pernas'
 if i in (4,30,31,32):return 'Arma de arremesso'
 if f&1:return 'Arma corpo a corpo'
 if i in (8,33,132,133):return 'Arma do Gnome'
 if i in (1,2,3,5,6,7,135):return 'Habilidade'
 if i in (10,20):return 'Munição'
 if i in (34,35,36,37):return 'Poção'
 if i in (124,125,126,127,128,129,130,131):return 'Alimento'
 if i in range(40,45):return 'Livro'
 if i in (45,46,47):return 'Tesouro'
 return 'Utilitário'
def weight(t,i):return sum(7 if j==0 else 8 for j,x in enumerate(T[t]) if x==i)
def first(i):return next((t for t,row in enumerate(T) if i in row),6)
def req(i):
 r=R[i];s=', '.join(f'{k} {r[key]}'for k,key in [('STR','str'),('DEX','dex'),('INT','int'),('Mana máx.','mana')] if r[key])
 if i==132:s+='; Gnome, nível 6'
 if i==133:s+='; Gnome, nível 8'
 if 232<=i<=255:s+='; Priest/Druid não usam orbes legados'
 return s or 'Sem mínimo de atributo no registro'
def price(i):
 p=R[i]['price']
 return 'Não comercial (registro −1)' if p<0 else (f'{p:,}'.replace(',','.')+' moedas (valor de registro)' if p else 'Registro 0 (não equivale a venda gratuita)')
def appearances(i):
 a=[]
 for t,row in enumerate(T):
  n=row.count(i)
  if n:a.append(f'T{t+1}: {n}/32 ({100*weight(t,i)/255:.2f}%)'.replace('.',','))
 return ' • '.join(a) if a else 'Fora de RANDITEM'
def defense(i):
 names=['Corte','Impacto','Ácido','Fogo','Gelo','Voltagem','Ferimento'];r=R[i]
 return '; '.join(f'{n} {v}' for n,v in zip(names,r['defense']))
def variant(i):
 if i in (48,52) or R[i]['flags']&(8|16|32):
  return 'Defesa base: '+defense(i)+'. Versões: '+', '.join(f'{label} {defense(i+step)}' for step,label in [(1,'Magic'),(2,'Fire'),(3,'Ice')] if i+step in R)+'.'
 return ''
mana_cost={232:(1,0),233:(1,0),234:(4,2),235:(1,0),236:(0,0),237:(1,0),238:(1,0),239:(1,0),240:(1,0),241:(4,2),242:(2,0),243:(1,0),244:(2,0),245:(2,0),246:(6,4),247:(2,0),248:(6,4),249:(4,2),250:(3,0),251:(6,4),252:(6,4),253:(6,4),254:(6,4),255:(6,4)}
doc=Document();sec=doc.sections[0];sec.page_width=Mm(210);sec.page_height=Mm(297);sec.top_margin=Mm(16);sec.bottom_margin=Mm(16);sec.left_margin=Mm(15);sec.right_margin=Mm(15)
styles=doc.styles
for sty in ['Normal','Body Text']:
 styles[sty].font.name='Calibri';styles[sty].font.size=Pt(10);styles[sty].font.color.rgb=RGBColor.from_string('23352F')
 styles[sty].paragraph_format.space_after=Pt(4)
for sty,color,size in [('Title','183B2D',30),('Heading 1','183B2D',20),('Heading 2','28513D',14),('Heading 3','43634D',11)]:
 styles[sty].font.name='Calibri';styles[sty].font.color.rgb=RGBColor.from_string(color);styles[sty].font.size=Pt(size)
def fill(cell,color):
 tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement('w:shd');shd.set(qn('w:fill'),color);tcPr.append(shd)
def ptext(cell,text,bold=False,size=9,color='23352F'):
 p=cell.paragraphs[0] if not cell.paragraphs[0].text else cell.add_paragraph();p.paragraph_format.space_after=Pt(2)
 r=p.add_run(text);r.bold=bold;r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(color);return p
def label(p,text,value):
 r=p.add_run(text+' ');r.bold=True;r.font.color.rgb=RGBColor.from_string('28513D');p.add_run(value)
 p.paragraph_format.space_after=Pt(3);p.paragraph_format.line_spacing=1.0
def field(p,code):
 a=OxmlElement('w:fldSimple');a.set(qn('w:instr'),code);p._p.append(a)
hp=sec.header.paragraphs[0];hp.text='SOULFU: KENZORN   |   INVENTÁRIO DE REFERÊNCIA';hp.runs[0].font.size=Pt(8);hp.runs[0].font.color.rgb=RGBColor.from_string('52705F')
fp=sec.footer.paragraphs[0];fp.alignment=WD_ALIGN_PARAGRAPH.RIGHT;fp.add_run('Catálogo técnico • revisão 546be277  |  ');field(fp,'PAGE')
doc.add_heading('Catálogo visual de itens',0)
doc.add_paragraph('SoulFu: Kenzorn • seis níveis de sorteio',style='Subtitle')
doc.add_paragraph('Referência para análise de lacunas de equipamento, progressão, arte e futuras adições.')
doc.add_heading('Cobertura',1)
doc.add_paragraph('75 itens distintos em 192 posições (6 × 32), mais 21 registros-base fora da tabela. Ícones originais de inventário; modelos de equipamento capturados diretamente no motor do jogo com um CPLAYER real. Nomes em inglês e explicações em português. Variantes elementais agrupadas, não contadas como novos itens.')
doc.add_heading('Como ler',1)
doc.add_paragraph('Tier é a faixa de sorteio de RANDOM.Treasure, não uma exigência de nível. Cada ficha indica a primeira faixa em que aparece, todas as aparições seguintes e a frequência de seleção antes dos encantamentos. STR = força, DEX = destreza, INT = inteligência. Mana máx. é o mínimo registrado; custo de conjuração pode ser diferente. A defesa é a contribuição numérica do item, não uma porcentagem.')
doc.add_paragraph('O peso nominal é a multiplicidade/32. O código usa RollDice(1,255)&31: posição 0 recebe 7 resultados, as outras recebem 8; exibimos o peso matemático entre os 255 resultados possíveis (antes da escolha de variante). Isso não é a probabilidade de encontrar o item numa sala/campanha inteira.')
doc.add_paragraph('Dano informado é bruto do script/tooltip, antes de defesa, bloqueio, crítico, Luck, equipe e condição do alvo. Valores variáveis não são convertidos em DPS. Quando o item é apenas sprite/efeito, a ficha não inventa um modelo tridimensional. Valores de preço são da registry, não garantem venda em uma loja.')
doc.add_heading('Mapa do documento',1)
for t in range(6):
 doc.add_paragraph(f'Tier {t+1}: {len(set(T[t]))} itens distintos na tabela; {sum(first(i)==t for i in set(T[t]))} fichas novas.',style='List Bullet')
doc.add_paragraph(f'Itens fora do sorteio: {len(extra)} fichas de referência. Regras de variantes e fontes no final.',style='List Bullet')
# Exact ordered slot table plus aggregate counts. One tier per page.
for t,row in enumerate(T):
 doc.add_page_break();doc.add_heading(f'Índice de sorteio • Tier {t+1}',1)
 doc.add_paragraph('32 posições; ordem real do RANDITEM.DAT. O número é o ID nativo do registro. Uma ficha por item, no primeiro Tier onde aparece.')
 tab=doc.add_table(rows=4,cols=8);tab.alignment=WD_TABLE_ALIGNMENT.CENTER;tab.style='Table Grid'
 for j,i in enumerate(row):
  c=tab.cell(j//8,j%8);fill(c,'E5EEE7' if j==0 else 'F4F7F3');p=ptext(c,f'{j:02d}  ·  #{i}',True,8);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 counts=Counter(row);tab=doc.add_table(rows=1,cols=5);tab.style='Light Shading Accent 3';tab.alignment=WD_TABLE_ALIGNMENT.CENTER
 for c,v in zip(tab.rows[0].cells,['ID','Nome no jogo','Slots','Peso exato','Ficha']):ptext(c,v,True,9)
 for i,n in sorted(counts.items(),key=lambda x:(-x[1],x[0])):
  cells=tab.add_row().cells
  for c,v in zip(cells,[str(i),title(i),str(n),f'{weight(t,i)}/255 = {weight(t,i)/255*100:.2f}%'.replace('.',','),f'T{first(i)+1}']):ptext(c,v,False,8)
# Fichas
def add_img(cell,path,width,model=False):
 p=cell.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 if model:
  im=Image.open(path).convert('RGB')
  # Native image only; crop surrounding room to emphasize central actor, without changing visual assets.
  w,h=im.size;im=im.crop((int(w*.12),int(h*.12),int(w*.88),int(h*.88)))
  buf=io.BytesIO();im.save(buf,'PNG');buf.seek(0);p.add_run().add_picture(buf,width=Inches(width))
 else:p.add_run().add_picture(str(path),width=Inches(width))
def card(i):
 r=R[i];tbl=doc.add_table(rows=1,cols=3);tbl.autofit=False;tbl.alignment=WD_TABLE_ALIGNMENT.CENTER
 for col,w in zip(tbl.columns,[1.0,1.7,4.25]):col.width=Inches(w)
 cells=tbl.rows[0].cells
 for c,w in zip(cells,[1.0,1.7,4.25]):c.width=Inches(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
 fill(cells[0],'E9F0E8');fill(cells[1],'F0F5EF')
 icon=root/f'icon-{i:04d}.png';assert icon.is_file(),i;add_img(cells[0],icon,.60)
 p=ptext(cells[0],'ÍCONE',True,8,'52705F');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 model=root/f'model-{i:04d}.png'
 if model.is_file() and i!=6:
  add_img(cells[1],model,1.50,True);p=ptext(cells[1],'MODELO NO MOTOR',True,8,'52705F');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 else:
  p=ptext(cells[1],'Somente ícone / efeito',True,9,'52705F');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 name=ptext(cells[2],f'{title(i)}  ·  #{i}',True,12,'183B2D')
 ptext(cells[2],type_of(i)+'  |  '+price(i),False,9,'52705F')
 p=cells[2].add_paragraph();label(p,'Requisito:',req(i))
 p=cells[2].add_paragraph();label(p,'Sorteio:',appearances(i))
 p=cells[2].add_paragraph();label(p,'Atributos / efeito:',effects[str(i)])
 if i in mana_cost:
  cost,tap=mana_cost[i];p=cells[2].add_paragraph();label(p,'Mana:',f'{cost} consumida; {tap} de reserva/tap no script.')
 v=variant(i)
 if v:p=cells[2].add_paragraph();label(p,'Defesas:',v)
 p=ptext(cells[2],f'Fonte: {r["script"]}.SRC · {r["icon"]}'+(f' + {r["overlay"]}'if r["overlay"]!='-' else ''),False,8,'52705F')
 # Keep each visual card intact on a single page, do not split the row.
 trPr=tbl.rows[0]._tr.get_or_add_trPr();trPr.append(OxmlElement('w:cantSplit'))
 p=doc.add_paragraph();p.paragraph_format.space_after=Pt(1);p.paragraph_format.space_before=Pt(0);p.add_run(' ').font.size=Pt(2)
for t in range(7):
 ids=[i for i in selected if first(i)==t]
 for start in range(0,len(ids),3):
  doc.add_page_break();doc.add_heading(f'{"Tier "+str(t+1) if t<6 else "Fora dos seis tiers"} • fichas',1)
  if start==0:doc.add_paragraph(f'{len(ids)} itens-base com primeira aparição nesta seção.' if t<6 else 'Outros registros-base disponíveis, inclusive habilidades e criações Kenzorn. Não ocupam slots de RANDITEM.')
  for i in ids[start:start+3]:card(i)
doc.add_page_break();doc.add_heading('Encantamentos e famílias',1)
doc.add_paragraph('As famílias de armas brancas 136–231 possuem até oito variantes; escudos/arcos/armaduras do intervalo 48–123 têm quatro. As quatro armas KZTHROW e Wildwood Bow são registros independentes sem variantes no ITEMREG.SRC. Não confundir propriedade da família com chance de encontrar no tier.')
table=doc.add_table(rows=1,cols=3);table.style='Light Shading Accent 3'
for c,v in zip(table.rows[0].cells,['Variante','Arma branca (PATTACK)','Preço adicional']):ptext(c,v,True,9)
for a in [('Normal','Sem alteração','0'),('Magic','+1 dano; inversão defwoun contra fantasmas','+200'),('Fire','+2 dano; muda tipo para fogo','+500'),('Ice','+2 dano; muda tipo para gelo','+500'),('Volt','+2 dano; muda tipo para volt','+500'),('Poison','Aplica flag poison; sem incremento de dano fixo','+500'),('Holy','+1 ferimento; inversão defwoun','+500'),('Unholy','+3 dano; flag drain','+500')]:
 for c,v in zip(table.add_row().cells,a):ptext(c,v,False,9)
doc.add_paragraph('Arcos: Normal; Magic +1 dano e inversão de ferimentos; Fire/Ice +2 e troca de tipo. As versões mantêm requisitos. Armaduras: Magic/Fire/Ice +1 Corte e +1 Impacto de defesa; Fire/Ice acrescentam a resistência elementar definida por cada peça. As fichas mostram os valores nativos completos por variante. Preço adicional: +200 Magic, +500 Fire/Ice.')
doc.add_heading('Chance de variante após seleção do registro',2)
doc.add_paragraph('RANDOM.Treasure: primeiro seleciona um dos 32 slots. Para armas/armaduras elegíveis, chance de encantamento 1/6 no T1, 1/5 no T2 e 1/4 nos T3–T6. No T1 é Magic; a partir do T2, 1/3 dos encantamentos são maiores (seis tipos nas armas, dois nas armaduras), restantes Magic. Estas são probabilidades condicionais à seleção de família, não chances gerais de drop.')
doc.add_heading('Notas de implementação Kenzorn',2)
doc.add_paragraph('O registro atual reaproveita antigos aliases numéricos: #4 é War Spear (não Kiss), #30 Throwing Axe (não Letter), #31 Great Throwing Axe (não Horn), #32 Spear (não Doll). Foram usados nomes e scripts atuais. Gnome Sniper/Bazooka dependem de classe e nível além de INT, não fazem parte de RANDITEM. As seis rigs/chapéus Collector, Scanner, Sights, Engineer, Guardian, Crown são projetos do KZGEAR, não IDs independentes da registry: requerem INT 20/25/30/35/40/50 e aprendizado. Habilidades do Priest e Druid, transformações e Tame têm regras próprias; não são loots de tier.')
doc.add_heading('Fontes e limites',2)
doc.add_paragraph('Commit congelado 546be27710b238b8e9a27af526cc55a66227db8c (preview/jungle-functional-consolidated). RANDITEM.DAT (192 palavras low/high); RANDOM.SRC, ITEMREG.SRC, DEFINE.TXT e callbacks GetName/DefenseRating reais da C/SSC registry em sfpreview. Modelos: CPLAYER ModelSetup, equipamento em ator nativo, captura em sala CELLR003. Ícones PCX/JPG originais e overlay combinados. Efeitos: scripts individuais, STANDARD/PATTACK/PARROW/PDELAY/KZTHROW/KZGEAR. Sem alterações na produção e sem teste de gameplay completo. Arte original: Aaron Bishop; SoulFu: Kenzorn, Kenzo Luckmann.')
doc.core_properties.title='SoulFu: Kenzorn — Catálogo visual dos itens';doc.core_properties.subject='Seis tiers e equipamentos atuais';doc.core_properties.author='SoulFu: Kenzorn'
path=out/'SoulFu-Kenzorn-Catalogo-Visual-Itens.docx';doc.save(path)
with zipfile.ZipFile(path) as z:assert z.testzip() is None;assert 'word/document.xml' in z.namelist()
opened=Document(path);assert len(set(sum(T,[])))==75 and len(selected)==96 and len(opened.inline_shapes)>=96
report={'base':'546be27710b238b8e9a27af526cc55a66227db8c','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tier_items':75,'extra_items':len(extra),'cards':len(selected),'native_icons':len(list(root.glob('icon-*.png'))),'native_equipped_models':sum((root/f'model-{i:04d}.png').exists() for i in selected if i!=6),'docx_images':len(opened.inline_shapes),'tier_slots':sum(map(len,T))}
(out/'catalogo-verificacao.json').write_text(json.dumps(report,indent=2));print(report)
