# Passeio guiado: como funciona e o que já deu errado

Estudado a partir de um exemplo público de tour em Power BI (favoritos e botões, sem código) e montado e conferido em
um projeto de portfólio, no Desktop 2.161 (dezembro de 2026). Nada do exemplo foi copiado: só a técnica.

## A técnica

1. Camada do passeio: imagens de tela cheia e botões de ação, todos **escondidos** no estado normal.
2. Um favorito por passo. Cada um desliga (`display.mode hidden`) tudo que não é do passo e liga imagem e botões do passo.
3. Os botões apontam para o favorito vizinho. Um favorito "fechado" volta a página ao normal.
4. Um botão fora da camada abre o primeiro passo.

## Passos que entram sempre que a página tem o caso [regra do autor, dez/2026]

`passeio.py propor` sugere, além de boas-vindas, filtros, menu e Dica, dois passos por leitura da página:

| Passo | Quando | Alvo | O que o texto explica |
|---|---|---|---|
| Visuais que não mudam com o filtro | `visualInteractions` da página tem `NoFilter` para um visual visível (de uma segmentação ou de outro visual) | os visuais que ignoram | que o visual ignora um filtro de propósito e que o ícone de ajuda do cabeçalho diz qual (`cartoes-e-titulos.md`, "Visual com interação editada") |
| Detalhar por níveis | matriz ou gráfico com **mais de um campo no mesmo eixo, linha ou coluna** (`Category`, `Axis`, `Rows` ou `Columns`; pode haver vários campos na linha, na coluna ou nas duas) | o primeiro visual assim (de cima para baixo, da esquerda para a direita) | a seta para cima sobe um nível, a seta para baixo liga o modo detalhar e o garfo expande todos os itens. **Com mais de um campo na linha e na coluna ao mesmo tempo**, o cabeçalho ganha um seletor **Linha/Coluna** que diz em qual dos dois os botões atuam: o texto do passo explica isso |

Com esses passos a página pode passar de 5; corte os de menor valor com a pessoa. Os botões de drill só aparecem com o mouse
sobre o visual: o passo diz isso.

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

`cores` (`navy`, `teal`) e `textos` (rótulos dos botões, etiqueta "Passo i de n") são opcionais e sobrepõem o tema.
