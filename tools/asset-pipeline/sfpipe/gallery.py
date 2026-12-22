"""A static HTML gallery: open index.html, no server and no network."""
import html
import json
import shutil
from pathlib import Path

from PIL import Image

from . import assembly, ddd, inventory, native, preview, textures
from .errors import AssetError

HERE = Path(__file__).resolve().parent
SHOW = ('idle', 'walk', 'attack', 'jump')
SIZE = (200, 200)
LOOKS = 10                      # looks of one creature that get a card


def build(source, preview_exe, folder, only=None, baseline=None, jobs=2,
          blender=None):
    """Write the gallery. Returns counts and problems."""
    folder = Path(folder).resolve()
    (folder / 'img').mkdir(parents=True, exist_ok=True)
    (folder / 'tex').mkdir(exist_ok=True)
    data = inventory.build(source, baseline)
    world = assembly.open_world(source)
    models = {a['name']: ddd.decode(source.read(a['name']), a['name'])
              for a in data['assets'] if a['type'] == 'DDD'}
    cards, groups = [], []

    def wanted(card):
        words = ' '.join(str(card[k]) for k in ('id', 'title', 'kind',
                                                'category')).lower()
        return not only or any(w.lower() in words for w in only)

    def add(card, scene, model, held=False):
        if not wanted(card):
            return
        strips = []
        if model is not None and len(model.frames) > 3:
            for motion in SHOW:
                found = preview.motion_frames(model, motion)
                if found:
                    card['motions'].append(
                        {'motion': motion, 'action': found[0],
                         'frames': found[1]})
                    strips.append((motion, found[1]))
        first = preview.rest_frame(model, held) if model else 0
        stem = folder / 'img' / f'{len(groups):04}'
        orders, made = preview.shoot(scene, stem, list(native.VIEWS), [first],
                                     strips=strips, model=model)
        card['pictures'] = {k: f'img/{Path(v).name}.png'
                            for k, v in made.items()}
        groups.append((orders, made))
        cards.append(card)

    _characters(world, models, add)
    _models(data, models, add)
    _items(data, source, models, folder, add, cards, wanted)
    _textures(data, source, folder, cards, wanted)
    preview.take(preview_exe, _archive(source), groups, SIZE, jobs)
    empty = [c for c in cards if '3-4' in c['pictures'] and not Image.open(
        folder / c['pictures']['3-4']).getchannel('A').getbbox()]
    for card in empty:          # helpers that the game never shows
        cards.remove(card)
        for path in card['pictures'].values():
            (folder / path).unlink()
    for card in cards:
        name = card['id'] if card['kind'] == 'modelo' else \
            card['details'][0].split(' ')[1] \
            if card['kind'] == 'personagem' else None
        shots = (blender or {}).get(name)
        if shots:
            card['edit_pictures'] = {}
            for view in native.VIEWS:
                to = folder / 'img' / f'blender-{name[:-4]}-{view}.png'
                shutil.copyfile(shots[view], to)
                card['edit_pictures'][view] = f'img/{to.name}'
    text = json.dumps(cards, separators=(',', ':'), ensure_ascii=False)
    (folder / 'data.js').write_text('const CARDS=' + text.replace(
        '</', '<\\/') + ';\n', encoding='utf-8')
    page = (HERE / 'gallery.html').read_text(encoding='utf-8')
    (folder / 'index.html').write_text(page.replace(
        '{{SOURCE}}', html.escape(Path(source.path).name)), encoding='utf-8')
    return {'cards': len(cards), 'pictures': sum(len(g[1]) for g in groups),
            'invisible': [c['id'] for c in empty],
            'page': str(folder / 'index.html')}


def _archive(source):
    if source.kind != 'archive':
        raise AssetError('E_UNSUPPORTED', 'the gallery needs a datafile.sdf: '
                         'use "package" or the one the game was built with')
    return source.path


def _card(kind, ident, title, **rest):
    return {'kind': kind, 'id': ident, 'title': title or ident,
            'category': '', 'origin': '', 'motions': [], 'pictures': {},
            'details': [], **rest}


def _characters(world, models, add):
    for name in world.source.names():
        script = name[:-4]
        if not name.endswith('.SRC') or script[0] != 'C' or \
                not world.has(script, 'ModelSetup'):
            continue
        looks = inventory.variants(world, script)
        if script == 'CPLAYER':
            looks = player_looks(world)
        for i, look in enumerate(looks[:max(LOOKS, 20 * (
                script == 'CPLAYER'))]):
            base = next((p for p in look['pieces'] if p['part'] == 'base'),
                        None)
            if base is None:
                continue
            values = ' '.join(f'{k}={v}' for k, v in look['values'].items())
            card = _card(
                'personagem', f'{script} {values}'.strip(),
                look.get('label') or look['name'] or script,
                category='jogador' if script == 'CPLAYER' else 'criatura',
                details=[f'{p["part"]}: {p["model"]} · '
                         + ', '.join(filter(None, p['textures']))
                         for p in look['pieces']])
            add(card, native.scene_of_script(world, script, **look['values']),
                models.get(base['model']))


def player_looks(world):
    """Each class with a typical weapon, and the druid's animal forms."""
    names = {}
    for key, text in world.defines.items():
        if key.startswith('CLASS_') and text.split()[0].isdigit():
            number = int(text.split()[0])
            if number < assembly.CLASSES:
                names[number] = key[6:].title()
    out = []
    for number, name in sorted(names.items()):
        for values in ({}, _gear(world, name)):
            if values is None:
                continue
            look = assembly.character(world, 'CPLAYER', class_=number, team=2,
                                      **values)
            look['label'] = name + (' equipado' if values else '')
            out.append(look)
    if 'CLASS_DRUID' in world.defines:
        seen = []
        for form in range(1, 6):
            look = assembly.character(
                world, 'CPLAYER', class_=world.value('CLASS_DRUID'), team=2,
                byte_218=form)
            if look['pieces'] not in seen:
                seen.append(look['pieces'])
                look['label'] = f'Druid, forma animal {form}'
                out.append(look)
    return out


def _gear(world, name):
    """Items by their names in DEFINE.TXT; only those this game has."""
    wish = {'Soldier': ('SWORD', 'SHIELD'), 'Gnome': ('GONNE', ''),
            'Elf': ('', 'LONG BOW'), 'Wizard': ('DAGGER', ''),
            'Healer': ('MACE', 'SHIELD'), 'Mystic': ('SWORD', ''),
            'Dwarf': ('BROAD AXE', ''), 'Hubbin': ('SHORT SWORD', ''),
            'Druid': ('', 'WILDWOOD BOW')}.get(name)
    if not wish:
        return None
    if not hasattr(world, 'item_names'):
        world.item_names = {}
        for number, entry in sorted(world.registry.items()):
            script = assembly.script_of(entry.get('script'))
            world.item = number
            if script:
                world.item_names.setdefault(
                    assembly.friendly_name(world, script), number)
    out = {}
    for slot, item in zip(('eqright', 'eqleft'), wish):
        if item and item in world.item_names:
            out[slot] = world.item_names[item]
    return out or None


def _models(data, models, add):
    for a in data['assets']:
        if a['type'] != 'DDD':
            continue
        model, info = models[a['name']], a.get('model')
        if info is None or not sum(info['triangles']):
            continue
        sets = info['texture_sets'] or [
            {'textures': [None] * 4, 'colour': 0xFFFFFF}]
        piece = {'part': 'base', 'model': a['name'], **{
            k: sets[0][k] for k in ('textures', 'colour')}}
        held = len(model.frames) == 3 and len(model.shapes) == 3
        used = sorted({t for s in sets for t in s['textures'] if t})
        card = _card(
            'modelo', a['name'], ', '.join(a['friendly']) or a['name'],
            category=a['category'], origin=a['origin'],
            details=[
                f'{sum(info["triangles"])} triângulos em '
                f'{info["shapes"]} forma(s), {info["bones"]} ossos, '
                f'{info["frames"]} quadros',
                f'tamanho (lado, frente, altura): '
                + ' × '.join(str(v) for v in info['size']),
                'camadas: ' + ', '.join(
                    '+'.join(y) or 'simples' for y in info['layers']
                    if y is not None),
                'ações: ' + ', '.join(info['actions']),
                'texturas: ' + (', '.join(used) or 'nenhum uso conhecido'),
                'usado por: ' + ('; '.join(a['used_by'][:12])
                                 or 'nenhum uso conhecido')])
        card['unused'] = not a['used_by']
        add(card, native.scene_of_pieces([piece]), model, held)


def _items(data, source, models, folder, add, cards, wanted):
    seen = set()
    for entry in data['items']:
        if not entry['name'] or not entry['held']:
            continue
        for held in entry['held']:
            piece = {**held['piece'], 'part': 'base'}
            key = (entry['name'], entry['icon'], piece['model'],
                   *map(str, piece['textures']), piece['colour'])
            if key in seen or piece['model'] not in models:
                continue
            seen.add(key)
            card = _card(
                'item', f'{entry["item"]} {piece["model"]}', entry['name'],
                category='item', details=[
                    f'item {entry["item"]} · script {entry["script"]}',
                    f'modelo {piece["model"]} · ícone {entry["icon"]}',
                    'texturas: ' + ', '.join(filter(None, piece['textures'])),
                    'classes: ' + ', '.join(map(str, held['classes']))])
            card['icon'] = _thumb(source, entry['icon'], folder)
            add(card, native.scene_of_pieces([piece]), models[piece['model']],
                True)


def _thumb(source, name, folder):
    if not name or name not in source:
        return None
    tex = textures.decode(source.read(name), name)
    file = 'tex/' + name.replace('=', 'eq_').replace('-', 'm_') + '.png'
    file = file.replace('#', 'n_').replace('%', 'p_')
    if not (folder / file).exists():
        Image.fromarray(textures.engine_view(tex)).save(folder / file)
    return file


def _textures(data, source, folder, cards, wanted):
    for a in data['assets']:
        if a['type'] not in ('PCX', 'JPG') or 'texture' not in a:
            continue
        info = a['texture']
        card = _card(
            'textura', a['name'], ', '.join(a['friendly']) or a['name'],
            category=a['category'], origin=a['origin'], details=[
                f'{info["width"]} × {info["height"]} · transparência: '
                f'{info["alpha_rule"]}',
                f'compartilhada por {len(a["used_by"])}: '
                + ('; '.join(a['used_by'][:20]) or 'nenhum uso conhecido')])
        card['unused'] = not a['used_by']
        if wanted(card):
            card['pictures'] = {'textura': _thumb(source, a['name'], folder)}
            cards.append(card)
