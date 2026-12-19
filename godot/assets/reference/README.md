# Arte de referência do menu

A cena usa `menu-main.webp` como fundo visual. O arquivo é a imagem WebP de qualidade alta do quadro inferior direito da prancha original com quatro telas, recortado sem redesenho para 820×492 px.

O arquivo binário é mantido em 40 segmentos de texto Base64 (`menu-main.webp.b64.part01` até `part40`) para armazenamento e versionamento no Git. A cena os concatena e decodifica em memória ao iniciar.

O workflow remonta a imagem, verifica o SHA-256 `8f0f1d2240727ce4e940048530b065cfd8be795bd469baa53719ed61b2b0fc02`, remove a cópia temporária e executa o projeto sem depender de arte gerada localmente. A exportação inclui os segmentos no PCK embutido.
