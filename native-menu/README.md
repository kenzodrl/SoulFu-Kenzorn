# Kenzorn • Menu piloto 01

Branch de teste a partir de cc317795. O pacote do Lote 5 foi aprovado em 19/12/2026. A main permanece intacta. Acompanhar em #9.

## Escopo

WSCREEN mantém o teste de vídeo e a opção de pular a introdução. KZINTRO apresenta a marca e o crédito de Aaron Bishop antes de chamar WMAIN. No menu em inglês a cena limpa de 1640 × 984 tem oito áreas WindowImage, com destaque aditivo, clique e navegação por setas e Enter. O sistema virtual tem 300 unidades de altura e largura variável. A arte é centralizada sem recorte, com margens quando necessário. As texturas respeitam o limite de 512 px por eixo de display.c.

F1 ou a bandeira dá acesso à seleção clássica de idiomas. Outros idiomas e o aviso de ausência de jogadores utilizam a interface clássica. O personagem, a frase, a versão impressa e os rótulos ainda fazem parte da arte. O carregamento real em display_loadin permanece nativo. Criação 3D e submenus permanecem originais.

## Reprodução

Usar a pasta native-menu, Bash, Python 3, ImageMagick, ssc 7911a134 e sdp fa76ac15 no PATH. A entrada é o datafile.sdf extraído do pacote Windows aprovado. O montador verifica os três hashes de entrada e só substitui WMAIN e WSCREEN no conteúdo original, acrescentando KZINTRO e 12 texturas.

```bash
base64 -d panels.webp.b64 > panels.webp
base64 -d scene.webp.b64 > scene.webp
bash assemble.sh /caminho/Lote5/datafile.sdf panels.webp scene.webp piloto.sdf
```

Na cópia portátil de teste, usar piloto.sdf com o nome datafile.sdf. Não sobrescrever a instalação aprovada. O workflow Windows herdado não inclui este piloto.

## Verificação

Compilação dos scripts, descompactação, comparação de todos os arquivos e cálculo das áreas de interação em seis resoluções concluídos. O SHA-256 do ZIP entregue é 4c2ac240cb7d78c4ffdafe0e31f2324fb055f5856369283dad1ab634807226e1. A ordem de empacotamento e os bytes de compilação podem variar entre builds.

Pendente em Windows — capturar a abertura e o menu, verificar as bordas dos oito botões, testar F1, idiomas, Settings, Controls, Local Game e retorno. Antes de integrar, validar também o fluxo sem dispositivo configurado e confirmar o funcionamento da seleção em 4:3 e 16:9.
