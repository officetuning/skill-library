# Passeio guiado: como funciona e o que já deu errado

Estudado a partir de um exemplo público de tour em Power BI (favoritos e botões, sem código) e montado e conferido em
um projeto de portfólio, no Desktop 2.161 (dezembro de 2026). Nada do exemplo foi copiado: só a técnica.

## A técnica

1. Camada do passeio: imagens de tela cheia e botões de ação, todos **escondidos** no estado normal.
2. Um favorito por passo. Cada um desliga (`display.mode hidden`) tudo que não é do passo e liga imagem e botões do passo.
3. Os botões apontam para o favorito vizinho. Um favorito "fechado" volta a página ao normal.
4. Um botão fora da camada abre o primeiro passo.

## Passos que entram sempre que a página tem o caso [regra do autor, dez/2026]

`passeio.py propor` sugere, além de boas-vindas, filtros, menu e Dica, cinco passos por leitura da página:

| Passo | Quando | Alvo | O que o texto explica |
|---|---|---|---|
| Filtro cruzado | dois ou mais visuais de dados na página, com ao menos um que filtra outro | o primeiro gráfico de barras, colunas, rosca ou pizza (senão, o primeiro visual) | clicar em um item filtra ou destaca os outros visuais, Ctrl + clique seleciona vários e clicar de novo desfaz |
| Visuais que não mudam com o filtro | `visualInteractions` da página tem `NoFilter` para um visual visível (de uma segmentação ou de outro visual) | os visuais que ignoram | que o visual ignora um filtro de propósito e que o ícone de ajuda do cabeçalho diz qual (`cartoes-e-titulos.md`, "Visual com interação editada") |
| Detalhar por níveis | matriz ou gráfico com **mais de um campo no mesmo eixo, linha ou coluna** (`Category`, `Axis`, `Rows` ou `Columns`; pode haver vários campos na linha, na coluna ou nas duas) | o primeiro visual assim (de cima para baixo, da esquerda para a direita) | + e − (só na matriz) abrem e fecham um item, a seta para cima volta um nível, a seta para baixo liga o modo detalhar, a **seta dupla** leva todos ao próximo nível e o garfo abre o próximo nível mantendo o atual. **Com mais de um campo na linha e na coluna ao mesmo tempo**, o cabeçalho ganha um seletor **Linha/Coluna** que diz em qual dos dois os botões atuam: a legenda do passo explica isso |
| Botões de ação | junto com o passo de drill, no mesmo visual | o mesmo visual | o funil lista os filtros que agem no visual, o quadro com seta amplia (modo de foco) e os três pontos trazem mais opções (ordenar, exportar, se permitido) |
| Botões do mapa | `azureMap` com algum botão ligado | o mapa | só os botões **ligados** em `mapControls`: `showStylePicker` (estilo), `showNavigationControls` (zoom, inclinar, girar) e `showSelectionControl` (seleção por área). Propriedade ausente vale ligado |

Os botões do mapa ficam sempre à vista, na borda direita dele. Em mapa com menos de 352 px de altura o último (seleção) fica
cortado, e o passo não o explica [visto no Desktop, dez/2026]. Fonte: documentação da Microsoft (visual do Azure Maps, "Controls").

Visual com o cabeçalho desligado (`visualHeader.show` falso) não ganha os passos de drill e de botões de ação: não há botão para explicar.

Com esses passos a página pode passar de 5; corte os de menor valor com a pessoa. Os botões de drill só aparecem com o mouse
sobre o visual: o passo diz isso. Com o passeio aberto por cima da página, o leitor não os vê; por isso o cartão **desenha** cada
ícone na `legenda`, ao lado do que ele faz.

O script escolhe o lado do cartão que não cobre o alvo; visual da altura da página leva o cartão à direita ou à esquerda.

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

`legenda` (opcional, até 6 linhas de uns 50 caracteres) põe ícone e texto no cartão, e os dois entram no texto alternativo:
`"legenda": [{"icone": "sobe", "texto": "volta um nível"}]`. Ícones: `mais_menos`, `sobe`, `desce`, `desce_tudo`, `garfo`,
`seletor`, `funil`, `foco`, `pontos`, `ajuda`, `clique`, `ctrl`,
`desfazer`, `estilo`, `zoom`, `inclinar`, `bussola` e `selecao`. Troque o texto genérico pelo do relatório ("abre os meses mantendo os anos").

Primeiro passo com `alvo` vazio é boas-vindas (botão Começar, fora da contagem). Sem ele, a contagem começa no primeiro passo.

`cores` (`navy`, `teal`) e `textos` (rótulos dos botões, etiqueta "Passo i de n") são opcionais e sobrepõem o tema.
