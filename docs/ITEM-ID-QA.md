# Relatório de QA: OS-ID16

- Base: `836c9e3f0ee545ababc832ba89ce846bf9fb9a66` (`lote-45-strength-ranged`, v0.36.0)
- Branch: `lote-46-item-id-expansion`
- Commit de código: `2f54d61ba4bc8b8d578e29c835a3a4111aa3c981` (depois dele, só documentação)
- Versão candidata: `0.36.1`
- PR: https://github.com/kenzodrl/SoulFu-Kenzorn/pull/11 (rascunho)
- **Windows no GitHub Actions: PASSOU.** [Execução 51075828493](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51075828493), no commit
  `d6f34969463e8c80608b451df40066ea30c63504`. Os commits seguintes só mudam `docs/`
- ZIP da candidata: [SoulFu-Kenzorn-v0.36.1-CANDIDATE-Windows-x64-PORTABLE](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51075828493/artifacts/17553657519). Exige login no GitHub e expira em
  21/01/2027. SHA-256 do artefato: `eeef5792e6d2454f2e58993a24caf816a925b2764bc1ac4b5139ec650d19b233`

## Resultado no Windows

| Etapa | Resultado |
|---|---|
| Limite antigo reproduzido, auditoria estática, testes em C dos IDs e do save | Passou |
| Pacote conferido, jogo abre e fecha normalmente | Passou |
| IDs altos (`-ItemFocusOnly`): inventário, uso, loja, loot, respawn, save, reinício, recusa | Passou |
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
| E. Persistência | slots 1, 6 e 8, novo processo, dois heróis, item no chão, sala, morte e retorno, save v0.36.0, cópia `.v1`, saves danificados e desconhecidos recusados | Passou |
| F. Regressão | 23 fases padrão, Druid (2), utilitários e movimento, Gnome (4), Priest nível 1 | Passou |
| G. Integridade | auditoria estática, sem recusa inesperada nos scripts do jogo, itens de QA fora do pacote, ler todos os slots de todos os atores: 17 µs com sanitizers | Passou |

As 23 fases e as extras rodaram com o rótulo provisório `0.36.0-id16`. Depois disso mudaram só o rótulo e a
captura de duas imagens de QA, e o grupo de IDs altos foi repetido na `0.36.1`. O executável Windows compila
sem avisos com MinGW, e a execução no Windows está na tabela acima.

Save real, nos dois sentidos: um arquivo criado pela v0.36.0 abriu na candidata sem ser alterado, e um arquivo
da candidata foi recusado pela v0.36.0, também sem ser alterado.

## Observações

- A fase `abyss` da **v0.36.0 original** parou por limite de quadros do roteiro (código 92) em 2 de 7 execuções
  locais. O roteiro conta 1000 quadros, e a máquina ociosa desenha mais quadros por segundo. A candidata não parou
  em nenhuma das 2 execuções. O limite do roteiro não foi alterado.
- O Wine deste ambiente quebra ao iniciar, antes de abrir o jogo. Por isso o Windows foi testado só no Actions.
- Os itens de teste (256, 257, 264–271, 511–523, 1024–1027, 4094, 4095) existem só em `qa-items.sdf`. Nenhum desses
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
