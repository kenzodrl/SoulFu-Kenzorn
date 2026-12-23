# Materiais, luz, céu e paisagem (Lote 62)

Módulo do [Kenzorn Studio](KENZORN-STUDIO.md). Cria texturas com nome próprio, mostra quem usa uma textura antes de trocar, põe um material em uma parte de uma sala, faz céus e fundos, e explica de onde vem a luz. Usa o leitor de texturas do [Lote 52](ASSET-PIPELINE.md) e o de salas do [Lote 58](MAP-PIPELINE.md).

O motor não muda. Os exemplos existem só em árvores de teste.

![Piso da cidade, antes e depois](studio/piso.jpg)

*Em cima o jogo, embaixo a cópia: pedra em volta do poço e madeira em duas casas. As outras salas não mudam.*

## Comandos

Em `tools/asset-pipeline/`. `JOGO` é um `datafile.sdf`; `TESTE`, uma árvore de `stage new`.

| Comando | O que faz |
| --- | --- |
| `material uses TEXTURA --source JOGO` | todas as salas, espaços, modelos e scripts que a mostram |
| `material layers MODELO --source JOGO` | camadas, propriedades e texturas de um modelo |
| `material check FICHA --source JOGO` | faz a textura e não grava |
| `material build FICHAS --stage TESTE` | grava com o nome próprio. Nunca escreve por cima de uma do jogo |
| `material apply FICHA --stage TESTE --room SALA --slot N` | usa em um espaço da sala; `--area X,Y,PÉS` só em um círculo |
| `material replace FICHA --stage TESTE --instead TEXTURA` | troca para todos. Pede `--allow shared` e diz quem muda |
| `material preview FICHA --source JOGO --room SALA --slot N --out PASTA` | antes e depois no motor, mesma câmera, luz, escala e semente. `--blender` faz o `.blend` |
| `material preview FICHA --source JOGO --model CMUSHI --instead =MUSHI.PCX` | o mesmo em um personagem ou modelo |
| `sky export --source JOGO --out PASTA` | o céu atual: seis faces e panorama em PNG, com uma ficha pronta para editar |
| `sky check / preview / build FICHA` | emendas, volta completa no motor, gravação |
| `light explain JOGO SALA` | o que é material, luz geral e geometria em cada espaço |
| `light preview JOGO SALA --sun ... --lamp ...` | protótipo de luz, só no visualizador |
| `budget JOGO [ARQUIVOS] --before ORIGINAL` | custo comparado com o próprio jogo |
| `budget JOGO --twins` | texturas iguais com dois nomes |
| `budget JOGO --before ORIGINAL --bench SALA` | tempo de desenho, em rodadas alternadas |

Para editar uma textura em PNG e devolver com paleta, formato e transparência, use `extract` e `import`, do Lote 52.

## A ficha de material

```json
{
 "schema": "sfpipe-material", "version": 1,
 "id": "MPKXSTON.PCX", "name": "Warm cobbles for a square",
 "draw": {"draw": "cobbles", "size": 128, "colour": "#a08a68", "light": "#cdb58c", "line": "#5a4a36"},
 "flags": ["NOLINE"]
}
```

| Campo | O que é |
| --- | --- |
| `id` | nome nativo, até 8 letras e `.PCX` ou `.JPG`. O começo do nome decide a transparência; veja abaixo |
| `from` | uma textura do jogo, para fazer uma variante |
| `file` | um PNG |
| `draw` | desenhada: `cobbles planks bricks`, ou `trees hills` para fundos |
| `change` | `hue`, `saturation`, `brightness`, `contrast`, `tint` `["#cor", 0 a 1]`, `swap` `{"#de": "#para"}` |
| `flags` | `NOLINE ALPHATRANS NOSHADOW PAPERDOLL SMOOTH` |

Em um PCX, `change` troca só a **paleta**: os pixels continuam os mesmos números, e a cor transparente fica protegida. Um JPG é codificado de novo, com a perda normal do formato.

Os exemplos usam `KX` no nome, que o jogo não usa. Um material definitivo deve ganhar um nome próprio.

## Como o motor lê texturas

| Começo do nome | Transparência |
| --- | --- |
| `=` | cor do canto superior esquerdo, com borda suave; tolerância de 64 |
| `-` | a mesma cor, borda dura |
| `LITE`, `MPLITE` | opacidade é o canal mais claro |
| `SHAD`, `MPSHAD` | opacidade é o quanto é escuro |
| `MP`, `=MP`, `-MP` | com versões reduzidas para longe (mais um terço de memória) |
| `+`, `HITE` | não são carregadas como textura |

- PCX (paleta de 256) e JPG viram `NOME.RGB`. `X.PCX` e `X.JPG` juntos são a mesma textura: recusado.
- Lados de 8 a 512, potência de dois. A memória é de 4 bytes por ponto, qualquer que seja o formato.
- Em salas, 256 unidades de UV são uma repetição. Em modelos, a camada diz se a posição vem do UV ou da **normal** (`enviro`, `cartoon`), que é o brilho e o sombreado de desenho dos personagens.
- Nomes curtos em salas (`FLOOR`, `WALL`) são apelidos do script `MAPGEN`. `material uses` segue os apelidos: o piso `MPFL07A` tem 146 usuários.
- Personagens recebem as texturas em `ModelSetup`. Uma variante de paleta para um personagem do jogo pede mudar esse script; a prévia só mostra como ficaria.

| Propriedade do espaço | Efeito | Quem pode mudar |
| --- | --- | --- |
| `NOLINE` | sem contorno preto | material |
| `ALPHATRANS` | borda suave em textura `=`; desenhada por último, sem profundidade | material |
| `NOSHADOW` | sem sombra de personagem | material |
| `PAPERDOLL` | metade da luz e recorte duro | material |
| `SMOOTH` | luz só dos cantos | material |
| `NOHEIGHT`, `NODRAW`, `FLOORTEX` | colisão, visibilidade e tipo de piso | só pela edição de salas do Lote 58 |

`material apply` compara colisão, paredes, portas, caminhos e objetos antes de gravar. Qualquer diferença é recusada.

## Céu

```json
{"schema": "sfpipe-sky", "version": 1, "id": "valley", "name": "Valley", "size": 128,
 "draw": {"zenith": "#4d8ac9", "horizon": "#d6ebe2", "clouds": 0.55,
  "ridges": [{"height": 17, "rough": 6, "colour": "#7ea6b8", "light": "#a9c8d0"}],
  "sights": [{"what": "castle", "at": 100, "size": 24, "foot": 9}]}}
```

Em vez de `draw`: `"panorama": "arquivo.png"` (duas vezes mais largo que alto) ou `"faces": "pasta"` (seis PNG).

![Panorama e as seis faces](studio/ceu.jpg)

![Volta completa no motor, antes e depois](studio/ceu-no-motor.jpg)

| Arquivo | Lado | Arquivo | Lado |
| --- | --- | --- | --- |
| `SKYBOX11` | −x | `SKYBOX14` | −y |
| `SKYBOX12` | +y | `SKYBOX15` | cima |
| `SKYBOX13` | +x | `SKYBOX16` | baixo |

- As 12 arestas são comparadas ponto a ponto depois da perda de cor do PCX. Média acima de 10 ou ponto acima de 60 é recusado, a não ser que o céu atual já seja assim nessa aresta: o do jogo tem quatro. Quem exporta e devolve sem editar recebe os mesmos bytes.
- Há **um céu só** no jogo, e só aparece em salas marcadas como externas. Hoje é só `TOWN000`.
- A caixa fica parada no mundo, com 400 × 400 × 200 pés. Com a câmera a 24 pés do chão, o horizonte aparece uns 7 graus mais baixo que no panorama. A sala é girada pela campanha (225 graus na cidade); `sky preview` diz onde cada coisa aparece.
- Linha fina nas quinas: o motor mistura a borda da textura com preto (`GL_CLAMP`). Não é emenda errada. O lote 66 já corrige isso no motor.

## Paisagem em volta de uma sala

`sfpipe-backdrop` põe um anel de cartões com uma textura recortada fora das paredes, em um espaço livre da sala. São 48 triângulos no exemplo `treeline.json`.

![Mata atrás da paliçada](studio/mata.jpg)

- Usa `NOHEIGHT`: ninguém sobe nem esbarra. A sala é comparada antes de gravar.
- O raio tem de passar das paredes, e nada pode passar de 127 pés do centro da sala: é o maior número que o formato guarda.
- Depende do raio e da altura: na câmera normal, que olha para baixo, quase não aparece. Serve mais para câmera baixa e entradas.

## Luz

| Tipo | Onde está | Pode mudar? |
| --- | --- | --- |
| Material | textura, `PAPERDOLL`, `SMOOTH`, `NOLINE` | sim, `material apply` |
| Geometria | normais e cantos da sala | sim, no Blender, pelo Lote 58 |
| Luz geral | um sol fixo (1, 0.5, −1) e 25% de luz de todo lado, em `room.c` | não por arquivo |
| Cor do dia | `kz_daylight`, só em `TOWN000`; `kz_stone` nas cavernas | não por arquivo |
| Lâmpadas, luz por sala, luz pintada | não existem no `.SRF` | não |

A luz é calculada uma vez, ao carregar a sala, e guardada em um byte de cada canto. Partículas e magias não iluminam.

### Proposta de extensão mínima

`light preview` mostra a ideia em um **protótipo isolado**, que só existe em `sfpreview`:

![Luz do jogo e protótipo](studio/luz.jpg)

```bash
python3 studio.py light preview JOGO TOWN000 --sun 1,0.4,-0.45,0.08 --lamp 0,0,9,30,170 --out luz
```

Para levar ao jogo bastariam, em um lote próprio:

1. ler um arquivo de texto opcional por sala (`TOWN000.LIT`) com linhas `sun X Y Z LUZ` e `lamp X Y Z RAIO FORÇA`;
2. passar o sol lido, ou o fixo de hoje, para `room_setup_lighting`, que já recebe os dois números;
3. depois dela, somar cada lâmpada ao byte 25 dos cantos dentro do raio.

São cerca de 60 linhas em `room.c`, sem mudar o formato das salas, sem custo por quadro e sem diferença nas salas sem arquivo. Um teste confirma que o protótipo com os números do jogo dá a mesma imagem, ponto a ponto. Limites: a luz só tem a precisão dos cantos da sala, não faz sombra e não tem cor.

## Custos e avisos

`budget` compara com o próprio jogo e avisa quando algo passa de 99 em cada 100 assets iguais.

| Medida | Metade do jogo tem até | 99 de 100 | O maior |
| --- | --- | --- | --- |
| Triângulos de um modelo | 126 | 1.264 | 1.645 |
| Triângulos de uma sala | 242 | 1.223 | 1.940 |
| Materiais de uma sala | 4 | 9 | 11 |
| Memória de texturas de uma sala | 0,7 MB | 1,5 MB | 1,5 MB |
| Memória de uma textura | 16 KB | 1 MB | 1 MB |

Já existem três pares de texturas iguais com nomes diferentes: `=IKISS`/`=IPRITES`, `=KPLOCK`/`=MPLOCK`, `KZLANCE`/`KZSPEAR`. Não foram mexidos.

`--bench` desenha as duas versões em rodadas alternadas, sem placa de vídeo. Só a **razão** entre elas diz algo. Não é uma promessa de FPS.
