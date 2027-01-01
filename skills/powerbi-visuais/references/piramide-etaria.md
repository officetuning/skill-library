# Pirâmide etária com gráfico nativo

Homens à esquerda, mulheres à direita, uma linha por faixa de cinco anos: os mais novos embaixo. É barra empilhada
(`barChart`) com uma das séries negativa. [visto no Desktop e no link público, jan/2027]

## Dados
Uma linha por lugar, ano e faixa, com `Homens na Faixa` e `Mulheres na Faixa`; dimensão `Idade` com `Faixa de Idade`
ordenada por `Ordem da Faixa` (sem isso, "5 a 9" vem depois de "45 a 49"). A última faixa é aberta ("100 anos ou mais").

## Medidas
Percentual do **total de moradores do lugar e do ano**, não do sexo: as barras somam 100%, e um estado grande se compara a um pequeno.

```dax
/// Parcela dos moradores que são homens daquela faixa. Negativa só para a barra ir à esquerda; o formato esconde o sinal.
Pirâmide Homens =
VAR vTodos =
    CALCULATE (
        SUM ( 'Moradores'[Homens na Faixa] ) + SUM ( 'Moradores'[Mulheres na Faixa] ),
        REMOVEFILTERS ( 'Idade' )
    )
RETURN
    - DIVIDE ( SUM ( 'Moradores'[Homens na Faixa] ), vTodos )
```

- `Pirâmide Mulheres` é igual, sem o sinal e com a outra coluna.
- **Formato sem sinal:** `#,0.0%;#,0.0%;0.0%` (o segundo trecho é o do negativo). Sem ele o leitor vê "-4,1%" de homens.
- **Mesma escala nos dois lados e nos dois gráficos.** Cada gráfico escolhe a própria escala, e duas pirâmides com escalas
  diferentes mentem. Uma medida dá o limite, com folga para o número, e outra é ela com o sinal trocado:

```dax
/// Limite do eixo: a maior barra das pirâmides da página, com 30% de folga para o número.
Pirâmide Limite =
1.3 * MAXX ( ALL ( 'Idade' ), MAX ( - [Pirâmide Homens], [Pirâmide Mulheres] ) )
```

Com dois anos lado a lado, crie uma medida por ano (`CALCULATE ( ..., 'Calendário'[Ano] = 2010 )`) e ponha as quatro no `MAX`.

## Visual

| Onde | Valor |
|---|---|
| `visualType` | `barChart`; `Category` = `Faixa de Idade`; `Y` = homens e mulheres |
| Ordem | pela faixa, `Descending` (os mais velhos no alto) |
| `valueAxis` | `show false`, `start` e `end` ligados às medidas de limite (`expr.Measure`), grade desligada, `labelDisplayUnits 1D` |
| Números | `labels.show false` e `totals` com `show true` e `showPositiveAndNegative true`: um número na ponta de cada lado |
| `categoryAxis` | `axisType 'Categorical'`, `innerPadding 12L`, fonte 9 |
| Cores | homem e mulher de `tabelas-matrizes-e-cores-fixas.md`, iguais nos dois gráficos |
| Fundo | branco e **opaco** (`transparency 0D`): com 21 faixas os números são pequenos, e a arte do fundo atrás deles atrapalha |
| Ícone de ajuda | diga o que é cada lado, que o número é a parcela de todos os moradores e que as barras somam 100% |

21 faixas pedem uns 680 px de altura. Dois gráficos de 440 a 560 px de largura deixam espaço para a cena ou uma tabela.

## Conferir
1. As duas séries somam 100% em cada pirâmide (no motor: `SUMX ( VALUES ( 'Idade'[Faixa de Idade] ), - [Pirâmide Homens] + [Pirâmide Mulheres] )`).
2. Soma das faixas = população do lugar na outra tabela, **para cada lugar**, não só no total.
3. Faixa sem ninguém (centenários num município pequeno): a tabela ao lado mostra 0, não vazio.
4. **Cartões e cliques:** cartão que compara dois anos costuma ignorar a faixa clicada. Veja o que acontece ao clicar e ajuste
   o texto do passeio (`tutorial-do-relatorio`).
