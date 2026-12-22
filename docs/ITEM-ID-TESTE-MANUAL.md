# Teste manual: IDs de itens (v0.36.1 candidata)

Tempo: cerca de 20 minutos. Não precisa de programação. O jogo deve parecer **igual** à v0.36.0.

## Antes

1. Abra a pasta do seu usuário do Windows e copie a pasta `.soulfu` para a Área de Trabalho. É o seu backup.
2. Extraia o ZIP da candidata em uma pasta nova. Não misture com a v0.36.0.
3. Abra `soulfu.exe`. O menu deve mostrar **v0.36.1**.

## Teste

| # | Faça | Deve acontecer |
|---|---|---|
| 1 | Carregue um save da v0.36.0 | Mesmo herói, mesmos itens na bag e no corpo |
| 2 | Abra o inventário e passe por todos os itens | Nome, ícone e comparação corretos |
| 3 | Troque a arma das duas mãos e volte | Nenhum item some ou se repete |
| 4 | Troque um item de Special I e um de Special II | O botão usa o item certo |
| 5 | Vista e retire capacete, armadura e calça | O visual e a defesa mudam e voltam |
| 6 | Beba uma poção | A vida sobe e só uma poção some |
| 7 | Compre e venda um item na loja geral | Item e moedas corretos |
| 8 | Encha a bag e tente comprar | Aparece "Bag full" e nada é cobrado |
| 9 | Abra um baú e pegue um item do chão | O item entra na bag uma única vez |
| 10 | Mude de sala, volte à cidade e salve em outro slot | Nada muda |
| 11 | Feche o jogo, abra e carregue esse slot | Tudo como no passo 10 |
| 12 | Com um Wizard, use Enchant ou Flame Brand em uma arma comum e depois Disenchant | A arma muda, volta ao normal e gasta a mana de sempre |
| 13 | Se puder, repita 3 e 7 com dois jogadores | Cada um mantém os próprios itens |

## Se algo der errado

Anote o número do passo, a classe e o item. Tire uma foto da tela e guarde o arquivo do slot.
Para voltar: feche o jogo, coloque de volta a pasta `.soulfu` copiada e abra a v0.36.0.
