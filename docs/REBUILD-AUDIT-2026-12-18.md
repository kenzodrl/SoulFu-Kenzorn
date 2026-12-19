# Auditoria e plano de reconstrução — 18/12/2026

## Escopo e preservação

- Repositório privado e independente: `kenzodrl/SoulFu-Kenzorn`.
- A branch `main` não foi modificada.
- A base original comunitária usada pelo pipeline é `soulfu-dev/soulfu`, commit `ac6840327d61d279305f12a135e84678626677c8`.
- O upstream não foi modificado.
- O trabalho de reconstrução continua em `rebuild/kenzorn-ui-from-zero`, criada a partir de `ba293ab2f85d16d82ab60a1e4d75ecde13df4418`.

## Referência visual oficial

A referência aprovada é o arquivo de quatro telas **Telas retrô de SoulFu Kenzorn.png**, recuperado do acervo de arquivos da conversa. O painel inferior direito é o alvo principal do menu: arco de pedra, tochas, estandartes vermelhos, castelo ao pôr do sol, logotipo dourado/vermelho, placa central, oito ações, bandeira inglesa, personagem e balão de fala, Zucchini, créditos, baú e poção.

A prévia atualmente gerada pelo workflow foi inspecionada. Ela usa uma arte vetorial simplificada em `assets/kenzorn-screens.svg` e não reproduz o nível de detalhe, proporção e composição da referência aprovada. Portanto, a prévia do build #158 não deve ser tratada como aceite visual.

## Base funcional e histórico

### Base estável
- `main` em `a35c78d8ae2038166748d7a4a4b718333abb839f` é a base estável identificada no README: Lote 2 compilado e confirmado pelo usuário no Windows 11.
- A base de desenvolvimento mais avançada contém os patches de gameplay dos Lotes 3, 4 e 5, além do pipeline de menu.
- O Lote 4 foi documentado como testado pelo usuário.
- O Lote 5 corrige a inicialização da memória de janelas no array correto; no build #158 foi aplicado e compilado, mas runtime de gameplay ainda precisa ser revalidado.

### Build existente
- Branch: `feature/kenzorn-ui-system-rewrite`.
- Commit: `ba293ab2f85d16d82ab60a1e4d75ecde13df4418`.
- Workflow Windows 64-bit build #158: sucesso.
- Etapas confirmadas: patches de gameplay, preparação de bibliotecas, compilação Windows x64, payload do instalador, compilação NSIS e upload.
- Artefato NSIS gerado: `SoulFu-Kenzorn-Setup.exe` (aprox. 7,7 MB).
- O build não executou o jogo em uma sessão gráfica Windows. Não há validação de runtime, interação ou proporções 4:3/16:9 nesse resultado.

## Branches experimentais preservadas

Foram criadas referências de arquivamento antes de qualquer limpeza:

| Branch original | Referência de arquivo |
|---|---|
| `feature/kenzorn-branding` | `archive/2026-12-18/feature-kenzorn-branding` |
| `feature/kenzorn-menu-layout-tune` | `archive/2026-12-18/feature-kenzorn-menu-layout-tune` |
| `feature/kenzorn-menu-rebuild-2` | `archive/2026-12-18/feature-kenzorn-menu-rebuild-2` |
| `feature/kenzorn-pixel-art-scene` | `archive/2026-12-18/feature-kenzorn-pixel-art-scene` |
| `feature/kenzorn-ui-system-rewrite` | `archive/2026-12-18/feature-kenzorn-ui-system-rewrite` |
| `fix/kenzorn-ci-pillow-compat` | `archive/2026-12-18/fix-kenzorn-ci-pillow-compat` |
| `fix/kenzorn-ci-retry-trigger` | `archive/2026-12-18/fix-kenzorn-ci-retry-trigger` |
| `fix/kenzorn-menu-root-cause` | `archive/2026-12-18/fix-kenzorn-menu-root-cause` |

Cada referência foi criada a partir da ponta atual da branch correspondente. As branches originais ainda não foram excluídas: a integração disponível permite criar e comparar referências, mas não disponibilizou uma operação segura de exclusão remota. Não será usado force push nem qualquer operação indireta para contornar essa limitação.

## Diagnóstico do pipeline atual

O workflow atual acumula várias transformações sucessivas de `WMAIN.SRC`, `GENERIC.SRC`, `WBUBBLE.SRC`, `WSCREEN.SRC` e `display.c`. Há etapas antigas de layout e renderização que depois são parcialmente substituídas por scripts posteriores. Isso torna difícil provar qual implementação é a fonte final de verdade.

O workflow #158 terminou com sucesso, mas:
- o preview é um artefato estático, não captura do jogo em execução;
- o menu é composto por arte integrada à cena e hitboxes, sem prova de hover/pressed visual em runtime;
- o navegador de saves, configurações, controles e demais telas continuam dependentes das rotinas originais;
- a arquitetura de estados/navegação descrita em `docs/KENZORN-UI-REWRITE.md` ainda não foi implementada integralmente;
- não existe teste automatizado de 4:3 e 16:9 nem de todas as transições de tela.

## Direção técnica para a reconstrução

1. Congelar a lógica original de ações e side effects como camada de comportamento.
2. Criar um único conjunto de componentes visuais compartilhados: moldura, painel, título, botão, foco/hover/pressionado, modal, lista, slider e navegação de retorno.
3. Centralizar geometria e escala em funções comuns, calculadas a partir das dimensões virtuais da engine.
4. Manter IDs de ação estáveis e separar ação de apresentação.
5. Reconstruir primeiro o menu principal a partir da referência aprovada. A arte estática da referência pode ser preservada como composição deliberada, mas os estados interativos precisam de feedback independente e hitboxes precisamente alinhadas.
6. Em seguida, reconstruir navegador de saves, seleção de personagem, Settings, Controls, High Scores, confirmações, mensagens e loading sem alterar regras ou formatos do jogo.
7. Remover transformações duplicadas do workflow. Cada patch/gerador deverá ter uma única responsabilidade e uma verificação de pré-condição/pós-condição.
8. Exigir validações estruturais, compilação de todos os scripts, verificação dos assets e comparação de prévias em 16:9 e 4:3.
9. Distinguir sempre build automatizado, inspeção de imagem e teste prático em runtime Windows.

## Critério de aceite

A reconstrução só será considerada concluída quando todas as telas e transições estiverem integradas, as oito ações originais funcionarem, saves permanecerem compatíveis, os estados dos controles tiverem feedback visual, o pipeline não reintroduzir o menu antigo, e os pacotes Windows forem compilados e inspecionados. Sem sessão gráfica Windows, os testes de runtime serão explicitamente marcados como pendentes.

## Validação isolada

O workflow também está habilitado para o evento `pull_request` com destino exclusivo a `validation/kenzorn-ui-rebuild`. Essa branch temporária de validação foi criada a partir da mesma base da reconstrução; o PR de validação não será mesclado em `main`.

## Implementação inicial da reconstrução

- O renderizador compartilhado de hitboxes foi atualizado para distinguir hover, foco e pressionamento usando o retorno de estado do `WindowImage`.
- O menu principal recebeu navegação por teclado: setas para cima/baixo, Enter e Espaço; a seleção de teclado também recebe realce visual.
- A associação dos oito comandos continua apontando para os handlers originais: Local Game, Load Game, Network Game, Settings, Be Nice / Thanks, Controls, High Scores e Quit.
- O navegador de saves mantém as rotas originais; a alteração visual do botão não altera `SYS_LOAD`, `MAPGEN` ou a confirmação de carregamento.
- O workflow foi ajustado para publicar a prévia depois da última transformação do menu, verificar os scripts Python e a presença dos oito handlers, e gerar um ZIP portátil Windows x64 além do instalador.
- Essas alterações ainda não têm resultado de compilação próprio. O conector não retornou workflow run nem status de commit para os novos commits; portanto, não se declara que os novos scripts compilam.
- A arte atual continua baseada no SVG simplificado. A referência aprovada foi recuperada e comparada: o asset atual ainda não alcança sua riqueza visual. A substituição da arte e a reconstrução das telas secundárias permanecem pendentes.
- PR draft #7 foi aberto para validação isolada, com base em `validation/kenzorn-ui-rebuild`; não foi mesclado e não altera `main`.

## Estado de limpeza remota

As oito branches experimentais têm referências de arquivo verificadas. As branches originais continuam no GitHub porque não há uma ação de exclusão de branch disponível nesta integração. A exclusão não foi simulada por force push nem por exclusão de arquivos.

## Ajuste geométrico do menu principal

A imagem de referência foi inspecionada em sua resolução integral (1672×941). As oito áreas clicáveis anteriores cobriam praticamente toda a largura do menu e não correspondiam aos botões visíveis. Isso foi corrigido no gerador `patches/rewrite-kenzorn-main-menu.py`: cada hitbox agora ocupa a coluna central-direita dos botões, com largura e altura reduzidas e uma posição vertical independente por ação.

A geometria está expressa na área virtual 16×16 usada pela cena e é verificada no workflow. Os valores são uma primeira calibração a partir da referência estática; o ajuste final depende da prévia renderizada em runtime e deve ser conferido em 16:9 e 4:3. Não se declara ainda que o clique esteja validado.

O build #190 (commit `0feb93182cae51b433638430f39b24187350472c`) concluiu com sucesso todas as etapas, incluindo compilação dos scripts, executável Windows x64, instalador e pacote portátil.

## Sistema compartilhado de botões nas telas secundárias

O primeiro passo de unificação visual foi estendido para os fluxos originais de Load Game, Settings, Controls, High Scores, seleção de personagem e saída/continuação. Os botões padrão dessas telas agora são direcionados ao helper `KenzornButtonImage`, mantendo IDs, condições e handlers existentes. Os controles verticais especializados permanecem no renderer nativo.

O workflow verifica a presença do helper nas seis telas secundárias e falha se encontrar chamadas padrão antigas sem o prefixo Kenzorn. Isso unifica a aparência dos botões, mas não representa ainda uma reconstrução completa dos painéis, fundos, tipografia e navegação dessas telas.

O build #190 compilou com sucesso as telas e o pacote Windows x64. A aparência estática foi inspecionada na prévia `KMENU.JPG`; a navegação por mouse/teclado e as transições ainda precisam de teste prático no Windows.

## Correção adicional de navegação por teclado

Na revisão do fluxo de ações, foi identificado que o motor verifica o estado de ativação `250` antes de desenhar os controles. A primeira implementação de Enter/Espaço atribuía `255`, o que não acionaria os handlers originais. O helper foi corrigido para atribuir `250` aos oito IDs originais, e o workflow agora valida explicitamente essa condição. Esta correção é estática; ainda depende de compilação e teste de runtime.


## Calibração final da área clicável pela prévia

A prévia quadrada `KMENU.JPG` foi inspecionada e o fundo usa a faixa vertical 112–400 px como cena 16:9. As oito hitboxes foram recalibradas individualmente para a coluna real dos botões, com origem aproximada x=6,03, largura 4,06 e altura 0,62 na área virtual 16×16. As posições verticais são 4,78; 5,56; 6,33; 7,28; 7,89; 8,67; 9,44; 10,22. A calibração é baseada na imagem renderizada; clique e foco ainda exigem teste em runtime Windows.


## Verificação do pacote Windows x64 — build #190

- Workflow: `https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50413661666` — conclusão `success`.
- Instalador: artefato `SoulFu-Kenzorn-Setup`, executável NSIS gerado e pacote presente.
- Portátil: artefato `SoulFu-Kenzorn-Windows-x64-Portable`; ZIP testado sem erros.
- Executável: `soulfu.exe` identificado como PE32+ x86-64, 2.233.234 bytes.
- Payload: `datafile.sdf`, SDL2 e SDL2_net presentes no pacote portátil.
- Limitação: não foi possível executar o jogo neste ambiente; mouse, teclado, transições e gameplay ainda dependem de teste em Windows real.
