# SoulFu: Kenzorn — reconstrução Godot

Esta pasta contém a implementação nova, isolada da engine original.

## Estado

- Engine escolhida: Godot 4.x.
- Linguagem: GDScript.
- Cena inicial: `scenes/main_menu.tscn`.
- Resolução de referência: 1672×941 (16:9).
- O menu usa alvos de interação independentes da arte, para permitir hover, foco, clique e navegação por teclado.
- A arte de referência fica versionada em oito segmentos Base64 em `assets/reference/` e é decodificada pela cena ao iniciar. O workflow reconstrói uma cópia temporária, valida seu SHA-256 e a remove antes de importar e executar o projeto, verificando que a branch funciona sem arquivos gerados localmente.
- As ações que dependem dos sistemas antigos estão explicitamente marcadas como pendentes. Não são simuladas como se estivessem implementadas.

## Abrir

Abra esta pasta como projeto no Godot 4. Não há dependência de bibliotecas proprietárias.

## Próximos marcos

1. Importar e validar a arte de referência em proporções 16:9 e 4:3.
2. Recriar os componentes de interface e os estados visuais.
3. Auditar e portar os formatos de dados e sistemas originais.
4. Implementar jogo local, personagens, mapas, combate, IA, saves e rede por etapas.
5. Criar testes automatizados e builds Windows; validar em runtime antes de declarar cada marco concluído.
