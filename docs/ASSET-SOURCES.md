# Fontes dos recursos legados

Os recursos abaixo foram copiados do repositório comunitário público `soulfu-dev/soulfu`, commit `ac6840327d61d279305f12a135e84678626677c8`, para reconstrução pessoal e compatibilidade com os dados originais.

| Recurso no projeto | Origem | Uso |
|---|---|---|
| `godot/assets/legacy/random.dat.b64` | `datadir/RANDOM.DAT` | Tabela determinística usada pelo gerador de nomes e atributos |
| `godot/assets/legacy/player_full.ddd.b64` | `datadir/PLRFULL0.DDD` | Malha 3D estática usada no preview de personagem |

O repositório original identifica o código como GPL-3.0-or-later. Antes de redistribuir publicamente qualquer pacote com esses recursos, revisar a licença aplicável e os avisos de copyright do upstream. Os arquivos de origem permanecem codificados em Base64 no projeto para evitar que o editor tente importá-los como recursos desconhecidos; o runtime os decodifica em memória.
