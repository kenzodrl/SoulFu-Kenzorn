# Efeitos visuais, partículas e magias (Lote 62)

Módulo do [Kenzorn Studio](KENZORN-STUDIO.md). Um efeito é descrito em uma **ficha** (`.json`). A ferramenta confere a ficha, desenha as texturas, escreve o script `.SRC`, compila com o `ssc` do jogo, filma no motor e **prova que o efeito só mostra**: não muda vida, dano, estados, sorteios nem outras partículas.

O motor não muda. Os oito exemplos são experimentos em árvores de teste. Nenhum efeito do Priest ou do Druida foi trocado.

![Aura, cura, impacto, transformação, folhas e projétil](studio/efeitos.jpg)

## Comandos

Em `tools/asset-pipeline/`. `JOGO` é um `datafile.sdf` de build de teste; `TESTE` é uma árvore feita com `stage new`.

| Comando | O que faz |
| --- | --- |
| `effect fields` | lista campos, vínculos, movimentos, ossos e limites |
| `effect audit --source JOGO` | todos os scripts de partículas que o jogo já tem |
| `effect check FICHAS --source JOGO` | confere e não grava nada |
| `effect preview FICHA --source JOGO --out PASTA` | prova, GIF, folha de imagens e página quadro a quadro |
| `effect prove FICHAS --source JOGO` | só a prova, sem filmar |
| `effect build FICHAS --stage TESTE --out PASTA` | texturas, `.SRC`, `.RUN` e manifesto |
| `effect place FICHA --stage TESTE --room SALA --at X,Y` | coloca na sala um efeito com `room_script` |
| `patch make / check / apply / revert` | o mesmo patch dos outros módulos |

A prévia abre em qualquer navegador (`KXWARD.html`): pausa, avanço e volta por quadro, repetição, velocidade, quatro fundos (grama, pedra, claro, escuro) e três distâncias (18, 35 e 60 pés). A câmera normal do jogo fica a 35. As imagens são do motor, não uma simulação.

## A ficha

```json
{
 "schema": "sfpipe-effect", "version": 1,
 "id": "KXMEND", "name": "Mend, a slow healing",
 "anchor": "character", "seconds": 4,
 "textures": {"=KXCROS.PCX": {"draw": "cross", "size": 32, "colour": "#3fd46a"}},
 "layers": [
  {"name": "crosses", "on": "active", "every": 0.2, "until": 3.8,
   "images": "=KXCROS", "seconds": 1.1, "size": [[0, 0.2], [0.15, 1.15], [1, 0]],
   "from": {"spread": "random", "radius": [0.9, 1.9]},
   "move": {"with": "anchor", "up": 3.2}}
 ]
}
```

Medidas em pés, segundos e graus. Um campo desconhecido é erro. Um campo que não teria efeito também é erro.

| Campo do efeito | O que é |
| --- | --- |
| `id` | nome do script, 3 a 8 letras maiúsculas ou números. Use `KX...` em experimentos |
| `anchor` | `character` segue um personagem; `place` fica no lugar; `projectile` segue um projétil |
| `seconds` | duração; `0` é sem fim, até alguém chamar `Stop` |
| `fit_body` | aumenta e diminui com o tamanho do personagem |
| `again` | já existe um no mesmo personagem: `restart`, `ignore` ou `stack` |
| `while` | `alive`, `present`, ou um estado que é **lido**: `{"state": "pstimer", "above": 0}`. O efeito some quando o estado acaba |
| `textures` | texturas novas: `draw` (desenhadas pela ferramenta) ou `file` (PNG) |
| `layers` | 1 a 16 camadas |
| `sounds` | até 4 sons do jogo, em `start`, `end` ou `impact` |
| `variants` | outras versões: `recolour` troca cores, `layers` troca números. As texturas são as mesmas |
| `room_script` | nome `P...` para uma sala poder colocar o efeito |
| `preview` | quem aparece na prévia. Não vai para o jogo |

| Campo da camada | O que é |
| --- | --- |
| `on` | quando: `start`, `active`, `end`, `impact` |
| `at`, `every`, `until` | atraso, intervalo entre emissões e até quando |
| `count` | partículas por emissão |
| `images`, `frame_seconds` | um quadro ou até 16, e o tempo de cada um |
| `look` | `sprite` (virada para a câmera), `flat` (deitada no chão), `line` (traço no sentido do movimento) |
| `glow` | luz somada em vez de cor normal |
| `seconds`, `size`, `alpha`, `colour` | duração, tamanho, opacidade 0 a 255 e cor. Os três últimos aceitam curva: `[[0, 1], [0.5, 3], [1, 0]]`, com 0 no nascimento e 1 no fim |
| `aspect`, `angle`, `spin` | proporção, ângulo (`"random"` varia) e giro por segundo |
| `from` | onde nasce: `spread` (`point`, `ring`, `random`), `radius`, `height` (parte da altura do corpo), `offset` `[direita, frente, cima]` |
| `move.with` | `world` voa sozinha; `anchor` anda junto; `orbit` gira em volta; `bone` fica presa a um osso |
| `move` | `out`, `up`, `vary`, `gravity`, `drag`; em `orbit`: `turn`, `reach`; em `bone`: `bone`, `along`, `side`, `front` |

`bone` aceita `body`, `left_weapon`, `right_weapon` ou o número de um osso.

Desenhos prontos: `ring glow star puff cross leaf spark shard burst rune`, com `size`, `colour`, `light`, `line`, `thick`, `seed`.

### Exemplos

| Arquivo | O que mostra |
| --- | --- |
| `ward.json` | aura de proteção, com uma variante dourada que usa as mesmas texturas |
| `mend.json` | cura gradual, cruzes legíveis |
| `wham.json` | impacto físico de desenho animado |
| `morph.json` | transformação: fumaça e brilho no instante em que o corpo troca |
| `leaves.json` | folhas e poeira, colocadas em uma sala |
| `comet.json` | projétil com rastro e impacto |
| `edge.json` | brilho preso ao osso da arma |

## Como usar em uma magia

O manifesto (`KXWARD.effect.json`) traz as chamadas. Em um script do jogo:

```
KXWARD.Effect(actor)     // começa; devolve NULL se não couber
KXWARD.Stop(actor)       // manda acabar, com a saída suave
KXWHAM.At(x, y, z)       // em um lugar
KXCOMET.Trail(shot)      // segue um projétil
KXCOMET.Impact(x, y, z)  // só a parte do impacto
```

O dano, o alcance e a duração continuam no script da magia. Ligar um efeito a uma magia é uma mudança de jogo: fica para um lote próprio, com aprovação.

## O que é garantido

| Garantia | Como |
| --- | --- |
| Só mostra | o script gerado é relido antes de compilar e antes de cada patch. Escrever em personagem, `RollDice`, dano, time, colisão, câmera ou outro script é recusado (`E_SCRIPT`) |
| Provado no motor | a mesma cena roda com e sem o efeito. Todos os bytes de todos os personagens, a sorte e as outras partículas têm de ser iguais em cada passo |
| A prova funciona | um teste estraga de propósito o script (tira vida; rola um dado) e a prova tem de acusar |
| Quantidade | a contagem de partículas em cada passo é **prevista** e comparada com o motor |
| Não fica para trás | no fim sobram zero partículas |
| Quatro vistas | quatro desenhos por passo dão a mesma simulação que nenhum |
| Reproduzível | a mesma ficha dá sempre os mesmos `.SRC` e texturas. O `.RUN` não: o `ssc` grava endereços de memória nele |

A variação entre partículas vem do número de cada uma, não do sorteio do jogo. Por isso um efeito novo não muda os dados de combate.

## Limites e avisos

| Limite | Valor |
| --- | --- |
| Partículas do jogo inteiro | 4.096 |
| Aviso, por efeito ao mesmo tempo | mais de 64 |
| Recusa (`E_BUDGET`) | mais de 256 |
| Sem fim com `stack` | recusado: acumularia para sempre |

Avisos: pequeno ou transparente demais, some de repente, dura poucos quadros, cobre menos de 400 pontos em uma tela de 720 linhas, pouco contraste com o fundo. `edge.json` avisa que é pequeno a 60 pés; ficou assim para mostrar o aviso.

## Auditoria do que o jogo já tem

`effect audit` lê 84 scripts com partículas.

| Assunto | Como funciona no motor |
| --- | --- |
| Partícula | posição, velocidade, giro, tamanho, cor, opacidade, duas texturas, dono, alvo e contadores livres. O jogo anda 62,5 passos por segundo |
| Vida | `Refresh` roda quando `timer` chega a zero; `Event` quando `evtimer` acaba ou há colisão. `GoPoof` apaga |
| Desenho | virada para a câmera, deitada (`FLAT`), traço entre a posição atual e a anterior, ou número. Quadro animado é troca de textura pelo script |
| Transparência | textura `=` recorta pela cor do canto; `LITE*` usa o canal mais claro; `SHAD*`, a parte escura |
| Luz | `PART_LIGHT_ON` soma a cor; não ilumina o chão nem personagens |
| Osso | `AttachToTarget` prende a partícula a um osso. 4 scripts usam |
| Dano | 20 dos 84 scripts causam dano. Neles, visual e regra estão misturados: não troque um deles por um efeito daqui |
| Sorteio | 54 dos 84 chamam `RollDice`, que é o **mesmo** sorteio do combate. Mudar quantas partículas um deles solta muda os dados seguintes |
| Câmera | `KZPGLOW`, `PRACE` e `PZOOMOUT` leem a câmera. Em tela dividida, o resultado depende de uma vista só |
| Sombras | personagens têm até 4 sombras por quadro de animação (`SHAD*`); partículas não têm |
| Alvo e estados | setas e números são partículas; veneno, pedra, dano recente e invencibilidade são contadores do personagem |

Arquivos: `source/particle.c`, `runsrc.c`, `render.c`, `display.c`, `soulfu.c`; `DEFINE.TXT`.

## Limitações

- Não há malha 3D, luz no cenário, distorção nem sombra de partícula. O motor não tem.
- `line` depende do movimento; parada, não tem comprimento.
- Osso só para personagens, e só enquanto existem.
- A ficha não dispara nada sozinha: alguém tem de chamar `Effect`, `At` ou `Trail`, ou uma sala de colocar o `room_script`.
- Som: a prova confere que efeitos não mudam personagens; se o volume agrada, só ouvindo. **Não validado de ouvido.**
