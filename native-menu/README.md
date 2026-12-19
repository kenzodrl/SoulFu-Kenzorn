# SoulFu Kenzorn v0.5.2

A revisão 62bf6382 preserva a v0.5.1. Esta versão reutiliza o executável aprovado do Lote 5.

## Menu

A textura traz placas sem texto e uma plataforma de pedra acima do baú. WMAIN desenha créditos, endereço, versão e subtítulo uma única vez. WBUBBLE mantém o sorteio de classes, equipamento e falas e posiciona o personagem sobre uma sombra de contato. A bandeira indica inglês. F1 e o clique na bandeira não alternam a interface. Sem jogador configurado, o foco vai para Controls. Os botões de KZSKIN usam vinho #620C09 com bordas douradas.

KZBACK desenha o cenário dos submenus. KZSKIN centraliza painéis, títulos, botões e texto do rodapé. WSPAWN, WLEAVE, WLOAD, WLOADER, WNETMAP, WSETTING, WCONTROL, WCLOSER, WMONEY e WHISCORE usam esse estilo. A confirmação de vídeo utiliza os painéis novos. Componentes especializados como listas e seletores continuam nativos. A interface em partida e o carregamento do motor ficam fora deste pacote de mudanças.

## Compilação

Usar Bash, Python 3, ImageMagick, ssc 7911a134 e sdp fa76ac15 no PATH. Executar em native-menu. Para uma nova versão, editar VERSION antes da montagem. Os scripts leem esse arquivo para criar o rodapé e o nome do ZIP. O workflow Windows herdado do Lote 5 continua separado.

```bash
base64 -d panels.webp.b64 > panels.webp
base64 -d scene.webp.b64 > scene.webp
unzip -p "$LOTE5_ZIP" datafile.sdf > base.sdf
bash assemble.sh base.sdf panels.webp scene.webp candidato.sdf
python3 portable.py "$LOTE5_ZIP" candidato.sdf
```

## Validação

Compilação, verificação do ZIP, comparação dos 1.814 arquivos internos inalterados, conferência da arte extraída, navegação de idioma e cinco campos do rodapé verificadas estaticamente. A validação gráfica no Windows permanece pendente, em especial a posição dos pés para cada classe.

SHA-256 do ZIP de teste 0e65fba76d1df1ae15dfe3ca6c6b5782612c85c488be2818bee45cc7e4e75c42
