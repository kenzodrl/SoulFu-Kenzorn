# Plano de reconstrução completa em Godot 4

## Decisão técnica

A nova implementação será feita em Godot 4.x com GDScript. A escolha prioriza interface 2D, iteração visual rápida, exportação Windows e uma arquitetura acessível de manter. O código legado continua preservado como referência funcional e fonte de regras; não será apagado nem substituído.

## Repositório e isolamento

- Repositório: `kenzodrl/SoulFu-Kenzorn`.
- Branch de reconstrução: `godot/soulfu-kenzorn-rebuild`.
- Base inicial: `main`, commit `a35c78d8ae2038166748d7a4a4b718333abb839f`.
- A branch `main`, as branches de lotes e o upstream comunitário não são alterados.
- A implementação antiga permanece disponível para comparação e recuperação de lógica.

## Marcos concluídos

### Menu principal
- Referência visual aprovada e preservada.
- Oito alvos de interação independentes da arte.
- Hover e pressed discretos, sem ocultar a tipografia.
- Arte sem cursor incorporado.
- Build Windows x64 validada no GitHub Actions.

### Entrada em Local Game — primeiro incremento
- O botão Local Game abre uma tela dedicada de configuração do Player 1.
- Nome editável e gerador de nomes usando as listas originais Soldier/Wizard.
- Seleção de classe limitada às duas classes disponíveis na edição gratuita original.
- Travas de nome e classe.
- Quatro parâmetros de aparência correspondentes aos campos originais `eqcol01` e `eqcol23`.
- Geração determinística dos cinco atributos com a tabela original `RANDOM.DAT` e bônus de Soldier/Wizard de `CPLAYER.SRC`.
- Gerador de nomes Soldier/Wizard com os segmentos originais, incluindo as duas listas de Wizard e a regra do hífen.
- Perfil versionado persistido em `user://local_player.cfg`, com seed e campos de aparência legados.
- Preview 3D anterior desativado após inspeção visual mostrar peças desconectadas. `PLRFULL0.DDD` não representa o personagem jogável montado. O port fiel exige: esqueleto compartilhado `PLAYER.DDD`; seleção de modelos via `PLAYER.DAT` e `CPLAYER.SRC`; montagem de pernas, tronco, braços, ombreiras, pés, cabeça, cabelo, boca e olhos; skinning equivalente a `render_bone_frame()` em `render.c`; e os canais RGB originais. Reativar somente após validação visual completa no Windows.

## Auditoria confirmada

### Base antiga e build
- A versão original é escrita em C e usa scripts próprios compilados pelo compilador SSC.
- O pipeline Windows x64 recompila o projeto comunitário `soulfu-dev/soulfu`, fixado em `ac6840327d61d279305f12a135e84678626677c8`.
- Os recursos compilados do jogo são empacotados em `datafile.sdf`.
- O pacote Windows inclui `soulfu.exe`, `datafile.sdf`, SDL2 e SDL2_net.
- O código original e os scripts de menu continuam como fonte de verdade para regras e fluxos.

### Fluxo original de Local Game
- `WMAIN.SRC`: verifica dispositivos locais; chama `MAPGEN.Setup()`, prepara a sala inicial e cria uma janela `WSPAWN` por jogador configurado.
- `WSPAWN.SRC`: configura nome, classe, seed, aparência, preview de modelo 3D e atributos derivados; ao confirmar, cria o personagem e registra `SYS_LOCALPLAYER`.
- `WLEAVE.SRC`: confirma início da partida, limpa o estado de preparação, cria janelas de status e aciona a transição para o jogo.
- `WSPAWN.SRC` limita a edição gratuita a Soldier e Wizard; a edição paga habilita oito classes.
- O protótipo Godot implementa atualmente apenas a configuração persistente de um personagem; o ciclo completo ainda precisa ser portado.

## Arquitetura alvo

Separar quatro camadas:

1. **Apresentação:** cenas Godot, temas, arte, animações, escala e acessibilidade.
2. **Navegação/estado:** roteador de telas e estado de sessão; nenhuma regra de jogo escondida em callbacks visuais.
3. **Domínio do jogo:** entidades, combate, física, IA, inventário, progressão, mapas e regras.
4. **Persistência e transporte:** formato de save versionado, importador de dados antigos e camada de rede.

Sistemas devem ter interfaces explícitas e testes independentes. A lógica de domínio não deve depender de nós visuais.

## Próximos passos técnicos

1. Extrair e portar os modelos/ações de personagem originais para o preview 3D.
2. Reproduzir a geração de classe/atributos com o mesmo seed e validar contra o código original.
3. Implementar o fluxo de confirmação de personagens e a transição de preparação para partida.
4. Portar configuração de dispositivos e suporte a até quatro jogadores.
5. Inventariar e portar mapas, colisões, spawn, movimento, combate e IA.
6. Auditar saves e protocolo de rede antes de implementar Load Game e Network Game.

## Critérios de aceite por marco

- Projeto abre sem erros no Godot 4.
- Cena e scripts passam pelo parser/validador headless.
- A referência visual é comparada com screenshot real da cena, não com mockup externo.
- Interações são testadas por automação sempre que possível.
- Cada sistema portado tem testes funcionais e regressão contra a versão antiga.
- Builds Windows só são declarados prontos após geração e inspeção do artefato.
- Teste em runtime Windows é identificado separadamente de compilação.
