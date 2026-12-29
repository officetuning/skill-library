# Cartões, títulos e rótulos

Lições de um relatório real em PBIP/PBIR. **[verificado]** = confirmado em
arquivo gravado pelo Desktop; **[regra do autor]** = decisão de projeto.

## Cartões (`cardVisual`)

**Obrigatório**
- **Cartão antigo (`card`) ou de várias linhas (`multiRowCard`) vira o cartão
  novo (`cardVisual`)**, com título e formatação própria. Não pinte o cartão
  antigo de cor escura com rótulo claro. [regra do autor]
- **Fonte de valor e rótulo partem do tamanho padrão do tema e só diminuem
  quando aparece "…" ou o texto não cabe.** Reduza em passos, testando com o
  **maior valor possível** (não o do filtro atual). Não fixe o tamanho de
  antemão. Estimativa útil: valores monetários chegam a ~16 caracteres
  (`(R$ 509.623.123)`). [regra do autor]
- **Vários campos: "Ajustar ao espaço" ligado**, ou número de colunas fixo com
  `maxTiles` igual ao número de campos. Colunas automáticas com Ajustar ao
  espaço desligado geram rolagem. [regra do autor]
- **Unidade de exibição "nenhuma"** em valores monetários. [regra do autor]
- **Estilo (fundo, borda, barra de destaque) vem do tema**; não grave à mão.
  Exceção de espaçamento, regra do autor **[verificado]**: preenchimento do
  contêiner 14 (topo) / 16 / 16 / 16, `cellPadding 16` e vão de 16 entre cartões;
  **altura padrão do cartão de Grandes Números: 160 sem etiquetas de referência
  e 240 com** (seção abaixo); também 240 quando o valor é longo e o ícone fica acima dele.
- **Cartão com título grava o contêiner inteiro**: o Fluent 2 zera recuo, tela
  de fundo e fronteira só no `cardVisual`, e a frase acima, sozinha, deixa o
  título colado na borda. Em script, parta de
  `modelos/cartao-grandes-numeros.json` e acrescente os ícones do projeto (a auditoria
  acusa o que faltar).
- **Cartão de nicho ou segmentação sobre fundo do Builder:** tela de fundo,
  fronteira visual, efeitos, cabeçalho e título **desligados**. Cartão de
  storytelling (sobre a imagem): sem título, fundo, borda nem rótulo.
- **Reset de título:** ao converter um visual para outro tipo, zere o título e o
  subtítulo que o tipo anterior deixou.
- **Nunca** um cartão só com colunas de texto de tabelas diferentes: sai
  vazio. Use medidas de seleção (`SELECTEDVALUE`, `LOOKUPVALUE`). [verificado]

**Preferir**
- Lista vertical de indicadores (dica): Blocos, **Grade**, 1 coluna × N linhas,
  `maxTiles` N. Disposição Grade grava `orientation = 0D`. [verificado]
- Faixa de indicadores no topo da página, com título personalizado.

**Evitar**
- Deduzir o enum de `orientation` de outro projeto: `1D` e `2D` não são Grade;
  propriedade ausente = Horizontal. Peça ao usuário configurar no Desktop,
  salvar, e leia o arquivo.

## Altura padrão do cartão de Grandes Números e o que fica abaixo [regra do autor]

| O cartão tem... | Altura |
|---|---|
| **Layout das etiquetas de referência** (AA, Δ%, `referenceLabel*`) | **240** |
| só valor e rótulo | **160** |

Tudo em **múltiplos de 8** (a grade de 8 px do Background Builder vale para x, y,
largura e altura). Coordenadas do Builder: cartão em y=128; **os visuais abaixo começam 16 px depois** (`S = 128 + altura + 16`)
e **terminam em y=1064**.

| Cartão | Os visuais começam em | Duas linhas de gráfico |
|---|---|---|
| 160 | **y=304** | 304 a 672 (368) e 688 a 1064 (376) |
| 240 | **y=384** | 384 a 712 (328) e 728 a 1064 (336) |

- Linha 1 = `piso8((1064 − S − 16) ÷ 2)`; linha 2 = o resto. No cartão de 240, 664 ÷ 2
  = 332 não é múltiplo de 8: use 328 e 336.
- Visual que ocupa as duas linhas (mapa, tabela alta): de `S` até 1064 (760 no
  cartão de 160).
- Ao mudar a altura do cartão de uma página, **redistribua os visuais abaixo na
  mesma passada** (script: classifique cada visual por seu y antigo em "alto",
  "linha 1" e "linha 2") e confira que nada sai da grade nem se sobrepõe.
- **Preenchimento interno do bloco** (`layout` com `selector id default`):
  `paddingIndividual false` e `paddingUniform 10L`. Com 0 o rótulo cola no topo.
- **Cartão com etiquetas de referência:** `visualContainerObjects.spacing.
  spaceAboveDivider` em **4** (16 consome a altura e corta o rótulo) e
  `label.position 'aboveValue'`.
- Largura e x iguais em todas as páginas (376 e 1528 no corpo; 16 e 1888 no
  Detalhe). Cartão deslocado 8 px dos visuais abaixo é defeito, não estilo.

- **Cartão largo de Grandes Números não leva subtítulo, com ou sem etiquetas de referência:
  só o título.** [regra do autor] Frase de conclusão não vai no subtítulo.
- **Cartão sem etiquetas de referência não comporta subtítulo com texto**
  [verificado a 168 px em um relatório, nov/2026; a 160 sobra ainda menos]: título e subtítulo consumiram a altura e cortaram rótulos e valores. Use
  só o título (instrução curta cabe nele) e o subtítulo desligado; se os valores
  ainda apertarem, reduza a fonte (20 pt funcionou). A auditoria por arquivo **não**
  acusa esse corte.

### Gerar o cartão de Grandes Números por script [verificado, Atlas Sales]
Em relatório gerado por código, o cartão de 240 vira uma função que recebe as famílias
(`base`, `rótulo`, `ícone`) e usa as medidas `<base> (AV|AA|Δ%|Δi|Δ Cor|Δi Cor)`: valor sem chamada, `(AA)` e
`(Δ%)` como etiquetas de referência, farol no detalhe, cor do número por `Δ Cor` e do farol por `Δi Cor`. Parta de um cartão
**salvo pelo Desktop**; `id` de cada etiqueta estável (uuid5 do nome) para o diff não mudar a
cada geração. Imagem do ícone com `imageAreaSize` ≈ 53 px ÷ largura do bloco (entre 10 e 20).

## Demais visuais: voltar ao tema [regra do autor]
Em gráficos, tabelas e matrizes, **Formatar visual → Geral → Redefinir para o
padrão** antes de ajustar: fundo e borda passam a vir do tema. No PBIR, somem
`background` e `border` de `visualContainerObjects`; a formatação específica do
visual permanece. [verificado]

**Segmentação dentro do corpo da página** (fora do painel de filtros): mesmo
contêiner dos cartões (fundo, borda, preenchimento), cabeçalho da segmentação
desligado e o nome do campo no título do visual. [regra do autor]

## Copiar formatação entre relatórios (pincel de formatação)
Confira sempre depois de colar [verificado]:
- Ícone e unidade por campo ficam presos ao **nome da medida de origem**
  (`selector.metadata`): não valem para outras medidas. Reconfigure por campo.
- O **texto alternativo** do relatório de origem vem junto: reescreva (procure o
  título antigo nos `visual.json`).
- Remova imagens registradas que ficaram sem uso.

## Ícone e fonte dos cartões [regra do autor]
- Ícones **coloridos, na técnica das cenas** (`icones_cena.py`, `imagens-e-icones.md`). Só o ícone de **uma cor**
  (`icones.py`) usa o cinza neutro quando o Accent é próximo da cor de um sentimento (matiz a ~15° de `good`,
  `neutral` ou `bad`).
- A **fonte do valor é a mesma em todas as páginas**: a maior em que o **pior valor real**
  de cada medida cabe no cartão mais apertado, com folga de cerca de 56 px por bloco.
- Rótulo que dá "…": nome mais curto **por extenso**, nunca abreviação com ponto.

## Ao mudar a lógica de um indicador, mude as referências do cartão [visto no Desktop, dez/2026]
Saldo no fim do período em vez de soma, por exemplo: as etiquetas de referência (AA, Δ, meta) do **mesmo cartão**
continuam com a lógica antiga se ninguém as refizer, e nenhuma checagem de arquivo acusa. Recalcule o valor e cada
referência pelos arquivos de origem (`conferir-numeros-na-fonte.md`) antes de entregar.

## Casas decimais [regra do autor]

**Uma casa decimal só em percentual (%) ou pontos percentuais (pp).** Moeda, dias, quantidade,
índice e múltiplo (×) saem sem casas ou com duas.

- **Exceção:** valor abreviado em mil, mi ou bi pode ter uma casa ("12,3 mil", "1,0 mi").
- Vale para `formatString` de medida e coluna, `FORMAT` em texto, SVG ou HTML e rótulo de visual.
  Coordenada de SVG não é formato de leitura.
- Na mesma cena ou visual, todo número da mesma grandeza usa o mesmo formato, **inclusive o rótulo
  do total**: "US$ 100,00" ao lado de "US$ 56,96", não um "100" solto.
- `bi-qa-documentacao/scripts/checar_medidas.py` confere o modelo (checagem 39). Precisão gravada
  no visual, formato dinâmico e funções do usuário ficam para a revisão na tela.

## Títulos e subtítulos

**Antes de gerar visuais por script, leia esta seção:** o erro mais caro foi escrever título
em todos os gráficos, que o autor precisou redefinir um a um. `auditar_visuais.py` lista cada
caso para decisão.

**Por que o automático é o padrão** [regra do autor]:
- o subtítulo automático acompanha o idioma do navegador de quem lê (a preposição "por" é
  traduzida); texto escrito à mão fica no idioma em que foi digitado;
- é mais fácil **renomear a coluna ou a medida na aplicação** (eixo, legenda, valores ou outro
  campo do visual, `displayName`) e deixar o título se montar sozinho do que manter um título
  escrito para cada gráfico.

**Exceção:** título-conclusão (`data-storytelling`) só **quando o autor pedir**.

| Visual | Título |
|---|---|
| Gráficos (barras, colunas, área, cascata, rosca, mapa) | **Padrão do Power BI**; não gravar título personalizado |
| Cartão / indicador | Personalizado (descreve o conjunto); em dica, ligado à medida de seleção |
| Tabela, matriz, árvore hierárquica | Personalizado, **modelado como gráfico**: título = o que é; subtítulo = "medidas por dimensões" |
| Navegação, botões, segmentações, cartão de última atualização | **Sem título** |
| Visual dentro de um "nicho" que o fundo já nomeia | **Sem título** |

- Subtítulo curto, para não quebrar em duas linhas: cite só as medidas
  principais ("Movimentado e Realizado por pessoa").
- **Nunca** `title.show = true` sem `text`: gera tabela/matriz sem nome. [verificado]
- Título ligado a medida: `text = { expr: { Measure: … } }`. [verificado]

## Mapa com latitude e longitude: título à mão [regra do autor, dez/2026]
O título automático lista todos os campos do visual e, num mapa com `Latitude` e `Longitude`, sai "Latitude, Longitude e
Prazo Médio". **Não tire a latitude e a longitude do mapa** (a UF ou a cidade poderia cair no lugar errado): escreva o título e o
subtítulo (a única exceção à regra do título automático), **sem latitude e longitude**: o título é a medida de tamanho
("Prazo Médio") e o subtítulo diz a localização e a legenda ("por UF e Região"). `auditar_visuais.py` pergunta por esses
títulos próprios; a resposta é manter.

## Visual com interação editada: dica de ajuda no cabeçalho [regra do autor, dez/2026]
Quando você desliga a interação (Formatar › Editar interações › Nenhum) para que um visual **não seja filtrado** por uma
segmentação ou por outro visual (o gráfico por ano que mostra todos os anos, a matriz de histórico), o leitor não tem como
saber e acha que o visual está errado. Avise **dentro do visual**: ligue o ícone de ajuda do cabeçalho
(Formatar visual › Geral › Ícones do cabeçalho › Dica de ajuda) com um texto curto que diga de onde ele não é filtrado:

| De onde não é filtrado | Texto de exemplo |
|---|---|
| Segmentação de data | "Mostra todos os anos; não é filtrado pelo Período." |
| Outra segmentação | "Não é filtrado pela segmentação Região." |
| Outro visual | "Não é filtrado pelo gráfico de Cor." |

No PBIR: `visualContainerObjects.visualHeader[0].properties` com `show` e `showTooltipButton` = `true`, e
`visualContainerObjects.visualHeaderTooltip[0].properties.text` com o texto entre aspas simples. [visto no Desktop, dez/2026: o
ícone "?" aparece no cabeçalho; não é título nem subtítulo, então a regra do título automático não é afetada.]
`auditar_visuais.py` **reprova** o visual que ignora uma segmentação sem a dica e **pergunta** quando quem ele ignora é outro
visual. O passeio guiado ganha um passo sobre isso (`tutorial-do-relatorio`). Se o Desktop salvar o relatório, confira o
`git diff`: ele pode reordenar medidas, renomear arquivos do modelo e mexer na câmera do mapa.

## Nome técnico no título automático [regra do autor, dez/2026]
O título automático lista os campos como estão no visual. Renomeie no visual os campos com nome técnico: "Cód. categoria"
vira "Código"; "Latitude" e "Longitude" só aparecem em mapa, que leva título à mão (seção acima). `auditar_visuais.py`
pergunta por esses nomes.

## Eixo com mês ou dia da semana: abreviado, renomeado no visual [regra do autor, dez/2026]
Quando mês ou dia da semana é **eixo**, use o nome abreviado (Jan a Dez, Seg a Dom): por extenso fica inclinado e rouba
altura do gráfico. A coluna abreviada (`Mês (Abreviado)`, `Dia da Semana (Abreviado)`) fica no Calendário, ordenada pela
coluna numérica (`sortByColumn`). No visual, **renomeie só ali** (`displayName` "Mês" ou "Dia da Semana", `nativeQueryRef`
igual à coluna) para o subtítulo automático dizer "por Mês" e não "por Mês (Abreviado)". O campo do modelo mantém o nome.

## Rótulos de campo no visual
- O visual mostra o nome mais curto que o contexto permite (princípio em
  `bi-nomenclatura`, seção 6): sem sufixos técnicos ("Ano/Mês (Abreviado)" →
  "Ano/Mês"), sem "Nome do/da" ("Nome da UF" → "UF"), sem a entidade que o
  visual ou a página já dizem ("Latitude do Município" → "Latitude" no mapa;
  "Cidade do Cliente" → "Cidade" no Detalhe do Cliente; "Ano do Calendário" →
  "Ano") e sem o nome da medida repetido sob o título ("Faturado (AV)" → "AV").
- Não encurte quando duas entidades dividem o visual ("Cidade do Cliente" ao
  lado de "Cidade da Loja") ou quando o nome curto colide com outro campo.
- Faça no visual: na projeção, `displayName` **e** `nativeQueryRef`; `queryRef`
  não muda; não renomeie a coluna no modelo. [verificado]
- Não sobrescreva `displayName` que o autor já definiu.

## Teste antes de entregar
Estimar (não adivinhar) largura de rótulos e valores e altura por linha; dizer
ao usuário que o render não foi visto; pedir captura de tela.
