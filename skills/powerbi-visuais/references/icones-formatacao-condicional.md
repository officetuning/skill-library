# Ícones nativos por formatação condicional

**Onde servem:** só em **tabela e matriz**. Cartões e gráficos **não** aceitam os ícones nativos
[regra do autor]; neles use o farol em texto `(Δi)` (✔️ ⚠️ ❗) e a cor `(Δ Cor)`
(`comparativo-ano-anterior.md`), que continuam sendo o padrão da casa.

## Como funciona
A medida devolve o **nome do ícone como texto**; em Formatação condicional › Ícones, formato
**Valor do campo**. Não precisa de tabela de apoio no modelo.

```dax
/// Ícone da variação contra o ano anterior (tabela e matriz).
Faturado (Ícone) =
VAR vDelta = [Faturado (Δ)]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( vDelta ), BLANK (),      -- sem comparação: sem ícone
        vDelta < 0, "TriangleLow",
        vDelta = 0, "TriangleMedium",
        "TriangleHigh"
    )
```

- Medida de texto: `formatString: @`.
- **Menor é melhor** (despesa, prazo, devolução): a seta segue o sentido e a cor segue o julgamento:
  `ColoredArrowUpRed` quando sobe, `ColoredArrowDownGreen` quando desce.
- Nome que não existe sai **em branco**, sem erro: confira a grafia na tela. **[verificado]**
- Não dependa só da cor: prefira conjuntos que mudam a forma (triângulo, marca, X).
- Um recurso por coluna: ícone, fundo e barra juntos poluem.

## No PBIR (tabela e matriz)
Em `visual.objects.values`, um item por coluna com ícone. `metadata` é o `queryRef` da coluna;
`IconOnly` mostra só o ícone (`Before` e `After` mantêm o valor). **[verificado]**

```json
{
  "properties": {
    "icon": {
      "kind": "Icon",
      "layout": { "expr": { "Literal": { "Value": "'IconOnly'" } } },
      "verticalAlignment": { "expr": { "Literal": { "Value": "'Middle'" } } },
      "value": { "expr": { "Measure": { "Expression": { "SourceRef": { "Entity": "Vendas" } }, "Property": "Faturado (Ícone)" } } }
    }
  },
  "selector": {
    "data": [ { "dataViewWildcard": { "matchingOption": 0 } } ],
    "metadata": "Vendas.Faturado (Ícone)"
  }
}
```

## Imagem como ícone: URL ou base64 (tabela e matriz)
No mesmo **Valor do campo**, a medida pode devolver uma imagem em vez do nome do ícone. O JSON do
PBIR é o mesmo. Isto vale para o ícone da formatação condicional; coluna de imagem, visual `image`
e imagem em cartão estão em `imagens-e-icones.md`.

| A medida devolve | Como ícone | Na coluna de imagem (`ImageUrl`) |
|---|---|---|
| `data:image/svg+xml;utf8,<svg …>` (cor com `%23`) | aparece **[verificado]** | aparece **[verificado]** |
| `data:image/svg+xml;base64,…` | aparece **[verificado]** | **ficou em branco** **[verificado]** |
| `data:image/png;base64,…` | aparece **[verificado]** | aparece **[verificado]** |
| endereço `https://…` (BMP, JPG, GIF, PNG, SVG; acesso anônimo) | [documentação da Microsoft; não testado] | [documentação] |

- Como ícone, funcionou **com e sem** `dataCategory: ImageUrl` na medida; a coluna de imagem
  continua exigindo a categoria.
- Imagem quebrada sai **em branco, sem erro**.
- O ícone fica pequeno (cerca de 16 px na captura): desenhe forma simples.
- **Base64 carregado numa coluna é cortado em 32.766 caracteres, sem aviso:** um PNG de 44.642
  chegou ao modelo com 32.766 e apareceu incompleto. **[verificado]** Confira com `LEN` e reduza a
  imagem antes de converter.
- Testado no Power BI Desktop 2.160, com medida `SELECTEDVALUE` sobre coluna carregada por M.

## Cor pelo nome do tema
Medida de cor (fundo ou fonte, também **Valor do campo**) pode devolver `"good"`, `"neutral"` ou
`"bad"`: a cor acompanha o tema, sem Hexa. [documentação da Microsoft; não conferido na tela]

## Nomes
Os 69 nomes abaixo foram vistos numa tabela no Power BI Desktop 2.160. **[verificado]**

### Formas

| Nome | Aparece como |
|---|---|
| `SignLow` | Losango vermelho |
| `SignMedium` | Triângulo amarelo |
| `CircleHigh` | Círculo verde |
| `CircleMedium` | Círculo amarelo |
| `CircleLow` | Círculo vermelho |
| `4CircleLow` | Círculo preto |
| `CircleMedium1` | Círculo cinza |
| `4CircleMedium2` | Círculo rosa |

### Preenchimento (pizza)

| Nome | Aparece como |
|---|---|
| `CircleEmpty` | Gráfico de pizza vazio |
| `Circle25` | Gráfico de pizza com um quarto preenchido |
| `CircleHalf` | Gráfico de pizza com dois quartos preenchidos |
| `Circle75` | Gráfico de pizza com três quartos preenchidos |
| `CircleFilled` | Gráfico de pizza completo |

### Semáforos

| Nome | Aparece como |
|---|---|
| `TrafficLow` | Semáforo vermelho com bordas escuras |
| `TrafficMedium` | Semáforo amarelo com bordas escuras |
| `TrafficHigh` | Semáforo verde com bordas escuras |
| `TrafficBlackRimmed` | Semáforo cinza com bordas escuras |
| `TrafficLowLight` | Semáforo vermelho com bordas claras |
| `TrafficMediumLight` | Semáforo amarelo com bordas claras |
| `TrafficHighLight` | Semáforo verde com bordas claras |
| `TrafficBlackRimmedLight` | Semáforo cinza com bordas claras |

### Setas

| Nome | Aparece como |
|---|---|
| `ColoredArrowDown` | Seta vermelha para baixo |
| `ColoredArrowDownRight` | Seta amarela oblíqua para baixo |
| `ColoredArrowRight` | Seta lateral amarela |
| `ColoredArrowUpRight` | Seta amarela oblíqua para cima |
| `ColoredArrowUp` | Seta verde para cima |
| `ColoredArrowUpRed` | Seta para cima vermelha |
| `ColoredArrowDownGreen` | Seta para baixo verde |
| `GreyArrowDown` | Seta cinza para baixo |
| `GreyArrowDownRight` | Seta cinza oblíqua para baixo |
| `GreyArrowRight` | Seta cinza lateral |
| `GreyArrowUpRight` | Seta cinza oblíqua para cima |
| `GreyArrowUp` | Seta cinza para cima |

### Sinalizadores

| Nome | Aparece como |
|---|---|
| `FlagLow` | Sinalizador vermelho |
| `FlagMedium` | Sinalizador amarelo |
| `FlagHigh` | Sinalizador verde |
| `FlagBlack` | Sinalizador preto |

### Símbolos

| Nome | Aparece como |
|---|---|
| `SymbolLow` | X Vermelho |
| `SymbolMedium` | Ponto de exclamação amarelo |
| `SymbolHigh` | Marca de seleção verde |
| `CircleSymbolLow` | X em um círculo vermelho |
| `CircleSymbolMedium` | Ponto de exclamação em um círculo amarelo |
| `CircleSymbolHigh` | Marca de seleção em um círculo verde |

### Estrelas

| Nome | Aparece como |
|---|---|
| `StarLow` | Estrela vazia |
| `StarMedium` | Estrela semipreenchida |
| `StarHigh` | Estrela preenchida |
| `StarMediumLight` | Estrela com metade dourada |
| `StarHighLight` | Estrela dourada |

### Triângulos

| Nome | Aparece como |
|---|---|
| `TriangleLow` | Triângulo vermelho para baixo |
| `TriangleMedium` | Traço amarelo |
| `TriangleHigh` | Triângulo verde para cima |

### Barras de sinal

| Nome | Aparece como |
|---|---|
| `SignalBarEmpty` | Medidor de sinal sem barras preenchidas |
| `SignalBarLow` | Medidor de sinal com uma barra preenchida em cinza |
| `SignalBarMedium` | Medidor de sinal com duas barras preenchidas em cinza |
| `SignalBarMedium2` | Medidor de sinal com três barras preenchidas em cinza |
| `SignalBarFull` | Medidor de sinal com quatro barras preenchidas em cinza |
| `SignalBarLowColored` | Medidor de sinal com uma barra preenchida em azul |
| `SignalBarMediumColored` | Medidor de sinal com duas barras preenchidas em azul |
| `SignalBarMedium2Colored` | Medidor de sinal com três barras preenchidas em azul |
| `SignalBarFullColored` | Medidor de sinal com quatro barras preenchidas em azul |

### Quadrantes

| Nome | Aparece como |
|---|---|
| `QuadrantEmpty` | Caixa vazia |
| `Quadrant25` | Caixa com um quadrante preenchido em cinza |
| `Quadrant50` | Caixa com dois quadrantes preenchidos em cinza |
| `Quadrant75` | Caixa com três quadrantes preenchidos em cinza |
| `QuadrantFull` | Caixa com quatro quadrantes preenchidos em cinza |
| `Quadrant25Colored` | Caixa com um quadrante preenchido em azul |
| `Quadrant50Colored` | Caixa com dois quadrantes preenchidos em azul |
| `Quadrant75Colored` | Caixa com três quadrantes preenchidos em azul |
| `QuadrantFullColored` | Caixa com quatro quadrantes preenchidos em azul |
