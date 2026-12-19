# Plano de reconstrução completa em Godot 4

## Decisão técnica

A nova implementação será feita em Godot 4.x com GDScript. A escolha prioriza interface 2D, iteração visual rápida, exportação Windows e uma arquitetura acessível de manter. O código legado continua preservado como referência funcional e fonte de regras; não será apagado nem substituído.

## Repositório e isolamento

- Repositório: `kenzodrl/SoulFu-Kenzorn`.
- Branch nova: `godot/soulfu-kenzorn-rebuild`.
- Base inicial: branch `main`, commit `a35c78d8ae2038166748d7a4a4b718333abb839f`.
- A branch `main`, as branches de lotes e o upstream comunitário não são alterados.
- A implementação antiga permanece disponível para comparação e recuperação de lógica.

## Auditoria confirmada

### Base antiga e build
- A versão original é escrita em C e usa scripts próprios compilados pelo compilador SSC.
- O pipeline Windows x64 recompila o projeto comunitário `soulfu-dev/soulfu`, fixado em `ac6840327d61d279305f12a135e84678626677c8`.
- Os recursos compilados do jogo são empacotados em `datafile.sdf`.
- O pacote Windows inclui `soulfu.exe`, `datafile.sdf`, SDL2 e SDL2_net.
- O repositório documenta um `main` estável com Lote 2 confirmado em Windows 11; as melhorias posteriores de gameplay estão em branches avançadas e precisam ser portadas seletivamente após revisão.
- Os lotes 3 e 5 têm validação prática incompleta; o lote 4 teve correção de IA confirmada em teste pelo usuário, conforme histórico do projeto.

### Limitações do pipeline visual antigo
- A reconstrução anterior alterava os mesmos scripts de menu em diversas etapas sobrepostas do workflow.
- A prévia anterior era uma imagem estática gerada pelo pipeline, não uma captura do jogo em runtime.
- A arte SVG simplificada não reproduzia a referência aprovada.
- Não havia validação real de mouse, foco, transições e proporções no Windows.
- A compilação bem-sucedida não demonstrava equivalência visual nem funcional.

## Arquitetura alvo

Separar quatro camadas:

1. **Apresentação:** cenas Godot, temas, arte, animações, escala e acessibilidade.
2. **Navegação/estado:** roteador de telas e estado de sessão; nenhuma regra de jogo escondida em callbacks visuais.
3. **Domínio do jogo:** entidades, combate, física, IA, inventário, progressão, mapas e regras.
4. **Persistência e transporte:** formato de save versionado, importador de dados antigos e camada de rede.

Sistemas devem ter interfaces explícitas e testes independentes. A lógica de domínio não deve depender de nós visuais.

## Plano de portabilidade

| Ordem | Sistema | Estratégia |
|---|---|---|
| 1 | Menu e navegação | Recriar fielmente a referência; alvos de interação independentes da arte |
| 2 | Settings e Controls | Portar opções, persistência e mapeamentos |
| 3 | Load/Save | Documentar o formato antigo e criar importador/compatibilidade |
| 4 | Personagens | Portar criação, atributos, animações e estados |
| 5 | Mundo e mapas | Inventariar recursos, colisões, spawn e transições |
| 6 | Movimento e combate | Reimplementar regras com testes comparativos |
| 7 | Inimigos e IA | Portar comportamento e validar casos do Lote 4 |
| 8 | Inventário/progressão | Portar itens, equipamentos, recompensas e persistência |
| 9 | Multiplayer | Analisar protocolo antigo antes de decidir compatibilidade ou substituição |
| 10 | Empacotamento | Build Windows x64, testes de inicialização e pacote portátil |

## Critérios de aceite por marco

- Projeto abre sem erros no Godot 4.
- Cena e scripts passam pelo parser/validador headless.
- A referência visual é comparada com screenshot real da cena, não com mockup externo.
- Interações são testadas por automação sempre que possível.
- Cada sistema portado tem testes funcionais e regressão contra a versão antiga.
- Builds Windows só são declarados prontos após geração e inspeção do artefato.
- Teste em runtime Windows é identificado separadamente de compilação.

## Primeiro protótipo

O primeiro protótipo contém uma cena principal 1672×941, alvos de interação calibrados pela referência enviada e feedback visual de hover/pressed/foco. Os handlers de jogo ainda não estão conectados. A arte final será colocada em `godot/assets/reference/menu-main.png`; até lá, o fundo é provisório.
