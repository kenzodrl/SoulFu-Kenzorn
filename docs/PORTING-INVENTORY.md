# Inventário de sistemas para portabilidade

Este inventário separa fatos confirmados no repositório de tarefas que ainda exigem inspeção do código-fonte original. A existência de um patch não prova que todo o sistema correspondente esteja pronto ou validado.

## Sistemas e evidências disponíveis

| Sistema | Evidência encontrada | Situação para Godot |
|---|---|---|
| Menu principal | Oito ações originais em `WMAIN.SRC` | Visual aprovado; Local Game conectado; outras ações pendentes |
| Local Game | `WMAIN.SRC`, `WSPAWN.SRC`, `WLEAVE.SRC` | Tela de configuração persistente do Player 1 implementada; preview 3D, atributos e início de partida pendentes |
| Personagem — nome/classe | `WSPAWN.SRC`, `SOLDIER0.TXT`, `WIZARD0.TXT`, `WIZARD1.TXT` | Soldier/Wizard e gerador de nomes portados para a tela; geração de nome ainda simplificada, sem reproduzir todas as condições do original |
| Aparência | `WSPAWN.SRC`, `CPLAYER.SRC`, `PLAYER.DAT`, `PLAYERDAT.TXT` | Quatro parâmetros editáveis e persistidos; renderização 3D e regras completas de aparência pendentes |
| Atributos | `WSPAWN.SRC`, `CPLAYER.SRC`, `RANDOM.DAT` | Soldier/Wizard: cinco rolagens reproduzíveis pela tabela original e bônus de classe portados; validar por comparação automatizada com runtime legado |
| Load/Save | Rotas antigas incluem `SYS_LOAD` e `MAPGEN`; upstream inclui correções de save | Formato binário e semântica ainda precisam ser mapeados |
| Network Game | Ação original identificada; o pacote antigo inclui SDL2_net | Protocolo e topologia de rede ainda não auditados |
| Settings | `WSETTING.SRC` | Opções, persistência e defaults a inventariar |
| Controls | `WCONTROL.SRC` | Mapeamentos, dispositivos e rebind a inventariar |
| High Scores | Tela original identificada no pipeline legado | Formato e regras a inventariar |
| Companheiros/IA | Lotes 3 e 4 documentam correções de Apprentice, pathfinding e combate | Reimplementar com testes comportamentais |
| Montarias | Lote 3 registra correção específica do Wuff | Estados e física a mapear |
| Estabilidade de objetos | Lote 5 corrige inicialização de memória de WINDOW em `source/object.c` | Evitar ownership incorreto e arrays paralelos sem tipagem |
| Mundo/mapas | Dados originais são compilados em `datafile.sdf` | Formato de salas, geometria, triggers e assets a mapear |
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

Antes de portar sistemas de jogo, mapear:
1. estruturas de personagem, item, janela, sala e objeto;
2. serialização e versionamento de saves;
3. formatos dos mapas e assets compilados;
4. atualização por frame, física e colisões;
5. regras de combate, dano, estados e equipamentos;
6. ciclo de vida de companheiros, inimigos e montarias;
7. protocolo e mensagens de multiplayer;
8. TODOs originais com classificação de escopo.

Não inferir especificações ausentes apenas a partir dos nomes de arquivos ou de patches isolados.
