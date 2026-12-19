# SoulFu: Kenzorn — reconstrução Godot

Esta pasta contém a implementação nova, isolada da engine original.

## Estado atual

- Engine: Godot 4.3; linguagem: GDScript.
- Menu principal: referência visual aprovada, com oito alvos de interação independentes da arte e hover dourado discreto.
- Local Game: o botão abre a tela de configuração do primeiro personagem local; o perfil pode ser salvo ou salvo e carregado diretamente no primeiro mapa de teste.
- Load Game: detecta o perfil salvo e reabre a tela de configuração com os dados persistidos; o jogador pode revisar o perfil e entrar no mapa.
- Settings: volume mestre e modo de tela cheia, com persistência local.
- Controls: remapeamento local das seis ações de movimento/salto/corrida, persistência em `user://settings.cfg`, cancelamento por Escape e bloqueio de teclas duplicadas.
- High Scores: histórico local das sessões do primeiro mapa, ordenado por duração e com opção de limpar os registros, persistido em `user://high_scores.cfg`. Como o mapa atual ainda não possui objetivos nem pontuação de gameplay, os registros são de duração da sessão, não pontuações competitivas.
- It's Free!: entrada da frase NICEWARE original e desbloqueio das oito classes durante a sessão.
- Network Game: fora do escopo desta etapa; não é necessário para a versão de uso local.
- First Map: área 3D de teste com movimentação em terceira pessoa, colisão, corrida, salto, câmera controlada pelo mouse e menu de pausa.
- Configuração do personagem: nome editável, gerador de nomes baseado nas listas originais, seleção Soldier/Wizard da edição gratuita, travas de nome/classe e quatro parâmetros de aparência equivalentes aos campos originais `eqcol01` e `eqcol23`.
- Persistência: perfil versionado salvo em `user://local_player.cfg`, incluindo classe, travas, seed, aparência e os campos legados `eqcol01`/`eqcol23`.
- Atributos: geração determinística de Hits, Mana, Strength, Dexterity e Intelligence usando a tabela original `RANDOM.DAT` e os bônus de classe de `CPLAYER.SRC`.
- Nomes: seleção de segmentos Soldier e Wizard (WIZARD0/WIZARD1) seguindo as tabelas originais e a regra de repetição do hífen.
- Preview: desativado temporariamente após inspeção visual revelar peças desconectadas. `PLRFULL0.DDD` não é o personagem jogável montado.
- Requisito para reativação: portar o esqueleto compartilhado `PLAYER.DDD`, a seleção de peças de `PLAYER.DAT`/`CPLAYER.SRC`, a montagem de pernas, tronco, braços, ombreiras, pés, cabeça, cabelo, boca e olhos, o skinning de `render.c` e as texturas RGB originais. O preview só será considerado concluído após validação visual do personagem inteiro no Windows.

## Arte e escala

- Janela de referência: 1672×941.
- Arte limpa do menu: 1640×984 (5:3), ajustada à janela.
- A arte fica versionada em 66 segmentos Base64 em `assets/reference/`; o workflow reconstrói uma cópia temporária, valida seu SHA-256 e a remove antes de importar e executar o projeto.

## Abrir

Abra esta pasta como projeto no Godot 4.3.

## Limites da primeira versão de teste

- O primeiro mapa é um pátio 3D provisório criado em Godot para validar a cadeia menu → criação de personagem → entrada no mundo. Ainda não é um mapa original convertido nem o resultado do MAPGEN legado.
- O personagem no mapa é uma cápsula provisória. O modelo jogável original exige montagem de peças, esqueleto, skinning e texturas; não foi substituído por um modelo fragmentado.
- Load Game reabre o perfil salvo no configurador e permite iniciar o mapa de teste com esse perfil. Não restaura posição, inventário ou estado de uma partida anterior.
- Network Game não faz parte do escopo local. High Scores mantém registros locais de duração das sessões de teste; pontuação de gameplay depende da implementação de objetivos e sistemas de jogo.

## Próximos marcos

1. Montar o preview fiel de Soldier/Wizard na criação de personagem.
2. Portar a geração de personagens e a confirmação/início de partida, comparando com `WSPAWN.SRC` e `WLEAVE.SRC`.
3. Converter o primeiro mapa original/MAPGEN e substituir o pátio provisório.
4. Portar movimento, combate, IA, inventário, progressão e persistência por etapas.
5. Auditar saves e rede antes de habilitar Load Game completo e Network Game.

Cada marco exige parser/importação, smoke test headless, export Windows x64 e validação visual/funcional identificada separadamente.
