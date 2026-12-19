# Investigação — preview fiel do personagem

## Decisão de arquitetura

Não reimplementar o renderizador 3D do SoulFu em Godot e não substituir o motor original para resolver o preview. A base de desenvolvimento do jogo continua sendo o código nativo original, com patches pequenos e reversíveis sobre os arquivos necessários.

A branch experimental `godot/soulfu-kenzorn-rebuild` contém uma interface independente e um parser incompleto de DDD. Ela não deve ser tratada como substituta do jogo original nem mesclada à linha nativa para resolver este problema.

## Descoberta principal

O motor original já implementa a prévia correta do personagem na tela `WSPAWN.SRC`. A rotina `Refresh()`:

1. chama `ClassSetup()` ou `MonsterSetup()`;
2. executa `CPLAYER.ModelSetup()` para montar o personagem;
3. obtém a ação e o frame de animação com `SYS_MODELACTIONSTART`, `SYS_MODELMAXFRAME` e `SYS_MODELFRAMEACTIONNAME`;
4. abre a viewport com `Window3DStart()`;
5. posiciona câmera e alvo com `Window3DPosition()`;
6. desenha esqueleto, sombra e partes do personagem com `Window3DModel()`;
7. fecha a viewport com `Window3DEnd()`.

A rotina original já apresenta os modelos do corpo e equipamento usando os slots do motor: base, pernas, tronco, braços, ombreiras, pés, cabeça, cabelo, boca, olhos e armas.

## Como o personagem é montado

Em `CPLAYER.SRC`, `ModelSetup()`:

- lê os campos `eqcol01` e `eqcol23`;
- consulta `PLAYER.DAT` para obter variações de pele, cabeça, cabelo, boca, chapéu, túnica e calças;
- considera classe, equipe e equipamento;
- escolhe os modelos `.RDY` adequados para cada slot;
- atribui quatro canais de textura `.RGB` a cada parte;
- usa `PLAYER.RDY` ou `PLAYERSM.RDY` como esqueleto, conforme a classe.

A deformação das partes pelo esqueleto é realizada pelo renderizador nativo em `source/render.c` (incluindo `render_crunch_vertex()`). Os arquivos `PLRFULL0.DDD` não são, isoladamente, o personagem completo: são dados de modelo e não substituem a montagem feita por `ModelSetup()`.

## Causa da falha da prévia experimental

O parser Godot tentou tratar `PLRFULL0.DDD` como uma malha completa e atribuiu materiais aproximados aos canais. Isso não reproduz:

- o esqueleto compartilhado e sua pose;
- a seleção de partes por classe/subtipo;
- o posicionamento e skinning de cada peça;
- as texturas e cores originais;
- as relações entre equipamento e aparência.

O resultado fragmentado observado no Windows era, portanto, consequência de uma abordagem incompatível com a arquitetura original, não um simples problema de câmera ou escala.

## Plano de correção com escopo mínimo

1. Manter a linha nativa do SoulFu e seu fluxo de compilação Windows.
2. Preservar `CPLAYER.SRC`, `WMODELER.SRC`, o carregamento de modelos e o renderizador nativo.
3. Fazer as alterações visuais necessárias diretamente na tela original `WSPAWN.SRC`, que já oferece preview animado e atributos reais.
4. Adaptar apenas layout, enquadramento, textos e interação da tela de criação, sem duplicar a lógica de classe, atributos, aparência, animação ou renderização.
5. Se uma nova interface externa continuar necessária, conectá-la ao fluxo nativo existente em vez de portar o renderizador 3D.
6. Manter o preview experimental desativado; não exibir a malha incompleta.
7. Validar aplicação do patch, compilação dos scripts, build nativo e teste visual/funcional no Windows antes de gerar nova versão.

## Critério de aceite

A prévia só será considerada corrigida quando mostrar um personagem inteiro, com as partes e texturas corretas para a classe e a variação escolhidas, usando a animação original. Alterações de aparência devem continuar atualizando o modelo sem quebrar os demais controles e sem modificar o comportamento de jogo não relacionado.

## Fontes consultadas

Repositório comunitário de referência `soulfu-dev/soulfu`, commit `ac6840327d61d279305f12a135e84678626677c8`:

- `datadir/WSPAWN.SRC` — fluxo original da tela de criação e viewport 3D.
- `datadir/CPLAYER.SRC` — montagem das partes e seleção de texturas.
- `datadir/PLAYER.DAT` — tabelas de variação do personagem.
- `datadir/WMODELER.SRC` — slots e atualização de modelos.
- `source/render.c` — deformação das partes pelo esqueleto.
- `source/dcodeddd.c` — decodificação de modelos DDD.
