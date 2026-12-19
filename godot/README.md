# SoulFu: Kenzorn — reconstrução Godot

Esta pasta contém a implementação nova, isolada da engine original.

## Estado

- Engine escolhida: Godot 4.x.
- Linguagem: GDScript.
- Cena inicial: `scenes/main_menu.tscn`.
- Janela de referência: 1672×941 (16:9); arte limpa do menu: 1640×984 (5:3), ajustada à janela.
- O menu usa alvos de interação independentes da arte. O estado normal é neutro e o brilho dourado/alaranjado é desenhado somente no hover real do mouse.
- A arte de referência fica versionada em 66 segmentos Base64 em `assets/reference/` e é decodificada pela cena ao iniciar. O workflow reconstrói uma cópia temporária, valida seu SHA-256 e a remove antes de importar e executar o projeto, verificando que a branch funciona sem arquivos gerados localmente.
- As ações que dependem dos sistemas antigos estão explicitamente marcadas como pendentes. Não são simuladas como se estivessem implementadas.

## Abrir

Abra esta pasta como projeto no Godot 4. Não há dependência de bibliotecas proprietárias.

## Próximos marcos

1. Ajustar detalhes visuais e estados de interação do menu.
2. Auditar e portar os formatos de dados e sistemas originais.
3. Implementar jogo local, personagens, mapas, combate, IA, saves e rede por etapas.
4. Criar testes automatizados e builds Windows; validar em runtime antes de declarar cada marco concluído.
