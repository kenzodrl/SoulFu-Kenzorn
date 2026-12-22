# SoulFu: Kenzorn — Lote 5

## Objetivo

Corrigir defeitos comprováveis relacionados à estabilidade e à consistência da memória de objetos, preservando o comportamento de jogo e evitando alterações amplas sem evidência.

Branch: `lote-5-stability-audit`, derivada da versão do Lote 4 já compilada e validada pelo usuário. A branch `main` e os pacotes anteriores permanecem intactos.

## Base de código

A compilação usa `soulfu-dev/soulfu`, fixado no commit `ac6840327d61d279305f12a135e84678626677c8`. As correções comunitárias de salvamento e progresso são preservadas.

## Achado confirmado: inicialização de janelas escrevia no array de personagens

Arquivo upstream: `source/object.c`, rotina `obj_spawn()`, caso `WINDOW`.

O código declara áreas de memória separadas:
- `main_character_data[MAX_CHARACTER][CHARACTER_SIZE]`;
- `main_window_data[MAX_WINDOW][WINDOW_SIZE]`.

Os dois tipos têm estrutura de 616 bytes, mas são arrays distintos. Ao criar uma janela, o código inicializa corretamente posição e script usando `main_window_data[i]`, porém os loops de limpeza de inventário/equipamento e de atribuições de modelo usavam incorretamente `main_character_data[i]`.

Como `MAX_WINDOW` é 16 e `MAX_CHARACTER` é 128, o índice da janela pode corresponder a um slot válido de personagem. Nessa situação, abrir uma janela pode zerar os campos de inventário/equipamento e os ponteiros de atribuição de modelo daquele personagem, em vez de inicializar a memória da própria janela. Isso constitui risco de corrupção de estado e regressão de progresso.

## Correção implementada

Nos dois loops do caso `WINDOW`, os destinos foram alterados para `main_window_data[i]`:
- limpeza dos dados a partir do offset 224 até 251;
- limpeza das atribuições de modelo a partir do offset 256 até 615.

Nenhuma regra de inventário, equipamento, salvamento, combate ou balanceamento foi alterada. A mudança limita-se ao array de memória correspondente ao tipo de objeto que está sendo criado.

## Validação automatizada

O workflow deve:
1. Aplicar os patches anteriores dos Lotes 2, 3 e 4.
2. Aplicar `patches/kenzorn-lote5.patch` com `git apply --check`.
3. Confirmar as referências a `main_window_data[i]` no trecho corrigido.
4. Preparar as bibliotecas Windows.
5. Compilar os scripts e o executável Windows x64.
6. Empacotar e verificar o artefato portátil.

A compilação não substitui teste em runtime.

## Testes práticos recomendados

- Abrir e fechar janelas de menu/inventário durante o jogo.
- Confirmar que personagens e companheiros mantêm inventário, equipamentos e aparência após abrir várias janelas.
- Repetir a operação em áreas com vários personagens ativos.
- Salvar, sair, carregar e conferir se personagens, itens e equipamentos permanecem consistentes.

Não declarar o comportamento validado em runtime até esses testes serem executados.
