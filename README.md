# SoulFu: Kenzorn

Projeto independente de preservação e aprimoramento do SoulFu original, dirigido por Kenzo Luckmann. SoulFu original criado por Aaron Bishop; base comunitária SoulFu: Back From The Dead.

## Desenvolvimento direto
O motor está em `source/`; scripts e recursos reais do jogo em `datadir/`. Edite esses arquivos diretamente, não crie um novo script de substituição para cada mudança. Os compiladores e empacotadores originais são mantidos em diretórios próprios (`ssc/`, `sdp/`, etc.), com suas licenças. O pipeline de assets está em `tools/`; os testes estão em `qa/`. O Studio continua em sua branch de desenvolvimento.

- Linux (dependências SDL2, SDL2_net, Ogg, Vorbis, JPEG e OpenGL): `make all`.
- Windows x64 via MinGW, após preparar as bibliotecas: `bash packaging/setup_win64_sysroot.sh`, `make -f Makefile.mingw64`.
- A CI cria um checkout de compilação isolado a partir dos arquivos reais, sem clonar o motor para aplicar patches.
- Bytecode `*.RUN`, datafile.sdf e executáveis são gerados, não são fontes.

### Migração da v0.38.5
O manifesto `docs/CONSOLIDATED-V0385-BASELINE.sha256` registra cada arquivo da versão estável já validada. A compilação canônica é submetida aos mesmos testes antes de ser considerada equivalente. O histórico da materialização e dos lotes antigos permanece no Git. A compilação normal não depende deles. Os testes e catálogos estáticos úteis foram reorganizados em `qa/static/`, `qa/fixtures/` e `qa/balance/`; os arquivos de implementação dos lotes foram retirados da árvore ativa. As referências e os arquivos de autoria originais continuam recuperáveis no histórico. Consulte `docs/OBSOLETE-BRANCHES-2026-12-23.json` para recuperar os 145 nomes de branches encerradas; 36 pontas divergentes estão em tags de arquivo, e os demais commits estão em branches preservadas. A validação de equivalência com a v0.38.5 ocorre somente na branch de migração; alterações futuras intencionais são avaliadas pelos testes normais. A nova cidade permanece em sua branch, fora desta consolidação.

Os avisos de autoria e licenças originais permanecem aplicáveis; ver `packaging/license.txt`, `qa/NOTICES.txt` e documentos upstream.
