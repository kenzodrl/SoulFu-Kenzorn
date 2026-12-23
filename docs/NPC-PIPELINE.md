# Bancada de NPCs, diálogos e objetos (Lote 61)

Extensão dos pipelines de [assets](ASSET-PIPELINE.md) (Lote 52) e de [mapas](MAP-PIPELINE.md) (Lote 58). Um personagem é descrito em uma **ficha** (`.json`). A ferramenta confere a ficha, escreve o script `.SRC`, compila com o compilador do jogo, coloca o personagem na sala, fotografa e testa no motor real, e empacota tudo em um patch que pode ser desfeito.

**Começando agora? Leia o [guia rápido](GUIA-NPC.md).** Esta página é a referência completa.

O motor não muda. Nenhum personagem, missão ou recompensa foi colocado no jogo neste lote: os cinco exemplos existem só em árvores de teste.

![Os exemplos, desenhados pelo motor](npc-pipeline/personagens.jpg)

*Guarda, ferreiro, moradora, segundo visual da mesma ficha, personagem de missão e objeto interativo.*

## Comandos

Em `tools/asset-pipeline/`. `JOGO` é um `datafile.sdf` ou uma pasta `datadir`. O original nunca é escrito.

```bash
bash setup.sh blender engine             # Ubuntu/Debian 24.04
python3 native/build.py /tmp/jogo        # jogo de teste, com compilador e prévia
bash examples/npc_demo.sh /tmp/jogo /tmp/npc   # o caminho inteiro, testado no CI
```

| Comando | O que faz |
| --- | --- |
| `npc new TIPO ficha.json` | cria uma ficha pequena que já funciona |
| `npc types` | lista tipos, classes, cores, ações, poses e permissões |
| `npc faces CLASSE --source JOGO --out PASTA` | fotografa os 16 rostos da classe |
| `npc check FICHAS --source JOGO` | confere tudo e não grava nada |
| `npc build FICHAS --stage TESTE --out PASTA` | escreve e compila os scripts, com um manifesto de cada um |
| `npc place FICHAS --stage TESTE` | coloca nas salas da ficha, sempre no fim da lista |
| `npc preview FICHA --stage TESTE --out PASTA` | fotos do motor: quatro lados, animações e a rotina na sala. `--blender` faz também o `.blend` |
| `npc play FICHA --stage TESTE --out PASTA` | uma partida real: chega perto, conversa, escolhe a primeira resposta |
| `npc compile --stage TESTE` | compila de novo os scripts trocados, por exemplo depois de um patch |
| `npc edit PASTA --stage TESTE` | abre a bancada visual no navegador, só neste computador |
| `patch make / check / apply / revert` | o mesmo patch do Lote 58, agora também com os scripts da ferramenta |

- `build` recusa um id que já está na árvore de teste; `--replace` troca pela versão nova.
- Tudo aceita `--allow PALAVRA` para as permissões (abaixo).
- `new`, `check`, `build`, `place`, `edit` e `patch` rodam só com Python, também no Windows. Compilar pede o `ssc` do jogo. Fotos e partidas pedem Linux.

### A bancada visual

```bash
python3 sfassets.py npc edit fichas --stage teste
```

![A bancada](npc-pipeline/bancada.jpg)

Os campos comuns ficam à esquerda, a ficha completa no meio e o mapa da sala à direita: clique no mapa para escolher o posto. **Montar e ver no jogo** mostra o personagem no motor. A página só atende este computador, com uma chave no endereço, e só escreve na pasta das fichas e na árvore de teste.

## A ficha

```json
{
 "schema": "sfpipe-npc", "version": 1,
 "id": "CNSMITH", "name": "Blacksmith", "type": "worker",
 "look": {"class": "dwarf", "face": 3, "hair": "red", "right": "HAMMER"},
 "routine": {"work": "hammer", "times": 4, "pause": 3},
 "talk": "Mind the sparks!",
 "place": {"room": "TOWN000", "at": [-14, 14], "facing": "south"}
}
```

Um campo desconhecido é erro, não é ignorado. Todos os erros aparecem de uma vez.

| Campo | O que é |
| --- | --- |
| `id` | nome do script: `C` e mais 2 a 7 letras maiúsculas ou números |
| `name` | nome mostrado, até 24 letras |
| `type` | `resident`, `guard`, `worker`, `merchant`, `animal`, `quest`, `object` |
| `note` | anotação para pessoas; não vai para o jogo |
| `look`, `looks` | aparência e até 7 variações, que mudam só o que for escrito nelas |
| `body` | time, corpo e o que ele pode fazer |
| `routine` | o que ele faz sozinho |
| `talk`, `flags`, `other_flags` | conversa e o que é lembrado |
| `place` | sala, posição `[x, y]` em pés, direção (`north`, `east`, `south`, `west` ou graus) e `look`; pode ser uma lista |

### Aparência

| Forma | Campos |
| --- | --- |
| Pessoa: `"class"` | `soldier wizard healer gnome elf mystic dwarf hubbin` (os três baixos são `gnome`, `dwarf`, `hubbin`); `face` 0 a 15; `hair`, `body_colour`, `limb_colour` por nome ou número; `helmet` (`HELM_1`…), `armour` (`BODY_1`…), `legs` (`LEGS_1`…); `right`, `left` com o nome de um item |
| Bicho: `"animal"` | nome do script nativo (`CWUFF`), `subtype` e `colours` de 0 a 255 |
| Coisa: `"model"` | nome do `.DDD`, `textures` de 1 a 4, `colour` como `"#ff8800"` |

`parts` troca uma peça por outro modelo: `{"parts": {"head": {"model": "...", "textures": ["..."]}}}`. É por aí que entra um avental ou chapéu novo, importado antes pelo pipeline do Lote 52. Os itens na mão são só visuais: ninguém os recebe.

Druida não é aceito: guarda a forma animal nos mesmos bytes que a rotina usa para o posto. O motor não tem escala por personagem; a altura vem do modelo alto ou do baixo.

### Corpo

| Campo | Padrão | Observação |
| --- | --- | --- |
| `team` | `neutral` | `good` e `monster` só para quem luta |
| `blocks` | `false` | se `true`, os jogadores esbarram nele |
| `takes_damage` | `false` | pede `blocks`: o motor só acerta quem está na lista de colisão |
| `fights` | `false` | usa a inteligência de combate nativa |
| `follows` | `false` | anda atrás de quem chega perto. Não vira companheiro |
| `hits`, `strength`, `dexterity`, `intelligence` | 30, 15, 15, 10 | só contam para quem luta ou leva dano |
| `xp` | 0 | só para `monster` |
| `height`, `radius` | do modelo | tamanho para colisão, não é escala |

Sem escrever nada, o personagem é neutro, sem dono, não pode ser recrutado, não apanha, não bloqueia e não dá XP nem itens.

### Rotina

Formas curtas: `"stand"`, `{"patrol": [[6, 0], [0, 0]], "pause": 3}`, `{"work": "hammer", "times": 4, "pause": 3}`, `{"rest": "sit", "seconds": 60}`.

Ou uma lista de até 24 passos, repetida para sempre:

| Passo | O que faz |
| --- | --- |
| `{"walk": [frente, direita]}` | anda até um ponto, em pés **a partir do posto e da direção**; `{"room": [x, y]}` usa a posição da sala. Até 40 pés |
| `{"turn": graus}` | vira; 0 é a direção do posto |
| `{"wait": segundos}` | espera |
| `{"do": "hammer", "times": 4}` | `hammer chop stab punch blow-kiss pray throw work-bench cast look-around` ou uma ação nativa |
| `{"pose": "sit", "seconds": 30}` | `sit lie guard swim` ou uma ação nativa |
| `{"mark": "!"}` | sinal sobre a cabeça: `!`, `help` ou uma textura |

Uma ação que o modelo não tem é recusada com `E_ANIM`. O ponto é relativo porque as salas geradas são giradas pela campanha. Quem está conversando para e olha para o jogador.

![Patrulha e trabalho, filmados no motor](npc-pipeline/rotinas.jpg)

### Conversa

`"talk": "Uma frase."` ou páginas com escolhas:

```json
"flags": {"accepted": 0, "delivered": 1},
"talk": {
 "open": "ask", "range": 5,
 "start": [{"if": {"flag": "delivered"}, "go": "thanks"}, {"go": "ask"}],
 "pages": {
  "ask": {"text": "Would you bring me a fish?", "choices": [
    {"text": "Here it is", "if": {"has": "FISH"}, "take": "FISH",
     "set": "delivered", "give": "HEAL", "go": "thanks"},
    {"text": "Not now"}]},
  "thanks": {"text": "Best fish I ever ate."}}}
```

- `open`: `ask` mostra *Talk* e espera o botão; `near` começa quando alguém chega perto.
- `start`: a primeira regra que vale escolhe a página. A última não pode ter `if`.
- `if`: `flag`, `no_flag`, `has`, `lacks` (com `count`). Todas têm de valer. Escolha que não vale não aparece.
- Uma escolha faz `take`, `give`, `set` e `clear` de uma vez, ou nada. `else` é a página para quando não deu, como bolsa cheia.
- Texto longo é dividido em páginas. Só letras do inglês, até 4 escolhas de até 28 letras.
- Botões: **RB** ou **PageDown** abre, direcional escolhe, **A** ou **Enter** confirma, **B** ou **Backspace** sai.

![Missão: aviso, entrega, recompensa e volta sem segunda recompensa](npc-pipeline/missao.jpg)

### O que é lembrado

Cada nome de `flags` é um estado ligado ou desligado, **da sala e do grupo inteiro**, não de cada jogador: se um aceita a missão, ela vale para todos. Fica no salvamento da campanha. São até 8 por sala. `other_flags` lê ou liga um estado de outro personagem da mesma sala, para um guarda que manda falar com o ferreiro, por exemplo.

Iniciar, concluir, cancelar e recompensar uma missão são escolhas com `set`, `clear`, `take` e `give`. O exemplo é `examples/npc/fisher.json`.

## Permissões

Sem permissão, a ferramenta recusa (`E_PERMIT`) e diz o que escrever.

| `--allow` | Quando é pedido |
| --- | --- |
| `combat` | luta do lado dos jogadores |
| `enemy` | luta do lado dos monstros |
| `follow` | anda atrás do jogador |
| `damage` | pode ser ferido |
| `block` | os jogadores esbarram nele |
| `xp` | dá experiência |
| `items` | recebe ou entrega itens |
| `repeat-reward` | entrega itens sem um estado que impeça repetir |

O script gerado traz no cabeçalho as permissões que usa. O patch as lê dos scripts, e `patch apply` pede de novo, junto com `objects` por mudar a sala. Um script editado à mão depois de gerado é recusado: mude a ficha.

## O que é recusado

| Código | Exemplos |
| --- | --- |
| `E_NPC` | campo desconhecido, número fora do limite, letra que a fonte não tem, inimigo que conversa, neutro que luta |
| `E_MISSING` | modelo, textura, item, página ou estado que não existe |
| `E_NAME`, `E_COLLISION` | id inválido, repetido, reservado ou de um script do jogo; outro personagem no mesmo lugar |
| `E_ANIM` | ação que o modelo não tem |
| `E_PERMIT` | efeito no jogo sem `--allow` |
| `E_PLACE` | sem piso, dentro de parede ou degrau, na água, a menos de 4 pés de uma porta, caminho cortado, `blocks` que fecha a passagem |
| `E_LIMIT` | mais de 64 personagens e estados na sala: o jogo só lembra dos 64 primeiros |
| `E_SCRIPT` | script que não veio da ferramenta, foi alterado, ou que o compilador recusou |

Avisos, sem recusar: passa por dentro de outro personagem, fica ao lado do balcão de uma loja, nenhuma porta leva ali a pé.

## Como fica no jogo

| Arquivo | O que é |
| --- | --- |
| `CNxxxx.SRC` | um por ficha, legível: aparência, rotina, conversa. A mesma ficha dá sempre o mesmo arquivo |
| `KZNPC.SRC` | partes comuns: posto, andar, olhar, estados |
| `KZTALK.SRC` | a janela da conversa, uma por jogador |
| `KZFLAG.SRC` | um personagem invisível para cada estado de `flags` |
| `CNxxxx.npc.json` | manifesto, fora do jogo: regras, permissões, dependências e hashes |

O caminho para o jogo é a ficha → `.SRC` → compilador `ssc` do próprio jogo → `.RUN`. O patch leva os `.SRC`; cada build compila os seus. O `ssc` grava endereços de memória dentro do `.RUN`, então dois `.RUN` do mesmo script nunca são iguais, nem os do jogo. Por isso a comparação é feita pelo `.SRC`.

Um patch vale para **uma versão exata da sala**, pelo hash. Se `TOWN000` mudar, por exemplo com o Lote 60, faça `npc build` e `npc place` sobre a sala nova e gere outro patch. As fichas são a fonte; o patch é o resultado.

## Auditoria do motor

O que existe, e por isso não foi reescrito:

| Assunto | Como funciona |
| --- | --- |
| Scripts | `.SRC` compilado para `.RUN` pelo `ssc`. Funções chamadas pelo motor: `Spawn`, `Refresh` (relógio `timer`), `AIScript` (`aitimer`), `Event`, `ModelSetup`, `GetName`, `ButtonEvent`, `Unpressed`, `FrameEvent`, `DefenseRating`; nos itens, `Setup`, `DirectUsage`, `EnchantUsage`. O jogo anda 62,5 passos por segundo |
| Limites do compilador | 64 palavras por linha, textos de até 126 letras, 32 variáveis inteiras e 32 reais, 16 argumentos, sem `else if`. Variável local não começa em zero |
| Script com falta | se um `"FILE:..."` não existe, o motor descarta o script inteiro. Por isso todas as referências são conferidas antes |
| Personagem | 648 bytes, no máximo 128 na sala; 4.096 partículas, 16 janelas, 4 jogadores locais. Posições em `DEFINE.TXT`: vida 80 e 82, dono 76, time 78, `aistate` 192, `aimode` 193, classe 204, XP 210, visual 240 a 248, número na sala 249, peças a partir de 256 |
| Bytes da ferramenta | 218 a 223: posto (4), direção (1), visual (1). Livres em personagens que não são druidas |
| Times | 0 neutro, 1 monstro, 2 bom, 3 mau. `owner` 65535 é "sem dono"; o recrutamento nativo usa `owner` |
| Dano | quem não está na lista de colisão não é atingido nem visto pela inteligência de combate. Um neutro nunca cai abaixo de metade da vida |
| Conversa | o item *Talk* (`ITALK`) já existia, para reunir os companheiros do próprio jogador. Não havia janela de conversa com escolhas: é a única peça nova (`KZTALK`), feita com janelas nativas |
| Lojas | são partículas `PSHOP`, separadas da figura do vendedor. A ferramenta não cria lojas |
| Itens | número de até 16 bits (Lote 46). A bolsa guarda número e variação; a ferramenta entrega só itens que são uma coisa em um lugar |
| Colocação | objeto do `.SRF`: chance e subtipo em um byte. Subtipos 8 a 15 levam o visual ou o número do estado. A campanha gira as salas, então o posto é lido no primeiro passo |
| Persistência | o mapa guarda 64 marcas por sala, "este personagem se foi", pela ordem da lista. A ferramenta só acrescenta no fim e usa essa marca para os estados |
| Rotas | o `.SRF` tem pontos de rota para monstros. As rotinas andam em linha reta, conferida antes no mapa de altura |

Referência de arquivos: `source/dcodesrc.c`, `runsrc.c`, `charact.c`, `object.c`, `damage.c`, `particle.c`, `item.c`, `room.c`, `map.c`; scripts `CPLAYER`, `ITALK`, `PSHOP`, `CDOOR`, `STANDARD`, `MODEL`.

## Limitações

- **Salvamentos antigos**: em uma sala já visitada, um personagem novo não aparece no salvamento feito antes, nem os estados dele. Nada se perde, e em campanha nova ele aparece. **Isso vale para qualquer morador acrescentado, também os do Lote 60.**
- **Não retire um script depois de publicado**: um salvamento feito na sala dele é recusado pelo jogo se o script sumir. Pelo mesmo motivo, não troque o id.
- **Não mude a ordem** dos personagens e estados já publicados em uma sala. A ferramenta só acrescenta.
- **Estados são da sala e do grupo.** Contadores, missões entre salas e registro por jogador pedem mudança no motor.
- **Itens**: só o que cabe em um lugar da bolsa. Munição, habilidades e moedas não.
- **Rotas**: linha reta, sem desvio. Se algo atrapalha, ele desiste e passa ao próximo passo.
- **Quem luta** usa a inteligência nativa e não tem rotina.
- **Não há voz, tradução nem retrato.** O jogo continua em inglês.
- **Segundo jogador no mesmo teclado**: abre a conversa com o item *Talk* e usa as próprias teclas de direção (direita confirma, esquerda sai), porque Enter e Backspace são do primeiro. Elfo, Sacerdote e Druida começam sem o *Talk* na segunda habilidade e precisam equipá-lo. O jogo não dá teclas a ele; é preciso escolhê-las na janela de controles, como já era.
- **Blender** mostra o personagem sem contorno preto. Julgue pelas fotos do motor.
- **A ferramenta não diz se a conversa é boa**, nem se o lugar combina. Olhe as fotos.

## Resultados dos testes

| Verificação | Resultado |
| --- | --- |
| Guarda | patrulha dois pontos em partida real; 9 golpes de 40 não o tiram do lugar, e XP, itens e companheiros não mudam |
| Ferreiro | trabalha sem sair do posto |
| Missão | aceita, desiste, aceita de novo, entrega; um peixe dá uma recompensa. Voltar à sala ou carregar o jogo não paga outra vez |
| Dois jogadores entregando no mesmo instante | uma recompensa, e só um peixe sai |
| Dois e quatro jogadores conversando | cada um na sua página e escolha; fechar uma não fecha a outra |
| Teclado com controle, e dois jogadores no mesmo teclado | conversas separadas |
| Bolsa cheia | nada é tirado nem dado |
| Bicho, seguidor, neutro ferido, luta entre lados | como na ficha; só o inimigo dá XP, e só com permissão |
| Salvamento de antes do patch | carrega; os novos não aparecem na sala já visitada |
| Patch | aplica e desfaz com os hashes originais, em árvore de teste e em `datadir` |
| Cidade do Lote 60 (`c475dc6`) | os cinco exemplos são aceitos junto com os oito moradores, só em cópia, e o patch se desfaz por inteiro |
| Lotes 52 e 58 | todos os testes e demonstrações continuam passando; o patch piloto da cidade sai igual, byte a byte |

![Dois e quatro jogadores, teclado com controle, e bichos](npc-pipeline/jogadores.jpg)

![Conversa por aproximação e objeto](npc-pipeline/conversas.jpg)

Testes: `tests/test_npcs.py` (30, sem o jogo, também no Windows) e `tests/test_npc_game.py` (14, no motor real, cada um com perfil próprio e vazio). A demonstração do Lote 52 anda por tempo e pode falhar em uma máquina muito ocupada; rode sozinha.

## Integração

- Base: `lote-58-map-asset-pipeline` em `d997977`, porque usa o leitor de salas e o patch daquele lote. Integre o PR 16 antes.
- Fora de `tools/asset-pipeline/`, `docs/` e `asset-pipeline.yml`, nada mudou: nem motor, nem scripts, nem salas, nem o build do Windows.
- As palavras novas do piloto automático (`native/npc_play.h`) entram só na cópia privada do jogo de teste; `qa/nav.h` não muda.
