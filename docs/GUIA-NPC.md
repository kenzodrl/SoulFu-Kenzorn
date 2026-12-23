# Guia rápido: criar um NPC

Para o Robsinho, ou quem for povoar o jogo. A referência completa é [NPC-PIPELINE.md](NPC-PIPELINE.md).

**A regra:** você escreve uma ficha, a ferramenta faz o script. Não edite o `.SRC` gerado; mude a ficha e monte de novo.

## Preparar, uma vez

```bash
cd tools/asset-pipeline
bash setup.sh blender engine
python3 native/build.py /tmp/jogo
export SFPIPE_PREVIEW=/tmp/jogo/source-tree/sfpreview
python3 sfassets.py stage new teste /tmp/jogo/source-tree/datafile.sdf
```

`teste` é uma cópia. O jogo não é alterado.

## Caminho visual

```bash
mkdir -p fichas
python3 sfassets.py npc edit fichas --stage teste
```

Abra o endereço que aparece. Escolha o tipo, dê um nome, clique em **Criar ficha**, mude os campos, clique no mapa para o lugar e em **Montar e ver no jogo**.

## Caminho por comandos

```bash
python3 sfassets.py npc new guard fichas/porteiro.json
```

Mude a ficha e siga:

```bash
python3 sfassets.py npc check fichas/porteiro.json --source teste
python3 sfassets.py npc build fichas/porteiro.json --stage teste --out scripts
python3 sfassets.py npc place fichas/porteiro.json --stage teste
python3 sfassets.py npc preview fichas/porteiro.json --stage teste --out fotos
python3 sfassets.py npc play fichas/porteiro.json --stage teste --out partida
```

Mudou a ficha? Repita `build` com `--replace`. Mudou o lugar? Comece uma árvore de teste nova: `place` só acrescenta.

## Exemplos para copiar

Em `examples/npc/`:

| Quero | Copie |
| --- | --- |
| alguém que patrulha | `guard.json` |
| alguém que trabalha parado | `smith.json` |
| alguém que cumprimenta | `villager.json` |
| uma missão simples | `fisher.json` |
| placa, caixa ou banco | `notice.json` |

Mude o `id` (`C` e até 7 letras ou números) e o `name`.

## Se for recusado

A mensagem diz o campo e o motivo. As mais comuns:

- `E_PERMIT`: isso muda o jogo. Se é de propósito, acrescente o `--allow` indicado. Se não, tire da ficha.
- `E_PLACE`: o lugar não serve. Escolha outro no mapa.
- `E_COLLISION`: já existe alguém ali, ou o `id` já é usado.

## Entregar

```bash
python3 sfassets.py patch make npcs.patch.json /tmp/jogo/source-tree/datafile.sdf teste --title "Moradores"
```

Entregue **as fichas e o patch**. O patch serve para aquela versão exata da sala; se ela mudar, monte de novo com as fichas.

## Lembre

- Textos no jogo em inglês.
- Quem já foi publicado não sai, não muda de `id` nem de ordem na sala: os salvamentos dependem disso.
- Personagem novo não aparece em campanha antiga, em sala já visitada.
- Olhe as fotos antes de entregar.
