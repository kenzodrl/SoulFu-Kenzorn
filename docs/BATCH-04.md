# SoulFu: Kenzorn — Lote 4

## Objetivo

Auditar a IA de combate dos companheiros e corrigir defeitos de lógica comprováveis sem reescrever o sistema de combate, alterar balanceamento ou introduzir comportamento que dependa de teste visual ainda não realizado.

Branch de trabalho: `lote-4-ai-combat-review`, derivada de `lote-3-gameplay-review`. A branch `main` e o pacote do Lote 3 permanecem preservados.

## Origem de código fixada

A compilação usa o projeto comunitário SoulFu: Back From The Dead, mantido em `soulfu-dev/soulfu`, não uma cópia limpa do lançamento original de Aaron Bishop. A base foi fixada no commit `ac6840327d61d279305f12a135e84678626677c8` para impedir que futuras compilações mudem silenciosamente de código-base. Essa linhagem inclui o sistema de salvamento comunitário de Xuln e suas correções para evitar perda de progresso, conforme documentado no README upstream.

## Investigação realizada

### Apprentice — transição de ATTACK para ATTACK_FOLLOW

Na rotina `AIScript()` de `datadir/CSQUIRE.SRC`, a regra comentada como “Do not rush without a shield” verificava corretamente se o Apprentice estava no estado `STANDARD_AISTATE_ATTACK` e se não possuía escudo equipado na mão esquerda.

A linha seguinte, porém, usava o operador de comparação `==` em vez do operador de atribuição `=`:

```
self.aistate == STANDARD_AISTATE_ATTACK_FOLLOW
```

Isso avalia uma comparação e descarta o resultado. Portanto, a regra não alterava o estado da IA, apesar de a condição ter sido satisfeita. O comportamento pretendido — converter a ordem de ataque direto em ataque acompanhando o jogador quando não há escudo — não era aplicado por essa linha.

### Correção implementada

A expressão foi corrigida para:

```
self.aistate = STANDARD_AISTATE_ATTACK_FOLLOW
```

A condição original foi mantida. Não foram alterados alcance, frequência de ataques, seleção de alvos, dano, uso de escudo ou balanceamento.

## Auditoria de escopo

- A rotina de arco, a rotina de magias e a rotina de escudo do Apprentice foram inspecionadas em conjunto com a transição de estados.
- A rotina de Gonne adicionada anteriormente foi mantida sem alterações.
- A lógica comum de navegação, coleta de corações, ordens e montarias dos lotes anteriores foi preservada.
- Não foi feita uma mudança genérica de IA em todos os monstros: isso ampliaria o risco de regressão sem evidência suficiente para justificar o escopo.
- A lista de TODO original contém frentes maiores — uso de todos os feitiços em qualquer slot, abertura de portas/baús sob comando, novas ordens e revisão ampla de monstros. Elas não foram implementadas neste lote porque exigem auditoria funcional individual e critérios de runtime próprios.

## Validação planejada no workflow

1. Aplicar o patch principal de gameplay.
2. Aplicar o patch auxiliar consolidado.
3. Aplicar o patch Lote 3.
4. Aplicar este patch Lote 4 com `git apply --unidiff-zero --check` e `git apply --unidiff-zero`.
5. Compilar todos os scripts com o compilador oficial `ssc`.
6. Compilar o executável Windows x64 e empacotar a distribuição portátil.

## Teste de gameplay pendente

A compilação de scripts e do executável não substitui o teste em runtime. Quando possível, verificar:

- Apprentice sem escudo equipado, com ordem ATTACK: deve passar para ATTACK_FOLLOW.
- Apprentice com escudo equipado, com ordem ATTACK: deve manter a lógica de ataque direto já existente.
- Alternância entre Follow, Attack e Attack Follow sem perda da ordem.
- Comportamento com arco, magias e Gonne após a correção.

## Critério de conclusão técnica

O lote estará pronto para avaliação quando o patch aplicar sem conflitos, os 256 scripts forem compilados, o build Windows x64 terminar com sucesso e o ZIP portátil passar na verificação de integridade.

Não declarar a correção como validada em gameplay até a execução desses cenários dentro do jogo.
