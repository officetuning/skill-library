---
name: tmdl-pbir
description: Formatos de texto do Power BI Project (.pbip) — TMDL para o modelo semântico e PBIR para o relatório. Sintaxe TMDL (indentação, expressões, descrição com ///, ref, createOrReplace), estrutura de pastas, TmdlSerializer, estrutura PBIR (definition, pages, visual.json), definition.pbir byPath/byConnection, JSON Schemas e limitações. Use para escrever script TMDL, criar tabela ou medida via TMDL, editar medida fora do Desktop, versionar em Git (commit, diff, restaurar, .gitignore), editar em lote na TMDL view, objeto function (UDF) no TMDL, entender ou editar visual.json/page.json, ou converter para PBIR. Para validar esses arquivos em pipeline use bi-qa-documentacao.
---

# TMDL e PBIR

Um Power BI Project (`.pbip`) salva em pastas separadas, em texto amigável ao Git:

| Parte | Formato | Pasta |
|---|---|---|
| Modelo semântico | **TMDL** | `*.SemanticModel\definition\` |
| Relatório | **PBIR** | `*.Report\definition\` |

Os dois trocam um JSON monolítico por **um arquivo por objeto**: alterar uma
medida gera diff em um único arquivo de tabela.

## Tabela calculada: só colunas cruas e limites com COALESCE
A expressão de uma tabela calculada (`partition ... = calculated`) é avaliada ao abrir o modelo, mesmo sem dados, e
não pode chamar medida que dependa da própria tabela (dependência circular: o Desktop recusa). Use colunas cruas da
fato e `COALESCE` nos limites de `CALENDAR` e `GENERATESERIES`. `checar_medidas.py` acusa os dois casos; método
completo em `powerbi-boas-praticas/references/tabela-calculada-e-periodo.md`.

## Coluna de ordenação precisa de MDX
Coluna citada em `sortByColumn` **não** leva `isAvailableInMdx: false`, mesmo oculta: o TMDL continua
válido, mas o Desktop recusa o modelo ("SortByColumn definida como uma ID de coluna inválida").
`check_visual_bindings.py` reprova. [verificado]

## TMDL essencial

```tmdl
/// Vendas faturadas, uma linha por item de nota fiscal.
table Vendas

    /// Valor bruto das notas emitidas, sem devoluções.
    measure 'Faturado (AV)' = SUM ( 'Vendas'[Valor da Venda] )
        formatString: R$ #,##0.00
        displayFolder: Faturamento

    column 'Código do Cliente'
        dataType: int64
        isHidden
        summarizeBy: none
        sourceColumn: Código do Cliente

    column 'Valor da Venda'
        dataType: decimal
        isHidden
        sourceColumn: Valor da Venda

    partition Vendas = m
        mode: import
        queryGroup: Fatos
        source =
            let
                Origem = Sql.Database(Servidor, Banco),
                Dados = Origem{[Schema = "dbo", Item = "VwFatVenda"]}[Data]
            in
                Dados
```

Nomes seguem `bi-nomenclatura`: a tabela tem nome de negócio (o prefixo
`TabFat`/`VwFat` fica no SQL), a medida mora na tabela a que pertence e o
papel da tabela está no `queryGroup`.

| Regra | Sintaxe |
|---|---|
| Declarar objeto | `<tipo> <nome>` |
| Nome com espaço, `.`, `=`, `:` ou `'` | `'Nome do Objeto'` (aspas simples internas duplicadas `''`). Acento **não** exige aspas na declaração: `table Calendário`. Na **fórmula DAX** dentro do TMDL, a tabela vai sempre entre aspas: `'Calendário'[Data]` |
| Propriedade comum | `propriedade: valor` |
| Booleano verdadeiro | só o nome: `isHidden` |
| Propriedade padrão / expressão | `measure Nome = <expressão>` |
| Expressão multilinha | um nível de indentação **a mais** que as propriedades |
| Preservar formatação exata | delimitar com ` ``` ` logo após o `=` |
| Descrição | `///` na linha imediatamente acima, sem linha em branco |
| Referenciar sem redeclarar | `ref table Vendas` |
| Nome qualificado | `'Tabela'.'Coluna'` |
| Indentação | 1 tab por nível; erro de indentação = erro de parsing |

**Script de alteração** — um só verbo por script:

```tmdl
createOrReplace

    ref table Vendas
        /// Pedidos distintos com ao menos um item faturado.
        measure '# Pedidos' = DISTINCTCOUNT ( 'Vendas'[Código do Pedido] )
            formatString: #,##0
```

`createOrReplace` substitui o objeto **e todos os descendentes**: ao usar
`table Produto` sem `ref`, colunas e medidas omitidas somem. Para acrescentar
uma medida, use `ref table`.

UDFs são objetos `function` e ficam em `definition/functions.tmdl`:

```tmdl
createOrReplace

    /// Aplica imposto sobre um valor.
    function 'Fiscal.ComImposto' = (valor : NUMERIC) => valor * 1.1
```

Sintaxe, tipos de parâmetro e padrões de UDF: skill `dax-udf`.

### TMDL view: editar em lote

A TMDL view (GA no Desktop, qualquer licença) mostra fórmula, formato e pasta
de exibição juntos. Receitas:

| Tarefa | Como |
|---|---|
| Mover várias medidas para uma pasta | Arraste as medidas para o editor, troque `displayFolder:` de todas com Ctrl + H, *Apply* |
| Corrigir formato em lote | Localize `formatString: 0.00` e substitua pelo padrão (ex.: `#,0.00`) |
| Renomear com padrão | Ctrl + F com expressão regular; confira dependências antes |
| Copiar tabela para outro modelo | Arraste a tabela, copie o script, cole na TMDL view do outro modelo |
| Backup antes de mudança grande | Arraste o modelo inteiro e salve o script (fica em `TMDLScripts\` no `.pbip`) |

A TMDL view aplica na hora. Editar arquivos `.tmdl` fora do Desktop exige
reiniciar o Desktop, a menos que o recurso em preview **Detect and reload
external PBIP changes** (Desktop agosto/2026) esteja ligado: aí aparece o
aviso *Apply external changes*. Ele não recarrega o `cache.abf`.

Estrutura de pastas, tabela de propriedades que são expressão, API .NET
(`TmdlSerializer`), exceções e fontes: `references/tmdl.md`.

## Os três arquivos que o Desktop recusa se estiverem fora do padrão [visto no Desktop, dez/2026]

Antes da primeira abertura de um projeto montado à mão, confira (a auditoria `auditar_visuais.py` também acusa):
- `<Projeto>.pbip`: `$schema` terminando em `/fabric/pbip/pbipProperties/1.0.0/schema.json`.
- `<Projeto>.Report/definition/version.json`: `$schema` terminando em `/fabric/item/report/definition/versionMetadata/1.0.0/schema.json` e `"version": "2.0.0"`.
- `report.json`: em cada tema de `themeCollection` (`baseTheme` e `customTheme`), `reportVersionAtImport` com os três membros
  `visual`, `report` e `page` (por exemplo `{"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"}`).
- `pages/pages.json`: `landingPageName` (página de abertura) e `activePageName` (última aba aberta) são campos diferentes; só o
  primeiro é regra.
- `<Modelo>.SemanticModel/definition.pbism`: obrigatório (`"version": "4.2"`); sem ele o Desktop diz "Required artifact is missing".
- Parâmetro em `expressions.tmdl`, numa linha só: `expression Caminho = "C:\\pasta" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]`
  (sem o `meta [...]`: "Erro de sintaxe na expressão... esperava-se o token ';'").
- `cultures/pt-BR.tmdl`: o bloco `linguisticMetadata` termina com `contentType: json` (sem ele: "does not comply with the Xml content-type").
- `page.json` do Detalhe: `filterConfig.filters[]` com `name`, `field`, `type`, `howCreated` (nada de `expression`) e `pageBinding` com `name`,
  `type`, `acceptsFilterContext` e `parameters[]` com `name`, `boundFilter` (o `name` do filtro, em texto) e `fieldExpr`.
Quem cria projeto novo roda `criar-relatorio/scripts/criar_esqueleto.py`, que grava tudo isso [aberto no Desktop 2.161, 17/12/2026].
Copie os valores de um projeto salvo pelo Desktop da mesma versão em vez de escrevê-los de memória.

## PBIR essencial

```
definition\
├── pages\
│   ├── pages.json                 (ordem das páginas)
│   └── [pagina]\
│       ├── page.json              (obrigatório)
│       └── visuals\[visual]\visual.json   (obrigatório: posição, formatação, query)
├── bookmarks\
├── version.json                   (obrigatório)
└── report.json                    (obrigatório)
```

- Cada arquivo declara um JSON Schema público; o VS Code valida e dá IntelliSense.
  Schemas: [microsoft/json-schemas](https://github.com/microsoft/json-schemas/tree/main/fabric/item/report/definition).
- `definition.pbir` aponta o modelo: `byPath` (caminho relativo, edição completa)
  ou `byConnection` (live connect; **obrigatório via Fabric REST API**).
- Nome de pasta/arquivo: letras, dígitos, `_` ou `-`. Renomear exige reiniciar o
  Desktop e pode quebrar referências.
- ⚠️ `visual.json` e bookmarks podem guardar **valores de dados** (filtro
  `'Company' = 'Contoso'`, seleção de slicer). Cuidado ao versionar em repositório público.
- ⚠️ Editar e salvar um relatório PBIR-Legacy o converte para PBIR sem aviso.
  Salve uma cópia antes; há backup automático de 30 dias no Desktop e de 28
  dias no Service (`references/pbir.md`).

Status (24/11/2026): PBIP e PBIR estão em **disponibilidade geral (GA)** e o
PBIR é o formato padrão de relatório. Ao editar e salvar um relatório
PBIR-Legacy, o Power BI converte para PBIR. Status muda: confirme na
documentação antes de afirmar.

Habilitar, converter, restaurar, recursos avançados, erros comuns e limites:
`references/pbir.md`.

## PBIP + Git: a rotina mínima

**Antes:** instale Git e VS Code; salve como **Power BI Project (.pbip)**.

**`.gitignore`:** o Desktop cria sozinho (se ainda não existir) com:

```
**/.pbi/localSettings.json
**/.pbi/cache.abf
```

`cache.abf` é o cache **com dados**: nunca versionar. Sem ele, o Desktop abre
o modelo completo, só sem dados (basta atualizar). O `criar_esqueleto.py` já cria o arquivo com essas linhas e mais
`*.abf`, `*.zip`, registros e temporários. Em projeto que já existe, acrescente o que faltar; base de dados em `.zip`
não entra no commit com `*.zip` na lista.

**Começar:** VS Code → abrir a pasta do projeto → Source Control →
*Initialize Repository* → primeiro commit.

| Ação | Como | Dica |
|---|---|---|
| Gravar versão | Commit depois de cada mudança que funciona | Mensagem diz o porquê: "Margem % passa a excluir devoluções" |
| Revisar | Veja o diff antes do commit | Uma medida alterada aparece só no `.tmdl` da tabela |
| Desfazer o que não foi gravado | `git restore <arquivo>` | — |
| Voltar um arquivo a um commit anterior | `git checkout <commit> -- <arquivo>` | — |

⚠️ **Feche o Power BI Desktop** antes de restaurar, trocar de branch ou fazer
`git pull`: sem o recurso em preview de recarga externa, o Desktop só relê os
arquivos ao abrir e pode sobrescrever a versão restaurada ao salvar.

⚠️ **Antes de enviar ou abrir um PR, olhe o que será apagado lá**: arquivo que só existe no GitHub some sem aviso
quando a branch é montada a partir da pasta local. Depois de `git fetch`:
`git diff --no-renames --diff-filter=D --name-only origin/main HEAD`. Recupere o que ainda serve antes de enviar.

⚠️ `unappliedChanges.json` guarda alterações do Power Query ainda não
aplicadas; ao aplicar, elas sobrescrevem consultas editadas fora do Desktop.

Agente de IA alterando o modelo (MCP): comece de um commit limpo e revise o
diff no fim. Ver skill `powerbi-mcp`. Pipeline (BPA, binding, CI/CD): skill
`bi-qa-documentacao`.

## Editar por script

Ciclo seguro para alterar `visual.json`, `page.json` ou TMDL fora do Desktop:

1. Backup das pastas `*.Report` e `*.SemanticModel` fora da pasta do projeto (ou commit limpo).
2. Script **idempotente**: lê o JSON, altera e grava; rodar duas vezes dá o
   mesmo resultado.
3. Validar bindings (todo campo existe no TMDL) e schema do `visual.json`.
4. **Fechar o Desktop sem salvar e reabrir o `.pbip`**: salvar com a versão
   antiga em memória sobrescreve a edição.
5. Conferir com captura de tela.

**Variante com o Power BI Desktop Bridge (preview).** Com o Desktop aberto e a
opção *Opções → Segurança → Desktop Bridge* ligada (padrão), a CLI
[`@microsoft/powerbi-desktop-bridge-cli`](https://learn.microsoft.com/power-bi/developer/agentic/power-bi-desktop-bridge-overview)
troca os passos 4 e 5:

| Passo | Comando | Faz |
|---|---|---|
| Antes de editar | `powerbi-desktop status` | Arquivo aberto e **alterações não salvas** (complementa o `Get-Process PBIDesktop`) |
| 4 | `powerbi-desktop reload` | Recarrega o PBIR (e o modelo, se pedido) sem fechar o Desktop |
| 5 | `powerbi-desktop screenshot-all` | PNG de cada página de `pages.json` |

Uma operação por vez por janela; só local. Por estar em preview, o ciclo com o
Desktop fechado continua sendo o padrão seguro. A recarga também existe pela
interface (*Detect and reload external PBIP changes*, preview): fora dela não
se editam `definition.pbir`, `report.json`, `mobileState.json` e
`semanticModelDiagramLayout.json`.

⚠️ O Desktop pode declarar `visualContainer/2.14.0`, versão que talvez ainda
não esteja no repositório público de schemas. Grava CRLF sem BOM e reescreve o
arquivo inteiro ao salvar.

Propriedades já confirmadas, efeitos colaterais do Desktop, armadilhas de
arquivo e checagens baratas para o QA: `references/edicao-por-script-e-desktop.md`
(inclui o ciclo seguro com o Desktop fechado, o Git com fim de linha e o texto
alternativo por tipo de visual).

## Posição dos visuais

O bloco de posição do `visual.json` (x, y, z, width, height, tabOrder, em pixel,
origem no canto superior esquerdo) recebe as coordenadas do grid da skill
`dashboard-layout`. Confirme o formato no schema antes de editar em lote.
