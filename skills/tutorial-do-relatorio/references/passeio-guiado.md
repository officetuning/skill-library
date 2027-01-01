# Passeio guiado: como funciona e o que já deu errado

Estudado a partir de um exemplo público de tour em Power BI (favoritos e botões, sem código) e montado e conferido em
um projeto de portfólio, no Desktop 2.161 (dezembro de 2026). Nada do exemplo foi copiado: só a técnica.

## A técnica

1. Camada do passeio: imagens de tela cheia e botões de ação, todos **escondidos** no estado normal.
2. Um favorito por passo. Cada um desliga (`display.mode hidden`) tudo que não é do passo e liga imagem e botões do passo.
3. Os botões apontam para o favorito vizinho. Um favorito "fechado" volta a página ao normal.
4. Um botão fora da camada abre o primeiro passo.

## Passos que entram sempre que a página tem o caso [regra do autor, dez/2026]

O leitor é leigo e pode começar por qualquer página: cada página de análise ensina **todos** os gestos que valem nela. `passeio.py propor`
sugere, sempre nesta ordem: boas-vindas, filtros, menu, Dica, filtro cruzado, Detalhe, botões de cada quadro, níveis, árvore, mapa e quadros que
não mudam com o filtro. Dica, filtro cruzado, Detalhe e níveis que faltam na página, mas existem em outra, entram com o cartão no centro, o
selo "Vale nas outras páginas" e o nome de até duas páginas onde ver. Cada passo leva um `selo` com o alcance do gesto.

| Passo | Quando | Alvo | O que o texto explica |
|---|---|---|---|
| Detalhe | algum quadro mostra o campo de uma página de detalhamento (`pageBinding` do tipo `Drillthrough`) | o primeiro quadro assim | botão direito no item, Drillthrough ou Detalhamento, e o botão Voltar |
| Árvore | `decompositionTreeVisual` à vista | a árvore | clicar abre o ramo, o × fecha a coluna, o + abre mais um nível e as setas mostram o que não coube |
| Filtro cruzado | dois ou mais visuais de dados na página, com ao menos um que filtra outro | o primeiro gráfico de barras, colunas, rosca ou pizza (senão, o primeiro visual) | o item clicado se destaca e o resto fica esmaecido, também nos outros gráficos; cartões, tabelas e matrizes mostram só ele; Ctrl + clique seleciona vários e clicar de novo desfaz. Com **cena** na página (visual de imagem com medida), o texto acrescenta que ela responde como um cartão e que clicar nela não muda nada: não há filtro cruzado nem drill a partir dela. Se o relatório trocou o realce por filtro em *Editar interações*, ajuste o texto na ficha. **Faça o clique antes de aceitar o texto:** cartão cuja medida ignora o campo clicado (`REMOVEFILTERS`, ano fixo) não muda, e o passo não pode prometer que muda |
| Quadros que não mudam com o filtro | `visualInteractions` da página tem `NoFilter` para um visual visível (de uma segmentação ou de outro visual) | os visuais que ignoram | que o visual ignora um filtro de propósito e que o ícone de ajuda do cabeçalho diz qual (`cartoes-e-titulos.md`, "Visual com interação editada") |
| Abrir e fechar níveis | matriz ou gráfico com **mais de um campo no mesmo eixo, linha ou coluna** (`Category`, `Axis`, `Rows` ou `Columns`; pode haver vários campos na linha, na coluna ou nas duas) | o primeiro visual assim (de cima para baixo, da esquerda para a direita) | + e − (só na matriz) abrem e fecham um item, a seta para cima volta um nível, a seta para baixo liga o modo detalhar, a **seta dupla** leva todos ao próximo nível e o garfo abre o próximo nível mantendo o atual. **Com mais de um campo na linha e na coluna ao mesmo tempo**, o cabeçalho ganha um seletor **Linha/Coluna** que diz em qual dos dois os botões atuam: a legenda do passo explica isso |
| Botões de cada quadro | qualquer quadro de dados com o cabeçalho ligado | o que tem níveis, ou o primeiro | o funil lista os filtros que agem no visual, o quadro com seta amplia (modo de foco) e os três pontos trazem mais opções (ordenar, exportar, se permitido) |
| Botões do mapa | `azureMap` com algum botão ligado | o mapa | só os botões **ligados** em `mapControls`: `showStylePicker` (estilo), `showNavigationControls` (zoom, inclinar, girar) e `showSelectionControl` (seleção por área). Propriedade ausente vale ligado |

Os botões do mapa ficam sempre à vista, na borda direita dele. Em mapa com menos de 352 px de altura o último (seleção) fica
cortado, e o passo não o explica [visto no Desktop, dez/2026]. Fonte: documentação da Microsoft (visual do Azure Maps, "Controls").

Visual com o cabeçalho desligado (`visualHeader.show` falso) não ganha os passos de drill e de botões de ação: não há botão para explicar. Em matriz com níveis, ligue o cabeçalho antes de propor (a auditoria acusa).

Não corte passo para encurtar: há o botão Pular (até 12 passos). Os botões de drill só aparecem com o mouse
sobre o visual: o passo diz isso. Com o passeio aberto por cima da página, o leitor não os vê; por isso o cartão **desenha** cada
ícone na `legenda`, ao lado do que ele faz.

O script escolhe o lado do cartão que não cobre o alvo; visual da altura da página leva o cartão à direita ou à esquerda.
Se não couber fora de jeito nenhum, o cartão fica no canto direito do alvo, sem seta (a seta atravessava o texto); nos passos de
botões e de níveis fica no esquerdo, porque os botões do quadro aparecem no alto à direita.

## Favorito só dos visuais do passeio

O favorito guarda o estado de **todos** os visuais da página, mas com `options.targetVisualNames` o Desktop aplica só
os listados ("Visuais selecionados"). Com isso o filtro e a segmentação que o leitor escolheu não se alteram.
`suppressData: true` reforça. Sem `targetVisualNames`, cada clique em Próximo restauraria os filtros do momento em que o
favorito foi criado.

## Armadilhas verificadas (Desktop 2.161)

- **Grupo de tela cheia = película branca.** Os 14 visuais do passeio dentro de um grupo (`visualGroup`, `ScaleMode`,
  1920×1080) deixaram a página inteira esmaecida, mesmo com os filhos `isHidden`. Sem o grupo, a página sai normal.
  O script não agrupa.
- **O grupo não aceita `visualContainerObjects`** (o editor acusa "propriedade adicional na raiz").
- **Botão com ação para favorito apagado** (o RESET de um exemplo apontava para um favorito que não existia): não faz nada,
  e nada avisa. `auditar_visuais.py` acusa ("botão de ação aponta para favorito que não existe").
- **Altura do cartão:** com texto de 4 linhas o cartão cresce; o script calcula a altura (múltiplo de 8) e avisa se passar de 4.
- **Posição na grade de 8:** botões e imagens têm posição inteira, múltipla de 8 (a auditoria cobra).
- **A captura não navega:** `capturar_relatorio.ps1` abre a página e não clica. Use `passeio.py ver` para uma cópia com o passo à mostra.

## Estilo do Background Builder (medido nos PNGs de fundo)

| Elemento | Valor |
|---|---|
| Fonte | Poppins (títulos 700, botões 600, corpo 400) |
| Botão | altura 32 (barra lateral) ou 40 (passeio), raio 8, borda 1,5 px azul-marinho, ícone de linha de 16–18 px, 8 px entre ícone e texto |
| Botão principal | fundo verde-claro (cor do tema misturada 88% com branco), como o cartão de seleção do Detalhe |
| Cartão | branco, cantos de 24, sombra suave |
| Título | negrito com **sublinhado ondulado** na cor de destaque, como "Filtros" |
| Cores | azul-marinho = `dataColors[0]` do tema; destaque = `tableAccent` (ou a terceira cor de dados) |

## Ficha

```json
{
  "pagina": "Visão Geral",
  "idioma": "pt-BR",
  "entrada": {"x": 40, "y": 1016},
  "passos": [
    {"titulo": "Bem-vindo", "corpo": "…", "alvo": null, "cartao": "centro"},
    {"titulo": "Filtros", "corpo": "…", "alvo": [16, 128, 344, 936], "cartao": "direita"}
  ]
}
```

`legenda` (opcional, até 6 itens de uma ou duas linhas) põe ícone e texto no cartão, e os dois entram no texto alternativo:
`"legenda": [{"icone": "sobe", "texto": "volta um nível"}]`. Ícones: `mais_menos`, `sobe`, `desce`, `desce_tudo`, `garfo`,
`seletor`, `direito`, `menu`, `volta`, `fecha`, `mais`, `setas`, `funil`, `foco`, `pontos`, `ajuda`, `clique`, `ctrl`,
`desfazer`, `estilo`, `zoom`, `inclinar`, `bussola` e `selecao`. 

**Ícones: legibilidade antes de arte** [pedido do autor, dez/2026]. Uma seta curva para "desfazer" e uma miniatura para "estilo do mapa" não
foram entendidas. O que funcionou: mostrar o **gesto e o resultado** (gráfico com uma coluna cheia e o ponteiro; depois, todas cheias de
novo) e a forma conhecida (mapa dobrado). Traço de 2,2 px, 24 a 36 px, área de 44×40. Veja no tamanho real antes de aprovar.

Primeiro passo com `alvo` vazio é boas-vindas (botão Começar, fora da contagem). Sem ele, a contagem começa no primeiro passo.

`cores` (`navy`, `teal`) e `textos` (rótulos dos botões, etiqueta "Passo i de n") são opcionais e sobrepõem o tema.
