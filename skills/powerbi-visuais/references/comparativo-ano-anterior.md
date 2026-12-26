# Comparativo com o ano anterior: medidas e cartão

Padrão do Finanças e do Vendas, confirmado no Desktop. **[verificado]** =
renderizou e foi gravado pelo Desktop. Nomes seguem `bi-nomenclatura`, seção 5
(`(AV)`, `(AA)`, `(Δ)`, `(Δ%)`, `(Δi)`).

**Fonte única da regra de cálculo.** Outras skills apontam para este arquivo; se
um exemplo divergir, vale o que está aqui.

## Família de medidas (por medida-base `X`)
| Medida | DAX | Observação |
|---|---|---|
| `X (AV)` | a própria medida-base, explícita | pasta de exibição `X Δ` |
| `X (AA)` | `CALCULATE ( [X (AV)], SAMEPERIODLASTYEAR ( 'Calendário'[Data] ) )` | exige a tabela de datas marcada |
| `X (Δ)` | `IF ( NOT ISBLANK ( vAV ) && NOT ISBLANK ( vAA ), vAV - vAA )` | **guarda**: sem os dois períodos não há variação (evita −100% nas pontas da série) |
| `X (Δ%)` | `DIVIDE ( [X (Δ)], ABS ( [X (AA)] ) )` | `ABS` mantém o sinal coerente com base negativa |
| `X (Δi)` | `SWITCH ( TRUE (), ISBLANK ( vDelta ), BLANK (), vDelta > 0, "▲", vDelta = 0, "⚊", "▼" )` | seta pelo sinal do **Δ absoluto**, não do Δ%, que pode inverter com base negativa |
| `X (Δ Cor)` | mesmo `SWITCH`, devolvendo o hex do sentimento do tema (positivo, neutro, negativo) | cor do **número**, por formatação condicional; `BLANK()` mantém a cor padrão |
| `X (Δi Cor)` | `SWITCH ( TRUE (), ISBLANK ( vDelta ), BLANK (), vDelta = 0, "#C98A00", [X (Δ Cor)] )` | cor do **farol**: a mesma do número, com um ouro mais vivo no traço de estável |

- Formatos: moeda `"R$"\ #,0;("R$"\ #,0);"R$"\ #,0` com
  `annotation PBI_FormatHint = {"currencyCulture":"pt-BR"}`; Δ%
  `#,0.00%;(#,0.00%);#,0.00%` (negativo entre parênteses).
- `(Δi)`, `(Δ Cor)` e `(Δi Cor)` são texto: `formatString: @`.
- O Performance Comercial usa 🟩 🟥 🟨 ⬜ e `Δ%` sem `ABS`; a convenção da casa é a
  acima (▲ ⚊ ▼ e `ABS`).

## Farol: a seta segue o número, a cor julga [regra do autor, dez/2026]
| Situação | Sinal | Cor (sentimento do tema) |
|---|---|---|
| Subiu, e é bom | ▲ | positivo |
| Caiu, e é ruim | ▼ | negativo |
| Subiu, e é ruim (menor é melhor) | ▲ | negativo |
| Caiu, e é bom (menor é melhor) | ▼ | positivo |
| Estável | ⚊ (U+268A) | ouro `#C98A00` no traço; o número ao lado em tom mais escuro (ex.: `#8A6A00`), legível em corpo pequeno |

- **Por quê:** ✔️ ⚠️ ❗ dizem se o **dado** está em dia e ficam só na `Última Atualização`. Repetidos no
  cartão, o leitor vê dois faróis iguais que respondem a perguntas diferentes; ⚠️ ainda faz o estável
  parecer alerta.
- **São caracteres de texto, sem fundo:** a cor vem da fonte. Emoji não obedece à cor, e só existem 🔺 e 🔻,
  os dois vermelhos.
- **Traço:** no cartão do Desktop, ▬ sai como bloco, `—`, `–` e ━ saem finos, ► sai deformado e o "menos"
  de emoji pode ganhar cor própria fora do Desktop. O ⚊ saiu com espessura média e na altura do número.
  [verificado no Desktop, dez/2026; celular e navegador ainda não conferidos]
- **Limite:** em "menor é melhor", só a cor diz se a mudança é boa. Escreva isso no texto alternativo ou na Dica.
- Relatório já aprovado com o farol antigo pode ficar: troque só se o autor pedir.

## Código de referência
Exemplo com `Faturado`, para indicador em que **maior é melhor** (`(AA)` no modo
clássico; no modo calendário, ver `calendario-inteligencia-tempo`).

```dax
Faturado (AV) = SUM ( 'Vendas'[Valor da Venda] )

Faturado (AA) =
CALCULATE ( [Faturado (AV)], SAMEPERIODLASTYEAR ( 'Calendário'[Data] ) )

Faturado (Δ) =
VAR vAV = [Faturado (AV)]
VAR vAA = [Faturado (AA)]
RETURN
    IF ( NOT ISBLANK ( vAV ) && NOT ISBLANK ( vAA ), vAV - vAA )

Faturado (Δ%) = DIVIDE ( [Faturado (Δ)], ABS ( [Faturado (AA)] ) )

Faturado (Δi) =
VAR vDelta = [Faturado (Δ)]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( vDelta ), BLANK (),
        vDelta > 0, "▲",
        vDelta = 0, "⚊",
        "▼"
    )
```

## Casos de teste
Valores esperados pela regra (maior é melhor). Zero é valor; em branco é ausência.

| Caso | AV | AA | Δ | Δ% | Δi |
|---|---|---|---|---|---|
| Sem valor atual | em branco | 100 | em branco | em branco | em branco |
| Sem ano anterior | 100 | em branco | em branco | em branco | em branco |
| Base zero | 100 | 0 | 100 | em branco | ▲ |
| Base negativa | -50 | -100 | 50 | 50% | ▲ |
| Sem variação | 100 | 100 | 0 | 0% | ⚊ |

## Cartão único com AA e Δ% (`cardVisual`, altura 240) [verificado]
Uma faixa de "Grandes Números" com várias medidas, cada uma com o comparativo
embaixo (valor do ano anterior e variação com farol).
- Em cada medida: `referenceLabel` com `(AA)` (order 0) e `(Δ%)` (order 1);
  `referenceLabelTitle` com texto "AA" e "Δ%"; `referenceLabelDetail` com
  `detailValue = (Δi)` e `detailFontColor =` medida `(Δi Cor)`; o número
  (`referenceLabelValue`, `valueFontColor`) usa `(Δ Cor)`;
  `cardCalloutArea.show = false` na medida principal; `label.position =
  'aboveValue'`; `accentBar` na cor 3 do tema; `divider`.
- Título "Indicadores do período" no contêiner, preenchimento 14/16/16/16 e
  `cellPadding 16` (ver `cartoes-e-titulos.md`).
- **Copie o objeto de um cartão que o Desktop já salvou**: escrever do zero
  erra enums e posições.
- Visual de apoio, mesma família: matriz Ano > Mês com `(AV)`, `(AA)`, `(Δ)`,
  `(Δ%)` e `(Δi)` (largura 592) e a sazonal Ano × Mês (920).

## Ícones no cartão
Ver `imagens-e-icones.md`.

## Armadilhas e variações [nov/2026]

- **`Δ` não vale em nome de variável DAX.** `VAR vΔ = ...` dá "Token inválido"
  (o erro aponta a posição do `Δ`), e o Desktop, ao abrir, remove dos visuais as
  formatações que apontavam para a medida inválida (cor do Δ% do cartão). Use
  `vDelta`. O **nome da medida** pode ter `Δ` (`'Faturamento (Δ)'`); só o
  identificador de variável não pode.
- **Medida de fluxo do período** (contratados, demitidos: contam eventos entre duas
  datas) não usa `SAMEPERIODLASTYEAR`. Desloque as duas pontas do período com
  `EDATE` e ignore o filtro do calendário:

  ```dax
  Contratados (AA) =
  VAR vInicio  = MIN ( 'Calendário'[Data Referência] )
  VAR vTermino = MAX ( 'Calendário'[Data Referência] )
  RETURN
      IF ( NOT ISBLANK ( vInicio ) && NOT ISBLANK ( vTermino ),
           CALCULATE ( [Colaboradores],
                       REMOVEFILTERS ( 'Calendário' ),
                       'Colaborador'[Entrada] >= EDATE ( vInicio, -12 ),
                       'Colaborador'[Entrada] <= EDATE ( vTermino, -12 ) ) )
  ```
  O `IF` protege a linha "(Em branco)" que o calendário ganha com datas de saída
  em branco. Medida de **estoque** (headcount no fim do período) usa a data de
  fechamento deslocada, não o intervalo.
- **"Menor é melhor"** (demitidos, prazo de entrega, atraso): a seta **não**
  muda (▲ quando sobe) e só a cor se inverte. `(Δ Cor)`: positivo vira a cor negativa
  do tema, e `(Δi Cor)` acompanha. A descrição `///` diz que a subida é ruim.
- **Contagem simples não leva Δ%** quando a base é zero: `DIVIDE` e `ABS` na
  base já devolvem vazio.
- Teste os dois lados: com a segmentação de data em "Este ano", `(AA)` precisa
  devolver o mesmo período do ano anterior (confira contra um filtro manual).

## Ano corrente incompleto: `SAMEPERIODLASTYEAR` não serve [visto no Desktop, Codex, dez/2026]
Com o calendário terminando antes do fim do ano, `SAMEPERIODLASTYEAR` devolve o **último ano completo** (datas finais diferentes nos
dois anos) e a comparação deixa de ser "mesmas datas". Desloque as datas selecionadas e reaplique com `TREATAS`:

```dax
Faturamento (AA) =
VAR vDatas   = VALUES ( 'Calendário'[Data] )
VAR vBase    = SELECTCOLUMNS ( vDatas, "Anterior", EDATE ( 'Calendário'[Data], -12 ) )
VAR vBissexto = FILTER ( vDatas, MONTH ( 'Calendário'[Data] ) = 2 && DAY ( 'Calendário'[Data] ) = 28
                    && DAY ( EOMONTH ( 'Calendário'[Data], -12 ) ) = 29 && CONTAINS ( vDatas, 'Calendário'[Data], 'Calendário'[Data] - 1 ) )
VAR vDias    = UNION ( vBase, SELECTCOLUMNS ( vBissexto, "Anterior", EOMONTH ( 'Calendário'[Data], -12 ) ) )
RETURN CALCULATE ( [Faturamento (AV)], REMOVEFILTERS ( 'Calendário' ), TREATAS ( vDias, 'Calendário'[Data] ) )
```
Confira fevereiro quando o ano anterior é bissexto (o 29/02 entra quando os dois últimos dias de fevereiro estão selecionados) e compare o total com o do intervalo anterior filtrado à mão.
Vale também para o cartão do `Prazo Médio` e outros "menor é melhor": a cor se inverte (`Δ < 0` é bom), a seta não.
