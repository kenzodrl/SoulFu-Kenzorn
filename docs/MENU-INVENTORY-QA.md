# Lote 48: menus e inventário por controle, teclado e mouse (v0.37.0)

- Base: `main` v0.36.1, `9a91cb0e0ee0ccb8a002f9e513f1fd5fa399a13c`
- Os commits depois do código testado mudam só este documento.
- Branch: `lote-48-menu-inventory-navigation`
- Versão candidata: `0.37.0`
- Código testado: `ba176eb0e6b9f27c850692c0ff145148ee7d452b`
- Execução do Windows: [51141467583](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51141467583), aprovada
- ZIP: [SoulFu-Kenzorn-v0.37.0-Windows-x64-PORTABLE](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51141467583/artifacts/17581662522), 12.724.994 bytes. Exige login no GitHub e
  expira em 21/01/2027. SHA-256: `7a9107f2a0a8337a4414b04d88b3a6a4a9b444df016f4ebe4e4e64866c6b2200`
- Registros e capturas do Windows: [menu-navigation](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51141467583/artifacts/17583307855), até 22/03/2027

**Os testes usam controles virtuais do SDL. Nenhum controle físico foi testado.** O teste manual no fim deste
documento continua obrigatório para aprovar o lote.

## O que mudou para quem joga

| Antes (v0.36.1) | Agora (v0.37.0) |
|---|---|
| Menus só com mouse | Menus com controle, teclado ou mouse. O último usado assume |
| Pausa só com ESC | ESC ou o comando **Menu** (Start), que pode ser trocado em Controls |
| Nome do herói só com teclado | Teclado na tela para quem usa controle |
| Inventário de controle por combinações de botões | A abre as ações do item: equipar, usar, mover, dar, descartar, vender |
| Descartar e vender sem aviso | Descartar, vender caro e sair sem salvar pedem confirmação |
| Com 3 ou 4 jogadores as janelas se cobriam | Cada inventário encolhe para a própria coluna |

Padrão no controle reconhecido: direcional ou analógico esquerdo escolhem, A confirma, B volta, LB e RB trocam de
painel, Start é o Menu. No jogo, LB continua abrindo o inventário e RB troca de página. No teclado: setas, Enter,
ESC, PgUp e PgDn. Backspace fecha o inventário. O mouse continua clicando e arrastando como antes.

## Imagens

Todas saíram do jogo compilado, sem edição além do recorte lado a lado.

- [Menus, antes e depois](menu-inventory/antes-depois-menus.jpg)
- [Inventário, loja e dois jogadores, antes e depois](menu-inventory/antes-depois-inventario.jpg)
- [Quatro inventários em 1024×768](menu-inventory/quatro-jogadores.jpg)
- [1280×720](menu-inventory/tela-1280x720.jpg) e [1920×1080](menu-inventory/tela-1920x1080.jpg)

## A. Auditoria

### Telas

"Global" quer dizer que um dispositivo por vez manda na tela. "Do jogador" quer dizer que só o dispositivo daquele
jogador manda.

| Tela | Script | Antes | Dono | O que foi feito |
|---|---|---|---|---|
| Abertura | KZINTRO | mouse e teclado | global | qualquer botão avança |
| Menu principal | WMAIN | mouse | global | foco próprio, inclusive bandeira de idioma |
| Novo jogo | WSPAWN, WLEAVE | mouse, nome no teclado | global | listas, barras, travas e teclado na tela |
| Carregar | WLOAD, WLOADER | mouse | global | foco, slot vazio recusado |
| Configurações | WSETTING | mouse | global | listas, barras com passo fixo, Cancel |
| Teste de vídeo | WSCREEN | mouse | global | confirmar ou voltar, com tempo limite original |
| Controles | WCONTROL, WCLOSER | mouse | global | linha Menu, captura, Cancel e Defaults |
| Rede | WNETMAP | mouse | global | aviso "Sorry" com foco |
| Recordes | WHISCORE | mouse | global | rolagem e voltar |
| Pausa e perguntas | WFADER | ESC e mouse | quem abriu | menu com Resume, Map, Messages, Save Game e Quit |
| Salvar | WSAVE | mouse | quem abriu | slot, sobrescrever pede confirmação |
| Mapa | WAUTOMAP | mouse | quem abriu | foco e fechar |
| Mensagens | WMESSAGE | mouse | quem abriu | abre e fecha pela pausa |
| Inventário e loja | WSTATUS, KZBAG | mouse e combinações | do jogador | foco, lista de ações, páginas |
| Companheiros | WHELPER | mouse | do jogador | mochila, dar e devolver itens, renomear |
| Livros e jogo do livro | WBOOK, IBOOK | mouse | do jogador | virar página e fechar |
| Rodas de Tinker, Priest, Druid e Elf | próprios | controle e mouse | do jogador | **não alteradas** |
| Ferramentas de edição | WTOOLS e outras | mouse | desenvolvedor | fora do escopo, não aparecem no jogo normal |

"It's Free!" não abre janela na versão original. Isso não mudou.

### Caminho do jogador

```
Abertura -> Menu principal -> Controls (escolhe o controle) -> Local Game -> nome e classe -> Start Game
  -> jogo <-> Menu/ESC <-> Pausa -> Map | Messages | Save Game | Quit (pergunta) -> Menu principal
  -> jogo <-> Items  <-> Inventário -> ações do item | Loja | Estatísticas | Virtudes | Companheiros
Menu principal -> Load Game -> jogo
```

### Como funciona por dentro

- `kz_nav.h` lê os dispositivos uma vez por quadro e produz ações: direções, confirmar, voltar, menu, painel.
- Cada botão, lista, barra e campo já existente informa sua posição, e o foco anda por essas posições.
  Nenhuma tela precisou de um mapa manual.
- O que um menu consome não chega ao herói. Um botão ainda pressionado quando a tela fecha precisa ser solto antes.
- O comando Menu usa bytes que estavam livres no CONFIG.DAT (29 no controle, 30 e 31 no teclado, em cada jogador).
  Zero significa "padrão do dispositivo", por isso uma configuração antiga abre sem conversão.
- O controle nunca finge ser teclado nem ESC.

### Riscos que guiaram os testes

Item duplicado ou perdido em troca, compra ou venda. Ataque ao fechar um menu. Um jogador mexendo no menu do outro.
Controle desconectado com janela aberta. Item trocado enquanto a lista está aberta. Número de item acima de 255
cortado para 8 bits.

## B a E. Matriz de testes

Cada roteiro é um texto em `qa/nav/`, executado no jogo real com eventos de dispositivo SDL. Rodam no Windows pelo
trabalho `Drive menus and inventory without a mouse`. "Passou" vale para o Windows e para o Linux de desenvolvimento.

| Tela ou regra | Controle | Teclado | Mouse | Roteiro | Resultado |
|---|---|---|---|---|---|
| Abertura até o jogo salvo | sim | sim | sim | `full`, `keyboard`, `mouse` | passou |
| Fechar o jogo, abrir de novo, carregar | sim | | | `reload` | passou |
| As 9 classes, do New Game ao inventário | sim | | | `classes1`, `classes2` | passou |
| Controls: conflito, captura, Cancel, Defaults | sim | sim | | `controls` | passou |
| Controle sem nomes de botões | sim | | | `generic` | passou |
| Analógico: zona morta, passo, repetição | sim | | | `stick` | passou |
| Configurações, rede, recordes, troca de dispositivo | sim | sim | sim | `screens` | passou |
| Nova resolução: pergunta, confirmar, recusar | sim | | | `video`, `video-keep`, `video-back` | passou |
| Redimensionar com inventário e pausa abertos | sim | | sim | `resize` | passou |
| Pausa: abre uma vez, nada vaza para o herói | sim | sim | | `pause` | passou |
| Equipar, mover, usar, descartar, mochila cheia, requisitos | sim | | | `bag` | passou |
| Itens 0, 1, 254 a 257, 511, 1024 e 4095, e recusados 3000 e 4096 | sim | | | `bag-ids` | passou |
| Arrastar com o mouse | | sim | sim | `drag` | passou |
| Loja: comprar, vender, falta de moeda, cheio, troca no meio | sim | | | `shop` | passou |
| Loja de animais e companheiros | sim | | | `petshop`, `pets` | passou |
| Pontos, páginas e encantamento mirado | sim | | | `stats` | passou |
| Livros e jogo do livro | sim | | | `book` | passou |
| Dois controles iguais, listas e compras simultâneas, dar item | sim | | | `coop` | passou |
| Teclado com controle | sim | sim | | `mixed` | passou |
| Desconectar, reconectar, morrer, sair com inventário aberto | sim | | | `coop-lost` | passou |
| Trocar de sala com inventário aberto | sim | | | `room` | passou |
| Quatro controles, quatro inventários | sim | | | `four` | passou |
| Imagens das telas principais | sim | | | `capture` | passou |

`nav_test.c` testa a parte lógica (borda, repetição, bloqueio, escolha do vizinho) com verificação de memória, a cada
compilação.

### Regressão anterior

A execução citada no topo também rodou, sobre o mesmo ZIP:

- identidade do pacote: lista exata de arquivos, SHA-256 de cada um, versão, `BUILD-COMMIT.txt`, abrir e fechar;
- encontros em movimento, itens acima de 255, criação e recarga do Druid;
- a sequência integrada: `new`, `abyss`, `retreat`, `rematch`, `cleared`, `field`, `travel`, `wheel`, `workshop`,
  `gallery`, `reload`, `resume`, `shop`, `wizard-mana`, `merchant`, `elf-tame`, `priest`, `gnome`, `recover`,
  `damaged`, `camera`, `profile` e `mixer`.

Resultado: tudo passou.

**Medições desligadas, sem cobertura no Windows nesta branch:** progressão por classe (`-ProgressionOnly`), foco por
classe, G'nome com INT 50 e balanceamento do Priest (`-PriestBalanceOnly`). O workflow só as liga em branches próprias.
Elas medem combate, que este lote não altera. `progress1` e `lategear` rodaram no Linux e passaram. As outras não rodaram.

### Execuções anteriores que falharam

Nenhuma falha foi escondida ou desligada. Todas ocorreram no Windows e foram corrigidas na origem.

| Execução | Falha | Causa |
|---|---|---|
| [51122153393](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51122153393) | compilação | recurso do Python ausente na versão 3.10 |
| [51125343209](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51125343209) | `keyboard` | classe sorteada não podia usar o item do teste |
| [51129356608](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51129356608), [51131133777](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51131133777) | `coop`, `pause` | o teste olhava o golpe depois que ele já tinha acabado |
| [51134527921](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51134527921), [51137605366](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51137605366) | `stick`, `coop` | o foco deu a volta na lista e parou onde começou |

Fora a primeira, todas eram erros do teste. O jogo não precisou mudar por causa delas.

### Mudanças em testes existentes

- **`qa/probe.h`, vida inicial do Druid:** o limite aceito passou de 21 para 22. A fórmula do jogo, idêntica à da
  v0.36.1, dá de 18 a 22. O sorteio desta versão saiu 22 e o limite antigo estava errado. O jogo não mudou.
- `lote-6/tests.py`, `native-menu/verify.py` e `qa/check_data.py`: atualizados para os textos e a quantidade de
  arquivos novos. Nenhuma verificação foi retirada.

## Limitações conhecidas

- `bag` falhou uma vez no ensaio local da junção, com o computador sobrecarregado: a lista de ações não estava aberta e B
  fechou o inventário. Não se repetiu em 168 tentativas a poucos quadros por segundo, nem em três novas execuções. A causa
  provável é um passo repetido a mais do foco, mas isso não foi provado.
- Dois controles iguais desconectados ao mesmo tempo voltam na ordem dos jogadores, porque o SDL não os distingue.
- Só um jogador de teclado usa Enter e as setas. Um segundo jogador no mesmo teclado mantém os atalhos de ataque
  sobre o item.
- Se Items for posto no botão A, dentro do inventário ele fecha em vez de confirmar.
- Um nome comprido pode cobrir por um instante a linha de baixo da loja. Ele também aparece inteiro na lista de ações.
- Com 4 jogadores em 1024×768 as letras do inventário ficam menores para caber.
- O teclado na tela, durante o jogo, cobre o centro da imagem enquanto se renomeia um companheiro.
- Ao redimensionar com um menu aberto, a janela do menu fica onde estava e pode sair do centro, como antes.
- O ZIP e as imagens do Windows não puderam ser baixados para o ambiente de desenvolvimento, que bloqueia o endereço de
  download do GitHub. A conferência do ZIP foi feita pela própria execução do Windows.
- As imagens em 1280×720 e 1920×1080 vieram do Linux. O Windows do GitHub usa a tela dele.

## Conflito provável com o PR #12

O PR #12 (`fix/throwing-weapons-feedback`) não foi alterado e continua recebendo commits. Comparado no commit
`5ac2bb8` (v0.36.8), quatro arquivos conflitam. Nenhum deles é código do jogo:

| Arquivo | Como resolver |
|---|---|
| `.github/workflows/windows-build.yml` | manter os dois. Ordem dos patches: `lote-47-throw-feedback`, `lote-49-targeting`, `lote-48-menu-navigation` |
| `qa/VERSION` | versão escolhida pelo diretor técnico |
| `native-menu/verify.py` | 1990 arquivos, unindo as duas listas |
| `qa/check_data.py` | 276 scripts, unindo as duas listas |

Um ensaio local dessa junção, não publicado, foi feito com o commit `5f73667` do PR #12. Todos os patches se aplicaram,
e `new`, `priest`, `elf-tame`, `bag`, `coop`, `shop` e `full` passaram no Linux. O teste `new-druid` parou na abertura da roda.
Ele para no mesmo ponto com o PR #12 sozinho, no Linux e também na
[execução do Windows daquele PR](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51140790538). Os commits seguintes
do PR #12 tratam disso e não entraram no ensaio. A junção definitiva precisa da própria execução no Windows.

## Teste manual (cerca de 40 minutos)

Antes: copie a pasta `.soulfu` do seu perfil. Extraia o ZIP em uma pasta nova. Tenha um controle e, para a parte 3,
outro controle ou o teclado.

**1. Menus só com o controle (10 min)**

1. Abra `soulfu.exe` e largue o mouse. O menu deve mostrar **v0.37.0**.
2. Desça até Controls, aperte A em Device e escolha Joystick 1. A linha Menu deve mostrar Start.
3. Salve com LB e A. Abra Settings, mude o volume e salve no botão Save. B sai sem salvar.
4. Local Game: escreva um nome no teclado da tela, escolha uma classe e comece.
5. Observe: o item escolhido está sempre visível? Algum botão ficou inalcançável?

**2. Jogo sozinho (15 min)**

1. Aperte Start. A pausa abre uma vez. Aperte de novo: fecha, e o herói **não** ataca.
2. LB abre o inventário. A em uma arma: equipe, veja a comparação, devolva para a mochila.
3. Use uma poção: deve sumir só uma. Descarte algo: deve perguntar antes.
4. Vá à loja: compre, venda, tente comprar sem moedas e cancele uma compra.
5. Pausa, Save Game, Quit. Feche o jogo, abra e carregue. Itens, moedas e o botão Start continuam iguais?
6. Repita rápido com teclado e mouse, inclusive arrastando um item.

**3. Dois jogadores (15 min)**

1. Em Controls, ponha o jogador 2 no outro dispositivo.
2. Um abre o inventário enquanto o outro anda e ataca. Nenhum deve mexer na tela do outro.
3. Os dois na loja ao mesmo tempo, comprando juntos. Confira itens e moedas.
4. Desligue um controle com o inventário aberto e ligue de novo.
5. O jogador 2 aperta Start: só ele deve mandar na pausa.

Anote: controle usado (marca e se é cabo ou Bluetooth), tela, passo e o que aconteceu. Uma foto ajuda.
