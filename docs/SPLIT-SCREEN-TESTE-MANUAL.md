# Teste manual do Split Screen (Lote 54)

Tempo: 20 a 35 minutos. Você não precisa instalar nem compilar nada.
Os testes automáticos usaram controles virtuais. **Este teste é o primeiro com controles de verdade.**

## Antes de começar (3 minutos)

1. Copie a pasta `.soulfu` para um lugar seguro. Ela fica em `C:\Users\SEU NOME\.soulfu` e guarda seus saves.
2. Baixe o [ZIP de teste](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51207649747/artifacts/17609334316)
   (precisa estar logado no GitHub) e extraia em uma **pasta nova**, por exemplo `SoulFu-Lote54`. O arquivo tem o mesmo
   nome da versão 0.37.6 normal, então não misture as duas.
3. Abra `BUILD-COMMIT.txt`. Ele deve começar com `d79d920`. Se for outro, você está com o jogo errado.
4. Ligue os controles antes de abrir o jogo e abra `soulfu.exe`.
5. Em **Controls**, escolha o controle de cada jogador.

Para voltar atrás: feche o jogo, apague a pasta nova e use a antiga. Se quiser, devolva a cópia da `.soulfu`.

Anote para cada item: **ok** ou **problema** (o que você fez, o que viu e uma foto da tela).

## Parte 1: um jogador (3 minutos)

- [ ] Abra **Settings**. A linha **Co-op Camera** está em **Shared**.
- [ ] Mude para **Split Screen**, clique em **Save**, feche o jogo e abra de novo. A opção continua em Split Screen.
- [ ] Comece um jogo com 1 herói. A tela fica inteira, sem divisão.

## Parte 2: dois jogadores (8 a 10 minutos)

- [ ] Comece com 2 heróis. P1 fica na esquerda e P2 na direita.
- [ ] Cada um gira e aproxima só a própria câmera (analógico direito).
- [ ] Vire as câmeras para lados opostos. Para os dois, "para cima" no controle anda para cima na própria tela.
- [ ] P1 ataca enquanto P2 abre o inventário. Nada se mistura.
- [ ] Fiquem longe um do outro na mesma sala. Os dois continuam aparecendo na própria vista.
- [ ] P1 passa por uma porta. Os dois mudam de sala juntos, como sempre.
- [ ] Vá até uma loja. Start perto do vendedor abre a loja só na sua metade. Compre e venda um item.
- [ ] Longe da loja, Start abre a pausa na tela inteira. Em **Camera: Split**, aperte A. A tela volta a ser uma só, sem pulo forte.
- [ ] Volte para Split pela mesma pausa.
- [ ] Desligue o controle de P2 com o inventário aberto. O inventário fecha, a divisão continua e P1 joga normalmente.
- [ ] Ligue o controle de novo. Ele volta a mover o P2.
- [ ] Salve, saia, carregue. Heróis, itens e dinheiro estão iguais.

## Parte 3: três jogadores (4 a 6 minutos)

- [ ] P1 em cima à esquerda, P2 em cima à direita, P3 embaixo à esquerda. O quarto espaço fica escuro.
- [ ] P3 anda, gira a câmera, ataca e abre o inventário.
- [ ] Deixe um herói morrer. A divisão continua e a câmera dele fica parada.
- [ ] Na cidade, reviva esse herói. A câmera volta para ele.

## Parte 4: quatro jogadores (6 a 10 minutos)

- [ ] P4 aparece embaixo à direita e obedece só ao controle 4.
- [ ] Abram os quatro inventários ao mesmo tempo. Dá para ler tudo do sofá?
- [ ] Abram as rodas ao mesmo tempo (Gnome, Priest e Druid). Cada roda fica no canto da vista do dono.
- [ ] Elf ou Priest: escolha um alvo com a câmera girada. O círculo aparece onde você aponta.
- [ ] Gnome: entre no kart ou no Draco. A câmera se afasta só para ele.
- [ ] Lutem os quatro na mesma sala por 2 minutos. O jogo está rápido o bastante?
- [ ] Alt+Tab, tela cheia, janela e mudança de tamanho. A divisão se ajusta.

## Se só houver dois controles

Faça as partes 1 e 2. Teclado e mouse podem ser o terceiro jogador. Marque a parte 4 como **não testada**.

## O que mandar de volta

- Quantos controles e de que tipo, resolução da tela e placa de vídeo.
- Os itens com problema.
- Sua opinião: tamanho das letras, distância da câmera e linha divisória.
