# IDs de itens de 16 bits (lote 46, ordem OS-ID16)

Base: v0.36.0, `lote-45-strength-ranged`, commit `836c9e3`. Versão candidata: `0.36.1`.

## Resumo

O número de cada item cabia em 1 byte. Um item 256 virava 0 (vazio) e um 257 virava 1 (Jump).
Agora o jogo aceita os IDs **0 a 4095**. Os IDs 0 a 255 continuam os mesmos. O jogo não ganhou
item novo, e regras, preços, classes, número de slots e arte não mudaram.

| Dado | Antes | Agora |
|---|---|---|
| Limite de IDs | 256 | 4096 (`MAX_ITEM_TYPE` em `item.c`, espelhado em `ITEM_LAST` no `DEFINE.TXT`) |
| Slot de item | 1 byte | 2 bytes no mesmo registro |
| Registro de ator e de janela | 616 bytes | 648 bytes |
| ID fora do limite | virava outro item (`% 256`) | recusado e anotado no log |
| Drops e baús aleatórios (`RANDITEM.DAT`) | 1 byte por item | 2 bytes por item |
| Item fixo do baú de metal de cada sala (SRF) | 1 byte | 2 bytes, sem mudar o tamanho do arquivo |
| Encantar, desencantar e levitar | só itens antigos | também itens novos elegíveis |
| Save | KZS1, 508008 bytes | KZS2, 511208 bytes. Abre também o KZS1 |

## Decisão de arquitetura

O byte baixo de cada slot fica onde sempre esteve. O byte alto fica em uma extensão de 32 bytes no
fim do **mesmo** registro. Tudo que copia, troca ou apaga um ator leva os dois juntos.

| Slot | Byte baixo | Byte alto |
|---|---|---|
| Bag, mãos, especiais e armadura | 224..239 e 242..248 | 616..631 e 634..640 |
| Item em comparação (janela) | 31 | 641 |
| Prateleiras da loja (janela) | 140..145 | 642..647 |
| Drop, tiro, feitiço em preparo ou arma arremessada (partícula) | 74, 75 ou 72 | 85 |

Alternativas descartadas:

- **Alargar cada slot no lugar**: desloca centenas de offsets fixos nos scripts e nos saves.
- **Tabela de tradução de 8 bits**: mantém o limite de 256 itens diferentes por partida.
- **Tabela paralela fora do ator**: cópia, troca e respawn poderiam separar as duas metades.

Peças:

- `lote-46-item-ids/items.h` (instalado como `source/kz_items.h`): tipo `KzItemId`, limite, validação,
  leitura, escrita, vaga livre, limpeza e famílias. É o único arquivo que conhece os offsets.
- Propriedade de script tipo `E`: `self.eqright`, `target.item04` e as outras 21 já leem e gravam 16 bits.
- `SYS_ITEMSLOT`: lê ou grava um slot por posição. Substitui `FileReadByte`/`FileWriteByte` nos slots.
- `SYS_ITEMFAMILY`: diz com qual item antigo um ID novo se parece.
- `SYS_ITEMVARIANT`: devolve a variante pedida de um item (comum, Magic, Fire...). Se ela não existe, devolve o próprio item.

### Famílias

Vários scripts reconhecem itens por faixa, como "136 a 231 é arma". Um ID novo **não** entra em faixa
alguma sozinho. Ele precisa ser ligado a uma família no registro. Sem isso, responde "nenhuma".

### Drops aleatórios

`RANDITEM.DAT` tem 192 entradas. Os 192 bytes originais não mudaram e ganharam 192 bytes altos no fim,
todos zero. A posição `n` guarda o byte baixo e a posição `n+192` guarda o alto. Só `RANDOM.TableItem` e o editor
`WRAND` leem o arquivo.

Nenhum sorteio foi criado, retirado ou trocado de ordem. Uma arma ou armadura nova da tabela usa as mesmas chances
de encantamento da família dela. Item sem família sai como está. Se a variante sorteada não existe, sai a versão
comum ou a que já estava escolhida.

Uma criatura que carrega poção ou comida nova, ligada à família, solta o próprio item novo, com a chance de sempre.

### Itens fixos das salas

O byte 35 da sala continua sendo o byte baixo. O alto usa o byte 31, que era o zero final do nome da sala. Ele é
zero nas 146 salas, então nenhuma mudou. No editor, o nome da sala passa a aceitar 30 letras em vez de 31.
Valor 0 continua significando "aleatório". Um ID que o jogo não conhece também vira aleatório e é anotado no log.

Na sala Upper, o Long Bow original continua virando Wildwood Bow. Um arco novo sai como ele mesmo.

### Orbes de encantamento

Enchant, Flame Brand, Ice Brand, Disenchant e Levitate aceitam um item novo quando ele é **elegível**:

1. está ligado à família de uma arma, escudo, arco ou armadura;
2. a variante que o orbe produz está registrada, com a família correspondente. Levitate não exige isto.

Item não elegível é ignorado sem gastar mana. Custos, mana devolvida, limites por classe e ordem de escolha do alvo
são os mesmos.

## Invariantes

1. Nunca leia um slot de item como byte: 256 pareceria vazio. Use a propriedade, `SYS_ITEMSLOT` ou `kz_item_get`.
2. `ITEM_NONE` é 0. 65535 é só uma resposta interna de "não existe" e nunca é gravado.
3. Uma gravação recusada deixa o slot como estava e devolve `FALSE`.
4. Um ID acima de 255 só entra em um slot se estiver registrado.
5. Um ID nunca é reduzido com `% 256`, `& 255` ou conversão para byte.
6. Uma variante só muda de ID se o item resultante existir e for da mesma família.
7. Um save com ID desconhecido é recusado inteiro. Nenhum item é cortado ou trocado.
8. `ITEM_LAST` é igual a `MAX_ITEM_TYPE - 1`.

`audit.py` confere no build os itens 1, 5 e 8, e também o tamanho da tabela e os IDs das salas. Os demais são cobertos pelos testes em C e pelo roteiro de QA.

## Auditoria

| Módulo | Representação antes | Risco | Solução | Teste |
|---|---|---|---|---|
| `source/item.c` | tabelas de 256, `% MAX_ITEM_TYPE` | ID vira outro item | tabelas de 4096, faixa validada | `items_test.c`, `limit_before.py` |
| `source/object.c` | ator e janela com 616 bytes | sem lugar para o byte alto | 648 bytes, extensão zerada ao criar | ator reutilizado (`qa_items_second`) |
| `source/runsrc.c`, propriedades | `(unsigned char)` | corte ao gravar | tipo `E` nas 7 operações | `qa_items_properties` |
| `source/runsrc.c`, registro | `j % MAX_ITEM_TYPE` em 20 pontos | registro sobrescreve item antigo | recusa e log | `qa_items_registry` |
| `source/runsrc.c`, item atual e empunhadura | `(unsigned char) m`, `m & 255` | callback do item errado | 16 bits validados | `qa_items_use` |
| `source/charact.c` | byte do slot | modelo errado na mão | `kz_item_get` | `qa_items_inventory` |
| `source/particle.c` | `memchr` na bag, `!p[74]` | 256 parece vaga ou "sem item" | `kz_item_free_bag`, `kz_item_get` | `qa_items_loot` |
| `kz_wheel.h`, `kz_priest_native.h`, `kz_tame_engine.h`, `kz_druid_engine.h`, `kz_throwkit.h` | bytes 242..245 | ID alto ativa Jump, Tinker ou Rites | `kz_item_get` | fases wheel, priest, elf-tame, druid, utility |
| `soulfu.c/.h`, `room_metal_box_item` | `unsigned char` | baú entrega outro item | `unsigned short` | `qa_items_loot` (baú) |
| `source/network.c` | 1 byte por item no pacote | mostra item errado | ID acima de 255 vai como vazio | teste unitário. A rede está desativada |
| `DEFINE.TXT` | 23 propriedades `B` | corte | tipo `E` | `audit.py` |
| `WSTATUS` | bytes, `compare_item`, busca até 255 | troca, uso e comparação errados | `SYS_ITEMSLOT`, família, `ITEM_LAST` | `qa_items_inventory` |
| `PSHOP` | bytes 140..145 | compra de outro item | `SYS_ITEMSLOT` | `qa_items_trade` |
| `GENERIC`, `STANDARD`, `INONE` | bytes e faixas | item perdido ao receber | slot, família, retorno da gravação | trade, loot, use |
| `PDROP`, `PEXPLODE` | `misc6` | drop vira outro item | byte 85 | `qa_items_loot` |
| `PGONNE`, `PDELAY`, `KZPTHROW` | `misc7`, `misc4` | tiro ou feitiço errado | byte 85 | workshop, wizard-mana, utility |
| `CPLAYER`, `CSQUIRE`, `CPORC`, `CSKULTON`, `CLIZZER`, `CCHEST`, `CCARRION`, `CAUDIE`, `ISHIELD`, `PMEDUSA`, `FUNKY`, `KZDRUID` | máscaras e faixas | ID novo confundido com antigo | família | fases field, motion, druid |
| `CKART`, `CCOPTER`, `CMINIGON` | ângulo do veículo nos bytes das mãos | ângulo recusado como item | nomes próprios `kartrol`/`kartpit` | wheel, workshop |
| `RANDOM`, `RANDITEM.DAT` | 1 byte por entrada, máscaras `&248` e `&252` | ID cortado ou variante errada | 384 bytes, `TableItem`, família, `SYS_ITEMVARIANT` | `qa_items_random` |
| `source/room.c`, SRF | byte 35 | baú fixo com outro item | byte alto no 31 | `qa_items_rooms` |
| `CCHEST` | `(item & 252)` | arco novo trocado pelo Wildwood | só os quatro IDs originais | `qa_items_rooms` |
| `IBRAND`, `IDCHANT`, `ILEVITAT` | faixas e máscaras | item novo ignorado ou trocado | família e `SYS_ITEMVARIANT` | `qa_items_orbs` |
| `WRAND`, `WROOMER` (editores) | 1 byte | gravação apaga o byte alto | leem e gravam os dois | `qa_items_editor` |
| `IBOW`, `IBRAND`, `IDCHANT`, `IGONNE`, `ILEVITAT`, `IMORPH`, `IQUIVER`, `ITINKER`, `KZGEAR`, `KZPRIEST`, `KZWHEEL`, `PARROW`, `CFLYWEP` | bytes de slot | corte | `SYS_ITEMSLOT` | regressão completa |
| `native-save/store.h`, `engine.h` | 255 bytes por ator | byte alto perdido no save | KZS2 e conversão do KZS1 | `test_store.c`, `qa_items_save`, `qa_items_v1` |

Pontos que continuam em 8 bits de propósito:

| Ponto | Motivo |
|---|---|
| Bytes 240 e 241 do ator | São cores, não itens |
| Byte 144 do ator | É o nome. Na janela da loja, o mesmo número é a quinta prateleira, já convertida |
| Missões, reservas de munição e `FileReadByte` de arquivos | Não guardam ID de item |
| Poções especiais, Ring e One Up no Disenchant | São itens antigos específicos. Uma poção nova é ignorada |
| Aljava carregada por criatura | O jogo troca qualquer aljava solta por Quiver 10. Uma aljava nova não é solta |

## Saves

- KZS2 acrescenta 25 bytes por ator, com o byte alto de cada slot. O drop usa o byte 85 da partícula.
- Um save da v0.36.0 é conferido pelo próprio checksum e convertido na memória. Abrir não altera o arquivo.
- Na primeira gravação por cima, o arquivo original é copiado para `KZ1-N.DAT.v1`. Essa cópia nunca é trocada.
- O `.bak` continua com a gravação anterior, já em KZS2.
- A v0.36.0 **não** abre KZS2: ela recusa e não altera o arquivo. Não grave por cima dele usando a v0.36.0.
- Versão desconhecida, tamanho errado, checksum errado e ID não registrado são recusados.

## Registrar um item novo no futuro

Exemplo de formato, sem reservar nenhum ID:

```
#define ITEM_EXEMPLO 264

ITEMREG.RegisterWeapon(ITEM_EXEMPLO, "FILE:IEXEMPLO.RUN", ...)
SystemSet(SYS_ITEMFAMILY, ITEM_EXEMPLO, 8, ITEM_SWORD)
```

1. Escolha um ID livre de 256 a 4095 e anote no `DEFINE.TXT`.
2. Registre em `ITEMREG.Setup`. Ele roda antes de carregar um save.
3. Arma com 8 variantes: comece em múltiplo de 8. Armadura com 4: em múltiplo de 4.
4. Ligue a família se o item deve se comportar como um antigo. O comparador usa os números da família.
5. Se o item tem números próprios, inclua a linha dele em `ArmorRatings` ou `MeleeRating` **antes** da
   conversão para família. Sem família e sem linha própria, o comparador não mostra prévia.
6. Nunca remova nem reutilize um ID já lançado: saves que o usam seriam recusados ou mudariam de item.

7. Para sair em drops, ponha o ID em `RANDITEM.DAT`, nas duas metades, ou use o editor `WRAND`. Isso muda as
   chances dos outros itens da mesma linha, então é uma decisão de economia.
8. Para ser o item fixo de uma sala, use o editor de salas.
9. Para aceitar encantamento, registre também as variantes no mesmo bloco de 8 (arma) ou 4 (armadura).

Cuidado com o compilador de scripts: `return A | B` sem parênteses devolve só `A`. Use `return (A | B)`.

O compilador de scripts aceita 256 propriedades. Já existem 254.

## Integrar e reverter

**Integrar:** depois da revisão, juntar em `lote-45-strength-ranged` ou na sucessora. O lote roda logo após
`lote-45-strength-ranged/apply.py`. Um lote novo que altere os mesmos scripts deve rodar antes dele, ou já usar
`SYS_ITEMSLOT`. Cada troca confere a contagem esperada e interrompe o build se o texto mudou.

Conflitos prováveis: `.github/workflows/windows-build.yml`, `qa/VERSION`, `qa/probe.h`, `qa/runtime.ps1`, e as
contagens do `apply.py` se outra branch mexer em `STANDARD`, `WSTATUS`, `GENERIC` ou `CPLAYER`.

**Reverter:** reverter os commits deste lote. Quem já gravou em KZS2 volta para a v0.36.0 renomeando
`KZ1-N.DAT.v1` para `KZ1-N.DAT`. O progresso feito depois da conversão não volta junto.
