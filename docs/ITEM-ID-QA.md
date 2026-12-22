# Relatório de QA: OS-ID16

- Base: `836c9e3f0ee545ababc832ba89ce846bf9fb9a66` (`lote-45-strength-ranged`, v0.36.0)
- Branch: `lote-46-item-id-expansion`
- Commit de código: `2b070fff4348f2c33115127e73a6f7cd47f74ffe` (depois dele, só documentação)
- Versão candidata: `0.36.1`
- PR: https://github.com/kenzodrl/SoulFu-Kenzorn/pull/11 (rascunho)
- **Windows no GitHub Actions: PASSOU.** [Execução 51084783517](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51084783517), no commit
  `2b070fff4348f2c33115127e73a6f7cd47f74ffe`. Os commits seguintes só mudam `docs/`
- ZIP da candidata: [SoulFu-Kenzorn-v0.36.1-CANDIDATE-Windows-x64-PORTABLE](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51084783517/artifacts/17558013252). Exige login no GitHub e expira em
  21/01/2027. SHA-256 do artefato: `813d8b56be94bd8461d9d0ed108247f6e2c44117bd242fe133283e10faf542e2`

## Resultado no Windows

| Etapa | Resultado |
|---|---|
| Limite antigo reproduzido, auditoria estática, testes em C dos IDs e do save | Passou |
| Pacote conferido, jogo abre e fecha normalmente | Passou |
| IDs altos (`-ItemFocusOnly`): inventário, uso, loja, loot, drops aleatórios, salas, encantamentos, editores, respawn, save, reinício, recusa | Passou |
| Druid (`-DruidFocusOnly`) e combate em movimento (`-MotionOnly`) | Passou |
| Regressão completa, 23 fases, incluindo `abyss` | Passou |

As medições de balanceamento (progressão, classes, Gnome INT 50 e Priest) não rodam nesta branch no Actions, como já
ocorria na `lote-45-strength-ranged`. As de Gnome e a de Priest nível 1 foram feitas localmente. As de progressão, de
classes e a de Priest nível 10 não foram feitas.

## Matriz da seção 9 (execução local)

Linux, motor compilado nativamente com o mesmo roteiro `qa/probe.h`.

| Grupo | O que foi exercitado | Resultado local |
|---|---|---|
| Limite antigo | `limit_before.py` na v0.36.0: 256→0, 257→1, 511→255, 512→0, 1024→0 | Reproduzido |
| A. Registro e faixa | 0 a 4095 um a um, 4096, 65536, negativos, pares 0/256, 1/257, 255/511, famílias, IDs 0–255 inalterados | Passou |
| B. Inventário | mãos, dois especiais, armadura, troca alto/alto e alto/antigo, bag cheia, comparador, defesa e modelo iguais aos da família | Passou |
| C. Uso e efeito | 256 consumido uma vez, 257/511/4095 rodam o próprio script nos quatro botões, golpe de espada em ID novo | Passou |
| D. Loja e loot | compra e venda nas prateleiras 1 e 5, moedas insuficientes, bag cheia, reposição, drop, coleta, baú | Passou |
| D2. Drops aleatórios | 4096 sementes em 8 níveis (32768 sorteios) contra a cópia literal do script da v0.36.0: mesmo item e mesmo número de dados. Depois, IDs novos na tabela com as mesmas chances da família, em baú real, bag de Wizard novo e criatura morta | Passou |
| D3. Itens fixos das salas | 146 salas sem mudança. Baús reais com 45, 266 e 4095, sala aleatória, 511 mantido ao passar por porta e por save, ID desconhecido tratado como aleatório | Passou |
| D4. Encantamentos | Enchant, Flame Brand, Ice Brand e Disenchant com cliques reais na bag e no corpo, mesmo custo do item antigo equivalente. Todos os itens 0–255 iguais à v0.36.0. 1080 combinações de equipamento na mesma ordem de alvo. Levitate. Priest e Druid continuam sem usar orbes de Wizard | Passou |
| D5. Editores | setas do editor de drops e da linha do baú da sala, passando por 255/256 e pelos dois extremos | Passou |
| E. Persistência | slots 1, 6 e 8, novo processo, dois heróis, item no chão, sala, morte e retorno, save v0.36.0, cópia `.v1`, saves danificados e desconhecidos recusados | Passou |
| F. Regressão | 23 fases padrão, Druid (2), utilitários e movimento, Gnome (4), Priest nível 1 | Passou |
| G. Integridade | auditoria estática, sem recusa inesperada nos scripts do jogo, itens de QA fora do pacote, ler todos os slots de todos os atores: 17 µs com sanitizers | Passou |

Tudo foi repetido depois de incluir drops, salas e encantamentos. O executável Windows compila
sem avisos com MinGW, e a execução no Windows está na tabela acima.

Save real, nos dois sentidos: um arquivo criado pela v0.36.0 abriu na candidata sem ser alterado, e um arquivo
da candidata foi recusado pela v0.36.0, também sem ser alterado.

## Observações

- A fase `abyss` da **v0.36.0 original** parou por limite de quadros do roteiro (código 92) em 2 de 7 execuções
  locais. O roteiro conta 1000 quadros, e a máquina ociosa desenha mais quadros por segundo. A candidata não parou
  em nenhuma das 2 execuções. O limite do roteiro não foi alterado.
- O compilador de scripts do jogo devolve só `A` em `return A | B` sem parênteses. O teste de drops achou isso na
  primeira versão da tabela nova, e `audit.py` passou a recusar essa forma nos scripts do lote.
- Seis mutações plantadas (byte alto ignorado, máscara antiga de volta, `return` sem parênteses, tabela curta) foram
  todas pegas pelo `audit.py`.
- O Wine deste ambiente quebra ao iniciar, antes de abrir o jogo. Por isso o Windows foi testado só no Actions.
- Os itens de teste (256–258, 264–272, 511–523, 1024–1027, 4094, 4095) existem só em `qa-items.sdf`. Nenhum desses
  números está reservado para produção.

## Comandos

```bash
python3 lote-46-item-ids/limit_before.py source-tree   # antes do apply.py do lote 46
python3 lote-46-item-ids/apply.py source-tree
python3 lote-46-item-ids/audit.py source-tree
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined lote-46-item-ids/items_test.c -o item-ids && ./item-ids
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined native-save/test_store.c -o storage && ./storage
```

No Windows, dentro do Actions:

```powershell
./project/qa/runtime.ps1 -ItemFocusOnly
./project/qa/runtime.ps1 -DruidFocusOnly
./project/qa/runtime.ps1
```

## Pendências

1. Revisão técnica de Robsinho.
2. Teste manual de Kenzo (`docs/ITEM-ID-TESTE-MANUAL.md`).
