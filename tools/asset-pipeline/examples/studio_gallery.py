"""The gallery of studio_demo.sh: one page with everything it made.

    python3 examples/studio_gallery.py DEMO GALLERY
"""
import html
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

STYLE = '''body{background:#22262e;color:#e8eaee;font:16px/1.5 sans-serif;
max-width:1200px;margin:auto;padding:24px}h1,h2{font-weight:600}
img{max-width:100%;border-radius:6px;display:block;margin:8px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));
gap:20px}.card{background:#2c313b;padding:14px;border-radius:8px}
a{color:#8fc3ff}small,td{color:#b8bec9}td{padding:2px 14px 2px 0}'''


def main(demo, out):
    demo, out = Path(demo), Path(out)
    out.mkdir(parents=True)
    page = ['<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width">'
            f'<title>Kenzorn Studio</title><style>{STYLE}</style>'
            '<h1>Kenzorn Studio: galeria de testes</h1><p>Tudo aqui é '
            'experimental e feito pela ferramenta. As imagens vêm do motor '
            'do jogo. Nada disto está na campanha.</p>']

    def data(name):
        return json.loads((demo / name).read_text(encoding='utf-8'))

    def picture(path, name, width=1600):
        with Image.open(demo / path) as im:
            im = im.convert('RGB')
            if im.width > width:
                im = im.resize((width, im.height * width // im.width),
                               Image.LANCZOS)
            im.save(out / f'{name}.jpg', quality=84, optimize=True)
        return f'<img src="{name}.jpg" alt="{name}" loading="lazy">'

    def section(title, words, *pictures):
        page.append(f'<h2>{title}</h2><p>{words}</p>' + ''.join(pictures))
    section('Materiais: piso da cidade', 'Em cima o jogo, embaixo a cópia de '
            'teste: pedra só em volta do poço e madeira no piso de duas casas. As outras '
            'salas que usam as texturas originais não mudam.',
            picture('pictures/floor/TOWN000-sheet.png', 'piso', 2000))
    section('Materiais: variante da parede', 'Arenito, feito da parede '
            'original com outras cores.',
            picture('pictures/wall/TOWN000-sheet.png', 'parede', 2000))
    section('Materiais: paleta de um personagem', 'Os mesmos pixels com '
            'outra paleta.',
            picture('pictures/mushroom/CMUSHI-views.png', 'cogumelo'))
    section('Céu: panorama e as seis faces', 'As 12 emendas foram medidas.',
            picture('pictures/sky/valley-panorama.png', 'panorama'),
            picture('pictures/sky/valley-faces.png', 'faces', 800),
            picture('pictures/sky/sky-engine.png', 'ceu-no-motor', 2400))
    section('Paisagem decorativa', 'Uma mata atrás da paliçada. Colisão, '
            'portas e caminhos são iguais.',
            picture('pictures/wood/sky-engine.png', 'mata', 2400))
    section('Iluminação: protótipo', 'Sol mais baixo e duas lâmpadas. Isto '
            'só existe no visualizador; o jogo não tem estes ajustes.',
            picture('pictures/light/TOWN000-light.png', 'luz', 2000))
    page.append('<h2>Efeitos visuais</h2><p>Abra o quadro a quadro para '
                'pausar, avançar e trocar o fundo e a distância.</p>'
                '<div class="grid">')
    for path in sorted((demo / 'effects').glob('*/*.effect.json')):
        m, name = json.loads(path.read_text(encoding='utf-8')), path.name[:-12]
        for end in ('gif', 'html'):
            shutil.copy(path.parent / f'{name}.{end}', out / f'{name}.{end}')
        proof, most = m['proof'], m['particles']['most_at_once']
        page.append(
            f'<div class="card"><b>{name}</b> {html.escape(m["name"])}'
            f'<img src="{name}.gif" alt="{name}" loading="lazy">'
            f'<table><tr><td>partículas ao mesmo tempo<td>até {most}'
            f'<tr><td>só mostra, não muda nada<td>'
            f'{"provado" if proof["ok"] else "NÃO"}<tr><td>memória das '
            f'texturas<td>{m["textures"]["video_bytes"] / 1024:.0f} KB'
            f'</table><a href="{name}.html">quadro a quadro</a>'
            + ''.join(f'<br><small>aviso: {html.escape(w)}</small>'
                      for w in m['warnings']) + '</div>')
    page.append('</div><h2>Tempo de desenho da cidade</h2><p>Sem placa de '
                'vídeo; só a comparação vale, não o número.</p><table>')
    for name, title in (('town', 'pisos novos'), ('outside', 'céu e mata'),
                        ('magic', 'folhas ao vento')):
        b = data(f'bench-{name}.json')
        page.append(f'<tr><td>{title}<td>{b["ratio"]:.2f} vezes o tempo de '
                    'antes')
    page.append('</table></html>')
    (out / 'index.html').write_text('\n'.join(page), encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
