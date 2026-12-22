"""Generate an audit of the unpacked game, given the source and SDF directories."""
from pathlib import Path
from collections import Counter
import re,sys
up,game=map(Path,sys.argv[1:])
def normalized(p):
    return [l.rstrip() for l in p.read_bytes().replace(b'\0',b'\n').splitlines() if l.strip()]
counts=Counter(p.suffix for p in game.iterdir())
rooms=set(p.name for p in game.glob('*.SRF'))
refs=set(re.findall(r'FILE:([^"]+\.SRF)',re.sub(r'//.*','',(game/'MAPGEN.SRC').read_text('latin1'))))
print('# Inventário do pacote v0.6.0\n')
print('| Extensão | Arquivos |\n|---|---:|')
for ext,n in counts.most_common():print(f'| {ext} | {n} |')
print(f'\nDos {len(rooms)} arquivos SRF, {len(rooms&refs)} aparecem como referências literais ativas em MAPGEN.SRC. A análise ignora comentários de linha e não determina acesso por condições de jogo ou nomes gerados.\n')
print('Sem referência direta no gerador — '+', '.join(sorted(rooms-refs)))
print('\nReferências SRF ausentes no pacote — '+(', '.join(sorted(refs-rooms)) or 'nenhuma'))
print('\n## Scripts em relação à revisão ac684032\n')
print('A comparação ignora linhas em branco e espaços finais. Diferenças podem incluir comentários.\n')
print('| Script | Estado |\n|---|---|')
for name in sorted({f.name for d in [up,game] for f in d.glob('*.SRC')}):
    left,right=up/name,game/name
    if not left.exists(): status='Adicionado'
    elif not right.exists():status='Ausente'
    elif normalized(left)!=normalized(right):status='Alterado'
    else:continue
    print(f'| {name} | {status} |')
