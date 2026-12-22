# SoulFu: Kenzorn — Lote 3

## Objetivo

Consolidar correções seguras de IA de companheiros, combate assistido, montarias e navegação, mantendo o motor, os dados das salas e a jogabilidade clássica do SoulFu. Esta branch parte da versão estável validada pelo usuário no Windows 11: `main` em `a35c78d8ae2038166748d7a4a4b718333abb839f`.

## Alterações implementadas

### 1. IA de companheiros e coleta de corações

- A prioridade de coleta não fica mais bloqueada por qualquer aliado com menos vida em qualquer ponto do mapa. O companheiro só cede o coração quando encontra um aliado vivo, não nocauteado, mais ferido e que esteja mais perto (ou à mesma distância) daquele mesmo coração.
- O Apprentice agora verifica `FindPath()` antes de perseguir um coração. Se os waypoints da sala não conectarem o ajudante ao item, ele mantém a posição e tenta novamente em outro ciclo.
- A busca de contêineres pelo Apprentice também limpa o destino quando a rota é inválida, evitando manter coordenadas que o sistema de navegação não consegue alcançar.

### 2. Navegação e ordens

- FOLLOW, ATTACK, WANDER, RALLY e DOOR passam a respeitar o resultado de `FindPath()` antes de continuar a perseguição ou acionar a recuperação por salto.
- Quando a sala indica que não existe ligação entre as cadeias de waypoints, o companheiro mantém a posição atual em vez de caminhar diretamente para a coordenada inalcançável.
- As ordens RALLY e THROUGH permanecem ativas enquanto não há uma rota válida; a conclusão da ordem só ocorre depois de uma rota confirmada e da chegada ao destino.
- A tentativa geométrica de salto (`AIIsStuck()`) não é acionada como resposta a uma rota já conhecida como inválida.
- A checagem de alvo durante o estado STAND também evita adotar um destino direto quando o caminho não existe.

### 3. Montarias — Wuff

- Corrigida uma interação específica da desmontagem: o motor libera botões ao desmontar, mas no Wuff a liberação sintética de LEFT/RIGHT durante um bloqueio carregado podia acionar o salto/avanço que normalmente ocorre ao soltar o botão.
- Antes de liberar os comandos, o script agora cancela o estado de bloqueio carregado e zera a carga. Os quatro botões continuam sendo liberados para evitar comandos presos.

### 4. Revisão de combate

- Reauditados os caminhos adicionados nos lotes anteriores para Gonne, arcos nos quatro slots de equipamento e magias nos slots disponíveis. Eles permanecem no lote anterior porque não foi identificado um defeito adicional que justificasse mudar alcance, cadência, dano ou balanceamento sem teste de jogo.
- A IA do Apprentice mantém as verificações de munição, recarga, mão direita, estado de combate e alvo válido previstas na implementação anterior da Gonne.

### 5. Água, lava, buracos e limites do motor

- Mantidas as proteções existentes: evasão de lava respeitando resistência ao fogo, prevenção geométrica de buracos e proteção contra afogamento de Kittens/Puppies.
- Não foi feita uma reescrita do algoritmo nativo de waypoints nem uma alteração especulativa de salto automático. `FindPath()` informa se a sala tem uma ligação registrada; isso não prova que todo corredor seja transitável em runtime.
- A proteção contra afogamento não é tratada como solução de navegação para sair da água.

## Validação técnica

- O patch Lote 3 foi aplicado em uma cópia que já continha, na ordem do workflow, o patch principal de gameplay e o patch auxiliar dos lotes anteriores.
- `git apply --unidiff-zero --check` e a aplicação efetiva do novo patch concluíram sem conflitos.
- Os três scripts alterados foram comparados com a árvore final após a aplicação: `STANDARD.SRC`, `CSQUIRE.SRC` e `CWUFF.SRC`.
- O compilador de scripts `ssc` terminou sem erros e gerou 256 arquivos `.RUN`.
- **A compilação Windows x64 deste lote ainda não foi iniciada.** O workflow foi atualizado para aplicar este patch na branch `lote-3-gameplay-review`; a compilação fica para a próxima execução manual.

## Testes de runtime ainda necessários

A compilação dos scripts não substitui testes dentro do jogo. Após gerar o pacote Windows, ainda será necessário testar em mapas que tenham companheiros, portas, corredores desconectados, corações, água, lava, o Apprentice com Gonne e o Wuff montado. Não declarar esses comportamentos como testados apenas com base na compilação.

## Arquivos

- Patch: `patches/kenzorn-lote3.patch`
- Workflow Windows: `.github/workflows/windows-build.yml`
- Branch de trabalho: `lote-3-gameplay-review`
