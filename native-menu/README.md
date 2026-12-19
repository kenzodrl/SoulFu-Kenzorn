# SoulFu Kenzorn v0.5.1

Versão para avaliação no Windows, isolada na branch feature/menu. O executável aprovado do Lote 5 é reutilizado. A revisão 96c464a preserva o Piloto 01 aprovado visualmente em 19/12/2026.

## Menu

O jogo volta a instanciar WBUBBLE. O sorteio de classe, itens e fala usa as rotinas do Lote 5, com as 28 entradas originais e a prévia 3D nativa. O sorteio pode repetir resultados. A janela fica acima do cenário e é removida junto com o menu. A arte do Piloto 01 está preservada nos dados de origem. O jogo cobre o personagem fixo com a parte espelhada do arco e desenha textos de créditos, site, versão e subtítulo sobre o rodapé. Os rótulos dos oito botões principais continuam na arte.

KZBACK desenha o cenário dos submenus. KZSKIN centraliza painéis, títulos, botões e texto do rodapé. WSPAWN, WLEAVE, WLOAD, WLOADER, WNETMAP, WSETTING, WCONTROL, WCLOSER, WMONEY e WHISCORE usam esse estilo. A confirmação de vídeo utiliza os painéis novos. Componentes especializados como listas e seletores continuam nativos. A interface em partida, o carregamento do motor e o modo clássico de idiomas ficam fora deste pacote de mudanças.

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

O pacote passou por compilação, descompactação e comparação dos arquivos. Foram preservados 1.814 arquivos internos, atualizados 26 e adicionados 26. O teste de troca de versão conferiu as strings compiladas de 0.5.1 e 0.5.2 em builds independentes. SHA-256 do ZIP entregue em teste 3a560982acd00147a49127f61f52370e876dfd02e215e0211c6dfafd28701d68.

A validação gráfica no Windows segue pendente. Conferir posição do balão, encaixe do modelo e textos em 4:3 e 16:9, foco dos botões, retorno dos submenus e troca de slot. Testar criação de personagem, retorno ao menu e início de partida antes de integrar.
