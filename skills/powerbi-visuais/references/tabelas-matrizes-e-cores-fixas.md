# Tabelas, matrizes e cores fixas por valor

Padrões sugeridos pelo autor (convenção, não regra universal). Propriedade sem
**[verificado]**: copie de um visual configurado e salvo pelo Desktop antes de
escrever em lote; não deduza o nome nem o valor.

## Tabela e matriz
- **Estilo:** `visualContainerObjects.stylePreset = 'BoldHeader'` ("Cabeçalho em
  negrito"). **[verificado]**
- **Largura das colunas:** `columnHeaders.columnAdjustment = 'growToFit'`
  (na interface, "Aumentar para ajustar"). **[verificado]**
- **Cabeçalho:** fundo na **Cor do tema 1**, que é `ThemeDataColor { ColorId: 2,
  Percent: 0 }` (referência ao tema, não hexadecimal). **`ColorId 0` é branco**:
  o cabeçalho some. **[verificado]**
- **Matriz (`pivotTable`):** mesmos objetos da tabela, inclusive `rowHeaders`.
  **[verificado]**
- **Linhas:** sem faixa no cabeçalho de linha (`values.bandedRowHeaders = false`).
- **Título e subtítulo manuais** (o gráfico usa o padrão do Power BI): título =
  o que é; subtítulo = "medidas por dimensões". Ao **trocar o tipo do visual**,
  zere o título que o tipo anterior deixou.
- **Cabeçalho de coluna:** nome curto no visual (`displayName` + `nativeQueryRef`):
  "Faturado", não "Faturado (AV)"; "Δ%", não "Faturado (Δ%)". Coluna de imagem:
  "Imagem" ou "Foto". Confira **toda** tabela nova: um visual sem `displayName`
  mostra o nome técnico da medida.
- **Nunca grave `"active": false` nas projeções de `Values`** (`tableEx` e
  `pivotTable`): o Desktop passa a mostrar **só a primeira coluna**. Tabela feita
  pelo Desktop não traz `active`; ao gerar por script, copie a projeção sem ele e,
  para esconder uma coluna, tire-a do `queryState`. **[verificado]**
- **Nunca grave `"active": true` em só parte das colunas** de uma `tableEx`: o Desktop mostra só as
  marcadas. **[verificado]**
- **Coluna de texto longo** (URL, sinopse, descrição, título extenso): largura própria em
  `columnWidth` com `autoSizeColumnWidth false`. Só `growToFit` joga as outras para a rolagem
  horizontal (problema **[verificado]**). Ao fixar larguras, defina todas as colunas, com a soma
  **abaixo** da largura do visual, folga de 60 a 100 px: soma igual à largura rola de lado e corta a
  última coluna. **[verificado]**
- **Farol `(Δi)` ou em emoji (medida de texto sem valor numérico):** coluna **centralizada** também, com `objects.columnFormatting`
  `alignment 'Center'`, `styleHeader true` e `styleTotal true` (sem isso o emoji fica à esquerda, inclusive na linha de
  total). A auditoria acusa a medida com emoji sem essa formatação. [regra do autor, visto no Desktop]
- **Imagens na tabela:** coluna **centralizada** (`objects.columnFormatting` com `alignment 'Center'`,
  `styleHeader` e `styleValues` ligados, `selector.metadata` da coluna) e imagem com cerca do dobro da
  linha de texto (`grid.imageHeight`/`imageWidth` 48 px com texto 10 pt). A linha fica com uns 56 px:
  recalcule a altura da tabela. [regra do autor]

## Cor que carrega significado (cor fixa por valor)
Regra do autor (dez/2026): **quando a cor já quer dizer algo para quem lê, o gráfico usa essa cor**, e não a próxima
da paleta do tema. Camiseta branca e camiseta preta aparecem em branco e em preto; fruta verde aparece em verde.
Pergunta a fazer para cada campo usado em legenda ou eixo: *alguém que nunca viu este relatório esperaria uma cor
para este valor?* Se sim, use-a. Se não, use as cores do tema; não invente significado.

| O campo é | Cor |
|---|---|
| **Sexo** | Masculino azul `#1E88E5`. Feminino **pelo contexto**: em geral magenta `#C2187A` ou vermelho `#D8344A`; rosa `#EC4899` quando o assunto é rosa (Outubro Rosa) |
| **Cor do produto** (tecido, tinta, carro) | A cor real do produto. Branco leva contorno `#9AA3AF`; preto, `#1F2430` |
| **Maturação e desenvolvimento** | Verde `#5FA83B` → em desenvolvimento `#F2B233` → maduro `#D9482B`. Confira o assunto: a banana madura é amarela; na uva e no café, a cor final é outra |
| **Cor ou raça** (IBGE) | Tons de lápis "tom de pele", com contorno `#7D5A51` de 1 px: Branca `#EAD2C0`, Parda `#C68D5B`, Preta `#5A2E11`, Amarela `#E6C783`, Indígena `#B95A3C`. Nunca branco, amarelo e vermelho puros |
| **Temperatura** | Frio azul → quente vermelho, com o meio claro |
| **Medalha ou nível** | Ouro `#D4A017`, Prata `#A8B0B9`, Bronze `#B0713A` |
| **Bandeira tarifária de energia, semáforo** | Verde, amarela e vermelha, como o próprio nome |
| **Coleta seletiva** ([Conama 275/2001](https://www.legisweb.com.br/legislacao/?id=97507)) | Azul papel, vermelho plástico, verde vidro, amarelo metal, marrom orgânico, preto madeira, cinza não reciclável, laranja perigoso, branco saúde, roxo radioativo |
| **Material ou alimento** (água, ouro, café, vinho) | A cor do material |
| **País** (poucos, em legenda) | A cor da bandeira que melhor distingue o país dos outros do gráfico: Brasil verde, Japão vermelho, Argentina azul-celeste |
| **Continente ou bloco** | Europa azul `#003399`, o da bandeira europeia. Os outros não têm cor oficial: tire das bandeiras dos países que mais aparecem nos dados (África com muito Quênia, vermelho `#A3182B`; América com Colômbia e Equador, amarelo `#F2B233`) |
| **Muitos países, estados ou municípios** | A bandeira ao lado do nome (`bandeiras.md`), não uma cor por lugar |

**Regras**
- **O contexto decide, não a tabela.** As cores acima são ponto de partida: o assunto do relatório, a campanha, a marca e o
  tema podem pedir outra. O mesmo campo pode ter cores diferentes em relatórios diferentes; dentro de um relatório, a cor
  é uma só. Diga no plano qual cor escolheu e por quê.
- **Continente nunca recebe cor por associação com a pele das pessoas** (África marrom ou preta, Ásia amarela). Diga no
  plano de qual bandeira a cor saiu.
- **Duas bandeiras com a mesma cor** no gráfico: fique com a cor mais conhecida no país mais importante e use a segunda
  cor da bandeira do outro. Uma cor não pode ter dois significados na página: se o azul claro já é Homens, a Europa
  leva o azul escuro.
- **Feminino em vermelho ou magenta?** Se a página usa vermelho para resultado ruim, use magenta.
- **Primeiro o modelo:** procure uma coluna ou medida tipo "Cor do Sexo", "Hexa da Área" ou "Cor do Status"
  (`grep -ri "Hexa\|Cor d" *.SemanticModel`) e use-a na formatação condicional. Se não houver e o campo aparece em
  vários visuais, proponha criar a coluna `Hexa do <Campo>`: uma cor, um lugar.
- **O mesmo valor tem a mesma cor em todas as páginas**, na Dica, no Detalhe e nas cenas, mesmo quando a ordem das
  séries muda.
- **Cor clara precisa de contorno** (branco, tons de pele, amarelo): `borderShow`, `borderColorMatchFill` falso,
  `borderColor` e `borderSize` 1 no `dataPoint` sem seletor. Em gráfico sem borda, use o fundo levemente cinza.
- **Nunca só a cor:** o nome do valor aparece na legenda, no eixo ou no rótulo (daltonismo e impressão).
- **Não confunda com bom e ruim:** se a página usa verde e vermelho para resultado, a cor de significado (fruta
  verde, plástico vermelho) fica em outro visual, com a legenda à vista, e o farol segue em ▲ ⚊ ▼.
- **Sem caricatura:** em assunto de pessoas (raça, religião, deficiência), na dúvida pergunte antes.
- O tom pode ser ajustado para combinar com o tema; a família da cor escolhida para o contexto não muda.

- **Como gravar:** um `dataPoint` por valor da categoria (o seletor é o valor, não
  a posição). **[verificado no Desktop 2.160, coluna agrupada com a coluna no
  eixo; com legenda não foi testado]** Em `visual.objects`:

```json
"dataPoint": [{
  "properties": { "fill": { "solid": { "color": {
    "expr": { "Literal": { "Value": "'#1E88E5'" } } } } } },
  "selector": { "data": [{ "scopeId": { "Comparison": {
    "ComparisonKind": 0,
    "Left": { "Column": { "Expression": { "SourceRef": { "Entity": "Vendas" } },
                          "Property": "Sexo" } },
    "Right": { "Literal": { "Value": "'Masculino'" } } } } }] }
}]
```

- **Contorno para todos os valores** [verificado no Desktop, barra, dez/2026]: um item a mais, sem `selector`, no começo
  da mesma lista `dataPoint`:

```json
{ "properties": {
  "borderShow": { "expr": { "Literal": { "Value": "true" } } },
  "borderColorMatchFill": { "expr": { "Literal": { "Value": "false" } } },
  "borderColor": { "solid": { "color": { "expr": { "Literal": { "Value": "'#7D5A51'" } } } } },
  "borderSize": { "expr": { "Literal": { "Value": "1D" } } } } }
```

Ver também `references/exibir-unidades-nenhum.md` e `references/segmentacoes-padrao.md`.
