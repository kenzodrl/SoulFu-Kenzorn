# SoulFu: Kenzorn

Projeto pessoal independente de preservação, correção e aprimoramento do jogo SoulFu.

## Objetivos
- Preservar a identidade visual e a jogabilidade clássica.
- Corrigir problemas identificados no código e nos scripts.
- Recuperar e concluir conteúdos previstos no TODO original, quando tecnicamente viável.
- Preparar uma compilação nativa para Windows 11, distribuída em pacote portátil.

## Créditos
- **Direção de SoulFu: Kenzorn:** Kenzo Luckmann.
- **Criação do SoulFu original:** Aaron Bishop.
- **Base comunitária:** colaboradores de SoulFu: Back From The Dead.

## Relação com o projeto original
Este repositório é independente. O repositório original de SoulFu é tratado apenas como fonte de referência; nenhuma alteração será publicada nele.

## Estado atual
- **Base de desenvolvimento: `main`**, SoulFu: Kenzorn v0.36.1.
- Consolidação dos lotes já desenvolvidos, incluindo Priest, Elf, Druid (nona classe), quatro armas de força à distância e expansão dos IDs de itens (0–4095).
- A expansão foi aprovada na [regressão Windows](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/51084783517) e nos testes in-game de Kenzo. Consulte [estado de desenvolvimento](docs/DEVELOPMENT-STATE.md) e [documentação de IDs](docs/ITEM-ID-EXPANSION.md).
- Ainda não é uma declaração de lançamento 1.0. O recurso de transportar personagens individuais entre campanhas solo e cooperativas permanece adiado.

## Diretrizes
- Manter cópias de segurança e registrar as alterações.
- Não substituir recursos originais sem preservar os arquivos de origem.
- Validar aplicação dos patches, compilação dos scripts e integridade do pacote antes de declarar uma versão pronta para testes.
- Não declarar comportamento de gameplay como validado apenas com base na compilação.
- Preservar o motor, os sistemas e os recursos originais sempre que funcionarem; corrigir somente os componentes problemáticos.
- Não portar ou reimplementar sistemas existentes antes de comprovar que a extensão localizada no código nativo é inviável.
- Toda melhoria deve incluir verificação de regressão das funções não relacionadas.
- Novos lotes partem de `main` em branches dedicadas, com PR e testes antes do merge.
- Uso pessoal; verificar licenças e permissões antes de qualquer redistribuição pública.


## Base de código do Lote 4
A compilação do Lote 4 utiliza o projeto comunitário [SoulFu: Back From The Dead](https://github.com/soulfu-dev/soulfu), fixado no commit `ac6840327d61d279305f12a135e84678626677c8`. Essa base preserva as melhorias comunitárias, incluindo o sistema de salvamento e correções de perda de progresso documentadas no projeto upstream.


## Diretriz para a interface de criação de personagem
O preview deve reutilizar a montagem e o renderizador 3D nativos do SoulFu. A tela original `WSPAWN.SRC` já chama `CPLAYER.ModelSetup()` e desenha o esqueleto, as partes e as animações com `Window3DModel()`. Não substituir esse fluxo por um parser parcial de DDD. Ver [investigação técnica do preview](docs/CHARACTER-PREVIEW-RESEARCH.md).

## Licença e créditos
SoulFu foi criado por Aaron Bishop (c) 2007. O motor e as modificações do Kenzorn usam a GNU GPL versão 3 ou posterior, com preservação obrigatória dos créditos, incluindo o do autor original. Ver [CREDITS.txt](CREDITS.txt) e [LICENSE.txt](LICENSE.txt).
