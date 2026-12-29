# Padrões de código M

## Função documentada com `Value.ReplaceType` (forma completa)

Funções documentadas assim aparecem no Power Query Editor com nome, descrição
e exemplo para qualquer pessoa que as reutilize.

```m
let
    // Implementação
    Financeiro.Margem = (receita as number, custo as number) as nullable number =>
        if receita = 0 then null else (receita - custo) / receita,

    // Metadados de documentação
    vTipo = type function (
        receita as (type number meta [
            Documentation.FieldCaption = "Receita",
            Documentation.FieldDescription = "Receita do período, antes de deduzir o custo",
            Documentation.SampleValues = {1000}
        ]),
        custo as (type number meta [
            Documentation.FieldCaption = "Custo",
            Documentation.FieldDescription = "Custo associado à mesma receita",
            Documentation.SampleValues = {600}
        ])
    ) as nullable number meta [
        Documentation.Name = "Financeiro.Margem",
        Documentation.Description = "Calcula a margem percentual a partir de receita e custo.",
        Documentation.LongDescription = "Retorna (receita - custo) / receita. Retorna null quando a receita é zero.",
        Documentation.Category = "Financeiro",
        Documentation.Author = "OfficeTuning",
        Documentation.Version = "1.0.0",
        Documentation.Examples = {
            [
                Description = "Receita 1000, custo 600 → margem de 40%",
                Code = "Financeiro.Margem(1000, 600)",
                Result = "0.4"
            ]
        }
    ]
in
    Value.ReplaceType(Financeiro.Margem, vTipo)
```

Nome da consulta: `Financeiro.Margem`, no grupo Funções (padrão `Grupo.Acao`,
ver `references/funcoes-personalizadas-m.md`). `Documentation.AllowedValues =
{...}` num parâmetro troca a caixa de texto por lista suspensa na janela de
invocação.

## Tratamento de erro auditável

Converta com `try`, mas isole as linhas que falharam em vez de descartá-las.

**Consulta `CnsVendaConvertida`** (sem carregamento):

```m
let
    Origem = CnsVendaStaging,
    ComValor = Table.AddColumn(
        Origem,
        "ValorConvertido",
        // Cultura explícita: a fonte usa vírgula decimal
        each try Number.FromText([ValorTexto], "pt-BR") otherwise null,
        type nullable number
    )
in
    ComValor
```

**Consulta `CnsVendaErroConversao`** (auditoria; carregue numa tabela de
qualidade de dado ou só inspecione):

```m
let
    Origem = CnsVendaConvertida,
    // Linha com texto preenchido que não virou número = falha de conversão
    LinhasComErro = Table.SelectRows(
        Origem,
        each [ValorConvertido] = null and [ValorTexto] <> null and [ValorTexto] <> ""
    )
in
    LinhasComErro
```

Assim o time vê quantas linhas estão sendo puladas, em vez de descobrir quando
os totais não batem.

**Evite:**

```m
// Esconde a causa: se a fonte mudar de formato, tudo vira "0" em silêncio
= Table.AddColumn(Origem, "Valor", each try [ValorTexto] otherwise "0")
```

## `Table.ReplaceValue` deixa a coluna sem tipo

Depois de `Table.ReplaceValue` com uma expressão (`each ...`) no valor novo, a coluna volta a `any`. O Power BI Desktop
atualiza sem erro, mas regrava a coluna no modelo como texto, e o gráfico que usava a data ou o número quebra
[visto no Desktop, 28/12/2026]. Declare o tipo de novo **no passo seguinte**:

```m
DataCortada = Table.ReplaceValue(Origem, each [Data de Fim], each if [Data de Fim] > Hoje then null else [Data de Fim],
    Replacer.ReplaceValue, {"Data de Fim"}),
ComTipo = Table.TransformColumnTypes(DataCortada, {{"Data de Fim", type date}})
```

**Confira:** depois de atualizar no Desktop e salvar, procure `dataType` no diff do Git (ou compare o `.tmdl` com a cópia
de antes). Nenhuma coluna pode ter mudado de tipo sem você ter pedido.
