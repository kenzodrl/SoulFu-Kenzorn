# Lote 54: Split Screen opcional para 2, 3 e 4 jogadores

- Base: `main` c05989d8bd3a284b192184df48c4489584d420d4 (v0.37.6 com o Lote 52)
- Branch: `lote-54-optional-split-screen`
- Pull request: [15](https://github.com/kenzodrl/SoulFu-Kenzorn/pull/15), rascunho
- Versão: continua `0.37.6`. O candidato se identifica pelo SHA em `BUILD-COMMIT.txt`
- **Situação: execução final do Windows em andamento.** Este documento será atualizado com o resultado

**Os testes usam controles virtuais do SDL. Nenhum controle físico e nenhuma placa de vídeo real foram testados.**
O [teste manual](SPLIT-SCREEN-TESTE-MANUAL.md) continua obrigatório para aprovar o lote.

## O que muda para quem joga

Settings ganhou a linha **Co-op Camera**, com **Shared** e **Split Screen**. Com 2 ou mais heróis, a pausa tem a
mesma escolha (**Camera: Shared** ou **Camera: Split**) e aplica na hora.

| Heróis locais | Shared (padrão) | Split Screen |
|---|---|---|
| 1 | tela inteira | tela inteira |
| 2 | uma câmera para o grupo | P1 à esquerda, P2 à direita |
| 3 | uma câmera para o grupo | P1 e P2 em cima, P3 embaixo à esquerda, quarto espaço escuro |
| 4 | uma câmera para o grupo | P1 e P2 em cima, P3 e P4 embaixo |

- Todos continuam **na mesma sala**. Quando um herói passa pela porta, o grupo inteiro vai junto, como na v0.37.6.
- Cada vista tem câmera, rotação, zoom, barra de vida, inventário, roda, livro e loja do próprio herói.
- Menu principal, Settings, Load, Save, Pause e mapa continuam na tela inteira e aparecem uma vez só.
- A divisão só muda quando a lista de heróis muda. Morte e controle desligado não mudam a posição de ninguém.
- "Top/Bottom" para 2 jogadores era bônus e **não** foi feito.

A preferência fica no byte 103 do `CONFIG.DAT`, que valia 0 e não era usado. Qualquer valor diferente de 1 é lido
como Shared. Ela não entra nos saves de campanha.

### Quando o jogo volta sozinho para Shared

| Motivo | O que acontece |
|---|---|
| Janela pequena demais (vista menor que 150 × 120 pixels) | Shared, com aviso na tela por 6 segundos. Volta a dividir quando a janela cresce |
| A placa de vídeo recusa o desenho | Shared, com aviso na tela |
| Só resta um herói na partida | tela inteira |

Nos três casos a preferência gravada continua em Split Screen.

## Como funciona por dentro

```
1 quadro
  entrada ............ uma vez (cada controle mexe na câmera do próprio herói)
  kz_split_begin_frame decide a divisão e move as câmeras
  simulação .......... uma vez: ticks, sorteios, dano, XP, itens, scripts, sons
  for (vista) ........ 1 a 4 vezes: só desenho do mundo
  janelas ............ uma vez cada, dentro da vista do dono ou na tela inteira
  troca da imagem .... uma vez
```

- As variáveis da câmera original continuam guardando a câmera do grupo o tempo todo, mesmo sem aparecer. Som, saves,
  mapa e portas leem essa câmera. Por isso a partida é a mesma nos dois modos, e voltar para Shared não dá salto.
- A câmera de um herói é carregada só por um momento: para desenhar a vista, ler o controle dele ou rodar a janela dele.
- Com a opção desligada, ou com um herói, as funções novas retornam logo no começo.
- Muros e tetos que somem perto da câmera são calculados por vista e devolvidos ao valor original depois do desenho.

### Mapa de dependências

| Parte | Arquivos do jogo alterados pelo `apply.py` | O que depende dela |
|---|---|---|
| Laço de desenho | `soulfu.c`, `display.c`, `volume.c` | sombras, água, partículas, tremor de tela |
| Câmera por herói | `input.c`, `charact.c`, `runsrc.c` | andar, pular, montar, atirar, mirar, portas |
| Rodas e mira | `kz_wheel.h`, `kz_priest_native.h`, `kz_target_aim.h` | Gnome, Priest, Druid, Elf (Lotes 34, 40 e 49) |
| Menus | `kz_nav.h`, `WSTATUS.SRC`, `KZBAG.SRC`, `DEFINE.TXT` | navegação do Lote 48 |
| Opção | `WSETTING.SRC`, `WFADER.SRC` | `CONFIG.DAT`, byte 103 |

O lote roda depois de todos os outros. Cada troca de texto confere quantas vezes o trecho original aparece. Se um lote
anterior mudar o trecho, a montagem para com erro em vez de aplicar errado.

## Imagens

Saíram do jogo compilado a partir deste código, em Linux, sem edição além da montagem lado a lado.

- [Shared ao lado de Split, com 2, 3 e 4 heróis](split-screen/shared-e-split.jpg)
- [Quatro rodas abertas ao mesmo tempo](split-screen/rodas-quatro.jpg)
- [Inventários com itens acima do ID 255, livro, companheiro e loja](split-screen/menus-e-loja.jpg)
- [Água, lava e Abyss com quatro câmeras](split-screen/salas.jpg)
- [Voo do Draco e encantamento do P4](split-screen/voo-e-encanto.jpg)
- [Opção em Settings e na pausa](split-screen/opcao.jpg)

As capturas do Windows, em 1280 × 720 e 1920 × 1080, estão no artefato `split-screen` do CI.

## Testes

Todos usam o motor real, com perfil temporário, quatro controles virtuais, teclado e mouse.

| Teste | O que prova | Resultado no Windows |
|---|---|---|
| `split_test.c` | divisões de 1 a 4 em 8 tamanhos, sem buraco nem sobreposição, valor inválido vira Shared, uma câmera só não passa | ok |
| `split-camera` | quatro ângulos, girar uma câmera não mexe nas outras nem na do grupo, cada um anda pela própria tela | aguardando a execução final |
| `split-layout` | três vistas, tamanho ímpar, 16:10, morte, controle perdido, janela pequena e placa que recusa | aguardando a execução final |
| `split-pixels` | quatro câmeras iguais dão a mesma imagem. Controle negativo: câmeras diferentes não passam | aguardando a execução final |
| `split-same2`, `3` e `4` | a mesma luta em Shared e em Split, tick a tick. Controle negativo: um sorteio a mais é detectado | aguardando a execução final |
| `split-wheels`, `split-aim` | rodas de Gnome, Priest e Druid abertas juntas. Alvo do Elf e do Priest pela câmera do dono | aguardando a execução final |
| `split-forms` | Druida transforma e anda. Controle 4 sai com o inventário aberto e volta para o mesmo herói | aguardando a execução final |
| `split-magic` | Draco e Bat voam pela própria câmera. P4 escolhe uma espada, encanta e cancela pelo controle | aguardando a execução final |
| `split-mouse`, `split-mixed` | o mouse vale só na vista do dono, arrastar item, teclas de câmera | aguardando a execução final |
| `split-windows`, `split-bag-ids` | livro, companheiro, loja, compra, teclado na tela, itens 256, 257, 511 e 4095 | aguardando a execução final |
| `split-room`, `split-reload` | kart, troca de sala, uma morte, morte de todos, cidade, salvar e carregar os quatro | aguardando a execução final |
| `split-places` | esgoto com água, sala com lava e Abyss com quatro câmeras | aguardando a execução final |
| `split-settings`, `split-saved`, `split-pause` | Cancel não grava, Save grava, a opção continua depois de reiniciar, troca durante a partida | aguardando a execução final |
| `split-screen` | tela cheia e volta, aviso de foco perdido com roda e inventário abertos | aguardando a execução final |
| `split-show2`, `3` e `4` | capturas em 1280 × 720 e 1920 × 1080 | aguardando a execução final |
| 29 testes de menu anteriores | regressão do Lote 48 com 1 a 4 jogadores em Shared | ok em 832ba59 |
| Pacote, classes, Priest, Elf, Druid, Gnome, itens, saves, mapa, câmera e som | regressão integrada | ok em 832ba59 |

Execução [51198531341](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51198531341), código 832ba59: montagem,
regressão integrada e testes de menu anteriores aprovados. No Split Screen, `split-mouse` e `split-pixels` falharam; o
primeiro era erro do roteiro, e o segundo passou a usar uma janela menor. A execução seguinte ainda não terminou.

### Uma simulação só

`split-same` joga a mesma partida duas vezes, com o mesmo sorteio inicial e um tick por quadro: luta com quatro
inimigos, inventário aberto e troca de sala. A cada tick grava um resumo de **todos** os personagens (vida, mana, XP,
itens, posição, tempos), de todas as partículas, do gerador de sorteios e de cada som que um script toca.

| Heróis | Ticks comparados | Shared e Split |
|---|---|---|
| 2 | 527 | idênticos em todos |
| 3 | 537 | idênticos em todos |
| 4 | 557 | idênticos em todos |
| 4, com um sorteio a mais | 557 | diferença encontrada na linha 137, como esperado |

### Desempenho

Medido em Linux, processador Xeon de 2,3 GHz com 4 núcleos, desenho por software (llvmpipe), 1280 × 720, mesma sala.
Tempo por quadro em milissegundos.

| Heróis | Shared, mediana / p95 | Split, mediana / p95 | FPS em Shared / Split | Ticks por segundo |
|---|---|---|---|---|
| 2 | 12,3 / 14,5 | 16,0 / 19,2 | 81 / 62 | 62,4 a 62,6 |
| 3 | 11,6 / 13,7 | 18,5 / 20,9 | 87 / 54 | 62,2 a 62,5 |
| 4 | 13,9 / 15,6 | 24,2 / 27,5 | 72 / 41 | 62,4 a 62,6 |

Média de duas amostras de 240 quadros por modo. A velocidade da partida é a mesma em todos os casos.

**Shared deste lote contra a v0.37.6**, com os dois jogos lado a lado em núcleos separados, 12 amostras de 600 quadros cada:

| Heróis | v0.37.6 | Este lote | Diferença da mediana |
|---|---|---|---|
| 2 | 9,60 ms | 9,71 ms | +1,1% |
| 4 | 12,50 ms | 12,54 ms | +0,3% |

Não há promessa de FPS para um computador real. Os dois ambientes desenham pelo processador, sem placa de vídeo.

### Não coberto por teste automático

- Botões e portas trancadas do Abyss em Split Screen. A entrada na sala e as quatro câmeras foram testadas.
- Desencantar em Split Screen. Encantar foi testado e usa a mesma mira.
- Alt+Tab de verdade: o teste envia só o aviso de foco que o Windows mandaria.
- Zona morta e controles remapeados: usam o código do Lote 48, que não mudou.

## Limitações

- Não testado: controles físicos, placas de vídeo reais, Alt+Tab no Windows e campanha completa em Split Screen.
- O tamanho das letras em uma vista de 640 × 360 tem cerca de três quartos do normal, ou menos com muitas páginas abertas.
- A loja, o livro e o inventário cobrem boa parte de um quarto de tela. Os outros jogadores não são afetados.
- O botão "Message" e o mapa continuam nos cantos da tela inteira, por cima das vistas de P1 e P2.
- O mouse só mexe na janela da vista em que está o cursor. Sem herói no teclado, as teclas de câmera valem para a vista
  sob o cursor.
- Erro antigo, não corrigido aqui: quando um herói entra na lista de recordes, `WHISCORE.SRC` escreve até 20 bytes depois
  do fim do `CONFIG.DAT` na memória. Acontece também em Shared, e o script é o mesmo da v0.37.6. Vale um lote separado.

## Como voltar atrás

- Para o jogador: escolha **Shared** em Settings. É o caminho de desenho clássico.
- Para o projeto: remova do `windows-build.yml` as três linhas que citam `lote-54-split-screen`. Nenhum outro lote depende dele.
  O byte 103 gravado por esta versão é ignorado pela v0.37.6.

## Arquivos e possíveis conflitos

Novos: `lote-54-split-screen/`, `qa/split.h`, `qa/nav/split-*.txt`, `qa/nav/_three.txt`, `qa/nav/_four.txt`, `docs/SPLIT-SCREEN*.md`
e `docs/split-screen/`.

Alterados: `.github/workflows/windows-build.yml` (3 linhas na montagem e um job novo no fim), `qa/nav.h`, `qa/probe.h`,
`qa/probe.sh` e `qa/navigation.ps1`.

- A branch `lote-30-fast-druid-xp-lote53` (ce592970a2474a79435863543361348505e8dd95) mexe em `lote-19/xp.c` e
  `lote-15-balance/apply.py`. Não há arquivo em comum, e a junção de teste não deu conflito. A XP dela não foi copiada.
- Outro lote que mude a câmera, `WSTATUS`, `WSETTING`, `WFADER` ou `kz_nav.h` deve entrar **antes** deste na lista.
- Ordem sugerida: primeiro o lote da XP do Druida, depois este, com uma execução completa do CI após cada um.

## Repetir os testes

Linux, com o jogo montado:

```
gcc -std=gnu11 -Wall -Wextra -Werror -fsanitize=address,undefined lote-54-split-screen/split_test.c -o split && ./split
```

Windows, na pasta com `game/` (jogo, `probe.exe` e `qa-items.sdf`):

```
./project/qa/navigation.ps1 -Only split-*        # só o Split Screen
./project/qa/navigation.ps1 -Except split-*      # só os testes anteriores
```
