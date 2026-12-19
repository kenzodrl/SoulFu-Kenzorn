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
Este repositório foi criado e está privado. A preparação da base de código e da compilação automatizada ainda está em andamento. Nenhum executável Windows foi validado até o momento.

## Diretrizes
- Manter cópias de segurança e registrar as alterações.
- Não substituir recursos originais sem preservar os arquivos de origem.
- Validar compilação e integridade antes de declarar uma versão jogável.
- Uso pessoal; verificar licenças e permissões antes de qualquer redistribuição pública.
- Preservar o motor, os sistemas e os recursos originais sempre que funcionarem; corrigir somente os componentes problemáticos.
- Não portar ou reimplementar sistemas existentes antes de comprovar que a extensão localizada no código nativo é inviável.
- Toda melhoria deve incluir verificação de regressão das funções não relacionadas.

## Diretriz para a interface de criação de personagem
O preview deve reutilizar a montagem e o renderizador 3D nativos do SoulFu. A tela original `WSPAWN.SRC` já chama `CPLAYER.ModelSetup()` e desenha o esqueleto, as partes e as animações com `Window3DModel()`. Não substituir esse fluxo por um parser parcial de DDD. Ver [investigação técnica do preview](docs/CHARACTER-PREVIEW-RESEARCH.md).
