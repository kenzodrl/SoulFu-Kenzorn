# Kenzorn Studio (Lote 62)

Uma bancada só para tudo que é feito para o jogo. Funciona fora do jogo e **nunca** vai no executável dos jogadores.

```bash
cd tools/asset-pipeline
python3 studio.py            # os módulos e os comandos
python3 studio.py doctor     # o que funciona neste computador
```

| Módulo | Para quê | Guia |
| --- | --- | --- |
| `models` | modelos, texturas, animações (Lote 52) | [ASSET-PIPELINE](ASSET-PIPELINE.md) |
| `maps` | salas e cenários (Lote 58) | [MAP-PIPELINE](MAP-PIPELINE.md) |
| `npcs` | moradores, conversas, objetos (Lote 61) | [GUIA-NPC](GUIA-NPC.md) |
| `materials` | materiais, paletas, luz, céu, paisagem (**novo**) | [MATERIALS-PIPELINE](MATERIALS-PIPELINE.md) |
| `effects` | partículas, magias, impactos, sinais (**novo**) | [EFFECTS-PIPELINE](EFFECTS-PIPELINE.md) |

`stage`, `patch` e `codes` servem a todos. `sfassets.py` continua funcionando igual; `studio.py` chama o mesmo código e só acrescenta a lista e o `doctor`. Tudo é por comando, responde em JSON e devolve 0 (certo), 1 (uma conferência achou problema) ou 2 (pedido errado). Não há serviço pago nem clique obrigatório.

**Tudo aqui é teste.** Nenhum exemplo está na campanha.

![Efeitos de teste, no motor](studio/efeitos.jpg)

## Guia rápido

Para o Robsinho, ou quem for criar visual para o jogo.

### Preparar, uma vez (Ubuntu ou Debian 24.04)

```bash
cd tools/asset-pipeline
bash setup.sh blender engine
python3 native/build.py /tmp/jogo
export SFPIPE_PREVIEW=/tmp/jogo/source-tree/sfpreview
export JOGO=/tmp/jogo/source-tree/datafile.sdf
python3 studio.py doctor $JOGO
python3 studio.py stage new teste $JOGO
```

`teste` é uma cópia. O jogo não é alterado. No Windows, tudo que só usa Python funciona (conferir, criar, patch). Fotos, filmes e compilação de scripts pedem Linux; no Windows, use WSL.

### Um efeito

```bash
cp examples/effects/ward.json meu.json      # mude "id", "name", cores e números
python3 studio.py effect check meu.json --source $JOGO
python3 studio.py effect preview meu.json --source $JOGO --out filme
```

Abra `filme/KX....html` no navegador: pausa, quadro a quadro, fundos e distâncias. Bom? Grave:

```bash
python3 studio.py effect build meu.json --stage teste
```

### Uma textura nova em uma sala

```bash
python3 studio.py material uses MPFL07A.JPG --source $JOGO     # quem usa
python3 studio.py light explain $JOGO TOWN000                  # os espaços da sala
python3 studio.py material preview examples/materials/stone.json --source $JOGO --room TOWN000 --slot 10 --out fotos
python3 studio.py material build examples/materials/stone.json --stage teste
python3 studio.py material apply examples/materials/stone.json --stage teste --room TOWN000 --slot 10
```

### Um céu

```bash
python3 studio.py sky export --source $JOGO --out ceu          # seis PNG e sky.json
python3 studio.py sky preview ceu/sky.json --source $JOGO --out fotos
```

### Empacotar e desfazer

```bash
python3 studio.py stage package teste
python3 studio.py patch make meu.patch.json $JOGO teste/datafile.sdf --title 'O que muda'
python3 studio.py patch check meu.patch.json $JOGO
python3 studio.py patch apply meu.patch.json OUTRO_TESTE
python3 studio.py patch revert meu.patch.json OUTRO_TESTE
```

O patch leva só o que mudou, com o hash de antes e de depois. Depois de `revert`, os bytes são os originais.

### Se for recusado

A mensagem começa com um código, como `[E_COLLISION]`, e diz o que fazer. `python3 studio.py codes` explica todos.

### Ver tudo de uma vez

```bash
bash examples/studio_demo.sh /tmp/jogo /tmp/studio     # abra /tmp/studio/gallery/index.html
```

## Como está montado

```
studio.py ─ sfassets.py            entrada única e comandos
   └ sfpipe/modules/*.py           um arquivo por módulo, achado sozinho
        └ sfpipe/*.py              biblioteca comum
             staging  patch        árvore de teste, histórico, patch, volta
             textures ddd srf sdf  formatos do jogo
             native   preview      motor de verdade, fotos
             room_import.guard     colisão, portas, caminhos e objetos iguais
             made                  scripts feitos pela ferramenta
native/                            sfpreview e sfplay, só na cópia de teste
examples/                          fichas, patches e demonstrações
```

### Acrescentar um módulo

Crie `sfpipe/modules/som.py`. Nada mais precisa mudar:

```python
"""Sounds and music."""
from ..cli import show, source_of

TITLE = 'Sounds and music'
DOC = 'docs/SOUND-PIPELINE.md'
COMMANDS = ('sound',)

def run(args):
    show({'sounds': [n for n in source_of(args.source).names()
                     if n.endswith('.OGG')]})
    return 0

def register(add):
    p = add('sound', run, 'Sounds of the game')
    p.add_argument('source')
```

| Regra | Por quê |
| --- | --- |
| gravar só com `stage.apply` ou `apply_all` | histórico, pacote e patch vêm de graça |
| erro com `AssetError('E_...', texto)` | a pessoa recebe o código e o conserto |
| um script gerado entra em `made.WRITERS` | só esses passam pelo patch |
| mudança em sala passa por `room_import.guard` | colisão e portas não mudam sem permissão |
| a ficha é a fonte; o arquivo do jogo é o resultado | dá para refazer sobre outra versão |

Uma interface gráfica futura deve chamar estes comandos, como faz a página `npc edit`. Este lote não fez uma janela para o Studio inteiro: a página quadro a quadro e a galeria são arquivos HTML prontos.

## Validação

@@VALIDATION@@

### Desempenho

- Prévia e testes usam desenho por software. **Nenhum número daqui é FPS de um computador real.**
- Cada efeito declara partículas ao mesmo tempo, quantas nascem, quando acaba e memória de textura. A contagem é conferida no motor.

@@BENCH@@

### Não validado

- FPS em computadores com placa de vídeo.
- Volume e gosto dos sons: sem áudio neste ambiente.
- O pacote Windows **com** estes exemplos: eles não vão para o jogo. O CI do Windows confere o jogo sem eles e os testes da ferramenta que só usam Python.
- Efeitos ligados a magias de verdade: seria mudança de jogo.
- Tela dividida no CI: esta base (v0.38) não tem o recurso. O teste foi feito à parte, na v0.39.1 (abaixo).
- Leitura artística: a ferramenta mede contraste e tamanho, não diz se ficou bonito.

### Tela dividida

`native/split_proof.py` joga a mesma luta, com os mesmos botões e a mesma sorte, com 2, 3 e 4 jogadores, na v0.39.1 (`e0c2608`), em um checkout separado que não foi publicado nem alterado.

@@SPLIT@@

![Quatro jogadores, tela única e dividida, com os mesmos efeitos](studio/tela-dividida.jpg)

Para repetir, com uma cópia da v0.39 e este `tools/asset-pipeline` dentro dela:

```bash
python3 native/build.py /tmp/jogo39
python3 native/split_proof.py /tmp/jogo39/source-tree ../../qa/nav /tmp/divisao
```

## Integração

- Base: `lote-61-npc-authoring-pipeline` em `29410df`, que traz os Lotes 52, 58 e 61. Integre antes os PRs 16 e 17.
- Mudou só `tools/asset-pipeline/`, `docs/` e `asset-pipeline.yml`. Motor, scripts, salas e o build do Windows são os mesmos.
- `studio.py doctor` confere que nenhum arquivo de build do jogo cita a ferramenta.
- Os patches de exemplo valem para `TOWN000` desta base. Para a cidade do Lote 66, refaça a partir das fichas: `build`, `apply` ou `place`, `patch make`.
- `native/preview.c` ganhou ordens (efeitos, projéteis, vistas extras, protótipo de luz). Entra só na cópia privada de teste.
