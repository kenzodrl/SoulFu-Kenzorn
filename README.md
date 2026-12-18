# SoulFu: Kenzorn

Projeto pessoal independente de preservação, correção e aprimoramento do jogo SoulFu.

## Objetivos
- Preservar a identidade visual e a jogabilidade clássica.
- Corrigir problemas identificados no código e nos scripts.
- Recuperar e concluir conteúdos previstos no TODO original, quando tecnicamente viável.
- Preparar uma compilação nativa para Windows 11, distribuída em pacote portátil.

## Relação com o projeto original
Este repositório é independente. O repositório original de SoulFu é tratado apenas como fonte de referência; nenhuma alteração será publicada nele.

## Estado atual
- **Base estável (`main`):** a compilação Windows x64 do Lote 2 foi concluída no workflow #13 e o usuário confirmou que o jogo abre e funciona normalmente no Windows 11.
- **Lote 3 (`lote-3-gameplay-review`):** correções de IA, navegação e desmontagem do Wuff foram integradas. O patch foi aplicado sem conflitos em uma cópia composta dos patches anteriores e os 256 scripts foram compilados com sucesso.
- **Próxima etapa:** executar a compilação Windows x64 manual selecionando a branch `lote-3-gameplay-review`. As novas alterações ainda precisam de testes de runtime em mapas com companheiros e montarias.

## Diretrizes
- Manter cópias de segurança e registrar as alterações.
- Não substituir recursos originais sem preservar os arquivos de origem.
- Validar compilação e integridade antes de declarar uma versão jogável.
- Uso pessoal; verificar licenças e permissões antes de qualquer redistribuição pública.
