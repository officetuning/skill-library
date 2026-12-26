# Visuais gerados por medida DAX (SVG e HTML)

Técnica avançada, depois de esgotar o nativo: sparkline dentro de célula, barra
de progresso em cartão, landing page no topo do relatório.

**Regra da casa:** visual nativo primeiro para análise. Se formatação condicional ou KPI
nativo resolvem, use o nativo: é mais leve, mais acessível e sem risco de locale.
**Exceção que é o padrão:** cena de storytelling em que posição, preenchimento ou quantidade
mudam com o filtro é SVG por medida (`data-storytelling`;
exemplo completo em `references/cena-svg-exemplo.md`).

---

## A. Imagem SVG por medida

Medida que retorna um data URI (`data:image/svg+xml;utf8,<svg>...</svg>`),
exibida em tabela, matriz, cartão ou botão com **Categoria de Dados = URL da
Imagem** (Ferramentas de Medida → Categoria de dados).

**Usos:** cena de storytelling, sparkline por linha, barra de progresso, bullet chart,
semáforo com forma que o ícone nativo não tem.

No **cartão**, a seção *Image* aceita a medida como origem, e o estado *Hover* aceita outra
medida (variação ao passar o mouse).
[Visual de cartão](https://learn.microsoft.com/power-bi/visuals/power-bi-visualization-card)

### ⚠️ Armadilha 1 — locale pt-BR

`FORMAT()` e a conversão implícita respeitam a localidade. Em pt-BR sai vírgula
decimal, e atributos de SVG (`width`, `x`, `d`, `points`) **exigem ponto**. Um
`width='62,3'` quebra a imagem em silêncio. Force o ponto sempre. O exemplo de cartão da
Microsoft usa `FORMAT` sem essa troca num modelo `en-US`: copiado para um modelo em pt-BR,
ajuste antes.

```dax
-- ❌ Risco em pt-BR: pode gerar width='62,3'
Barra Progresso (RISCO) =
VAR vPercentual = DIVIDE ( [Receita Realizada], [Meta Receita] )
VAR vLargura = vPercentual * 200
RETURN
    "data:image/svg+xml;utf8,"
        & "<svg xmlns='http://www.w3.org/2000/svg' width='200' height='20'>"
        & "<rect width='200' height='20' fill='%23E5E7EB'/>"
        & "<rect width='" & vLargura & "' height='20' fill='%232B579A'/>"
        & "</svg>"

-- ✔️ Correto: ponto forçado e largura limitada a 0–200
Barra Progresso =
VAR vPercentual = DIVIDE ( [Receita Realizada], [Meta Receita], 0 )
VAR vLargura = MIN ( MAX ( vPercentual, 0 ), 1 ) * 200
VAR vLarguraTexto = SUBSTITUTE ( FORMAT ( vLargura, "0.00" ), ",", "." )
RETURN
    "data:image/svg+xml;utf8,"
        & "<svg xmlns='http://www.w3.org/2000/svg' width='200' height='20'>"
        & "<rect width='200' height='20' rx='3' fill='%23E5E7EB'/>"
        & "<rect width='" & vLarguraTexto & "' height='20' rx='3' fill='%232B579A'/>"
        & "</svg>"
```

### ⚠️ Armadilha 2 — caracteres reservados de URL

`#`, `%`, `<`, `>` e `"` quebram o data URI. Use aspas simples nos atributos e
`%23` no lugar de `#` nas cores (como acima). **Ordem do escape: `%` primeiro (`%25`) e `#` depois (`%23`)**;
a ordem inversa transforma `%23` em `%2523`.
**Desenho todo preto** costuma ser um `%` cru em outro ponto do texto: o data URI deixa de ser
decodificado e nenhum `%23` vira `#` **[verificado, visual de imagem]**. Corrija o `%`; a auditoria do
relatório acusa. Vale para todo texto que entra no SVG, inclusive o
que sai de `IF` e `SWITCH` (cores condicionais) e de `FORMAT(x, "0%")`. O `%` montado em tempo de
execução, `UNICHAR(37) & " dos casos"`, também quebra: a conferência do código não o enxerga a olho,
mas o `checar_svg.py` trata `UNICHAR(37)` como `%` e acusa. A saída é
`SUBSTITUTE ( texto, UNICHAR ( 37 ), UNICHAR ( 37 ) & "25" )` **[visto no Desktop, dez/2026]**. O limite de caracteres do
Power BI conta o **resultado calculado**, não o código da medida: código bem maior que o limite
pode devolver um resultado abaixo dele e funcionar; meça o resultado. **[testado e visto no Desktop,
dez/2026]** Alternativa mais robusta e mais
trabalhosa em DAX: `data:image/svg+xml;base64,` (numa **coluna de imagem** de tabela ele ficou em
branco no Desktop 2.160; como ícone condicional apareceu: ver `icones-formatacao-condicional.md`).

### Sparkline 12 meses

Pressupõe `[Índice Mês]` (1 a 12 na janela) e `[Receita Máxima (12M)]`.

```dax
Sparkline 12M =
VAR vMaximo = [Receita Máxima (12M)]
VAR vPontos =
    CONCATENATEX (
        VALUES ( 'Calendário'[Mês e Ano] ),
        VAR vX = ( [Índice Mês] - 1 ) * 15
        VAR vY = 40 - DIVIDE ( [Receita], vMaximo, 0 ) * 40
        RETURN
            SUBSTITUTE ( FORMAT ( vX, "0.0" ), ",", "." ) & ","
                & SUBSTITUTE ( FORMAT ( vY, "0.0" ), ",", "." ),
        " ",
        'Calendário'[Mês e Ano], ASC
    )
RETURN
    "data:image/svg+xml;utf8,"
        & "<svg xmlns='http://www.w3.org/2000/svg' width='165' height='40'>"
        & "<polyline points='" & vPontos & "' fill='none' stroke='%232B579A' stroke-width='2'/>"
        & "</svg>"
```

⚠️ Ordene por uma coluna que ordene de fato no tempo. Se `Mês e Ano` for texto
("jan/2026"), use a coluna numérica de ordenação no argumento de ordem.

### ⚠️ Armadilha 3 — medida de imagem vazia vira bloco cinza [verificado, dez/2026]

Se a medida devolve `BLANK()` (o filtro não deixou dado), o visual `image` ligado a ela não fica vazio:
mostra um bloco cinza com o texto "Selecionar Imagem no painel de formato em Estilo". Em cartão ou matriz
o mesmo `BLANK()` simplesmente não desenha nada, então o erro só aparece no visual Imagem. Embrulhe o
corpo da medida e devolva um SVG de aviso:

```dax
VAR vCena = <o SVG, que fica BLANK() sem dado>
RETURN COALESCE ( vCena, "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='320' height='60'><text x='8' y='34' font-family='Segoe UI' font-size='14' fill='%23475569'>Sem dados para o filtro atual</text></svg>" )
```

### ⚠️ Armadilha 3b — fundo opaco no SVG encobre a moldura do visual [visto no Desktop, dez/2026]

O visual `image` tem duas camadas independentes: o **contêiner** (fundo e fronteira do tema) e o **SVG**.
Um `<rect>` opaco em toda a área da cena pinta por cima do fundo do contêiner e a moldura igual à dos outros
visuais some, mesmo com o fundo e a fronteira ligados. Regra:
- cena **clara**: base transparente (sem `<rect>` de fundo), inclusive no SVG de "sem dados", e o contêiner com
  fundo e fronteira do tema, como os demais visuais;
- cena **escura** (painel colorido de propósito): o painel faz parte do desenho; mantenha a fronteira nativa
  do contêiner ligada e o fundo dele desligado (a auditoria pergunta [decidir] quando o fundo está desligado);
- a auditoria acusa cena (imagem por medida de 400 px ou mais) com a **borda** desligada;
- ao trocar visuais sobrepostos por uma imagem dinâmica, **não** desligue fundo e fronteira do contêiner para
  "limpar" o visual: a moldura é do contêiner, a ilustração é do SVG.

### ⚠️ Armadilha 4 — rótulo "mil" em valor pequeno [verificado, dez/2026]

`FORMAT ( v / 1000, "#,0" ) & " mil"` arredonda tudo abaixo de 500 para "0 mil" (e 700 para "1 mil"): ao lado de
um rótulo de queda ou de total parece que não houve venda. Só abrevie quando couber, e some `+ 0` nos
acumulados para o `BLANK()` virar "0":

```dax
IF ( ABS ( vValor ) >= 1000, FORMAT ( vValor / 1000, "#,0" ) & " mil", FORMAT ( vValor, "#,0" ) )
```

Para o formato do próprio campo (cartão, eixo), use a função `Formato.Escala` (skill `dax-udf`), que já
escolhe a faixa pelo valor arredondado.

### Checklist SVG
- [ ] Categoria de Dados = URL da Imagem
- [ ] Todo número em atributo passou por `SUBSTITUTE(..., ",", ".")`
- [ ] `#` escapado como `%23`
- [ ] Testado com o relatório em pt-BR, não só na sua máquina
- [ ] Testado com nulo e zero (e, no visual Imagem, com o filtro que deixa a medida vazia: Armadilha 3)
- [ ] Rótulo abreviado ("mil") testado com valor abaixo de 1.000 (Armadilha 4)
- [ ] Custo avaliado: SVG por linha em tabela com mais de ~1.000 linhas visíveis pesa
- [ ] Tamanho conferido (`EVALUATE ROW ( "Tamanho", LEN ( [Medida] ) )`) abaixo de 32.766
- [ ] Texto alternativo e versão legível dos dados na página
- [ ] `checar_svg.py` sem erros (skill `bi-qa-documentacao`)

[Categoria de dados URL da Imagem](https://learn.microsoft.com/pt-br/power-bi/create-reports/desktop-image-title-column) ·
[Especificação SVG (W3C)](https://www.w3.org/TR/SVG2/) ·
[Visual de imagem](https://learn.microsoft.com/power-bi/visuals/power-bi-visualization-image-visual) ·
[Funções DAX do usuário](https://learn.microsoft.com/dax/best-practices/dax-user-defined-functions)

---

### Infográfico inteiro num visual de imagem [verificado]
- Visual `image` com `objects.image` em `sourceType 'imageData'` e `sourceField` =
  medida `dataCategory: ImageUrl`. A imagem reage aos filtros da página; não tem dica.
- **A cena responde, mas não comanda.** Ao clicar em um gráfico, ela age como um cartão (mostra só o item), não como
  um gráfico nativo (que destaca e esmaece). Clicar na cena não filtra nem abre drill: diga isso no passeio e no manual,
  e deixe um gráfico nativo na página para quem quer filtrar [regra do autor, dez/2026].
- No data URI, **`%` vira `%25`** (inclusive em textos como "131% do ritmo"); acento e
  símbolos como ▲ funcionam em `utf8`.
- **Texto alternativo por medida** (`general.altText.expr.Measure`) com os mesmos
  números da imagem.
- Trate os estados: sem realizado, sem meta, acima de 100%, filtro que zera a meta.
- Desenho repetido (personagem, ícone) sai de **um módulo gerador**, usado no esboço e
  na medida. Para conferir sem abrir o Desktop, extraia as cadeias da própria medida e
  renderize no Edge.

### Muitas formas iguais: um `<path>` por cor, não um elemento por forma [verificado, Atlas Sales]
Calendário de calor com um `<rect>` por dia (365 elementos) estoura o limite de tamanho. Agrupe
os quadrados **por nível de cor** e desenhe cada nível num único `<path>`, com um quadrado por
comando relativo: `M x y h20v20h-20z`, concatenados com `CONCATENATEX ( ..., "" )`. A grade
cinza de fundo é outro `<path>` com todos os dias; o nível 0 ("sem vendas") é um terceiro.
Os cinco níveis saem de quintis (`PERCENTILEX.INC` em 0,2/0,4/0,6/0,8 do faturado dos dias
com venda) e marcadores de evento (`<circle>`) entram por cima.

**Posto sem empate:** em ranking que alimenta curva acumulada (curva ABC), dois itens com o
mesmo valor recebem o mesmo `RANKX` e o acumulado deixa de ser monótono. Desempate pela chave:
`RANKX ( t, [@V] + 'Dim'[Chave] / 1000000 )`.

### Testar e pré-visualizar
Fluxo de autoria com conversor, teste no motor em três contextos e navegador com perfil isolado:
`cena-svg-exemplo.md` ("Autoria com conversor e teste no motor"). `PERCENTILEX.INC` e `MEDIANX` com
vazios na coluna: filtre os vazios antes (`powerbi-boas-praticas/references/medidas-para-visuais.md`).

### Reuso: funções DAX do usuário
Peça usada em **duas ou mais medidas** vira função (`Svg.Peca`; nível de compatibilidade
1702, disponibilidade geral em jun/2026; skill `dax-udf`). Cena única fica numa medida só, e a
peça repetida dentro dela (roda, árvore) é desenhada uma vez numa `VAR` e posicionada com
`<g transform>`.

A [DaxLib.SVG](https://github.com/EvaluationContext/daxlib.svg) (licença MIT) traz funções
prontas para formas e mini-gráficos; é dependência **opcional**. A versão 2.0.0 tem mudanças
incompatíveis com a 1.x (ordem dos parâmetros): confira antes de atualizar.

### Tamanho do resultado
Mantenha a imagem **abaixo de 32.766 caracteres**. É precaução da casa: o
[limite publicado em 2019](https://blog.crossjoin.co.uk/2019/05/17/maximum-length-text-value-power-bi/)
vale para texto **carregado no modelo**, que é cortado sem aviso; para medida exibida em
visual ele não está confirmado.

### Acessibilidade da cena
Texto alternativo em duas partes
([imagens complexas, W3C](https://www.w3.org/WAI/tutorials/images/complex/)):
1. **curto**, no texto alternativo do visual, por medida: identifica a cena e traz os números;
2. **longo**, os mesmos dados legíveis na própria página (cartão, tabela ou gráfico nativo).

## B. HTML por medida (visual de terceiros)

Um visual do AppSource (ex.: "HTML Content") renderiza a string HTML/CSS da
medida. **Não executa JavaScript**: só HTML e CSS inline. Não há página oficial
Microsoft para esse visual; consulte a documentação do visual escolhido no
[AppSource](https://appsource.microsoft.com/pt-br/marketplace/apps?product=power-bi-visuals).

**Usos:** hero card no topo, grid "bento" de KPIs, calendário de calor,
narrativa condicional determinística.

### ⚠️ HTML aparece como texto cru
1. O visual é o de HTML, não um Cartão comum?
2. A medida está no campo certo do visual?
3. Há aspas duplas quebrando a string DAX?

### Narrativa condicional

```dax
Narrativa Meta HTML =
VAR vPercentual = DIVIDE ( [Receita Realizada], [Meta Receita] )
VAR vCor =
    SWITCH ( TRUE (), vPercentual >= 1, "#27AE60", vPercentual >= 0.9, "#F4A321", "#C0392B" )
VAR vTexto =
    SWITCH ( TRUE (), vPercentual >= 1, "Meta batida", vPercentual >= 0.9, "Perto da meta", "Abaixo da meta" )
RETURN
    "<div style='font-family:Segoe UI;padding:12px;'>"
        & "<span style='color:" & vCor & ";font-size:24px;font-weight:600;'>"
        & FORMAT ( vPercentual, "0%" )
        & "</span><br/>"
        & "<span style='color:#6B7280;font-size:13px;'>" & vTexto & "</span>"
        & "</div>"
```

Regra de design: se o layout pede mais de ~15 linhas de CSS inline, uma página
com visuais nativos em grade provavelmente resolve melhor.

---

## Quando NÃO usar SVG/HTML
- KPI, cartão ou formatação condicional nativos já resolvem.
- Tabela ou matriz com muitas linhas visíveis.
- O time que mantém não lê DAX concatenado com string.
- Não dá para oferecer o texto alternativo e a versão legível dos dados: o leitor de tela
  não lê o conteúdo desenhado na imagem.
