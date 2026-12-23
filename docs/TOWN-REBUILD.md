# Cidade inicial 3D — v0.39.0

## Geometria
Reforma da TOWN000: 2,03 vezes a area anterior, muralhas com espessura real, torres, portais originais, seis casas, praca com fonte, jardins, lago e pier. 4 lojas e trajetos preservados. Terreno externo e margem nao jogavel fora do perimetro; fundo pintado continuo e correcao da amostragem de borda. 32 campanhas antes e depois com reachability e seed replay.

- Map tool: Claude PR #16, patch SHA b005685c07b105cd7ccceb7f29e9ce6bf79dfc13475b9c4a0b87862e2ca1b5b0.
- Native architecture: 51242238307, commit a2cc96e5597137d0fb17077c2ab6c83fcd4de8ac.

## Residentes
Oito fichas em lote-67-town-routines/fichas, feitas com a ferramenta Claude PR #17, pin 4d4a9598b92064b16861d4e9f6bf56a990532b6b. O patch foi produzido pela ferramenta com modelos, texturas e cores exatamente iguais aos aprovados; troca somente os oito registros de posicionamento e adiciona oito scripts e KZNPC/KZTALK/KZFLAG. Sem combate, XP, recrutamento, recompensas ou pesca. Guardas patrulham, ferreiro trabalha, moradores possuem postos e percursos; conversas em ingles. O adaptador lote-68-town-dialogue ajusta o template antes da geracao e roteia cada dialogo na tela do jogador. Shared permanece disponivel.

- Validacao nativa: 51242513243 (oito residentes) e 51243087838 (oito residentes e conversas simultaneas nos layouts 2/3/4).
- Commit validado 06b43a6e02be558b7939569536b0ff9984921d84; patch SHA 07040be879907ecbbadae73b4a8708d5ca8e48e6fec90c68fa7943fd839d496f.
- O pacote Windows aplica patches exatos e compila os SRC com ssc; reversao e replay verificados. Teste fisico com controles continua sendo manual.

## v0.39.2 — identidade dos edifícios e circulação

Revisão isolada sobre a v0.39.0 validada, sem mudar objetos, lógica de compras ou economia. Ferroaria, mercado geral, loja de armaduras e loja de magia receberam silhuetas próprias; estalagem com varanda e casa retirada do eixo da via. Texturas de telhas e pedra do SoulFu original, com variação de cor baseada no desenho original. Portões 3D integrados; somente a aparência das portas abertas antigas de TOWN000 fica oculta, mantendo eventos, trancas e transição. As duas dimensões de entrada foram preservadas.

O patch nativo da ferramenta é aef52d824eddfae60ac82686affcc20eb43856c0408dee545795f22af22c3f5f. Validação nativa [51318962404](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51318962404): quatro comércios abriram por contato com os próprios pontos de interação e venderam o item esperado; todos os 11 recipientes e oito residentes foram preservados, com acesso pelo mapa de colisão. As 32 campanhas passaram antes e depois. Compilação e regressão Windows em validação; v1.0 e controle físico continuam pendentes.


The city remains an experimental branch awaiting Kenzo's manual visual approval; main v0.38.1 retains the original map. The revised architecture intentionally reduces roof curvature and asymmetry and joins the end walls to the roof at the same geometry vertices. Native gameplay and route tests passed after the change.
