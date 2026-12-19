# SoulFu Kenzorn | Documento mestre de desenvolvimento

Atualizado em 19/12/2026. O Lote 6 está em teste. O objetivo da v0.6.0 é reduzir erros de salvamento e comandos indevidos dos companheiros sem trocar o motor, o formato de save nem a interface aprovada.

## Linhas de desenvolvimento

| Referência | Uso |
|---|---|
| main | Histórico do Lote 2 e diretrizes de preservação |
| develop, cc317795 | Lote 5 com interface original, aprovado pelo jogador |
| [archive/v0.5.2](https://github.com/kenzodrl/SoulFu-Kenzorn/tree/archive/v0.5.2), 7e4d0ae3 | Recuperação da interface testada. A versão recebeu avaliação positiva com ressalvas |
| lote-6-stability | Candidata v0.6.0. Aguardar teste Windows antes de promover |
| Godot e protótipos anteriores | Histórico experimental separado |

A revisão comunitária usada para comparar o código é ac6840327d61d279305f12a135e84678626677c8. O pacote entregue reutiliza soulfu.exe do Lote 5. A análise foi estática e direcionada aos fluxos abaixo. Ainda não houve perfil de memória, execução gráfica ou verificação exaustiva de todas as combinações de salas.

## Correções entregues

| Arquivo | Evidência e mudança | Como verificar em jogo |
|---|---|---|
| WSAVE | Antes, Save gravava imediatamente sobre um espaço existente. Agora Overwrite? exige novo clique no mesmo espaço em até 300 unidades do temporizador. Trocar de espaço cancela a confirmação e a ação pendente. A ausência de WFADER ao sair por Esc é tratada. | Criar partida de teste, salvar em cidade, tentar sobrescrever, mudar o espaço e cancelar. Verificar o original ao carregar. |
| WSAVE | Em source/runsrc.c, SYS_SAVE grava quantidade de salas e índice atual por fputc. O mapa usa contadores maiores. A janela bloqueia mapas vazios, com mais de 255 salas ou índice fora do intervalo, antes de abrir o destino. | O texto Invalid map / Save blocked indica a proteção. A ocorrência durante uma campanha normal ainda é desconhecida. |
| WLOADER | O byte stat00l estava dentro da palavra stat00w usada por WindowMiniList. O índice agora fica em stat01l. A troca cancela um carregamento pendente. | Alternar espaços ocupados e vazios e conferir a prévia antes de carregar. |
| STANDARD e CSQUIRE | Sete comandos da IA geral e três do Squire usavam Special 1 diretamente. A rotina de salto procura Jump nos quatro espaços, dá preferência aos especiais e ignora personagens montados, atordoados ou nocauteados. | Trocar Jump por uma habilidade consumível, criar um obstáculo e verificar que ela não é disparada para saltar. |
| STANDARD | Se o caminho para um coração falhar, restaura a meta anterior. Personagens com montaria ou cavaleiro e os incapacitados não desviam para essa busca compartilhada. | Observar aliado ferido diante de uma barreira e repetir com montaria. |
| STANDARD e CWUFF | CWUFF utiliza ACTION_BLOCK para preparar o salto. BumpDamageEvent agora distingue essa postura de uma defesa de escudo. | Comparar colisão frontal com Wuff agachado e escudo comum. Verificar se desmontar durante a carga continua sem disparar o salto. |
| WMAIN | Apenas a identificação da versão mudou. | A abertura deve exibir v0.6.0 no rodapé do menu. |

O motor termina a execução de POOF_SELF com keepgoing em FALSE. A hipótese de execução posterior à destruição foi descartada. O Lote 5 já corrigiu a inicialização da memória das janelas. Não há conclusão de que todos os travamentos estejam resolvidos.

## Pendências prioritárias do motor

1. Em source/runsrc.c, SYS_LOAD na consulta abre o arquivo, mas não verifica se todos os registros estão completos. A leitura posterior usa fread sem verificar todos os retornos. Antes da próxima revisão nativa, testar em cópias, ler para estado temporário e rejeitar truncamento antes de alterar a partida. Incluir teste de ida e volta em instalação Windows.
2. SYS_SAVE abre o destino em modo wb. Uma interrupção pode destruir o conteúdo anterior mesmo após a confirmação. Planejar gravação temporária, verificação, fechamento e substituição com backup. Os caminhos de salvar e carregar também usam SAVELOG.TXT sem conferir a abertura antes de escrever. Testar pasta sem escrita. Nada disso foi corrigido no binário desta versão.
3. Reproduzir o relato histórico de G'nome com sombras em SEWER009.SRF. Comparar com sombras desativadas e registrar sala, personagem, opções e tempo. O registro no TODO não prova que o defeito persiste.
4. Medir uso de memória ao entrar e sair de menus, alternar espaços e reiniciar a partida. Conferir colisão em portas, Wuff, Kart, Tanke, Carrion e Rowboat. Não alterar física de veículos sem reprodução.

## Conteúdo e prioridades seguintes

O [inventário](INVENTARIO.md) relaciona os scripts modificados e os 1.866 arquivos do pacote. A lista histórica notes/Master To Do List.txt contém ideias e tarefas de épocas diferentes. A presença na lista não garante que a tarefa continue aberta.

- IA e ordens. ITALK já trata Follow, Stand, Charge e Through. Antes de adicionar ordens, testar obediência, portas, lava, aliados separados e retorno. STANDARD e CSQUIRE já têm busca de corações. O Tanke já zera movimento ao desmontar e CWUFF limita o sopro.
- Salas. MAPGEN referencia diretamente 142 das 146 salas. BOSS000, CAVES018, CAVES019 e TRACK000 merecem inspeção separada. Conferir acesso por outros meios, entradas, saídas e objetivos antes de ligá-las ao gerador. ABYSSST0 possui chamada ativa mesmo havendo outra comentada. MINESST0 e ABYSSBS0 citadas nas notas não estão no pacote sob esses nomes.
- Pesca. ITEMREG registra ITEM_FISHING_POLE, com ícone e IFPOLE. O efeito atual toca um som. Há modelo PIRAHNA.DDD. A mecânica de captura exige protótipo próprio.
- Cidades. TOWNVR0 já aparece no gerador com a marca de virtude. A ideia histórica de cinco cidades distintas precisa de projeto de progressão e de verificação do limite de gravação.
- Gráficos. O limite de 512 por eixo em display.c foi tratado por blocos na interface. Preservar WSPAWN.ClassSetup, CPLAYER.ModelSetup e Window3DModel. Fazer um piloto de texturas antes da substituição em escala.
- Sequência proposta após os testes — corrigir a escrita e a leitura nativas, depois aprofundar IA, qualidade de vida, texturas e conteúdo. Manter o inglês por enquanto.

## Reprodução e evidências

Usar o ZIP aprovado da v0.5.2, Python 3, ssc 7911a134 e sdp fa76ac15 no PATH. Executar na pasta lote-6 com um diretório de saída limpo. O workflow antigo de Windows não inclui automaticamente esta etapa.

```bash
python3 build.py /caminho/SoulFu-Kenzorn-v0.5.2-Windows-x64-PORTABLE.zip
```

O compilador processou os scripts. A verificação pós-empacotamento encontrou 1.856 arquivos internos idênticos e cinco pares SRC/RUN alterados. O teste traduz trechos de decisão dos scripts para simulação em Python com chamadas do motor substituídas. Passaram 192 combinações de salto e 12 casos da lógica de save. A comparação não executa bytecode nem salva uma partida real. O inventário pode ser refeito com inventory.py sobre datadir original e a pasta extraída pelo sdp com -n.

SHA-256 do pacote v0.6.0 entregue — a21fe0a211cfd9d4f91905ea2592067e18c673be5ec865473a338ea67214bc04

A versão anterior pode ser retomada abrindo sua própria pasta. A troca de versão não restaura os arquivos pessoais. O motor procura .soulfu sob HOME ou USERPROFILE e pode usar a pasta local se o caminho não estiver disponível.
