# SoulFu: Kenzorn

Projeto pessoal independente de preservação, correção e aprimoramento do jogo SoulFu.

## Objetivos
- Preservar a identidade visual e a jogabilidade clássica.
- Corrigir problemas identificados no código e nos scripts.
- Recuperar e concluir conteúdos previstos no TODO original, quando tecnicamente viável.
- Preparar uma compilação nativa para Windows 11, distribuída por instalador Windows por usuário.

## Relação com o projeto original
Este repositório é independente. O repositório original de SoulFu é tratado apenas como fonte de referência; nenhuma alteração será publicada nele.

## Estado atual
- **Base estável (`main`):** a compilação Windows x64 do Lote 2 foi concluída no workflow #13 e o usuário confirmou que o jogo abre e funciona normalmente no Windows 11.
- **Lote 3 (`lote-3-gameplay-review`):** correções de IA, navegação por waypoints e desmontagem do Wuff foram integradas. A compilação Windows x64 concluiu com sucesso no workflow #14; gameplay ainda aguarda validação do usuário.
- **Lote 4 (`lote-4-ai-combat-review`):** correção da transição de estado do Apprentice sem escudo. Build #25 concluída com sucesso e usuário confirmou funcionamento correto nos testes práticos.
- **Lote 5 (`lote-5-stability-audit`):** auditoria de estabilidade identificou uma inicialização de memória de janelas que escrevia por engano no array de personagens. Correção isolada preparada; aguardando compilação Windows x64.

## Diretrizes
- Manter cópias de segurança e registrar as alterações.
- Não substituir recursos originais sem preservar os arquivos de origem.
- Validar aplicação dos patches, compilação dos scripts e integridade do pacote antes de declarar uma versão pronta para testes.
- Não declarar comportamento de gameplay como validado apenas com base na compilação.
- Uso pessoal; verificar licenças e permissões antes de qualquer redistribuição pública.


## Base de código do Lote 4
A compilação do Lote 4 utiliza o projeto comunitário [SoulFu: Back From The Dead](https://github.com/soulfu-dev/soulfu), fixado no commit `ac6840327d61d279305f12a135e84678626677c8`. Essa base preserva as melhorias comunitárias, incluindo o sistema de salvamento e correções de perda de progresso documentadas no projeto upstream.


<!-- Lote 5 patch-context correction: rebuild trigger. -->


## Interface build pipeline
The pixel-art menu renderer uses Pillow constants available in the Ubuntu 22.04 runner image, preserving compatibility with the system-provided Pillow release. The menu scene is processed at a low native pixel resolution and enlarged with nearest-neighbor sampling.


## Kenzorn UI prototype
- Branch isolada: `feature/kenzorn-ui-system-rewrite`.
- Protótipo inicial: renderizador compartilhado de botões para menu principal e navegador de saves, mantendo os handlers e o fluxo original de carregamento.
- Empacotamento previsto: instalador Windows por usuário, com atalhos e desinstalação que preserva arquivos de dados não pertencentes ao pacote.
- O menu utiliza uma composição única de arte medieval aprovada, com botões desenhados na própria cena e oito hitboxes invisíveis que preservam as ações originais.
- O workflow publica uma prévia `KMENU.JPG` para inspeção visual antes da aceitação do instalador.
- A compilação automatizada valida a substituição do renderizador; a validação visual e de entrada ainda depende de executar o jogo em uma sessão gráfica do Windows.
