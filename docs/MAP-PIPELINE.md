# Pipeline de mapas e cenários (Lote 58)

Extensão do [pipeline de assets](ASSET-PIPELINE.md) para as salas do jogo (`.SRF`). Uma sala sai do jogo, é editada no Blender ou por script, volta para o formato nativo e vira um patch que pode ser conferido e desfeito. O motor não muda. Nenhuma sala do jogo foi alterada neste lote: o piloto existe só como teste.

![A mesma cidade, antes e depois do piloto, desenhada pelo motor](map-pipeline/piloto-antes-depois.jpg)

*Capturas do próprio motor, com a mesma câmera, semente e instante. Em cima, o jogo de hoje. Embaixo, o patch piloto: caminho com calçamento de pedra (textura) e grama com luz suave (iluminação). Portas, colisão, personagens, rotas e campanha ficaram idênticos.*

## Como usar

Trabalhe em `tools/asset-pipeline/`. `JOGO` é um `datafile.sdf` ou uma pasta `datadir`. O original nunca é escrito.

```bash
bash setup.sh blender engine            # Ubuntu/Debian 24.04
python3 native/build.py /tmp/jogo       # jogo de teste, com a prévia do motor
bash examples/room_demo.sh /tmp/jogo /tmp/sala   # o caminho inteiro, testado no CI
```

Passo a passo:

```bash
JOGO=/tmp/jogo/source-tree/datafile.sdf
export SFPIPE_PREVIEW=/tmp/jogo/source-tree/sfpreview

# 1. exportar (use o nome com .SRF; --sky mostra também o céu, como referência)
python3 sfassets.py export $JOGO edicao TOWN000.SRF --blend --sky

# 2. visualizar no motor
python3 sfassets.py preview TOWN000 imagens --source $JOGO

# 3. editar edicao/TOWN000/TOWN000.blend (ou o .glb)

# 4. validar sem gravar nada
python3 sfassets.py import edicao/TOWN000/TOWN000.blend --source $JOGO --dry-run

# 5. importar para uma árvore de teste
python3 sfassets.py stage new teste $JOGO
python3 sfassets.py import edicao/TOWN000/TOWN000.blend --stage teste --out resultado
python3 sfassets.py stage package teste          # teste/datafile.sdf

# 6. comparar no motor: imagens e prova de que a sala joga igual
python3 sfassets.py preview TOWN000 imagens --source teste/datafile.sdf --before $JOGO \
    --camera praca=48,-52,16,8,0,0

# 7. patch: criar, ver, conferir, aplicar e desfazer
python3 sfassets.py patch make cidade.patch.json $JOGO teste/datafile.sdf TOWN000.SRF --title "Cidade"
python3 sfassets.py patch show cidade.patch.json
python3 sfassets.py patch check cidade.patch.json $JOGO
python3 sfassets.py stage new outra $JOGO
python3 sfassets.py patch apply cidade.patch.json outra
python3 sfassets.py patch revert cidade.patch.json outra
```

- Todos os arquivos exportados ficam juntos: `NOME.glb`, `NOME.room.json`, `NOME.native.SRF`.
- `patch apply` só escreve em árvore de teste. Para gravar em uma pasta `datadir` comum é preciso dizer `--in-place`.
- `preview` com `--before` sai com código 1 se a sala jogar diferente, e lista as diferenças.
- `preview --campaigns` também gera 32 campanhas no motor e confere ligações e alcance.
- Blender só é necessário para abrir ou salvar `.blend`. Exportar, editar o GLB por script, validar, importar, criar e aplicar patch rodam só com Python, também no Windows. A prévia do motor precisa do Linux.
- Nenhum serviço externo é usado.

### Exemplo pronto

Em `tools/asset-pipeline/examples/town/`: `TOWN000.blend` (abre direto no Blender), `TOWN000.glb`, `TOWN000.room.json` (manifesto), `TOWN000.native.SRF` e `pilot.patch.json` (1 KB). As texturas em PNG não foram gravadas no repositório; `export` as cria. O piloto está em `examples/room_pilot.py` (sem Blender) e `examples/room_pilot_blender.py`; os dois geram o mesmo SRF.

![A cidade aberta no Blender](map-pipeline/cidade-no-blender.jpg)

### O que é cada coisa no Blender

| Nó | O que é | Muda o jogo? |
| --- | --- | --- |
| `solid` / `s08.mesh LAWN` | triângulos do slot 8; piso e obstáculo | **sim** (`collision`) |
| `decor` / `s25...` | só visual: ninguém pisa nem esbarra | não |
| `invisible` | não é desenhado, mas bloqueia | **sim** |
| `water` | superfície da água | não; o nível fica na raiz |
| `objects` / `obj0.12 PSHOP.RUN` | personagem, efeito ou modelo colocado. Seta azul: personagem; a ponta é a frente | **sim** (`objects`) |
| `walls` / `wall03 boss door` | fim da parede externa 3; laranja pode virar porta | **sim** (`walls`) |
| `waypoints` / `way02` | ponto de rota; ligações em `sf_links` | **sim** (`waypoints`) |
| `ref.game`, `ref.sky` | paredes, linhas de rota e céu feitos de outros arquivos | ignorado na volta |

O **material** decide o slot, e o slot decide se algo é sólido. O nome ou o grupo do objeto não importam para a geometria.

### Propriedades (painel *Custom Properties*)

| Onde | Propriedade | Valores |
| --- | --- | --- |
| Material | `sf_texture` | nome da textura, sem extensão, até 8 letras (`LAWN`, `MPWL05A`) |
| Material | `sf_flags` | palavras: `NOLINE` sem contorno, `NOHEIGHT` não bloqueia, `FLOORTEX` piso, `NODRAW` invisível, `ALPHATRANS` transparente, `NOSHADOW`, `PAPERDOLL` recorte e mais claro, `SMOOTH` luz suave |
| Objeto | `sf_name` | `CCRATE.RUN` (script) ou `HOUSE00.DDD` (modelo) |
| Personagem | `sf_chance`, `sf_subtype`, `sf_team` | 0 a 15 (15 = sempre), 0 a 15, 0 a 255 |
| Modelo | `sf_slots` | quatro slots de 16 a 29, um por textura do modelo |
| Parede | `sf_type` | 0 normal, 1 sem acabamento, 2 sem parede, 3 porta, 4 portão, 5 passagem, 6 porta de chefe, 7 rachada, 8 secreta |
| Rota | `sf_links` | números vizinhos, ex. `3 7` |
| Raiz | `sf_water_type`, `sf_water_level`, `sf_box_item`, `sf_monsters`, `sf_title` | dados do cabeçalho |

Trocar a imagem do material no Blender não troca a textura no jogo: mude `sf_texture`. A ferramenta avisa quando os dois não combinam. Para uma textura nova, importe antes o PNG com `import NOME.png --name NOVA.JPG --stage teste`.

### Receitas

- **Decoração nova**: crie a malha com UV e um material com o nome de uma textura do jogo. Sem `sf_slot`, ela ganha um slot livre com `NOHEIGHT`, então nunca bloqueia por acidente. Para bloquear, escreva `sf_flags` sem `NOHEIGHT` e use `--allow collision`.
- **Morador, guarda, comerciante ou animal**: duplique um marcador (`Shift+D`), mova, gire em Z e mude `sf_name`. Use `--allow objects`. Cópias entram no fim da lista, para não mudar a semente dos outros. O script precisa existir; para criar um, use a [bancada de NPCs](NPC-PIPELINE.md), que também o coloca na sala. Na cidade, `PSHOP.RUN` é a área que abre a loja, não a figura do comerciante.
- **Muro no lugar da cerca**: a paliçada alta da cidade são as paredes externas (`WALLSET1.DDD`) com a textura do slot 1, `=MPWL00A`. Trocar `sf_texture` do material `s01` troca o visual sem mexer em nada mais. Para um muro com volume, deixe a parede externa como está e ponha a malha nova na frente ou atrás dela, em `NOHEIGHT`. A cerca baixa entre as casas é o slot 16 e bloqueia.
- **Parede externa nova entre a 3 e a 4**: duplique o marcador e ponha `sf_wall` = 3.5.

## A trava de jogabilidade

Toda importação compara a sala nova com a original. Se algo muda como ela joga, a importação é recusada com `E_GAMEPLAY`, dizendo o quê e onde. Para aceitar, escreva exatamente o que foi mudado:

`--allow collision` · `--allow objects` · `--allow walls` · `--allow waypoints` · `--allow header`

Para a colisão, a ferramenta monta a sala inteira como o motor (paredes, portas e modelos incluídos), desenha o mapa de alturas antes e depois e conta os pés quadrados que mudaram. Redesenhar um piso sem mudar a altura não conta. Mudar um modelo `.DDD` que aparece em salas também avisa quais salas mudam de colisão. O patch guarda a lista do que muda, e `patch apply` pede a mesma permissão.

## O formato SRF (auditoria)

Lido de `source/room.c`, `source/map.c`, `source/water.c` e `source/skybox.c`, e conferido nas 146 salas do Kenzorn e nas 146 do original. Números em *big-endian*. Não há número de versão no arquivo.

| Bytes | Conteúdo |
| --- | --- |
| 0–31 | título; o byte 31 é a parte alta do item da caixa de metal |
| 32 | marcas da sala |
| 33, 34 | tipo da água (0 água, 1 lava, 2 areia) e nível: `valor × 100 / 255 − 50` pés |
| 35 | item da caixa de metal (parte baixa) |
| 36–39 | monstros do portal (0 = sorteado) |
| 40–95 | 14 endereços: vértices, UVs, triângulos, paredes, texturas, mapa de altura (0), rotas, pontes, minimapa, objetos, 4 sem uso |

| Seção | Registro |
| --- | --- |
| Vértices | 3 × int16, 1/256 de pé, até ±127,99 |
| UVs | 2 × int16, 1/256 de repetição |
| Triângulos | 32 listas, uma por slot; cada canto é vértice + UV |
| Paredes externas | vértice + tipo; uma volta fechada. O trecho *i* vai da parede *i−1* à *i* |
| Texturas | 32 marcas e 32 nomes de 8 letras. Nomes curtos (`WALL`) são traduzidos por `MAPGEN.SRC` |
| Rotas | posição x, y; tabela "próximo ponto"; ligações |
| Minimapa | triângulos sobre os vértices das paredes |
| Objetos | grupos de registros de 22 bytes: nome, chance e subtipo, time, direção (256 por volta), posição. A sala usa o grupo `semente % grupos` |

Eixos: X, Y e Z para cima no jogo; no GLB, `x, z, y`; no Blender, `x, −y, z`. Uma unidade é um pé. O manifesto traz a matriz.

### Slots especiais

0 a 3: escolhidos pelo motor para portas e paredes externas. 7, 12 (passarela da cidade) e 28: usados por peças do motor. 16 a 29: emprestados aos modelos colocados. 30 e 31: água. A ferramenta nunca dá esses slots a materiais novos quando estão em uso.

### O que não está no SRF

| Dado | Onde está |
| --- | --- |
| Paredes, portas e portões | `WALLSET0.DDD`; na cidade, `WALLSET1.DDD` |
| Casas, torres, castelo, ponte | `.DDD` colocados; bloqueiam se o slot bloquear |
| Texturas | `.PCX` / `.JPG`, com apelidos em `MAPGEN.SRC` |
| Colisão e altura do piso | **não são gravadas**: o motor desenha um mapa de 1024 × 1024 (4 por pé) com os triângulos de todos os slots sem `NOHEIGHT` |
| Iluminação | **não é gravada**: vem das normais, com luz fixa na direção (1; 0,5; −1) e ambiente 0,25. O arquivo só controla `SMOOTH`, `PAPERDOLL` e o que é desenhado. O tom do dia só existe em `TOWN000`; o tom da pedra vem da região |
| Sombras | dos modelos dos personagens; a sala só tem `NOSHADOW` |
| Portas abertas, vizinhos, giro, semente, nível | `MAPGEN.SRC` e o mapa da campanha. A geração usa paredes externas, tipos de parede e minimapa |
| NPCs, monstros, lojas | scripts `.SRC`/`.RUN` com o nome do objeto |
| Céu | `SKYBOX11` a `SKYBOX16`, só em `TOWN000` |

`CDOOR` cita `TOWN000` pelo nome; `CDRAGON`, `PTRAP` e `WMESSAGE` citam `BOSS000`. Por isso salas não podem ser renomeadas.

### Limites

| Limite | Valor |
| --- | --- |
| Coordenada na sala | ±127,99 pés |
| Coisas que bloqueiam (inclui modelos) | \|x\|, \|y\| < 128 e altura < 80 pés; personagens andam até ±112 |
| Vértices, UVs e triângulos depois de carregar | 65.535 de cada (a cidade usa 1.896, 6.535 e 3.026) |
| Texturas | 32 slots; na cidade sobram 6 (13, 14, 15, 17, 22 e 29) |
| Paredes externas | 3 a 255; até 5 portas ligadas por sala |
| Pontos de rota | 128 |
| Objetos lembrados como derrotados | os 64 primeiros do grupo |
| Distância desenhada | 500 pés; a caixa do céu fica a 200 |

## Paisagem, horizonte e limites da cidade

O motor já permite acabar com a sensação de mapa flutuando, **sem mudança de código**. Três recursos, do mais longe ao mais perto:

1. **Céu**: seis imagens `SKYBOX11` a `16` em uma caixa de ±200 × ±200 × ±100 pés. Exporte e importe como textura: colinas, montanhas e floresta pintadas.
2. **Modelos distantes**: um `.DDD` colocado com `sf_slots` só de slots `NOHEIGHT`. A posição vai até ±128, mas a malha pode passar disso. Precisa ficar antes dos 200 pés do céu, ou some atrás dele. Use `--allow objects`.
3. **Cenário da sala**: colinas, muros e árvores em material `NOHEIGHT`, até ±128 pés. É só visual, sem permissão.

![Prova técnica: uma colina e uma torre fora da muralha](map-pipeline/prova-paisagem.jpg)

*Prova técnica, não é arte. Uma colina na sala e o topo de uma torre como modelo distante aparecem fora da muralha. O mapa de colisão, comparado célula a célula no motor, não mudou.*

O que é distante e visual fica em slot `NOHEIGHT`; o que é acessível fica nos slots sólidos dentro das paredes externas. A trava recusa a troca acidental de um pelo outro. As portas dependem só de `wallNN` e não são tocadas pela paisagem.

**Extensões opcionais do motor, só propostas**, para se a arte pedir: (a) emendas da caixa do céu, hoje visíveis como linhas finas nos cantos, com `GL_CLAMP_TO_EDGE` ao carregar as seis imagens; (b) céu centrado na câmera e desenhado sem gravar profundidade, para permitir cenário além de 200 pés; (c) `MAP_ROOM_FLAG_OUTSIDE` em outras salas, no `MAPGEN.SRC`. Nenhuma foi feita.

## Resultados dos testes

| Verificação | Resultado |
| --- | --- |
| SRF decodificado e regravado | 292 de 292 idênticos (Kenzorn e original) |
| Ida e volta por GLB, sem editar | 146 de 146 em cada jogo, byte a byte, sem atalho |
| `TOWN000` passando pelo Blender | idêntico: `7cf02aa5fcd9…` |
| Colisão calculada × mapa do motor | 140 de 146 exatas; nas outras 6, 24 células de 1 milhão por arredondamento; nenhuma muda onde se pode andar |
| Tabela de rotas recalculada | 146 de 146 iguais às nativas |
| Piloto em `TOWN000` | só slot 8 (`SMOOTH`) e slot 10 (textura); 0 células de colisão, 0 linhas de estado diferentes |
| Patch: aplicar e desfazer | volta ao hash original, em árvore de teste e em `datadir` |
| Outras salas | `CAVESTN0` (cidade nas cavernas), `SEWER016` (esgoto) e `TOWN002` (salão): edição visual, estado igual no motor |
| Mover um objeto em `SEWER016` | recusado sem permissão; com ela, só aquele objeto muda no motor |
| Geração procedural | 32 campanhas no motor, 137 a 145 salas: ligações recíprocas, tudo alcançável, idênticas com e sem o piloto |
| Entrar e sair de salas | partida real: anda na cidade e passa por três portas, igual com e sem o piloto |
| Rejeições | material inexistente, slot inválido, índice inválido, referência quebrada, fora dos limites, escala, inclinação, arquivos trocados, patch adulterado |
| Testes de mapa e luz já existentes | `world/audit.py`, `qa/check_data.py`, `lote-11`, `lote-13`, `lote-26`, `lote-27`: passam; saída igual com o piloto |
| Pipeline do Lote 52 | todos os testes continuam passando |

![Partida real, antes e depois](map-pipeline/partida-antes-depois.jpg)

*Partida real com o jogo de hoje (em cima) e com o piloto (embaixo). A aparência do herói é sorteada a cada partida.*

Testes: `tests/test_rooms.py` (sala inventada, sem o jogo) e `tests/test_rooms_game.py` (jogo, Blender e motor).

## Limitações

O que a ferramenta **não** faz com segurança, ou não faz:

- **Não prova que a sala é divertida ou justa.** Com `--allow collision`, ela mede a mudança, mas não descobre um beco sem saída ou um lugar onde o herói fica preso. Jogue a sala.
- **Paredes externas e portas**: mudar o contorno muda como a campanha encaixa as salas. O minimapa é refeito, mas use `preview --campaigns` (32 campanhas geradas pelo motor) e jogue antes de aceitar. Tirar uma porta de uma sala de lugar fixo pode quebrar a ligação dela.
- **Remover um objeto** renumera os seguintes: muda sorteios e quais inimigos salvos contam como derrotados. A ferramenta avisa. Prefira acrescentar no fim. Salvamentos antigos com a sala visitada não foram testados com listas alteradas.
- **Luz**: não existem lâmpadas nem luz pintada por vértice. Só `SMOOTH`, `PAPERDOLL`, normais, texturas e cor da água.
- **Aparência no Blender** é aproximada: sem o contorno preto, o tom do dia e a água animada. Julgue pelas capturas do motor.
- **Movimento** (água, chamas, bandeiras) depende de script ou do motor; o SRF não tem animação.
- **Modelos colocados** giram só em Z e não mudam de tamanho. Para outro tamanho, crie outro `.DDD`.
- **Paredes do conjunto `WALLSET`** são compartilhadas: mudar `WALLSET0.DDD` muda quase todas as salas.
- **Texturas** são divididas entre salas. Para mudar só a cidade, crie uma textura nova.
- **Grupos de objetos**, pontes e marcas da sala são preservados, mas não podem ser criados ou editados. Nome da sala também não.
- **Salas novas**: a ferramenta edita as existentes. Uma sala nova pede mudança no `MAPGEN.SRC`.
- `BOSS000` e `TRACK000` têm defeitos do jogo original (minimapa quebrado; nenhuma parede). São preservados e tolerados só neles.
- O exemplo contém texturas do SoulFu e segue a licença e os créditos do jogo.

## Integração

- Base: `main` em `c05989d`. O `SRF` passa a ser aceito por `export`, `import`, `verify`, `stage` e `preview`; o comando `patch` é novo e serve também para modelos e texturas.
- Fora de `tools/asset-pipeline/`, `docs/` e `asset-pipeline.yml`, nada mudou: nem motor, nem scripts, nem salvamentos, nem o build do Windows.
