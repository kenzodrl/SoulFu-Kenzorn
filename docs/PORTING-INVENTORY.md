# Inventário de sistemas para portabilidade

Este inventário separa fatos confirmados no repositório de tarefas que ainda exigem inspeção do código-fonte original. A existência de um patch não prova que todo o sistema correspondente esteja pronto ou validado.

## Sistemas e evidências disponíveis

| Sistema | Evidência encontrada | Situação para Godot |
|---|---|---|
| Menu principal | Oito ações originais e respectivos handlers preservados nos scripts antigos | Protótipo de cena iniciado; navegação final pendente |
| Local Game | Handler original identificado no menu | Fluxo de sessão e entrada de partida pendentes |
| Load/Save | Rotas antigas incluem `SYS_LOAD` e `MAPGEN`; upstream comunitário inclui correções de save | Formato binário e semântica ainda precisam ser mapeados |
| Network Game | Ação original identificada; o pacote antigo inclui SDL2_net | Protocolo e topologia de rede ainda não auditados |
| Settings | Tela original identificada no pipeline legado | Opções, persistência e defaults a inventariar |
| Controls | Tela original identificada no pipeline legado | Mapeamentos, dispositivos e rebind a inventariar |
| High Scores | Tela original identificada no pipeline legado | Formato e regras a inventariar |
| Personagens | Código original e dados compilados fazem parte da base SoulFu | Modelo de entidade e serialização a mapear |
| Companheiros/IA | Lotes 3 e 4 documentam correções de Apprentice, pathfinding e combate | Reimplementar com testes comportamentais |
| Montarias | Lote 3 registra correção específica do Wuff | Estados e física a mapear |
| Estabilidade de objetos | Lote 5 corrige inicialização de memória de WINDOW em `source/object.c` | Não portar o bug; reproduzir ownership seguro |
| Mundo/mapas | Dados originais são compilados em `datafile.sdf` | Formato de salas, geometria, triggers e assets a mapear |
| Combate/equipamentos | Documentação de lotes registra arcos, magias, Gonne, escudo e slots | Regras completas e balanceamento ainda precisam ser inspecionados |
| Renderização 3D | A base original usa engine C própria | Reimplementação é um subsistema grande; não é substituída pelo protótipo UI |

## Melhorias de gameplay a preservar

### Lote 3
- Coleta de corações por companheiros considera a proximidade do aliado mais ferido ao mesmo coração.
- Apprentice verifica a conectividade de rotas antes de perseguir corações e contêineres.
- Ordens FOLLOW, ATTACK, WANDER, RALLY, DOOR e THROUGH respeitam rotas válidas.
- Wuff cancela a carga de bloqueio antes da liberação sintética de botões ao desmontar.
- Proteções existentes contra lava, buracos e afogamento são preservadas; o lote não afirma resolver todo pathfinding.

### Lote 4
- Corrige erro de comparação onde deveria haver atribuição na transição de ATTACK para ATTACK_FOLLOW do Apprentice quando não há escudo.
- Não altera dano, alcance, cadência ou balanceamento.

### Lote 5
- Corrige o caso WINDOW de `obj_spawn()`: a inicialização deve limpar `main_window_data[i]`, não `main_character_data[i]`.
- A nova arquitetura deve evitar o tipo de corrupção de memória por ownership incorreto, em vez de reproduzir arrays paralelos sem tipagem.

## Próxima auditoria de código necessária

Antes de portar qualquer sistema de jogo, obter a árvore completa da base upstream fixada e mapear:
1. estruturas de personagem, item, janela, sala e objeto;
2. serialização e versionamento de saves;
3. formatos dos mapas e assets compilados;
4. atualização por frame, física e colisões;
5. regras de combate, dano, estados e equipamentos;
6. ciclo de vida de companheiros, inimigos e montarias;
7. protocolo e mensagens de multiplayer;
8. TODOs originais com classificação de escopo.

Não inferir especificações ausentes apenas a partir dos nomes de arquivos ou de patches isolados.
