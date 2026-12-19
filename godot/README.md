# SoulFu: Kenzorn — reconstrução Godot

Esta pasta contém a implementação nova, isolada da engine original.

## Estado atual

- Engine: Godot 4.3; linguagem: GDScript.
- Menu principal: referência visual aprovada, com oito alvos de interação independentes da arte e hover dourado discreto.
- Local Game: o botão abre a tela de configuração do primeiro personagem local.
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

## Próximos marcos

1. Portar os recursos 3D originais de personagens e construir o preview animado da tela Local Game.
2. Portar a geração de atributos e o fluxo de confirmação/início de partida, comparando com `WSPAWN.SRC` e `WLEAVE.SRC`.
3. Implementar suporte a dispositivos e até quatro jogadores, respeitando `WMAIN.SRC` e `WCONTROL.SRC`.
4. Portar mapas, movimento, combate, IA, inventário e persistência por etapas.
5. Auditar saves e rede antes de implementar Load Game e Network Game.

Cada marco exige parser/importação, smoke test headless, export Windows x64 e validação visual/funcional identificada separadamente.
