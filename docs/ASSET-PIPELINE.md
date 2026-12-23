# Pipeline de assets (Lote 52)

Ferramenta para as IAs tirarem um asset do jogo, editarem e colocarem de volta, sem abrir programas à mão. Fica em `tools/asset-pipeline/`. Não muda o jogo, os workflows existentes nem os saves. Para salas e cenários (`.SRF`), veja [MAP-PIPELINE.md](MAP-PIPELINE.md). Para NPCs, diálogos e objetos, veja [GUIA-NPC.md](GUIA-NPC.md) e [NPC-PIPELINE.md](NPC-PIPELINE.md). Para materiais, céu, luz e efeitos, e para a entrada única de tudo, veja [KENZORN-STUDIO.md](KENZORN-STUDIO.md).

![Partida real, antes e depois](asset-pipeline/partida-antes-depois.jpg)

*Capturas do jogo em partida. Em cima, os assets de hoje; embaixo, três edições de teste feitas por este pipeline: textura repintada, malha do Long Bow maior e com pontas novas, animação de andar do Tranch com saltos. A roupa sorteada pelo jogo muda de uma partida para outra. Essas edições não entram no jogo de produção.*

## Como usar (para a IA)

Trabalhe em `tools/asset-pipeline/`. `JOGO` é um `datafile.sdf` ou uma pasta `datadir`. O original nunca é escrito: a ferramenta recusa qualquer saída dentro dele (`E_PROTECTED`).

```bash
bash setup.sh blender engine          # Ubuntu/Debian 24.04; sem palavras: só o Python
python3 native/build.py /tmp/jogo     # jogo de teste para Linux, lê os passos do windows-build.yml
bash examples/demo.sh /tmp/jogo /tmp/demo   # o caminho inteiro, do export à partida
```

O último comando é o exemplo completo e testado no CI. Passo a passo:

```bash
JOGO=/tmp/jogo/source-tree/datafile.sdf
export SFPIPE_PREVIEW=/tmp/jogo/source-tree/sfpreview

python3 sfassets.py search $JOGO wildwood                       # nome do jogo ou do arquivo
python3 sfassets.py stage new teste $JOGO                       # árvore de teste isolada
python3 sfassets.py export $JOGO edicao LBOW =ILBOW --blend     # GLB, .blend, PNG e metadados
#   ... editar edicao/LBOW/LBOW.blend (ou o .glb) e edicao/textures/=ILBOW.png ...
python3 sfassets.py import edicao/LBOW/LBOW.blend --stage teste --out resultado
python3 sfassets.py import edicao/textures/=ILBOW.png --stage teste --out resultado
python3 sfassets.py verify teste
python3 sfassets.py stage package teste                         # teste/datafile.sdf
python3 sfassets.py preview LBOW imagens --source teste/datafile.sdf --before $JOGO
python3 sfassets.py stage revert teste LBOW.DDD                 # ou sem nome: desfaz tudo
```

Editar no Blender sem janela: `blender -b --factory-startup --python blender/bridge.py -- run ARQUIVO.blend SCRIPT.py`. Exemplos prontos em `examples/`: `bow_spikes.py` (malha), `hop.py` (animação), `repaint.py` (textura).

### Comandos

| Comando | O que faz |
| --- | --- |
| `inventory JOGO PASTA [--baseline ORIGINAL]` | Lista tudo em TXT, JSON e CSV: tipo, tamanho, hash, origem, categoria, quem usa, o que usa, estado de suporte |
| `search JOGO PALAVRAS` | Acha por nome do jogo ou nativo e mostra quem usa |
| `extract JOGO PASTA [NOMES] [--type PCX] [--png]` | Copia os arquivos originais, sem alteração |
| `export JOGO PASTA NOMES [--category C] [--blend] [--obj] [--set N]` | Arquivos para editar. `--set` escolhe a combinação de texturas |
| `character JOGO PASTA CPLAYER class=ELF eqleft=60` | Personagem montado (corpo, equipamento, animações) em um GLB, com manifesto das peças. Só para ver: edite as peças uma a uma |
| `import ARQUIVO [--stage T] [--name NOVO.DDD]` | Edição de volta ao formato nativo, com relatório de diferenças e hashes. Só altera a árvore de teste se `--stage` for dado |
| `convert JOGO MALHA MODELO NOME PASTA` | Malha externa (GLB, OBJ, FBX, STL, .blend) vira modelo novo, com o esqueleto e as animações do modelo indicado |
| `verify ALVO [--round-trip]` | Confere um jogo, uma árvore de teste ou um arquivo. `--round-trip` exporta e importa tudo sem editar |
| `stage new / apply / status / revert / package` | Árvore de teste com histórico e cópia de segurança |
| `preview ALVO PASTA --source J [--before J2] [--motion walk]` | Imagens tiradas pelo próprio motor. Com um `.blend`, imagens do Blender, rotuladas como tal |
| `patch make / show / check / apply / revert` | Um arquivo JSON com a edição, conferido por hash e reversível. Veja [MAP-PIPELINE.md](MAP-PIPELINE.md) |
| `gallery JOGO PASTA [--only TEXTO] [--blender MODELO]` | Página HTML local com tudo, filtros e capturas do motor |
| `codes` | Lista os códigos de erro |

Todos têm `--help`. Saída: JSON. Código de saída: 0 certo, 1 a verificação achou diferença, 2 recusado, com `[E_CODIGO] motivo`.

`native/play.py SFPLAY DATAFILE PASTA --compare OUTRO` joga alguns segundos da partida real, com o piloto de testes de `qa/nav.h`, e junta as imagens. Usa uma pasta pessoal vazia: não lê saves nem configurações.

### Opções do `import` que mudam o resultado

Desligadas por padrão; sem elas a ferramenta recusa e explica.

`--new-length` outra duração de animação · `--add-clips` ação nova (nome de ação do motor, ex. `special_3`) · `--keep-missing` usa a original quando falta uma animação · `--rebind` aceita outra pose de encaixe da pele · `--rescale` aumenta a escala se a malha ficou grande demais · `--reduce-weights` mantém os dois ossos mais fortes por vértice · `--allow-resize` outro tamanho de textura · `--keep-original-bytes` devolve o arquivo antigo se nenhum pixel mudou

### Regras ao editar

- Não renomeie ossos (`s0.b03 ...`), malhas (`s0.mesh`), animações (`a002_walk`) nem materiais (`L0` a `L3` são as quatro camadas do motor).
- Mantenha juntos `NOME.glb`, `NOME.model.json` e `NOME.native.DDD`.
- Armas têm três formas no mesmo lugar: guardada, na mão e atacando. Edite as três.
- A cena do Blender fica em 125 quadros por segundo; o jogo usa 62,5.
- Texturas: lados de 8 a 512, potência de 2. Nomes com `=` ou `-` têm transparência pela cor do canto superior esquerdo, que precisa ficar transparente.
- O relatório traz `used_by`. Texturas de cor são muito divididas: `DYELLOW.PCX` aparece em 36 lugares. Para mudar um só item, crie uma textura nova com `--name`. Usá-la exige mudar o script do item, o que é trabalho de outro lote.

## Como os assets funcionam (auditoria)

Base: SoulFu `ac6840327d61d279305f12a135e84678626677c8` mais os passos do `windows-build.yml` na revisão `f73b5656dafbfddc6eb331d128bbe29e9f4c7dce` (v0.37.3).

| Etapa | Arquivos |
| --- | --- |
| Fonte editável, em `datadir` | DDD (modelo), PCX e JPG (textura), SRC (script), SRF (sala), TXT, OGG, MUS, DAT |
| Gerado no build | RUN (SRC compilado pelo `ssc`), LAN (idiomas, `slc`), os `KZ*` dos lotes (`models.py`, `*_art.py`, `native-menu/`) |
| Pacote | `datafile.sdf`, pelo `sdp`; nomes com mais de 8 letras são cortados |
| Só na memória do jogo | RDY (DDD decodificado por `dcodeddd.c`) e RGB (PCX ou JPG decodificado). Por isso os scripts dizem `TRANCH.RDY` e `DYELLOW.RGB` |

- Um DDD traz formas (malhas), ossos, tamanhos de junta, até quatro camadas de textura e todos os quadros: juntas, direção dos ossos, eventos (passos, golpes), movimento de raiz e sombras.
- O personagem é montado pelo `ModelSetup` do script: um corpo só com ossos e várias peças que seguem esses ossos pelo número. `PLRFULL0.DDD` não é o personagem. A ferramenta lê e executa esses scripts, então roupa e textura vêm da classe e do item certos, não do nome parecido.
- `X.PCX` e `X.JPG` virariam a mesma textura `X.RGB`: isso é recusado (`E_COLLISION`).
- Reaproveitado: `sdp`, `ssc` e o motor (prévia e partida), os passos do build, o piloto `qa/nav.h`. Os leitores parciais de `lote-19` e `lote-38` serviram de referência; o leitor novo foi preciso porque nenhum lia e gravava todos os campos.

## Inventário real

| Tipo | Original | Kenzorn | Novos | Editável aqui |
| --- | ---: | ---: | ---: | --- |
| DDD | 257 | 283 | 26 | sim |
| PCX | 366 | 456 | 90 | sim |
| JPG | 308 | 328 | 20 | sim, com perda de JPEG |
| SRC | 256 | 276 | 20 | extrai; lido para achar relações |
| RUN | 256 | 276 | 20 | extrai |
| SRF | 146 | 146 | 0 | tudo (Lote 58, [MAP-PIPELINE.md](MAP-PIPELINE.md)) |
| OGG, MUS, DAT, LAN, TXT | 251 | 251 | 0 | extrai |
| **Total** | **1840** | **2016** | **176** | |

- Modelos e texturas sem uso conhecido: 124, entre eles `TRIDENT.DDD`, `MINIGON.DDD`, `COPTER.DDD`, `HOUSE02.DDD`. Podem ser sobras do jogo original ou nomes montados dentro de um script, que a leitura automática não resolve.
- Defeito do jogo original: `SEWERBS0.SRF` pede `HOUSE02.DD`, que não existe.
- Os RUN aparecem quase todos como "modified" porque o compilador do jogo gera bytes diferentes a cada build. Compare pelos SRC.

## Formatos e versões

| | |
| --- | --- |
| Modelo | GLB (glTF 2.0) mais `NOME.model.json`, esquema `sfpipe-model` v1. O GLB leva malha, UV e material por camada, pesos, ossos e todas as animações. O JSON leva o que o glTF não tem: tamanhos de junta, eventos, movimento de raiz, sombras, marcas das camadas |
| Textura | PNG mais `NOME.texture.json`, `sfpipe-texture` v1. `NOME.engine.png` mostra a transparência como o motor faz |
| Personagem | GLB mais `NOME.character.json`, `sfpipe-character` v1: peça, modelo, hash, cor, textura e camada |
| Árvore de teste | `manifest.json`, `sfpipe-stage` v1: `files` (hash inicial de tudo) e `changes` (`number`, `name`, `before`, `after`, `bytes`, `note`) |
| Inventário | `sfpipe-inventory` v1 |

Testado com Python 3.12 e 3.13, numpy 1.26 a 2.5, Pillow 10.3 a 13, Blender 4.0.2 (Ubuntu 24.04). Texturas, GLB e árvore de teste também rodam no Windows. A prévia do motor, a partida e a galeria precisam do Linux.

## Resultados dos testes

| Verificação | Resultado |
| --- | --- |
| Modelos, ida e volta por GLB, sem editar | 283 de 283 (Kenzorn) e 257 de 257 (original) idênticos byte a byte, sem usar o atalho dos bytes originais |
| PCX, ida e volta por PNG | todos com pixels e transparência iguais; 83 do Kenzorn e 1 do original mudam só a forma de guardar |
| JPG, ida e volta por PNG | perda da compressão: erro médio máximo de 2,29 em 255; o limite aceito é 4 |
| Validador glTF da Khronos | 283 GLB, 0 erro |
| Ida e volta passando pelo Blender | 283 modelos abertos e salvos no Blender 4.0.2 sem editar: 281 idênticos byte a byte, `LIZZANIM` com o mesmo conteúdo em outros bytes, `WUFFBOD2` diferente (ver limites) |
| Edição real de malha | Long Bow, espada, machado de arremesso, Wildwood Bow, lança, tanque do Gnome: só os vértices editados mudam; ossos e animações ficam |
| Edição real de animação | Wuff, Tranch, Bat, Dragon e as cinco formas do Druid (lobo, aranha, urso, morcego, dragão): só as ações editadas mudam, com eventos iguais |
| Montagem | 9 personagens (Soldier, Elf, Gnome, Druid, Druid lobo, Wuff, Dragon, Tranch, Bat), vértices do GLB contra os do motor: diferença menor que 0,1 unidade |
| Entradas ruins | cortes, índices, coordenadas, juntas, pesos, nomes, colisões, metadados trocados e centenas de arquivos corrompidos ao acaso: sempre recusa clara, original intacto |
| Mesma entrada, duas vezes | mesmos arquivos; o pacote do exemplo sai com o mesmo hash, inclusive passando pelo Blender |
| Motor | textura, arma e criatura editadas aparecem na prévia e em partida |

![Prévia do motor, antes e depois](asset-pipeline/motor-antes-depois.jpg)

*Capturas do motor, não do Blender. Linhas `before` e `after` com a mesma câmera.*

![Galeria](asset-pipeline/galeria-motor-e-blender.jpg)

*A galeria separa a captura do motor (verde) da prévia de edição no Blender (laranja), que não tem contorno nem luz do jogo.*

Rodar: `python3 -m unittest discover -t . -s tests`. Com `SFPIPE_GAME`, `SFPIPE_ORIGINAL` e `SFPIPE_PREVIEW` entram os testes com o jogo. O workflow `asset-pipeline.yml` faz os dois e guarda galeria, inventário e imagens por 30 dias.

## Limites conhecidos

- **Contorno, brilho e camadas** do motor não existem no GLB: camadas `enviro` aparecem no Blender como cor lisa. O dado volta intacto. Julgue a aparência pelas capturas do motor.
- **`KZDBEAR`** tem ossos com direção inclinada, que o glTF não mostra: no Blender a pose difere até 0,23% do tamanho. No jogo não muda nada.
- **`WUFFBOD2`** perde no Blender dois triângulos sem área, invisíveis no jogo. Direto pelo GLB, nada se perde.
- **Pele de malha externa** (`convert`) é automática e nem sempre boa. O relatório diz `good`, `check the preview` ou `poor`. Armas e corpos simples funcionam bem; criaturas com asas ou partes finas pedem ajuste. Não há rigging universal.
- **`convert`** não traz as camadas extras do modelo base, como o rastro do golpe.
- **Limites do motor**: 16.384 vértices, UVs e triângulos por forma, 255 ossos, dois ossos por vértice, 4 camadas.
- Modelos cujos quadros ficam em outro arquivo são recusados (`E_LINK`). Nenhum dos 283 é assim.
- Sons, músicas, idiomas e scripts são só extraídos.

## Códigos de erro

| Código | Motivo |
| --- | --- |
| `E_TRUNCATED` | arquivo cortado |
| `E_TRAILING` | sobram bytes no fim |
| `E_HEADER` | cabeçalho com valor que o motor não aceita |
| `E_LIMIT` | passou de um limite do motor ou do formato |
| `E_RANGE` | coordenada, UV ou escala não cabe no formato, ou não é um número |
| `E_INDEX` | triângulo ou quadro aponta para algo que não existe |
| `E_DEGENERATE` | triângulo sem área |
| `E_JOINT` | osso ou vértice ligado a junta ou osso que não existe |
| `E_WEIGHT` | peso que o motor não representa |
| `E_RIG` | o esqueleto não confere com o nativo |
| `E_ANIM` | animação faltando, sobrando ou com outra duração |
| `E_LINK` | os quadros ficam em outro arquivo |
| `E_TEXTURE` | tamanho, paleta, transparência ou formato de textura inválido |
| `E_MISSING` | arquivo ou asset não encontrado |
| `E_NAME` | nome fora do padrão 8.3 do SoulFu |
| `E_COLLISION` | dois arquivos virariam o mesmo asset |
| `E_UNSUPPORTED` | fora do que a ferramenta suporta |
| `E_GLB` | GLB inválido ou incompleto |
| `E_SIDECAR` | metadados faltando, danificados ou de outro asset |
| `E_PROTECTED` | o destino é um original e não pode ser escrito |
| `E_SDF` | pacote de dados inválido |
| `E_FILE` | o sistema não leu ou não gravou o arquivo |
| `E_TOOL` | falta um programa, como o Blender ou o sfpreview |
| `E_NATIVE` | o próprio motor recusou o asset |
| `E_GAMEPLAY` | a edição da sala muda colisão, objetos, paredes, rotas ou cabeçalho sem permissão |
| `E_PATCH` | patch danificado ou feito para outra versão do arquivo |
| `E_MANIFEST` | manifesto da árvore de teste danificado ou alterado à mão |

## Integração

- Só arquivos novos: `tools/asset-pipeline/`, `docs/ASSET-PIPELINE.md`, `docs/asset-pipeline/` e `.github/workflows/asset-pipeline.yml`. Sem conflito com Druid ou Sniper; pode entrar em qualquer ordem.
- Base: `f73b565` (v0.37.3). Testado também junto de `integration/v0.37.1` em `3b0b5c9` (v0.37.6): mesmos testes e mesma partida, tudo passa.
- `native/build.py` lê os passos do `windows-build.yml` e de `qa/probe.sh` pelo nome. Se um desses nomes mudar, ele para e diz qual.
- A licença e os créditos do SoulFu continuam os mesmos. O código deste diretório que entra no jogo de teste (`native/preview.c`) segue a GPL do motor. As imagens são do próprio jogo.
