# Compilação Windows — SoulFu: Kenzorn

Este repositório guarda a configuração e o histórico do projeto pessoal. A base original do jogo é obtida do repositório público de SoulFu durante a compilação automatizada; não são feitas alterações no repositório original.

## Como funciona
- O GitHub Actions executa a compilação em um ambiente Linux temporário.
- O ambiente instala o compilador MinGW-w64 e prepara as bibliotecas necessárias.
- O executável Windows x64 e os dados do jogo são compilados.
- O processo reúne executável, dados, manual, imagem, ícone e DLLs em um ZIP portátil.
- O pacote é publicado como artefato da execução do GitHub Actions, disponível para download por 30 dias.

## Limitações conhecidas
- O primeiro ciclo serve para validar a cadeia de compilação; não é ainda uma versão final.
- O jogo precisa ser testado em Windows 11 real antes de ser considerado jogável/estável.
- As melhorias locais do projeto ainda precisam ser incorporadas como alterações auditadas sobre a base original.
- O processo atual não publica automaticamente uma versão em Releases.

## Execução
A compilação é acionada automaticamente quando há alterações na branch principal, ou manualmente na aba Actions.
