# SoulFu: Kenzorn

Projeto pessoal independente de preservação, correção e aprimoramento do jogo SoulFu.

## Objetivos
- Preservar a identidade visual e a jogabilidade clássica.
- Corrigir problemas identificados no código e nos scripts.
- Recuperar e concluir conteúdos previstos no TODO original, quando tecnicamente viável.
- Preparar uma compilação Windows x64 distribuída por instalador por usuário.

## Relação com o projeto original
Este repositório é independente. O repositório original de SoulFu é tratado apenas como fonte de referência; nenhuma alteração será publicada nele.

## Estado atual

- **Base estável (`main`):** `a35c78d8ae2038166748d7a4a4b718333abb839f`. O Lote 2 foi compilado e o usuário confirmou que o jogo abre e funciona normalmente no Windows 11.
- **Lotes 3, 4 e 5:** os patches estão presentes na linha de desenvolvimento avançada. O Lote 4 teve a correção de IA confirmada pelo usuário em teste prático. O Lote 5 foi aplicado e compilado no build #158; sua validação de gameplay em runtime continua pendente.
- **Menu principal:** arte Kenzorn gerada e prévia inspecionada; hitboxes alinhadas individualmente à coluna de botões e navegação por teclado implementada. A validação de clique/foco em runtime Windows ainda está pendente.
- **Reconstrução da interface:** em andamento na branch `rebuild/kenzorn-ui-from-zero`. Os botões padrão de Load Game, Settings, High Scores, seleção de personagem e saída usam o renderer Kenzorn compartilhado. As ações originais de jogo e carregamento foram preservadas no código; validação de runtime Windows continua pendente.
- **Build recente comprovado:** workflow Windows 64-bit build #190, commit `0feb93182cae51b433638430f39b24187350472c`; compilação dos scripts, executável x64, pacote portátil e instalador concluídos. A calibração final das hitboxes foi compilada com sucesso no build #190. O executável foi verificado como PE32+ x86-64 e o ZIP portátil passou no teste de integridade.

## Diretrizes
- Manter cópias de segurança e registrar as alterações.
- Não substituir recursos originais sem preservar os arquivos de origem.
- Validar aplicação dos patches, compilação dos scripts e integridade do pacote antes de declarar uma versão pronta para testes.
- Não declarar comportamento de gameplay como validado apenas com base na compilação.
- Não modificar a branch `main` durante a reconstrução.
- Não modificar o upstream comunitário.
- Uso pessoal; verificar licenças e permissões antes de qualquer redistribuição pública.

## Base de código

A compilação usa o projeto comunitário [SoulFu: Back From The Dead](https://github.com/soulfu-dev/soulfu), fixado no commit `ac6840327d61d279305f12a135e84678626677c8`. Essa base preserva melhorias comunitárias, incluindo o sistema de salvamento e correções de perda de progresso.

## Reconstrução da interface

A especificação, o diagnóstico do pipeline e os critérios de aceite estão em [docs/REBUILD-AUDIT-2026-12-18.md](docs/REBUILD-AUDIT-2026-12-18.md). A referência visual oficial é a imagem de quatro telas aprovada na conversa, cujo painel inferior direito define a composição do menu principal.

A arquitetura nova deverá separar apresentação, estados, navegação e handlers originais. A arte estática aprovada poderá ser preservada como composição deliberada, mas os controles deverão manter estados e feedback visual independentes. As telas secundárias deverão manter os formatos e side effects originais de gameplay e save/load.

O workflow da branch de reconstrução também prepara um pacote portátil Windows x64 e valida os oito handlers e a navegação por teclado. Esses artefatos só serão considerados disponíveis depois de uma execução de CI bem-sucedida.
