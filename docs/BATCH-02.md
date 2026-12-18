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
- **Validação técnica concluída:** gameplay patch + helper patch + recuperação de alvo perdido aplicados juntos, sem conflitos, em uma cópia limpa do código original; compilação completa dos scripts com `ssc` concluída sem erros, gerando 256 arquivos `.RUN`.
- O comando Hey mantém o ícone ASK na animação do TALK; apenas a rotina de execução foi compartilhada com Follow.
- O comando Through agora aceita distância zero quando o jogador está sobre a porta e inicializa o índice de destino como inválido para o caso de nenhuma porta ser encontrada.

## Investigação para este lote

1. **Água e afogamento de ajudantes:** estudar o comportamento de Kitten/Puppy e a navegação da IA em salas com água. Aaron cita explicitamente que Kittens/Puppies poderiam parar de se afogar com tanta facilidade.
2. **Segurança de navegação:** revisar em conjunto a detecção de buracos, lava e água, verificando se as verificações atuais cobrem destinos e rotas — não apenas o ponto imediatamente à frente.
3. **Ordens de companheiros:** conferir a interação entre “Hey!”, “Follow”, “Charge”, “Stand” e “Through”, evitando estados duplicados ou comandos que se sobreponham.
4. **Recuperação de obstáculos:** avaliar portas, passagens estreitas e situações em que ajudantes ficam presos, sem alterar o comportamento de monstros que não sejam ajudantes.

## Critérios antes da compilação conjunta
- Patches aplicam-se à árvore original sem conflitos.
- Todos os scripts afetados compilam com o compilador do projeto.
- Nenhum arquivo original é sobrescrito na cópia de referência.
- Cada alteração tem uma justificativa ligada ao TODO original ou a um defeito observado.
- Itens sem teste em jogo permanecem marcados como pendentes, mesmo que compilem.

## Fora do escopo deste lote
Novas salas, chefes, multiplayer, alterações de licença/NICEWARE e modernização visual ampla. Essas frentes ficam separadas para evitar misturar riscos diferentes.
