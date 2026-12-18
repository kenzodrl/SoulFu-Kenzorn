# SoulFu: Kenzorn — Lote 2

## Regra de entrega
As melhorias serão reunidas e revisadas em lote. A compilação Windows só será iniciada quando o lote estiver fechado e os patches tiverem passado pela validação estática e pela compilação dos scripts.

O workflow do Windows permanece manual (workflow_dispatch); alterações no repositório não devem iniciar builds automaticamente.

## Estado atual

### Correção de integração
- Corrigido o caminho do patch auxiliar no workflow: como `git -C source-tree apply` interpreta o caminho a partir de `source-tree`, o arquivo externo deve ser referenciado como `../patches/kenzorn-helpers.patch`.
- A correção foi registrada no workflow, sem iniciar uma nova compilação.

### Comando “Hey!”
- O comando padrão de conversa (`EXPR_ASK`, “Hey!”) e o comando `EXPR_FOLLOW` agora compartilham a mesma rotina de formação (`STANDARD_AISTATE_RALLY`), evitando lógica duplicada.
- Ambos enviam os ajudantes ativos para a formação ao redor do jogador.
- O patch aplica-se à árvore de código com as melhorias anteriores e a compilação local dos scripts com `ssc` terminou sem erros.
- **Pendente:** validar em jogo com companheiros ativos. A compilação do script, isoladamente, não comprova o comportamento em runtime.

### Recuperação de ordens com alvo perdido
- Na rotina de reunião (`RALLY`), se o alvo do comando deixar de existir, o companheiro agora retorna ao estado `FOLLOW` em vez de permanecer indefinidamente em `RALLY` sem destino.
- Na rotina de retorno à porta (`DOOR`), se a referência da porta não estiver mais disponível, o companheiro também retorna a `FOLLOW`, em vez de entrar no estado de ataque sem um alvo válido.
- A alteração reutiliza estados existentes e não cria novos comandos.

### Comando “Through” — destino na porta
- Corrigido um caso de borda em `ITALK.SRC`: quando o jogador está exatamente sobre a porta mais próxima, a distância é zero e a implementação anterior não enviava a ordem.
- O índice da porta também recebe um valor inicial inválido explícito, evitando usar uma variável sem correspondência caso nenhuma porta seja encontrada.

### Sobrevivência de Kittens e Puppies na água
- Aaron lista explicitamente no README que Kittens/Puppies poderiam parar de se afogar tão facilmente.
- O código do motor confirma que `VIRTUE_FLAG_NO_DROWN` impede dano por submersão em água; a exceção do motor mantém o dano de lava ativo.
- O script compartilhado `CKITTEN.SRC` agora atribui essa flag tanto ao Kitten quanto ao Puppy.
- O patch combinado aplica-se sem conflitos e os scripts foram compilados localmente com `ssc`, sem erros.
- **Pendente:** validar em jogo a navegação e o comportamento na água. A flag evita dano por afogamento, mas não garante que a IA escolha rotas seguras.
- **Validação técnica concluída:** gameplay patch + helper patch atualizados aplicados juntos, sem conflitos, em uma cópia limpa do código original; compilação completa dos scripts com `ssc` concluída sem erros, gerando 256 arquivos `.RUN`.
- O comando Hey mantém o ícone ASK na animação do TALK; apenas a rotina de execução foi compartilhada com Follow.
- O comando Through agora aceita distância zero quando o jogador está sobre a porta e inicializa o índice de destino como inválido para o caso de nenhuma porta ser encontrada.

## Investigação para este lote

1. **Água e afogamento de ajudantes:** estudar o comportamento de Kitten/Puppy e a navegação da IA em salas com água. Aaron cita explicitamente que Kittens/Puppies poderiam parar de se afogar com tanta facilidade.
2. **Segurança de navegação:** revisar em conjunto a detecção de buracos, lava e água, verificando se as verificações atuais cobrem destinos e rotas — não apenas o ponto imediatamente à frente.
3. **Ordens de companheiros:** conferir a interação entre “Hey!”, “Follow”, “Charge”, “Stand” e “Through”, evitando estados duplicados ou comandos que se sobreponham.
4. **Recuperação de obstáculos:** avaliar portas, passagens estreitas e situações em que ajudantes ficam presos, sem alterar o comportamento de monstros que não sejam ajudantes.

### Resultado da revisão de navegação
- A rotina `AIIsStuck()` é um detector geométrico simples: verifica a altura do terreno à frente e em dois pontos laterais, e recomenda um salto quando encontra uma elevação acima do limite.
- Ela não mede há quanto tempo o personagem permanece sem avançar e não distingue de forma confiável parede, corredor estreito, porta fechada ou destino inalcançável.
- **Decisão:** não ampliar o salto automático neste lote. Aplicá-lo indiscriminadamente em corredores ou perto de portas pode piorar o aprisionamento e interromper movimentos válidos. A correção segura depende de medir progresso real do personagem e testar vários mapas; fica como investigação, sem patch especulativo.

## Validação técnica mais recente
- O patch auxiliar foi regenerado como diff unificado diretamente a partir da árvore original já contendo o patch de gameplay, em vez de manter hunks escritos manualmente.
- O patch regenerado foi aplicado com `git apply --check` em uma cópia limpa preparada a partir do código original; os três arquivos alterados ficaram idênticos à cópia de trabalho validada.
- O compilador `ssc` concluiu a compilação dos scripts e gerou 256 arquivos `.RUN` sem erros.
- Isso comprova aplicação e compilação dos scripts, mas não substitui teste dentro do jogo. As rotinas de navegação e as ordens dos companheiros continuam pendentes de teste em runtime.

## Critérios antes da compilação conjunta
- Patches aplicam-se à árvore original sem conflitos.
- Todos os scripts afetados compilam com o compilador do projeto.
- Nenhum arquivo original é sobrescrito na cópia de referência.
- Cada alteração tem uma justificativa ligada ao TODO original ou a um defeito observado.
- Itens sem teste em jogo permanecem marcados como pendentes, mesmo que compilem.

## Fora do escopo deste lote
Novas salas, chefes, multiplayer, alterações de licença/NICEWARE e modernização visual ampla. Essas frentes ficam separadas para evitar misturar riscos diferentes.


### Revisão complementar: rotas, água e lava
- O motor implementa `FindPath()` por uma tabela de waypoints pré-calculada no arquivo da sala. A rotina escolhe os waypoints mais próximos da posição atual e do destino e consulta a próxima ligação da tabela; se os pontos estiverem em cadeias desconectadas, retorna falha. Quando a sala não possui waypoints, encaminha diretamente ao destino.
- Essa rotina não faz, por si só, uma verificação contínua de colisão ou de segurança do trajeto. Portanto, um retorno positivo significa que existe uma sequência de waypoints registrada, não que o personagem necessariamente conseguirá atravessar cada trecho sem ficar preso.
- A rotina de prevenção de lava (`AILavaAvoidance()`) verifica o destino imediato e amostras à frente do personagem, depois tenta deslocá-lo para os lados ou para trás. O código original contém um TODO explícito para considerar resistência ao fogo; o patch de gameplay já limita a evasão de lava a personagens com resistência abaixo do limiar definido, evitando tratar todos os personagens como igualmente vulneráveis.
- A prevenção de buracos (`AIPitAvoidance()`) é uma verificação geométrica separada e não equivale a um cálculo completo de rota segura. As rotinas de água também não redirecionam a navegação: a proteção NO_DROWN evita dano de afogamento, mas não garante que Kittens/Puppies encontrem uma saída da água.
- **Decisão:** manter a prevenção de lava e buracos no escopo atual, sem tentar reescrever o algoritmo de waypoints. Uma alteração ampla no motor de navegação exigiria validar dados de salas e comportamento em diversos mapas, o que não pode ser comprovado apenas pela compilação dos scripts.
- **Teste pendente:** confirmar em jogo, em mapas com portas, corredores estreitos, água e lava, se os companheiros chegam aos destinos e se conseguem sair de áreas alagadas. A limitação de acesso atual ao mapa inicial impede essa validação completa.


### Recuperação de corações sem rota
- A busca de corações agora consulta `FindPath()` antes de assumir o coração como destino. Se a sala indicar que não há caminho entre o companheiro e o item, o ajudante não abandona seu comportamento atual para perseguir um destino inalcançável.
- A implementação nativa de `room_findpath()` confirma que o retorno falso ocorre quando os waypoints de origem e destino pertencem a cadeias desconectadas. Quando não há waypoints na sala, o motor mantém o deslocamento direto já previsto pelo jogo.
- Quando existe rota, `FindPath()` também define o próximo waypoint; por isso a verificação foi feita antes de iniciar o temporizador de busca.
- **Validação:** a alteração foi aplicada sobre a árvore que já continha os patches de gameplay e auxiliares; o diff passou por `git apply --check`, e o compilador `ssc` compilou os scripts sem erros (256 arquivos `.RUN`).
- **Pendente:** observar em jogo a coleta de corações em salas com caminhos desconectados e em salas sem waypoints. A compilação não comprova o resultado visual nem o comportamento final da IA.


### Recuperação de voo do Carrion
- O TODO original aponta que o Carrion pode interromper a animação de voo ao receber outra ação (por exemplo, uso de arma ou conversa), mas permanecer com `CHAR_HOVER_ON`, sem voltar corretamente à gravidade.
- No tratamento de pressionamento de botões diferente do botão de voo, o script agora limpa `CHAR_HOVER_ON`, reativa `CHAR_GRAVITY_ON` e restaura a rotação padrão antes de encaminhar a ação normal.
- **Validação:** os scripts foram recompilados com `ssc` sem erros (256 arquivos `.RUN`); o patch auxiliar foi regenerado como diff e aplicado com `git apply --check` em uma cópia de validação.
- **Pendente:** confirmar no jogo o voo interrompido por arma, conversa e demais ações. A mudança foi validada por compilação, não por teste de execução.


### IA do Tranch — perseguição sem caminho
- O Tranch adquiria um inimigo, chamava `FindPath()` mas ignorava o resultado e ainda aplicava um pequeno deslocamento aleatório ao destino. Em salas com waypoints desconectados, isso podia manter o monstro tentando avançar para um alvo inalcançável.
- Agora o Tranch só aplica a variação aleatória depois que `FindPath()` confirma uma rota. Se não houver caminho, mantém o destino na posição atual e aguarda o próximo ciclo de IA.
- A mudança é localizada no script do Tranch; não altera a aquisição de alvos nem o comportamento de ataque quando existe caminho.
- **Validação:** compilação completa dos scripts com `ssc` concluída sem erros, gerando 256 arquivos `.RUN`. O diff isolado foi aplicado e comparado com a cópia de trabalho.
- **Pendente:** observar Tranch em salas com rotas desconectadas e corredores estreitos durante o jogo.


### IA dos aprendizes — uso da Gonne
- O README original identifica explicitamente o uso da Gonne pelos Apprentices como melhoria pendente.
- A IA dos aprendizes agora reconhece a Gonne equipada na mão direita, verifica munição no inventário, respeita o tempo de recarga e procura um inimigo válido à frente antes de disparar.
- A rotina só atua durante estados de combate e não dispara montado. O disparo usa o evento normal da arma, preservando o consumo de munição e a animação/reload implementados em `IGONNE.SRC`.
- A lógica foi adicionada em `CSQUIRE.SRC`, sem alterar o script da arma nem o comportamento do jogador.
- **Validação:** os scripts foram compilados com `ssc` sem erros; o diff foi aplicado com `git apply --check` em uma cópia de validação e o arquivo resultante foi comparado byte a byte com a cópia compilada.
- **Pendente:** testar em jogo com Apprentice equipado com Gonne e munição, verificando distância efetiva, frequência de disparo, recarga e consumo de munição. A faixa de aquisição e o limite de distância são valores iniciais conservadores, sujeitos a ajuste após teste.


### Consolidação e correção do patch auxiliar
- O patch auxiliar foi reconstruído integralmente como diff unificado entre a árvore original já contendo o patch de gameplay e a árvore de trabalho consolidada. Isso elimina hunks acrescentados manualmente e garante contexto real para os seis scripts alterados: `CCARRION.SRC`, `CKITTEN.SRC`, `CSQUIRE.SRC`, `CTRANCH.SRC`, `ITALK.SRC` e `STANDARD.SRC`.
- O patch consolidado passou por `git apply --check` e foi aplicado em uma nova cópia preparada a partir do original + patch de gameplay. Os seis arquivos de script resultantes foram comparados com a árvore compilada.
- A rotina de Gonne foi inserida na árvore de trabalho e compilada nessa validação. Ela replica a varredura de munição de `IGONNE.SRC`, verifica arma na mão direita, recarga, estado de combate, alvo inimigo à frente e distância mínima antes de acionar o botão de disparo.
- O compilador `ssc` concluiu a compilação completa: 256 scripts `.RUN`, sem erros.
- **Importante:** esta validação comprova aplicação do patch e compilação dos scripts. Não comprova comportamento em runtime, especialmente disparo da Gonne, recuperação do Carrion ou navegação em salas complexas.


### Revisão de compatibilidade da Gonne dos aprendizes
- A inspeção direta de `IGONNE.SRC` revelou uma condição importante: a arma só inicia o disparo quando o personagem está em `ACTION_WALK`, `ACTION_STAND`, `ACTION_JUMP` ou `ACTION_DOUBLE`.
- A rotina `AIUseGonne()` foi ajustada para respeitar explicitamente esses quatro estados antes de pressionar o botão direito. Isso evita tentar iniciar a arma durante animações incompatíveis de ataque, defesa ou atordoamento.
- A rotina continua restrita à mão direita, exige munição e recarga concluída, não dispara montada e só tenta atingir inimigos não neutros à frente.
- **Validação:** a árvore de trabalho foi recompilada com `ssc`; os 256 scripts foram gerados sem erros. O diff específico de `CSQUIRE.SRC` foi gerado contra a árvore original após aplicação do patch de gameplay.
- **Pendente:** testar o disparo real, a cadência e a seleção de alvo dentro do jogo. A compilação confirma sintaxe e geração do script, não o consumo correto da munição em runtime.


### Auditoria de consistência do patch auxiliar
- Durante a continuidade da revisão, foi identificada uma duplicação da rotina `AIUseGonne()` no arquivo auxiliar: duas versões da mesma alteração de `CSQUIRE.SRC` estavam concatenadas.
- O patch foi reconstruído como um único diff gerado diretamente entre a árvore original + patch de gameplay e a árvore de trabalho consolidada. A nova versão contém apenas uma definição de `AIUseGonne()`, incluindo a verificação dos quatro estados de ação aceitos por `IGONNE.Event()`.
- A reconstrução também incorporou, em diffs únicos e coerentes, as alterações de recuperação do Carrion, proteção contra afogamento, navegação do Tranch, ordens de conversa/porta e busca de corações.
- **Validação local:** o diff recém-gerado passou por `git apply --check` em uma cópia limpa de original + gameplay; os arquivos resultantes foram comparados com a árvore de trabalho. O compilador `ssc` recompilou os scripts sem erros, gerando 256 arquivos `.RUN`.
- A versão consolidada do patch auxiliar foi atualizada no repositório. Ainda não foi iniciado novo build Windows; ele continua reservado para o fechamento do lote.


### Montaria Tanke — interrupção do movimento ao desmontar
- O TODO original registra que o Tanke às vezes continua se movendo depois que o personagem desmonta, e levanta a possibilidade de o problema afetar outras montarias.
- A inspeção do evento `EVENT_DISMOUNTED` mostrou que o Tanke já redefinia seu destino para a posição atual, mas não limpava velocidade horizontal, alvo e botões de direção/ação.
- Ao desmontar, o script agora zera `vx` e `vy`, fixa o destino na posição atual, limpa o alvo e o valor de carga, e libera os quatro botões de controle. A velocidade vertical não é alterada, preservando gravidade e quedas.
- A alteração é localizada em `CTANKE.SRC`; não modifica a física geral nem o comportamento de outras montarias.
- **Validação:** compilação local concluída sem erros (256 scripts `.RUN`). O patch auxiliar regenerado com a alteração foi aplicado em cópia limpa de original + gameplay; os sete scripts alterados ficaram byte a byte idênticos à árvore de trabalho. A cópia limpa também compilou sem erros com o compilador `ssc`.
- **Pendente:** confirmar em jogo se o Tanke para imediatamente após desmontar, inclusive depois de disparar ou receber impulso. A hipótese sobre outras montarias permanece aberta; não foi aplicada uma alteração genérica sem evidência.


## Fechamento técnico do Lote 2 — pronto para build Windows
- Revisão das montarias: o TODO original identifica especificamente o Tanke como caso em que o veículo pode continuar se movendo após a desmontagem. A correção ficou restrita ao Tanke, onde o evento de desmontagem agora interrompe velocidade horizontal e comandos residuais.
- A inspeção comparativa não justificou aplicar a mesma alteração indiscriminadamente às demais montarias: o Copter já libera os botões e limpa o alvo; o MiniGon zera a velocidade horizontal no ciclo normal; Dragon, Tranch, Wuff, Kitten e Whelp retomam seus próprios ciclos de IA; o Rowboat segue uma lógica própria de objeto flutuante. Não foi feita alteração especulativa nesses comportamentos.
- O Kart mantém um modelo de condução/física próprio. A revisão não encontrou evidência suficiente para zerar sua inércia ao desmontar sem potencialmente mudar a condução pretendida; permanece sem alteração.
- **Patch auxiliar final:** regenerado como diff unificado diretamente entre a árvore original com o patch de gameplay aplicado e a árvore de trabalho consolidada. Contém sete arquivos modificados: `CCARRION.SRC`, `CKITTEN.SRC`, `CSQUIRE.SRC`, `CTRANCH.SRC`, `ITALK.SRC`, `STANDARD.SRC` e `CTANKE.SRC`. A rotina `AIUseGonne()` aparece uma única vez.
- **Aplicação real do patch:** `git apply --check` e `git apply` foram executados em uma cópia limpa do código original + patch de gameplay. Os sete arquivos resultantes foram comparados byte a byte com a árvore de trabalho consolidada.
- **Compilação dos scripts:** o compilador oficial `ssc` concluiu sem erros, gerando 256 arquivos `.RUN` a partir de 256 arquivos `.SRC`.
- **Workflow:** permanece manual (`workflow_dispatch`), aplica primeiro o patch de gameplay e depois o patch auxiliar, e mantém a compilação serial para evitar a condição de corrida já identificada no compilador de scripts.
- **Limite da validação:** não houve teste de execução do jogo nesta etapa. Disparo da Gonne, navegação de ajudantes, comportamento de água/lava, voo do Carrion e desmontagem do Tanke continuam precisando de validação em jogo.
- **Status:** lote fechado do ponto de vista de preparação de código; patches aplicáveis e scripts compilados. O projeto está pronto para iniciar a compilação Windows x64 consolidada quando solicitado.


### Ajuste final de integração do patch
- A publicação via API do GitHub remove espaços finais em linhas vazias de contexto de diffs tradicionais. Para eliminar essa fragilidade, o patch auxiliar foi reemitido como diff Git de contexto zero, sem linhas de contexto em branco.
- O workflow foi atualizado para aplicar esse arquivo com `git apply --unidiff-zero --check` e `git apply --unidiff-zero`. O restante do workflow continua manual e serial.
- **Validação reproduzida:** o patch publicado foi aplicado com a mesma opção `--unidiff-zero` em uma cópia limpa do original + gameplay; os sete arquivos alterados foram comparados byte a byte com a árvore consolidada. A compilação `ssc` na cópia limpa gerou os 256 scripts sem erros.
- **Pronto para compilação Windows x64:** configuração, patches e compilação de scripts validados. Nenhum novo workflow Windows foi disparado nesta etapa.
