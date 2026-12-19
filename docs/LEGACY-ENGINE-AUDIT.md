# Auditoria da engine legada — base upstream fixada

Data da auditoria: 18/12/2026
Base inspecionada: `soulfu-dev/soulfu`, commit `ac6840327d61d279305f12a135e84678626677c8`.

## Arquitetura confirmada no código

### Linguagem e ciclo principal
- O runtime é C.
- `source/soulfu.c` inclui os módulos de engine em uma única unidade de compilação: `datafile.c`, `object.c`, `display.c`, `input.c`, `render.c`, `room.c`, `map.c`, `water.c`, `damage.c`, `item.c`, `particle.c`, `charact.c`, `network.c` e `runsrc.c`, entre outros.
- O loop principal é `main_loop()`; ele decide quando desenhar o mundo com base em `play_game_active` e administra frames de jogo/vídeo.
- A engine utiliza SDL2 e OpenGL para janela/contexto e renderização. O arquivo `source/display.c` cria contexto OpenGL com `SDL_GL_CreateContext`.

### Recursos e dados
- O runtime carrega `datafile.sdf`, um arquivo de dados próprio com cabeçalho, índice e entradas tipadas.
- A documentação do upstream lista ferramentas para empacotar/desempacotar o arquivo, converter modelos 3D, converter idiomas, converter música, analisar bytecode e compilar scripts.
- O código de `source/datafile.c` identifica extensões/tipos de arquivo próprios, incluindo TXT, JPG e OGG, e implementa leitura, atualização, exportação e salvamento do arquivo.
- O projeto contém scripts de jogo em arquivos `.SRC`, compilados em bytecode `.RUN` pelo compilador SSC.
- Não presumir que o conteúdo de `datafile.sdf` possa ser simplesmente aberto como uma pasta. É necessário usar as ferramentas SDF oficiais ou um leitor validado.

### Objetos e entidades
- `source/object.c` define os tipos CHARACTER, PARTICLE e WINDOW.
- A engine usa arrays globais de dados de tamanho fixo, incluindo `main_character_data`, `main_particle_data` e `main_window_data`.
- Personagens e janelas usam estruturas de 616 bytes, mas possuem arrays distintos e ownership separado.
- O bug do Lote 5 confirma que escrever no array de personagens ao inicializar uma janela pode corromper estado de personagem. Na implementação Godot, entidades, UI e dados persistentes devem ter tipos/objetos separados; não reproduzir esse modelo de memória.

### Mundo e física
- `source/room.c` implementa o formato e as operações de salas, incluindo geometria, grupos, paredes, texturas e dados de altura.
- `source/charact.c` implementa movimento e colisão de personagens, incluindo colisão entre personagens e portas.
- Isso confirma que o gameplay não é apenas uma coleção de scripts de UI: a engine possui simulação 3D, colisões, navegação e dados próprios de sala.
- Reimplementar esse subsistema exige inventariar escalas, coordenadas, colisões, portas, altura do piso, rampas, buracos, água/lava e transições antes de declarar equivalência.

### Multiplayer — ressalva importante
- Em `source/soulfu.c`, o include de SDL2_net está comentado e existe um conjunto de stubs locais para as funções SDLNet.
- Esses stubs retornam falha, NULL ou valores neutros para inicialização, abertura e envio/recepção de sockets.
- Portanto, a existência da tela/ação Network Game não prova que multiplayer esteja operacional nessa base fixada. A compatibilidade de rede precisa ser investigada e não pode ser prometida como funcional sem um backend real e testes entre dois clientes.

## Impacto na reconstrução Godot

Uma migração completa é viável como projeto independente, mas não é uma tradução mecânica de C para GDScript. A nova engine terá de reconstruir:

1. o carregador/conversor de recursos SDF;
2. o pipeline de modelos, texturas, áudio, mapas e animações;
3. a representação de salas, paredes, pisos, alturas e waypoints;
4. a simulação de personagens, movimento, colisão e montarias;
5. o sistema de combate, itens, dano, IA e progressão;
6. os saves e a importação de progresso antigo;
7. o multiplayer, caso se decida implementá-lo com um protocolo novo;
8. menus, HUD, inventário e todas as telas.

## Estratégia de preservação

- A versão antiga continua sendo referência de comportamento e dados.
- A branch Godot começa no `main` estável do projeto privado; os lotes avançados serão portados por mudanças isoladas após comparar cada patch com a base upstream.
- Não descartar nem converter em massa os arquivos binários sem testes de leitura e validação.
- A primeira entrega é um protótipo de menu. Não representa ainda uma versão jogável nem uma conversão do conteúdo.
- O multiplayer permanece fora do primeiro marco, especialmente porque a base inspecionada contém stubs de SDL2_net.

## Fontes técnicas

- `source/soulfu.c`: composição dos módulos, SDL/OpenGL, stubs de SDL2_net e loop principal.
- `source/display.c`: criação de janela/contexto e renderização.
- `source/datafile.c`: estrutura e operações do arquivo SDF.
- `source/object.c`: tipos de objeto e arrays de dados.
- `source/room.c`: geometria e estrutura de salas.
- `source/charact.c`: movimento e colisões.
- `source/network.c`: estruturas e protocolo de pacotes legados.
- `README.md` upstream: dependências e ferramentas de conversão/compilação.
