# Design system do app Treinos

Este arquivo é a referência para qualquer mudança de tela. Todos os valores abaixo estão implementados como variáveis no `:root` de `app/src/main/assets/index.html` (redesign de dezembro de 2026).

As medidas estão em dp. No WebView, 1px do CSS equivale a 1dp.

Cada cor tem dois valores: o primeiro é do tema claro e o segundo do tema escuro (o CSS usa `light-dark()`). Sempre use a variável, nunca o código da cor direto.


## 1. Paleta de cores

### Primary
Laranja das ações principais: botão principal, chip ligado, aba ativa, número em destaque, links.
- Variável: `--or`
- Claro: #C2410C
- Escuro: #F26B1D
- Texto sobre primary: `--onor` (#FFFFFF no claro, #0A0A0A no escuro)
- Container suave: `--ors` (#FDEEE4 no claro, #2A1407 no escuro), usado nas tags e em fundos de destaque leve

### Secondary
Laranja queimado da faixa do topo (cabeçalho com o nome do app). No escuro vira quase preto, para o topo não ofuscar.
- Variável: `--plate`
- Claro: #B93C0A
- Escuro: #1A0B03
- Texto sobre secondary: #FFFFFF nos dois temas

### Background
Fundo das telas, das caixas de texto e dos diálogos.
- Variável: `--bg`
- Claro: #FFFFFF
- Escuro: #0A0A0A

### Surface
Fundo dos cards, da barra de seções e das bolhas do Treinador.
- Variável: `--card`
- Claro: #F7F7F7
- Escuro: #141414
- Borda de surface: `--line` (#E6E6E6 no claro, #272727 no escuro)

### Error
Erros, botão de ação destrutiva (Descartar, Apagar) e mensagens de falha do Treinador.
- Variável: `--err`
- Claro: #B42318
- Escuro: #F97066
- Texto sobre error: `--onerr` (#FFFFFF no claro, #0A0A0A no escuro; branco sobre #F97066 não tem contraste suficiente)
- Container de erro: `--errs` (#FDECEA / #3A1410), com borda `--errl` (#F5C2BD / #6B2420)

### Cores de apoio
- Texto principal: `--ink` (#121212 / #F4F4F4)
- Texto secundário: `--mut` (#5B5B5B / #A8A8A8)
- Sucesso: `--ok` (#7DFF9B), só no ponto de "Salvo na sua conta" do topo


## 2. Escala tipográfica

São duas famílias, as duas embutidas no app (pasta `fonts/`), para funcionar sem internet:
- Barlow Condensed, nos títulos e números
- Barlow, nos textos, botões e rótulos

### Display
Números grandes, como os destaques do Início e o valor do IMC.
- Display L: Barlow Condensed 800, de 50 a 66 (varia com a largura), altura de linha 1.05. Usado no IMC.
- Display M: Barlow Condensed 800, de 36 a 48, altura de linha 1.05. Usado nos números dos cards de estatística.
- A unidade ao lado do número (kg, h, bpm) fica com metade do tamanho e peso 700.

### Headline
Título de cada tela ("1 treino nesta semana", "Treinador Muse").
- Barlow Condensed 800, de 32 a 48 (varia com a largura), altura de linha 1.05, letter-spacing -0.01em

### Title
- Title L: Barlow Condensed 700, 26. Título de card e de seção (h2).
- Title M: Barlow Condensed 700, 21. Subtítulo dentro de card e cabeçalho de diálogo (h3).

### Body
- Body L: Barlow 400, 16, altura de linha 1.5. Texto padrão e caixas de texto.
- Body M: Barlow 400, 15. Dicas (`.hint`) e mensagens do Treinador.
- Body S: Barlow 400, 14. Textos auxiliares (`.small`, legendas de estatística).

### Label
- Label L: Barlow 600, 15. Botões.
- Label M: Barlow 600, 14. Chips, botões pequenos e rótulos de campo (estes com peso 500).
- Label S: Barlow 600, 13. Barra de navegação de baixo, tags e letras miúdas (`.fine`).

Exceções: o nome do app no topo (30 no celular grande, 26 no pequeno), o título do card de próximo treino (de 32 a 40) e os números do relógio de descanso (32).


## 3. Espaçamento

Só valem múltiplos de 4: 4, 8, 12, 16, 24, 32, 48 e 64.

Variáveis no `:root`:
- `--s1`: 4
- `--s2`: 8
- `--s3`: 12
- `--s4`: 16
- `--s6`: 24
- `--s8`: 32
- `--s12`: 48
- `--s16`: 64

Uso combinado:
- Dentro de um componente (ícone e texto, chips lado a lado): 4 ou 8
- Entre campos de um formulário e itens de uma lista: 12
- Padding de card, margens laterais da tela: 16
- Entre cards e entre blocos de uma tela: 24
- Antes de uma seção nova: 32
- Respiros grandes (estado vazio, topo de tela): 48 ou 64

O espaço no fim das telas é 168 (64 + 48 + 48 + 8), para a barra de baixo não cobrir o conteúdo. A barra tem 64 de altura (`--nav-h`) e some quando o teclado está aberto.

Não contam como espaçamento, e por isso ficam como estão: bordas de 1, a faixa de 4 em cima dos números, e as margens automáticas do Android (`env(safe-area-inset-*)`).

Alturas mínimas também seguem a grade de 4:
- Área de toque: 48 no mínimo
- Botão: 48
- Botão pequeno e chip: 40
- Botão grande: 56
- Caixa de texto: 48
- Item da barra de baixo: 56


## 4. Raio de cantos

Variáveis: `--r-sm` 8, `--r-md` 12, `--r-lg` 16, `--r-xl` 20, `--r-pill` 999.


- Botão: 12
- Caixa de texto e seletor: 12
- Chip e tag: totalmente redondo (999)
- Card: 16
- Diálogo: 20
- Aviso flutuante (toast): 12
- Bolha do Treinador: 16, com o canto do lado de quem falou em 4
- Barra de baixo no tablet: 20
- Botão central de Treinar e ícones redondos: círculo (50%)
- Barras de progresso: totalmente redondo (999)
- Miniaturas de foto: 8

Os raios também ficam em múltiplos de 4, para combinar com o espaçamento.


## 5. Componentes reutilizáveis

### Button
Classe base `button` (ou `.btn` num link).
- Padrão: fundo `--bg`, borda `--ink` a 22%, texto `--ink`, Label L, altura 48, padding lateral 16, raio 12, ícone a 8 do texto.
- `.pri`: fundo e borda `--or`, texto `--onor`. No máximo um por tela ou por card.
- `.ghost`: sem fundo nem borda, texto `--or`. Para ações secundárias ("Atualizar", "Nova conversa").
- `.warn`: fundo e borda `--err`, texto `--onerr`. Aparece no segundo toque de uma ação destrutiva (confirmação).
- `.danger`: texto `--err`, combinado com `.ghost` nos botões de excluir e remover.
- `.sm`: altura 40, padding lateral 12, Label M.
- `.big`: largura total, altura 56, fonte 16, margem de 16 acima. Para a ação final da tela ("Finalizar treino").
- Desligado: opacidade 0.5, sem clique.

### Card
Classe `.panel`.
- Fundo `--card`, borda de 1 em `--line`, raio 16, padding 16.
- Cabeçalho opcional `.ph`: título (Title L) à esquerda e uma ação (geralmente `.ghost` ou `.sm`) à direita, com 12 de distância até o conteúdo.
- Texto de apoio logo abaixo do título: Body M em `--mut`.
- Entre cards: 24.
- Variações: `.stat` (número grande com faixa laranja de 4 em cima, sem fundo), `.aiplan` (ficha proposta pelo Treinador, com borda `--or` a 40%).

### ListItem
Classe `.item`, dentro de uma `.list`.
- Grade de três colunas: início (data, ícone ou número), conteúdo e ação à direita.
- Padding vertical 16, distância entre colunas 12.
- Linha de 1 em `--line` separando os itens.
- Conteúdo: título em Body L com peso 600, detalhe em Body S `--mut`.
- Variação `.steps li`: item em caixa própria (fundo `--card`, borda, raio 16), usado em sequências como os exercícios do treino.

### Chip
Classe `.chip`, agrupada em `.chips` (8 entre chips).
- Altura 40, padding lateral 16, raio 999, Label M.
- Desligado: igual ao Button padrão.
- `.on` (ligado): fundo e borda `--or`, texto `--onor`. Usar `aria-pressed` junto.
- Uso: filtros, atalhos (como os do Treinador) e opções que ligam ou desligam.
- Tag (`.tag`) é parente do chip, mas só mostra informação, sem clique: Label S, padding 4 por 8, fundo `--ors`, texto `--or`.

### Componentes de tela
- Destaque do próximo treino (`.hero`): fundo `--ors`, borda `--or` a 35%, raio 16, rótulo `.eyebrow` (Label S em maiúsculas, `--or`) e um `.pri.big`. Com treino em andamento ganha borda de 2 em `--or`.
- Faixa da semana (`.week`): 7 círculos de 40 (36 em telas abaixo de 360), cor por tipo (musculação `--or`, cardio `--or` a 45%, HIIT `--ink`), hoje com anel `--or`.
- Cabeçalho de mês do histórico (`.month`): Title M com o total de treinos à direita e linha de 2 em `--ink`.
- Barra de progresso da sessão (`.sprog`): medidor de 8 de altura com as séries concluídas.
- Estado vazio (`.empty`): texto `--mut`, padding 32 por 16 e, quando fizer sentido, um botão de ação.

### Componentes das Fases 1 a 5
- Mapa muscular (`bodyMap`): duas figuras (frente e costas, viewBox 120 × 250) com contornos anatômicos; um lado é desenhado e espelhado. Músculo principal em `--or`, secundário em `--or` a 45%, sem uso em `--ink` a 16% sobre `--card`. Na recuperação, a cor vai de `--or` a 8% (recuperado) até 93% (mais fadiga). Tocável quando abre a biblioteca filtrada.
- Linha de exercício (`.xrow`): nome em Body L 600 e detalhes em Body S `--mut`, altura mínima 56, estrela de favorito com 48 de largura.
- Barras por músculo (`.mbar`): trilho de 12 de altura em `--line`; séries diretas em `--or`, indiretas em `--or` a 40%; meta marcada por uma barra de 4 em `--ink`.
- Calendário (`.cday`): dias com raio 8 e altura mínima 64 (52 abaixo de 400 de largura). Musculação com fundo `--or`, cardio `--or` a 40%, HIIT `--ink`, planejado com borda tracejada de 2 em `--or`, hoje com anel interno de 2 em `--or`.
- Cartão de ciclo: semana modelo em 7 colunas (`.cweek`) e semanas como chips (`.cwks`); ciclo ativo com borda de 2 em `--or`.
- Temporizador (`.timer`): números em Barlow Condensed 800, de 88 a 160; trabalho em `--or`, descanso em `--mut`.
- Conquistas (`.ach`): cartões com raio 12 e borda `--line` (conquistada: `--or` a 50%), barra de progresso padrão.
- Ferramentas do Treinar (`.tools`): quatro botões de 72 de altura com ícone e rótulo Label S.
- Corpo 2D/3D (`bodyMap`, classe `.bodyv`): seletor `.b3seg` de 176 de largura; o 2D mostra as duas figuras (corpo sombreado, músculo colorido em multiply) e o 3D um canvas de 380 a 520 de altura (máximo 360 de largura) com Frente, Lado e Costas. As cores dos músculos são as mesmas nos dois modos.
- Ilustração de exercício (`.exfig`): duas posições lado a lado com legenda Body S 13; o botão "Ver movimento" alterna as duas a cada 1 segundo. O desenho é uma máscara pintada com `--ink`, então segue o tema.
- Miniatura de exercício (`.xth`): 56 × 56, raio 8, fundo `--ink` a 6%; traço "–" quando não há ilustração.
